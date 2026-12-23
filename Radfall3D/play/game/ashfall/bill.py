"""bill.py - the weekly bill (Gandor, GM-RULINGS-G5 section 1; NetRunner N12b, 2026-11-30).

"About half of what a party scavenges is spoken for before it is scavenged." Every seven days (day 8, 15, 22 ...)
the party owes for water and food: 3 bv for each living member who eats (a machine pays nothing here). A bill that
falls on the road is paid at the next settlement's gate. It is paid from the packs in this order: Water, Jerky and
Ration bars, Scrap, Ammo. Nothing else is taken without the player saying so: with the bill still open he may pay
with any one thing he names, at half its barter value for anything that is not plain goods (the trader's price).

Unpaid, everyone who eats is HUNGRY: -1 on every d20 test, shown beside Sick, until the bill is paid at any
settlement. Two bills missed in a row and the newest companion goes back to the Hollow to wait, and the town's
board is shut to the party until the bill is paid. Nobody dies of the bill.

state['Bill'] = {'Due': the day the next bill falls, 'Owed': what is still unpaid (bv), 'Missed': bills missed in a row}.
Numbers: tuning.json group "Bill" (Every 7, PerHead 3). No dice.

NOT HERE, because 1.9.4 has nothing to hang them on (said in the notes): the crawler's upkeep and the beast's
feed (no crawler, no beast companion), the clinic debt's 10 percent (no debt is kept), settlement dues (no room to
call home)."""
from . import rules

FIRST = ('Water', 'Jerky', 'Ration bar', 'Scrap', 'Ammo')        # taken in this order, without asking
TIP = 'The Hollow feeds nobody for free. Seven days is a week here too.'


def every():
    return max(1, rules.tune('Bill', 'Every', 7))


def book(state):
    """state['Bill'], made on first use: the next bill falls on the next of day 8, 15, 22 ... after today."""
    if 'Bill' not in state:
        day = int(state.get('Day', 1))
        state['Bill'] = {'Due': day + every() - ((day - 1) % every()), 'Owed': 0.0, 'Missed': 0}
    return state['Bill']


def eaters(state):
    return [c for c in state['Party'] if not c.get('Dead') and c.get('Origin') != 'machine']


def a_week(state):
    """What one week costs this party, in bv. AF-40 (S17 2, G1, Knot rule 2): while an open Seam with no gate town is past
    clock 2, food and water cost +20 percent; that is half the bill, so the bill is +10 percent, rounded."""
    base = rules.tune('Bill', 'PerHead', 3) * len(eaters(state))
    from . import seams
    pct = seams.effects(state)['BillPct'] if state.get('Seams') else 0
    burned = seams.effects(state)['BurnedBvAWeek'] if state.get('Seams') else 0      # AF-40 step 3 (G1): 1 bv a week for each burned Knot
    return (int(round(base * (1 + pct / 200.0))) if pct else base) + burned


def status(state):
    """For the status bar, from day 1: 'bill in 3 days: ~9 bv', 'bill due at the next gate: ~9 bv', 'bill unpaid: 5 bv'."""
    b = book(state)
    if b['Owed'] > 0:
        return 'bill unpaid: %s bv' % _bv(b['Owed'])
    if a_week(state) == 0:
        return 'no bill: nobody here eats'          # a party of machines (hand-play 12-01: "bill in 7 days: ~0 bv")
    left = int(b['Due']) - int(state.get('Day', 1))
    if left <= 0:
        return 'bill due at the next gate: ~%d bv' % a_week(state)
    return 'bill in %d day%s: ~%d bv' % (left, '' if left == 1 else 's', a_week(state))


def _bv(amount):
    return ('%.1f' % amount).rstrip('0').rstrip('.')


def worth(item_id):
    """What a thing is worth against the bill: plain goods at their barter value, anything else at half (the
    trader's selling price). 0 for a thing with no value."""
    it = rules.item(item_id) or {}
    bv = float(it.get('Bv') or 0)
    return bv if it.get('Kind') == 'goods' else bv / 2.0


def _take(state, owed):
    """Pays from the packs, in order, as far as they go. Returns (still owed, {item: how many})."""
    taken = {}
    for item_id in FIRST:
        each = worth(item_id)
        for c in state['Party']:
            while owed > 0 and each > 0 and not c.get('Dead') and c['Inventory'].get(item_id, 0) > 0:
                c['Inventory'][item_id] -= 1
                if c['Inventory'][item_id] <= 0:
                    del c['Inventory'][item_id]
                taken[item_id] = taken.get(item_id, 0) + 1
                owed -= each
    return max(0.0, owed), taken


def _hungry(state, on):
    for c in state['Party']:
        if on and c in eaters(state):
            c['Hungry'] = 1
        else:
            c.pop('Hungry', None)


def _said(taken):
    return ', '.join('%d %s' % (n, k) for k, n in taken.items())


def at_gate(state, roster=None):
    """The party has come to a settlement. A bill that is due is charged (one for each week that has passed), and
    anything still owed is paid from the packs as far as they go. Returns lines. roster: where a companion who
    walks goes to wait (the game's own roster dict)."""
    b = book(state)
    day = int(state.get('Day', 1))
    lines = []
    fresh = 0.0
    if day >= int(b['Due']):
        weeks = (day - int(b['Due'])) // every() + 1
        fresh = float(a_week(state) * weeks)
        b['Due'] = int(b['Due']) + every() * weeks
        if fresh > 0:
            lines.append('THE BILL: %s bv for %s of water and food (%d who eat).' % (_bv(fresh), 'a week' if weeks == 1 else '%d weeks' % weeks, len(eaters(state))))
            if 'bill' not in state.setdefault('Told', []):
                state['Told'].append('bill')
                lines.append('TIP: ' + TIP)
    owed = float(b['Owed']) + fresh
    if owed <= 0:
        return lines
    left, taken = _take(state, owed)
    b['Owed'] = left
    if taken:
        lines.append('Paid from the packs: %s.' % _said(taken))
    if left <= 0:
        if b['Missed'] or any(c.get('Hungry') for c in state['Party']):
            lines.append('The bill is paid. Nobody is hungry now.')
        b['Missed'] = 0
        _hungry(state, False)
        return lines
    if fresh > 0:
        b['Missed'] = int(b['Missed']) + 1
    _hungry(state, True)
    lines.append('Still owed: %s bv. The party is HUNGRY: -1 on every d20 test until it is paid, at any settlement.' % _bv(left))
    if fresh > 0 and b['Missed'] >= 2:
        lines += _walks(state, roster)
        lines.append('The town\'s board is shut to you until the bill is paid.')
    return lines


def _walks(state, roster):
    """Two bills missed: the newest companion goes back to the Hollow to wait. Never the one who leads."""
    mates = [c for c in state['Party'][1:] if not c.get('Dead')]
    if not mates or len([c for c in state['Party'] if not c.get('Dead')]) <= 1:
        return []                                     # nobody walks out on a party they are the last one standing in (soak 12-01)
    c = mates[-1]
    state['Party'] = [m for m in state['Party'] if m is not c]
    state['Driving'] = [d for d in state.get('Driving', []) if d != c['Id']]
    c.pop('Hungry', None)
    if roster is not None:
        roster[c['Id']] = c
    return ['%s> I did not sign on to starve.' % c['Name'].upper(), '%s goes back to the Hollow to wait for better days.' % c['Name']]


def board_shut(state):
    b = book(state)
    return b['Owed'] > 0 and int(b['Missed']) >= 2


def can_pay_with(state):
    """What the player may name to pay an open bill: [(item, worth, who carries it)], dearest last. Not what is
    worn or wielded, not the things taken without asking, not a thing with no value."""
    if book(state)['Owed'] <= 0:
        return []
    out = []
    for c in state['Party']:
        if c.get('Dead'):
            continue
        used = set((c.get('Equipped') or {}).values())
        for item_id, n in sorted(c['Inventory'].items()):
            if n > 0 and item_id not in FIRST and item_id not in used and worth(item_id) > 0 and item_id not in [o[0] for o in out]:
                out.append((item_id, worth(item_id), c))
    return sorted(out, key=lambda o: (o[1], o[0]))


def pay_with(state, item_id):
    """The player names a thing. It is worth what it is worth; no change is given. Returns lines."""
    b = book(state)
    row = next((o for o in can_pay_with(state) if o[0] == item_id), None)
    if row is None:
        return ['You have nothing of that name to pay with.'] if b['Owed'] > 0 else ['Nothing is owed.']
    _, value, c = row
    c['Inventory'][item_id] -= 1
    if c['Inventory'][item_id] <= 0:
        del c['Inventory'][item_id]
    b['Owed'] = max(0.0, float(b['Owed']) - value)
    lines = ['%s hands over the %s: %s bv against the bill.' % (c['Name'], item_id.lower(), _bv(value))]
    if b['Owed'] <= 0:
        b['Missed'] = 0
        _hungry(state, False)
        return lines + ['The bill is paid. Nobody is hungry now.']
    return lines + ['Still owed: %s bv.' % _bv(b['Owed'])]

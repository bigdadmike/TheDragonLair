"""law.py - G10 4 (Gandor, RULINGS-G10 v1.2), the law standing: one number, LAW, -10 to +10, shown as a word.
NetRunner, 2026-12-02 (Doc's N3 of 14:00), with Shakespeare's G4 (the fence), G5 (the recruiter) and G6 (caught):
data/modules/fence.json, recruiter.json, caught.json.

MOVES: +1 for each four freight or mail deliveries on time (at most +1 a cycle); +1 for beating pirates; -1 a lot of
  contraband carried through a customs roll (caught or not); -2 for robbing a port, -3 if caught; -1 for breaking a
  commission.
OPENS: +3 Charter mail and the recruiter (Navy commissions), customs DC -1; +6 customs DC -2 and one more freight lot
  at every port; -3 the fence (contraband at the board +15%) and robbing a port, customs DC +2 at Charter ports; -6
  customs DC +4 at Charter ports and no Charter freight or mail.
ROBBING: Streetwise against DC 12 + the port's law, once a port a cycle, after the fence has told you when the watch
  changes. Success: 1d3 lots of a good the port sells. Caught: a fine of 3,000 or a quarter of your cash, whichever is
  more; seven days held; the port shut to you for 28 days.
The WORDS' bands are NetRunner's v0 (G10 names six words, not where they fall): -10..-6 Wanted, -5..-3 Crooked,
  -2..-1 Known, 0..2 Plain, 3..5 Steady, 6..10 Bonded. They change where G10's doors open.
NOT BUILT: the bounty at -6 (1 in 6 arrivals in Charter space) and Navy commissions themselves (the recruiter's card
  sets the flag navy-card; commissions.py does not read it yet)."""
from . import core, rng, sector, trade

BANDS = [(-6, 'Wanted'), (-3, 'Crooked'), (-1, 'Known'), (2, 'Plain'), (5, 'Steady'), (10, 'Bonded')]
CYCLE = 28
ROB_DC = 12


def law(state):
    return int(state.get('Law', 0))


def word(n):
    for top, w in BANDS:
        if n <= top:
            return w
    return BANDS[-1][1]


def move(state, n, why):
    """Move the law standing by n, kept to -10..+10, and say so with the word."""
    before = law(state)
    state['Law'] = max(-10, min(10, before + int(n)))
    if state['Law'] != before:
        state['Out'].append('  Law standing %+d (%s): %s.' % (state['Law'] - before, why, word(state['Law'])))


def delivered_on_time(state):
    """Freight or mail delivered on time: every fourth is +1, at most once a cycle."""
    state['OnTime'] = int(state.get('OnTime', 0)) + 1
    if state['OnTime'] >= 4 and int(state['Day']) - int(state.get('LawUpDay', -CYCLE)) >= CYCLE:
        state['OnTime'] = 0
        state['LawUpDay'] = int(state['Day'])
        move(state, 1, 'four deliveries on time')


def customs_mod(state, here):
    """What the law standing does to a customs DC here."""
    n, charter = law(state), here.get('Faction') == 'CH'
    if n >= 6:
        return -2
    if n >= 3:
        return -1
    if n <= -6:
        return 4 if charter else 0
    if n <= -3:
        return 2 if charter else 0
    return 0


def charter_shut(state, here):
    """At -6 the Charter gives you no freight and no mail."""
    return law(state) <= -6 and here.get('Faction') == 'CH'


def shut(state, here):
    """A port that caught you robbing it does not know your ship for 28 days."""
    return int(state.get('Shut', {}).get(here['Id'], -1)) > int(state['Day'])


def fence_open(state, here):
    return law(state) <= -3 and bool(here.get('Pattern')) and not shut(state, here)


def fence_price(state, here, lot):
    """Fifteen over the board. Where this board does not buy contraband, the board of a market (Buy +50%)."""
    from . import specialty
    p = specialty.price_sell(here, lot, state)
    if p is None:
        p = specialty.good(lot['Id'])['Buy'] * 150 // 100
    return p * 115 // 100


def fence_sell(state):
    from . import specialty
    here, out = sector.here(state), state['Out']
    mine = [l for l in specialty.lots(state) if l['Id'] == 'contraband']
    if not mine:
        out.append('"Then we have nothing to talk about," she says.')
        return
    got = 0
    for lot in mine:
        got += fence_price(state, here, lot)
        specialty.lots(state).remove(lot)
    state['Marks'] += got
    out.append('  The fence takes %d lot%s of contraband: %s. No receipt.' % (len(mine), '' if len(mine) == 1 else 's', core.mk(got)))


def watch(state):
    """The fence tells you when the watch changes: robbing this port opens for this cycle."""
    state['RobAt'] = [state['At'], int(state['Day'])]


def can_rob(state, here):
    ra = state.get('RobAt') or [None, -CYCLE]
    robbed = int(state.get('Robbed', {}).get(here['Id'], -CYCLE))
    return (law(state) <= -3 and ra[0] == here['Id'] and int(state['Day']) - int(ra[1]) < CYCLE
            and int(state['Day']) - robbed >= CYCLE and not shut(state, here))


def rob_dc(here):
    return ROB_DC + int(here.get('Law', 0))


def rob(state):
    """Try the warehouse. Pass: 1d3 lots of a good the port sells, and law -2. Fail: caught (scene G6)."""
    here, out = sector.here(state), state['Out']
    if not can_rob(state, here):
        return None
    state.setdefault('Robbed', {})[here['Id']] = int(state['Day'])
    if core.check(state, 'Streetwise', rob_dc(here), 'the warehouse while the watch changes', who=trade.best(state, 'Streetwise')):
        goods = [g for g in trade.GOODS if trade.sells(here, g)]
        n = min(rng.randint(1, 3), max(0, trade.free_holds(state)))
        if goods and n:
            gid = goods[0] if len(goods) == 1 else rng.choice(goods)
            held = state['Ship']['Cargo'].get(gid, 0)
            state['Paid'][gid] = state['Paid'].get(gid, 0) * held // (held + n)     # it cost you nothing
            state['Ship']['Cargo'][gid] = held + n
            out.append('You walk out with %d lot%s of %s and nobody looks up.' % (n, '' if n == 1 else 's', trade.name(gid).lower()))
        else:
            out.append('You are in and out, and there was nothing you could carry.')
        move(state, -2, 'you robbed a port')
        return 'ok'
    state['CaughtDay'] = int(state['Day'])
    return 'caught:g6'


def caught(state):
    """G6: the fine (3,000 or a quarter of your cash, whichever is more), seven days held, the port shut 28 days, law -3."""
    here, out = sector.here(state), state['Out']
    fine = max(3000, max(0, state['Marks']) // 4)
    state['Marks'] -= fine
    out.append('  Fine: %s.' % core.mk(fine))
    state['Day'] += 7
    trade.tick(state, 7)
    out.append('  Seven days in the lock-up. It is day %d when they give you your papers back.' % state['Day'])
    state.setdefault('Shut', {})[here['Id']] = int(state['Day']) + 28
    move(state, -3, 'caught robbing a port')


def reopens(state):
    return str(state.get('Shut', {}).get(state.get('At'), int(state['Day']) + 35))


def sheet_line(state):
    return '  Law standing: %s (%+d).' % (word(law(state)), law(state))

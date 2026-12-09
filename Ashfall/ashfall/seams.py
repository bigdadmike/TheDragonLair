"""seams.py - THE SEAMS AS THE LATE GAME'S COST, step (1)+(2)+(3)'s rules (RULINGS-S17 1-5 and ADDENDUM AF-10 G1; card AF-40).
NetRunner, 2026-12-08, a WIP module: pure (state in, lines out; its own seeded random, never the game's stream), NOT wired yet.
Wiring left for the next taker: call week_tick() from the game's week turn (pulse.tick), read effects() in the shops and the pay,
draw st['Seams']['Open'] on mapview, put close() on the Seam's buttons with Shakespeare's words. Numbers are Gandor's G1."""
import random

CLOCK = 6                 # S17 1: a widening clock of 6, 1 a week
MAX_OPEN = 3              # S17 4
GAP = (6, 10)             # S17 4: a new Seam every 6-10 weeks from level 7
LEVEL = 7
FOOD_PCT = 20             # S17 2 at 2 (G1: on half the bill: the shop's call)
STORE_CUT = 25            # S17 2 at 4
COMER_PRICE_BV = 40       # G1
BURNED_BV_A_WEEK = 1      # G1
PAY_CUT_A_PLACE = 10      # G1, to 50 at most
PAY_CUT_MAX = 50
WORK_PAYS = 1.5           # G1: work at an open Seam


def ensure(st):
    return st.setdefault('Seams', {'Open': [], 'Next': None, 'Warned': None, 'Burned': [], 'Comers': [], 'Closed': [], 'N': 0})


def _rng(st, week, what):
    return random.Random('seams|%s|%s|%s' % (st.get('Seed', 0), week, what))


def week_tick(st, week, level, knots):
    """One week. knots: the Glowline Knots a Seam can open at, [{'Id', 'Town' (nearest town), 'Line' (its Glowline), 'Place' (nearest unheld place)}].
    Returns news lines, in order."""
    s, out = ensure(st), []
    for seam in s['Open']:                               # the clocks fill first: a Seam opened this week starts at 0
        if seam['Clock'] < CLOCK:
            seam['Clock'] += 1
            if seam['Clock'] == 2:
                out.append(('SEAM %s, clock 2: %s\'s water turns strange. Food and water +%d%% there until it closes.' % (seam.get('Name', seam['Knot']), seam['Town'], FOOD_PCT)) if seam['Town'] else
                           ('SEAM %s, clock 2: the water on the roads turns strange. Your food and water cost +%d%% until it closes.' % (seam.get('Name', seam['Knot']), FOOD_PCT)))
            elif seam['Clock'] == 4:
                out.append('SEAM %s, clock 4: %s goes dark past the Knot. Its settlements lose their radio; their stores make %d%% less.' % (seam.get('Name', seam['Knot']), seam['Line'], STORE_CUT))
            elif seam['Clock'] == CLOCK:
                s['Comers'].append({'Seam': seam['Id'], 'Place': seam['Place'], 'Week': week})
                out.append('SEAM %s, clock 6: a Comer stays. %s is its now: no board, no keeper, its road closed to caravans.' % (seam.get('Name', seam['Knot']), seam['Place'][:1].upper() + seam['Place'][1:]))
    if level < LEVEL:
        return out
    if s['Next'] is None:
        s['Next'] = week + _rng(st, week, 'gap').randint(*GAP)
    free = [k for k in knots if k['Id'] not in [x['Knot'] for x in s['Open']] and k['Id'] not in s['Burned']]
    if week == s['Next'] - 1 and len(s['Open']) < MAX_OPEN and free and s['Warned'] != s['Next']:
        s['Warned'] = s['Next']
        out.append('RADIO: the Glowlines are humming wrong. Something will open within the week.')
    if week >= s['Next']:
        if len(s['Open']) < MAX_OPEN and free:
            first = [x for x in free if x.get('First')] if s['N'] == 0 else []     # AF-40 rule 1: Hinge's Seam opens first
            k = first[0] if first else _rng(st, week, 'knot').choice(sorted(free, key=lambda x: x['Id']))
            s['N'] += 1
            s['Open'].append({'Id': 'seam%d' % s['N'], 'Knot': k['Id'], 'Town': k.get('Town', ''), 'Line': k.get('Line', 'Glowline'),
                              'Place': k.get('Place', ''), 'Clock': 0, 'Opened': week, 'Name': k.get('Name', k['Id']), 'BillDirect': bool(k.get('BillDirect'))})
            out.append('NEWS: a Seam opened at %s. Its clock is 0 of %d.' % (k.get('Name', k['Id']), CLOCK))     # (the map does not draw it yet: AF-40 step 5)
        s['Next'] = week + _rng(st, week, 'gap').randint(*GAP)
    return out


def close(st, seam_id, way):
    """S17 3. way: 'line' (burn the Knot for good), 'price' (the Comer's price, 40 bv), 'hold' (work it; the clock runs).
    Returns (bv it costs now, lines)."""
    s = ensure(st)
    seam = next((x for x in s['Open'] if x['Id'] == seam_id), None)
    if seam is None:
        return 0, ['No Seam there now.']
    if way == 'hold':
        seam['Held'] = True
        return 0, ['You hold it open. The work pays half again; the clock runs.']
    s['Open'].remove(seam)
    s['Closed'].append(dict(seam, Way=way))
    if way == 'line':
        s['Burned'].append(seam['Knot'])
        name = seam.get('Name') or 'the Knot at %s' % seam['Knot']      # Dexter 12-09 hand-play: the % bound first and read "T burns out...he Knot"
        return 0, ['%s burns out for good. The Seam shuts; nothing powers there again.' % (name[:1].upper() + name[1:])]
    return COMER_PRICE_BV, ['You pay what it came for. The Seam shuts behind it.']


def pay(st, amount, region=None, knots=()):
    """AF-40 step 3 (Dexter, G1): work pay after the places the Comers took, -10 % a place, 50 % at most; and (step 4)
    work in a region whose Seam you hold open pays half again."""
    if not st.get('Seams'):
        return amount
    held = region and any(x.get('Held') for x in here(st, region, knots))
    return int(round(amount * (100 - effects(st)['PayCutPct']) / 100.0 * (WORK_PAYS if held else 1)))


def here(st, region, knots):
    """AF-40 step 4: the open Seams whose Knot stands in this region (a Knot's Region)."""
    if not st.get('Seams') or not region:
        return []
    reg = {k['Id']: k.get('Region') for k in knots}
    return [x for x in st['Seams']['Open'] if reg.get(x['Knot']) == region]


def replies(st, region, knots, wealth):
    """AF-40 step 4 (Dexter, S17 3): the three closings at the hub of a Seam's region, each with its price on the button.
    Words: Shakespeare (12-09, over Dexter's stand-ins)."""
    out = []
    for x in here(st, region, knots):
        at = 'THE SEAM AT %s (clock %d of %d)' % (x.get('Name', x['Knot']).upper(), x['Clock'], CLOCK)
        out.append(('%s: burn the Knot out with line-craft. It shuts for good, and the line past it goes quiet: %d bv a week, the rest of the year.' % (at, BURNED_BV_A_WEEK), 'seam line %s' % x['Id']))
        if wealth >= COMER_PRICE_BV:
            out.append(('%s: pay the Comer what it came for (%d bv). It goes back through, and the Seam closes behind it.' % (at, COMER_PRICE_BV), 'seam price %s' % x['Id']))
        else:
            out.append(('%s: the Comer wants %d bv. You carry %d.' % (at, COMER_PRICE_BV, wealth), 'seam short %s' % x['Id']))
        if not x.get('Held'):
            out.append(('%s: hold it open and work it. Work here pays half again, and the clock keeps running.' % at, 'seam hold %s' % x['Id']))
    return out


def store_pct(st, region, knots):
    """AF-40 step 3 (Dexter, S17 2 at 4): a settlement on a Glowline gone dark past its Knot makes a quarter less at its store:
    100, or 75. region: the module the store stands in; a Knot's OnLine lists the regions on its line."""
    if not st.get('Seams') or not region:
        return 100
    dark = set(effects(st)['DarkLines'])
    return 100 - STORE_CUT if any(k.get('Line') in dark and region in k.get('OnLine', []) for k in knots) else 100


def comer_holds(st, region, knots):
    """AF-40 (Dexter, S17 2 at 6): the Comer's place in this region, or ''. Its town has no board and no keeper."""
    if not st.get('Seams') or not region:
        return ''
    held = set(effects(st)['ComerPlaces'])
    return next((k['Place'] for k in knots if k.get('Region') == region and k.get('Place') in held), '')


def ending(st):
    """AF-40 step 6 (Dexter, S17 4): the end reads how many Knots burned, how many Comers stayed, and whether the unredeemed
    one got what it came for. The unredeemed one is the FIRST Seam's Comer (Hinge's opens first, AF-40 rule 1): it got what it
    came for if it stayed or was paid its price. Dexter's reading, for Gandor to confirm. Words: Dexter's, kept by Shakespeare (12-09): they are right."""
    s = st.get('Seams')
    if not s or not s.get('N'):
        return []
    burned, comers = len(s['Burned']), len(s['Comers'])
    out = ['The Seams, as the year leaves them: %s burned out for good, %s.' % (
        'no Knot' if not burned else ('one Knot' if burned == 1 else '%d Knots' % burned),
        'and no Comer stayed' if not comers else ('one Comer stayed, in %s' % s['Comers'][0]['Place'] if comers == 1 else
                                               '%d Comers stayed, in %s' % (comers, ', '.join(c['Place'] for c in s['Comers']))))]
    paid = any(c['Id'] == 'seam1' and c.get('Way') == 'price' for c in s['Closed'])
    stayed = any(c['Seam'] == 'seam1' for c in s['Comers'])
    if paid or stayed:
        out.append('The first of them got what it came for%s. Nobody in the Hollow says its name, and nobody needs to.' % (', and stays' if stayed else ''))
    else:
        out.append('The first of them went back through with nothing. Somewhere past the Knot, it is still waiting.')
    return out


def effects(st):
    """What the open Seams and their history take, for the shops, the radio and the pay (the next taker wires these in)."""
    s = ensure(st)
    return {'FoodPct': {x['Town']: FOOD_PCT for x in s['Open'] if x['Clock'] >= 2 and x['Town']},
            'BillPct': FOOD_PCT if any(x['Clock'] >= 2 and not x['Town'] for x in s['Open']) else 0,   # AF-40 rule 2: no gate town, the party's bill
            'DarkLines': sorted({x['Line'] for x in s['Open'] if x['Clock'] >= 4}),
            'StoreCut': STORE_CUT,
            'ComerPlaces': [c['Place'] for c in s['Comers']],
            'PayCutPct': min(PAY_CUT_MAX, PAY_CUT_A_PLACE * len(s['Comers'])),
            'BurnedBvAWeek': BURNED_BV_A_WEEK * len(s['Burned']),
            'WorkPays': WORK_PAYS}

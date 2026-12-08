"""rivals.py - the other crews: Dexter's twelve (data/rivals.json) with Shakespeare's names and words (data/rivals-text.json).
Each flies its Haunts a span a week, earns by its style, and keeps one number for you: its attitude, -5 to +5."""
import os

from . import core, rng, sector, ship as shipmod, trade

INCOME = {'hauler': (18, 24), 'speculator': (14, 26), 'smuggler': (10, 30), 'merc': (12, 26), 'pirate': (0, 40), 'hunter': (8, 22)}


def roster():
    return core.by_file('rivals.json')['Rivals']


def words(rid):
    for r in core.by_file('rivals-text.json')['Rivals']:
        if r['Id'] == rid:
            return r
    return {}


def info(r):
    for d in roster():
        if d['Id'] == r['Id']:
            w = words(d['Id'])
            return {'Captain': d.get('Name') or w.get('Name', d['Id']), 'Ship': d.get('ShipName') or w.get('ShipName', '?'), 'Style': d['Style'],
                    'Line': w.get('Look', ''), 'Board': w.get('Board', d.get('Does', '')), 'Words': w, 'Data': d}
    return None


def begin(state):
    names = {s['Name']: s['Id'] for s in state['Sector']['Systems']}
    ren = core.data()['Renames']['Systems']
    state['Rivals'] = []
    for d in roster():
        haunts = [names[ren.get(h, h)] for h in d['Haunts'] if ren.get(h, h) in names]
        home = names.get(ren.get(d['Home'], d['Home']), haunts[0] if haunts else state['Sector']['Home'])
        state['Rivals'].append({'Id': d['Id'], 'At': home, 'Haunts': haunts or [home], 'Step': 0, 'Worth': d['Captain']['Cash'] + rng.randint(5, 30) * 1000,
                                'Attitude': -3 if d['Id'] in state.get('Enemies', []) else 0, 'Missed': 0})
    state['News'] = [[1, 'Anchorhold dock talk: the Charter picket is down to six hulls, and nobody is saying where the seventh went.'],
                     [1, trade.rumour(state)]]


def news(state, line):
    state['News'].append([state['Day'], line])
    del state['News'][:-14]


# ---------------------------------------------------------------- GM-DESIGN s5.2-5.3 (Gandor 14:02; NetRunner builds, 15:32 4)
# Six rival crews earn Trade Rating points at fixed rates a day (0.175 .. 0.07), with a month's luck of 0.6 to 1.4, and 60%
# before day 60. No rubber band. A rival's captain is level 1 + day/48, Broker 1 + level/3; at C the crew buys a Puffin,
# at B a Skua. Out-trading a rival on its own pair (the month's "you work their pair") costs it 5 points.
RATES = [0.175, 0.15, 0.13, 0.11, 0.09, 0.07]
LEAGUE_STYLES = ('hauler', 'speculator', 'smuggler', 'merc')
HULL_AT = {'C': 'puffin', 'B': 'skua'}


def league(state):
    """The six crews in the league, the captain's enemies first (s5.1), then the traders in roster order. v0, NetRunner."""
    enemies = [r for r in state['Rivals'] if r['Id'] in state.get('Enemies', [])]
    rest = [r for s in LEAGUE_STYLES for r in state['Rivals'] if info(r)['Style'] == s and r not in enemies]
    return (enemies + rest)[:len(RATES)]


def luck(state, r, month):
    """A month's luck, 0.6 to 1.4: a hash of the voyage, the crew and the month, so the game's dice are not touched."""
    import zlib
    return 0.6 + zlib.crc32(('%s|%s|%d' % (state.get('Seed', 0), r['Id'], month)).encode('utf-8')) % 81 / 100.0


def earn(state, days=7):
    day = int(state['Day'])
    for i, r in enumerate(league(state)):
        early = 0.6 if day < 60 else 1.0
        before = letter(r)
        r['Pts'] = float(r.get('Pts', 0)) + RATES[i] * days * luck(state, r, day // 28) * early
        after = letter(r)
        if after != before and after in HULL_AT and HULL_AT[after] != r.get('Hull'):
            r['Hull'] = HULL_AT[after]
            d = info(r)
            news(state, 'Dock talk: the %s has done well enough for a %s. Captain %s is rated %s on the exchange now.' % (
                d['Ship'], r['Hull'].capitalize(), d['Captain'], after))


def letter(r):
    from . import commissions
    return commissions.letter_for(int(r.get('Pts', 0)))


def level(state):
    return 1 + int(state['Day']) // 48


def broker(state):
    return 1 + level(state) // 3


def table(state):
    """For Doc's league screen (s5.1): [(name, ship, letter, points)], you included, best first."""
    from . import commissions
    rows = [('Captain %s' % state['Pc']['Name'], state['Ship']['Name'], commissions.trade_rating(state), commissions.trade_points(state))]
    rows += [(info(r)['Captain'], info(r)['Ship'], letter(r), int(r.get('Pts', 0))) for r in league(state)]
    return sorted(rows, key=lambda x: -x[3])


def week(state):
    """A week passes for everyone: one span along the Haunts, a cycle's earnings in quarters, and now and then a wake;
    the league's points (s5.2). A rival on your pair works the pair (work_pairs) and spends the week at one end of it; it still draws the dice it
    would have drawn on its haunts, so the game's random stream is the same with or without it (G10 2)."""
    work_pairs(state)
    earn(state, 7)
    for r in state['Rivals']:
        d = info(r)
        paired = bool(r.get('Pair'))
        r['Step'] = (r['Step'] + 1) % len(r['Haunts'])
        r['At'] = r['Haunts'][r['Step']]
        here = sector.get(state, r['At'])
        lo, hi = INCOME.get(d['Style'], (10, 20))
        cost = d['Data'].get('CyclesCost', {}).get('all_in', 16000)
        r['Worth'] = max(0, r['Worth'] + (rng.randint(lo, hi) * 1000 - cost) // 4)
        roll = rng.randint(1, 20)
        if d['Style'] in ('hauler', 'speculator') and here['Pattern'] and roll >= 12:
            gid = rng.choice(list(trade.GOODS))
            sold = trade.sells(here, gid)
            if (sold or trade.buys(here, gid)):
                lots = rng.randint(3, 8)
                if not paired:
                    p = here['Port'][gid]
                    if sold:
                        p['Stock'] = max(0, p['Stock'] - lots)
                        p['Move'] += lots
                    else:
                        p['Room'] = max(0, p['Room'] - lots)
                        p['Move'] -= lots
                    news(state, '%s: %d lots of %s %s by the %s. The price has moved.' % (here['Name'], lots, gid, 'bought' if sold else 'sold', d['Ship']))
                    from . import news as papers, core as _core      # Doc WORK PATHS 12-07: rival traders that move prices, on the ticker
                    per = _core.data()['Trade']['MoveBySize'].get(here.get('Size') or 'small', 0.04)
                    papers.post(state, 'bell', '%s: the %s %s %d lots of %s. %s there is %s %d%%.' % (
                        here['Name'].upper(), d['Ship'], 'bought' if sold else 'sold', lots, trade.name(gid).lower(), trade.name(gid),
                        'up' if sold else 'down', max(1, int(round(per * lots * 100)))))
        elif d['Style'] == 'merc' and roll >= 15:
            news(state, '%s and the %s finished a commission near %s.' % (d['Captain'], d['Ship'], here['Name']))
        elif d['Style'] in ('pirate', 'smuggler') and roll >= 16:
            news(state, 'Dock talk at %s: the %s was seen off the lane, running dark.' % (here['Name'], d['Ship']))
        elif d['Style'] == 'hunter' and roll >= 16:
            news(state, 'The %s brought a flagged hull in to %s under her guns.' % (d['Ship'], here['Name']))
        if paired:
            r['At'] = r['Pair'][0] if (int(state['Day']) // 7) % 2 == 0 else r['Pair'][1]


def worth(state):
    """Marks, cargo at base price, and a quarter of your equity in the ship."""
    ship = state['Ship']
    cargo = sum(n * trade.good(g)['Base'] for g, n in ship['Cargo'].items())
    return state['Marks'] + cargo + max(0, shipmod.price_used(ship['Hull']) - ship['Balance']) // 4


def board(state):
    rows = [(worth(state), 'Captain %s' % state['Pc']['Name'], state['Ship']['Name'], 'you', None)]
    rows += [(r['Worth'], info(r)['Captain'], info(r)['Ship'], info(r)['Style'], r) for r in state['Rivals']]
    rows.sort(key=lambda x: -x[0])
    lines = ['THE CAPTAINS\' BOARD. Worth is marks in hand, cargo at the plain price, and a quarter of what you own of your ship.', '']
    for i, (w, cap, shp, style, r) in enumerate(rows):
        mood = '' if r is None else {-1: '  cold to you', 1: '  warm to you'}.get((r['Attitude'] >= 3) - (r['Attitude'] <= -3), '')
        if mood and reason(r):
            mood += ' (%s)' % reason(r)
        lines.append('  %2d. %-20s %-18s %-10s %10s%s' % (i + 1, cap, shp, style, core.mk(w), mood))
    return lines


def here(state):
    return [r for r in state['Rivals'] if r['At'] == state['At']]


# ---------------------------------------------------------------- attitude (backlog #12; NetRunner on SF-29)
# Dexter's rivals.json Rules: -5..+5, start 0; "MeetsYou lists what moves it. At +3 a rival offers work or help; at -3 it
# works against the player when it can; at -5 it is an enemy and says so." and "Every change of attitude is written to the
# journal with the day and the reason, so the Captains' Board can show why a rival is cold."
# What the game can see today moves it: being beaten to a dock, a hail answered, pirates beaten (the hunter's rule), a
# derelict boarded in a speculator's haunt (R03's claim). A MeetsYou entry's "attitude +N" sets the size where it gives one.

TRIGGERS = {'beat-pirate': 'you beat a pirate first', 'derelict': 'you jump her claim on a derelict'}
NEWS_EVERY = 28                       # one hail's worth of goodwill a rival a paper cycle


def by_id(state, rid):
    return next((r for r in state['Rivals'] if r['Id'] == rid), None)


def feel(state, r, delta, why):
    """Moves one rival's attitude by delta (kept to -5..+5) and remembers why. Returns the line for the log, or ''."""
    before = int(r.get('Attitude', 0))
    r['Attitude'] = max(-5, min(5, before + int(delta)))
    if r['Attitude'] == before:
        return ''
    r['Memory'] = (r.get('Memory') or [])[-5:] + [[int(state['Day']), r['Attitude'] - before, why]]
    d = info(r)
    if before < 3 <= r['Attitude']:
        news(state, 'Dock talk: Captain %s of the %s speaks well of you.' % (d['Captain'], d['Ship']))
    elif before > -3 >= r['Attitude']:
        news(state, 'Dock talk: Captain %s of the %s has your name in the log, and not kindly.' % (d['Captain'], d['Ship']))
    return '(Captain %s will remember that: %s.)' % (d['Captain'], why)


def rule_size(r, trigger):
    """The attitude change a rival's own MeetsYou line gives for a trigger, or 0 when it has none."""
    import re
    text = (info(r)['Data'].get('MeetsYou') or {}).get(TRIGGERS[trigger], '')
    found = re.search(r'attitude ([+-]\d)', text)
    return int(found.group(1)) if found else 0


def on(state, trigger, system_id=None):
    """Something happened that some rivals have a rule about. Returns the log lines."""
    out = []
    for r in state['Rivals']:
        size = rule_size(r, trigger)
        if not size or (system_id is not None and system_id not in r['Haunts']):
            continue
        why = {'beat-pirate': 'you beat pirates on their lanes', 'derelict': 'you boarded a wreck they had a claim on'}[trigger]
        out.append(feel(state, r, size, why))
    return [l for l in out if l]


def answered(state, r):
    """A hail answered and news swapped: +1, once a paper cycle a rival."""
    if int(state['Day']) - int(r.get('NewsDay', -NEWS_EVERY)) < NEWS_EVERY:
        return ''
    r['NewsDay'] = int(state['Day'])
    return feel(state, r, 1, 'you answered the hail and swapped news')


# ---------------------------------------------------------------- rival traders on your pairs (G10 2 and 6, Gandor 13:18/13:19)
# A rival works a pair ONE LOOP IN TWO (a loop is 16 days, so a visit every 32), 2 LOTS a visit, ONE GOOD of the pair:
# it buys at the source and, 8 days later, sells at the market (Gandor's sim_tradewars.py, the same clock). At most two
# rivals on a pair; the exchange says who was there; two is the signal to move, and the game says so. Taking a pair a
# rival works costs you with that rival (backlog #12). WHEN they come is NOT ruled: NetRunner's v0 below.
PAIR_FROM = 56                     # Gandor RULINGS 18:00 1b / 19:00 (1): a new captain's first 56 days are hers
PAIR_LOTS, PAIR_EVERY, PAIR_LEG, PAIR_MAX = 8, 4, 8, 2      # Gandor 13:45 RULED B: 8 lots every 4 days (measured -13.9% / -27.7%)
CYCLE = 28                # the exchange's "this cycle" (Shakespeare's two-rival line)
ARRIVE_AT = (3, 8)        # v0, NetRunner: the first rival comes when you have sold on a pair 3 times, the second at 8
PAIR_COLD = -3            # v0, NetRunner: working their pair makes a rival cold, never an enemy (the learning loop is a pair)


def pair_key(a, b):
    return '%s~%s' % tuple(sorted((a, b)))


def recs(r):
    """Every pair a crew works: its first (kept on the rival itself, as before) and the ones a new hull added (r['More'])."""
    return ([r] if r.get('Pair') else []) + list(r.get('More') or [])


def pairs_allowed(r):
    """s5.3: each new hull works one more pair: a Tern one, a Puffin two, a Skua three."""
    return 1 + {'puffin': 1, 'skua': 2}.get(r.get('Hull'), 0)


def on_pair(state, a, b):
    return [r for r in state['Rivals'] if any(pair_key(x['Pair'][0], x['Pair'][1]) == pair_key(a, b) for x in recs(r))]


def rec_on(r, a, b):
    return next((x for x in recs(r) if pair_key(x['Pair'][0], x['Pair'][1]) == pair_key(a, b)), None)


def worked(state, src, dst, gid):
    """You sold gid at dst that you bought at src. Counts the pair; at ARRIVE_AT a rival trader moves onto it."""
    seen = state.setdefault('Pairs', {})
    key = pair_key(src, dst)
    seen[key] = seen.get(key, 0) + 1
    out = state['Out']
    for r in on_pair(state, src, dst):
        if rec_on(r, src, dst)['Pair'][2] == gid and int(state['Day']) - int(r.get('PairNoted', -99)) >= 28 and r['Attitude'] > PAIR_COLD:
            r['PairNoted'] = int(state['Day'])
            if r in league(state):                          # s5.3: out-traded on its own pair for a month: -5 points
                r['Pts'] = max(0.0, float(r.get('Pts', 0)) - 5)
            line = feel(state, r, -1, 'you work their pair')
            if line:
                out.append(line)
    have = len(on_pair(state, src, dst))
    full = len(crews_at(state, src)) >= PORT_MAX or len(crews_at(state, dst)) >= PORT_MAX   # Gandor 15:00 1: no new crew through a port that has two
    early = int(state['Day']) < PAIR_FROM                  # Gandor 19:00 (1): no rival crew works her pair before day 56
    if have < PAIR_MAX and seen[key] >= ARRIVE_AT[have] and worth_a_rival(state, src, dst) and not full and not early:
        free = [r for r in state['Rivals'] if not r.get('Pair') and info(r)['Style'] in ('hauler', 'speculator')]
        grown = [r for r in state['Rivals'] if r.get('Pair') and len(recs(r)) < pairs_allowed(r) and r not in on_pair(state, src, dst)]
        if not free and grown:                          # s5.3: no free trader, but a crew with a new hull takes a second pair
            r = sorted(grown, key=lambda r: (-float(r.get('Pts', 0)), r['Id']))[0]
            r.setdefault('More', []).append({'Pair': [src, dst, gid], 'PairSince': int(state['Day']),
                                             'PairDue': int(state['Day']) + 1 + (int(r['Worth']) % 16), 'PairSells': []})
            d = info(r)
            news(state, 'Dock talk: the %s has a second run now, %s from %s to %s.' % (d['Ship'], name_of(gid), sector.get(state, src)['Name'], sector.get(state, dst)['Name']))
            out.append('Word on the exchange: the %s, Captain %s, has started working this pair too.' % (d['Ship'], d['Captain']))
            from . import news as papers
            papers.rival(state, 'The %s' % d['Ship'], '%s to %s' % (sector.get(state, src)['Name'], sector.get(state, dst)['Name']))
        if free:
            ends = {sector.get(state, src)['Name'], sector.get(state, dst)['Name']}
            near = ([r for r in free if any(set(p) == ends for p in first_pairs(r['Id']))] or      # Dexter's tradewars.json (Gandor 13:45 1)
                    [r for r in free if src in r['Haunts'] or dst in r['Haunts']] or sorted(free, key=lambda r: sector.distance(state, r['At'], src)))
            r = near[0]
            r['Pair'] = [src, dst, gid]
            r['PairSince'] = int(state['Day'])
            r['PairDue'] = int(state['Day']) + 1 + (int(r['Worth']) % 16)     # a hash of its purse, never the dice
            d = info(r)
            news(state, 'Dock talk: the %s has started running %s from %s to %s.' % (d['Ship'], name_of(gid), sector.get(state, src)['Name'], sector.get(state, dst)['Name']))
            out.append('Word on the exchange: the %s, Captain %s, has started working this pair.' % (d['Ship'], d['Captain']))
            from . import news as papers                # owner 18:03: the Low Word prints it (rivals has its own news())
            papers.rival(state, 'The %s' % d['Ship'], '%s to %s' % (sector.get(state, src)['Name'], sector.get(state, dst)['Name']))
            if have + 1 >= PAIR_MAX:                    # Shakespeare's nudge (push-G10-scenes.md 3, "the game says so")
                out.append('%s> The log has two other ships on this pair this cycle, Captain. The log has two ships taking from it. The log will have the price lower by the next call.' % state['Ship']['Name'])


def first_pairs(rid):
    """The pairs Dexter's tradewars.json gives a rival to work first, by system name (data/tradewars.json; none if absent)."""
    try:
        rows = core.by_file('tradewars.json').get('Rivals', [])
    except (OSError, ValueError):
        return []
    ren = core.data()['Renames']['Systems']
    for row in rows:
        if row['Id'] == rid:
            return [[ren.get(n, n) for n in w['Pair']] for w in row.get('Works', [])]
    return []


RIVAL_FROM_DAY = 56          # Gandor 14:18 (1): no rival works any pair before the first payment
WORTH_RT = 2500              # ... and only a pair worth 400 mk a day to a lone trader: NetRunner measured all 35 (14:30),
                             # and a round trip of 2,500 a lot or more is exactly where 400 a day falls


def worth_a_rival(state, src, dst):
    """Gandor 14:18 (1): rivals go where the money is. A pair in Dexter's tradewars.json worth 400 a day or more
    (NetRunner's measure: round trip 2,500 a lot or more; Dolan-Slag and Slag-the Pits today; the tutorial pair is
    not listed), from day 56."""
    if int(state['Day']) < RIVAL_FROM_DAY:
        return False
    names = {sector.get(state, src)['Name'], sector.get(state, dst)['Name']}
    tw = core.by_file('tradewars.json') if os.path.exists(os.path.join(core.ROOT, 'data', 'tradewars.json')) else {}
    for row in tw.get('Pairs', []) + tw.get('Open', []):
        if set(row['Pair']) == names:
            return row.get('RoundTripPerLot', 0) >= WORTH_RT
    return False


def name_of(gid):
    return trade.name(gid).lower()


def _left(p, n, ago):
    """What is left today of n lots moved ago days back: the port has refilled (trade.tick) since."""
    return max(0, n - int(p['Cap'] * trade.rules()['Price']['refill_share_of_cap_per_day'] * ago))


PORT_MAX = 2              # Gandor 14:43 1: at most two rivals drain any one port, whatever pairs run through it


def crews_at(state, port_id):
    """The rivals working a pair through this port, first come first (the day each took its pair, then its id)."""
    return sorted((r for r in state['Rivals'] if any(port_id in x['Pair'][:2] for x in recs(r))),
                  key=lambda r: (int(r.get('PairSince', 0)), r['Id']))


def drains(state, r, port_id):
    return r in crews_at(state, port_id)[:PORT_MAX]


def _buy(state, r, when, rec=None):
    src, dst, gid = (rec or r)['Pair']
    if not drains(state, r, src):
        return                                        # a third crew through this port finds nothing left to take
    s = sector.get(state, src)
    p = s['Port'][gid]
    n = min(PAIR_LOTS, p['Stock'])
    left = _left(p, n, int(state['Day']) - when)
    p['Stock'] -= left
    p['Move'] += left
    s['Wake'] = [x for x in (s.get('Wake') or []) if x[0] > when - CYCLE] + [[when, info(r)['Ship'], n, gid, 'bought']]   # a cycle of chalk


def _sell(state, r, when, rec=None):
    src, dst, gid = (rec or r)['Pair']
    if not drains(state, r, dst):
        return
    m = sector.get(state, dst)
    q = m['Port'][gid]
    k = min(PAIR_LOTS, q['Room'])
    left = _left(q, k, int(state['Day']) - when)
    q['Room'] -= left
    q['Move'] -= left
    m['Wake'] = [x for x in (m.get('Wake') or []) if x[0] > when - CYCLE] + [[when, info(r)['Ship'], k, gid, 'sold']]   # a cycle of chalk


def work_pairs(state):
    """Every rival on a pair does what fell due since it was last asked: buys at the source every PAIR_EVERY days and
    sells each load at the market PAIR_LEG days after its buy. With B (every 4, a leg of 8) two loads are on the way at
    once, so the sells wait in a list. Each move is applied as it stands today, after the port's own refill since."""
    day = int(state['Day'])
    for r in state['Rivals']:
        for rec in recs(r):
            sells = [int(d) for d in (rec.get('PairSells') or [])]
            if rec.get('PairSell'):                    # a save from before B kept one sell
                sells.append(int(rec.pop('PairSell')))
            rec.pop('PairSell', None)
            events = [(d, 'sell') for d in sells]
            while int(rec['PairDue']) <= day:
                events += [(int(rec['PairDue']), 'buy'), (int(rec['PairDue']) + PAIR_LEG, 'sell')]
                rec['PairDue'] = int(rec['PairDue']) + PAIR_EVERY
            rec['PairSells'] = []
            for when, what in sorted(events):
                if when > day:
                    rec['PairSells'].append(when)
                elif what == 'buy':
                    _buy(state, r, when, rec)
                else:
                    _sell(state, r, when, rec)


LATE_DAYS, LATE_IN = 4, 3          # Gandor 13:45 5: a rival who worked your pair here in the last 4 days is met on a 1 in 3


def late_here(state, here):
    """Landing: the rival whose chalk at this port is under 4 days old, if any (the latest first)."""
    best = None
    for day, ship, n, gid, way in here.get('Wake', []):
        if int(state['Day']) - int(day) <= LATE_DAYS:
            r = next((x for x in state['Rivals'] if info(x)['Ship'] == ship and any(here['Id'] in y['Pair'][:2] for y in recs(x))), None)
            if r is not None and (best is None or day >= best[1]):
                best = (r, day)
    return best


def meet_late(state, here):
    """On a 1 in 3, the rival on your pair is at this port when you land: scene G3. Returns the scene or None."""
    found = late_here(state, here)
    if not found or rng.randint(1, LATE_IN) != 1:
        return None
    r, day = found
    state['Met'] = r['Id']
    from . import life
    life.once(state, 'met:' + r['Id'], 'Met Captain %s of the %s, at %s.' % (info(r)['Captain'], info(r)['Ship'], here['Name']))
    ago = int(state['Day']) - int(day)
    state['MetAgo'] = 'today' if ago == 0 else 'yesterday' if ago == 1 else '%d days ago' % ago
    return 'late:g3'


def drink(state):
    """Buy them a drink: +1, once a cycle; they tell you, true, the richest pair nobody works this cycle."""
    r, out = by_id(state, state.get('Met')), state['Out']
    if r is None:
        return
    d = info(r)
    if int(state['Day']) - int(r.get('DrinkDay', -CYCLE)) >= CYCLE:
        r['DrinkDay'] = int(state['Day'])
        line = feel(state, r, 1, 'you bought a drink and listened')
        if line:
            out.append(line)
    tip = open_pair(state)
    out.append('%s> "%s"' % (d['Captain'], ('Nobody is working %s and %s this cycle. Not yet.' % tip) if tip else 'Every pair worth the fuel has a crew on it. Good luck.'))


def open_pair(state):
    """The richest of tradewars.json's pairs with no crew on it, by name; None if none."""
    try:
        pairs = core.by_file('tradewars.json').get('Pairs', [])
    except (OSError, ValueError):
        return None
    names = {s['Name']: s['Id'] for s in state['Sector']['Systems']}
    ren = core.data()['Renames']['Systems']
    for p in sorted(pairs, key=lambda p: -int(p.get('RoundTripPerLot', 0))):
        a, b = (ren.get(n, n) for n in p['Pair'])
        if a in names and b in names and not on_pair(state, names[a], names[b]):
            return (a, b)
    return None


def racing(state):
    r = by_id(state, state.get('Met'))
    if r is not None:
        if 'racing-' + r['Id'] not in state['Flags']:
            state['Flags'].append('racing-' + r['Id'])
        line = feel(state, r, -1, 'you said you would be early')
        if line:
            state['Out'].append(line)


def reason(r):
    """The last remembered reason in the direction the rival leans, for the Captains' Board."""
    sign = 1 if r['Attitude'] > 0 else -1
    for day, delta, why in reversed(r.get('Memory') or []):
        if (delta > 0) == (sign > 0):
            return 'day %d, %s' % (day, why)
    return ''


def meet(state, system_id):
    """Who you meet when the arrival roll says a rival: one whose Haunts include this system, else the nearest."""
    pool = [r for r in state['Rivals'] if system_id in r['Haunts']] or sorted(state['Rivals'], key=lambda r: sector.distance(state, r['At'], system_id))[:3]
    r = rng.choice(pool)
    r['At'] = system_id
    return r


def hail(r):
    w = info(r)['Words']
    key = 'Enemy' if r['Attitude'] <= -5 else 'Cold' if r['Attitude'] <= -3 else 'Warm' if r['Attitude'] >= 3 else 'First'
    return w.get(key) or w.get('First', '')

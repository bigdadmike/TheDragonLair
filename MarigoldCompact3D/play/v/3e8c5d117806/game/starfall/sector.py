"""sector.py - the Tailings: Dexter's chart of forty systems (data/sector.json), read as delivered.
One hex is one reach. A span drive rated N crosses up to N reaches in one seven-day transit."""
import copy
import functools
import json
import re
import os

from . import core, rng

_CHART = {}
HALLS = ('hub', 'market', 'depot', 'haven')      # where commissions are posted (Doc v0)


def chart_data():
    if not _CHART:
        with open(os.path.join(core.ROOT, 'data', 'sector.json'), encoding='utf-8') as h:
            _CHART.update(json.load(h))
    return _CHART


def _trade():
    return core.by_file('trade.json')


def danger(s):
    """Gandor's rule (mail 2026-11-30 16:27): by holder, by law, by hub, by port; the Shoal is 5."""
    rule = core.data()['Danger']
    if s['Name'] in rule['Set']:
        return rule['Set'][s['Name']]
    holder = s['Holder'].split('/')[0]
    law = s['Profile']['Law']
    d = rule['Base'].get(holder, 3) + (1 if law <= 1 else 0) - (1 if law >= 4 else 0) - (1 if s.get('Hub') else 0) + (0 if s.get('Port') else 1)
    return max(0, min(5, d))


# ---------------------------------------------------------------- a NEW TAIL from a seed (owner 13:40)
# "the star map should be random and have a seed, we can have our story ports be static, and some necessary quest line
# ones be static, the idea is they could just play for that trade feeling". The STATIC set keeps its hexes; every other
# world keeps its own name, holder, port and words but lands somewhere new, near its own holder's worlds. Reaches are
# worked out from the hexes. Doc's draft static set (13:46), Gandor's R1 replaces it.
STATIC = ('S01', 'S02', 'S03', 'S04', 'S10', 'S11', 'S13', 'S14', 'S26', 'S28', 'S31', 'S32', 'S37', 'S39', 'S40')   # Gandor GM-DESIGN 1.2: fifteen, with Redlamp
EDGE = ('S39', 'S40')                     # the far edge stays out of a starting drive's reach (Gandor 13:45, item 3.4)
COLS, ROWS = 13, 9
COL0 = 2                                  # SF-97 (Dexter REV-03): the 13x9 axial chart frame spans visual X = q + 0.5*r in [2.0 .. 14.5]
KEEP_LINKS = ()                           # SF-97: Anchorhold [5, 4] and Orrery [6, 3] are 1-reach axial neighbours naturally


def hex_xy(hx):
    """Pointy-top axial [q, r] -> screen chart coordinates (X, Y)."""
    q, r = hx
    return q + 0.5 * r, r


def hex_grid():
    """All (q, r) cells in the 13x9 rectangular pointy-top axial chart frame."""
    return [(col - (r // 2), r) for col in range(COL0, COL0 + COLS) for r in range(ROWS)]


def hex_dist(a, b):
    """Axial hex distance for [q, r] coordinates: max(|dq|, |dr|, |dq + dr|)."""
    return _hd(a[0], a[1], b[0], b[1])


@functools.lru_cache(maxsize=None)
def _hd(q1, r1, q2, r2):
    dq, dr = q1 - q2, r1 - r2
    return max(abs(dq), abs(dr), abs(dq + dr))


def _connected(systems):
    inner = [s for s in systems if s['Id'] not in EDGE]
    seen, edge = {inner[0]['Id']}, [inner[0]]
    while edge:
        nxt = []
        for s in edge:
            for t in inner:
                if t['Id'] not in seen and hex_dist(s['Hex'], t['Hex']) == 1:
                    seen.add(t['Id'])
                    nxt.append(t)
        edge = nxt
    return len(seen) == len(inner)


def trade_pairs(systems):
    """One-reach trade pairs: a seller of a bulk good one reach from a buyer of it (Gandor 1.6)."""
    n = 0
    for a in systems:
        pa = pattern(a['Port']) if a.get('Port') else None
        for b in systems:
            pb = pattern(b['Port']) if b.get('Port') else None
            if pa and pb and a is not b and hex_dist(a['Hex'], b['Hex']) == 1:
                n += sum(1 for g in pa['Sells'] if pa['Sells'][g] is not None and pb['Buys'].get(g) is not None)
    return n


def _keep(systems):
    """Gandor 1.6: a yard and a second hub within reach 3 of Anchorhold, and 8 or more one-reach trade pairs."""
    home = next(s for s in systems if s['Id'] == 'S01')
    near = [s for s in systems if s is not home and hex_dist(s['Hex'], home['Hex']) <= 3]
    return any(s['Port'] == 'yard' for s in near) and any(s['Port'] == 'hub' for s in near) and trade_pairs(systems) >= 8


def random_tail(seed):
    """The chart's forty worlds, the static set where they are, the rest placed by this seed. Own dice, so the game's
    stream is untouched; the same seed always gives the same Tail."""
    import random
    base = copy.deepcopy(chart_data()['Systems'])
    for attempt in range(200):
        r = random.Random('%s:%d' % (seed, attempt))
        fixed = [s for s in base if s['Id'] in STATIC]
        cards = [s for s in base if s['Id'] not in STATIC]
        taken = {tuple(s['Hex']) for s in fixed}
        grid = hex_grid()
        near_edge = {h for h in grid for e in fixed if e['Id'] in EDGE and hex_dist(h, e['Hex']) == 1}
        free = [h for h in grid if h not in taken and h not in near_edge]
        placed = list(fixed)
        blocs = {}
        for s in cards:
            blocs.setdefault(s['Holder'].split('/')[0], []).append(s)
        order = sorted(blocs)
        r.shuffle(order)
        for b in order:
            members = [s for s in placed if s['Holder'].split('/')[0] == b]
            for s in blocs[b]:
                cand = [h for h in free if any(hex_dist(h, p['Hex']) == 1 for p in placed if p['Id'] not in EDGE)]
                if not cand:
                    break
                home = members or [r.choice([p for p in placed if p['Id'] not in EDGE])]
                h = min(cand, key=lambda h: min(hex_dist(h, m['Hex']) for m in home) + r.random() * 1.5)
                s['Hex'] = list(h)
                free.remove(h)
                placed.append(s)
                members.append(s)
        if len(placed) != len(base) or not _connected(placed):
            continue
        for s in placed:
            s['Reaches'] = {str(n): sorted(t['Name'] for t in placed if t is not s and hex_dist(s['Hex'], t['Hex']) == n) for n in (1, 2, 3)}
        byid = {s['Id']: s for s in placed}
        for a, b in KEEP_LINKS:                             # Dexter 14:09: the chart's own hand-made link between two static worlds
            A, B = byid[a], byid[b]
            for x, y in ((A, B), (B, A)):
                for n in ('2', '3'):
                    if y['Name'] in x['Reaches'][n]:
                        x['Reaches'][n].remove(y['Name'])
                if y['Name'] not in x['Reaches']['1']:
                    x['Reaches']['1'] = sorted(x['Reaches']['1'] + [y['Name']])
        if all(s['Reaches']['2'] for s in placed if s['Id'] in EDGE) and _keep(placed):
            return sorted(placed, key=lambda s: s['Id'])
    return copy.deepcopy(chart_data()['Systems'])           # no good Tail in 200 tries: the charted one


def generate(tail=None):
    """The sector for a new game: the charted Tail, or a new one from a seed; each port's stock set by this game's dice."""
    src = random_tail(tail) if tail else chart_data()['Systems']
    ren = core.data()['Renames']['Systems']
    ids = {s['Name']: s['Id'] for s in src}
    systems = []
    for s in src:
        q, r = s['Hex']
        sx, sy = hex_xy((q, r))
        t = {'Id': s['Id'], 'Name': ren.get(s['Name'], s['Name']), 'Hex': [q, r], 'X': sx, 'Y': sy, 'Faction': s['Holder'].split('/')[0], 'Holders': s['Holder'],
             'Pattern': s['Port'], 'Size': s['PortSize'], 'Law': s['Profile']['Law'], 'Gas': bool(s['GasGiant']), 'Seat': bool(s.get('Hub')),
             'Danger': s['Danger'] if 'Danger' in s else danger(s), 'Line': re.sub(r'\s*\((?:Was|Not) [^)]*\)', '', _renamed(s.get('Line', ''), ren)),   # a maker's note in brackets is not for the player
             'Type': s.get('Type', ''),
             'Reach': {n: [ids[x] for x in names] for n, names in s['Reaches'].items()}, 'Note': s.get('Note', '')}
        t['Links'] = t['Reach'].get('1', [])
        t['Hall'] = bool(t['Pattern']) and (t['Pattern'] in HALLS or t['Faction'] in core.data()['Commissions']['PostAlso'])
        t['Yard'] = t['Pattern'] in ('yard', 'hub')
        t['Port'] = new_port(t) if t['Pattern'] else {}
        systems.append(t)
    home = ids['Anchorhold']
    return {'Systems': systems, 'Home': home, 'Tail': tail, 'Axial': True}


def player_line(s, ren=None):
    """A world's line as the player reads it: renamed, and a maker's note in brackets taken out."""
    ren = core.data()['Renames']['Systems'] if ren is None else ren
    return re.sub(r'\s*\((?:Was|Not) [^)]*\)', '', _renamed(s.get('Line', ''), ren))


def refresh_words(state):
    """SF-27 (Gandor 10:31): a save carries its chart's words; on load they are read again from the chart, so a line we
    fix reaches games already started. Words only: nothing the dice set is touched."""
    src = {s['Id']: s for s in chart_data()['Systems']}
    for t in (state.get('Sector') or {}).get('Systems', []):
        s = src.get(t['Id'])
        if s:
            t['Line'] = player_line(s)
            t['Note'] = s.get('Note', '')


def migrate_hexes(state):
    """SF-97 / GEM-84 (Dexter REV-03): align loaded saves to axial coordinates without touching RNG, port stocks, or state['At'].
    - Charted Tail saves (no Tail seed): Reach/Links were always sector.json's axial reaches, while X/Y used offset rows;
      restore canonical axial Hex and (X, Y) = hex_xy(Hex) so Vantage/Orrery/Anchorhold sit on their true hexes.
    - Legacy seeded Tail saves (Tail set, not yet Axial): Reach/Links were computed from odd-r offset (col, row);
      convert each system's saved (X, Y) -> odd-r (col, row) -> equivalent axial [q, r] = [col - (row - (row & 1)) // 2, row]
      so Hex, (X, Y), and existing Reach/Links agree 100% without stranding the ship or breaking open routes."""
    sec = state.get('Sector')
    if not sec or not sec.get('Systems'):
        return
    if sec.get('Axial'):
        for t in sec['Systems']:
            if 'Hex' in t:
                t['X'], t['Y'] = hex_xy(t['Hex'])
        return
    if not sec.get('Tail'):
        src = {s['Id']: s for s in chart_data()['Systems']}
        for t in sec['Systems']:
            s = src.get(t['Id'])
            if s:
                t['Hex'] = list(s['Hex'])
                t['X'], t['Y'] = hex_xy(s['Hex'])
    else:
        for t in sec['Systems']:
            row = int(round(t.get('Y', 0)))
            col = int(round(float(t.get('X', 0.0)) - (0.5 if row % 2 else 0.0)))
            q = col - (row - (row & 1)) // 2
            t['Hex'] = [q, row]
            t['X'], t['Y'] = hex_xy(t['Hex'])
    sec['Axial'] = True


def _renamed(text, ren):
    for old, new in ren.items():
        text = text.replace(old, new)
    return text


def pattern(ident):
    for p in _trade()['PortPatterns']:
        if p['Id'] == ident:
            return p
    return None


def tech(sid):
    """A world's Tech, from the chart's profile (a random Tail keeps each world's own); 0 when the chart has none."""
    return next((int(x.get('Profile', {}).get('Tech', 0)) for x in chart_data()['Systems'] if x['Id'] == sid), 0)


def _bulk(gid):
    return next((g for g in _trade()['Bulk'] if g['Id'] == gid), {})


def sells_good(s, gid):
    """Does this port sell the good? Its pattern says (trade.json); a good can also ask for the world's Tech (Gandor s18.1:
    electronics are made only at a hub of Tech 4 or better)."""
    if not s.get('Pattern') or pattern(s['Pattern'])['Sells'].get(gid) is None:
        return False
    need = (_bulk(gid).get('Rules') or {}).get('SellsNeedTech', {}).get(s['Pattern'])
    return not need or tech(s['Id']) >= int(need)


def buys_good(s, gid):
    """Does this port buy the good? Its pattern says; a GREY good (munitions, Gandor s18.1) finds no buyer at Law 4 or more."""
    if not s.get('Pattern') or pattern(s['Pattern'])['Buys'].get(gid) is None:
        return False
    grey = (_bulk(gid).get('Rules') or {}).get('Grey')
    return not grey or int(s.get('Law', 0)) < int(grey.get('NoBuyerAtLaw', grey['AtLaw']))


def new_port(s):
    """Per good: Stock (lots it will sell), Room (lots it will buy), Move (net lots bought here; each moves the price 4 percent)."""
    pat = pattern(s['Pattern'])
    cap = pat['StockCap'][s['Size'] or 'small']
    port = {}
    for g in _trade()['Bulk']:
        sells, buys = sells_good(s, g['Id']), buys_good(s, g['Id'])
        port[g['Id']] = {'Cap': cap, 'Stock': rng.randint(cap // 2, cap) if sells else 0, 'Room': rng.randint(cap // 2, cap) if buys else 0,
                         'Move': 0}
    return port


def ensure_ports(state):
    """Gandor s18.1 (NetRunner): a save made before the five new bulk goods gets them at every port, half stocked and with
    half the room, and no dice (the save's stream stays as it was)."""
    for s in (state.get('Sector') or {}).get('Systems', []):
        if not s.get('Pattern'):
            continue
        cap = pattern(s['Pattern'])['StockCap'][s['Size'] or 'small']
        for g in _trade()['Bulk']:
            if g['Id'] not in s['Port']:
                s['Port'][g['Id']] = {'Cap': cap, 'Stock': cap // 2 if sells_good(s, g['Id']) else 0,
                                      'Room': cap // 2 if buys_good(s, g['Id']) else 0, 'Move': 0}


_INDEX = {}      # OPT-01 (NetRunner): one id -> system map for the sector in play, rebuilt when the list changes


def get(state, ident):
    if 'Index' in state:
        return state['Index'][ident]
    systems = state['Sector']['Systems']
    if _INDEX.get('list') is not systems or _INDEX.get('n') != len(systems):
        _INDEX.update(list=systems, n=len(systems), map={s['Id']: s for s in systems})
    s = _INDEX['map'].get(ident)
    if s is None or s['Id'] != ident:          # an Id changed under us: look the slow way and rebuild next time
        _INDEX.clear()
        return _find(state, ident)
    return s


def _find(state, ident):
    for s in state['Sector']['Systems']:
        if s['Id'] == ident:
            return s
    raise KeyError(ident)


def here(state):
    return get(state, state['At'])


def reach(state, span):
    """Systems the ship can reach in one transit: {id: reaches}."""
    out = {}
    h = here(state)
    for n in range(1, int(span) + 1):
        for i in h['Reach'].get(str(n), []):
            out.setdefault(i, n)
    return out


_HOPS = {}       # OPT-01 (NetRunner): hops from one system to all the others, per sector (Links never change after generate)


def distance(state, a, b):
    """Reaches between two systems, by hops of one."""
    systems = state['Sector']['Systems']
    if _HOPS.get('list') is not systems or _HOPS.get('n') != len(systems):
        _HOPS.clear()
        _HOPS.update(list=systems, n=len(systems), from_={})
    hops = _HOPS['from_'].get(a)
    if hops is None:
        hops, edge, n = {a: 0}, [a], 0
        while edge:
            nxt = []
            for i in edge:
                for j in get(state, i)['Links']:
                    if j not in hops:
                        hops[j] = n + 1
                        nxt.append(j)
            edge, n = nxt, n + 1
        _HOPS['from_'][a] = hops
    return hops.get(b, 9)

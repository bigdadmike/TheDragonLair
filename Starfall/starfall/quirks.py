"""quirks.py - ship quirks (Doc SF-18; BACKLOG-Starfall #11; Dexter's twenty slots in data/ships.json Quirks, G3 9: Shakespeare's
names and words, Dexter's prices, Gandor checks).

The Marigold comes with her own three (TheMarigoldsOwn); a used hull from a yard comes with one (Used.quirks), drawn when
you sign. A quirk is on the ship's sheet with its words, and has its card. What each one does, where it does it:

  cold-start   leaving port: Engineer DC 10 or lose a day                         travel.depart
  thirsty      a span burns 1.2 spans of fuel (the fifth part is carried over)    travel.depart
  sips-fuel    a span burns 0.8 (every fifth span is free)                       travel.depart
  false-bulkhead  customs on specialty goods at DC -4                             specialty.on_land
  loud-drive / quiet-drive  arrival roll +1 / -1                                  travel._event
  sticky-turret  the first shot of every fight at -2                              shipfight.act
  good-bones / tired-frame  hull +3 / -3 (tired: a hull point repairs at 400)     when she gets it; ship.repair_price
  old-charts   Astrogation +2 into one group's worlds, -1 into the rest            travel.depart
  hard-luck-ship  crew ask 10% more to sign                                       ship.recruits
  proper-galley / leaky-seals  life support 170 / 180 a head, not 150            ship.cycle_cost
  extra-mount  a turret more, agility -1                                          when she gets it
  long-legs    the plot rolled with advantage (a failed plot is rolled again)     travel.depart
Not wired yet (each needs words or a ruling): stubborn-computer (no Computers check exists yet), lucky-ship (the reroll),
prior-owner (which two groups), fast-loader (no two-day port call exists), old-lien (Shakespeare's scene).
The scale (Dexter): no Effect is worth more than one skill rank or 3,000 mk.
"""
from . import core, rng

WIRED = {'cold-start', 'thirsty', 'sips-fuel', 'false-bulkhead', 'loud-drive', 'quiet-drive', 'sticky-turret', 'good-bones',
         'tired-frame', 'old-charts', 'hard-luck-ship', 'proper-galley', 'leaky-seals', 'extra-mount', 'long-legs',
         'old-lien'}         # SF-22: Shakespeare's scene (data/modules/lien.json) fires it
CHARTS_GROUP = 'HA'          # MINE (Gandor to rule): the Marigold's old charts are Halden's - Kerr flew the Free Worlds


def _q():
    return core.by_file('ships.json').get('Quirks', {})


def slots():
    return {s['Id']: s for s in _q().get('Slots', [])}


def tags(ship):
    s = slots()
    return [s[i]['Tag'] for i in ship.get('Quirks', []) if i in s]


def has(state_or_ship, tag):
    ship = state_or_ship.get('Ship', state_or_ship) if isinstance(state_or_ship, dict) else {}
    return tag in tags(ship)


def give(ship, qid):
    """A quirk joins the ship; the two that change her build change it now."""
    if qid in ship.setdefault('Quirks', []) or qid not in slots():
        return
    ship['Quirks'].append(qid)
    tag = slots()[qid]['Tag']
    if tag in ('good-bones', 'tired-frame'):
        d = 3 if tag == 'good-bones' else -3
        ship['MaxHp'] = max(1, ship['MaxHp'] + d)
        ship['Hp'] = max(1, min(ship['MaxHp'], ship['Hp'] + d))
    if tag == 'extra-mount':
        ship['Turrets'] += 1
        ship['Agility'] -= 1
    if tag == 'old-charts':
        ship.setdefault('ChartsGroup', CHARTS_GROUP)


def marigold(ship):
    for qid in _q().get('TheMarigoldsOwn', []):
        give(ship, qid)


def used(ship):
    """A used hull's one quirk (Used.quirks), drawn when you sign. Returns its slot."""
    n = int(core.by_file('ships.json').get('Used', {}).get('quirks', 1))
    got = []
    for _ in range(n):
        free = [i for i in sorted(slots()) if i not in ship.get('Quirks', []) and slots()[i]['Tag'] in WIRED - {'old-lien'}]   # NetRunner 09:54;
        # the old lien is the Marigold's own story (a Home Fleet packet), never a yard's
        if free:
            qid = rng.choice(free)
            give(ship, qid)
            got.append(slots()[qid])
    return got


def ensure(state):
    """An older save: the Marigold gets her own three once (looks at nothing else)."""
    ship = state.get('Ship')
    if ship and 'Quirks' not in ship:
        ship['Quirks'] = []
        if ship.get('Hull') == 'tern' and not state.get('Traded'):
            marigold(ship)


def fuel_after_span(state):
    """thirsty / sips-fuel: the tenths carried over between spans. Returns a line or None."""
    ship = state['Ship']
    d = 0.2 if has(state, 'thirsty') else (-0.2 if has(state, 'sips-fuel') else 0)
    if not d:
        return None
    ship['FuelFrac'] = round(ship.get('FuelFrac', 0.0) + d, 2)
    if ship['FuelFrac'] >= 1:
        ship['FuelFrac'] -= 1
        ship['Fuel'] = max(0, ship['Fuel'] - 1)
        return 'Her drive drinks: a span\'s fuel more than the book says, over the last five.'
    if ship['FuelFrac'] <= -1:
        if ship['Fuel'] < ship['MaxFuel']:
            ship['FuelFrac'] += 1
            ship['Fuel'] += 1
            return 'She sips: the last five spans saved a whole span of fuel.'
        ship['FuelFrac'] = -1.0           # Gandor 10:27: with full tanks the saving waits, as a credit of up to one span
    return None


def plot_mod(state, dest):
    if not has(state, 'old-charts'):
        return []
    g = state['Ship'].get('ChartsGroup', CHARTS_GROUP)
    return [(2, 'her old charts')] if dest.get('Faction') == g else [(-1, 'her old charts are wrong here')]


def arrival_mod(state):
    return 1 if has(state, 'loud-drive') else (-1 if has(state, 'quiet-drive') else 0)


def life_head(state, base):
    if has(state, 'leaky-seals'):
        return 180
    if has(state, 'proper-galley'):
        return 170
    return base


def lines(ship):
    """For the ship's sheet."""
    s = slots()
    out = []
    for i in ship.get('Quirks', []):
        if i in s:
            q = s[i]
            whose = ''
            if q['Tag'] == 'old-charts':
                g = core.group(ship.get('ChartsGroup', CHARTS_GROUP)) or {}
                n = g.get('Name', 'somebody'); whose = ' Hers are %s.' % (n + ("'" if n.endswith('s') else "'s"))
            if q['Tag'] not in WIRED:
                continue                                    # Gandor 09:54 (G6): promise only what the engine keeps
            out.append('    %s: %s%s' % (q['Name'], q['Effect'], whose))
    return out

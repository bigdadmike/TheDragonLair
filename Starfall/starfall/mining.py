"""mining.py - MINING (owner 18:09 "we will need to add mining, and such, more tradewars stuff"; Gandor RULINGS 18:20 item 1
and 19:00 (Dexter's knobs); Shakespeare's mining-and-salvage-lines.md, 883a77b3; NetRunner 2026-12-02).

THE GEAR: a DRILL AND REFINERY, a ship node of the tech tree (tier 1, 15,000, 14 days). Fitted at a yard or hub, it takes
  one lot of the hold for good.
WHERE: every portless system has a rock; half the systems with a mine port have a belt (by a hash of the seed). A rock
  holds 2d6 lots (rolled when she first works it); then it is spent.
A CHARTER ROCK (in a Charter system) needs a PERMIT: 500 at a Charter port's office, Admin EASY (8). Without one, on 1 in
  6 a try the Charter notices: law -1.
A TRY: 2 DAYS (19:00) and a quarter of a span's fuel.
  CLOSE, ONCE A ROCK (19:00): Pilot STANDARD (12). A miss spends the try; the next try closes again.
  CUT: Engineer STANDARD (12): 1d3 lots of ore (19:00), +1 for each 5 over the DC, into the free hold (and no more than the
  rock has left). A NATURAL 1 is a COLLAPSE: 1d6 hull, or a system DAMAGED (even odds).
  At danger 3+, on 1 in 6 a try, a CLAIM-JUMPER: a ship comes round the rock with her guns out (a fight, on the ladder).
  RARE (a natural 20 on the cut): a lot of RARE METALS (the specialty good 'raremetals') instead of ore, if a lot is free.
  1 in 100 a try that cuts: an OLD THING, a lot of RELICS (the specialty good 'relics'; Starfall has no shards to give).
NOT BUILT: the outpost as a DEPOT (ore sold to your own outpost).
State: state['Rocks'][system id] = {'Left', 'Closed'}; state['Permits'] = [system ids]; ship['FuelQ'] = quarters burned."""
import zlib

from . import core, dice, rng, sector, trade

DRILL = 'drill'
DAYS = 2
STANDARD, EASY = 12, 8
PERMIT = 500
NOTICE_IN, JUMPER_IN = 6, 6
OLD_IN = 100
BONUS_EVERY = 5


def _hash(state, *parts):
    return zlib.crc32((':'.join([str(state.get('Seed', 0))] + [str(p) for p in parts])).encode('utf-8'))


def kind(state, system):
    """'rock', 'belt' or None."""
    if not system.get('Pattern'):
        return 'rock'
    if system.get('Pattern') == 'mine' and _hash(state, 'belt', system['Id']) % 2 == 0:
        return 'belt'
    return None


def geared(state):
    from . import tech
    return tech.has(state, DRILL)


def rock(state, system):
    rocks = state.setdefault('Rocks', {})
    if system['Id'] not in rocks:
        rocks[system['Id']] = {'Left': rng.randint(1, 6) + rng.randint(1, 6), 'Closed': False}
    return rocks[system['Id']]


def charter(system):
    return system.get('Faction') == 'CH'


def permitted(state, system):
    return system['Id'] in state.get('Permits', [])


def _parts(state, who, skill):
    parts = core.skill_parts(who, skill)
    if state.get('Difficulty') == 'story':
        parts.append((2, 'story setting'))
    return parts


def options(state, system):
    """At a rock or a belt, with the gear: the try, with its odds. At a Charter port: the permits."""
    out = []
    k = kind(state, system)
    if k and geared(state):
        r = state.get('Rocks', {}).get(system['Id'])
        if r and r['Left'] <= 0:
            return out
        if trade.free_holds(state) <= 0:                 # a full hold: nowhere to put it (hand play)
            return out
        pilot, eng = trade.best(state, 'Pilot'), trade.best(state, 'Engineer')
        close = '' if (r and r['Closed']) else 'Pilot %d%% to close, then ' % dice.odds(_parts(state, pilot, 'Pilot'), STANDARD)
        warn = ' No permit: 1 in 6 the Charter notices.' if charter(system) and not permitted(state, system) else ''
        out.append(('Mine the %s. (%d days, a quarter span of fuel; %sEngineer %d%% to cut 1d3 lots%s)%s' % (
            k, DAYS, close, dice.odds(_parts(state, eng, 'Engineer'), STANDARD), ', %d left' % r['Left'] if r else '', warn), 'mine'))
    if system.get('Pattern') and charter(system) and geared(state):
        rocks = [s for s in state['Sector']['Systems'] if charter(s) and kind(state, s) and s['Id'] not in state.get('Permits', [])]
        if rocks:
            out.append(('Buy a mining permit for the Charter\'s rocks. (%s; Admin %d%%)' % (
                core.mk(PERMIT), dice.odds(_parts(state, state['Pc'], 'Admin'), EASY)), 'permit'))
    return out


def permit(state):
    out = state['Out']
    if state['Marks'] < PERMIT:
        out.append('The office wants %s for a permit.' % core.mk(PERMIT))
        return
    if not core.check(state, 'Admin', EASY, 'the permit forms'):
        out.append('The clerk finds a box you did not tick. Come back tomorrow.')
        return
    state['Marks'] -= PERMIT
    rocks = [s['Id'] for s in state['Sector']['Systems'] if charter(s) and kind(state, s)]
    state.setdefault('Permits', [])
    state['Permits'] = sorted(set(state['Permits']) | set(rocks))
    out.append('Permit stamped: %s. Every Charter rock and belt is yours to work.' % core.mk(PERMIT))


def _burn(state):
    ship = state['Ship']
    ship['FuelQ'] = int(ship.get('FuelQ', 0)) + 1
    if ship['FuelQ'] >= 4:
        ship['FuelQ'] -= 4
        ship['Fuel'] = max(0, ship['Fuel'] - 1)


def mine(state, system):
    """One try. Writes to Out; may start a fight (a claim-jumper)."""
    out, ship = state['Out'], state['Ship']
    k = kind(state, system)
    if not k or not geared(state):
        return
    if ship['Fuel'] <= 0 and not ship.get('FuelQ'):
        out.append('The tanks are dry. Not even a quarter span to hold her on the rock.')
        return
    r = rock(state, system)
    if r['Left'] <= 0:
        out.append('%s is cut to the bone. Nothing left but the shape of it.' % system['Name'])
        return
    first = 'Mined' not in r
    r['Mined'] = True
    if first:
        out.append('%s: a lump of old stone turning slowly, streaked with something that catches the light.' % system['Name'] if k == 'rock' else
                   'A belt of rock, slow and endless. Somewhere in it, somebody\'s fortune. Somewhere else, somebody\'s grave.')
    if charter(system) and not permitted(state, system):
        if first:
            out.append('A Charter beacon on the rock: MINING BY PERMIT ONLY. The Charter office sells permits.')
        out.append('Nobody\'s watching. Probably.')
    state['Day'] += DAYS
    trade.tick(state, DAYS)
    _burn(state)
    if not r['Closed']:
        pilot = trade.best(state, 'Pilot')
        if not core.check(state, 'Pilot', STANDARD, 'closing on the rock', who=pilot):
            out.append('The rock tumbles wrong. %s pulls off. Try again.' % pilot['Name'])
            return _after(state, system, r)
        r['Closed'] = True
        out.append('%s brings her in close and holds her there, rock turning under the nose.' % pilot['Name'])
    eng = trade.best(state, 'Engineer')
    parts = _parts(state, eng, 'Engineer')
    roll = rng.randint(1, 20)
    out.extend(dice.check_lines('%s, cutting the rock' % eng['Name'], roll, parts, STANDARD))
    total = roll + sum(a for a, _ in parts)
    if roll == 1:
        out.append('The rock splits. A slab of it swings round and hits the hull.')
        if rng.randint(1, 2) == 1:
            hurt = rng.randint(1, 6)
            ship['Hp'] = max(1, ship['Hp'] - hurt)
            out.append('  %d hull. %d of %d left.' % (hurt, ship['Hp'], ship['MaxHp']))
        else:
            line = _damage_one(state)
            if line:
                out.append(line)
    elif dice.passed(roll, parts, STANDARD):
        if roll == 20 and _lot(state, 'raremetals'):
            out.append('The drill hits a vein that rings. Rare metals, a lot of them, bright as coins.')
            r['Left'] -= 1
            return _after(state, system, r)
        if rng.randint(1, OLD_IN) == 1 and _lot(state, 'relics'):
            out.append('Something inside the rock that is not rock. Old, made, and sealed.')
            return _after(state, system, r)
        lots = rng.randint(1, 3) + max(0, (total - STANDARD) // BONUS_EVERY)
        lots = min(lots, r['Left'], max(0, trade.free_holds(state)))
        if lots <= 0:
            out.append('The drill bites, and there is nowhere to put it: the hold is full.')
        else:
            r['Left'] -= lots
            had = ship['Cargo'].get('ore', 0)
            paid = state.setdefault('Paid', {})
            paid['ore'] = int(paid.get('ore', 0)) * had // (had + lots)       # mined ore cost nothing: the lot's average falls
            ship['Cargo']['ore'] = had + lots
            from . import ledger
            ledger.on_buy(state, system, 'ore', lots)         # the analyzer sees the rock as where the ore came from
            out.append('The drill bites. Ore comes up the line in chunks: %d lot%s.' % (lots, '' if lots == 1 else 's'))
            out.append('%s> The log has %d lots of ore aboard. The log has the rock at %d left.' % (ship['Name'], ship['Cargo']['ore'], r['Left']))
    else:
        out.append('The drill skids off hard stone and spins. Nothing worth keeping.')
    return _after(state, system, r)


def _lot(state, gid):
    """A specialty lot into the hold (rare metals, relics, salvage, ship parts), if there is room. True if it went in."""
    from . import specialty
    g = specialty.good(gid)
    if not g or trade.free_holds(state) < float(g['LotSize']):
        return False
    specialty.lots(state).append({'Id': gid, 'Day': int(state['Day']), 'Paid': 0, 'Short': False})
    return True


def _damage_one(state):
    from . import systems
    ship = state['Ship']
    systems.ensure(ship)
    ok = [n for n in systems.NAMES if systems.level(ship, n) < systems.DAMAGED]
    if not ok:
        return ''
    name = ok[rng.randint(1, len(ok)) - 1]
    ship['Systems'][name] = systems.DAMAGED
    systems._refit(state, name)
    return '  %s damaged.' % systems.TITLE[name]


def _after(state, system, r):
    out = state['Out']
    if r['Left'] <= 0:
        out.append('%s is cut to the bone. Nothing left but the shape of it.' % system['Name'])
    if charter(system) and not permitted(state, system) and rng.randint(1, NOTICE_IN) == 1:
        from . import law
        law.move(state, -1, 'mining a Charter rock without a permit')
    if int(system.get('Danger', 0)) >= 3 and rng.randint(1, JUMPER_IN) == 1:
        from . import shipfight
        foe = shipfight.pirate_foe(state, system, 'LL')
        shipfight.start(state, [foe], why='claim', band='medium', text=[
            'A ship comes round the rock with her guns out. "Our claim," says a voice. "Was ours first."'])
    return None

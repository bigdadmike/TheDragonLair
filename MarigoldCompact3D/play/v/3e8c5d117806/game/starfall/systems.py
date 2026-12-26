"""systems.py - GM-DESIGN s13 (Gandor, 14:20): the ship's eight systems, damage by system, repair in flight and at a
yard, and the workbench's first recipe. NetRunner, 2026-12-02, v1. Words: Shakespeare, trade-world-words.md 5.

ship['Systems'] = {'hull': 0.0, 'drive': 0.5, ...}: 0.0 OK, 0.5 DAMAGED, 1.0 DOWN (the shape Dexter's ship screens read).
ship['Spares'] = spare parts aboard. ship['Cuts'] = what a damaged system has taken away, given back on repair.

13.1 A hit that gets through the shields: on a d20 of 17+ (Gandor 19:00; was 15+), a system (d8) goes down a state.
     BUILT: DRIVE damaged = span -1 (never below 1); SHIELDS damaged = soak halved, down = no soak; TURRETS damaged =
     -2 to every turret, down = they do not fire; CARGO damaged = 2 lots shut (of the free ones).
     NOT BUILT (the state is kept and shown; nothing reads it yet): HULL (the hull already has its points), POWER,
     SENSORS, LIFE SUPPORT, and a DOWN drive as a tow.
13.2 In flight: one roll a day per DOWN system (and the hull) while the spares last, Mechanic (Engineer for the drive and power)
     against STANDARD: pass, up a state (DOWN -> DAMAGED; DAMAGED -> OK only on a 20), one spare used; fail by 5,
     the spare is spent for nothing. Hull: 1d3 points a day the same way. A DAMAGED system is not rolled in flight
     (NetRunner's reading: past DAMAGED it needs a yard or a 20, and rolling daily for a 20 would only burn spares).
13.3 At a yard: every system back to OK, a day each, priced by kind (NetRunner's v0 inside Gandor's 1,000-3,000).
     (v1 offered it at every port's dock; from SF-systems-3 it is a yard's, as 13.3 says.)
13.4 The workbench (a lot of hold given over to it): SPARES, 1 lot of machinery = 6 spares, Mechanic EASY, half a day;
     SHIP PARTS, 1 salvage + 1 machinery = 1 lot of ship parts, Mechanic STANDARD, a day (a miss wastes the day).
     NOT BUILT: the outpost kit (no machine shop yet), gear, the survey drone (no sites yet), mines (no mines in a fight).
v2 (Gandor 15:07): STANDARD is 12. With a WORKBENCH fitted, a DAMAGED system is rolled in flight too (the same roll; a
     pass makes it OK). HULL damaged: every hit that gets through does +1; DOWN: +2, and on each such hit a lot of cargo
     is lost (d6 1-3) or a hand is hurt (4-6: their level -1 until a yard). POWER damaged: the turrets get no power (they
     do not fire); DOWN: the shields too (no soak). SENSORS: -2 to every Sensors roll damaged, -4 down (NetRunner's v0
     for DOWN).
v3 (Gandor 15:32): LIFE SUPPORT damaged halves the cabin fares and gives the crew -1 on every roll after the third day
     of a span (the in-flight repairs from day 3, and the checks at the arrival); down, nobody boards and -2. A DOWN drive
     cannot lift: a tug takes her to the nearest yard (G3's tow: five days, 5% of the hull's price).
v4 (Gandor RULINGS 18:00 item 1a, TOO HARD): a POWER or SHIELDS hit lasts only to the END OF THE FIGHT. Then that system
     is DAMAGED and MENDING (ship['Mend']): shown on the sheet, it takes nothing away, and it is OK again at the next port,
     free. A mending system hit again in a later fight is hit from DAMAGED as usual (to DOWN), and mends no more."""
from . import core, dice, rng, trade

NAMES = ['hull', 'drive', 'power', 'sensors', 'turrets', 'shields', 'cargo', 'life']
TITLE = {'hull': 'Hull', 'drive': 'Drive', 'power': 'Power', 'sensors': 'Sensors', 'turrets': 'Turrets', 'shields': 'Shields',
         'cargo': 'Cargo', 'life': 'Life support'}
OK, DAMAGED, DOWN = 0.0, 0.5, 1.0
WORD = {OK: 'OK', DAMAGED: 'DAMAGED', DOWN: 'DOWN'}
EASY, STANDARD = 8, 12             # Gandor 15:07: s6.2's scale, 8/12/15/18
YARD_PRICE = {'drive': 3000, 'power': 2500, 'shields': 2000, 'turrets': 2000, 'sensors': 1500, 'life': 1500, 'cargo': 1000, 'hull': 1000}
SPARES_PER_LOT = 6
HIT_ON = 17                        # a hit through the shields takes a system on a d20 of this or more (13.1 said 15)
MENDS = ('power', 'shields')       # Gandor 18:00 1a: these come back after the fight


def ensure(ship):
    ship.setdefault('Systems', {n: OK for n in NAMES})
    ship.setdefault('Spares', 0)
    ship.setdefault('Cuts', {})
    ship.setdefault('Mend', [])
    return ship['Systems']


def level(ship, name):
    return float(ensure(ship).get(name, OK))


def mending(ship, name):
    """Gandor 18:00 1a: a power or shields hit, over with the fight; DAMAGED on the sheet, OK at the next port."""
    ensure(ship)
    return name in ship['Mend']


def live(ship, name):
    """The level that bites: a mending system takes nothing away."""
    return OK if mending(ship, name) else level(ship, name)


def word(ship, name):
    return WORD[level(ship, name)]


def damaged(ship):
    return [n for n in NAMES if level(ship, n) > OK]


def broken(ship):
    """Damaged and NOT mending: what a yard or a spare has to fix."""
    return [n for n in damaged(ship) if not mending(ship, n)]


def _apply(ship, name, free=None):
    """Take away what this system's state takes away, after giving back what it took before. A damaged cargo bay
    shuts 2 lots of what is free (a full hold keeps its cargo: nothing is thrown out)."""
    _give_back(ship, name)
    lv, cut = live(ship, name), {}
    if name == 'drive' and lv >= DAMAGED and ship['Span'] > 1:
        cut['Span'] = 1
    if name == 'cargo' and lv >= DAMAGED:
        cut['Holds'] = max(0, min(2, ship['Holds'] if free is None else free))
    if name == 'shields' and lv >= DAMAGED:
        cut['Soak'] = ship['Soak'] if lv >= DOWN else ship['Soak'] - ship['Soak'] // 2
    for k, n in cut.items():
        ship[k] -= n
    if cut:
        ship['Cuts'][name] = cut


def _refit(state, name):
    ship = state['Ship']
    _apply(ship, name, trade.free_holds(state) + int((ship['Cuts'].get(name) or {}).get('Holds', 0)))


def _give_back(ship, name):
    for k, n in (ship['Cuts'].pop(name, None) or {}).items():
        ship[k] += n


def hit(state):
    """A hit got through the shields: on a d20 of 15+ a system (d8) goes down a state. Returns the line, or ''."""
    ship = state['Ship']
    ensure(ship)
    if rng.randint(1, 20) < HIT_ON:                  # Gandor RULINGS 19:00 (4): 17+ (was 15+), the merc's next knob
        return ''
    name = NAMES[rng.randint(1, 8) - 1]
    if level(ship, name) >= DOWN:
        return ''
    if mending(ship, name):                       # hit again before she reached a port: it is a real hit now
        ship['Mend'].remove(name)
    ship['Systems'][name] = min(DOWN, level(ship, name) + 0.5)
    _refit(state, name)
    return '  %s %s.' % (TITLE[name], 'damaged' if level(ship, name) == DAMAGED else 'DOWN')


def turret_mod(ship):
    """None if the turrets are down or have no power (they do not fire), else what a damaged turret takes off the roll."""
    lv = level(ship, 'turrets')
    return None if lv >= DOWN or live(ship, 'power') >= DAMAGED else (-2 if lv >= DAMAGED else 0)


def shields_live(ship):
    """A DOWN power plant takes the shields with it."""
    return live(ship, 'power') < DOWN


def after_fight(state):
    """Gandor 18:00 1a: the fight is over. A power or shields hit comes back: DAMAGED and mending, nothing taken away,
    OK at the next port. Returns the lines."""
    ship, out = state['Ship'], []
    ensure(ship)
    for n in MENDS:
        if level(ship, n) > OK and not mending(ship, n):
            ship['Systems'][n] = DAMAGED
            ship['Mend'].append(n)
            _refit(state, n)
            out.append('  %s %s back up as the fight ends: DAMAGED, mending. The crew will have %s right at the next port.' % (
                TITLE[n], 'come' if n == 'shields' else 'comes', 'them' if n == 'shields' else 'it'))
    return out


def mend_at_port(state):
    """On the pad at a port: what was mending is OK. Free. Returns the line, or ''."""
    ship = state['Ship']
    ensure(ship)
    done = [n for n in ship['Mend'] if level(ship, n) > OK]
    for n in done:
        ship['Systems'][n] = OK
    ship['Mend'] = []
    for n in done:
        _refit(state, n)
    return ('%s: OK again. The crew mended %s on the way in.' % (' and '.join(TITLE[n] for n in done), 'it' if len(done) == 1 else 'them')) if done else ''

def sensors_mod(ship):
    lv = level(ship, 'sensors')
    return -4 if lv >= DOWN else (-2 if lv >= DAMAGED else 0)


def frame(state):
    """A hit got through: a weak frame (HULL damaged) takes +1, a breach (DOWN) +2 and a lot of cargo or a hand."""
    ship, lines = state['Ship'], []
    lv = level(ship, 'hull')
    if lv < DAMAGED:
        return lines
    extra = 2 if lv >= DOWN else 1
    ship['Hp'] -= extra
    lines.append('  The %s gives: %d more.' % ('breach' if lv >= DOWN else 'weak frame', extra))
    if lv >= DOWN:
        if rng.randint(1, 6) <= 3:
            goods = sorted(g for g, n in ship['Cargo'].items() if n)
            if goods:
                gid = goods[0] if len(goods) == 1 else rng.choice(goods)
                ship['Cargo'][gid] -= 1
                if not ship['Cargo'][gid]:
                    del ship['Cargo'][gid]
                lines.append('  A lot of %s goes out through the breach.' % trade.name(gid).lower())
        else:
            crew = ship['Crew']
            if crew:
                c = crew[0] if len(crew) == 1 else rng.choice(crew)
                if c.get('Level', 0) > 0:
                    c['Level'] -= 1
                    c['Hurt'] = c.get('Hurt', 0) + 1
                lines.append('  %s is hurt in the breach.' % c['Name'])
    return lines


def _skill(name):
    return 'Engineer' if name in ('drive', 'power') else 'Mechanic'


def fly(state, days):
    """13.2: a day's repair roll per damaged system (and the hull), while the spares last. Prints only what happened."""
    ship, out = state['Ship'], state['Out']
    ensure(ship)
    for _day in range(int(days)):
        jobs = [n for n in broken(ship) if level(ship, n) >= DOWN or ship.get('Bench')] + (['hull points'] if ship['Hp'] < ship['MaxHp'] else [])
        for name in jobs:
            if ship['Spares'] <= 0:
                return
            skill = 'Mechanic' if name == 'hull points' else _skill(name)
            who = trade.best(state, skill)
            roll = rng.randint(1, 20)
            parts = core.skill_parts(who, skill) + ([(life_mod(ship), 'stale air')] if life_mod(ship) and _day >= 3 else [])
            total = roll + sum(a for a, _ in parts)
            title = 'Hull' if name == 'hull points' else TITLE[name]
            if dice.passed(roll, parts, STANDARD):
                if name == 'hull points':
                    ship['Spares'] -= 1
                    ship['Hp'] = min(ship['MaxHp'], ship['Hp'] + rng.randint(1, 3))
                    out.append('%s, up one. One spare used. %d spares aboard.' % (title, ship['Spares']))
                elif level(ship, name) >= DOWN or roll == 20 or ship.get('Bench'):
                    ship['Spares'] -= 1
                    ship['Systems'][name] = OK if (roll == 20 or level(ship, name) == DAMAGED) else DAMAGED
                    _refit(state, name)
                    out.append(('%s, OK. The log does not have how.' % title) if roll == 20 else
                               '%s, up one. One spare used. %d spares aboard.' % (title, ship['Spares']))
            elif total <= STANDARD - 5:
                ship['Spares'] -= 1
                out.append('%s, no change. The spare is spent. %d aboard.' % (title, ship['Spares']))


def yard_bill(ship):
    return sum(YARD_PRICE[n] for n in broken(ship))


def yard(state):
    """13.3: everything back to OK, a day a system."""
    ship, out = state['Ship'], state['Out']
    todo = broken(ship)
    if not todo:
        return
    bill = yard_bill(ship)
    state['Marks'] -= bill
    for n in todo:
        ship['Systems'][n] = OK
        _refit(state, n)
    for c in ship['Crew']:                               # the yard's surgeon sees to the hurt
        c['Level'] = c.get('Level', 0) + c.pop('Hurt', 0)
    state['Day'] += len(todo)
    trade.tick(state, len(todo))
    out.append('Everything back to OK. The yard\'s bill is in the log.')
    out.append('  %s, %d day%s.' % (core.mk(bill), len(todo), '' if len(todo) == 1 else 's'))


def give_bench(state):
    """A lot of hold given over to a workbench (s13.4)."""
    ship = state['Ship']
    if ship.get('Bench') or trade.free_holds(state) < 1:
        return
    ship['Holds'] -= 1
    ship['Bench'] = True
    state['Out'].append('A lot of the hold is a workbench now: a vise, a lamp, and the good tools.')


def make_spares(state):
    """SPARES: a lot of machinery = six spares, Mechanic EASY, half a day (a failure wastes the half day, not the lot)."""
    ship, out = state['Ship'], state['Out']
    if not ship.get('Bench') or not ship['Cargo'].get('machinery'):
        return
    if core.check(state, 'Mechanic', EASY, 'six spares at the workbench', who=trade.best(state, 'Mechanic')):
        ship['Cargo']['machinery'] -= 1
        if not ship['Cargo']['machinery']:
            del ship['Cargo']['machinery']
        ship['Spares'] = ship.get('Spares', 0) + SPARES_PER_LOT
        out.append('Six spares, from one lot of machinery and an afternoon.')
    else:
        out.append('Half a day at the bench, and nothing you would trust in a drive.')


def life_mod(ship):
    """Gandor 15:32: LIFE SUPPORT damaged, the crew -1 on every roll late in a span; down, -2."""
    lv = level(ship, 'life')
    return -2 if lv >= DOWN else (-1 if lv >= DAMAGED else 0)


def boarding(ship, cab, ice):
    """Life support at a departure: DAMAGED halves the cabin fares; DOWN, nobody boards. Returns (cab, ice, fare share, line)."""
    lv = level(ship, 'life')
    if lv >= DOWN and (cab or ice):
        return 0, 0, 1, 'Nobody will board a ship with the life support down.'
    if lv >= DAMAGED and cab:
        return cab, ice, 2, 'The cabin air is stale and the passengers say so. Half fare for the cabins.'
    return cab, ice, 1, ''


def drive_down(ship):
    return level(ship, 'drive') >= DOWN


def nearest_yard(state):
    from . import sector
    yards = [s for s in state['Sector']['Systems'] if s.get('Yard') and s['Id'] != state['At']]
    if not yards:
        return None
    return min(yards, key=lambda s: (sector.distance(state, state['At'], s['Id']), s['Name']))


def stranded(state):
    """GEM-501: at a world with no port, why she cannot leave by herself: 'drive', 'fuel' or ''."""
    from . import sector
    here, ship = sector.here(state), state['Ship']
    if here.get('Pattern'):
        return ''
    if drive_down(ship):
        return 'drive'
    if ship['Fuel'] < 1 and not here.get('Gas'):
        return 'fuel'
    return ''


def tow(state):
    """Gandor 15:32: a DOWN drive is G3's tow: a tug takes her to the nearest yard, five days, 5% of the hull's price
    (the Trust pays it onto the paper if you cannot). Her cargo stays aboard: she was not beaten, only broken."""
    from . import ship as shipmod
    ship, out = state['Ship'], state['Out']
    yard = nearest_yard(state)
    why = stranded(state)
    if not (drive_down(ship) or why) or yard is None:
        return
    bill = shipmod.price_used(ship['Hull']) * 5 // 100
    if state['Marks'] < bill:
        ship['Balance'] += bill
        how = 'The Trust pays the tug and adds it to your paper: %s owing now.' % core.mk(ship['Balance'])
    else:
        state['Marks'] -= bill
        how = 'You pay it.'
    state['Day'] += 5
    trade.tick(state, 5)
    state['At'] = yard['Id']
    state['Sub'] = ''
    state.pop('Wreck', None)
    if yard['Id'] not in state.get('Seen', []):
        state.setdefault('Seen', []).append(yard['Id'])
    state['Stats']['Towed'] = state['Stats'].get('Towed', 0) + 1
    state['LandDay'] = int(state['Day'])
    if why:
        out.append('You send the distress call and wait. A tug answers on the third day.')
    out.append('A tug takes %s in tow to %s. Five days, and a bill for %s. %s' % (ship['Name'], yard['Name'], core.mk(bill), how))
    if why == 'fuel':
        out.append('Her tanks are still dry. Fuel here before anything else.')


def can_make_parts(state):
    from . import specialty
    return bool(state['Ship'].get('Bench')) and state['Ship']['Cargo'].get('machinery', 0) >= 1 and \
        any(l['Id'] == 'salvage' for l in specialty.lots(state))


def make_parts(state):
    """SHIP PARTS (13.4): 1 salvage + 1 machinery = 1 lot of ship parts, Mechanic STANDARD, a day. A miss wastes the day."""
    from . import specialty
    ship, out = state['Ship'], state['Out']
    if not can_make_parts(state):
        return
    state['Day'] += 1
    trade.tick(state, 1)
    if not core.check(state, 'Mechanic', STANDARD, 'ship parts at the workbench', who=trade.best(state, 'Mechanic')):
        out.append('A day at the bench. The welds would not pass a yard inspector, so you grind them out.')
        return
    lot = next(l for l in specialty.lots(state) if l['Id'] == 'salvage')
    specialty.lots(state).remove(lot)
    ship['Cargo']['machinery'] -= 1
    if not ship['Cargo']['machinery']:
        del ship['Cargo']['machinery']
    specialty.lots(state).append({'Id': 'shipparts', 'Day': int(state['Day']), 'Paid': int(lot.get('Paid', 0)) + trade.good('machinery')['Base'], 'Short': False})
    prew = any('Prew' in c['Name'] for c in ship['Crew'])           # Shakespeare's line names her; only if she is aboard
    out.append('Salvage and machinery in, one lot of ship parts out.' + (' Prew inspects the welds and says nothing, which is approval.' if prew else ''))


def lines(ship):
    """For the sheet: each system that is not OK, and the spares."""
    ensure(ship)
    bad = ['%s %s%s' % (TITLE[n], word(ship, n), ' (mending: OK at the next port)' if mending(ship, n) else '') for n in damaged(ship)]
    warn = ' One more hit to the drive and she will not lift.' if level(ship, 'drive') == DAMAGED else ''      # GEM-501
    return '  Systems: %s. Spares %d.%s%s' % ('; '.join(bad) if bad else 'all OK', ship['Spares'], ' A workbench in the hold.' if ship.get('Bench') else '', warn)

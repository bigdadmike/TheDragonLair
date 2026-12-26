"""shipfight.py - ships shooting at ships (RULINGS-G3 section 5; the numbers are Dexter's ships.json Fight block).
Three range bands: long (-4 to hit), medium, close (+2). Each round every station acts once: you choose what the helm does,
the gunners fire every turret, the engineer works the shields, the wing flies if it is out.
A gun rolls d20 + Gunnery + the turret's grade against Defence: 10 + the pilot's rank + 2 if evading + the hull's agility.
Shields soak first. A ship at a quarter of her hull is crippled; at nothing she is dead in space and towed. Nobody dies of it."""
import re
from . import core, dice, freight, loads, quirks, rng, ship as shipmod, systems, talents, trade

BANDS = ['close', 'medium', 'long']
FOES = {
    'raider': {'Hull': 'tern', 'Gunnery': 1, 'Pilot': 1, 'Wing': 0, 'What': 'lowlane raider'},
    'corsair': {'Hull': 'skua', 'Gunnery': 1, 'Pilot': 1, 'Wing': 0, 'What': 'armed trader gone bad'},
    'wake': {'Hull': 'shrike', 'Gunnery': 2, 'Pilot': 2, 'Wing': 4, 'What': 'Red Wake raider'},
    'picket': {'Hull': 'puffin', 'Gunnery': 1, 'Pilot': 0, 'Wing': 0, 'What': 'picket boat'},
    'even': {'Hull': 'tern', 'Gunnery': 2, 'Pilot': 2, 'Wing': 0, 'What': 'hired gun'},
    'cutter': {'Hull': 'osprey', 'Gunnery': 2, 'Pilot': 2, 'Wing': 4, 'What': 'patrol escort'},
}
SHIP_NAMES = ['Widow\'s Share', 'Short Change', 'Last Invoice', 'Kindly Stranger', 'Red Ledger', 'No Refunds', 'Final Notice', 'Small Print', 'Bad Penny']


def fight_rules():
    return shipmod.files()['Fight']


def wasp():
    return shipmod.files()['Fighters']['Craft'][0]


def roll_dice(text):
    """'2d6' or '2d6+2'."""
    dice_part, _, plus = text.partition('+')
    n, sides = dice_part.split('d')
    return core.d(int(n), int(sides)) + int(plus or 0)


# GM-DESIGN s5.4 (Gandor 14:02; NetRunner builds): ENEMIES SCALE to the highest of the day's band, your Trade Rating and
# your Unit Rating. F (before day 28) a lone Wasp; E (28) a Wasp pair; D (84) a lowlane Tern; C (168) an armed Skua;
# B (336) a hull the match of yours with a wing; A the Red Wake raider and its wing. Danger 4-5 systems one step up.
LADDER = ['wasp', 'wasps', 'raider', 'corsair', 'even', 'wake']
DAY_BANDS = [(336, 4), (168, 3), (84, 2), (28, 1), (0, 0)]


STYLE_STEP = {'story': -1, 'master': 1}     # Gandor RULINGS 18:00 5: For the story foes one step lower; I am a master one higher, inside the cap


def style_step(state):
    return STYLE_STEP.get(state.get('Difficulty'), 0)


def day_band(state):
    return next(b for d, b in DAY_BANDS if int(state['Day']) >= d)


def band(state):
    """0 (F) .. 5 (A): the highest of the day's band, the Unit Rating and the Trade Rating, but NEVER MORE THAN ONE STEP
    ABOVE THE DAY'S BAND (Gandor 17:05 item 1: a merc's quick Unit Rating pulled C and B foes into the first months)."""
    from . import commissions
    day = day_band(state)
    unit = commissions.LETTERS.index(commissions.rating(state))
    trade_rating = getattr(commissions, 'trade_rating', None)               # s6.4
    tr = commissions.LETTERS.index(trade_rating(state)) if trade_rating else 0
    return max(0, min(max(day, unit, tr) + style_step(state), day + 1))


def pirate_kind(state, dest):
    """The pirate who meets you here, by the ladder; danger 4-5 one step up, inside the same cap (Gandor 17:05)."""
    up = 1 if int(dest.get('Danger', 0)) >= 4 else 0
    return LADDER[max(0, min(5, band(state) + up, day_band(state) + 1))]


def pirate_foe(state, dest, faction):
    """s5.4: the pirate at an arrival. At B, a hull the match of yours, with a wing of two."""
    kind = pirate_kind(state, dest)
    if kind == 'even':
        return dict(even_foe(state, faction), Wing=2)
    return make_foe(kind, faction)


def even_foe(state, faction='LL', name=None):
    """Gandor 16:54 item 4: the EVEN foe is a hull the match of yours, her gunner and pilot your best minus 1 (she scales
    with you)."""
    e = make_foe('even', faction, name, hull=state['Ship']['Hull'])
    e['Gunnery'] = max(0, gun_rank(state)[0] - 1)
    e['Pilot'] = max(0, helm(state) - 1)
    return e


# Gandor 12-08 14:15 STATIONS: one station a body each round; the captain takes ONE; crew roll their own skill and
# characteristic; a station with nobody at it runs on the ship's automation at DM -2 (the guns on the turret's own fire
# control program, Gunnery 1: Gandor 16:54 item 4). A move to another station is that body's action for the round.
STATION_SKILL = (('helm', 'Pilot'), ('guns', 'Gunnery'), ('engineer', 'Engineer'), ('sensors', 'Sensors'))
STATION_WORD = {'helm': 'the helm', 'guns': 'the guns', 'engineer': 'the engine', 'sensors': 'the sensors'}
AUTO_NAME = 'the automation'


def _auto(skill):
    return {'Name': 'the fire control' if skill == 'Gunnery' else AUTO_NAME, 'Skills': {skill: -2}, 'Abilities': {a: 7 for a in core.data()['Abilities']}, 'Level': 1, 'Auto': True}


def _people(state):
    """Everyone aboard who can sit a station, as persons: the captain first, then the crew."""
    return [state['Pc']] + [trade.hand(c) for c in state['Ship']['Crew']]


def _score(p, skill):
    return sum(a for a, _ in core.skill_parts(p, skill))


def seats(state):
    """{station: name or None}, set when the fight starts: each hand to the station of her trade (the best of them if two),
    the captain to the most useful empty one, anyone left to an empty station she beats the automation at."""
    f = state.get('Fight') or {}
    if f.get('Seats'):
        return f['Seats']
    pc, crew = state['Pc'], [trade.hand(c) for c in state['Ship']['Crew']]
    out, used = {}, set()
    for st, skill in STATION_SKILL:
        mine = [h for h in crew if skill in h['Skills'] and h['Name'] not in used]
        if mine:
            best = max(mine, key=lambda h: _score(h, skill))
            out[st] = best['Name']
            used.add(best['Name'])
    empty = [st for st, _ in STATION_SKILL if st not in out]
    if empty:
        sk = dict(STATION_SKILL)
        trained = [st for st in empty if pc['Skills'].get(sk[st]) is not None]
        out[(trained or empty)[0]] = pc['Name']
        used.add(pc['Name'])
    for h in crew:
        if h['Name'] in used:
            continue
        sk = dict(STATION_SKILL)
        for st in [x for x, _ in STATION_SKILL if x not in out]:
            if _score(h, sk[st]) > (1 if st == 'guns' else -2):           # beats what runs the station without her (the guns' fire control is Gunnery 1)
                out[st] = h['Name']
                used.add(h['Name'])
                break
    for st, _ in STATION_SKILL:
        out.setdefault(st, None)
    if state.get('Fight') is not None:
        f['Seats'] = out
    return out


def at_station(state, station):
    """The person at a station this round, or the automation (as a person, for the roll)."""
    sk = dict(STATION_SKILL)[station]
    f = state.get('Fight') or {}
    name = seats(state).get(station)
    if name and f.get('MovingTo') != station:
        for p in _people(state):
            if p['Name'] == name:
                return p
    return _auto(sk)


def move_captain(state, station):
    """The captain moves to another station: whoever sat there takes her old one. The move is her action this round."""
    f, me = state['Fight'], state['Pc']['Name']
    s = seats(state)
    old = next((k for k, v in s.items() if v == me), None)
    if old == station:
        return []
    other = s.get(station)
    s[station] = me
    if old:
        s[old] = other                                                  # whoever sat there takes her old seat (or it runs on automation)
    f['MovingTo'] = station
    return ['%s leaves %s for %s. The move takes the round.' % (me, STATION_WORD.get(old, 'the bridge'), STATION_WORD[station])]


def gun_rank(state):
    """(rank, label) of the hand on the guns; an empty gun station fires on the turret's own fire control at Gunnery 1
    (Gandor 16:54 item 4, kept as the ship's program under STATIONS 3)."""
    gunner = at_station(state, 'guns')
    if gunner.get('Auto'):
        return 1, 'fire control'
    r = core.rank(gunner, 'Gunnery')
    return r, 'Gunnery' if r >= 0 else 'untrained Gunnery'


def make_foe(kind, faction='RW', name=None, hull=None):
    if kind == 'wasp':                        # Doc v0, pending Gandor: a pair measured harder than a lowlane Tern, so rating F meets one
        f = make_foe('wasps', faction, name or 'a lone Wasp')
        f.update({'Kind': 'wasp', 'Name': 'lone Wasp', 'Hull': f['Hull'] // 2, 'MaxHull': f['MaxHull'] // 2, 'Guns': 1, 'Prize': f['Prize'] // 2})
        return f
    if kind == 'wasps':                       # G3 v1.3 X6: at ratings F and E a commission meets fighters only, no hull
        w = wasp()
        return {'Kind': kind, 'Faction': faction, 'Name': 'pair of Wasps', 'Ship': name or 'two Wasps', 'Hull': 2 * w['WingPoints'], 'MaxHull': 2 * w['WingPoints'],
                'Soak': 0, 'Guns': 2, 'Gunnery': w['Attack'], 'Pilot': w['Defence'] - 10, 'Agility': 0, 'Wing': 0, 'Span': 0, 'Dmg': w['Damage'],
                'Prize': int(2 * core.data()['Fighters']['Wasp'] * core.data()['Fight']['PrizeShare'])}
    k = dict(FOES[kind], Hull=hull) if hull else FOES[kind]
    h = shipmod.hull(k['Hull'])
    return {'Kind': kind, 'Faction': faction, 'Name': k['What'], 'Ship': name or rng.choice(SHIP_NAMES), 'Hull': h['HullPoints'], 'MaxHull': h['HullPoints'],
            'Soak': shipmod.soak_of(h['ShieldMax']), 'Guns': h['Hardpoints'], 'Gunnery': k['Gunnery'], 'Pilot': k['Pilot'], 'Agility': h['Agility'],
            'Wing': k['Wing'], 'Span': h['SpanStock'], 'Prize': int(h['PriceNew'] * core.data()['Fight']['PrizeShare'])}


def start(state, foes, why='', then=None, can_hail=True, text=None, band='medium'):
    state['Fight'] = {'Foes': foes, 'Round': 1, 'Run': 0, 'Why': why, 'Then': then or {}, 'Hail': can_hail, 'Out': 0, 'Evade': 0, 'Band': band, 'Quiet': 0, 'Brace': 0}
    state['Back'] = state['Screen'] if state['Screen'] != 'fight' else state.get('Back', 'port')
    state['Screen'] = 'fight'
    state['Stats']['Fights'] = state['Stats'].get('Fights', 0) + 1
    state['Out'] += list(text or [])


def foe(state):
    for f in state['Fight']['Foes']:
        if f['Hull'] > 0 and not f.get('Gone') and not f.get('Dead'):     # NetRunner: a ship that struck her colours is out
            return f
    return None


def pilot(state):
    return at_station(state, 'helm')


def helm(state):
    """Pilot rank at the helm of your own ship: no untrained penalty (G3 v1.3 10c: every spacer can point her)."""
    return max(0, core.rank(pilot(state), 'Pilot'))


def crippled(now, top):
    return now * 4 <= top


def my_def(state):
    ship = state['Ship']
    return 10 + helm(state) + state['Fight']['Evade'] + ship['Agility'] - (2 if crippled(ship['Hp'], ship['MaxHp']) else 0)


def foe_def(e):
    return 10 + e['Pilot'] + e['Agility'] - (2 if crippled(e['Hull'], e['MaxHull']) else 0)


def band_mod(state):
    return fight_rules()['ranges'][state['Fight']['Band']]


def _bar(now, top):
    n = 0 if top <= 0 else int(round(8.0 * max(0, now) / top))
    return '[' + '#' * n + '-' * (8 - n) + ']'


def body(state):
    f, ship = state['Fight'], state['Ship']
    lines = ['ROUND %d. Range: %s (%+d to hit, both sides).' % (f['Round'], f['Band'], band_mod(state)), '',
             '  %s: hull %s %d/%d, shield soaks %d a hit, Defence %d%s' % (ship['Name'], _bar(ship['Hp'], ship['MaxHp']), ship['Hp'], ship['MaxHp'], ship['Soak'],
                                                                        my_def(state), '. CRIPPLED: no span drive' if crippled(ship['Hp'], ship['MaxHp']) else '')]
    if ship['Bays']:
        lines.append('    your wing: %d in the bays, %d flying' % (ship['Fighters'] - f['Out'], f['Out']))
    for e in f['Foes']:
        if e.get('Gone'):
            continue
        lines.append('  %s (%s): hull %s %d/%d, shield soaks %d a hit, Defence %d%s' % (
            e['Ship'], e['Name'], _bar(e['Hull'], e['MaxHull']), max(0, e['Hull']), e['MaxHull'], e['Soak'], foe_def(e),
            (', %d fighters out' % e['Wing']) if e['Wing'] else ''))
    for e in f['Foes']:
        hurt = ['%s %s' % (a, 'DOWN' if lv >= 2 else 'damaged') for a, lv in sorted((e.get('Sys') or {}).items()) if lv]
        if hurt and not e.get('Gone'):
            lines.append('    %s: %s' % (e['Ship'], ', '.join(hurt)))
    if crippled(ship['Hp'], ship['MaxHp']):                         # SF-48: the run button's WHY NOT (house rule)
        lines += ['', 'WHY NOT BREAK OFF: the span drive is crippled. She cannot go Long until the hull is mended.']
    elif f['Band'] != 'long':
        lines += ['', 'WHY NOT BREAK OFF: not from %s range. Open to long range first, then run for the Long.' % f['Band']]
    lines += ['', stations(state)]                       # s21.2: who is at each station (kept the last line: tests and the window read it)
    if crippled(ship['Hp'], ship['MaxHp']):
        lines += ['', '%s> She will not take much more. Striking your colours costs the cargo. Losing costs more.' % ship['Name']]
    return lines


def _aim_mod(state):
    return -2 if talents.has_talent(state, 'target-the-turret') else -4


def gun_parts(state, turret=0, aim=None):
    """GEM-505: what one turret's shot adds to its d20, for the roll and for the button. A sensor lock is not in it: it is
    rolled for each round, and the lock's own button says what it adds."""
    from . import tech
    f = state['Fight']
    gr, glabel = gun_rank(state)
    parts = [(gr, glabel), (fight_rules()['turret_grades'][0]['ToHit'], 'turret'), (band_mod(state), f['Band'] + ' range')]
    if tech.has(state, 'fire'):
        parts.append((1, 'fire control'))                               # SF-36 tech: +1 to every turret
    if turret == 0 and not f.get('Shot') and quirks.has(state, 'sticky-turret'):
        parts.append((-2, 'the sticky turret'))                        # SF-18: the first shot of every fight
    tmod = systems.turret_mod(state['Ship'])
    if tmod:
        parts.append((tmod, 'turrets damaged'))
    if f['Out'] > 0 and talents.has_milestone(state, 'fleet-voice'):
        parts.append((1, 'Fleet Voice'))
    if aim:
        parts.append((_aim_mod(state), 'aimed at her %s' % aim))
    return parts


def gun_odds(state, e, turret=0):
    aim = (state['Fight'].get('Orders') or {}).get('aim')               # s21.2: a called shot
    if aim and foe_sys(e, aim) >= 2:
        aim = None
    return dice.odds(gun_parts(state, turret, aim), foe_def(e))


def gun_words(state, e):
    """'50% each', or '40% the first, then 50%' while the sticky turret's first shot is still to come."""
    a, b = gun_odds(state, e, 0), gun_odds(state, e, 1)
    n = state['Ship']['Turrets']
    if a == b:
        return '%d%% each' % a
    return '%d%%' % a if n == 1 else '%d%% the first, then %d%%' % (a, b)


def helm_parts(state):
    return [(helm(state), 'Pilot'), (state['Ship']['Agility'], 'agility')] + core.style_parts(state)


def helm_dc(e):
    return 10 + e['Pilot']


def run_odds(state, e):
    """Chance that d20 + your helm + drive edge meets or beats d20 + their Pilot."""
    edge = helm(state) + 2 * (state['Ship']['Span'] - e['Span']) - e['Pilot']
    wins = sum(1 for a in range(1, 21) for b in range(1, 21) if a + edge >= b)
    return wins * 100 // 400


# GM-DESIGN s21.2 (Gandor 16:02; NetRunner builds): CREW STATIONS, CALLED SHOTS and POWER. Each round every station acts
# and the screen says who: the helm and the guns as before; the ENGINEER (an Engineer aboard) puts the power on the guns,
# the shields (+1 soak, the turrets do not fire) or the drive (+2 Defence, the turrets do not fire), or does DAMAGE CONTROL
# (Engineer STANDARD 12: one system DAMAGED to OK; a natural 1 makes it worse); SENSORS (the best hand at Sensors) LOCK
# (+2 to this round's shots) or JAM (their guns -2 this round), STANDARD 12 each; the CAPTAIN's Tactics, once a fight,
# STANDARD 12: the gunners fire twice that round. A CALLED SHOT aims at her drive, turrets or shields: -4 to hit, and a
# hit takes that system a step (OK, DAMAGED, DOWN): drive DOWN and she drifts; turrets DAMAGED -2, DOWN silent; shields
# DAMAGED half soak, DOWN none. Orders are set with 'set:' buttons and do not end the round. Words: Shakespeare's
# scribe\combat-station-lines.md (6eecb080). Turret loads (laser, missile, sandcaster) wait on Gandor's two numbers.
STANDARD = 12
AIMS = ('drive', 'turrets', 'shields')
LINES = {
    'evade': ("{name} throws her over, hard. The {foe}'s guns find empty space.", ''),
    'close': ("{name} puts the nose on the {foe} and opens the throttle. The range comes down.", "{name} closes, and the {foe} slides away to keep the distance."),
    'open': ("{name} turns away and burns. The {foe} falls back on the plot.", "{name} burns, and the {foe} burns with you, matched."),
    'shields': ("{name} pulls power from everything that can spare it. The shields hum louder.", ''),
    'drive': ("Power to the drive. She is lighter on her feet.", ''),
    'fix': ("{name} is in the crawlway with a light between the teeth. {system}: OK.", "{name} works it and swears at it. {system} is still damaged."),
    'fix1': "Something in the crawlway goes bang. {name} comes out black to the elbows. {system} is worse.",
    'lock': ("{name} holds the {foe} on the board, steady. The next shot has her.", "{name} tries for a lock. The {foe}'s signal slides off it."),
    'jam': ("{name} floods the band. The {foe}'s gunner is firing at a ghost.", "{name} jams, and the {foe} switches band. They saw it coming."),
    'tactics': ("The captain calls it early. {name} is already moving when the {foe} turns.", "The captain calls it, and the {foe} does something else."),
    'aimed': ("{name} puts it right where the captain asked. The {foe}'s {system} goes dark.", "{name} takes the hard shot, and misses it."),
    'aimed1': "{name} puts it right where the captain asked. The {foe}'s {system} is hit, and smoking.",      # Shakespeare 16:54
    'drift': "The {foe} is drifting. Her drive is dead. She can be boarded, or left.",
    'silent': "The {foe}'s guns have stopped.",
    'unshielded': "The {foe}'s shields flicker and fall.",
}


def the_ship(e):
    """Her name after 'the': 'lone Wasp', not 'a lone Wasp' (GEM-505: no more 'the a lone Wasp')."""
    return re.sub(r'^(a|an) ', '', str(e['Ship'] if isinstance(e, dict) else e))


def _say(key, ok=True, **kw):
    t = LINES[key]
    t = t if isinstance(t, str) else t[0 if ok else 1]
    if 'foe' in kw:
        kw = dict(kw, foe=the_ship(kw['foe']))
    if 'foe' in kw:                                                     # SF-46: "the two Wasps's signal" reads wrong
        t = t.replace("{foe}'s", kw['foe'] + ("'" if kw['foe'].endswith('s') else "'s"))
    t = t.format(**kw) if t else ''
    return t[:1].upper() + t[1:]                                        # SF-11: 'the automation' starts a line with a capital


def _cap(t):
    return t[:1].upper() + t[1:]


def seat_number(p, station):
    """SF-11: the number a person (or the automation) brings to a station, as the roll uses it: rank alone at the helm
    (never below 0) and the guns (the fire control is +1); skill and ability at the engine and the sensors."""
    if station == 'guns':
        return 1 if p.get('Auto') else core.rank(p, 'Gunnery')
    if station == 'helm':
        return max(0, core.rank(p, 'Pilot'))
    return _score(p, dict(STATION_SKILL)[station])


def orders(state):
    f = state['Fight']
    return f.setdefault('Orders', {'power': 'guns', 'fix': None, 'sensors': None, 'aim': None, 'tactics': False})


def engineer(state):
    """Who works the engineer's station: whoever sits it, or the automation at DM -2 (STATIONS 3)."""
    return at_station(state, 'engineer')


def foe_sys(e, name):
    return e.setdefault('Sys', {}).get(name, 0)


def guns_powered(state):
    return orders(state)['power'] == 'guns'


def stations(state):
    """The screen's line: who is at each station and what each is doing."""
    o, f = orders(state), state['Fight']
    eng = engineer(state)
    gname = at_station(state, 'guns')['Name'] if gun_rank(state)[1] != 'fire control' else 'the fire control'
    bits = ['helm %s' % pilot(state)['Name'], 'guns %s (%s)%s' % (gname, loads.words(state['Ship']),
                                                                (', aiming at her %s' % o['aim']) if o['aim'] else '')]
    if eng:
        brace = '; bracing the shields, +2 soak a hit' if not eng.get('Auto') and state['Ship']['Soak'] else ''   # SF-16: what a body at the engine gives
        bits.append('engineer %s (%s%s)' % (eng['Name'], ('damage control on the %s' % systems.TITLE[o['fix']].lower()) if o['fix'] else
                                            'power to the %s' % o['power'], brace))
    bits.append('sensors %s%s' % (at_station(state, 'sensors')['Name'], (' (%s)' % {'lock': 'lock on', 'jam': 'jamming'}[o['sensors']]) if o['sensors'] else ''))
    bits.append('captain %s (%s)' % (state['Pc']['Name'], 'Tactics called' if o['tactics'] else 'Tactics used' if f.get('TacticsUsed') else 'Tactics ready'))
    return 'STATIONS: ' + '; '.join(bits) + '.'


def station_options(state, e):
    """The 'set:' buttons: orders for this round, with their odds; they do not end the round."""
    o, f, ship, out = orders(state), state['Fight'], state['Ship'], []
    eng = engineer(state)
    if eng:
        for p, why in (('guns', 'as now'), ('shields', '+1 soak a round; the turrets do not fire; it stays there until you move it'),
                       ('drive', '+2 Defence a round; the turrets do not fire; it stays there until you move it')):
            if p != o['power'] or o['fix']:
                out.append(('Engineer %s: power to the %s. (%s)' % (eng['Name'], p, why), 'set:power:' + p))
        for n in systems.NAMES:
            if systems.level(ship, n) == systems.DAMAGED and not systems.mending(ship, n) and o['fix'] != n:
                out.append(('Engineer %s: damage control on the %s. (Engineer %d%%)' % (eng['Name'], systems.TITLE[n].lower(), _station_odds(state, eng, 'Engineer')), 'set:fix:' + n))
    sen = at_station(state, 'sensors')
    sm = [(systems.sensors_mod(ship), 'sensors damaged')] if systems.sensors_mod(ship) else []
    for k, why in (('lock', '+2 to our shots; tried again every round until you say stand by'), ('jam', 'their guns -2; every round until you say stand by')):
        if o['sensors'] != k:
            out.append(('Sensors %s: %s. (%s; Sensors %d%%)' % (sen['Name'], 'lock on' if k == 'lock' else 'jam them', why, _station_odds(state, sen, 'Sensors', sm)), 'set:sensors:' + k))
    if o['sensors']:
        out.append(('Sensors %s: stand by.' % sen['Name'], 'set:sensors:none'))
    if systems.turret_mod(ship) is not None:
        gun = at_station(state, 'guns')
        for a in AIMS:
            if o['aim'] != a and foe_sys(e, a) < 2 and not e['Kind'].startswith('wasp'):
                out.append(('Gunner %s: aim at her %s. (%d to hit; a hit takes it a step)' % (gun['Name'], a, _aim_mod(state)), 'set:aim:' + a))
        if o['aim']:
            out.append(('Gunner %s: fire at her hull.' % gun['Name'], 'set:aim:none'))
    if loads.count(ship, 'sand') and ship['Canisters'] > 0 and not o.get('sand'):
        out.append(('Gunner: fire the sandcaster this round. (every hit on us soaks %d more; %d canister%s)' % (
            loads.SAND_SOAK, ship['Canisters'], '' if ship['Canisters'] == 1 else 's'), 'set:sand'))
    if not f.get('TacticsUsed') and not o['tactics']:
        tac_ex = [(1, 'Fleet Voice')] if talents.has_milestone(state, 'fleet-voice') else []
        out.append(('Captain: call it early. (Tactics %d%%, once a fight: the gunners fire twice this round)' % _station_odds(state, state['Pc'], 'Tactics', tac_ex), 'set:tactics'))
    if not f.get('MovingTo'):                                          # STATIONS 1: the captain may change seats; it is her round
        me, s = state['Pc']['Name'], seats(state)
        old = next((k for k, v in s.items() if v == me), None)
        for st, sk in STATION_SKILL:
            if s.get(st) != me:
                who = s.get(st)
                now = at_station(state, st)
                bits = 'your %s %+d, %s %+d now' % (sk, seat_number(state['Pc'], st), 'the fire control' if now.get('Auto') and st == 'guns' else now['Name'], seat_number(now, st))
                if who:
                    bits += '; %s takes your seat' % who
                if old == 'helm':                                         # SF-11 BAD 4: leaving the helm says what it costs
                    nxt = next((p for p in _people(state) if p['Name'] == who), None) or _auto('Pilot')
                    d0 = my_def(state)
                    d1 = d0 - helm(state) + seat_number(nxt, 'helm')
                    if d1 != d0:
                        bits += '; the helm goes to %s: Defence %d to %d' % (nxt['Name'], d0, d1)
                out.append(('Captain to %s. (%s; the move takes your round)' % (STATION_WORD[st], bits), 'set:seat:' + st))
    return out


def set_order(state, cmd):
    o, out = orders(state), state['Out']
    bits = cmd.split(':')
    if bits[1] == 'power' and engineer(state):
        o['power'], o['fix'] = bits[2], None
        out.append('Power to the %s.' % bits[2])
    elif bits[1] == 'fix' and engineer(state) and bits[2] in systems.NAMES:
        o['fix'] = bits[2]
        out.append('%s takes a light and goes looking for the %s.' % (engineer(state)['Name'], systems.TITLE[bits[2]].lower()))
    elif bits[1] == 'sensors':
        o['sensors'] = None if bits[2] == 'none' else bits[2]
        out.append({'lock': 'Sensors: lock on, and hold it.', 'jam': 'Sensors: jam them, and keep at it.'}.get(o['sensors'], 'Sensors: stand by.'))
    elif bits[1] == 'aim':
        o['aim'] = None if bits[2] == 'none' else bits[2]
        out.append(('Guns: aim at her %s.' % o['aim']) if o['aim'] else 'Guns: fire at her hull.')
    elif bits[1] == 'sand':
        o['sand'] = True
        out.append('Guns: the sandcaster, this round.')
    elif bits[1] == 'seat' and bits[2] in STATION_WORD and not state['Fight'].get('MovingTo'):
        out.extend(move_captain(state, bits[2]))
    elif bits[1] == 'tactics' and not state['Fight'].get('TacticsUsed'):
        o['tactics'] = True
        out.append('The captain watches the plot and waits for the moment.')


def _station_odds(state, who, skill, extra=()):
    return dice.odds(core.skill_parts(who, skill) + list(extra) + core.style_parts(state), STANDARD)


def _station_roll(state, who, skill, dc, what, extra=()):
    roll = rng.randint(1, 20)
    parts = core.skill_parts(who, skill) + list(extra) + core.style_parts(state)
    state['Out'] += dice.check_lines('%s, %s' % (who['Name'], what), roll, parts, dc)
    ok = dice.passed(roll, parts, dc)
    f = state.get('Fight') or {}
    if not ok and talents.has_talent(state, 'fleet-tactician') and f.get('TacticianRerolls', 0) < 2:
        f['TacticianRerolls'] = f.get('TacticianRerolls', 0) + 1
        roll = rng.randint(1, 20)
        state['Out'] += dice.check_lines('%s, %s (Fleet Tactician reroll)' % (who['Name'], what), roll, parts, dc)
        ok = dice.passed(roll, parts, dc)
    return ok, roll


def _stations_act(state, e):
    """The engineer, sensors and captain act before the guns. Returns (shot bonus parts, their gun penalty, volleys)."""
    o, f, ship, out = orders(state), state['Fight'], state['Ship'], state['Out']
    kw = {'foe': e['Ship']}
    eng = engineer(state)
    if eng and o['fix']:
        n = o['fix']
        o['fix'] = None
        if systems.level(ship, n) == systems.DAMAGED:
            ok, roll = _station_roll(state, eng, 'Engineer', STANDARD, 'damage control on the %s' % systems.TITLE[n].lower())
            if roll == 1:
                ship['Systems'][n] = systems.DOWN
                systems._refit(state, n)
                out.append(_say('fix1', name=eng['Name'], system=systems.TITLE[n]))
            elif ok:
                ship['Systems'][n] = systems.OK
                systems._refit(state, n)
                out.append(_say('fix', True, name=eng['Name'], system=systems.TITLE[n]))
            else:
                out.append(_say('fix', False, name=eng['Name'], system=systems.TITLE[n]))
    elif eng and o['power'] == 'shields':
        f['Brace'] += 1
        out.append(_say('shields', name=eng['Name']))
    elif eng and o['power'] == 'drive':
        f['Evade'] += 2
        out.append(_say('drive'))
    bonus, jam = [], 0
    if o['sensors']:
        sen = at_station(state, 'sensors')
        sm = [(systems.sensors_mod(ship), 'sensors damaged')] if systems.sensors_mod(ship) else []
        ok, _ = _station_roll(state, sen, 'Sensors', STANDARD, 'lock on' if o['sensors'] == 'lock' else 'jamming', sm)
        out.append(_say(o['sensors'], ok, name=sen['Name'], **kw))
        if ok and o['sensors'] == 'lock':
            bonus = [(2, 'sensor lock')]
        elif ok:
            jam = -2
        elif talents.edge_ready(state):
            f['Brace'] = max(0, f['Brace'] - 1)
            if o['sensors'] == 'lock':
                bonus = [(1, 'partial lock')]
                talents.use_edge(state, 'drew power from shields for a +1 partial sensor lock.')
            else:
                jam = -1
                talents.use_edge(state, 'drew power from shields for a -1 partial sensor jam.')
    volleys = 1
    if o['tactics'] and not f.get('TacticsUsed'):
        f['TacticsUsed'] = True
        o['tactics'] = False
        tac_ex = [(1, 'Fleet Voice')] if talents.has_milestone(state, 'fleet-voice') else []
        ok, _ = _station_roll(state, state['Pc'], 'Tactics', STANDARD, 'calling it early', tac_ex)
        out.append(_say('tactics', ok, name=at_station(state, 'guns')['Name'], **kw))
        volleys = 2 if ok else 1
    return bonus, jam, volleys


def _called(state, e, aim):
    """A called shot hit: her system a step. Returns True if she is out of the fight (drive DOWN: drifting)."""
    out = state['Out']
    sysd = e.setdefault('Sys', {})
    sysd[aim] = min(2, sysd.get(aim, 0) + 1)
    out.append(_say('aimed' if sysd[aim] >= 2 else 'aimed1', True, name=at_station(state, 'guns')['Name'], foe=e['Ship'], system=aim))
    if aim == 'shields':
        e.setdefault('Soak0', e['Soak'])
        half_drop = e['Soak0'] - e['Soak0'] // 2
        if talents.has_talent(state, 'target-the-turret'):
            half_drop = min(half_drop, max(0, e['Soak0'] - 2))
        e['Soak'] = 0 if sysd[aim] >= 2 else half_drop
        if sysd[aim] >= 2:
            out.append(_say('unshielded', foe=e['Ship']))
    if aim == 'turrets' and sysd[aim] >= 2:
        out.append(_say('silent', foe=e['Ship']))
    if aim == 'drive' and sysd[aim] >= 2:
        out.append(_say('drift', foe=e['Ship']))
        return True
    return False


def options(state):
    f, ship = state['Fight'], state['Ship']
    e = foe(state)
    if not e:
        return [('Stand down from stations.', 'done')]
    n = ship['Turrets']
    if systems.turret_mod(ship) is not None and not guns_powered(state):      # s21.2: the power is on the shields or the drive
        o = [('Hold the range. (The power is on the %s: the turrets do not fire.)' % orders(state)['power'], 'fire'),
             ('Evade. (+2 Defence this round)', 'evade')]
    elif systems.turret_mod(ship) is None:               # s13: the button says the turrets will not fire (NetRunner's hand play)
        o = [('Hold the range. (The turrets %s: nothing fires.)' % ('are down' if systems.level(ship, 'turrets') >= systems.DOWN else 'have no power'), 'fire'),
             ('Evade. (+2 Defence this round)', 'evade')]
    elif loads.count(ship, 'laser') == 0 and ship.get('Missiles', 0) <= 0:      # SF-80: no laser and the racks are empty
        o = [('Hold the range. (%s: nothing fires.)' % ('The missile rack is empty' if loads.count(ship, 'missile') else 'No guns aboard'), 'fire'),
             ('Evade. (+2 Defence this round)', 'evade')]
    else:
        aim = orders(state)['aim']
        kit = loads.words(ship) if loads.count(ship, 'laser') < n else '%d turret%s, 2d6' % (n, '' if n == 1 else 's')
        o = [('Hold the range and fire. (%s, %s%s)' % (kit, gun_words(state, e), (', aimed at her %s' % aim) if aim else ''), 'fire'),
             ('Evade and fire. (+2 Defence this round)', 'evade')]
    i = BANDS.index(f['Band'])
    pct = dice.odds(helm_parts(state), helm_dc(e))
    fires = '' if systems.turret_mod(ship) is None or not guns_powered(state) or (loads.count(ship, 'laser') == 0 and ship.get('Missiles', 0) <= 0) else ' and fire'     # no turrets: the range buttons do not promise a shot
    if i > 0:
        o.append(('Close to %s range%s. (Pilot against DC %d, %d%%)' % (BANDS[i - 1], fires, helm_dc(e), pct), 'close'))
    if i < 2:
        o.append(('Open to %s range%s. (Pilot against DC %d, %d%%)' % (BANDS[i + 1], fires, helm_dc(e), pct), 'open'))
    if ship['Fighters'] - f['Out'] > 0:
        o.append(('Launch the wing. (%d ready)' % (ship['Fighters'] - f['Out']), 'launch'))
    if f['Hail'] and e['Faction'] in ('RW', 'LL'):                       # SF-46: the hail is a roll; the button says its odds
        pc = state['Pc']
        sk = 'Deceive' if core.rank(pc, 'Deceive') > core.rank(pc, 'Persuade') else 'Persuade'
        if talents.name_hull_ready(state):
            o.append(('Hail them and invoke Name on the Hull. (once a cycle: safe passage, no roll)', 'hail'))
        else:
            o.append(('Hail them. (%s %d%%: talk them off; a miss and the fight goes on)' % (sk, core.odds_for(state, sk, 15, extra=talents.diplomacy_parts(state))), 'hail'))
    elif f['Hail']:
        o.append(('Hail them.', 'hail'))
    if f['Band'] == 'long' and not crippled(ship['Hp'], ship['MaxHp']):
        o.append(('Break off for the Long. (Pilot against theirs, %d%% a try; two wins and you are gone; you have %d)' % (run_odds(state, e), f['Run']), 'run'))
    o += station_options(state, e)                        # s21.2: the stations' orders (they do not end the round)
    o.append(('Strike your colours. (They take half the cargo and a tenth of your marks.)', 'yield'))      # Gandor 14:51
    return o


def _hit_foe(e, dmg, pierce=False):
    soak = 0 if pierce else min(e['Soak'], dmg)
    e['Hull'] -= dmg - soak
    return soak


def _hit_me(state, dmg, pierce=False):
    ship = state['Ship']
    soak = 0 if pierce or not systems.shields_live(ship) else min(ship['Soak'] + state['Fight']['Brace'], dmg)
    ship['Hp'] -= dmg - soak
    return soak


def _said(dmg, soak, pierce):
    if pierce:
        return '%d damage, a natural 20: straight past the shield' % dmg
    if soak >= dmg:
        return '%d damage, all of it soaked by the shield' % dmg
    return '%d damage%s' % (dmg, (', %d soaked by the shield' % soak) if soak else '')


def _helm(state, e, cmd):
    """Close or open one band: Pilot DC 10, harder by their pilot's rank because they would rather not."""
    f, out = state['Fight'], state['Out']
    i = BANDS.index(f['Band'])
    j = i - 1 if cmd == 'close' else i + 1
    if not 0 <= j <= 2:
        return
    if talents.has_talent(state, 'quick-burn'):
        f['Evade'] = max(f['Evade'], 2)
    who = pilot(state)
    roll = rng.randint(1, 20)
    parts = helm_parts(state)
    out += dice.check_lines('%s, at the helm' % who['Name'], roll, parts, helm_dc(e))
    ok = dice.passed(roll, parts, helm_dc(e))
    if not ok and talents.has_talent(state, 'fleet-tactician') and f.get('TacticianRerolls', 0) < 2:
        f['TacticianRerolls'] = f.get('TacticianRerolls', 0) + 1
        roll = rng.randint(1, 20)
        out += dice.check_lines('%s, at the helm (Fleet Tactician reroll)' % who['Name'], roll, parts, helm_dc(e))
        ok = dice.passed(roll, parts, helm_dc(e))
    if ok:
        f['Band'] = BANDS[j]
        out.append('The range is now %s.' % f['Band'])
    elif talents.edge_ready(state):
        f['Band'] = BANDS[j]
        f['Evade'] -= 1
        talents.use_edge(state, 'forced the helm to %s range at -1 Defence this round.' % f['Band'])
    else:
        out.append('They match you turn for turn. The range holds.')


def act(state, cmd):
    f, ship, out = state['Fight'], state['Ship'], state['Out']
    e = foe(state)
    if cmd == 'done' or not e:
        return _end(state, 'won')
    if cmd.startswith('set:'):                       # s21.2: an order to a station; the round has not started
        return set_order(state, cmd)
    f['Evade'] = 0
    f['TacticianRerolls'] = 0
    f['WingIntercepted'] = False
    firing = True
    hits = 0
    if cmd == 'hail' and f['Hail']:
        f['Hail'] = False
        return _hail(state, e)
    if cmd == 'yield':
        return _yield(state, e)
    if cmd == 'evade':
        f['Evade'] = 2
        out.append('"Hold on to something." The deck tilts hard.')
    elif cmd in ('close', 'open'):
        _helm(state, e, cmd)
    elif cmd == 'launch' and ship['Fighters'] - f['Out'] > 0:
        f['Out'] = ship['Fighters']
        state['Stats']['Launches'] = state['Stats'].get('Launches', 0) + 1
        out.append('Bay doors open. %d Wasp%s drop into the dark.' % (f['Out'], '' if f['Out'] == 1 else 's'))
    elif cmd == 'run' and f['Band'] == 'long' and not crippled(ship['Hp'], ship['MaxHp']):
        firing = False
        if talents.has_talent(state, 'quick-burn'):
            f['Evade'] = max(f['Evade'], 2)
        who = pilot(state)
        mine = rng.randint(1, 20)
        theirs = rng.randint(1, 20)
        parts = [(helm(state), 'Pilot'), (2 * (ship['Span'] - e['Span']), 'drive')]
        out += dice.note('%s, breaking off: d20 %d %s = %d against their d20 %d %+d Pilot = %d.' % (
            who['Name'], mine, dice.bonus_text(parts), dice.total(mine, parts), theirs, e['Pilot'], theirs + e['Pilot']))
        if dice.total(mine, parts) >= theirs + e['Pilot']:
            f['Run'] += 1
            if f['Run'] >= 2:
                out.append('The stars smear. You are in the Long, and they are not.')
                out.append(shipmod.says(state, 'Fight', 'broke_off') or '')
                return _end(state, 'fled')
            out.append('You open the gap. One more like that.')
        else:
            out.append('They stay right on your tail.')
    # the engineer braces the shield for the round if there is one aboard (G3 v1.2 5)
    has_eng = not engineer(state).get('Auto')                       # STATIONS: a body at the engine braces; the automation does not
    f['Brace'] = 2 if has_eng and ship['Soak'] else 0
    lock, jam, volleys = _stations_act(state, e)             # s21.2: engineer, sensors and the captain act first
    aim = orders(state)['aim']
    if firing and not guns_powered(state):
        firing = False
        out.append('  The power is on the %s. The turrets do not fire.' % orders(state)['power'])
    if orders(state).get('sand'):                                   # s21.2: the sandcaster, on the gunner's order, one round
        orders(state)['sand'] = False
        if loads.count(ship, 'sand') and ship['Canisters'] > 0 and systems.turret_mod(ship) is not None:
            ship['Canisters'] -= 1
            f['Brace'] += loads.SAND_SOAK
            out.append('%s fires the sandcaster. A cloud of grit spreads between you and the %s, and their shots come in soft.' % (
                at_station(state, 'guns')['Name'], e['Ship']))
    # the gunners: once per turret
    if firing:
        gunner = at_station(state, 'guns')
        grade = fight_rules()['turret_grades'][0]
        tmod = systems.turret_mod(ship)                                # s13.1: damaged -2, down they do not fire
        if tmod is None:
            out.append('  The turrets are down. Nothing fires.' if systems.level(ship, 'turrets') >= systems.DOWN else '  No power to the turrets. Nothing fires.')
        for g in [t for _ in range(volleys) for t in range(ship['Turrets'] if tmod is not None else 0)]:
            if aim and (e.get('Dead') or foe_sys(e, aim) >= 2):
                aim = None                                          # nothing left to aim at: the hull
            kind = loads.ensure(ship)[g] if g < len(loads.ensure(ship)) else 'laser'
            if kind == 'sand':
                continue                                            # s21.2: a sandcaster never fires at her
            if kind == 'missile':
                if ship['Missiles'] <= 0:
                    if 'The missile rack is empty.' not in out:
                        out.append('The missile rack is empty.')
                    continue
                ship['Missiles'] -= 1
                out.append('%s launches. The missile runs out on a long white line.' % _cap(gunner['Name']))
                if e['Guns'] and foe_sys(e, 'turrets') < 2 and rng.randint(1, 20) >= loads.SHOT_DOWN:
                    out.append("The %s's gunner finds it. A small bright flower, and nothing." % re.sub(r'^(a|an) ', '', e['Ship']))   # SF-80
                    continue
            roll = rng.randint(1, 20)
            parts = gun_parts(state, g, aim) + lock
            f['Shot'] = 1
            out += dice.check_lines('%s, turret %d at %s' % (gunner['Name'], g + 1, e['Ship']), roll, parts, foe_def(e), against='Defence', win='HIT', lose='MISS')
            if dice.passed(roll, parts, foe_def(e)):
                dmg = roll_dice(loads.MISSILE_DMG if kind == 'missile' else grade['Damage'])
                if kind == 'missile':
                    out.append('The missile reaches her. The whole board lights.')
                soak = _hit_foe(e, dmg, pierce=roll == 20)
                out.append('  %s.' % _said(dmg, soak, roll == 20))
                hits += 1
                if aim and _called(state, e, aim):
                    e['Dead'] = True
            elif aim:
                out.append(_say('aimed', False, name=gunner['Name'], foe=e['Ship'], system=aim))
    hits += _wings(state, e)
    if e.get('Dead') and e['Hull'] > 0:
        pass                                                         # s21.2: her drive shot out, she drifts
    elif e['Hull'] <= 0:
        many = str(e['Ship']).lower().startswith(('two ', 'three ', 'four '))     # hand play 12-21: 'Two Wasps goes dark'
        out.append('%s %s dark and %s to tumble. It is over quickly, and then it is very quiet.' % ((_cap('the ' + e['Ship']), 'go', 'start') if many else (_cap(e['Ship']), 'goes', 'starts')))
        e['Dead'] = True
    elif crippled(e['Hull'], e['MaxHull']) and not f['Then'].get('NoFlee'):
        out.append('%s is crippled. She strikes her colours and begs for a tow.' % _cap(e['Ship']))
        e['Dead'] = True
    if not foe(state):
        return _end(state, 'won')
    # their turn
    hp_before, took = ship['Hp'], 0
    for en in f['Foes']:
        if en['Hull'] <= 0 or en.get('Gone') or en.get('Dead'):
            continue
        if foe_sys(en, 'turrets') >= 2:
            continue                                                 # s21.2: her turrets are shot out
        for g in range(en['Guns']):
            roll = rng.randint(1, 20)
            parts = [(en['Gunnery'], 'Gunnery'), (band_mod(state), f['Band'] + ' range')]
            if foe_sys(en, 'turrets'):
                parts.append((-2, 'her turrets damaged'))
            if jam:
                parts.append((jam, 'jammed'))
            out += dice.check_lines('%s, turret %d' % (en['Ship'], g + 1), roll, parts, my_def(state), against='Defence', win='HIT', lose='MISS')
            if dice.passed(roll, parts, my_def(state)):
                if f['Out'] > 0 and not f.get('WingIntercepted') and talents.has_talent(state, 'wing-commander'):
                    f['WingIntercepted'] = True
                    out.append('  Wing Commander: your wing cuts across the lane and intercepts the shot.')
                    continue
                dmg = roll_dice(en.get('Dmg', '2d6'))
                soak = _hit_me(state, dmg, pierce=roll == 20)
                out.append('  You take %s.' % _said(dmg, soak, roll == 20))
                if dmg > soak and not f['Then'].get('Guard'):
                    out.extend(systems.frame(state))                       # s13 v2: a weak frame or a breach
                    out.extend(l for l in [systems.hit(state)] if l)      # s13.1: a hit through the shields may take a system
                took += 1
                hits += 1
    if f['Then'].get('Guard') and ship['Hp'] <= max(1, ship['MaxHp'] // 4):
        # S3 scene 15, Gandor's ledger: the tutorial owes the player one fight he cannot lose the ship in
        ship['Hp'] = max(1, ship['Hp'])
        out += ['%s> One contact, Halden colours. Contacts leaving. Damage entered.' % ship['Name'],
                "Saltmere's guard boat comes up out of the glare, and the Lowlaners are suddenly somewhere else."]
        return _end(state, 'saved')
    if ship['Hp'] <= 0:
        return _end(state, 'lost')
    if ship['Hp'] < hp_before:
        kind = 'crippled' if crippled(ship['Hp'], ship['MaxHp']) and not crippled(hp_before, ship['MaxHp']) else 'hit_taken'
        out.append(shipmod.says(state, 'Fight', kind, hp=ship['Hp'], max=ship['MaxHp']) or '')
    elif took:
        out.append(shipmod.says(state, 'Fight', 'soaked') or '')
    if not f['Brace'] and ship['Hp'] < ship['MaxHp'] and core.check(state, 'Engineer', 12, 'damage control', who=engineer(state)):
        ship['Hp'] += 1
        out.append('  One hull point patched.')
    # three quiet rounds at long range and a picket or a pirate loses interest (G3 v1.3 10c)
    f['Quiet'] = 0 if hits or f['Band'] != 'long' else f['Quiet'] + 1
    if f['Quiet'] >= core.data()['Fight']['HitlessRounds'] and not f['Then'].get('Job'):
        out.append('Three rounds of nothing but wasted power. %s gives it up and turns away.' % e['Ship'])
        out.append(shipmod.says(state, 'Fight', 'they_ran') or '')
        e['Gone'] = True
        return _end(state, 'stood off')
    f.pop('MovingTo', None)                                         # STATIONS 1: she is in her new seat from next round
    f['EvadeWas'], f['Evade'] = f['Evade'], 0                       # F-20: the round is over, so the screen shows the Defence she will really have
    f['Round'] += 1


def _wings(state, e):
    """A wing is one station. Wings fight each other if both are out; otherwise they go for the ship. Returns hits landed."""
    f, ship, out = state['Fight'], state['Ship'], state['Out']
    w = wasp()
    mine, theirs = f['Out'], e['Wing']
    hits = 0
    if mine:
        roll = rng.randint(1, 20)
        target = w['Defence'] if theirs else foe_def(e)
        parts = [(w['Attack'], 'Wasp')]
        if talents.has_talent(state, 'wing-commander'):
            parts.append((2, 'Wing Commander'))
        if talents.has_milestone(state, 'fleet-voice'):
            parts.append((1, 'Fleet Voice'))
        out += dice.check_lines('Your wing at %s' % ('their wing' if theirs else e['Ship']), roll, parts, target, against='Defence', win='HIT', lose='MISS')
        if dice.passed(roll, parts, target):
            hits += 1
            if theirs:
                e['Wing'] -= 1
                out.append('  One of theirs comes apart. %d left.' % e['Wing'])
            else:
                dmg = roll_dice(w['Damage'])
                out.append('  %s.' % _said(dmg, _hit_foe(e, dmg), False))
    if theirs and e['Wing'] > 0:
        roll = rng.randint(1, 20)
        target = w['Defence'] if mine else my_def(state)
        parts = [(w['Attack'], 'Wasp')]
        out += dice.check_lines('Their wing at %s' % ('your wing' if mine else 'you'), roll, parts, target, against='Defence', win='HIT', lose='MISS')
        if dice.passed(roll, parts, target):
            hits += 1
            if mine:
                f['Out'] -= 1
                ship['Fighters'] -= 1
                out.append('  You lose a Wasp. %d left.' % f['Out'])
            else:
                dmg = roll_dice(w['Damage'])
                soak = _hit_me(state, dmg)
                out.append('  You take %s.' % _said(dmg, soak, False))
                if dmg > soak and not f['Then'].get('Guard'):
                    out.extend(systems.frame(state))
                    out.extend(l for l in [systems.hit(state)] if l)
    return hits


def _hail(state, e):
    out = state['Out']
    if e['Faction'] in ('RW', 'LL'):
        toll = 2000
        pc = state['Pc']
        skill = 'Deceive' if core.rank(pc, 'Deceive') > core.rank(pc, 'Persuade') else 'Persuade'
        out.append('A tired voice on the open channel: "Heave to and open your hatches, or we open them for you."')   # SF-46: not "This is the two Wasps."
        if talents.invoke_name_hull_passage(state, 'the %s' % re.sub(r'^(a|an) ', '', e['Ship'])):
            e['Gone'] = True
            return _end(state, 'talked')
        if core.check(state, skill, 15, 'talking down the %s' % re.sub(r'^(a|an) ', '', e['Ship']), extra=talents.diplomacy_parts(state)):
            if e['Faction'] == 'RW' and state['Marks'] >= toll:
                state['Marks'] -= toll
                out.append('You talk fast. The Red Wake keeps books: they take a toll of %s, log your name as paid, and go.' % core.mk(toll))
            else:
                out.append('You tell them the hold is full of quarantine tags. There is a long pause, and then they sheer off.')
            e['Gone'] = True
            return _end(state, 'talked')
        out.append('"Nice try." The channel closes.')
    else:
        out.append('No answer but a targeting ping.')


def _yield(state, e):
    """Gandor 12-08 14:51 (the Yield table, measured): striking takes HALF the lots, rounded up, from the fullest hold
    first, and a tenth of the marks. Freight lost is still owed x2. Words: Shakespeare, scribe\\purser-lorne-and-half-a-hold.md."""
    ship, out = state['Ship'], state['Out']
    cargo = ship['Cargo']
    lots = sum(cargo.values())
    took = (lots + 1) // 2
    for _ in range(took):                            # one lot at a time from the fullest hold
        g = max(cargo, key=lambda k: (cargo[k], k))
        cargo[g] -= 1
        if cargo[g] <= 0:
            del cargo[g]
    freight.lose(state)                              # G10 3: freight lost is owed back x2
    cut = max(0, state['Marks']) // 10
    state['Marks'] -= cut
    if lots:
        out.append('You cut the drive. They come aboard polite and armed, look at the hold, and take %d lot%s of the %d you were carrying, '
                   'and %s from the strongbox. The rest they leave. They want you working, and owing, and coming back this way.' % (
                       took, '' if took == 1 else 's', lots, core.mk(cut)))
        out.append('%s> Item. %d lot%s, taken under arms. Item. %s, from the strongbox.%s' % (
            ship['Name'], took, '' if took == 1 else 's', core.mk(cut), ' The log has the rest of the cargo still aboard.' if lots - took else ''))
    else:
        out.append('You cut the drive. They come aboard polite and armed, find an empty hold, and leave with %s from the strongbox '
                   'and a look you will remember.' % core.mk(cut))
        out.append('%s> Item. %s, from the strongbox.' % (ship['Name'], core.mk(cut)))
    e['Gone'] = True
    _end(state, 'yielded')


def robbed(state, e):
    ship, out = state['Ship'], state['Out']
    took = sum(ship['Cargo'].values())
    cut = min(max(0, state['Marks']) // 10, max(0, state['Marks'] - core.data()['Fight']['RobbedKeeps']))
    ship['Cargo'] = {}
    shipmod.cargo_touched(state)
    freight.lose(state)                              # G10 3
    state['Marks'] -= cut
    ship['Hp'] = 1
    state['Day'] += 2
    out += ['', 'The drive dies and the lights go red. %s comes alongside without hurry.' % e['Ship'],
            'They are almost polite about it. %d lot%s of cargo and %s from the strongbox, and then they restart your drive for you and go.' % (
                took, '' if took == 1 else 's', core.mk(cut)),
            shipmod.says(state, 'Fight', 'robbed', lots=took, sum=core.mk(cut)) or '%s> Hull at one point. Two days to limp in. Entered.' % ship['Name']]
    state['Stats']['Robbed'] = state['Stats'].get('Robbed', 0) + 1


def boarded(state, e):
    """Dead in space with pirates alongside: a boarding fight on your own deck (NetRunner's boarding.py). Hold the ship and you keep
    the cargo; lose and it is a ransom or a prize court, by that module's rules. Either way you limp in at one hull point."""
    from . import boarding
    ship, out = state['Ship'], state['Out']
    ship['Hp'] = 1
    state['Day'] += 2
    out += ['', 'The drive dies and the lights go red. %s comes alongside without hurry.' % e['Ship'],
            '%s> Hull at one point. They are at the lock. Entered.' % ship['Name']]
    state['Screen'] = 'arrive' if state['Screen'] == 'arrive' else 'port'
    state['Event'] = ''
    boarding.start(state, 'wake' if e['Faction'] == 'RW' else 'raiders', why='pirates')
    state['Stats']['Boarded'] = state['Stats'].get('Boarded', 0) + 1


def _end(state, how):
    f, out = state['Fight'], state['Out']
    f['Out'] = 0
    then = f['Then']
    state['Screen'] = state.pop('Back', 'port')
    state['Fight'] = None
    state['LastFight'] = how
    out.extend(systems.after_fight(state))          # Gandor 18:00 1a: a power or shields hit ends with the fight
    from . import salvage                            # Gandor 18:20 2: a fight won leaves a wreck (lawful prey)
    salvage.leave(state, f, how)
    if f.get('Why') == 'pirates' and state.get('At'):  # owner 18:03: the papers print the raid
        from . import news
        news.raid(state, state['At'], 'The %s' % f['Foes'][0].get('Ship', 'raider') if f['Foes'] else 'Raiders', sum(e.get('Prize', 0) for e in f['Foes']))
    from . import life                                # a life so far: the first fight won; every one lost or struck in
    who = ('the %s' % f['Foes'][0].get('Ship')) if f['Foes'] and f['Foes'][0].get('Ship') else 'raiders'
    if how == 'won':
        life.once(state, 'first-win', 'Won a first ship fight, against %s.' % who)
    elif how == 'lost':
        life.fight_lost(state, who)
    elif how == 'yielded':
        life.add(state, 'Struck colours to %s.' % who)
    xp = core.data()['Xp']
    if how == 'won':
        prize = sum(e['Prize'] for e in f['Foes'] if e.get('Dead'))
        share = then.get('Salvage', 100)
        got = prize * share // 100
        if got and talents.has_decree(state, 'letters-of-marque'):
            got = got * 125 // 100
        if got:
            state['Marks'] += got
            out.append('Salvage and prize money: %s%s.' % (core.mk(got), '' if share == 100 else ' (your %d%% share)' % share))
            out.append(shipmod.says(state, 'Fight', 'won', sum=core.mk(got)) or '')
        for e in f['Foes']:
            if e['Faction'] in ('RW', 'LL'):
                state['Rep'][e['Faction']] = state['Rep'].get(e['Faction'], 0) - 1
                state['Rep']['CH'] = state['Rep'].get('CH', 0) + 1
        if any(e['Faction'] in ('RW', 'LL') for e in f['Foes']):
            from . import law                         # G10 4: +1 for fighting pirates
            law.move(state, 1, 'you beat pirates')
        if any(e['Faction'] in ('RW', 'LL') for e in f['Foes']) and state.get('Rivals'):
            from . import rivals                      # the hunter's rule: "you beat a pirate first" (rivals.json R01)
            out.extend(rivals.on(state, 'beat-pirate', state.get('At')))
        state['Stats']['Wins'] = state['Stats'].get('Wins', 0) + 1
        core.gain_xp(state, xp['FightWon'], 'a fight won')
    elif how == 'lost':
        e = f['Foes'][0]
        if e['Faction'] in ('RW', 'LL') and not then.get('Job'):
            boarded(state, e)                 # G3 5: dead in space, and they come through the lock
        else:
            shipmod.towed(state, cap=then.get('TowCap'))
    else:
        core.gain_xp(state, xp['FightSurvived'], 'a fight survived')
    from . import game
    game.after_fight(state, how, then)

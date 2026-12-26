"""ship.py - the ship, her paper, her crew and what the yard charges (RULINGS-G3 section 2; Dexter's ships.json)."""
from . import core, rng, sector


def files():
    return core.by_file('ships.json')


def hull(hid):
    ren = core.data()['Renames']['Hulls']
    for h in files()['Hulls']:
        if h['Id'] == hid:
            return dict(h, Name=ren.get(h['Name'], h['Name']))
    return None


def hulls():
    return [hull(h['Id']) for h in files()['Hulls']]


OVERHAUL_FROM = 168     # Gandor RULINGS 20:05 1a: the overhaul fund is not taken until day 168 (the merc's running costs)
GRACE = 3              # Gandor RULINGS 18:00 1c: THE TRUST'S GRACE, a new captain's first three payments are half
STORY_PAY = 75          # Gandor 18:00 5: For the story, payments -25%


def grace(state):
    """The Trust's grace (Gandor 18:00 1c): the first three payments of a captain's paper are HALF, and a miss in them
    raises the balance only on the second miss in a row. Off for I am a master (18:00 5)."""
    return state.get('Difficulty') != 'master' and int(state.get('PaperFalls', 0)) < GRACE


def payment_due(state, falls=None):
    """What the Trust takes at the next due day: the paper's payment, half in the grace, -25% For the story; never more
    than the balance. falls: count as if this many payments had fallen (0 = the first)."""
    ship = state['Ship']
    pay = int(ship['Payment']) or int(core.data()['Paper']['Payment'])      # a ship with no payment of her own (paid for, then in arrears): the usual one
    n = int(state.get('PaperFalls', 0)) if falls is None else falls
    if state.get('Difficulty') != 'master' and n < GRACE:
        pay //= 2
    if state.get('Difficulty') == 'story':
        pay = pay * STORY_PAY // 100
    return max(0, min(pay, int(ship['Balance'])))


def pay_words(state):
    """'4,000 mk (the Trust's grace: half, payment 1 of 3)' or '8,000 mk'."""
    return core.mk(payment_due(state)) + (" (the Trust's grace: half, payment %d of %d)" % (int(state.get('PaperFalls', 0)) + 1, GRACE) if grace(state) else '')


def plan_words(state):
    """For the scenes (Averill at the counter), Shakespeare's {payplan} (mining-and-salvage-lines.md, 883a77b3)."""
    if state.get('Difficulty') == 'master':
        return ' The payment is %s every twenty-eight days.' % core.mk(payment_due(state, GRACE))
    return ' The first three payments are %s each. The full payment starts after.' % core.mk(payment_due(state, 0))


def grace_line(state):
    """Shakespeare's {graceline}."""
    return '' if state.get('Difficulty') == 'master' else ' Miss one of the first three and the Trust will wait. Miss two in a row and the balance grows.'


def price_new(hid):
    return hull(hid)['PriceNew']


def price_used(hid):
    return int(price_new(hid) * core.data()['Paper']['UsedFactor'])


def soak_of(generator):
    return files()['Fight']['shield_soak_by_generator'][str(int(generator))]


def new_ship(hid, name, balance, payment):
    h = hull(hid)
    tank = core.data()['Upkeep']['TankSpans']
    return {'Name': name, 'Hull': hid, 'Class': '%s-class %s' % (h['Name'], h['Role'].split(' (')[0]), 'Tons': h['Tons'], 'Hp': h['HullPoints'], 'MaxHp': h['HullPoints'],
            'Shield': h['ShieldMax'], 'Soak': soak_of(h['ShieldMax']), 'Fuel': tank, 'MaxFuel': tank, 'Holds': h['CargoLots'], 'Cargo': {}, 'Sealed': 0,
            'Span': h['SpanStock'], 'Cabins': h['Cabins'], 'Ice': h['IceBerths'], 'Turrets': h['Hardpoints'], 'Agility': h['Agility'], 'Bays': h['Fighters'],
            'Fighters': 0, 'Crew': [], 'Balance': int(balance), 'Payment': int(payment), 'Missed': 0}


def span_fuel_cost(ship, state=None):
    up = core.data()['Upkeep']
    cost = int(ship['Tons'] * up['SpanBurn'] * up['FuelPerTon'])
    if state is not None:
        from . import talents
        if talents.name_hull_active_here(state):
            cost = max(1, cost // 2)
    return cost


def repair_price(system, state=None):
    up = core.data()['Upkeep']
    p = up['RepairAt'].get(system['Name'], up['Repair'])
    from . import quirks
    if state is not None and quirks.has(state, 'tired-frame'):
        p = p * 2 // 3                                 # SF-18 tired frame: everything on her has been off before (400 for 600)
    return p


def berth_fee(system, state=None):
    if state is not None:
        from . import talents
        if talents.has_decree(state, 'free-port-charter') or talents.name_hull_active_here(state, system):
            return 0
    up = core.data()['Upkeep']
    return up['BerthAt'].get(system['Name'], up['Berth'])


def wages(state):
    return sum(c['Pay'] for c in state['Ship']['Crew'])


def cycle_cost(state):
    """Wages, life support and the overhaul reserve for one 28-day cycle."""
    up = core.data()['Upkeep']
    ship = state['Ship']
    from . import quirks
    life = quirks.life_head(state, up['LifeHead']) * (1 + len(ship['Crew']))      # SF-18: a proper galley, leaky seals
    overhaul = int(price_new(ship['Hull']) * up['OverhaulShare'] / up['OverhaulCycles'])
    if int(state.get('Day', 0)) < OVERHAUL_FROM:              # Gandor RULINGS 20:05 1a: no overhaul fund before day 168
        overhaul = 0
    return wages(state), life, overhaul


def owed(state):
    """What falls to be paid at this port call: (cycle costs or 0, the paper's payment or 0)."""
    paper = core.data()['Paper']
    cycles = 0 if state['Day'] < state['Cycle'] else 1 + (state['Day'] - state['Cycle']) // paper['Every']    # as many as month_end will take
    cycle = sum(cycle_cost(state)) * cycles
    pay = 0                                                       # M-20: every payment that will be taken, not only the first
    due, falls, left = state['Due'], int(state.get('PaperFalls', 0)), int(state['Ship']['Balance'])
    while state['Day'] > due and left > 0:
        p = min(payment_due(state, falls), left)
        pay, left, falls, due = pay + p, left - p, falls + 1, due + paper['Every']
    return cycle, pay


def announce(state):
    """Gandor 2026-12-02 09:57: on landing the cycle and the paper are ANNOUNCED, not taken, so the captain can sell first.
    They are settled when the captain leaves port (settle(): lifting, or waiting a day). Prints what is expected."""
    cycle, pay = owed(state)
    if not cycle and not pay:
        return
    state['Owed'] = {'Landed': int(state['Day'])}
    out = state['Out']
    out.append('')
    if cycle:
        w, life, over = cycle_cost(state)
        n = cycle // max(1, w + life + over)
        out.append('The crew\'s cycle is due before you lift: wages %s, life support %s, overhaul fund %s%s.' % (
            core.mk(w), core.mk(life), core.mk(over), (', %d cycles, %s in all' % (n, core.mk(cycle))) if n > 1 else ''))
    if pay:
        out.append('The Trust\'s office expects %s before you lift.' % core.mk(pay))
        if not int(state.get('PaperFalls', 0)) and grace(state):     # Shakespeare's ship line, at the first payment due
            out.append('%s> The log has the first payment at %s. The log has the Trust waiting.' % (state['Ship']['Name'], core.mk(pay)))


def settle(state, lifting=False):
    """Leaving port (or a day waited past the landing): what was announced on landing is taken now. lifting: the ship
    is leaving, so the late paper's line says it was paid as she lifted (Doc 12-02 10:57)."""
    landed = state.pop('Owed', None)
    month_end(state, landing=landed is not None, lifting=lifting)


def arrears(state, out=None):
    """SF-70 (Gandor 12-09 12:08 b): the marks never go below zero. A charge you cannot meet goes onto the paper as arrears."""
    ship = state.get('Ship')
    if not ship or state.get('Marks', 0) >= 0:
        return 0
    short = -int(state['Marks'])
    state['Marks'] = 0
    ship['Balance'] = int(ship.get('Balance', 0)) + short
    state['Arrears'] = int(state.get('Arrears', 0)) + short
    if out is not None:
        out.append('You are %s short. The Trust puts it on the paper: %s owing now.' % (core.mk(short), core.mk(ship['Balance'])))
    return short


def idle_paper(state):
    """GEM-502: while nothing is owed no payment falls, so the due day moves on by itself. Without this a paid-off ship that
    took new paper on day 600 was billed for every month since the old paper ended, and could be taken in a day."""
    ship = state.get('Ship')
    if not ship or 'Due' not in state or ship.get('Balance', 0) > 0:
        return
    every = core.data()['Paper']['Every']
    state['Due'] = max(int(state['Due']), int(state['Day']) + every)          # NetRunner's rule: new paper always starts a full cycle out
    if ship.get('Missed'):
        ship['Missed'] = 0


def month_end(state, landing=False, lifting=False):
    """At the first port call after each due day: the crew, the air, the overhaul fund and the Trust.
    landing: True when called as the ship comes down out of the Long (travel.land), so a payment taken later than
    the morning after its day says why (Gandor 2026-12-02 09:36: "Without it the player thinks the Trust forgot.")."""
    ship, out = state['Ship'], state['Out']
    paper = core.data()['Paper']
    while state['Day'] >= state['Cycle']:
        state['Cycle'] += paper['Every']
        w, life, over = cycle_cost(state)
        out += ['', '--- END OF THE CYCLE ---']
        state['Marks'] -= w + life + over
        out.append('Wages %s, life support %s, overhaul fund %s.' % (core.mk(w), core.mk(life), core.mk(over)))
        arrears(state, out)
        if state['Marks'] > state.get('CycleStart', 0):
            core.gain_xp(state, core.data()['Xp']['Cycle'], 'a cycle in profit')
        state['CycleStart'] = state['Marks']
    while state['Day'] > state['Due'] and ship['Balance'] > 0:      # SF-13 (acting Gandor 12-02): the paper falls at the END of its day
        fell = state['Due']
        state['Due'] += paper['Every']
        out.append('')
        due, in_grace = payment_due(state), grace(state)
        state['PaperFalls'] = int(state.get('PaperFalls', 0)) + 1
        if state['Marks'] >= due:
            pay = due
            state['Marks'] -= pay
            ship['Balance'] -= pay
            ship['Missed'] = 0
            st = state.setdefault('Stats', {})                 # SF-19: payments in a row, for the achievements
            st['Payments'] = st.get('Payments', 0) + 1
            st['PayRun'] = st.get('PayRun', 0) + 1
            st['PayBest'] = max(st.get('PayBest', 0), st['PayRun'])
            if landing and state['Day'] > fell + 1:                   # it fell due while you were in the Long (NetRunner, Gandor 09:36)
                port = sector.here(state)['Name']
                out.append('THE PAPER fell due on day %d while you were in the Long. %s: %s. %s still owing.' % (
                    fell, ('Paid as you lifted from %s' % port) if lifting else ('Paid at %s' % port), core.mk(pay), core.mk(ship['Balance'])))
            else:
                out.append('THE PAPER. Paid the Greyline Trust %s. %s still owing.' % (core.mk(pay), core.mk(ship['Balance'])))
            if 'first-payment' not in state['Flags']:
                state['Flags'].append('first-payment')
                state['Pending'] = 'tut:day56'
                from . import life as lifemod          # (month_end has its own 'life': life support)
                lifemod.add(state, 'Met the first payment to the Trust. Captain now, not Acting-Captain.')
            if ship['Balance'] <= 0:
                out.append('*** THE LAST PAYMENT. %s is yours, every rivet. The Trust offers you a bigger paper the same day. ***' % ship['Name'])
                state['Flags'].append('paid-in-full')
                from . import life as lifemod          # (month_end has its own 'life': life support)
                lifemod.add(state, "Made the last payment. The ship is nobody's but the captain's.")      # Shakespeare 19:15
        else:
            from . import talents
            would_rise = not in_grace or ship['Missed'] + 1 >= 2
            if (would_rise or ship['Missed'] + 1 >= 3) and talents.has_talent(state, 'unshakeable-paper') and 'unshakeable-paper-used' not in state['Flags']:
                state['Flags'].append('unshakeable-paper-used')
                if core.check(state, 'Admin', 15, 'legal counter-filing (Unshakeable Paper)'):
                    ship['Missed'] = 0
                    if 'flagged' in state['Flags']:
                        state['Flags'].remove('flagged')
                    out.append('THE PAPER. Unshakeable Paper: your legal counter-filing stays the Trust notice. No 5%% penalty, and the balance remains %s.' % core.mk(ship['Balance']))
                    continue
                out.append('THE PAPER. Unshakeable Paper: the clerk rejects your counter-filing.')
            ship['Missed'] += 1
            state.setdefault('Stats', {})['PayRun'] = 0
            from . import life as lifemod          # (month_end has its own 'life': life support)
            lifemod.add(state, 'Missed a payment. The Trust wrote it down.')      # Shakespeare 19:15
            from . import commissions                     # s6.4: -5 a missed paper payment
            commissions.trade_add(state, -5, 'a missed payment.')
            rise = not in_grace or ship['Missed'] >= 2            # 18:00 1c: in the grace the rise starts on the second miss in a row
            if rise:
                ship['Balance'] = int(ship['Balance'] * (100 + paper['MissedRise']) / 100.0)
            state['Rep']['TR'] = state['Rep'].get('TR', 0) - 2
            if 'first-payment' not in state['Flags'] and 'first-missed' not in state['Flags']:
                state['Flags'].append('first-missed')
                state['Pending'] = 'tut:day56-missed'
            out.append(('THE PAPER. You cannot make the payment of %s. The balance rises five percent to %s, and a Trust letter is waiting at the port office.' % (
                core.mk(due), core.mk(ship['Balance']))) if rise else
                ("THE PAPER. You cannot make the payment of %s. The Trust's grace: the balance stays at %s this once. A second miss in a row raises it." % (
                core.mk(due), core.mk(ship['Balance']))))
            if ship['Missed'] == 2:
                state['Rep']['TR'] -= 2
                out.append('Two in a row. The ship is flagged: Charter customs will look at you twice.')
                if 'flagged' not in state['Flags']:
                    state['Flags'].append('flagged')
            if ship['Missed'] >= 3:
                out.append('Three in a row. There is a Trust crew at the airlock.')
                ask = min(paper['RepoPay'], ship['Balance'])   # SF-70 (Gandor 12-09 12:08 a): never more than is owed
                if state['Marks'] >= ask:
                    state['Marks'] -= ask
                    ship['Balance'] = max(0, ship['Balance'] - ask)
                    ship['Missed'] = 0
                    out.append('You pay %s on the spot. They leave. They are not sorry.' % core.mk(ask))
                else:
                    out.append('You do not have the %s.' % core.mk(ask))
                    from . import selwood                   # Gandor 18:00 4: the first time, Mister Selwood is at the counter
                    if selwood.offer(state, ask):
                        return
                    out.append('They take the keys.')
                    state['Screen'] = 'over'
                    state['Over'] = 'The Greyline Trust took the ship.'
                    from . import life as lifemod          # (month_end has its own 'life': life support)
                    lifemod.add(state, 'The Trust took the %s. Walked down the ramp with one bag.' % ship['Name'])      # Shakespeare 19:15
                    return
    if state['Marks'] < 0:
        out.append('You are %s in the red. The crew have noticed.' % core.mk(-state['Marks']))


def says(state, section, kind, **fields):
    """One of the ship's own lines (data/ship-lines.json, Shakespeare S6), taken in turn so no die is spent on it. None if there is no such line."""
    try:
        entry = core.by_file('ship-lines.json')[section][kind]
    except (KeyError, OSError, ValueError):
        return None
    lines = entry['Lines'] if isinstance(entry, dict) else entry
    if not lines:
        return None
    said = state.setdefault('Said', {})
    n = said.get(kind, 0)
    said[kind] = n + 1
    text = lines[n % len(lines)].replace('{ship}', state['Ship']['Name'])
    for k, v in fields.items():
        text = text.replace('{%s}' % k, str(v))
    return None if '{' in text else text


def _spec_room(ship):
    from . import specialty                          # SF-16: specialty lots take hold room too
    return specialty.room_used({'Ship': ship})


def cargo_touched(state):
    """The hold was emptied by force: a courier's sealed cargo is not whole any more (its +15% for "the cargo whole" goes)."""
    t = state.get('Job')
    if isinstance(t, dict) and t.get('Kind') == 'courier':
        t['CargoLost'] = True


def towed(state, cap=None):
    """Beaten, not dead: dead in space, towed to a yard and billed (G3 5: five percent of hull price)."""
    ship, out = state['Ship'], state['Out']
    lost = sum(ship['Cargo'].values()) + len(ship.get('Spec', []))     # SF-16: the specialty lots go with the rest
    ship['Cargo'] = {}
    cargo_touched(state)
    from . import freight
    freight.lose(state)                                                 # G10 3: towed, the freight is gone too
    ship['Spec'] = []
    ship['Fighters'] = 0
    ship['Hp'] = max(1, ship['MaxHp'] // 2)
    bill = price_used(ship['Hull']) * 5 // 100
    if cap:
        bill = min(bill, int(cap))        # G3 v1.3 X6: at ratings F and E the bill is capped at one payment
    if ship['Balance'] > 0 or state['Marks'] < bill:
        ship['Balance'] += bill               # Doc v0: the Trust pays the tug and writes it onto the paper (Gandor to rule)
        how = 'The Trust pays the tug and adds it to your paper: %s owing now.' % core.mk(ship['Balance'])
    else:
        state['Marks'] -= bill
        how = 'You pay it.'
    state['Day'] += 5
    out += ['', 'The lights go out. For a long time there is only the sound of your own breathing.',
            'A tug finds you five days later. They tow %s in, patch her to half strength, and present a bill for %s. %s' % (ship['Name'], core.mk(bill), how)]
    if lost:
        out.append('The hold is empty: %d lot%s of cargo gone.' % (lost, '' if lost == 1 else 's'))
    port = [x['Name'] for x in state['Sector']['Systems'] if x['Id'] == state['At']][0]
    line = says(state, 'Fight', 'towed', port=port, sum=core.mk(bill), days=5)
    if line:
        out.append(line)
    state['Stats']['Towed'] = state['Stats'].get('Towed', 0) + 1


def recruits(state, system):
    """Who is looking for a berth at this port (the same faces all visit)."""
    rng.push(rng.day_seed(state['Seed'], state['Day'] * 31 + int(system['Id'][1:])))
    crew = core.data()['Crew']
    pay = core.data()['Upkeep']['Wages']
    from . import quirks
    hard = quirks.has(state, 'hard-luck-ship')           # SF-18: crew ask 10% more to sign on a hard-luck ship
    out = []
    firsts = rng.shuffled(crew['First'])
    for n in range(3):
        role = rng.choice(list(crew['Roles']))
        lvl = rng.weighted([{'L': 1, 'W': 5}, {'L': 2, 'W': 3}, {'L': 3, 'W': 1}], 'W')['L']
        out.append({'Name': '%s %s' % (firsts[n], rng.choice(crew['Last'])), 'Role': role, 'Skill': crew['Roles'][role], 'Level': lvl,
                    'Pay': (pay[role] + 200 * (lvl - 1)) * (11 if hard else 10) // 10})
    rng.pop()
    return [r for r in out if r['Name'] not in [c['Name'] for c in state['Ship']['Crew']]]


def drive_words(ship):
    """GEM-501: what a hurt drive means, before it strands her."""
    from . import systems
    lvl = systems.level(ship, 'drive')
    if lvl >= systems.DOWN:
        return ['  THE DRIVE IS DOWN: she cannot go Long until a yard, a spare part or a tug sees to it.']
    return []


def sheet(state):
    ship = state['Ship']
    w, life, over = cycle_cost(state)
    lines = ['%s, a %s.' % (ship['Name'], ship['Class']),
             '  Hull %d/%d   Shield soaks %d a hit   Fuel for %d of %d spans   A %d-span drive' % (ship['Hp'], ship['MaxHp'], ship['Soak'], ship['Fuel'],
                                                                                      ship['MaxFuel'], ship['Span']),
             ] + drive_words(ship) + [
             '  Hold %d lots (%d used)   Cabins %d   Ice berths %d   Turrets %d   Fighters %d of %d' % (
                 ship['Holds'], sum(ship['Cargo'].values()) + ship['Sealed'] + _spec_room(ship), ship['Cabins'], ship['Ice'], ship['Turrets'], ship['Fighters'], ship['Bays']),
             '  The paper: %s owing to the Greyline Trust, %s every 28 days. Next due day %d: %s.' % (core.mk(ship['Balance']), core.mk(ship['Payment']), state['Due'],
                                                                                                    pay_words(state))
             if ship['Balance'] > 0 else '  She is yours. Nothing owing.',
             '  Each cycle: wages %s, life support %s, overhaul fund %s.' % (core.mk(w), core.mk(life), core.mk(over)), '']
    if ship['Crew']:
        lines.append('  CREW:')
        lines += ['    %-18s %-10s %s %d   %s a cycle' % (c['Name'], c['Role'], c['Skill'], c['Level'], core.mk(c['Pay'])) for c in ship['Crew']]
    else:
        lines.append('  No crew. You are doing every job yourself.')
    from . import quirks
    q = quirks.lines(ship)
    if q:
        lines += ['', '  HER QUIRKS:'] + q                    # SF-18
    return lines

"""commissions.py - hired work (RULINGS-G3 section 6). A commission is a contract: who is paying, what for, on what terms.
Pay is per squad per week by your Unit Rating, times the kind of work. Until you carry marines, the ship and her crew count as one squad.
Before signing you negotiate the terms (Gandor RULINGS 18:00 item 2, negotiate.py): the old sliders are replaced.
Three commissions done without breaking one raise the rating a letter: F up to A. Better employers open as it rises."""
from . import core, rng, sector, shipfight

LETTERS = ['F', 'E', 'D', 'C', 'B', 'A']
KINDS = {'courier': 'Courier', 'escort': 'Escort', 'picket': 'Picket', 'raid': 'Raid'}
FOE_FOR = {'escort': 'raider', 'picket': 'corsair', 'raid': 'wake'}


FOE_WORDS = {'wasp': 'a lone Wasp, no hull behind it', 'wasps': 'a pair of Wasps, no hull behind them', 'raider': 'a lowlane Tern', 'even': 'a hull the match of your own',
             'wake': 'a Red Wake raider with a wing of Wasps', 'corsair': 'an armed Skua'}


def foe_for(kind, rank):
    """G3 v1.3 X6: the enemy scales with the rating. F and E meet fighters only; D and C a lowlane Tern; B and A an even hull."""
    if kind == 'courier':
        return None
    if kind == 'raid':
        return 'wake' if rank >= 4 else 'raider'
    return 'wasp' if rank < 1 else 'wasps' if rank < 2 else ('raider' if rank < 4 else 'even')


def rules():
    return core.data()['Commissions']


def rating(state):
    return LETTERS[min(5, state.get('Unit', 0) // rules()['PerThree'])]


# ---------------------------------------------------------------- GM-DESIGN s6.4: the captain's TRADE RATING (NetRunner)
# Points: +1 a 5,000 mk of profit on cargo sold; +2 a freight or mail contract delivered on time; -3 one late; -5 a missed
# paper payment. Letters at 4 / 10 / 24 / 52 / 100 points. It is the number rivals and enemies scale to (s5).
TRADE_AT = [4, 10, 24, 52, 100]
PROFIT_PER_POINT = 5000


def letter_for(points):
    return LETTERS[sum(1 for t in TRADE_AT if points >= t)]


def trade_points(state):
    return int(state.get('TradePts', 0))


def trade_rating(state):
    return letter_for(trade_points(state))


def trade_add(state, n, why):
    before = trade_rating(state)
    state['TradePts'] = trade_points(state) + int(n)
    if trade_rating(state) != before and int(n) > 0:
        state['Out'].append('*** TRADE RATING %s. %s ***' % (trade_rating(state), why[:1].upper() + why[1:]))


def trade_profit(state, gain):
    """Profit on cargo sold: a point for every 5,000 (losses do not take points back)."""
    if gain <= 0:
        return
    carry = int(state.get('TradeCarry', 0)) + int(gain)
    n, state['TradeCarry'] = divmod(carry, PROFIT_PER_POINT)
    if n:
        trade_add(state, n, 'the exchange knows your name now.')


def squads(state):
    return max(1, sum(1 for c in state['Ship']['Crew'] if c['Role'] == 'Marine') // 4 + 1)


def offers(state, system):
    """Three commissions on the board. The same three for as long as you stay."""
    if state.get('Offers', {}).get('Key') == [system['Id'], state['Day']]:
        return state['Offers']['List']
    rng.push(rng.day_seed(state['Seed'], state['Day'] * 17 + int(system['Id'][1:])))
    r = rules()
    letter = rating(state)
    open_to = r['Employers'][letter]
    kinds = ['courier', 'courier', 'escort', 'picket'] + (['raid'] if LETTERS.index(letter) >= 2 else [])
    others = [s for s in state['Sector']['Systems'] if s['Id'] != system['Id']]
    near = sorted(others, key=lambda s: sector.distance(state, system['Id'], s['Id']))[:8]
    out = []
    for i in range(3):
        kind = rng.choice(kinds)
        target = rng.choice([s for s in near if s['Pattern']] if kind == 'courier' else [s for s in near if s['Danger'] >= 1] or near)
        if kind == 'raid':
            target = rng.choice([s for s in others if s['Faction'] in ('RW', 'LL')])
        dist = max(1, sector.distance(state, system['Id'], target['Id']))
        holder = target['Faction'] if kind in ('picket', 'escort') and target['Faction'] in open_to else system['Faction']
        client = holder if holder in open_to else ('FH' if system['Faction'] != 'DO' else 'DO')
        if kind == 'picket' and target['Danger'] < 1:
            kind = 'courier'
        weeks = max(2, min(8, dist + rng.randint(1, 2)))
        pay = int(r['SquadWeek'][letter] * r['Kind'][kind] * weeks * squads(state) * (1.10 if client == 'VA' else 1.0))
        out.append({'Kind': kind, 'Client': client, 'From': system['Id'], 'Target': target['Id'], 'Pay': pay, 'Salvage': 50, 'Support': kind != 'courier', 'Weeks': weeks,     # 20:05 1b: the client repairs her fights
                    'By': state['Day'] + 7 * weeks, 'Holds': rng.randint(1, 2), 'Fails': 0, 'Used': [],
                    'Foe': foe_for(kind, max(0, min(5, LETTERS.index(letter) + shipfight.style_step(state))))})     # 18:00 5: the style's step
    rng.pop()
    state['Offers'] = {'Key': [system['Id'], state['Day']], 'List': out}
    return out


def bonus(t):
    return int(t['Pay'] * rules()['Bonus'])


def cap(name):
    return name[0].upper() + name[1:]


def describe(state, t):
    client = core.group(t['Client'])['Name']
    target = sector.get(state, t['Target'])['Name']
    text = {'courier': '%s needs %d sealed lot%s at %s. No questions, no peeking.' % (cap(client), t['Holds'],
                                                                                 '' if t['Holds'] == 1 else 's', target),
            'escort': 'A freighter is running to %s and the lane is not safe. Bring her in whole.' % target,
            'picket': 'Hold the approaches to %s. Something has been taking ships there.' % target,
            'raid': 'A raider chief is laid up off %s. They want it finished.' % target}[t['Kind']]
    dist = sector.distance(state, state['At'], t['Target'])
    where = 'here' if dist == 0 else ('%d span%s from here on a one-span drive' % (dist, '' if dist == 1 else 's')) if dist < 9 else 'beyond a one-span drive'
    enemy = ['  Expect: %s.' % FOE_WORDS[t['Foe']]] if t.get('Foe') else []
    return ['%s commission for %s, at %s (%s). %d weeks.' % (KINDS[t['Kind']].upper(), client, target, where, t['Weeks']), '  ' + text] + enemy + [
            '  Pay %s, %s. Salvage %d%%. %s Due day %d.' % (
                core.mk(t['Pay']), 'more for each hard part met', t['Salvage'], 'They cover repairs.' if t['Support'] else 'Repairs are yours.', t['By'])]

SLIDERS = {'pay': 'Give up 10 percent of salvage for 5 percent more pay.', 'salvage': 'Take 5 percent less pay for 10 percent more salvage.',
           'support': 'They cover repairs, for 15 percent less pay.'}


def slide(state, t, which):
    if which in t['Used'] or which not in SLIDERS:
        return
    t['Used'].append(which)
    pc = state['Pc']
    skill = 'Admin' if core.rank(pc, 'Admin') >= core.rank(pc, 'Broker') else 'Broker'
    dc = rules()['SliderDC'] + 2 * t['Fails']
    if core.check(state, skill, dc, 'working the %s clause' % which):
        if which == 'pay':
            t['Pay'] = int(t['Pay'] * 1.05)
            t['Salvage'] -= 10
        elif which == 'salvage':
            t['Pay'] = int(t['Pay'] * 0.95)
            t['Salvage'] += 10
        else:
            t['Pay'] = int(t['Pay'] * 0.85)
            t['Support'] = True
        state['Out'].append('The agent initials the change.')
    else:
        t['Fails'] += 1
        state['Out'].append('The agent closes the folder halfway. "That clause stands, Captain." The next one will be harder.')


def sign(state, t):
    if state.get('Job'):
        return
    t['Holds'] = t['Holds'] if t['Kind'] == 'courier' else 0
    if t['Kind'] == 'courier':
        from . import trade
        if trade.free_holds(state) < t['Holds']:
            state['Out'].append('You do not have %d empty lots of hold for the sealed cargo.' % t['Holds'])
            return
        state['Ship']['Sealed'] += t['Holds']
    state['Job'] = dict(t)
    state['Offers']['List'].remove(t)
    from . import negotiate                       # Gandor 18:00 2: the advance and the allowance, now
    state['Out'].append('You sign. The agent signs under you. "Now it\'s real."')
    state['Out'].extend(negotiate.on_sign(state, state['Job']))
    state['Out'].append('Paid on completion%s.' % (' (the rest)' if state['Job'].get('Paid') else ''))
    state['Out'].append('%s> Commission logged. Try not to embarrass us.' % state['Ship']['Name'])


def on_arrive(state):
    """At the target: does the commission come due here?"""
    t = state.get('Job')
    if not t or t['Target'] != state['At'] or t.get('Fought'):
        return False
    if t['Kind'] == 'courier':
        return _close(state, True)
    here = sector.here(state)
    faction = 'RW' if here['Faction'] == 'RW' or rng.chance(50) else 'LL'
    foe = shipfight.make_foe(t['Foe'], faction, hull=state['Ship']['Hull'] if t['Foe'] == 'even' else None)
    t['Fought'] = True
    text = {'escort': ['Half a day out from %s, a drive flare lights up astern of the freighter you are minding.' % here['Name'],
                       '%s> Contact. And I do not think they are here to trade.' % state['Ship']['Name']],
            'picket': ['You hold the approaches to %s for two days. On the third, something moves out from behind a dead moon.' % here['Name']],
            'raid': ['%s. The chief\'s ship is laid up exactly where the client said, drive cold. They see you at the same moment.' % here['Name']]}[t['Kind']]
    shipfight.start(state, [foe], why='commission', then={'Job': True, 'Salvage': t['Salvage'], 'NoFlee': t['Kind'] == 'raid', 'TowCap': core.data()['Paper']['Payment'] if LETTERS.index(rating(state)) < 2 else None}, can_hail=False, text=text,
                    band='long' if t['Kind'] != 'raid' else 'medium')
    return True


def after_fight(state, how):
    if state.get('Job'):
        _close(state, how == 'won')


def _close(state, ok):
    t, out, ship = state['Job'], state['Out'], state['Ship']
    client = core.group(t['Client'])
    if t['Kind'] == 'courier':
        ship['Sealed'] = max(0, ship['Sealed'] - t['Holds'])
    late = state['Day'] > t['By']
    out.append('')
    if ok:
        from . import negotiate                   # Gandor 18:00 2: the advance is off the balance; each hard part met, +15%
        pay = t['Pay'] - int(t.get('Paid', 0))
        out.append('COMMISSION DONE. %s pays %s%s.' % (cap(client['Name']), core.mk(pay), ' (the advance was paid at signing)' if t.get('Paid') else ''))
        met = negotiate.hard_met(state, t, late)
        for h in met:
            extra = t['Pay'] * negotiate.HARD_BONUS // 100
            pay += extra
            out.append('The hard part, %s: +%s.' % (negotiate.HARD[h], core.mk(extra)))
        if met:
            out.append('The agent reads the report twice. "You did it the hard way. Here\'s the bonus."')
        missed = [negotiate.HARD[h] for h in t['Hard'] if h not in met]
        if missed:
            out.append('Not met: %s. No bonus for %s.' % ('; '.join(missed), 'it' if len(missed) == 1 else 'them'))
        state['Marks'] += pay
        from . import selwood
        selwood.earned(state, pay)
        if t['Support'] and ship['Hp'] < ship['MaxHp']:
            out.append('Support clause: their yard makes good %d hull.' % (ship['MaxHp'] - ship['Hp']))
            ship['Hp'] = ship['MaxHp']
        before = rating(state)
        state['Unit'] = state.get('Unit', 0) + 1
        state['Rep'][t['Client']] = state['Rep'].get(t['Client'], 0) + 1
        state['Stats']['Jobs'] = state['Stats'].get('Jobs', 0) + 1
        core.gain_xp(state, core.data()['Xp']['Commission'], 'a commission done')
        if rating(state) != before:
            out.append('*** UNIT RATING %s. New employers will talk to you now. ***' % rating(state))
    else:
        out.append('COMMISSION BROKEN. %s pays nothing, and the Hands hear of it.' % cap(client['Name']))
        state['Unit'] = max(0, (state.get('Unit', 0) // rules()['PerThree'] - 1) * rules()['PerThree'])
        state['Rep'][t['Client']] = state['Rep'].get(t['Client'], 0) - 3
        state['Rep']['FH'] = state['Rep'].get('FH', 0) - 1
        from . import law                             # G10 4: -1 for breaking a commission
        law.move(state, -1, 'you broke a commission')
    state['Job'] = None
    return False

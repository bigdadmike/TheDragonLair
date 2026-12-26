"""boarding.py - a personal fight on your own deck (NetRunner for Doc, N1, 2026-11-30). A module, not a patch.

You and up to three hands against a boarding party. d20, every roll shown, short rounds: you give ONE order and
everyone standing on your side acts on it, then they answer. Three compartments: the lock, the corridor, the bridge.
You can fall back twice; at the bridge there is nowhere left to go.
  fire            Gun Combat + DEX against their Defence, at range
  close           close to melee: Melee + STR, harder hits, cover stops counting, and nobody falls back out of it cheaply
  cover           get behind something: +Defence until you move or close; your side fires at a penalty
  back            fall back to the next compartment: they must come through the hatch after you, in the open
  patch           the best Medic aboard gets a wounded or downed hand back up (the medic does not fire that round)
  yield           they take the cargo and a share of the strongbox, and go
Nobody dies of one bad roll. A hand at 0 is DOWN, not dead, and is on their feet again after the fight. A lost fight
is a ransom if you can pay it and a prize court if you cannot; it is never the end of the captain.

A screen is three functions: body(state), options(state), act(state, cmd). Everything said goes to state['Out'].
This module keeps its data under ONE key, state['Boarding']: the fight while it runs; when it is over, the result
{'Over': True, 'How': 'won' | 'broke' | 'yielded' | 'ransomed' | 'taken', ...} for the game to read.
No Tk, no file writes, no random: the dice are rng's.

EVERY NUMBER IS A PLACEHOLDER until Gandor rules it. They are all in RULES, each with a name; data/tuning.json may
override any of them under the group "Boarding".
"""
from . import core, dice, freight, rng, ship as shipmod, talents, trade, tuning

SCREEN = 'boarding'
KEY = 'Boarding'
ROOMS = ('the lock', 'the corridor', 'the bridge')

RULES = {
    'HandsMax': 3,            # hands who fight beside you
    'HpBase': 10,             # level 1 hit points start here (REV-01 CHANGE 6: 10 + END mod + 2 per term)
    'OutnumberBy': 1,         # a party never sends more than your side plus this many through the lock (a lone captain meets two)
    'HpPerTerm': 2,           # yours: + this for each career term served, in any career (REV-01 CHANGE 6)
    'HpPerLevel': 2,          # yours: + this for each level gained past 1 (SF-91)
    'HpPerLevelHighEnd': 3,   # yours: + this per level past 1 when END modifier is +1 or higher (SF-91)
    'HpPerEndMod': 1,         # yours: + this for each point of END modifier at level 1 (REV-01 CHANGE 6)
    'HpPerHandLevel': 2,      # a hand's: + this for each level of their one skill
    'DefenceBase': 10,        # Defence = this + DEX modifier (you) or + hand level // 2 (a hand)
    'CoverDefence': 4,        # + to Defence behind cover (guns only; it counts for nothing in melee)
    'CoverFirePenalty': -2,   # your side's guns while it keeps its heads down
    'HatchBonus': 2,          # your side's guns against a party coming through a hatch after you
    'GunDamage': '1d6',
    'MeleeDamage': '1d6',
    'MeleeDamageBonus': 1,    # melee hits harder than a snap shot
    'MarineBonus': 2,         # a Marine is paid for this: + to hit, guns and blades
    'HandUnskilled': 0,       # to-hit of a hand whose trade is not fighting (a steward with a wrench)
    'PatchDc': 12,            # Medic check to get someone back up
    'PatchHeal': '1d4',       # what they come back up with / what a wounded one gets back
    'BreakShare': 50,         # percent of the party down at which the rest break for their boat
    'YieldShare': 10,         # percent of the strongbox they take if you yield
    'RansomShare': 25,        # percent of the strongbox they take if you lose and can pay
    'RansomFloor': 500,       # below this in the strongbox there is nothing to ransom you with
    'PrizeNote': 5000,        # marks added to what you owe on the ship when a prize court hands her back
    'TakenDays': 6,           # days lost when she is taken as a prize
    'RansomDays': 1,
    'WonXp': 150,
    'LostXp': 40,
    'LootPerBoarder': 120,    # marks in their pockets, each one you put down
}

PARTIES = {
    # who comes through the lock: how many, their hit points, to-hit with gun and blade, Defence, and what they are called
    'raiders': {'Count': 3, 'Hp': 6, 'Gun': 1, 'Melee': 1, 'Defence': 11, 'What': 'lowlane raiders', 'One': 'raider'},
    'wake': {'Count': 4, 'Hp': 8, 'Gun': 2, 'Melee': 3, 'Defence': 12, 'What': 'a Red Wake boarding party', 'One': 'boarder'},
    'marines': {'Count': 4, 'Hp': 9, 'Gun': 3, 'Melee': 2, 'Defence': 13, 'What': 'a customs boarding detail', 'One': 'marine'},
}
BOARDER_NAMES = ['Scar', 'Lodge', 'Stroop', 'Garn', 'Hook', 'Maddox', 'Yeske', 'Feldt', 'Crow', 'Ditch', 'Quoin', 'Odrik']


def rule(name):
    return tuning.tune('Boarding', name, RULES[name])


def roll_dice(text):
    n, sides = str(text).split('d')
    return core.d(int(n), int(sides))


# ---------------------------------------------------------------- who is in the fight

def captain_hp(pc):
    end_mod = core.mod(pc['Abilities']['END'])
    terms = pc.get('Terms', 0)
    n_terms = terms if isinstance(terms, int) else len(terms)
    lvl = max(1, int(pc.get('Level', 1)))
    per_lvl = rule('HpPerLevelHighEnd') if end_mod >= 1 else rule('HpPerLevel')
    hp = rule('HpBase') + rule('HpPerEndMod') * end_mod + rule('HpPerTerm') * n_terms + per_lvl * (lvl - 1)
    return max(4, hp)


def _captain(pc):
    hp = captain_hp(pc)
    return {'Name': pc['Name'], 'You': True, 'Role': 'Captain', 'Hp': hp, 'MaxHp': hp, 'Down': False,
            'Gun': [(core.rank(pc, 'Gun Combat'), 'Gun Combat'), (core.mod(pc['Abilities']['DEX']), 'DEX')],
            'Melee': [(core.rank(pc, 'Melee'), 'Melee'), (core.mod(pc['Abilities']['STR']), 'STR')],
            'Defence': _gear_defence(pc), 'GunDice': _gear_dice(pc, 'Gun Combat'), 'MeleeDice': _gear_dice(pc, 'Melee'),
            'Medic': sum(a for a, _ in core.skill_parts(pc, 'Medic')) if pc.get('Skills', {}).get('Medic') is not None else None}


def _gear_defence(pc):
    from . import gear                                   # SF-20: armour, when it beats 10 + DEX
    return gear.defence(pc, rule('DefenceBase'), core.mod(pc['Abilities']['DEX']))[0]


def _gear_dice(pc, skill):
    from . import gear                                   # SF-20: the captain's own gun or blade sets the damage
    w = gear.weapon(pc, skill)
    base = rule('MeleeDamage' if skill == 'Melee' else 'GunDamage')
    return w['Dice'] if w and gear._dice_avg(w['Dice']) >= gear._dice_avg(base) else None      # GEM-505: a knife never hits softer than bare hands


def _hand(c):
    level = int(c.get('Level', 1))
    hp = rule('HpBase') + rule('HpPerHandLevel') * level
    if c.get('Role') == 'Marine':
        gun = [(level, 'Gun Combat'), (rule('MarineBonus'), 'Marine')]
        blade = [(level, 'Melee'), (rule('MarineBonus'), 'Marine')]
    else:
        gun = [(rule('HandUnskilled'), 'no fighter')]
        blade = [(rule('HandUnskilled'), 'no fighter')]
    return {'Name': c['Name'], 'You': False, 'Role': c.get('Role', 'Hand'), 'Hp': hp, 'MaxHp': hp, 'Down': False, 'Gun': gun, 'Melee': blade,
            'Defence': rule('DefenceBase') + level // 2, 'Medic': level if c.get('Skill') == 'Medic' else None}


def pick_hands(crew):
    """Up to three hands stand with you: Marines first, then a Medic, then whoever is senior. The rest keep the ship."""
    order = sorted(range(len(crew)), key=lambda i: (0 if crew[i].get('Role') == 'Marine' else 1 if crew[i].get('Skill') == 'Medic' else 2, -int(crew[i].get('Level', 1)), i))
    return [crew[i] for i in order[:rule('HandsMax')]]


def make_party(kind, facing=4):
    """The party for a side of this many: the kind's full count, but never more than the side plus OutnumberBy."""
    p = PARTIES[kind]
    names = rng.shuffled(BOARDER_NAMES)[:max(1, min(p['Count'], int(facing) + rule('OutnumberBy')))]
    return [{'Name': n, 'Hp': p['Hp'], 'MaxHp': p['Hp'], 'Down': False, 'Gun': [(p['Gun'], 'Gun Combat')], 'Melee': [(p['Melee'], 'Melee')],
             'Defence': p['Defence']} for n in names]


def start(state, kind='raiders', why='', then=None, text=None):
    """Open the fight. kind is a key of PARTIES. The screen becomes 'boarding'; the one before it is kept to go back to."""
    p = PARTIES[kind]
    side = [_captain(state['Pc'])] + [_hand(c) for c in pick_hands(state['Ship']['Crew'])]
    state[KEY] = {'Over': False, 'Kind': kind, 'What': p['What'], 'One': p['One'], 'Side': side, 'Party': make_party(kind, len(side)), 'Round': 1, 'Room': 0,
                  'Melee': False, 'Cover': False, 'Hatch': False, 'Why': why, 'Then': then or {}, 'Back': state.get('Screen', 'port')}
    state['Screen'] = SCREEN
    state['Out'] += list(text or ['The lock cycles without your leave. %s, through %s.' % (p['What'].capitalize(), ROOMS[0])])


# ---------------------------------------------------------------- reading the fight

def fight(state):
    f = state.get(KEY)
    return f if f and not f.get('Over') else None


def standing(people):
    return [p for p in people if not p['Down']]


def _bar(now, top):
    n = 0 if top <= 0 else int(round(6.0 * max(0, now) / top))
    return '[' + '#' * n + '-' * (6 - n) + ']'


def my_defence(f, who):
    return who['Defence'] + (rule('CoverDefence') if f['Cover'] and not f['Melee'] else 0)


def my_parts(f, who):
    """What one of yours brings to an attack this round, each bonus with its reason."""
    if f['Melee']:
        return list(who['Melee'])
    parts = list(who['Gun'])
    if f['Cover']:
        parts.append((rule('CoverFirePenalty'), 'from cover'))
    if f['Hatch']:
        parts.append((rule('HatchBonus'), 'they are in the hatch'))
    return parts


def medic(f):
    """Whoever standing on your side is the best Medic, or None when nobody is one."""
    best = None
    for p in standing(f['Side']):
        if p['Medic'] is not None and (best is None or p['Medic'] > best['Medic']):
            best = p
    return best


def patient(f):
    """Who the medic goes to: the worst hurt, so someone down (at 0) comes first. None when everyone is whole."""
    hurt = [p for p in f['Side'] if p['Hp'] < p['MaxHp']]
    return min(hurt, key=lambda p: p['Hp'] / float(p['MaxHp'])) if hurt else None


def broke(f):
    down = len(f['Party']) - len(standing(f['Party']))
    return down * 100 >= len(f['Party']) * rule('BreakShare')


def body(state):
    f = state.get(KEY) or {}
    if f.get('Over') or not f:
        return ['The deck is quiet.']
    where = 'hand to hand' if f['Melee'] else ('behind cover' if f['Cover'] else 'in the open')
    lines = ['ROUND %d. %s. You are %s.%s' % (f['Round'], ROOMS[f['Room']].capitalize(), where,
                                             ' There is nowhere left to fall back to.' if f['Room'] == len(ROOMS) - 1 else ''), '', 'YOUR SIDE']
    for p in f['Side']:
        lines.append('  %-18s %-9s %s %d/%d  Defence %d%s' % (p['Name'], p['Role'], _bar(p['Hp'], p['MaxHp']), max(0, p['Hp']), p['MaxHp'], my_defence(f, p),
                                                          '  DOWN' if p['Down'] else ''))
    lines += ['', 'THEM: %s' % f['What']]
    for e in f['Party']:
        lines.append('  %-18s %-9s %s %d/%d  Defence %d%s' % (e['Name'], f['One'], _bar(e['Hp'], e['MaxHp']), max(0, e['Hp']), e['MaxHp'], e['Defence'],
                                                          '  DOWN' if e['Down'] else ''))
    return lines


def _odds(f, melee=None, cover=None, hatch=False):
    """The chance of the first of yours standing to hit the first of theirs standing, in percent, for a label."""
    mine, theirs = standing(f['Side']), standing(f['Party'])
    if not mine or not theirs:
        return 0
    look = dict(f, Melee=f['Melee'] if melee is None else melee, Cover=f['Cover'] if cover is None else cover, Hatch=hatch)
    return dice.odds(my_parts(look, mine[0]), theirs[0]['Defence'])


def _odds_words(f, melee=None, cover=None, hatch=False):
    """GEM-505: the chance of everyone on your side, not only the captain's: '35% each' when all are alike, else 'you 35%,
    Prew 50%, Halloran 50%'."""
    mine, theirs = standing(f['Side']), standing(f['Party'])
    if not mine or not theirs:
        return '0%'
    look = dict(f, Melee=f['Melee'] if melee is None else melee, Cover=f['Cover'] if cover is None else cover, Hatch=hatch)
    each = [(p, dice.odds(my_parts(look, p), theirs[0]['Defence'])) for p in mine]
    if len({o for _, o in each}) == 1:
        return '%d%%%s' % (each[0][1], '' if len(each) == 1 else ' each')
    return ', '.join('%s %d%%' % ('you' if p.get('You') else p['Name'].split(' ')[0], o) for p, o in each)


def options(state):
    f = fight(state)
    if not f:
        return [('Stand down.', 'done')]
    if not standing(f['Party']) or not standing(f['Side']):
        return [('Stand down.', 'done')]
    n = len(standing(f['Side']))
    o = []
    if f['Melee']:
        o.append(('Fight on, hand to hand. (%d of you: %s)' % (n, _odds_words(f)), 'close'))
    else:
        o.append(('Fire. (%d of you: %s)' % (n, _odds_words(f, hatch=f['Hatch'])), 'fire'))
        o.append(('Close to melee. (%s; harder hits; cover stops counting for both sides)' % _odds_words(f, melee=True), 'close'))
        if not f['Cover']:
            o.append(('Take cover. (+%d Defence; you fire at %+d: %s)' % (rule('CoverDefence'), rule('CoverFirePenalty'), _odds_words(f, cover=True)), 'cover'))
    if f['Room'] < len(ROOMS) - 1:
        o.append(('Fall back to %s. (They must come through the hatch after you.)' % ROOMS[f['Room'] + 1], 'back'))
    doc, who = medic(f), patient(f)
    if doc is not None and who is not None and who is not doc:
        if talents.has_talent(state, 'field-surgeon'):
            bonus = max(0, int(doc['Medic'] or 0))
            if doc['You']:
                o.append(('Patch %s yourself. (Field Surgeon: free action, 1d6+%d HP; you still fire)' % (who['Name'], bonus), 'patch'))
            else:
                o.append(('%s patches %s. (Field Surgeon: free action, 1d6+%d HP; %s still fires)' % (
                    doc['Name'], 'you' if who['You'] else who['Name'], bonus, doc['Name']), 'patch'))
        else:
            chance = dice.odds([(doc['Medic'], 'Medic')], rule('PatchDc'))
            if doc['You']:
                o.append(('Patch %s yourself. (Medic, DC %d, %d%%; you do not fire)' % (who['Name'], rule('PatchDc'), chance), 'patch'))
            else:
                o.append(('%s patches %s. (Medic, DC %d, %d%%; %s does not fire)' % (doc['Name'], 'you' if who['You'] else who['Name'], rule('PatchDc'), chance, doc['Name']), 'patch'))
    o.append(('Yield. (They take the cargo and %d%% of the strongbox, and go.)' % rule('YieldShare'), 'yield'))
    return o


# ---------------------------------------------------------------- the round

def _hurt(target, dmg, out, yours):
    target['Hp'] -= dmg
    if target['Hp'] <= 0:
        target['Hp'] = 0
        target['Down'] = True
        out.append('  %d damage. %s is DOWN%s.' % (dmg, target['Name'], ', breathing, out of it' if yours else ''))
    else:
        out.append('  %d damage. %s has %d left.' % (dmg, target['Name'], target['Hp']))


def _volley(state, f, skip=None):
    """Everyone standing on your side attacks once: guns at range, blades in melee. Each roll is shown."""
    out = state['Out']
    for who in standing(f['Side']):
        if who is skip:
            continue
        targets = standing(f['Party'])
        if not targets:
            return
        e = rng.choice(targets)
        roll = rng.randint(1, 20)
        parts = my_parts(f, who)
        out += dice.check_lines('%s, %s at %s' % (who['Name'], 'blade' if f['Melee'] else 'gun', e['Name']), roll, parts, e['Defence'],
                                against='Defence', win='HIT', lose='MISS')
        if dice.passed(roll, parts, e['Defence']):
            dmg = roll_dice(who.get('MeleeDice') or rule('MeleeDamage')) + rule('MeleeDamageBonus') if f['Melee'] else roll_dice(who.get('GunDice') or rule('GunDamage'))
            if who.get('You') and not f.get('FirstStrikeDone') and talents.has_talent(state, 'first-through-the-hatch'):
                f['FirstStrikeDone'] = True
                dmg += 2
                out.append('  First Through the Hatch: +2 damage on your opening strike.')
            _hurt(e, dmg, out, yours=False)


def _answer(state, f):
    """Each of them standing attacks one of yours standing."""
    out = state['Out']
    for e in standing(f['Party']):
        targets = standing(f['Side'])
        if not targets:
            return
        who = rng.choice(targets)
        roll = rng.randint(1, 20)
        parts = list(e['Melee'] if f['Melee'] else e['Gun'])
        target = my_defence(f, who)
        out += dice.check_lines('%s, %s at %s' % (e['Name'], 'blade' if f['Melee'] else 'gun', who['Name']), roll, parts, target,
                                against='Defence', win='HIT', lose='MISS')
        if dice.passed(roll, parts, target):
            dmg = roll_dice(rule('MeleeDamage')) + rule('MeleeDamageBonus') if f['Melee'] else roll_dice(rule('GunDamage'))
            _hurt(who, dmg, out, yours=True)


def _patch(state, f):
    out = state['Out']
    doc, who = medic(f), patient(f)
    if doc is None or who is None or who is doc:
        return None
    if talents.has_talent(state, 'field-surgeon'):
        got = roll_dice('1d6') + max(0, int(doc['Medic'] or 0))
        was_down = who['Down']
        who['Hp'] = min(who['MaxHp'], who['Hp'] + got)
        who['Down'] = False
        out.append('  Field Surgeon: %s patches %s on the move (%s, %d of %d).' % (
            doc['Name'], who['Name'], 'back on their feet' if was_down else 'steadier', who['Hp'], who['MaxHp']))
        return None
    roll = rng.randint(1, 20)
    parts = [(doc['Medic'], 'Medic')]
    out += dice.check_lines('%s, patching %s' % (doc['Name'], who['Name']), roll, parts, rule('PatchDc'))
    if dice.passed(roll, parts, rule('PatchDc')):
        got = roll_dice(rule('PatchHeal'))
        was_down = who['Down']
        who['Hp'] = min(who['MaxHp'], who['Hp'] + got)
        who['Down'] = False
        out.append('  %s %s, %d of %d.' % (who['Name'], 'is back on their feet' if was_down else 'is steadier', who['Hp'], who['MaxHp']))
    else:
        out.append('  Not this round. There is too much blood and not enough light.')
    return doc


def act(state, cmd):
    f = fight(state)
    out = state['Out']
    if not f:
        return
    if cmd == 'done' or not standing(f['Party']) or not standing(f['Side']):
        return _end(state, 'won' if standing(f['Side']) else 'lost')
    if cmd == 'yield':
        return _end(state, 'yielded')
    their_turn = True
    if cmd == 'back' and f['Room'] < len(ROOMS) - 1:
        f['Room'] += 1
        f['Melee'], f['Cover'], f['Hatch'] = False, True, True
        out.append('You give ground: back through the hatch into %s, dragging whoever cannot walk.' % ROOMS[f['Room']])
        out.append('They come on after you. For one round they are in the hatch, in the open.')
        their_turn = False                          # they spend their round following you; your next volley has them in the hatch
    elif cmd == 'cover' and not f['Melee'] and not f['Cover']:
        f['Cover'] = True
        out.append('Heads down. Whatever is bolted to the deck is between you and them now.')
        _volley(state, f)
        f['Hatch'] = False
    elif cmd == 'close':
        if not f['Melee']:
            f['Melee'], f['Cover'], f['Hatch'] = True, False, False
            out.append('You go in. Too close for anybody to hide now.')
        _volley(state, f)
    elif cmd == 'patch' and medic(f) is not None and patient(f) is not None and patient(f) is not medic(f):
        busy = _patch(state, f)
        _volley(state, f, skip=busy)
        f['Hatch'] = False
    elif cmd == 'fire' and not f['Melee']:
        _volley(state, f)
        f['Hatch'] = False
    else:
        out.append('(That is not something you can do just now.)')
        return
    if not standing(f['Party']):
        return _end(state, 'won')
    if broke(f):
        return _end(state, 'broke')
    if their_turn:
        _answer(state, f)
        if not standing(f['Side']):
            return _end(state, 'lost')
    f['Round'] += 1


# ---------------------------------------------------------------- how it ends

def _take_cargo(state):
    ship = state['Ship']
    took = sum(ship['Cargo'].values())
    ship['Cargo'] = {}
    shipmod.cargo_touched(state)
    freight.lose(state)                              # G10 3: freight lost is owed back x2
    return took


def _end(state, how):
    """won: every one of them is down. broke: half are and the rest ran. yielded. lost -> ransomed (you can pay) or
    taken (you cannot: a prize court hands her back against a note on the ship). Nobody on your side is dead."""
    f, out, ship = state[KEY], state['Out'], state['Ship']
    down = [p['Name'] for p in f['Side'] if p['Down']]
    put_down = len(f['Party']) - len(standing(f['Party']))
    result = {'Over': True, 'How': how, 'Kind': f['Kind'], 'Rounds': f['Round'], 'Room': f['Room'], 'Down': down, 'PutDown': put_down,
              'Marks': 0, 'Cargo': 0, 'Days': 0, 'Note': 0, 'Then': f['Then'], 'Why': f['Why']}
    if how in ('won', 'broke'):
        loot = put_down * rule('LootPerBoarder')
        state['Marks'] += loot
        result['Marks'] = loot
        out.append('The last of them is down.' if how == 'won' else 'They have had enough. The ones who can still run drag the others back to their boat, and it cuts loose.')
        if loot:
            out.append('What they left behind is worth %s.' % core.mk(loot))
        core.gain_xp(state, rule('WonXp'), 'boarders repelled')
    elif how == 'yielded':
        cut = max(0, state['Marks']) * rule('YieldShare') // 100
        state['Marks'] -= cut
        result['Marks'], result['Cargo'] = -cut, _take_cargo(state)
        out.append('You put your hands where they can see them. They are quick about it: %d lot%s of cargo and %s from the strongbox, and they are gone.' % (
            result['Cargo'], '' if result['Cargo'] == 1 else 's', core.mk(cut)))
        core.gain_xp(state, rule('LostXp'), 'boarded, and still flying')
    else:
        result['Cargo'] = _take_cargo(state)
        if max(0, state['Marks']) >= rule('RansomFloor'):
            cut = state['Marks'] * rule('RansomShare') // 100
            state['Marks'] -= cut
            result.update({'How': 'ransomed', 'Marks': -cut, 'Days': rule('RansomDays')})
            out += ['', 'You come round on your own deck with a boot on your chest and a ledger open above you.',
                    'They are businesslike. %s buys the ship and everyone aboard her back, the hold is theirs anyway, and they leave you the drive.' % core.mk(cut)]
        else:
            ship['Balance'] = int(ship.get('Balance', 0)) + rule('PrizeNote')
            result.update({'How': 'taken', 'Note': rule('PrizeNote'), 'Days': rule('TakenDays')})
            out += ['', 'There is nothing in the strongbox worth a ransom, so they take the ship instead and put you all off at the nearest port.',
                    'A prize court hands her back %d days later, against a note for %s on top of what you already owe on her.' % (rule('TakenDays'), core.mk(rule('PrizeNote')))]
        state['Day'] += result['Days']
        core.gain_xp(state, rule('LostXp'), 'boarded, and still flying')
    if down:
        out.append('%s %s back on their feet by the next watch. Nobody is dead.' % (_names(down), 'is' if len(down) == 1 else 'are'))
    state['Screen'] = f['Back']
    state[KEY] = result


def _names(names):
    return names[0] if len(names) == 1 else ', '.join(names[:-1]) + ' and ' + names[-1]


def last(state):
    """The result of the last boarding fight, or None: {'How', 'Rounds', 'Down', 'PutDown', 'Marks', 'Cargo', 'Days', 'Note', 'Then', 'Why'}."""
    f = state.get(KEY)
    return f if f and f.get('Over') else None

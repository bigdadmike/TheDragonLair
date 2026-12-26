"""core.py - Starfall's rules data and the one d20 check everything uses.
d20 + skill + ability modifier + level bonus against a DC. Every roll is shown."""
import json
import os

from . import dice, rng

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_DATA = {}


def data():
    if not _DATA:
        with open(os.path.join(ROOT, 'data', 'core.json'), encoding='utf-8') as h:
            _DATA.update(json.load(h))
    return _DATA


_FILES = {}


def by_file(name):
    """One of the team's data files, read as delivered."""
    if name not in _FILES:
        with open(os.path.join(ROOT, 'data', name), encoding='utf-8') as h:
            _FILES[name] = json.load(h)
    return _FILES[name]


def by_id(group, ident):
    for row in data()[group]:
        if row['Id'] == ident:
            return row
    return None


def mod(score):
    """Ability modifier: 7 is average. 3:-2 5:-1 7:0 9:+1 11:+2 13:+3."""
    return (int(score) - 7) // 2


def skill_parts(pc, skill, ability=None):
    """The bonuses a person brings to a skill check, each with its reason. Rank 0 is trained; no rank at all is -3."""
    ability = ability or data()['Skills'].get(skill, 'INT')
    lvl = pc.get('Skills', {}).get(skill)
    parts = [(lvl, skill) if lvl is not None else (data()['Creation']['Untrained'], 'untrained ' + skill)]
    parts.append((mod(pc['Abilities'][ability]), ability))
    if pc.get('Items'):                                  # SF-20: the captain's best tool for it
        from . import gear
        t = gear.tool_bonus(pc, skill)
        if t:
            parts.append(t)
    if pc.get('Mastery') == skill:                       # SF-96 Level 10: Second-Tier Mastery (+1 station tool bonus)
        parts.append((1, 'second-tier mastery'))
    return parts


SKILL_USE = {   # GEM-505: what each skill is for in the game, said where it is picked
    'Pilot': 'the helm in a fight, races, picket lines, skimming fuel',
    'Astrogation': 'plotting a span; a miss is days late',
    'Engineer': 'the drive: repairs in flight, damage control, mining',
    'Gunnery': 'the ship\'s turrets',
    'Sensors': 'locking on and jamming in a fight, finding salvage',
    'Tactics': 'once a fight, a round where the guns fire twice',
    'Broker': 'haggling on the exchange and over commissions',
    'Streetwise': 'the docks after dark, fences, card tables',
    'Admin': 'customs, permits, the Trust\'s forms',
    'Persuade': 'talking pirates off, terms, and hard moments in the story',
    'Deceive': 'talking pirates off with a lie, palming the odds',
    'Leadership': 'crew trouble in port, and your outpost',
    'Medic': 'waking sleepers, patching people up in a boarding',
    'Mechanic': 'the hull: repairs, spares, salvage, ships in distress',
    'Computers': 'faster research',
    'Gun Combat': 'a gun in your hand when they board you',
    'Melee': 'a blade or your fists, in boardings and in bars',
    'Survival': 'part of your story; nothing in the Tail rolls it yet',
    'Zero-G': 'crossing to a wreck in a suit',
}
NO_USE_YET = ('Survival',)          # not offered for training until something rolls it


def skill_use(skill):
    return SKILL_USE.get(skill, 'a skill')


def rank(pc, skill):
    """Skill rank alone (a gun or a helm uses rank, not the ability); untrained is -3."""
    lvl = pc.get('Skills', {}).get(skill)
    return lvl if lvl is not None else data()['Creation']['Untrained']


def style_parts(state):
    """GEM-505: what the difficulty adds to every check, for the roll and for the odds on the button (one place).
    SF-45 (owner 17:02): For the story, +2. Gandor 19:00 (4): I am a master is no longer -2 to checks."""
    d = {'story': 2}.get((state or {}).get('Difficulty'), 0)
    return [(d, 'story setting' if d > 0 else 'master setting')] if d else []


def check_parts(state, skill, who=None, extra=None, ability=None):
    """GEM-505: everything a check will add to its d20. check() rolls with it and odds_for() shows it, so a button's
    chance is always the chance that is rolled."""
    pc = who or state['Pc']
    parts = skill_parts(pc, skill, ability) + list(extra or []) + style_parts(state)
    if skill == 'Sensors' and state.get('Ship'):           # s13 v2: damaged sensors read badly
        from . import systems
        m = systems.sensors_mod(state['Ship'])
        if m:
            parts.append((m, 'sensors damaged'))
    if state.get('Ship') and state.get('Screen') == 'arrive':  # Gandor 15:32: stale air at the end of a span
        from . import systems
        m = systems.life_mod(state['Ship'])
        if m:
            parts.append((m, 'stale air'))
    return parts


def odds_for(state, skill, dc, who=None, extra=None, ability=None, adv=0):
    """The chance check() would have, in percent, with the same parts."""
    parts = check_parts(state, skill, who, extra, ability)
    return dice.odds_adv(parts, dc, adv) if adv else dice.odds(parts, dc)


def check(state, skill, dc, what='', who=None, extra=None, ability=None, adv=0):
    """Roll it, show it, and say whether it worked."""
    pc = who or state['Pc']
    parts = check_parts(state, skill, who, extra, ability)
    note = ''
    if adv > 0:
        r1, r2 = rng.randint(1, 20), rng.randint(1, 20)
        roll, note = max(r1, r2), ' (advantage: %d, %d)' % (r1, r2)
    elif adv < 0:
        r1, r2 = rng.randint(1, 20), rng.randint(1, 20)
        roll, note = min(r1, r2), ' (disadvantage: %d, %d)' % (r1, r2)
    else:
        roll = rng.randint(1, 20)
    state['Out'] += dice.check_lines('%s, %s' % (pc['Name'], what or skill), roll, parts, dc, note=note)
    return dice.passed(roll, parts, dc)


def ability_check(state, ability, dc, what='', who=None):
    pc = who or state['Pc']
    parts = [(mod(pc['Abilities'][ability]), ability)] + style_parts(state)
    roll = rng.randint(1, 20)
    state['Out'] += dice.check_lines('%s, %s' % (pc['Name'], what or ability), roll, parts, dc)
    return dice.passed(roll, parts, dc)


def odds(pc, skill, dc, extra=None, adv=0):
    parts = skill_parts(pc, skill) + list(extra or [])
    return dice.odds_adv(parts, dc, adv) if adv else dice.odds(parts, dc)


def d(n, sides=6):
    return sum(rng.randint(1, sides) for _ in range(n))


def mk(n):
    """Money, said our way: marks."""
    return '{:,} mk'.format(int(n))


def learn(pc, skill, out=None, cap=None):
    if cap is None:
        from . import talents
        cap = talents.skill_cap(pc)
    cur = pc['Skills'].get(skill)
    if cur is not None and cur >= cap:
        ab = data()['Skills'][skill]
        from . import talents
        if pc['Abilities'][ab] < talents.ability_cap():
            pc['Abilities'][ab] += 1
            if out is not None:
                out.append('  %s is as good as it gets for now: %s +1 instead.' % (skill, ab))
        elif out is not None:
            out.append('  %s is already at rank %d.' % (skill, cur))
        return
    pc['Skills'][skill] = 1 if cur is None else cur + 1
    if out is not None:
        out.append('  + %s %d' % (skill, pc['Skills'][skill]))


def need_xp(level):
    return level * data()['Xp']['PerLevel']


def gain_xp(state, n, why=''):
    from . import talents
    pc = state['Pc']
    pc['Xp'] = pc.get('Xp', 0) + int(n)
    state['Out'].append('  +%d XP%s' % (n, (' (%s)' % why) if why else ''))
    while pc['Level'] < 20 and pc['Xp'] >= need_xp(pc['Level']):
        pc['Xp'] -= need_xp(pc['Level'])
        pc['Level'] += 1
        pc['Picks'] = pc.get('Picks', 0) + 1
        if pc['Level'] in data()['Xp']['AbilityAt']:
            pc['AbilityPicks'] = pc.get('AbilityPicks', 0) + 1
        got = talents.on_level_up(pc, pc['Level'])
        state['Out'].append('*** LEVEL %d (%s). You have something to train at the next port.' % (pc['Level'], got))


def group(ident):
    return by_id('Groups', ident) or {'Id': ident, 'Name': 'nobody', 'Short': 'nobody', 'Kind': 'none'}


def table(rows, roll):
    for top, value in rows:
        if roll <= top:
            return value
    return rows[-1][1]

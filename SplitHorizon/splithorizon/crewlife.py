"""crewlife.py - the crew live their own lives (owner 2026-11-26 00:02: "everyone should level, and have skills improve,
equipment etc. NPC team members should do all of that themselves, based on their income and money they have available").

Each member keeps a sheet on the runner's state (Crew.Members.<id>.Sheet): level, experience, skill ranks for their
class, a wallet and the gear they own.
  - Their wage goes into their wallet when they ride (crew.start_job pays it); each week they pay their own living.
  - They earn experience on every job they ride (more on a win). Each level raises a skill of their class (their
    weakest, by a hash), up to the cap.
  - On billing day, a member with the money buys the next piece of gear for their class, and texts you about it.
  - What it changes, for real: the Gun's hit chance, the guards' chance against him and his HP on the floor (fight.py);
    the Mage's and the Fixer's help at a stop on the trade net (trade.crew_help); a Fixer's bonus talking past an
    obstacle. Every change shows in the roll lines.
No dice: the skill a level raises comes from a hash, so a save plays the same. Numbers: data/crewlife.json."""
import json
import os
import zlib

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'crewlife.json')


def rules(content):
    if 'CrewLife' not in content:
        try:
            with open(DATA, encoding='utf-8') as handle:
                content['CrewLife'] = json.load(handle)
        except (OSError, ValueError):
            content['CrewLife'] = {}
    return content['CrewLife']


def record(content, member_id):
    return next((m for m in (content.get('Crew') or {}).get('Members', []) if m['Id'] == member_id), None)


def sheet(state, content, member_id):
    """The member's sheet, made on first sight: level 1, no ranks yet, a small wallet."""
    members = state.setdefault('Crew', {}).setdefault('Members', {})
    life = members.setdefault(member_id, {'Burnout': 0, 'OutUntil': 0, 'Loyalty': 5})
    if 'Sheet' not in life:
        rec = record(content, member_id) or {}
        cls = (rules(content).get('Classes') or {}).get(rec.get('Class', ''), {})
        life['Sheet'] = {'Lvl': 1, 'Exp': 0, 'Wallet': 100, 'Skills': {s[0]: 0 for s in cls.get('Skills', [])}, 'Gear': []}   # hired as they are: no bonus yet
    return life['Sheet']


def _gear(content, cls):
    from . import gear                                  # SH2-17: the dealers' weapons and armour are a Gun's gear too (G6 section 2)
    return list(((rules(content).get('Classes') or {}).get(cls) or {}).get('Gear', [])) + gear.crew_gear(content, cls)


def bonus(state, content, member_id, what):
    """A number the game uses: 'hit', 'guard', 'hp' for a Gun; 'help' for a Mage or a Fixer (skills + gear)."""
    if member_id == 'you':
        return _you_bonus(state, content, what)
    rec = record(content, member_id)
    if rec is None:
        return 0
    s = sheet(state, content, member_id)
    gear = [g for g in _gear(content, rec['Class']) if g['Id'] in s['Gear']]
    skills = s['Skills']
    am = lambda a: attr_mod(state, content, member_id, a)          # noqa: E731
    if what == 'hit':                                    # d20 modifiers (owner 00:22)
        from . import perks
        return int(skills.get('firearms', 0)) + sum(int(g.get('Hit', 0)) for g in gear) + perks.value(state, 'CrewHit', content=content) + am('REFLEX')
    if what == 'guard':
        return -int(skills.get('tactics', 0)) + sum(int(g.get('Guard', 0)) for g in gear)
    if what == 'hp':
        return int(skills.get('toughness', 0)) + sum(int(g.get('Hp', 0)) for g in gear) + max(0, am('BODY'))
    if what == 'help':
        main = {'Mage': 'leyreading', 'Fixer': 'haggling'}.get(rec['Class'], '')
        return int(skills.get(main, 0)) + sum(int(g.get('Help', 0)) for g in gear) + am({'Mage': 'MAGIC', 'Fixer': 'PRESENCE'}.get(rec['Class'], 'NERVE'))
    if what == 'talk':
        return int(skills.get('glamour', 0)) // 2 + int(skills.get('contacts', 0))
    if what == 'net':                                    # SH2: a crew Decker's trace limit on your deck
        return 2 * int(skills.get('netrunning', 0)) + int(skills.get('ghosting', 0)) + sum(int(g.get('Net', 0)) for g in gear) + max(0, am('LOGIC'))
    if what == 'drive':                                  # SH2: a crew Rigger on the getaway
        return int(skills.get('driving', 0)) + sum(int(g.get('Drive', 0)) for g in gear) + am('REFLEX')
    if what == 'drones':
        return int(skills.get('drones', 0)) + sum(int(g.get('Drones', 0)) for g in gear)
    return 0


def _you_bonus(state, content, what):
    """SH2: the player character in a crew part (their primary role): their own attributes and level, d20 style
    (proficiency 2, +1 every four levels)."""
    from . import chrome, party, perks
    prof = 2 + (int(state.get('Level', 1)) - 1) // 4
    am = lambda a: chrome.attr_mod(state, content, a)            # noqa: E731
    sk = lambda s: int(chrome.skill(state, content, s))          # noqa: E731  your own skills count (Reflexes, Endurance, ...)
    from . import gear                                           # 0 until the YouGear hook is switched on (gear_ruled.json)
    if what == 'hit':
        return prof + am('REFLEX') + sk('reflexes') // 2 + perks.value(state, 'CrewHit', content=content) + gear.you_gear(state, content, 'hit')
    if what == 'guard':
        return -(int(state.get('Level', 1)) // 5) - sk('planning') // 3 + gear.you_gear(state, content, 'guard')
    if what == 'hp':
        return int(state.get('Level', 1)) // 2 + max(0, am('BODY')) + sk('endurance')
    if what == 'help':
        return prof + am({'mage': 'MAGIC', 'face': 'PRESENCE'}.get(party.primary(state), 'NERVE'))
    if what == 'talk':
        return prof + max(0, am('PRESENCE'))
    if what == 'drones':
        return int(state.get('Level', 1)) // 4 + max(0, am('TECH')) + sk('surveillance') // 2
    if what == 'drive':
        return sk('reflexes') // 2
    return 0


def attrs(state, content, member_id):
    """Their attribute scores: base (the class's template, raised as they level) and modified (their implants).
    {attr: (base, modified)}"""
    from . import chrome
    rec = record(content, member_id) or {}
    s = sheet(state, content, member_id)
    template = (chrome.rules(content).get('Classes') or {}).get(rec.get('Class', ''), {})
    if 'Attr' not in s:
        s['Attr'] = {a: int(template.get(a, 10 if a != 'MAGIC' else 0)) for a in chrome.ATTRS}
    gear = [g for g in _gear(content, rec.get('Class', '')) if g['Id'] in s['Gear']]
    out = {}
    for a in chrome.ATTRS:
        base = int(s['Attr'].get(a, 0))
        out[a] = (base, base + sum(int((g.get('Attr') or {}).get(a, 0)) for g in gear))
    return out


def attr_mod(state, content, member_id, attr_id):
    from . import chrome
    score = attrs(state, content, member_id)[attr_id][1]
    return chrome.mod(score) if score > 0 else 0


def paid(state, content, member_id, wage):
    """The wage you paid goes into their wallet."""
    s = sheet(state, content, member_id)
    s['Wallet'] = int(s['Wallet']) + int(wage)


def rode(state, content, member_id, tier, won):
    """Experience for a job ridden. Returns lines (a level gained)."""
    r = rules(content)
    s = sheet(state, content, member_id)
    s['Exp'] = int(s['Exp']) + int(r.get('XpPerTier', 30)) * int(tier) + (int(r.get('WinBonus', 20)) if won else 0)
    lines = []
    while int(s['Lvl']) < int(r.get('LevelMax', 10)) and int(s['Exp']) >= int(r.get('LevelXp', 100)) * int(s['Lvl']):
        s['Lvl'] = int(s['Lvl']) + 1
        rec = record(content, member_id) or {}
        names = {k: n for k, n, _ in ((r.get('Classes') or {}).get(rec.get('Class', ''), {}).get('Skills', []))}
        open_skills = [k for k in sorted(s['Skills']) if int(s['Skills'][k]) < int(r.get('SkillMax', 6))]
        if open_skills:
            low = min(int(s['Skills'][k]) for k in open_skills)
            weakest = [k for k in open_skills if int(s['Skills'][k]) == low]
            pick = weakest[zlib.crc32(('%s|%s|%d' % (state['Rng']['Seed'], member_id, s['Lvl'])).encode('utf-8')) % len(weakest)]
            ranks = s['Skills']                         # the crew member's own ranks, not the runner's (journal.py keeps those)
            ranks[pick] = int(ranks[pick]) + 1
            if int(s['Lvl']) % 2 == 0:                  # every other level, their class's main attribute rises
                from . import chrome
                primary = ((chrome.rules(content).get('Classes') or {}).get(rec.get('Class', ''), {}).get('Primary') or ['BODY'])
                attrs(state, content, member_id)
                key = primary[(int(s['Lvl']) // 2) % len(primary)]
                scores = s['Attr']
                scores[key] = min(18, int(scores.get(key, 10)) + 1)
            lines.append('%s reaches level %d. %s %d.' % (rec.get('Name', member_id), int(s['Lvl']), names.get(pick, pick), int(s['Skills'][pick])))
            from . import phone
            phone.text(state, rec.get('Name', member_id), 'Level %d. %s is up to %d. Felt that one.' % (int(s['Lvl']), names.get(pick, pick), int(s['Skills'][pick])))
    return lines


def week(state, content):
    """Billing day for the crew: living out of their own wallets, then gear if they can afford it. Returns lines."""
    r = rules(content)
    lines = []
    from . import phone
    for member_id in list((state.get('Crew') or {}).get('Roster', [])):
        rec = record(content, member_id)
        if rec is None:
            continue
        s = sheet(state, content, member_id)
        s['Wallet'] = max(0, int(s['Wallet']) - int(r.get('Living', 60)))
        for g in _gear(content, rec['Class']):
            if g['Id'] in s['Gear']:
                continue
            if int(s['Wallet']) >= int(g['Price']) + int(r.get('Living', 60)):
                s['Wallet'] = int(s['Wallet']) - int(g['Price'])
                s['Gear'] = list(s['Gear']) + [g['Id']]
                lines.append('%s bought %s with their own money. %s' % (rec['Name'], g['Name'].lower(), g['What']))
                phone.text(state, rec['Name'], 'Picked up %s. %s Paid for it myself.' % (g['Name'].lower(), g['What']))
            break                                       # one piece at a time, in order
    return lines


def sheet_model(state, content, member_id):
    """Everything the character sheet shows for a crew member (with the words for the hovers)."""
    rec = record(content, member_id) or {'Name': member_id, 'Class': ''}
    s = sheet(state, content, member_id)
    r = rules(content)
    cls = (r.get('Classes') or {}).get(rec.get('Class', ''), {})
    life = state['Crew']['Members'][member_id]
    return {'Id': member_id, 'Name': rec['Name'], 'Class': rec.get('Class', ''), 'School': rec.get('School', ''), 'Line': rec.get('Line', ''),
            'Level': int(s['Lvl']), 'Xp': int(s['Exp']), 'XpTo': int(r.get('LevelXp', 100)) * int(s['Lvl']), 'Wallet': int(s['Wallet']),
            'Wage': int(rec.get('Wage', 0)), 'Loyalty': int(life.get('Loyalty', 0)), 'Burnout': int(life.get('Burnout', 0)),
            'Skills': [{'Id': k, 'Name': n, 'Rank': int(s['Skills'].get(k, 0)), 'Max': int(r.get('SkillMax', 6)), 'What': w} for k, n, w in cls.get('Skills', [])],
            'Gear': [{'Name': g['Name'], 'Owned': g['Id'] in s['Gear'], 'Price': int(g['Price']), 'What': g['What']} for g in cls.get('Gear', [])],
            'Hit': bonus(state, content, member_id, 'hit'), 'Guard': bonus(state, content, member_id, 'guard'), 'Hp': bonus(state, content, member_id, 'hp'),
            'Help': bonus(state, content, member_id, 'help'), 'Talk': bonus(state, content, member_id, 'talk'),
            'Attrs': attrs(state, content, member_id)}

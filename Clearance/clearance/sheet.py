"""CLR-03 + CLR-15: Volunteer intake sheet (plain JSON-serializable dict)."""
import json, os
from . import rules

HERE = os.path.dirname(os.path.abspath(__file__))
_BOOK = None
ARMOUR = {'light': (11, 99), 'medium': (14, 2), 'all': (16, 0)}


def book():
    global _BOOK
    if _BOOK is None:
        with open(os.path.join(HERE, 'data', 'book.json'), encoding='utf-8') as f:
            _BOOK = json.load(f)
    return _BOOK


def klass(name):
    return next(c for c in book()['Classes'] if c['Name'] == name)


def best_order(cls):
    order = list(cls['Saves'])
    for a in ('Con', 'Dex', 'Wis', 'Cha', 'Int', 'Str'):
        if a not in order:
            order.append(a)
    return order


# 0.4.14 (by hand; Duet's stand-ins): what each class has in its hand. The dice are the baton's and the clipboard's, as they were
IN_HAND = {'Courier': 'a full satchel', 'Technician': 'a long spanner', 'Morale Officer': 'a framed certificate', 'Hygienist': 'a personal mop',
           'Archivist': 'a heavy ledger', 'Caterer': 'the good ladle', 'Lift Attendant': 'a brass crank handle', 'Safety Steward': 'a folding wet floor sign'}
WAS_IN_HAND = ('a regulation baton', 'a heavy clipboard')


def in_hand(v):
    """Somebody from an older save puts the baton down."""
    if (v.get('weapon') or {}).get('name') in WAS_IN_HAND and v.get('class') in IN_HAND:
        v['weapon']['name'] = IN_HAND[v['class']]
    return v


def make(name, cls_name, scores=None, skills=None, level=1):
    cls = klass(cls_name)
    if scores is None:
        scores = dict(zip(best_order(cls), rules.STANDARD_ARRAY))
    skills = list(skills or cls['Skills'][:2])
    gear = cls['Gear'].lower()
    base, cap = ARMOUR['medium'] if cls_name in ('Hygienist', 'Safety Steward') else ARMOUR['light']
    ac = base + min(cap, rules.mod(scores['Dex']))
    hp = cls['HitDie'] + rules.mod(scores['Con'])
    martial = 'martial' in gear
    armour = 'a Wellness-issue vest' if cls_name in ('Hygienist', 'Safety Steward') else 'padded overalls'
    return {
        'name': name, 'class': cls_name, 'armour': armour, 'level': level, 'scores': scores,
        'skills': skills, 'saves': list(cls['Saves']), 'ac': ac, 'hp': hp, 'max_hp': hp,
        'temp_hp': 0, 'feat_used': [], 'free_spare': 0,
        'stars': 1, 'spares': rules.SPARES, 'frowns': 0, 'smiles': 1,
        'weapon': {'name': IN_HAND.get(cls_name, WAS_IN_HAND[not martial]), 'dmg': [1, 8 if martial else 6]},
        'quirk': None, 'club': None, 'quirk_uses': 0, 'down': False, 'dead': False, 'gap': None, 'retired': False,
    }


ALIAS = {'Systems': 'Arcana', 'Civics': 'Religion'}                # what Gladhaven calls them


def shown(skill):
    """A skill by the name Gladhaven has for it."""
    return next((k for k, s in ALIAS.items() if s == skill), skill)


def skill_bonus(v, skill):
    skill = ALIAS.get(skill, skill)
    ab = book()['Skills'].get(skill, 'Int')
    b = rules.mod(v['scores'][ab])
    if skill in v['skills'] or ALIAS.get(skill) in v['skills']:
        b += rules.prof(v['level'])
    return b


def best_skill(v, skills):
    return max(skills, key=lambda s: skill_bonus(v, s))


def attack_bonus(v):
    ab = 'Str' if v['weapon']['dmg'][1] == 8 else max(('Str', 'Dex'), key=lambda a: v['scores'][a])
    return rules.prof(v['level']) + rules.mod(v['scores'][ab]), rules.mod(v['scores'][ab])


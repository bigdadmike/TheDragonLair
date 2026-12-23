"""rules.py - the 5.2 core the game is built on: abilities, proficiency, checks and attacks (Doc, frame 0.0.1).

Mechanics only; the words are ours. Every number here is [CHECK] against the 5.2 document until LegalEagle's K3 list
rules it (CANON 5). The d20 is shown on screen every time (dice.py): d20 + modifiers against a DC or an AC.
"""
from . import dice, rng

ABILITIES = ('STR', 'DEX', 'CON', 'INT', 'WIS', 'CHA')

# The twelve classes and nine species of the 5.2 document (names are the document's, which the licence allows).
CLASSES = ('Barbarian', 'Bard', 'Cleric', 'Druid', 'Fighter', 'Monk', 'Paladin', 'Ranger', 'Rogue', 'Sorcerer', 'Warlock', 'Wizard')
SPECIES = ('Dragonborn', 'Dwarf', 'Elf', 'Gnome', 'Goliath', 'Halfling', 'Human', 'Orc', 'Tiefling')
HIT_DIE = {'Barbarian': 12, 'Fighter': 10, 'Paladin': 10, 'Ranger': 10, 'Bard': 8, 'Cleric': 8, 'Druid': 8, 'Monk': 8,
           'Rogue': 8, 'Warlock': 8, 'Sorcerer': 6, 'Wizard': 6}
SKILLS = {'Acrobatics': 'DEX', 'Animal Handling': 'WIS', 'Arcana': 'INT', 'Athletics': 'STR', 'Deception': 'CHA',
          'History': 'INT', 'Insight': 'WIS', 'Intimidation': 'CHA', 'Investigation': 'INT', 'Medicine': 'WIS',
          'Nature': 'INT', 'Perception': 'WIS', 'Performance': 'CHA', 'Persuasion': 'CHA', 'Religion': 'INT',
          'Sleight of Hand': 'DEX', 'Stealth': 'DEX', 'Survival': 'WIS'}
STANDARD_ARRAY = (15, 14, 13, 12, 10, 8)


STYLE = 'thick'            # NL 0.3.0, the house rule: 'story' (+2 to the heroes' checks and attacks), 'thick', 'master'
OWN_D20 = []               # the player's own rolls, typed in, used before the game's dice


def d20():
    """One d20: the player's own typed roll if one is waiting, else the game's."""
    if OWN_D20:
        return max(1, min(20, int(OWN_D20.pop(0))))
    return rng.randint(1, 20)


# SRD 5.2.1: the two saving throws each class is trained in. 0.15.11 (hand-play): the save asked for 'Saves' on a hero, and nobody had ever been given any.
SAVES = {'Barbarian': ('STR', 'CON'), 'Bard': ('DEX', 'CHA'), 'Cleric': ('WIS', 'CHA'), 'Druid': ('INT', 'WIS'), 'Fighter': ('STR', 'CON'),
         'Monk': ('STR', 'DEX'), 'Paladin': ('WIS', 'CHA'), 'Ranger': ('STR', 'DEX'), 'Rogue': ('DEX', 'INT'), 'Sorcerer': ('CON', 'CHA'),
         'Warlock': ('WIS', 'CHA'), 'Wizard': ('INT', 'WIS')}


class DieWanted(Exception):
    """0.15.11: a hero's d20 in a fight that the player has not rolled yet. World.fight_ask tries the order on a copy to find it."""
    def __init__(self, hero, what, parts, dc, own, against):
        Exception.__init__(self, hero)
        self.check = {'Hero': hero, 'Skill': what, 'Parts': list(parts), 'Dc': dc, 'Own': bool(own), 'Against': against}


ASKING = [False]            # True only while World.fight_ask tries an order


def hero_d20(hero, what, parts, dc=None, own=True, against='DC'):
    """One d20 of a hero's in a fight. own: rolled for what the hero does on their own turn; else a foe calls for it."""
    if ASKING[0] and not OWN_D20:
        raise DieWanted(hero, what, parts, dc, own, against)
    return d20()


def style_parts():
    return [(2, 'story setting')] if STYLE == 'story' else []


def mod(score):
    return (int(score) - 10) // 2


def proficiency(level):
    """+2 at levels 1-4, +3 at 5-8, +4 at 9-12, +5 at 13 (the path ends at 13)."""
    return 2 + (max(1, int(level)) - 1) // 4


def max_hp(cls, level, con):
    """Full hit die at level 1, then the average (half the die plus one) each level, plus CON each level."""
    die = HIT_DIE[cls]
    return die + mod(con) + (level - 1) * (die // 2 + 1 + mod(con))


def skill_parts(hero, skill):
    ab = SKILLS[skill]
    parts = [(mod(hero['Abilities'][ab]), ab)]
    if skill in hero.get('Skills', ()):
        parts.append((proficiency(hero['Level']), 'trained'))
    return parts + style_parts()


def roll_d20(adv=0):
    """adv > 0: advantage (keep the higher of two); adv < 0: disadvantage; 0: one die. Returns (kept, both)."""
    a = rng.randint(1, 20)
    if not adv:
        return a, (a,)
    b = rng.randint(1, 20)
    return (max(a, b) if adv > 0 else min(a, b)), (a, b)


def check(hero, skill, dc, adv=0, what=''):
    """A skill check: returns (passed, lines)."""
    parts = skill_parts(hero, skill)
    kept, both = roll_d20(adv)
    ok = dice.passed(kept, parts, dc)
    tag = '' if len(both) == 1 else ' (%s of %d and %d)' % ('higher' if adv > 0 else 'lower', both[0], both[1])
    label = '%s: %s%s' % (hero['Name'], skill, (' (%s)' % what) if what else '')
    return ok, dice.check_lines(label, kept, parts, dc, note=tag)


def attack_parts(hero, ability='STR', trained=True):
    parts = [(mod(hero['Abilities'][ability]), ability)]
    if trained:
        parts.append((proficiency(hero['Level']), 'trained'))
    return parts + style_parts()

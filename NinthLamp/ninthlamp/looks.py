"""looks.py - who your heroes are to the eye and the ear (Doc, NL 0.3.0; owner 12-07 15:33-15:37).

The owner's four: slimmer figures, a token you customize, a picture of your character that you pick (bring your own:
drop any image into the portraits folder), and a different voice for each hero. And the house rule for every game
(12-02 17:02): a friendly welcome, then how you want to play, then who rolls the dice, then you make your heroes.

No drawing here: view/play.py draws from these choices. Every number is [CHECK] Gandor. Our own words and pixels.
"""
import os

import itertools
import re

from . import party, rules

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORTRAITS = os.path.join(HERE, 'portraits')
PICTURE_TYPES = ('.png', '.jpg', '.jpeg', '.bmp', '.gif', '.webp')

# ---- the house rule
STYLES = [('story', 'Story', 'For the tale. Your checks and attacks get +2.'),
          ('thick', 'In the thick of it', 'The road as it is. Fair dice, real costs.'),
          ('master', 'Master', 'The owed dead strike at +1, and the dark sends more often.')]
DICE = [('game', 'The game rolls, and shows every roll.'),
        ('mine', 'I roll my own d20 for the story checks and type what it shows.')]
WELCOME = ['Welcome, traveller. The lamps on the King\'s Road are going out, one by one, and you are about to walk it.',
           'Three short questions first, and then we make the four who walk with you. Every choice says what it does,',
           'and you can change any of it before you set out.']

# ---- the token: layers the player picks (the view draws them)
SKINS = [('fair', (232, 196, 160)), ('tan', (214, 170, 130)), ('olive', (190, 150, 108)), ('brown', (150, 104, 72)),
         ('dark', (104, 70, 50)), ('grey', (170, 176, 178)), ('green', (126, 158, 104)), ('red', (190, 96, 80))]
HAIRS = [('brown', (90, 60, 40)), ('black', (36, 30, 28)), ('fair', (214, 180, 110)), ('red', (166, 78, 40)),
         ('grey', (150, 150, 152)), ('white', (226, 226, 220)), ('none', None)]
HAIR_CUTS = ['short', 'long', 'tied back', 'hood up']
COLORS = [('red', (160, 60, 50)), ('cream', (220, 214, 190)), ('green', (60, 100, 70)), ('blue', (70, 70, 150)),
          ('brown', (120, 88, 58)), ('black', (52, 48, 56)), ('grey', (128, 128, 132)), ('gold', (196, 160, 72)),
          ('purple', (112, 70, 130)), ('teal', (60, 120, 122))]
BUILDS = ['slim', 'sturdy', 'small']                       # small: the short folk stand a head lower
ARMORS = ['clothes', 'leather', 'mail', 'plate', 'robe']
CLOAKS = [('none', None)] + COLORS
WEAPONS = ['none', 'sword', 'mace', 'bow', 'staff', 'dagger', 'axe', 'spear', 'shield and sword']
LAYERS = [('Build', BUILDS), ('Skin', [n for n, _ in SKINS]), ('Hair', [n for n, _ in HAIRS]), ('HairCut', HAIR_CUTS),
          ('Armor', ARMORS), ('Color', [n for n, _ in COLORS]), ('Cloak', [n for n, _ in CLOAKS]), ('Weapon', WEAPONS)]
LAYER_NAMES = {'Build': 'Build', 'Skin': 'Skin', 'Hair': 'Hair colour', 'HairCut': 'Hair', 'Armor': 'Armour',
               'Color': 'Colour', 'Cloak': 'Cloak', 'Weapon': 'In hand'}

# the ready party's looks (they kept their colours from 0.2: red, cream, green, blue)
READY_LOOKS = {
    'Galen': {'Build': 'sturdy', 'Skin': 'tan', 'Hair': 'brown', 'HairCut': 'short', 'Armor': 'mail', 'Color': 'red', 'Cloak': 'none', 'Weapon': 'shield and sword'},
    'Elspet': {'Build': 'small', 'Skin': 'fair', 'Hair': 'fair', 'HairCut': 'tied back', 'Armor': 'mail', 'Color': 'cream', 'Cloak': 'none', 'Weapon': 'mace'},
    'Celyn': {'Build': 'small', 'Skin': 'olive', 'Hair': 'black', 'HairCut': 'hood up', 'Armor': 'leather', 'Color': 'green', 'Cloak': 'brown', 'Weapon': 'bow'},
    'Idwal': {'Build': 'slim', 'Skin': 'fair', 'Hair': 'grey', 'HairCut': 'long', 'Armor': 'robe', 'Color': 'blue', 'Cloak': 'none', 'Weapon': 'staff'},
}

# ---- making a hero: each class's ability order, two skills, a stance and a look to start from  [CHECK] Gandor
CLASS_KIT = {
    'Barbarian': (('STR', 'CON', 'DEX', 'WIS', 'CHA', 'INT'), ('Athletics', 'Survival'), 'hold the line', 'leather', 'axe'),
    'Bard': (('CHA', 'DEX', 'CON', 'WIS', 'INT', 'STR'), ('Persuasion', 'Performance', 'Insight'), 'skirmish', 'leather', 'dagger'),      # K9 1
    'Cleric': (('WIS', 'CON', 'STR', 'CHA', 'INT', 'DEX'), ('Medicine', 'Religion'), 'mend', 'mail', 'mace'),
    'Druid': (('WIS', 'CON', 'DEX', 'INT', 'CHA', 'STR'), ('Nature', 'Animal Handling'), 'mend', 'leather', 'staff'),
    'Fighter': (('STR', 'CON', 'DEX', 'WIS', 'CHA', 'INT'), ('Athletics', 'Perception'), 'hold the line', 'mail', 'shield and sword'),
    'Monk': (('DEX', 'WIS', 'CON', 'STR', 'INT', 'CHA'), ('Acrobatics', 'Insight'), 'skirmish', 'clothes', 'staff'),
    'Paladin': (('STR', 'CHA', 'CON', 'WIS', 'DEX', 'INT'), ('Athletics', 'Persuasion'), 'hold the line', 'plate', 'shield and sword'),
    'Ranger': (('DEX', 'WIS', 'CON', 'STR', 'INT', 'CHA'), ('Survival', 'Perception', 'Stealth'), 'skirmish', 'leather', 'bow'),            # K9 1
    'Rogue': (('DEX', 'CON', 'WIS', 'INT', 'CHA', 'STR'), ('Stealth', 'Sleight of Hand', 'Perception', 'Investigation'), 'skirmish', 'leather', 'dagger'),
    'Sorcerer': (('CHA', 'CON', 'DEX', 'WIS', 'INT', 'STR'), ('Arcana', 'Persuasion'), 'bear the light', 'robe', 'none'),
    'Warlock': (('CHA', 'CON', 'DEX', 'WIS', 'INT', 'STR'), ('Arcana', 'Deception'), 'bear the light', 'robe', 'staff'),
    'Wizard': (('INT', 'DEX', 'CON', 'WIS', 'CHA', 'STR'), ('Arcana', 'History'), 'bear the light', 'robe', 'staff'),
}
SMALL_FOLK = ('Dwarf', 'Gnome', 'Halfling')
SPECIES_SKIN = {'Orc': 'green', 'Tiefling': 'red', 'Goliath': 'grey', 'Dragonborn': 'red'}


def default_look(name, cls, species):
    if name in READY_LOOKS:
        return dict(READY_LOOKS[name])
    kit = CLASS_KIT[cls]
    return {'Build': 'small' if species in SMALL_FOLK else ('sturdy' if kit[3] in ('mail', 'plate') else 'slim'),
            'Skin': SPECIES_SKIN.get(species, 'tan'), 'Hair': 'brown', 'HairCut': 'short', 'Armor': kit[3],
            'Color': COLORS[sum(map(ord, cls)) % len(COLORS)][0], 'Cloak': 'none', 'Weapon': kit[4]}


def rgb(table, name):
    return dict(table).get(name)


def cycle(options, value, step=1):
    i = options.index(value) if value in options else 0
    return options[(i + step) % len(options)]


# ---- portraits: bring your own picture
def portraits(folder=None):
    """Every picture in the portraits folder, by file name. Drop in any image and it is offered."""
    folder = folder or PORTRAITS
    if not os.path.isdir(folder):
        return []
    return sorted(f for f in os.listdir(folder) if f.lower().endswith(PICTURE_TYPES) and not f.startswith('_'))


def portrait_path(name, folder=None):
    p = os.path.join(folder or PORTRAITS, name or '')
    return p if name and os.path.isfile(p) else None


# ---- Gandor K9 2: the standard array in the class's order, with ONE swap allowed
SWAPS = [None] + list(itertools.combinations(range(6), 2))


def order_of(seat):
    spec = next(s for s in party.READY if s['Name'] == seat['Ready'])
    order = list(CLASS_KIT[seat['Class']][0] if seat['Class'] != spec['Class'] else spec['Order'])
    sw = SWAPS[seat.get('Swap', 0)]
    if sw:
        order[sw[0]], order[sw[1]] = order[sw[1]], order[sw[0]]
    return tuple(order)


def scores_line(seat):
    return '  '.join('%s %d' % (a, v) for a, v in zip(order_of(seat), rules.STANDARD_ARRAY))


# ---- Gandor K9 6: a made hero's own person, place, promise and memory, picked from Shakespeare's six of each
#      (scribe\offered-threads.md). Choice 0 is the seat's own (the ready hero's, which chapter 1 was written to).
_OFFERED = None
THREAD_ROWS = ['Person', 'Place', 'Promise', 'Memory']


def offered():
    global _OFFERED
    if _OFFERED is None:
        _OFFERED = {k: [] for k in THREAD_ROWS}
        path = os.path.join(HERE, 'data', 'story', 'offered-threads.md')
        if os.path.exists(path):
            cur = None
            with open(path, encoding='utf-8') as h:
                for line in h:
                    m = re.match(r'## (PERSON|PLACE|PROMISE|MEMORY)\b', line)
                    if line.startswith('## '):
                        cur = m.group(1).title() if m else None
                    elif cur and re.match(r'\d+\. ', line):
                        _OFFERED[cur].append(line.split('. ', 1)[1].strip())
    return _OFFERED


def thread_text(seat, row):
    """The words of this seat's person, place, promise or memory: the seat's own, or the offered line picked."""
    spec = next(s for s in party.READY if s['Name'] == seat['Ready'])
    i = seat.get(row, 0)
    if not i or i > len(offered()[row]):
        return spec['Memory'] if row == 'Memory' else spec['Threads'][row.lower()]
    text = offered()[row][i - 1]
    return text.replace(' {name},', ',').replace(' {name} ', ' ').replace('{name}', '')      # no name typed yet: the blank is dropped


# ---- Shakespeare 12-07: select, order and low lines, by the seat's class family (scribe\select-and-order-lines.md)
FAMILY = {'Fighter': 'Galen', 'Paladin': 'Galen', 'Barbarian': 'Galen', 'Cleric': 'Elspet', 'Druid': 'Elspet', 'Monk': 'Elspet',
          'Rogue': 'Celyn', 'Ranger': 'Celyn', 'Bard': 'Celyn', 'Wizard': 'Idwal', 'Sorcerer': 'Idwal', 'Warlock': 'Idwal'}
_LINES = None


def voice_lines(cls):
    """{'Select': [..], 'Order': [..], 'Low': [..]} for a class, from Shakespeare's file. Empty lists if it is missing."""
    global _LINES
    if _LINES is None:
        _LINES = {}
        path = os.path.join(HERE, 'data', 'story', 'select-and-order-lines.md')
        if os.path.exists(path):
            cur = None
            with open(path, encoding='utf-8') as h:
                for line in h:
                    m = re.match(r'## (\w+) \(', line)
                    if line.startswith('## '):
                        cur = m.group(1) if m else None
                        if cur:
                            _LINES[cur] = {'Select': [], 'Order': [], 'Low': []}
                    m2 = re.match(r'- (SELECT|ORDER|LOW): (.*)', line)
                    if cur and m2:
                        _LINES[cur][m2.group(1).title()] = [t.strip().strip('"') for t in m2.group(2).split('|')]
    return _LINES.get(FAMILY.get(cls, ''), {'Select': [], 'Order': [], 'Low': []})


# ---- the four seats at the start
def seat(spec):
    """One seat of the new company, from a ready hero's spec: what the player can change before setting out."""
    return {'Name': spec['Name'], 'Species': spec['Species'], 'Class': spec['Class'], 'Ready': spec['Name'],
            'Look': default_look(spec['Name'], spec['Class'], spec['Species']), 'Portrait': '', 'Voice': '',
            'Swap': 0, 'Person': 0, 'Place': 0, 'Promise': 0, 'Memory': 0}


def new_setup():
    return {'Step': 'welcome', 'Style': 'thick', 'Dice': 'game', 'Seat': 0, 'Row': 0,
            'Seats': [seat(s) for s in party.READY]}


SEAT_ROWS = ['Name', 'Species', 'Class', 'Swap', 'Portrait', 'Voice'] + [k for k, _ in LAYERS] + THREAD_ROWS


def change(setup, row, step, portrait_list=(), voice_list=()):
    """Left or right on a row of the seat being made. Changing class or species away from the ready hero keeps the
    name you typed and gives the class its own kit; the story's threads stay the seat's (Shakespeare's words)."""
    s = setup['Seats'][setup['Seat']]
    if row == 'Species':
        s['Species'] = cycle(list(rules.SPECIES), s['Species'], step)
        if s['Look']['Build'] != 'sturdy' or s['Species'] in SMALL_FOLK:
            s['Look']['Build'] = 'small' if s['Species'] in SMALL_FOLK else ('slim' if s['Look']['Build'] == 'small' else s['Look']['Build'])
        if s['Species'] in SPECIES_SKIN:
            s['Look']['Skin'] = SPECIES_SKIN[s['Species']]
    elif row == 'Class':
        s['Class'] = cycle(list(rules.CLASSES), s['Class'], step)
        s['Look']['Armor'], s['Look']['Weapon'] = CLASS_KIT[s['Class']][3], CLASS_KIT[s['Class']][4]
    elif row == 'Swap':
        s['Swap'] = (s.get('Swap', 0) + step) % len(SWAPS)
    elif row in THREAD_ROWS:
        s[row] = (s.get(row, 0) + step) % (len(offered()[row]) + 1)
    elif row == 'Portrait':
        s['Portrait'] = cycle([''] + list(portrait_list), s['Portrait'], step)
    elif row == 'Voice':
        s['Voice'] = cycle([''] + list(voice_list), s['Voice'], step)
    elif row in dict(LAYERS):
        s['Look'][row] = cycle(dict(LAYERS)[row], s['Look'][row], step)
    return s


def build_party(setup, level=1):
    """The four heroes the player made. A seat keeps its ready hero's threads, first line and memory (the story is
    written to them); the name, species, class, look, picture and voice are the player's."""
    out = []
    for s, spec in zip(setup['Seats'], party.READY):
        sp = dict(spec)
        sp['Name'], sp['Species'], sp['Class'] = (s['Name'].strip() or spec['Name']), s['Species'], s['Class']
        if s['Class'] != spec['Class']:
            sp['Skills'], sp['Stance'] = CLASS_KIT[s['Class']][1], CLASS_KIT[s['Class']][2]
        sp['Order'] = order_of(s)                                  # K9 2: the class's order, one swap allowed
        sp['Threads'] = {k.lower(): thread_text(s, k) for k in ('Person', 'Place', 'Promise')}       # K9 6
        sp['Memory'] = thread_text(s, 'Memory')
        h = party.build(sp, level)
        h['Look'], h['Portrait'], h['Voice'] = dict(s['Look']), s['Portrait'], s['Voice']
        out.append(h)
    names = [h['Name'] for h in out]
    for i, h in enumerate(out):                               # two heroes may not share a name (the board keys on it)
        if names.count(h['Name']) > 1 and names.index(h['Name']) != i:
            h['Name'] = '%s %d' % (h['Name'], i + 1)
    return out


# ---------------------------------------------------------------- the road through making a company (NL 0.5.0; owner 12-07 17:56)
STEP_NAMES = ['Welcome', 'The road', 'The dice', 'Hero 1', 'Hero 2', 'Hero 3', 'Hero 4', 'Set out']


def step_bar(setup):
    """[(name, 'done' | 'on' | 'todo')] for the bar along the top: the whole road, and where you are on it."""
    at = {'welcome': 0, 'style': 1, 'dice': 2}.get(setup['Step'], 3 + setup['Seat'])
    names = list(STEP_NAMES)
    for i, s in enumerate(setup['Seats']):
        names[3 + i] = (s['Name'].strip() or 'Hero %d' % (i + 1))[:10]
    return [(n, 'done' if i < at else ('on' if i == at else 'todo')) for i, n in enumerate(names)]


def as_they_came(s):
    """What the player has NOT yet made their own on this seat (the 'still to choose' list; none of it is required)."""
    spec = next(x for x in party.READY if x['Name'] == s['Ready'])
    d = seat(spec)
    out = []
    if s['Name'] == d['Name']:
        out.append('name')
    if (s['Species'], s['Class']) == (d['Species'], d['Class']):
        out.append('kind')
    if not s['Swap']:
        out.append('abilities')
    if not s['Portrait']:
        out.append('picture')
    if not s['Voice']:
        out.append('voice')
    if s['Look'] == d['Look']:
        out.append('look')
    if not any(s[k] for k in THREAD_ROWS):
        out.append('threads')
    return out


def sheet_lines(setup, i):
    """The sheet as it stands, for the live preview beside the choices: what these picks make of the hero."""
    h = build_party(setup)[i]
    ab = h['Abilities']
    top = sorted(ab, key=lambda k: -ab[k])[:2]
    return ['Level %d %s %s.  %d hit points.' % (h['Level'], h['Species'], h['Class'], h['MaxHp']),
            'Best at %s %d and %s %d.' % (top[0], ab[top[0]], top[1], ab[top[1]]),
            'Skilled in %s.' % ' and '.join(h['Skills']),
            'In a fight: %s.' % h['Stance']]

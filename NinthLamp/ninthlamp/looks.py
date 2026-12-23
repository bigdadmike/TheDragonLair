"""looks.py - who your heroes are to the eye and the ear (Doc, NL 0.3.0; owner 12-07 15:33-15:37).

The owner's four: slimmer figures, a token you customize, a picture of your character that you pick (bring your own:
drop any image into the portraits folder), and a different voice for each hero. And the house rule for every game
(12-02 17:02): a friendly welcome, then how you want to play, then who rolls the dice, then you make your heroes.

No drawing here: view/play.py draws from these choices. Every number is [CHECK] Gandor. Our own words and pixels.
"""
import copy
import os

import itertools
import re

from . import fight, gifts, growth, party, powers, rules, skills

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORTRAITS = os.path.join(HERE, 'portraits')
PICTURE_TYPES = ('.png', '.jpg', '.jpeg', '.bmp', '.gif', '.webp')

# ---- the house rule
STYLES = [('story', 'Story', 'For the tale. Your checks and attacks get +2, and a lost fight costs nobody a memory.'),
          ('thick', 'In the thick of it', 'The road as it is. Fair dice, real costs. Lose a fight, and one of you forgets something.'),
          ('master', 'Master', 'The owed dead strike at +1, and the dark sends more often. Lose a fight, and each of you forgets something.')]
DICE = [('game', 'The game rolls, and shows every roll.'),
        ('mine', 'I roll my own d20 for the story checks and type what it shows.'),
        ('all', 'I roll my own d20 for the story checks and in the fights.')]
DICE_NAMES = {'game': ('The game rolls', 'Every roll is shown, with what was added to it.'),
              'mine': ('I roll the story', 'A real d20 of yours for the story checks. In a fight the game rolls.'),
              'all': ('I roll them all', 'A real d20 of yours for the story, and for every blow of your four. F3 changes it later.')}
STYLE_FIGURES = {'story': 'the-shepherd', 'thick': 'galen', 'master': 'the-door-guardian'}      # who stands on each card
WELCOME = ['Welcome, traveller. The lamps on the King\'s Road are going out, one by one, and you are about to walk it. '
           'Three short questions first, and then we make the four who walk with you. Every choice says what it does, '
           'and you can change any of it before you set out.']
# The licence asks for this sentence, word for word (Paralegal, 2026-12-15). It is on the first screen and in the README.
CREDIT = ('This work includes material from the System Reference Document 5.2.1 ("SRD 5.2.1") by Wizards of the Coast LLC, available at '
          'https://www.dndbeyond.com/srd. The SRD 5.2.1 is licensed under the Creative Commons Attribution 4.0 International License, '
          'available at https://creativecommons.org/licenses/by/4.0/legalcode.')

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


# ---- the painted figures (0.15.10). A hero you made was a drawn token of sixteen pixels beside painted people, from the first letter of
# a new name. Now one of the four painted figures stands for them, and its skin, hair, tunic and cloak take the colours you pick.
FIGURES = [('galen', 'sword and shield'), ('elspet', 'mace and candles'), ('celyn', 'bow and hood'), ('idwal', 'staff and lantern'),
           ('drawn', 'a small drawn token, every piece yours')]
FIGURE_OF = {'Barbarian': 'galen', 'Fighter': 'galen', 'Paladin': 'galen', 'Cleric': 'elspet', 'Druid': 'idwal', 'Monk': 'idwal',
             'Bard': 'celyn', 'Ranger': 'celyn', 'Rogue': 'celyn', 'Sorcerer': 'idwal', 'Warlock': 'idwal', 'Wizard': 'idwal'}
PAINTED_LAYERS = {'galen': ('Skin', 'Hair', 'Color'), 'elspet': ('Skin', 'Hair', 'Color'), 'celyn': ('Skin', 'Hair', 'Color', 'Cloak'),
                  'idwal': ('Skin', 'Hair', 'Color', 'Cloak')}


def figure_of(h):
    """Which figure stands for this hero (or this seat): a painted one's name, or 'drawn'. A company from before 0.15.10 has none written
    down: the ready four keep their own, and a made hero gets the one of their class."""
    fig = h.get('Figure')
    if fig:
        return fig
    if h['Name'] in READY_LOOKS and h['Class'] == next(s['Class'] for s in party.READY if s['Name'] == h['Name']):
        return h['Name'].lower()
    return FIGURE_OF.get(h['Class'], 'galen')


def colours_of(h):
    """{'skin': rgb, 'hair': rgb, 'cloth': rgb, 'cloak': rgb}: only what differs from the way the figure was painted."""
    fig, look = figure_of(h), h.get('Look') or {}
    own, out = READY_LOOKS.get(fig.title()), {}
    for k, name, table in (('Skin', 'skin', SKINS), ('Hair', 'hair', HAIRS), ('Color', 'cloth', COLORS), ('Cloak', 'cloak', CLOAKS)):
        v = look.get(k)
        if own and k in PAINTED_LAYERS[fig] and v and v != own[k] and rgb(table, v):
            out[name] = rgb(table, v)
    return out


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


# 0.15.10: the ready four's own threads say "his" and "her" of them. A hero with a name of the player's has the same ones with neither
# (Duet's stand-ins; the people, the places and the things in them are Shakespeare's).
NOBODYS_PRONOUN = {
    ('Galen', 'Person'): 'Morwen, a sister, who keeps the ferry at home and has never once taken the fare.',
    ('Galen', 'Place'): 'the mill pond at home, a good place to learn to swim, and later to teach Morwen.',
    ('Galen', 'Promise'): 'to bring the ferry rope back. It went along to tie a pack, and Morwen has been using a worse one since.',
    ('Elspet', 'Person'): 'Father Hywel, the old priest who taught letters and prayers, both badly, and both with great patience.',
    ('Celyn', 'Person'): 'Nesta, a friend since they were both nine, who lent a silver coin that year and has never once asked for it back.',
    ('Celyn', 'Promise'): 'to give Nesta back that coin, carried, unspent, for twenty years.',
    ('Celyn', 'Memory'): 'Sitting on the tannery roof at sunset, eating a stolen pear.',
    ('Idwal', 'Person'): 'Mistress Gwenllian, the teacher who sent a pupil away from her school, for the pupil\'s own good she said, and was right.',
    ('Idwal', 'Place'): 'her library, which has one window, and one chair by it that nobody else ever took.'}


def thread_text(seat, row):
    """The words of this seat's person, place, promise or memory: the seat's own, or the offered line picked."""
    spec = next(s for s in party.READY if s['Name'] == seat['Ready'])
    i = seat.get(row, 0)
    if not i or i > len(offered()[row]):
        if seat['Name'].strip() not in ('', seat['Ready']) and (seat['Ready'], row) in NOBODYS_PRONOUN:
            return NOBODYS_PRONOUN[seat['Ready'], row]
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
            'Look': default_look(spec['Name'], spec['Class'], spec['Species']), 'Portrait': '', 'Voice': '', 'Figure': spec['Name'].lower(),
            'Swap': 0, 'Person': 0, 'Place': 0, 'Promise': 0, 'Memory': 0}


def new_setup():
    return {'Step': 'welcome', 'Style': 'thick', 'Dice': 'game', 'Seat': 0, 'Row': len(seat_rows(seat(party.READY[0]))),
            'Seats': [seat(s) for s in party.READY]}


ASKS = {'Background': 'back', 'More': 'people', 'Style': 'style'}      # rows that open a page of growth.py
SEAT_ROWS = ['Name', 'Species', 'Class', 'Swap', 'Skills', 'Figure', 'Portrait', 'Voice']


def seat_rows(s):
    """The rows of this seat's page: a painted figure has its colours, a drawn one every piece."""
    own = ['Name', 'Species', 'Class', 'Background', 'Swap', 'Skills'] + ['More'] * (s['Species'] in ('Elf', 'Human')) + ['Style'] * (growth.STYLE_AT.get(s['Class']) == 1)      # 0.18.0
    return own + SEAT_ROWS[5:] + list(PAINTED_LAYERS.get(figure_of(s)) or [k for k, _ in LAYERS]) + THREAD_ROWS


def change(setup, row, step, portrait_list=(), voice_list=()):
    """Left or right on a row of the seat being made. Changing class or species away from the ready hero keeps the
    name you typed and gives the class its own kit; the story's threads stay the seat's (Shakespeare's words)."""
    s = setup['Seats'][setup['Seat']]
    if row == 'Species':
        s['Species'] = cycle(list(rules.SPECIES), s['Species'], step)
        (s.get('Made') or {}).pop('people', None)                  # 0.18.0
        if s['Look']['Build'] != 'sturdy' or s['Species'] in SMALL_FOLK:
            s['Look']['Build'] = 'small' if s['Species'] in SMALL_FOLK else ('slim' if s['Look']['Build'] == 'small' else s['Look']['Build'])
        if s['Species'] in SPECIES_SKIN:
            s['Look']['Skin'] = SPECIES_SKIN[s['Species']]
        elif s['Look']['Skin'] in SPECIES_SKIN.values():         # 0.15.10: an orc's green stayed on whoever came after
            s['Look']['Skin'] = READY_LOOKS[s['Ready']]['Skin']
    elif row == 'Class':
        s['Class'] = cycle(list(rules.CLASSES), s['Class'], step)
        s.pop('Skills', None)                                      # 0.17.0: another class, another list
        s.pop('Made', None)                                        # 0.18.0: and another life before it
        s['Look']['Armor'], s['Look']['Weapon'] = CLASS_KIT[s['Class']][3], CLASS_KIT[s['Class']][4]
        if figure_of(s) != 'drawn':
            s['Figure'] = s['Ready'].lower() if s['Class'] == next(x['Class'] for x in party.READY if x['Name'] == s['Ready']) else FIGURE_OF[s['Class']]
    elif row == 'Figure':
        s['Figure'] = cycle([k for k, _ in FIGURES], figure_of(s), step)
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
        if figure_of(s) != 'drawn' and s['Look'][row] == 'none' and row == 'Hair':       # nobody painted is bald
            s['Look'][row] = cycle(dict(LAYERS)[row], s['Look'][row], step)
    return s


def build_party(setup, level=1):
    """The four heroes the player made. A seat keeps its ready hero's threads, first line and memory (the story is
    written to them); the name, species, class, look, picture and voice are the player's."""
    key = repr((level, setup['Seats']))
    if _BUILT.get('Key') != key:                                   # 0.18.0: the pages ask for them many times a frame
        _BUILT.update(Key=key, Party=_build_party(setup, level))
    return copy.deepcopy(_BUILT['Party'])


_BUILT = {}


def ask(setup, row):
    """The page behind a row of this seat (0.18.0): its hero with everything but that, and what was answered before lit on it."""
    i, key = setup['Seat'], ASKS[row]
    h = _build_party(setup, 1, (i, key))[i]
    p = growth.Page(h, key, others=[k for j, o in enumerate(build_party(setup)) if j != i for k in o['Skills']])
    p.first = True
    return p.set((setup['Seats'][i].get('Made') or {}).get(key) or (build_party(setup)[i]['Made'].get(key)))


def answer(setup, page):
    """What was picked on it goes on the seat."""
    s = setup['Seats'][setup['Seat']]
    s['Made'] = dict(s.get('Made') or {}, **{page.key: page.got()})


def _build_party(setup, level, leave=None):
    specs = []
    for s, spec in zip(setup['Seats'], party.READY):
        sp = dict(spec)
        sp['Name'], sp['Species'], sp['Class'] = (s['Name'].strip() or spec['Name']), s['Species'], s['Class']
        if s['Class'] != spec['Class']:
            sp['Stance'] = CLASS_KIT[s['Class']][2]
        sp['Suggested'], sp['Skills'] = suggested(s), tuple(s.get('Skills') or ())      # 0.17.0: and the player's own pick
        sp['Made'] = dict(s.get('Made') or {})                     # 0.18.0: before the road, a style, one more skill
        sp['Order'] = order_of(s)                                  # K9 2: the class's order, one swap allowed
        sp['Threads'] = {k.lower(): thread_text(s, k) for k in ('Person', 'Place', 'Promise')}       # K9 6
        sp['Memory'] = thread_text(s, 'Memory')
        specs.append(sp)
    out = party.make(specs, level, leave)
    for h, s in zip(out, setup['Seats']):
        h['Look'], h['Portrait'], h['Voice'], h['Figure'] = dict(s['Look']), s['Portrait'], s['Voice'], figure_of(s)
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
        names[3 + i] = (s['Name'].strip() if len(s['Name'].strip()) <= 10 else s['Name'].split()[0][:10]) or 'Hero %d' % (i + 1)
    return [(n, 'done' if i < at else ('on' if i == at else 'todo')) for i, n in enumerate(names)]


AS_THEY_CAME = ('name', 'kind', 'abilities', 'background', 'skills', 'picture', 'voice', 'look', 'threads')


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
    if not s.get('Made'):
        out.append('background')
    if not s.get('Skills'):
        out.append('skills')
    if not s['Portrait']:
        out.append('picture')
    if not s['Voice']:
        out.append('voice')
    if s['Look'] == d['Look'] and figure_of(s) == figure_of(d):
        out.append('look')
    if not any(s[k] for k in THREAD_ROWS):
        out.append('threads')
    return out


def in_a_fight(h):
    """What this hero does when it comes to blows (0.15.10: it said the stance, and no fight reads a stance but the lantern's)."""
    kit = fight.KIT.get(h['Class'], fight.KIT['Fighter'])
    return 'In a fight: %s, armour class %d%s, and %s.' % (kit['Attack'][0], growth.ac(h, kit['Ac']), ', the lantern' if h['Stance'] == 'bear the light' else '', powers.of(h)[0])


def sheet_lines(setup, i):
    """The sheet as it stands, for the live preview beside the choices: what these picks make of the hero."""
    h = build_party(setup)[i]
    ab = h['Abilities']
    top = sorted(ab, key=lambda k: -ab[k])[:2]
    return ['Level %d %s %s.  %d hit points.' % (h['Level'], h['Species'], h['Class'], h['MaxHp']),
            'Best at %s %d and %s %d.' % (top[0], ab[top[0]], top[1], ab[top[1]]),
            'Good at %s.' % (', '.join(h['Skills'][:-1]) + ' and ' + h['Skills'][-1]),
            in_a_fight(h)]


# ---- what a row means, said beside it (0.15.10). The numbers are the game's own, never written here. Words: Duet's stand-ins for Shakespeare.
CLASS_SAYS = {
    'Barbarian': 'Little armour, a great axe, and more hit points than anybody.', 'Bard': 'Talks first, and is quick with a rapier when that fails.',
    'Cleric': 'Mail, a mace, and hands that know how to bind a wound.', 'Druid': 'Knows the green things, and they answer from a distance.',
    'Fighter': 'Stands in front, and is still there afterwards.', 'Monk': 'No armour and no weapon, and needs neither.',
    'Paladin': 'The best armour on the road, and somebody people listen to.', 'Ranger': 'Sees it first, and has a long bow.',
    'Rogue': 'Unseen, quick-fingered, and better from far away.', 'Sorcerer': 'Fire from the hand, and a way with people. Easily hurt.',
    'Warlock': 'A cold blast from far away, and a bargain nobody asks about.', 'Wizard': 'Has read about it. Fire from the hand. Easily hurt.'}
SPECIES_SAYS = {
    'Dragonborn': 'Tall, scaled, and hard to overlook.', 'Dwarf': 'Short, broad, and at home under a hill.', 'Elf': 'Long years, long memory. Both weigh on this road.',
    'Gnome': 'Small, curious, and hard to discourage.', 'Goliath': 'A head over everybody, from high places.', 'Halfling': 'Small, and nobody looks down in time.',
    'Human': 'From the towns along the road, mostly.', 'Orc': 'Strong, steady, and used to being looked at.', 'Tiefling': 'Horns in the family, and stories about it.'}
ABILITY_SAYS = {'STR': 'Strength', 'DEX': 'Dexterity', 'CON': 'Constitution', 'INT': 'Intelligence', 'WIS': 'Wisdom', 'CHA': 'Charisma'}


NUMBER = {2: 'two', 3: 'three', 4: 'four', 5: 'five', 6: 'six', 7: 'seven', 8: 'eight', 9: 'nine', 10: 'ten', 18: 'eighteen'}
MOST_ASKED = 4                                                  # a skill the road asks for this often is worth a word when nobody has it


def suggested(s):
    """What this seat's class comes with, before the player picks."""
    spec = next(x for x in party.READY if x['Name'] == s['Ready'])
    return tuple(spec['Skills']) if s['Class'] == spec['Class'] else CLASS_KIT[s['Class']][1]


def from_before(setup, i=None):
    """The two skills this seat's background gives."""
    return growth.BACKGROUNDS[build_party(setup)[setup['Seat'] if i is None else i]['Made']['back']['Name']][0]


def who_has(setup, skill, but=None):
    """The names of the company who are good at it."""
    return [h['Name'] for i, h in enumerate(build_party(setup)) if skill in h['Skills'] and i != but]


def nobody(setup):
    """One line on what the road asks for often and nobody of the four is good at."""
    A = skills.asked()
    miss = [k for k in sorted(A, key=lambda k: -A[k]) if A[k] >= MOST_ASKED and not who_has(setup, k)]
    return ['Nobody in the company is good at %s, and the road asks for %s often.' % (miss[0] if len(miss) == 1 else ', '.join(miss[:-1]) + ' or ' + miss[-1], 'it' if len(miss) == 1 else 'them')] if miss else []


def skill_rows(setup):
    """The page of skills: [(skill, taken, the number they roll with, what it is for, who else has it)]."""
    s = setup['Seats'][setup['Seat']]
    h = build_party(setup)[setup['Seat']]
    back = growth.BACKGROUNDS[h['Made']['back']['Name']][0]
    got = list(back) + [k for k in (s['Skills'] if s.get('Skills') is not None else skills.theirs(s, suggested(s), back)) if k not in back]
    out = []
    for k in skills.of(s['Class'])[1]:
        n = rules.mod(h['Abilities'][rules.SKILLS[k]]) + (rules.proficiency(1) if k in got else 0)
        out.append((k, k in got, n, skills.SAYS[k], skills.often(k), who_has(setup, k, setup['Seat'])))
    return out


def row_says(setup, row):
    """(a heading, [paragraphs]): what the row you are on is, and what it does for this hero as they stand."""
    s = setup['Seats'][setup['Seat']]
    h = build_party(setup)[setup['Seat']]
    kit, ab = fight.KIT[s['Class']], h['Abilities']
    what, by, n, die, reach = kit['Attack']
    to_hit, dmg = rules.mod(ab[by]) + rules.proficiency(1), rules.mod(ab[by])
    if row in ASKS:                                             # 0.18.0
        got, key = h['Made'][ASKS[row]], ASKS[row]
        if key == 'back':
            return 'Before the road: %s' % got['Name'], [growth.BACKGROUNDS[got['Name']][2], 'Good at %s and %s. %s.' % (*growth.BACKGROUNDS[got['Name']][0], growth.points_short(got)), 'Enter, or a click, opens the page: four lives to have had, and where its three points go.']
        if key == 'people':
            return 'One more: %s' % got['Skills'][0], [skills.SAYS[got['Skills'][0]], 'An elf notices things.' if s['Species'] == 'Elf' else 'A human learns quickly.', 'Enter, or a click, opens the list.']
        return 'A fighting style: %s' % got['Style'], [growth.STYLES[got['Style']], 'Enter, or a click, opens the page.']
    if row == 'Name':
        return 'Their name', ['Type it. The road will say it back to you, and so will the journal.']
    if row == 'Species':
        return s['Species'], [SPECIES_SAYS[s['Species']], gifts.sheet_lines(h)[0], 'And it is how they look, and how tall they stand.']
    if row == 'Class':
        out = [CLASS_SAYS[s['Class']],
               'Armour class %d. %s: d20%+d to hit, %dd%d%+d, %s.' % (growth.ac(h, kit['Ac']), what[0].upper() + what[1:], to_hit, n, die, dmg, 'on the next square' if reach < 2 else 'up to %d squares away' % reach),
               ]
        if h['Stance'] == 'bear the light':
            out[0] += ' Carries the lantern.'
        if s['Class'] in fight.EXTRA_ATTACK:
            out[-1] += ' At level 5: two strikes a turn.'
        elif s['Class'] in fight.CANTRIP:
            out[-1] += ' It grows at levels 5, 11 and 17.'
        out.append(powers.sheet_line(h))                        # 0.16.0
        out.append(gifts.sheet_lines(h)[1])                     # 0.18.0
        if s['Class'] in growth.STYLE_AT and growth.STYLE_AT[s['Class']] > 1:
            out[1] += ' A fighting style at level %d.' % growth.STYLE_AT[s['Class']]
        return s['Class'], out
    if row == 'Swap':
        out, rest = [], []
        for k in order_of(s):
            uses = (['the ' + what] if k == by else []) + (['hit points'] if k == 'CON' else []) + [x for x in h['Skills'] if rules.SKILLS[x] == k]
            (out if uses else rest).append('%s %d, %+d%s.' % (ABILITY_SAYS[k], ab[k], rules.mod(ab[k]), ': ' + ', '.join(uses) if uses else ''))
        return 'Six numbers to start from, and three points', out + [' '.join(rest)] * bool(rest) + ['Left and Right trade two of them.']
    if row == 'Skills':
        n, L = skills.of(s['Class'])
        return 'What they are good at: %s of %s, and two from before' % (NUMBER[n], NUMBER.get(len(L), len(L))), ['%s. A roll with one of these gets %d more.' % (', '.join(h['Skills']), rules.proficiency(1)),
                                                                                      'Enter, or a click, opens the list. Each of them says what it is for, and how often this road asks for it.'] + nobody(setup)
    if row == 'Figure':
        return 'The figure on the table', ['This is who stands in the fights and the talks. A painted one takes your colours for skin, hair and cloth.'
                                           if figure_of(s) != 'drawn' else 'Every piece of the small token is yours to pick, and nobody painted it.']
    if row == 'Portrait':
        return 'Their picture', ['Any picture in the portraits folder. Put in one of your own (png or jpg) and it is offered here. The figure on the table stays.']
    if row == 'Voice':
        return 'Their voice', ['One of the voices of this PC, for the lines they say. Left and Right let you hear it.']
    if row in THREAD_ROWS:
        return ('Their ' + row.lower() if not s.get(row) else 'Their %s, %d of %d' % (row.lower(), s[row], len(offered()[row]))), [
            thread_text(s, row)[:1].upper() + thread_text(s, row)[1:],
            'It is in the journal from the first day. Memories are what a lamp burns.' if row == 'Memory' else 'It is in the journal from the first day. A great lamp may ask for it.']
    if row in LAYER_NAMES:
        return LAYER_NAMES[row] if row != 'Color' else 'The colour of their clothes', ['The look never changes the numbers.']
    spec = next(x for x in party.READY if x['Name'] == s['Ready'])
    return 'Ready?', ['"%s"' % spec['First'], 'Tab goes to the next hero from any row. Esc comes back, so nothing here is final until you set out.']

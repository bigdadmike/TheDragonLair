"""looks.py - your token and your picture (AH-2; the owner's rule from The Ninth Lamp, 12-07: a token you customize, a
picture you bring). Same layers as the Ninth Lamp so the two games share one figure; the words are this city's."""
import os

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORTRAITS = os.path.join(HERE, 'portraits')
PICTURE_TYPES = ('.png', '.jpg', '.jpeg', '.bmp', '.gif', '.webp')

SKINS = [('fair', (232, 196, 160)), ('tan', (214, 170, 130)), ('olive', (190, 150, 108)), ('brown', (150, 104, 72)),
         ('dark', (104, 70, 50)), ('chrome', (176, 186, 196))]
HAIRS = [('black', (36, 30, 28)), ('brown', (90, 60, 40)), ('fair', (214, 180, 110)), ('white', (226, 226, 220)),
         ('neon pink', (240, 80, 170)), ('neon blue', (70, 190, 250)), ('acid green', (150, 230, 80)), ('none', None)]
HAIR_CUTS = ['short', 'long', 'tied back', 'hood up']
COLORS = [('black', (52, 48, 56)), ('grey', (128, 128, 132)), ('red', (170, 54, 60)), ('blue', (60, 90, 170)),
          ('teal', (40, 150, 150)), ('yellow', (220, 190, 60)), ('purple', (120, 70, 150)), ('orange', (220, 120, 50)),
          ('white', (224, 224, 228)), ('olive', (96, 110, 70))]
CLOAKS = [('none', None)] + COLORS
BUILDS = ['slim', 'sturdy', 'small']
WEAR = ['street clothes', 'jacket', 'armour vest', 'plating', 'long coat']
HANDS = ['nothing', 'blade', 'baton', 'long gun', 'deck', 'med kit', 'shield and blade']
LAYERS = [('Build', BUILDS), ('Skin', [n for n, _ in SKINS]), ('Hair', [n for n, _ in HAIRS]), ('HairCut', HAIR_CUTS),
          ('Armor', WEAR), ('Color', [n for n, _ in COLORS]), ('Cloak', [n for n, _ in CLOAKS]), ('Weapon', HANDS)]
LAYER_NAMES = {'Build': 'Build', 'Skin': 'Skin', 'Hair': 'Hair colour', 'HairCut': 'Hair', 'Armor': 'Wearing',
               'Color': 'Colour', 'Cloak': 'Wrap', 'Weapon': 'In hand'}
_DRAW_WEAR = {'street clothes': 'clothes', 'jacket': 'leather', 'armour vest': 'mail', 'plating': 'plate', 'long coat': 'robe'}
_DRAW_HAND = {'nothing': 'none', 'blade': 'sword', 'baton': 'mace', 'long gun': 'long gun', 'deck': 'deck', 'med kit': 'med kit',     # Dexter: drawn as themselves
              'shield and blade': 'shield and sword'}
EDGE_LOOK = {'runner': ('slim', 'jacket', 'nothing', 'yellow'), 'fixer': ('slim', 'long coat', 'nothing', 'purple'),
             'splicer': ('slim', 'street clothes', 'deck', 'teal'), 'medic': ('slim', 'jacket', 'med kit', 'white'),
             'enforcer': ('sturdy', 'armour vest', 'baton', 'black')}


def draw_look(look):
    d = dict(look)
    d['Armor'] = _DRAW_WEAR.get(look.get('Armor'), look.get('Armor', 'clothes'))
    d['Weapon'] = _DRAW_HAND.get(look.get('Weapon'), look.get('Weapon', 'none'))
    return d


def default_look(c):
    b, w, h, col = EDGE_LOOK.get(c.get('Edge') or 'runner', EDGE_LOOK['runner'])
    return {'Build': b, 'Skin': 'tan', 'Hair': 'black', 'HairCut': 'short', 'Armor': w, 'Color': col, 'Cloak': 'none', 'Weapon': h}


def rgb(table, name):
    return dict(table).get(name)


def cycle(options, value, step=1):
    i = options.index(value) if value in options else 0
    return options[(i + step) % len(options)]


def portraits(folder=None):
    folder = folder or PORTRAITS
    if not os.path.isdir(folder):
        return []
    return sorted(f for f in os.listdir(folder) if f.lower().endswith(PICTURE_TYPES) and not f.startswith('_'))


def portrait_path(name, folder=None):
    p = os.path.join(folder or PORTRAITS, name or '')
    return p if name and os.path.isfile(p) else None

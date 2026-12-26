"""The Ninth Lamp - the walking window, Ultima old-school style (Doc, NL 0.1, owner 12-02 09:24/09:29).

A top-down tile map that scrolls with the party; the lamp's light and the dark beyond it; towns you walk into;
people you talk to by keyword; the chapter's scenes over the map. All art is drawn in code (our own pixels, no
borrowed tiles or fonts). The rules and the words live in ninthlamp/ (world.py); this file only draws and listens.

Run:   python view/play.py                 (a window; arrows or WASD walk, T talks to who is next to you,
                                            1-3 pick a reply, Space goes on, J the journal, L the lives, F5 save, F9 load,
                                            Esc closes what is open, then asks before it quits)
       python view/play.py --shots DIR     (no window: plays chapter 1 by itself and writes PNGs of what it saw)
"""
import json
import math
import os
import re
import random
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
if '--shots' in sys.argv:
    os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
    os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')

import pygame  # noqa: E402
import letters  # noqa: E402
import stand  # noqa: E402      # GEM-721: standees, their bases, the place behind them, a die to look at

from ninthlamp import carried, fight as fight_mod, looks, powers, rng, rules, saves, speech, world  # noqa: E402
try:                                                            # ART-09
    from view.light2d import ShadowCache, solid_of, rim, blocked  # noqa: E402
except ImportError:
    sys.path.insert(0, HERE)
    from light2d import ShadowCache, solid_of, rim, blocked  # noqa: E402
try:                                                            # GEM-523
    from view import pages  # noqa: E402
except ImportError:
    sys.path.insert(0, HERE)
    import pages  # noqa: E402


MAP_SOLID = ('wall', 'roof', 'tree', 'mill', 'crag')                 # ART-09: what stops a lamp's light on a map
FILL_REACH, FILL_GAIN = 2.2, 0.5                                # ART-09: the shadowed fill light, its reach (x R) and strength


def row_step(n):
    """How far apart n rows of a hero's page stand, and how far where a group of them ends."""
    return (22, 28) if n < 17 else (20, 24) if n < 18 else (19, 23) if n < 21 else (17, 20)


def fight_speed():
    return fight_mod.SPEED

T, Z = 16, 3
TS = T * Z
COLS, ROWS = 19, 13
PANEL = 190
W, H = COLS * TS, ROWS * TS + PANEL
SAVE = os.path.join(HERE, '..', 'saves', 'quick.json')
KEYS_LINE = 'Click or arrows walk   T talk   J journal   L lives   P pack   F5 save   F9 load   F11 full screen   Esc quit'   # the PC's key line (NL-44)
FIGHT_KEYS_LINE = 'Click or arrows move   A attack   C, V, B abilities   Space end turn   Page Up older news   J journal   L lives   P pack'
WEB_KEYS_LINE = 'Click or arrows walk   T talk   J journal   L lives   P pack   The game saves itself; Save file keeps a copy'
FILE_KEYS = (pygame.K_F5, pygame.K_F9)                           # GEM-521: read before a scene, a talk or a die takes the key
TURN_ON = (pygame.K_PAGEDOWN, pygame.K_RIGHT, pygame.K_DOWN)        # GEM-523: a long text turns its pages
TURN_BACK = (pygame.K_PAGEUP, pygame.K_LEFT, pygame.K_UP, pygame.K_BACKSPACE)
PAGE_KEYS = (pygame.K_j, pygame.K_l, pygame.K_p)                 # the journal, the lives and the pack: in a scene too
PACK = 'pack'                                                    # 0.18.3: journal_open holds this while what they carry is open
CARRY_ROWS = 5                                                   # how many companies the first screen shows at once

PAL = {
    'grass': [(62, 92, 48), (70, 102, 52), (56, 84, 44), (78, 110, 58)],
    'field': [(122, 118, 62), (134, 128, 70), (110, 106, 56), (146, 138, 80)],
    'cobble': [(118, 112, 104), (104, 98, 92), (132, 126, 116), (92, 86, 80)],
    'dirt': [(118, 92, 62), (108, 84, 56), (128, 100, 68)],
    'wall': [(148, 136, 120), (128, 116, 102), (160, 148, 130)],
    'roof': [(122, 58, 40), (104, 48, 34), (140, 70, 46)],
    'water': [(46, 72, 104), (54, 84, 118), (40, 64, 94)],
    'leaf': [(42, 74, 40), (50, 86, 46), (36, 64, 34), (60, 96, 52)],
    'hill': [(96, 110, 62), (86, 100, 56), (108, 120, 70)],
    'crag': [(110, 106, 100), (94, 90, 86), (126, 122, 116)],
    'marsh': [(58, 84, 64), (50, 76, 70), (66, 92, 60)],
}
PANELS = os.path.join(HERE, '..', 'data', 'story', 'panels')     # ART-33: comic panels, when made and passed
TABLE_LOW = (132, 108)                                            # 0.15.9: the table may be lower than a picture: the king himself was left out for want of a finger's breadth
PANEL_HEIGHTS = (216, 162)                                       # above the words if they fit under it; if not, the pictures go first on their own plate
INK, GOLD, DIM, BG = (226, 220, 204), (240, 196, 96), (150, 146, 136), (18, 16, 22)
CRYPT_TOP = "###.###"                                          # Dexter NL-98: K18, Coldbrook's undercroft (the stair in the top wall)
ARREARS_TOP = "#.#X#.#"                                        # Dexter NL-93: K17, the House of Arrears (the black door X in the far wall)
DECK_TOP = "~#####~"                                           # Dexter NL-83: K16 s4, the deck of the Patience (sea both sides)
UNDERCROFT_TOP = "#######"                                     # Dexter NL-75: K14 s3, the undercroft (7 wide, 6 deep)
GREEN_ROWS = ['##...##', '#.....#', '...~~.E', 'P..L~~.', 'P..~~.E', '#.....#', '##..E##']   # Dexter NL-125: ch01 aldersford-green
WEIR_ROWS = ["~~~~~~~", "~E~~~E~", "~.....~", "~.###.~", "P.....~", "P~~~~E~", "~~~~~~~"]   # Dexter NL-42: K12 s3, the drowned weir


def _seed(*k):
    return zlib.crc32(repr(k).encode()) & 0xffffffff


def _speckle(s, r, p, n=60):
    """ART-04 (Dexter): the ground as whole little things, not noise: the base shade, then a few short dashes in the kind's other
    shades (was n single pixels of any shade: grain). Same seed, same tile."""
    s.fill(p[0])
    for _ in range(max(3, n // 8)):
        a, b = r.randrange(T - 2), r.randrange(T)
        c = r.choice(p[1:])
        s.set_at((a, b), c)
        s.set_at((a + 1, b), c)


def tile(kind, x, y):
    """One 16x16 tile by its art word (Dexter's Legend Tile), drawn pixel by pixel, the same every time."""
    r = random.Random(_seed(kind, x, y))
    s = pygame.Surface((T, T))
    if kind in ('grass', 'field', 'hill', 'marsh', 'dirt', 'crag'):
        _speckle(s, r, PAL[kind])
        if kind == 'grass':
            for _ in range(5):
                a, b = r.randrange(1, T - 1), r.randrange(2, T)
                s.set_at((a, b), (92, 126, 66))
                s.set_at((a, b - 1), (92, 126, 66))
        elif kind == 'field':
            for row in range(2, T, 4):
                pygame.draw.line(s, (96, 92, 48), (0, row), (T - 1, row))
        elif kind == 'hill':
            pygame.draw.arc(s, (124, 136, 84), (1, 5, 14, 14), 0.2, 2.9, 2)
        elif kind == 'marsh':
            for _ in range(4):
                a, b = r.randrange(T - 4), r.randrange(T)
                pygame.draw.line(s, (70, 100, 120), (a, b), (a + 3, b))
            for _ in range(3):
                a = r.randrange(T)
                pygame.draw.line(s, (110, 130, 70), (a, T - 1), (a, T - 5))
        elif kind == 'crag':
            pygame.draw.polygon(s, (140, 136, 128), [(2, 15), (7, 2), (14, 15)])
            pygame.draw.polygon(s, (90, 86, 82), [(7, 2), (14, 15), (9, 15)])
    elif kind == 'cobble':
        s.fill((70, 66, 62))
        for y0 in range(0, T, 4):
            off = 2 if (y0 // 4) % 2 else 0
            for x0 in range(-off, T, 4):
                pygame.draw.rect(s, r.choice(PAL['cobble']), (x0 + 1, y0 + 1, 3, 3))
    elif kind == 'wall':
        s.fill((96, 88, 78))
        for y0 in range(0, T, 4):
            off = 4 if (y0 // 4) % 2 else 0
            for x0 in range(-off, T, 8):
                pygame.draw.rect(s, r.choice(PAL['wall']), (x0 + 1, y0 + 1, 7, 3))
    elif kind == 'roof':
        s.fill((80, 36, 26))
        for y0 in range(0, T, 3):
            off = 2 if (y0 // 3) % 2 else 0
            for x0 in range(-off, T, 4):
                pygame.draw.rect(s, r.choice(PAL['roof']), (x0, y0, 3, 2))
    elif kind in ('water', 'ford'):
        s.fill(PAL['water'][0])
        for _ in range(10):
            a, b = r.randrange(T - 3), r.randrange(T)
            pygame.draw.line(s, (90, 122, 150), (a, b), (a + 2, b))
        if kind == 'ford':
            for _ in range(5):
                pygame.draw.rect(s, (120, 112, 100), (r.randrange(T - 3), r.randrange(T - 2), 3, 2))
    elif kind == 'tree':
        _speckle(s, r, PAL['grass'])
        pygame.draw.rect(s, (82, 58, 36), (7, 10, 2, 5))
        for _ in range(50):
            a, d = r.uniform(0, 6.28), r.uniform(0, 6)
            pygame.draw.rect(s, r.choice(PAL['leaf']), (int(8 + math.cos(a) * d), int(7 + math.sin(a) * d * 0.9), 2, 2))
    else:
        _speckle(s, r, PAL['grass'])
        if kind == 'fence':
            pygame.draw.line(s, (110, 84, 56), (0, 6), (T - 1, 6), 2)
            pygame.draw.line(s, (110, 84, 56), (0, 11), (T - 1, 11), 2)
            for a in (2, 8, 14):
                pygame.draw.line(s, (90, 66, 44), (a, 3), (a, 14), 2)
        elif kind == 'shrine':
            pygame.draw.rect(s, (150, 146, 136), (5, 4, 6, 10))
            pygame.draw.rect(s, (120, 116, 106), (4, 13, 8, 2))
            pygame.draw.rect(s, (240, 200, 110), (7, 6, 2, 2))
        elif kind == 'cart':
            s.fill(PAL['dirt'][0])
            pygame.draw.rect(s, (120, 84, 50), (2, 5, 12, 6))
            pygame.draw.circle(s, (60, 44, 30), (5, 12), 3, 1)
            pygame.draw.circle(s, (60, 44, 30), (12, 12), 3, 1)
        elif kind == 'milestone':
            s.fill(PAL['dirt'][0])
            pygame.draw.rect(s, (160, 156, 146), (5, 3, 6, 11))
            pygame.draw.rect(s, (110, 84, 56), (11, 9, 4, 2))
        elif kind == 'post':
            pygame.draw.rect(s, (40, 36, 34), (7, 4, 2, 11))
            pygame.draw.rect(s, (60, 54, 50), (5, 1, 6, 4))
        elif kind == 'lamp':
            s.fill((70, 66, 62))
            pygame.draw.rect(s, (40, 36, 34), (6, 5, 4, 10))
            pygame.draw.rect(s, (60, 54, 50), (4, 0, 8, 6))
        elif kind == 'door':
            s.fill((96, 88, 78))
            pygame.draw.rect(s, (90, 60, 36), (4, 2, 8, 14))
            s.set_at((10, 9), (220, 190, 110))
        elif kind == 'mill':
            s.fill((96, 88, 78))
            pygame.draw.rect(s, (130, 120, 104), (2, 4, 12, 12))
            pygame.draw.line(s, (90, 66, 44), (8, 0), (8, 10), 2)
            pygame.draw.line(s, (90, 66, 44), (3, 5), (13, 5), 2)
        elif kind == 'stair':
            s.fill((50, 46, 44))
            for i in range(4):
                pygame.draw.rect(s, (90, 86, 80), (2 + i, 2 + i * 3, 12 - 2 * i, 2))
    return s


def person(tunic, hair, skin=(214, 170, 130), cloak=None, beard=False, staff=False, pale=False):
    s = pygame.Surface((T, T), pygame.SRCALPHA)
    if pale:
        skin, tunic, hair = (170, 186, 196), (90, 104, 122), (120, 130, 140)
    pygame.draw.ellipse(s, (0, 0, 0, 90), (3, 13, 10, 3))
    if cloak:
        pygame.draw.polygon(s, cloak, [(4, 6), (12, 6), (13, 14), (3, 14)])
    pygame.draw.rect(s, tunic, (5, 7, 6, 5))
    pygame.draw.rect(s, (60, 46, 36), (5, 12, 2, 3))
    pygame.draw.rect(s, (60, 46, 36), (9, 12, 2, 3))
    pygame.draw.rect(s, skin, (5, 2, 6, 5))
    pygame.draw.rect(s, hair, (5, 1, 6, 2))
    s.set_at((6, 4), (30, 24, 20))
    s.set_at((9, 4), (30, 24, 20))
    if beard:
        pygame.draw.rect(s, (220, 220, 214), (5, 5, 6, 3))
    if staff:
        pygame.draw.line(s, (120, 92, 60), (13, 1), (13, 15))
        s.set_at((12, 1), (230, 190, 90))
    return s


FH = 24                                    # NL 0.3.0 (owner 12-07): figures are 16 wide and 24 tall, slimmer and a head taller


def _sh(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c[:3])


LAMP_INK, LAMP_IRON, LAMP_IRON_LIT, LAMP_STONE = (18, 14, 20), (66, 72, 82), (118, 124, 132), ((206, 200, 184), (174, 168, 154), (138, 132, 122))
LAMP_GLASS_LIT, LAMP_GLASS_DARK = ((255, 240, 180), (248, 200, 100), (214, 142, 54)), ((58, 68, 94), (28, 32, 48), (28, 32, 48))
_LAMPS = {}


_SHELVES = {}


def shelf_sprite(up, v, cs):
    """Dexter NL-119: one of the king's shelves at fight scale. Standing: a dark wood case a square wide, taller than the square,
    every board of it lined with folded papers. Over: the case on its back and the lines spilled round it. 19 px drawn, scaled to the square."""
    key = (up, v, cs)
    if key not in _SHELVES:
        WOOD, WOOD_D, INK_ = (82, 58, 36), (52, 36, 24), (18, 14, 20)
        PAPERS = ((240, 232, 210), (200, 184, 148), (154, 136, 102))
        r = random.Random('shelf:%s:%d' % (up, v))
        if up:
            s = pygame.Surface((19, 26), pygame.SRCALPHA)
            s.fill(WOOD_D, (2, 0, 15, 26)); s.fill(WOOD, (3, 0, 1, 26)); s.fill(WOOD, (15, 0, 1, 26))
            for y in range(2, 24, 5):
                s.fill(WOOD, (3, y + 4, 13, 1))
                for x in range(4, 15, 2):
                    if r.random() < 0.85:
                        s.fill(r.choice(PAPERS), (x, y + 1, 1, 3))
            pygame.draw.rect(s, INK_, (2, 0, 15, 26), 1)
        else:
            s = pygame.Surface((19, 19), pygame.SRCALPHA)
            s.fill(WOOD_D, (1, 9, 17, 7)); s.fill(WOOD, (1, 9, 17, 1))
            for x in range(3, 17, 4):
                s.fill(WOOD, (x, 10, 1, 6))
            pygame.draw.rect(s, INK_, (1, 9, 17, 7), 1)
            for _ in range(9):                                      # the lines, spilled
                x, y = r.randint(0, 17), r.choice((r.randint(4, 8), r.randint(16, 18)))
                s.fill(r.choice(PAPERS), (x, y, 2, 1))
        _SHELVES[key] = pygame.transform.scale(s, (cs, s.get_height() * cs // 19))
    return _SHELVES[key]


_RATS = {}

# Dexter NL-138: the owed dead by what the chapters say of them, so a ring of them is people and not one grey man repeated (drawn pale)
FOE_LOOKS = [('the shepherd', dict(Build='slim', Skin='tan', Hair='grey', HairCut='hood up', Armor='clothes', Color='brown', Cloak='brown', Weapon='staff')),
             ('the woman in the wedding dress', dict(Build='slim', Skin='fair', Hair='fair', HairCut='long', Armor='robe', Color='cream', Cloak='none', Weapon='none')),
             ('the schoolmaster with the slate', dict(Build='slim', Skin='fair', Hair='grey', HairCut='tied back', Armor='robe', Color='black', Cloak='none', Weapon='none')),
             ('out of the dark', dict(Build='slim', Skin='grey', Hair='black', HairCut='hood up', Armor='robe', Color='black', Cloak='black', Weapon='none')),   # the fourth (Dexter 20:13)
             # 0.15.9: the river's own dead at the drowned weir, who were one grey man three times over (each from the words of their name)
             ('bargeman', dict(Build='sturdy', Skin='tan', Hair='black', HairCut='short', Armor='leather', Color='blue', Cloak='none', Weapon='staff')),
             ('old woman with the empty', dict(Build='small', Skin='fair', Hair='white', HairCut='tied back', Armor='robe', Color='cream', Cloak='brown', Weapon='none')),
             ('drover', dict(Build='slim', Skin='tan', Hair='brown', HairCut='short', Armor='clothes', Color='green', Cloak='brown', Weapon='none')),
             ('drowned sailor', dict(Build='sturdy', Skin='tan', Hair='black', HairCut='short', Armor='clothes', Color='blue', Cloak='none', Weapon='dagger')),
             ('a walker with', dict(Build='slim', Skin='fair', Hair='grey', HairCut='hood up', Armor='robe', Color='grey', Cloak='grey', Weapon='none')),
             ('a soldier of the Host', dict(Build='sturdy', Skin='tan', Hair='brown', HairCut='short', Armor='mail', Color='grey', Cloak='none', Weapon='spear')),
             ('a livery dead', dict(Build='sturdy', Skin='tan', Hair='brown', HairCut='short', Armor='mail', Color='red', Cloak='red', Weapon='sword')),
             ("the king's servant", dict(Build='slim', Skin='fair', Hair='grey', HairCut='tied back', Armor='robe', Color='purple', Cloak='gold', Weapon='none')),   # ch04: a court coat, very upright
             ('the man in the cellar', dict(Build='sturdy', Skin='tan', Hair='grey', HairCut='short', Armor='leather', Color='brown', Cloak='none', Weapon='spear')),   # a watchman three hundred years at his post
             (' dun', dict(Build='slim', Skin='fair', Hair='grey', HairCut='short', Armor='clothes', Color='black', Cloak='black', Weapon='none')),   # ch03: the court's duns, coats, candles held low
             ('a door guard', dict(Build='sturdy', Skin='fair', Hair='grey', HairCut='short', Armor='plate', Color='grey', Cloak='black', Weapon='spear'))]


# the waves (owed dead n, ring dead n) are a crowd: farmers, a fisherwoman, a carter, an old woman, a baker of the short folk, a clerk of somewhere (nobody under age: the studio's rule)
CROWD = [dict(Build='sturdy', Skin='tan', Hair='brown', HairCut='short', Armor='clothes', Color='brown', Cloak='none', Weapon='none'),
         dict(Build='slim', Skin='fair', Hair='black', HairCut='tied back', Armor='clothes', Color='blue', Cloak='grey', Weapon='none'),
         dict(Build='sturdy', Skin='brown', Hair='black', HairCut='short', Armor='leather', Color='green', Cloak='none', Weapon='none'),
         dict(Build='slim', Skin='fair', Hair='white', HairCut='hood up', Armor='robe', Color='grey', Cloak='brown', Weapon='staff'),
         dict(Build='small', Skin='olive', Hair='grey', HairCut='tied back', Armor='leather', Color='cream', Cloak='none', Weapon='none'),
         dict(Build='slim', Skin='tan', Hair='grey', HairCut='short', Armor='robe', Color='black', Cloak='none', Weapon='none')]


# 0.15.9: the living whom a scene shows and gives no name: they stand on the table as themselves, in their own colours (a stand-in until painted)
FOLK = [('another villager', dict(Build='sturdy', Skin='tan', Hair='black', HairCut='short', Armor='clothes', Color='green', Cloak='none', Weapon='none')),
        ('villager', dict(Build='slim', Skin='fair', Hair='brown', HairCut='tied back', Armor='clothes', Color='blue', Cloak='brown', Weapon='none')),
        ('a carter', dict(Build='sturdy', Skin='tan', Hair='brown', HairCut='short', Armor='leather', Color='brown', Cloak='brown', Weapon='none')),
        ('the new teacher', dict(Build='slim', Skin='fair', Hair='fair', HairCut='short', Armor='clothes', Color='grey', Cloak='none', Weapon='none')),
        ('a clerk of the court', dict(Build='slim', Skin='fair', Hair='grey', HairCut='short', Armor='robe', Color='black', Cloak='none', Weapon='none')),
        ('a fisherman', dict(Build='sturdy', Skin='tan', Hair='grey', HairCut='short', Armor='clothes', Color='blue', Cloak='none', Weapon='none')),
        ('a fisherwoman', dict(Build='sturdy', Skin='tan', Hair='black', HairCut='tied back', Armor='clothes', Color='blue', Cloak='grey', Weapon='none')),
        ('an old woman', dict(Build='small', Skin='tan', Hair='white', HairCut='tied back', Armor='clothes', Color='brown', Cloak='grey', Weapon='none'))]


def folk_look(name):
    return next((look for key, look in FOLK if key in str(name)), None)


def foe_look(name):
    n = str(name)
    look = next((look for key, look in FOE_LOOKS if key in n), None)
    if look is None and (n.startswith('owed dead ') or n.startswith('ring dead ')) and n.split()[-1].isdigit():
        look = CROWD[int(n.split()[-1]) % len(CROWD)]                     # Dexter NL-141
    return look



def rat_sprite(v=0):
    """Dexter NL-137: a giant rat at figure size (16 x 24, the beast low at the foot of it) for the undercroft's rats, which were
    drawn as pale people. Grey-brown, a pink tail, one red eye; three variants so the three are told apart."""
    if v not in _RATS:
        FUR = ((96, 84, 74), (112, 96, 80), (84, 76, 72))[v % 3]
        FUR_D, FUR_L, INK_, PINK, EYE = (58, 50, 46), (140, 124, 106), (18, 14, 20), (196, 140, 140), (200, 40, 40)
        s = pygame.Surface((16, 24), pygame.SRCALPHA)
        s.fill(FUR, (3, 15, 9, 6)); s.fill(FUR, (2, 16, 11, 4)); s.fill(FUR, (11, 14, 4, 5))   # body and head (facing right)
        s.fill(FUR_L, (4, 15, 6, 1)); s.fill(FUR_D, (3, 20, 9, 1))                           # light on the back, shade under
        s.fill(FUR_D, (11, 13, 2, 2))                                                          # ear
        s.fill(EYE, (13, 15, 1, 1)); s.fill(PINK, (15, 17, 1, 1))                              # eye, nose
        for x, y in ((1, 18), (0, 19), (0, 20), (1, 21), (2, 22)):                             # the tail curling round behind
            s.fill(PINK, (x, y, 1, 1))
        s.fill(FUR_D, (4, 21, 2, 2)); s.fill(FUR_D, (9, 21, 2, 2))                             # feet
        pygame.draw.lines(s, INK_, False, [(2, 16), (3, 15), (11, 14), (12, 13), (15, 16), (15, 18), (12, 20), (3, 21), (2, 20), (2, 16)])
        big = pygame.transform.scale(s.subsurface((0, 12, 16, 12)), (16, 15))   # a GIANT rat: a little taller than it was drawn (play note)
        s = pygame.Surface((16, 24), pygame.SRCALPHA)
        s.blit(big, (0, 24 - 15))
        _RATS[v] = s
    return _RATS[v]


def lamp_sprite(lit, frame=0, k=3):
    """ART-04 (Dexter): the great lamp as pixel art on the remaster's palette, 14 x 30 native, ink outline: a stone plinth, an iron
    post, a caged glass head with a cap and finial. Lit: the glass bright, the flame's heart moves between two frames. Shown x3 on
    the map, x2 on a fight square (so it stands inside its square). The light round it is the frame's (glow_disc), not the sprite's."""
    key = (bool(lit), frame % 2 if lit else 0, k)
    if key in _LAMPS:
        return _LAMPS[key]
    s = pygame.Surface((14, 30), pygame.SRCALPHA)
    g = LAMP_GLASS_LIT if lit else LAMP_GLASS_DARK
    s.fill(LAMP_STONE[1], (3, 26, 8, 3)); s.fill(LAMP_STONE[0], (3, 26, 8, 1)); s.fill(LAMP_STONE[2], (3, 28, 8, 1))     # plinth
    s.fill(LAMP_IRON, (6, 11, 2, 15)); s.fill(LAMP_IRON_LIT, (6, 11, 1, 15))                                          # the tall post
    s.fill(LAMP_IRON, (5, 18, 4, 1))                                                                                  # a collar on it
    s.fill(LAMP_IRON, (2, 3, 10, 8))                                                                                  # the cage
    s.fill(g[1], (3, 4, 8, 6)); s.fill(g[0], (4, 5, 2, 3)) if lit else s.fill(g[2], (9, 5, 1, 4))                     # glass
    s.fill(LAMP_IRON, (6, 4, 2, 6))                                                                                   # the middle bar
    if lit:
        s.fill(g[0], (6, 5 + key[1], 2, 3)); s.fill((255, 248, 220), (6, 6 + key[1], 2, 1))                           # the flame's heart
    s.fill(LAMP_IRON, (1, 2, 12, 1)); s.fill(LAMP_IRON_LIT, (2, 1, 10, 1)); s.fill(LAMP_IRON, (6, 0, 2, 1))           # cap, finial
    s.fill(LAMP_IRON, (1, 11, 12, 1))                                                                                 # the cage's foot
    out = pygame.Surface((14, 30), pygame.SRCALPHA)                                                                   # 1-pixel ink round the shape
    m = pygame.mask.from_surface(s)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        out.blit(m.to_surface(setcolor=LAMP_INK + (255,), unsetcolor=(0, 0, 0, 0)), (dx, dy))
    out.blit(s, (0, 0))
    _LAMPS[key] = pygame.transform.scale(out, (14 * k, 30 * k))
    return _LAMPS[key]


_FIGHT_TILES = {}
_FIGURES = {}   # OPT-01 (NetRunner): a figure is drawn pixel by pixel once per look, not every frame (callers copy or scale it)


def figure(look, pale=False, frame=0):
    key = (tuple(sorted((k, repr(v)) for k, v in look.items())), bool(pale), 1 if frame else 0)
    got = _FIGURES.get(key)
    if got is None:
        if len(_FIGURES) > 512:
            _FIGURES.clear()
        got = _FIGURES[key] = _figure_drawn(look, pale, frame)
    return got


def _figure_drawn(look, pale=False, frame=0):
    """A slim figure from a token's layers (looks.LAYERS): build, skin, hair and cut, armour, colour, cloak, in hand.
    16 x 24 of our own pixels; frame 1 is the other foot forward (the walk). Dexter 12-07: redrawn. A 5-wide head on a
    neck, shoulders that taper to a waist, lit from the upper left (a light column, a dark column), legs that step and
    arms that swing, and a dark rim so it reads on a painted map. Layer names, size and the two frames are unchanged."""
    s = pygame.Surface((T, FH), pygame.SRCALPHA)
    skin = looks.rgb(looks.SKINS, look.get('Skin', 'tan')) or (214, 170, 130)
    hair = looks.rgb(looks.HAIRS, look.get('Hair', 'brown'))
    col = looks.rgb(looks.COLORS, look.get('Color', 'grey')) or (128, 128, 132)
    cloak = looks.rgb(looks.CLOAKS, look.get('Cloak', 'none'))
    armor, build, cut, hand = look.get('Armor', 'clothes'), look.get('Build', 'slim'), look.get('HairCut', 'short'), look.get('Weapon', 'none')
    if pale:
        skin, col, hair, cloak = (170, 186, 196), (90, 104, 122), (120, 130, 140), None
    px = s.set_at
    small, sturdy = build == 'small', build == 'sturdy'
    top = 5 if small else 0                                   # the short folk stand a head lower
    sw = 7 if sturdy else 5                                   # shoulders
    ww = 5 if (sturdy or small) else 3                        # waist
    sx, wx = 8 - sw // 2, 8 - ww // 2
    hip = top + 14                                            # the first leg row
    f = 1 if frame else 0
    pygame.draw.ellipse(s, (0, 0, 0, 80), (3, 21, 11, 3))
    # the cloak hangs behind: wider than the shoulders, to the calf, a fold down it
    if cloak:
        for y in range(top + 7, 21):
            k = (y - top - 7) // 5
            for x in range(sx - 1 - k // 2, sx + sw + 1 + k // 2):
                px((x, y), _sh(cloak, 0.78 if (x + f) % 3 == 0 else 0.92))
    # legs and boots
    if armor in ('mail', 'plate'):
        legc = (112, 116, 126)
    elif armor == 'robe':
        legc = col
    else:
        legc = (86, 70, 56) if armor == 'leather' else (72, 66, 78)
    boot = (46, 36, 30)
    if armor == 'robe':                                       # a skirt to the ankle; the hem swings with the step
        for y in range(hip, 21):
            w = ww + 1 + (y - hip) // 3
            x0 = 8 - w // 2 - (f if y > hip + 3 else 0) + (1 if w % 2 == 0 and not f else 0)
            for x in range(x0, x0 + w):
                px((x, y), _sh(col, 1.1 if x == x0 else (0.7 if x == x0 + w - 1 else (0.82 if (x - x0) % 2 else 0.95))))
        px((7, 21), boot); px((9, 21), boot)
    else:
        lx, rx = wx, wx + ww - 2                              # each leg two wide; they part below the hip
        if ww == 3:
            lx, rx = 6, 8
        fwd, back = (lx, rx) if not f else (rx, lx)
        for y in range(hip, 21):
            px((fwd, y), _sh(legc, 1.12)); px((fwd + 1, y), legc)
            if y < 20:
                px((back, y), _sh(legc, 0.86)); px((back + 1, y), _sh(legc, 0.7))
        d = -1 if fwd == lx else 1                            # the forward foot points out, the back foot is lifted
        px((fwd, 21), boot); px((fwd + 1, 21), boot); px((fwd + (0 if d < 0 else 1) + d, 21), boot)
        px((back, 20), boot); px((back + 1, 20), boot)
        if armor == 'plate':
            px((fwd, hip + 3), (190, 194, 204)); px((back, hip + 3), (160, 164, 174))
    # the body: shoulders taper to the waist over 7 rows
    metal = (176, 180, 190)
    for i in range(7):
        y = top + 7 + i
        w = sw if i < 3 else (sw - 1 if i < 5 and sw - ww > 1 else ww) if sw != ww else sw
        w = max(ww, w)
        x0 = 8 - w // 2
        for x in range(x0, x0 + w):
            c = col
            if armor == 'mail':
                c = (150, 154, 162) if (x + y) % 2 else (116, 120, 130)
                if i == 0 or (x == 8 and i < 4):
                    c = col                                  # a tabard in her colour over the mail
            elif armor == 'plate':
                c = metal if i < 5 else col
                if i == 2:
                    c = (120, 124, 134)
            elif armor == 'leather':
                c = (124, 88, 56) if i < 5 else col
                if x == 8 and i < 5:
                    c = (84, 58, 38)
            elif armor == 'robe' and x == 8 and i > 0:
                c = _sh(col, 0.72)
            k = 1.14 if x == x0 else (0.74 if x == x0 + w - 1 else 1.0)
            px((x, y), _sh(c, k))
    by = top + 13                                             # the belt and its buckle
    for x in range(wx, wx + ww):
        px((x, by), (64, 48, 36))
    px((8, by), (214, 180, 90))
    if armor == 'plate':                                      # pauldrons
        px((sx, top + 7), (214, 218, 226)); px((sx + sw - 1, top + 7), (112, 114, 124))
    # arms swing against the legs; a hand at the end
    sleeve = _sh((150, 154, 162) if armor in ('mail', 'plate') else ((124, 88, 56) if armor == 'leather' else col), 0.84)
    la, ra = (6, 5) if not f else (5, 6)                      # arm lengths: left, right
    for i in range(la):
        px((sx - 1, top + 8 + i), _sh(sleeve, 1.15))
    px((sx - 1, top + 8 + la), skin)
    for i in range(ra):
        px((sx + sw, top + 8 + i), _sh(sleeve, 0.8))
    px((sx + sw, top + 8 + ra), _sh(skin, 0.88))
    rh = top + 8 + ra                                         # the right hand's row: what she carries rides on it
    # neck and head: 5 wide, 5 tall, a jaw one narrower, eyes, the far cheek in shade
    px((7, top + 6), _sh(skin, 0.78)); px((8, top + 6), _sh(skin, 0.7))
    for y in range(top + 1, top + 6):
        for x in range(6, 11):
            if y == top + 5 and x in (6, 10):
                continue
            px((x, y), _sh(skin, 1.06 if x == 6 else (0.84 if x == 10 else 1.0)))
    eye = (28, 22, 20)
    px((7, top + 3), eye); px((9, top + 3), eye)
    px((8, top + 4), _sh(skin, 0.8))
    if cut == 'hood up':
        hc = cloak or _sh(col, 0.62)
        for x in range(5, 12):
            px((x, top), _sh(hc, 1.1 if x < 8 else 0.85))
        for y in range(top + 1, top + 7):
            px((5, y), _sh(hc, 1.1)); px((11, y), _sh(hc, 0.75))
        px((6, top + 1), hc); px((10, top + 1), _sh(hc, 0.8))
        px((6, top + 2), _sh(skin, 0.7)); px((10, top + 2), _sh(skin, 0.6))      # the hood's shadow on the brow
    elif hair:
        hl, hd = _sh(hair, 1.25), _sh(hair, 0.78)
        for x in range(6, 11):
            px((x, top), hl if x < 8 else hair)
            px((x, top + 1), hair if x < 9 else hd)
        px((5, top + 1), hair); px((11, top + 1), hd)
        px((6, top + 2), hair); px((10, top + 2), hd)
        if cut == 'long':
            for y in range(top + 2, top + 9):
                px((5, y), hl if y % 2 else hair); px((11, y), hd)
        elif cut == 'tied back':
            px((11, top + 2), hd); px((12, top + 3), hair); px((12, top + 4), hd); px((11, top + 5), hd)
    # in hand: held at the right hand, so it moves with the swing
    wood, steel, lit = (128, 96, 62), (206, 210, 218), (244, 246, 250)
    hx = sx + sw + 1
    if hand == 'staff':
        for y in range(top, 22):
            px((hx, y), wood if y % 4 else _sh(wood, 0.75))
        px((hx, top), (240, 200, 96)); px((hx - 1, top), (200, 150, 60)); px((hx + 1, top), (200, 150, 60))
    elif hand == 'spear':
        for y in range(top + 1, 22):
            px((hx, y), wood)
        px((hx, top), lit); px((hx, top + 1), steel); px((hx, top + 2), steel)
    elif hand in ('sword', 'shield and sword', 'dagger'):
        n = 3 if hand == 'dagger' else 8
        for i in range(1, n + 1):
            px((hx, rh - i), lit if i == n else steel)
        px((hx - 1, rh), wood); px((hx, rh), (214, 180, 90)); px((hx + 1, rh), (214, 180, 90))
        if hand == 'shield and sword':                        # a round-topped shield on the left arm, in her colour
            x0 = sx - 4
            for y in range(top + 8, top + 14):
                for x in range(x0, x0 + 4):
                    if y == top + 13 and x in (x0, x0 + 3):
                        continue
                    px((x, y), _sh(col, 1.2 if x == x0 else (0.7 if x == x0 + 3 else 0.95)))
            px((x0 + 1, top + 10), (236, 204, 110)); px((x0 + 2, top + 10), (236, 204, 110))
    elif hand == 'mace':
        for i in range(1, 6):
            px((hx, rh - i), wood)
        for x in (hx - 1, hx, hx + 1):
            px((x, rh - 6), steel); px((x, rh - 7), lit if x == hx - 1 else steel)
        px((hx, rh - 8), steel)
    elif hand == 'axe':
        for i in range(0, 8):
            px((hx, rh - i), wood)
        for y in (rh - 7, rh - 6, rh - 5):
            px((hx + 1, y), steel)
        px((hx + 2, rh - 7), lit); px((hx + 2, rh - 6), steel); px((hx + 2, rh - 5), steel); px((hx + 2, rh - 4), steel)
    elif hand == 'bow':
        for i, dx in enumerate((0, 1, 2, 2, 2, 2, 2, 1, 0)):
            px((hx - 1 + dx, rh - 5 + i), wood)
        for i in range(9):
            px((hx - 1, rh - 5 + i), (226, 226, 226))
    # the rim: every empty pixel beside the figure goes dark, so it stands off a painted map
    solid = [[s.get_at((x, y))[3] > 200 for x in range(T)] for y in range(FH)]
    for y in range(FH - 2):
        for x in range(T):
            if not solid[y][x] and any(0 <= x + dx < T and 0 <= y + dy < FH and solid[y + dy][x + dx]
                                        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                px((x, y), (18, 14, 16, 210))
    return s


NPC_LOOKS = {'oswin': dict(Build='slim', Skin='fair', Hair='white', HairCut='long', Armor='robe', Color='brown', Cloak='none', Weapon='staff'),
             'bellamy': dict(Build='sturdy', Skin='tan', Hair='grey', HairCut='tied back', Armor='clothes', Color='purple', Cloak='black', Weapon='none'),
             'gwilym': dict(Build='slim', Skin='tan', Hair='brown', HairCut='short', Armor='clothes', Color='cream', Cloak='none', Weapon='none'),
             'ninth': dict(Build='small', Skin='fair', Hair='red', HairCut='short', Armor='clothes', Color='gold', Cloak='none', Weapon='none'),
             'fence': dict(Build='slim', Skin='grey', Hair='grey', HairCut='short', Armor='clothes', Color='grey', Cloak='none', Weapon='none'),
             'captain': dict(Build='sturdy', Skin='tan', Hair='grey', HairCut='short', Armor='clothes', Color='blue', Cloak='blue', Weapon='none'),    # Dexter NL-123: Brassey
             'king': dict(Build='slim', Skin='fair', Hair='grey', HairCut='short', Armor='robe', Color='black', Cloak='gold', Weapon='none'),       # a clerk who was told he would be a king, and kept the coat
             'ysmay': dict(Build='slim', Skin='fair', Hair='grey', HairCut='short', Armor='clothes', Color='blue', Cloak='grey', Weapon='none'),   # ch06: about fifty, grey hair cut short
             'ysmay@ch09': dict(Build='slim', Skin='fair', Hair='brown', HairCut='short', Armor='clothes', Color='blue', Cloak='grey', Weapon='none'),   # NL-132: thirty years younger in the old capital
             'ysmay@ch10': dict(Build='slim', Skin='fair', Hair='brown', HairCut='short', Armor='clothes', Color='blue', Cloak='grey', Weapon='none'),
             'ysmay@in05': dict(Build='slim', Skin='fair', Hair='brown', HairCut='short', Armor='clothes', Color='blue', Cloak='none', Weapon='none'),    # 0.15.9: "the youngest of them", three hundred years ago
             'ysmay@ch11': dict(Build='slim', Skin='fair', Hair='brown', HairCut='short', Armor='clothes', Color='blue', Cloak='grey', Weapon='none'),   # 0.15.6: and young she stays, to the end (chapter 12: "a girl of nineteen")
             'ysmay@ch12': dict(Build='slim', Skin='fair', Hair='brown', HairCut='short', Armor='clothes', Color='blue', Cloak='grey', Weapon='none'),
             'ysmay@ch13': dict(Build='slim', Skin='fair', Hair='brown', HairCut='short', Armor='clothes', Color='blue', Cloak='grey', Weapon='none'),
             # Dexter NL-126: the nine who were still the plain grey stand-in, each from their own Look line in the talk data
             'brassey': dict(Build='sturdy', Skin='tan', Hair='grey', HairCut='short', Armor='clothes', Color='blue', Cloak='blue', Weapon='none'),
             'toll-man': dict(Build='slim', Skin='tan', Hair='white', HairCut='short', Armor='clothes', Color='brown', Cloak='none', Weapon='none'),
             'gate-clerk': dict(Build='slim', Skin='fair', Hair='brown', HairCut='short', Armor='clothes', Color='cream', Cloak='none', Weapon='none'),
             'councillor': dict(Build='sturdy', Skin='fair', Hair='grey', HairCut='short', Armor='robe', Color='purple', Cloak='none', Weapon='none'),
             'ferrand': dict(Build='sturdy', Skin='fair', Hair='fair', HairCut='short', Armor='robe', Color='gold', Cloak='red', Weapon='none'),
             'eluned': dict(Build='small', Skin='fair', Hair='grey', HairCut='tied back', Armor='robe', Color='grey', Cloak='none', Weapon='none'),
             'old-man': dict(Build='slim', Skin='tan', Hair='white', HairCut='short', Armor='clothes', Color='brown', Cloak='none', Weapon='staff'),
             'aldwin': dict(Build='slim', Skin='tan', Hair='white', HairCut='short', Armor='clothes', Color='brown', Cloak='none', Weapon='staff'),
             'amory@in07': dict(Build='sturdy', Skin='tan', Hair='brown', HairCut='short', Armor='leather', Color='grey', Cloak='brown', Weapon='sword'),   # 0.15.9: alive, "a young officer with an old sword"
             'amory': dict(Build='sturdy', Skin='grey', Hair='grey', HairCut='short', Armor='leather', Color='grey', Cloak='brown', Weapon='sword'),
             # Dexter NL-129: the interludes' tellers (each from their own opening lines)
             'leofric': dict(Build='sturdy', Skin='tan', Hair='brown', HairCut='short', Armor='clothes', Color='cream', Cloak='none', Weapon='none'),     # the king's Chandler, in the river
             'viggo': dict(Build='sturdy', Skin='tan', Hair='black', HairCut='short', Armor='leather', Color='red', Cloak='brown', Weapon='sword'),       # an hour late his whole life
             'judith': dict(Build='slim', Skin='fair', Hair='black', HairCut='tied back', Armor='robe', Color='black', Cloak='none', Weapon='none'),     # a Receiver, alone in the corn exchange
             'ebba': dict(Build='small', Skin='fair', Hair='fair', HairCut='hood up', Armor='robe', Color='grey', Cloak='grey', Weapon='none'),        # Eluned's newest, the grey cloak
             'cuthbert': dict(Build='slim', Skin='tan', Hair='grey', HairCut='short', Armor='clothes', Color='brown', Cloak='brown', Weapon='none'),     # walked all night to Coldbrook
             # Dexter NL-136: Viggo's company, so they stand in a fight as themselves (in03's line on each)
             'bertil': dict(Build='small', Skin='olive', Hair='brown', HairCut='hood up', Armor='leather', Color='grey', Cloak='black', Weapon='dagger'),   # halfling rogue
             'mina': dict(Build='small', Skin='tan', Hair='red', HairCut='tied back', Armor='mail', Color='cream', Cloak='none', Weapon='mace'),          # dwarf cleric
             # 0.15.7: the five who still had the plain grey stand-in, from their own words in the story (Duet; Dexter may change them)
             'constance': dict(Build='slim', Skin='fair', Hair='grey', HairCut='tied back', Armor='robe', Color='grey', Cloak='grey', Weapon='none'),
             'abernathy': dict(Build='sturdy', Skin='tan', Hair='brown', HairCut='tied back', Armor='clothes', Color='brown', Cloak='none', Weapon='none'),
             'iverson': dict(Build='slim', Skin='fair', Hair='black', HairCut='tied back', Armor='robe', Color='grey', Cloak='none', Weapon='none'),
             'candle-seller': dict(Build='slim', Skin='tan', Hair='white', HairCut='short', Armor='clothes', Color='grey', Cloak='brown', Weapon='none'),
             'amabel': dict(Build='slim', Skin='fair', Hair='brown', HairCut='tied back', Armor='robe', Color='cream', Cloak='none', Weapon='none'),
             'florian': dict(Build='slim', Skin='fair', Hair='fair', HairCut='long', Armor='clothes', Color='purple', Cloak='green', Weapon='none')}       # a bard who writes it all down
def teller(w):
    """Dexter NL-128/130: the one person an interlude is told by, from its map's Player ({'Look', 'Name'?, 'Then'?}); None for a
    chapter. 'Then' hands the telling on: [{'If': 'scene:in05:s04', 'Look': 'aldwin'}] (interlude 5: Ysmay, then Aldwin)."""
    p = (getattr(w, 'data', None) or {}).get('Player')
    if not p:
        return None
    p = dict(p)
    for t in p.get('Then', []):
        if hasattr(w, 'cond') and w.cond(t.get('If')):
            p['Look'], p['Name'] = t['Look'], t.get('Name')
    return p


PLAIN = dict(Build='slim', Skin='tan', Hair='brown', HairCut='short', Armor='clothes', Color='grey', Cloak='none', Weapon='none')
CLERK = dict(Build='slim', Skin='fair', Hair='black', HairCut='short', Armor='robe', Color='black', Cloak='none', Weapon='staff')   # Dexter NL-77 (Shakespeare 12:03): the Receivers' clerks are LIVING: black robes, a pole, a candle; not the owed dead's pale


def hero_look(h):
    look = h.get('Look') or looks.default_look(h['Name'], h['Class'], h['Species'])
    fig = looks.figure_of(h)
    if fig != 'drawn':                                             # 0.15.10: the small one on the map wears what the painted one wears
        look = dict(looks.READY_LOOKS[fig.title()], **{k: look[k] for k in looks.PAINTED_LAYERS[fig] if look.get(k) and (k != 'Cloak' or look[k] != 'none')})
        look['Build'] = 'small' if h['Species'] in looks.SMALL_FOLK else ('slim' if look['Build'] == 'small' else look['Build'])
    return look


_PORTRAITS = {}


def portrait(name, size):
    """A picture from the portraits folder, cropped square from the top and scaled. None if it cannot be read."""
    k = (name, size)
    if k not in _PORTRAITS:
        img = None
        path = looks.portrait_path(name)
        if path:
            try:
                raw = pygame.image.load(path).convert_alpha()
                side = min(raw.get_width(), raw.get_height())
                crop = raw.subsurface(((raw.get_width() - side) // 2, 0, side, side))
                img = pygame.transform.smoothscale(crop, (size, size))
            except Exception:
                img = None
        _PORTRAITS[k] = img
    return _PORTRAITS[k]


def face(h, size):
    """The hero's picture if they have one, else their own token on a plain card."""
    img = portrait(h.get('Portrait', ''), size)
    if img is None:                                              # 0.15.7 (Dexter): whoever has a painted standee has its head and shoulders
        img = stand.bust(stand.of_hero(h), size)
    if img is None:
        img = pygame.Surface((size, size), pygame.SRCALPHA)
        img.fill((40, 36, 46))
        fig = figure(hero_look(h))
        k = max(1, (size + 6) // T)                              # and the drawn one the same: head and shoulders, not a small whole figure
        top = pygame.Surface((T, FH), pygame.SRCALPHA)
        top.blit(fig, (0, -pygame.mask.from_surface(fig, 90).get_bounding_rects()[0].top))      # the small folk's heads as high as anybody's
        img.blit(pygame.transform.scale(top, (T * k, FH * k)), ((size - T * k) // 2, max(2, size - 14 * k)))
    return img


LOOKS = {'oswin': dict(tunic=(90, 80, 70), hair=(220, 220, 214), beard=True, staff=True),
         'bellamy': dict(tunic=(110, 70, 80), hair=(150, 150, 150), cloak=(70, 50, 60)),
         'gwilym': dict(tunic=(150, 140, 110), hair=(90, 70, 50)),
         'ninth': dict(tunic=(180, 160, 90), hair=(170, 110, 60)),
         'fence': dict(tunic=(70, 80, 90), hair=(80, 80, 80), pale=True)}
HEROES = [dict(tunic=(160, 60, 50), hair=(90, 60, 40)), dict(tunic=(220, 214, 190), hair=(200, 170, 110)),
          dict(tunic=(60, 100, 70), hair=(40, 30, 24)), dict(tunic=(70, 70, 150), hair=(140, 140, 150))]


STAND = 104                                                   # GEM-721: how tall a grown figure stands on the fight board, base and all
SWING = 14                                                    # frames a swing takes on the fight board


def swing_frame(p, a, b, cs, hit):
    """One moment of a swing (Dexter 12-07, the attack frames). p: 0..1 through it. a, b: the board squares of the one
    who swings and the one swung at. cs: a square in pixels. Pure: returns what to draw, in pixels from each one's own
    square. 'Lunge': how far the attacker leans toward the target. 'Slash': a line across the target (next to: a blade),
    or 'Bolt': a point in flight (further off: an arrow or a bolt), 'Flash': 0..1 white on the target when it lands,
    'Shake': the target's sideways jolt, 'Whiff': True while a miss goes wide."""
    p = max(0.0, min(1.0, p))
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = max(1.0, (dx * dx + dy * dy) ** 0.5)
    ux, uy = dx / n, dy / n
    near = max(abs(dx), abs(dy)) <= 1
    lean = math.sin(math.pi * min(1.0, p / 0.7)) * cs * (0.30 if near else 0.10)
    out = {'Lunge': (int(ux * lean), int(uy * lean)), 'Slash': None, 'Bolt': None, 'Flash': 0.0, 'Shake': 0, 'Whiff': False}
    land = 0.45 if near else 0.6
    if near and 0.3 <= p <= 0.7:
        q = (p - 0.3) / 0.4                                   # the blade crosses the target's square corner to corner
        h = cs * 0.34
        out['Slash'] = ((int(-h + 2 * h * max(0.0, q - 0.5)), int(-h + 2 * h * max(0.0, q - 0.5))), (int(-h + 2 * h * q), int(-h + 2 * h * q)))
    if not near and p <= land:
        q = p / land
        out['Bolt'] = (int(dx * cs * q), int(dy * cs * q))    # from the attacker's square
    if p >= land:
        q = (p - land) / (1.0 - land)
        if hit:
            out['Flash'] = max(0.0, 1.0 - q * 1.6)
            out['Shake'] = int(round(4 * math.sin(q * math.pi * 4) * (1.0 - q)))
        else:
            out['Whiff'] = q < 0.7
    return out


NUMBERED = re.compile(r'\b[Aa]n? ((?:door guard|livery dead|soldier of the Host) \d+)\b')
SWUNG = re.compile(r'^\[ROLL\] (.+?), .+? at (.+?): .*\. (HIT|MISS)\.$')
DARTED = re.compile(r'^\[ROLL\] (.+?), .+?, dart \d at (.+?): .*(not miss)\.$')      # 0.16.0: a dart of Magic Missile


_CANDLES = {}


def with_candle(img):
    """The same figure with a candle in its hand (one picture for each, so that its standee is made once)."""
    if id(img) not in _CANDLES:
        c = img.copy()
        x, y = c.get_width() - 4, c.get_height() // 2
        pygame.draw.rect(c, (230, 222, 200), (x, y, 2, 5))
        pygame.draw.rect(c, (255, 200, 110), (x, y - 2, 2, 2))
        _CANDLES[id(img)] = c, img
    return _CANDLES[id(img)][0]


class View(object):
    def __init__(self, screen, w):
        self.screen, self.w = screen, w
        self.tiles = {}
        self._shadows = ShadowCache()                               # ART-09
        self.font = letters.font(26)
        self.small = letters.font(21)
        self.fine = letters.font(19)
        self.big = letters.font(30)
        self.msgs = []
        self.typed = ''
        self.journal_open = False
        self.life_open = None                # NL 0.5.0: which hero's life so far is open (index), or None
        self.t = 0
        self.fx = []                                         # swings in flight on the fight board (Dexter 12-07)
        self.powers_told = set()                             # 0.16.0: whose class ability has been explained
        self.swung = 0
        self.setup = None                 # NL 0.3.0: the start screens (looks.new_setup()) until the company sets out
        self.ask_die = None               # {'I': reply, 'Check': {...}} while the player types their own d20
        self.voices = None
        self.voice_job = None
        self.route = []                   # click to move (NetRunner): the steps still to walk, one every WALK_EVERY frames
        self.route_to = None              # the tile clicked (marked on the map), and who to talk to on arrival
        self.route_talk = None
        self.route_wait = 0
        self.reply_rects = []             # [(pygame.Rect, reply index)] of the scene on screen, for the mouse
        self.fight_geom = None            # (ox, oy, cs) of the fight board on screen, for the mouse
        self.fight_buttons = []           # [(pygame.Rect, 'attack' | 'light' | 'end')] under the board
        self.price_rects = []             # [(pygame.Rect, choice index)] of the lamp's price
        self.shelf = None                 # GEM-521: the saves on this PC (saves.Shelf), set by main(); None in the browser and in tests
        self.kept = []                    # [(company, name, when)] for "Carry on" on the first screen, newest first
        self.kept_at = 0                  # which row the first screen is on; the last row is a new company
        self.auto_seen = None             # the moment the game last kept by itself
        self.auto_said = ''               # a failed autosave is said once, not at every scene
        self.leaving = False              # the question before the window closes
        self.leave_rects = []             # [(pygame.Rect, True leave | False stay)]
        self.making = self.made = ''      # 0.18.3: the file of the company being made; and of the one that has just set out
        self.making_was = None
        self.setup_note = ''              # one line on the first screen: a save that would not open
        self.window = None                # GEM-523: the window our canvas is laid on (view/window.py), set by main(); None in the browser and in tests
        self.scene_at = None              # (what is on screen, page, how many): a scene too long for its box turns its pages
        self.page_at = None               # the open journal's or life's page; None: the newest
        self.page_n = 1
        self.page_rects = []              # [(pygame.Rect, 'back' | 'on' | 'close' | a hero's index)] on those pages, for the mouse
        self.end_rects = []               # the same on the last page of the game
        self.news_back = 0                # how many rows of the panel's news the player has turned back

    # ---------------------------------------------------------------- saves (GEM-521)
    def page_open(self):
        return self.journal_open or self.life_open is not None or self.grow is not None

    # ---------------------------------------------------------------- 0.18.0: what a hero is asked as they rise (ninthlamp/growth.py)
    grow, grow_rects, grow_one = None, (), None                  # the open page, its rows on screen, and whose it is when only one was asked for

    def grow_open(self, name=None):
        """The next page that waits, of everybody or of one. Says so when there is none."""
        w = self.w
        w.grow_now = False
        self.grow, self.grow_one = w.growth_page(name), name
        if self.grow is None and name is None:
            self.say(['Nobody has anything to choose just now. It comes at levels 4, 8 and 12, and with a night\'s sleep.'])
        elif self.grow is not None:
            self.journal_open, self.life_open = False, None

    def grow_take(self):
        p = self.grow
        if not p.ready():
            p.note = p.left() + ' Or Esc, and it waits.'
            return
        self.say(self.w.grow(p))
        self.grow = self.w.growth_page(self.grow_one)

    def grow_later(self):
        n = [h['Name'] for h, _ in self.w.waiting()]
        self.grow = None
        self.say(['It waits. G opens it again, for %s, and the next night\'s sleep asks.' % (n[0] if len(n) == 1 else ', '.join(n[:-1]) + ' and ' + n[-1])])

    def draw_growth(self, p, r, h, rects, later):
        """One page of growth.py: its rows, what the one you are on would do, and two buttons. h: whose face stands beside the question."""
        scr = self.screen
        self.panel(r)
        scr.blit(face(h, 64), (r.x + 16, r.y + 12))
        pygame.draw.rect(scr, GOLD, (r.x + 16, r.y + 12, 64, 64), 2)
        scr.blit(self.big.render(p.title(), True, GOLD), (r.x + 96, r.y + 16))
        for i, ll in enumerate(self.wrap(p.lead(), self.small, r.w - 120)[:2]):
            scr.blit(self.small.render(ll, True, INK), (r.x + 96, r.y + 44 + 18 * i))
        box = pygame.Rect(r.x + 12, r.bottom - 158, r.w - 24, 112)
        ry = r.y + 92
        step = min(34, (box.y - 8 - ry - 8) // len(p.rows))
        for i, (kind, k) in enumerate(p.rows):
            if i and kind != p.rows[i - 1][0]:                      # points, and then the feats: a little apart
                ry += 8
            on, no, n = i == p.at, p.why_not(i), p.on(i)
            row = pygame.Rect(r.x + 12, ry, r.w - 24, step - 2)
            cy = row.centery
            if on:
                pygame.draw.rect(scr, (54, 42, 26), row, border_radius=4)
            away = kind == 'point' and p.pick and p.key != 'back'      # a feat, and no points
            col = DIM if no or away else GOLD if on else INK
            if kind == 'point':
                for j in range(2):
                    c = (r.x + 28 + 15 * j, cy)
                    pygame.draw.circle(scr, GOLD if j < n and not away else (120, 112, 96), c, 6, 0 if j < n and not away else 1)
            elif kind == 'one':
                pygame.draw.circle(scr, GOLD if n else (120, 112, 96), (r.x + 35, cy), 8, 1)
                if n:
                    pygame.draw.circle(scr, GOLD, (r.x + 35, cy), 4)
            else:
                b = pygame.Rect(r.x + 27, cy - 8, 16, 16)
                pygame.draw.rect(scr, GOLD if n else (120, 112, 96), b, 0 if n else 1, border_radius=3)
                if n:
                    pygame.draw.lines(scr, (20, 18, 14), False, [(b.x + 3, cy), (b.x + 7, cy + 4), (b.x + 13, cy - 4)], 2)
            img = self.font.render(p.name(i), True, col)
            scr.blit(img, (r.x + 60, cy - img.get_height() // 2))
            img = self.small.render(p.right(i) if not no else no, True, col)
            scr.blit(img, (r.x + 230, cy - img.get_height() // 2))
            for j in range(min(looks.skills.asked().get(k, 0), 12)):      # a mark for each time the road asks
                pygame.draw.circle(scr, (196, 158, 84), (row.right - 16 - j * 11, cy), 3)
            rects.append((row, ('grow', i)))
            ry += step
        pygame.draw.rect(scr, (32, 27, 38), box, border_radius=6)
        pygame.draw.rect(scr, (120, 104, 70), box, 1, border_radius=6)
        scr.blit(self.font.render(p.name(p.at), True, GOLD), (box.x + 12, box.y + 9))
        yy = box.y + 34
        for ll in sum((self.wrap(t, self.small, box.w - 26) for t in p.says(p.at) + [getattr(p, 'note', '')] * bool(getattr(p, 'note', ''))), [])[:4]:
            scr.blit(self.small.render(ll, True, (240, 170, 120) if ll and ll in getattr(p, 'note', '') else INK), (box.x + 12, yy))
            yy += 18
        x = r.x + 12
        for words, what, ok in (('Take it', ('key', pygame.K_RETURN), p.ready()), (later, ('later', 0), True)):
            img = self.font.render(words, True, GOLD if ok else DIM)
            b = pygame.Rect(x, r.bottom - 38, img.get_width() + 28, 30)
            if ok and b.collidepoint(self.mouse()):
                pygame.draw.rect(scr, (70, 52, 26), b, border_radius=6)
            pygame.draw.rect(scr, GOLD if ok else (90, 84, 74), b, 1, border_radius=6)
            scr.blit(img, (b.x + 14, b.centery - img.get_height() // 2))
            rects.append((b, what))
            x = b.right + 14

    def look_for_saves(self):
        """The companies kept on this PC, for the first screen."""
        if self.shelf is None:
            return
        try:
            self.kept = self.shelf.on_the_shelf()
        except (saves.SaveRefused, OSError):
            self.kept = []
        self.kept_at = 0
        self._parties = {}

    def kept_party(self):
        """The four of the company the first page points at (0.15.10: your own people stand under its name), or none."""
        if self.shelf is None or self.kept_at >= len(self.kept):
            return []
        c = self.kept[self.kept_at][0]
        got = self.__dict__.setdefault('_parties', {})
        if c not in got:
            try:
                got[c] = looks.build_party(self.shelf.making(c)) if c.startswith(self.shelf.MAKING) else self.shelf.carry_on(c)[0].party
            except Exception:                                      # it says so when it is opened
                got[c] = []
        return got[c]

    def table_edge(self, party, foot, tall):
        """Four figures side by side on the first page."""
        for i, h in enumerate(party):
            own = stand.of_hero(h)
            p = stand.piece(own, figure(hero_look(h)), tall, None, stand.SMALL.get(h['Species'], 1.0) if own else 1.0)
            self.screen.blit(p[0], (138 + i * 212 - p[1], foot - p[2]))

    def take(self, nw, dice=None, lines=()):
        """A world read from a save becomes the running game, once it has drawn a frame. If it cannot, nothing changes."""
        old, style, was = dict(self.__dict__), rules.STYLE, rng.state()
        flip, pygame.display.flip = pygame.display.flip, lambda: None
        try:
            self.w, self.setup, self.journal_open, self.life_open, self.ask_die, self.typed, self.leaving = nw, None, False, None, None, '', False
            self.making, self.making_was, self.made = '', None, ''      # a half made company stays in its file
            self.stop_walk()
            self.fx = []                                     # a blow in flight belongs to the fight left behind
            rules.STYLE = nw.style
            if dice:
                rng.init(dice['Seed'], dice['Draws'])
            self.draw()
        except Exception as e:
            self.__dict__.clear()
            self.__dict__.update(old)
            rules.STYLE = style
            rng.init(was['Seed'], was['Draws'])
            raise saves.SaveRefused('That save could not be read: it cannot be shown (%s).' % e.__class__.__name__)
        finally:
            pygame.display.flip = flip
        self.auto_seen = self.moment()
        self.msgs = []
        self.say(list(lines) + (nw.end_lines() if nw.over else []))

    def carry_on(self, i):
        """The first screen: open the i-th company."""
        try:
            if self.kept[i][0].startswith(self.shelf.MAKING):         # 0.18.3: not a company yet
                self.setup, self.making, self.making_was, self.setup_note = self.shelf.making(self.kept[i][0]), self.kept[i][0], None, ''
                return
            nw, dice, info = self.shelf.carry_on(self.kept[i][0])
            self.take(nw, dice, ([info.why] if info.why else []) + ['Carried on. %s.' % saves.name_of(nw)])
        except saves.SaveRefused as no:
            self.setup_note = str(no)

    def moment(self):
        """What counts as somewhere new to keep: another chapter, another place, a scene opened or answered, a chapter's end."""
        w = self.w
        return (id(w), w.chapter, w.map_id, w.over, (w.scene or {}).get('Id'), (w.scene or {}).get('Stage'), bool((w.scene or {}).get('Oil')))

    def autosave(self, now=False):
        """Once a frame (main): the game keeps itself whenever a scene opens or is answered, and on the way out (now)."""
        if self.shelf is not None and self.setup:
            return self.keep_making()
        if self.shelf is None or not saves.can_keep(self.w):
            return
        m = self.moment()
        if m == self.auto_seen and not now:
            return
        self.auto_seen = m
        try:
            self.shelf.autokeep(self.w)
            self.auto_said = ''
            if self.made:                                            # they are kept as a company from now on
                self.shelf.made(self.made)
                self.made = ''
        except saves.SaveRefused as no:
            if str(no) != self.auto_said:
                self.auto_said = str(no)
                self.say([str(no)])

    def keep_making(self):
        """0.18.3: the pages of making a company keep themselves too, from the first thing that is yours. The four as they came are not worth a file."""
        st = self.setup
        if st['Step'] != 'seats':
            return
        is_now = repr((st['Seats'], st['Seat'], st['Style'], st['Dice']))
        if is_now == self.making_was or not (self.making or st['Seats'] != looks.new_setup()['Seats']):
            return
        self.making_was = is_now
        try:
            self.making = self.shelf.keep_making(st, self.making)
        except saves.SaveRefused as no:
            self.setup_note = str(no)

    def new_making(self):
        """A new company from the first screen, though one is half made: that one keeps its file, and this one starts from the four as they come."""
        if self.making:
            self.setup, self.making, self.making_was = looks.new_setup(), '', None
        self.setup['Step'] = 'style'

    def say(self, lines):
        for l in lines:
            told = NUMBERED.sub(lambda m: m.group(1)[:1].upper() + m.group(1)[1:] if m.group(0)[0] == 'A' or not m.start() else m.group(1), l) if l else l       # 0.18.4: "a door guard 4" is door guard 4
            if l and (len(lines) > 1 or not self.msgs or told != self.msgs[-1]):      # 0.17.0: one line, said again at once, is said once
                self.msgs.append(told)
                m = SWUNG.match(l) or DARTED.match(l)          # a blow is read from its roll line (dice shown)
                f = getattr(self.w, 'fight', None)
                if m and f and m.group(1) in f.b.tokens and m.group(2) in f.b.tokens:
                    self.swing(m.group(1), m.group(2), m.group(3) != 'MISS')
        self.msgs = self.msgs[-60:]
        if any(lines):
            self.news_back = 0
        told = stand.dice_in(lines)
        if told:                                                 # GEM-721: the dice of this turn lie beside the board, or by the scene's name
            self.dice, self.dice_at = told[-5:], self.t
        elif any(lines):
            self.dice_old = True

    dice, dice_at, dice_old = (), 0, False                       # the d20s last told, and when

    def who_rolled(self, said, names=()):
        """0.18.4 (by count): whose die it is. "Galen shoves a door guard 3 back toward the door (Athletics)" is Galen's."""
        low = said.lower()
        got = max((n for n in list(names) + [p['Name'] for p in self.w.party] if low == n.lower() or low.startswith(n.lower() + ' ')), key=len, default=None)
        return said[:len(got)] if got else said

    def short_name(self, name, wide):
        """A name that has to go in a narrow place: the article goes first, then words from the middle. Its number stays: it is how you tell them apart."""
        fits = lambda t: self.small.size(t)[0] <= wide
        name = name[:1].upper() + name[1:]
        if fits(name):
            return name
        w = name.split(' ')
        if w[0] in ('A', 'An', 'The'):
            w = [w[1][:1].upper() + w[1][1:]] + w[2:]
        n = [w.pop()] if w[-1].isdigit() else []
        while len(w) > 1 and not fits(' '.join(w + n)):
            w.pop()
            while len(w) > 1 and w[-1] in ('of', 'the', 'in', 'with', 'who', 'a', 'and'):
                w.pop()
        return self.short(' '.join(w + n), wide)

    def draw_dice(self, cx, y, size, many=5, words=True):
        """GEM-721: the last d20s told, one under another: they turn a moment, then lie still. A foe's is cold."""
        sides = {k: t['Side'] for k, t in self.w.fight.b.tokens.items()} if self.w.fight else {}
        lower = {k.lower(): s for k, s in sides.items()}
        for i, d in enumerate(self.dice[-many:]):
            age = self.t - self.dice_at - i * 5
            if age < 0:
                break
            who = self.who_rolled(d['Who'], lower)
            foe = lower.get(who.lower()) == 'foe'
            still = age >= 14
            n = d['N'] if still else 1 + (_seed('die', i, age // 2, self.dice_at) % 20)
            stand.die(self.screen, cx, y + size, size, n, self.big, cold=foe, turn=0 if still else age * 23)
            if words:
                for j, (l, c) in enumerate(((self.short_name(who, 138), DIM), (d['End'] if still else '', INK if d['End'] == 'initiative' else GOLD if not foe else (170, 190, 220)))):
                    if l:
                        img = self.small.render(l, True, c)
                        self.screen.blit(img, (cx - img.get_width() // 2, y + size * 2 + 3 + j * 17))
            y += size * 2 + (44 if words else 6)

    def short(self, text, wide):
        """The words, cut to fit with three dots."""
        if self.small.size(text)[0] <= wide:
            return text
        while text and self.small.size(text + '...')[0] > wide:
            text = text[:-1]
        return text.rstrip() + '...'

    def mouse(self):
        """Where the mouse is, in the game's own measure; off the window it is nowhere."""
        if not pygame.mouse.get_focused():
            return -1, -1
        at = pygame.mouse.get_pos()
        return self.window.to_game(at) if self.window else at

    def show(self):
        if self.window:
            self.window.show()
        else:
            pygame.display.flip()

    def room_picture(self, name):
        """A map's Picture from data/story, scaled to the screen's zoom. None if the map has none or it cannot be read."""
        if not name:
            return None
        if not hasattr(self, '_rooms'):
            self._rooms = {}
        if name not in self._rooms:
            try:
                raw = pygame.image.load(os.path.join(HERE, '..', 'data', 'story', name)).convert()
                self._rooms[name] = pygame.transform.scale(raw, (raw.get_width() * Z, raw.get_height() * Z))
            except Exception:
                self._rooms[name] = None
        return self._rooms[name]

    def room_glow(self, name):
        """Dexter NL-149: a lit window keeps its light in the dark. The picture's own lamp-warm pixels (candles in windows, the mill's
        window), on a clear surface at the screen's zoom, laid back over the picture after the dark squares are shaded."""
        if not name:
            return None
        if not hasattr(self, '_glows'):
            self._glows = {}
        if name not in self._glows:
            self._glows[name] = None
            try:
                raw = pygame.image.load(os.path.join(HERE, '..', 'data', 'story', name)).convert()
                g = pygame.Surface(raw.get_size(), pygame.SRCALPHA)
                n = 0
                W_, H_ = raw.get_size()
                warm = set()
                for y in range(H_):
                    for x in range(W_):
                        r, gg, b, _ = raw.get_at((x, y))
                        if r >= 190 and 110 <= gg <= 245 and b <= 150 and r - b >= 90:
                            warm.add((x, y))
                for (x, y) in warm:                                    # a lone warm pixel is a door latch, not a light: keep only groups
                    if any((x + dx, y + dy) in warm for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                        r, gg, b, _ = raw.get_at((x, y))
                        g.set_at((x, y), (r, gg, b, 255)); n += 1
                if n:
                    self._glows[name] = pygame.transform.scale(g, (raw.get_width() * Z, raw.get_height() * Z))
            except Exception:
                self._glows[name] = None
        return self._glows[name]

    def board_picture(self, name):
        """A painted fight board from data/story at its own size (7 squares of 76). None if it cannot be read: then tiles."""
        self._board_name = name                                    # ART-02: the board's own painted lights are named beside it
        if not hasattr(self, '_boards'):
            self._boards = {}
        if name not in self._boards:
            try:
                self._boards[name] = pygame.image.load(os.path.join(HERE, '..', 'data', 'story', name)).convert()
            except Exception:
                self._boards[name] = None
        return self._boards[name]

    def glints(self, x0, y0, size, px, key, dim=False):
        """ART-08 (Dexter): water moves. Two short light streaks on a water square, drifting with the flow and coming and going
        (each lit about half the time, a few frames at a time). px is the picture's pixel size (3 on maps, 4 on boards)."""
        r = random.Random(_seed('glint', key))
        for n in range(2):
            ph = (self.t // 7 + r.randrange(12)) % 12
            if ph > 5:
                continue
            gx = x0 + (r.randrange(0, size // px - 3) + ph // 2) * px
            gy = y0 + r.randrange(1, size // px - 1) * px
            c = (156, 176, 202) if ph in (2, 3) else (100, 116, 146)
            if dim:
                c = tuple(v // 2 for v in c)                         # in the dark: only just there
            pygame.draw.rect(self.screen, c, (gx, gy, px * (2 if ph in (2, 3) else 1), px))

    def board_lights(self, name):
        """ART-02 (Dexter): the lights painted on a board, from '<board>-lights.json' beside it: [{X, Y, R (squares), Colour, Cold}].
        None named: no painted lights. Read once."""
        if not hasattr(self, '_blights'):
            self._blights = {}
        if name not in self._blights:
            try:
                with open(os.path.join(HERE, '..', 'data', 'story', name[:-4] + '-lights.json'), encoding='utf-8') as fh:
                    self._blights[name] = json.load(fh)
            except Exception:
                self._blights[name] = []
        return self._blights[name]

    def glow_disc(self, rpx, colour):
        """ART-02: a soft light, (1 - d/r)^2 falloff, as a surface to add (or, for a cold shade, to take away). Cached by size and colour."""
        if not hasattr(self, '_glows'):
            self._glows = {}
        key = (rpx, tuple(colour))
        if key not in self._glows:
            s = pygame.Surface((rpx * 2, rpx * 2))
            s.fill((0, 0, 0))
            for r in range(rpx, 0, -2):                            # rings from the rim in: each a shade brighter
                k = (1.0 - r / float(rpx)) ** 2
                pygame.draw.circle(s, tuple(int(c * k) for c in colour), (rpx, rpx), r)
            self._glows[key] = s
        return self._glows[key]

    def lay_light(self, ox, oy, cs, lights, area, solid=None):
        """ART-02: the remaster's modern layer, once, by the frame: each light adds a warm bloom that breathes a little; a cold one
        darkens and tints. The dark squares the rules keep are already shaded square by square; this never changes which are lit."""
        scr = self.screen
        clip = scr.get_clip()
        scr.set_clip(area)
        for n, L in enumerate(lights):
            breathe = 1.0 if L.get('Cold') else 0.9 + 0.06 * math.sin(self.t * 0.11 + n * 1.7) + 0.04 * math.sin(self.t * 0.37 + n)
            rpx = int(L.get('R', 2.2) * cs)
            col = [min(255, int(c * breathe)) for c in L.get('Colour', (110, 76, 30))]
            disc = self.glow_disc(rpx, col)
            at = (int(ox + L['X'] * cs + cs // 2 - rpx), int(oy + L['Y'] * cs + cs // 2 - rpx))
            if solid and not L.get('Cold'):                       # ART-09: walls throw shadows; the light stops at the stone
                disc = self._shadows.shade(disc, solid, L['X'] + 0.5, L['Y'] + 0.5, L.get('R', 2.2), cs)
                fr = L.get('R', 2.2) * FILL_REACH                   # and a wide faint fill, shadowed, so the room's walls cast
                fpx = int(fr * cs)
                fill = self._shadows.shade(self.glow_disc(fpx, [int(c * FILL_GAIN) for c in col]), solid, L['X'] + 0.5, L['Y'] + 0.5, fr, cs)
                scr.blit(fill, (int(ox + L['X'] * cs + cs // 2 - fpx), int(oy + L['Y'] * cs + cs // 2 - fpx)), special_flags=pygame.BLEND_RGB_ADD)
            scr.blit(disc, at, special_flags=pygame.BLEND_RGB_SUB if L.get('Cold') else pygame.BLEND_RGB_ADD)
        scr.set_clip(clip)

    def rim_lit(self, img, x, y, rims, solid):
        """ART-09: the strongest unshadowed light in reach gives the figure a rim on its lamp side. Cheap (a mask and a blit), so not cached."""
        best = None
        for (lx, ly, reach, col) in rims:
            d = math.hypot(x + 0.5 - lx, y + 0.5 - ly)
            if d < 0.3 or d > reach or blocked(solid, lx, ly, x + 0.5, y + 0.5):
                continue
            s = (1.0 - d / reach) ** 1.5
            if best is None or s > best[0]:
                best = (s, lx - x - 0.5, ly - y - 0.5, col)
        if best is None:
            return img
        s, dx, dy, col = best
        return rim(img, (dx, dy), col, min(1.0, s * 1.6), max(1, img.get_height() // FH))

    def swing(self, who, at, hit):
        """Queue a swing on the fight board; each starts when the one before it lands."""
        fx = [x for x in self.fx if x['T0'] + SWING > self.t]
        start = max([self.t] + [x['T0'] + SWING * 2 // 3 for x in fx])
        fx.append({'Who': who, 'At': at, 'Hit': bool(hit), 'T0': start})
        self.fx = fx
        self.swung += 1

    def strike(self, target=None):
        """The hero's attack, by key, button or a click on a foe: the fight's own order, and the swing with it. With the
        dice hidden there is no roll line to read, so the swing is queued here from the target's hit points."""
        w, f = self.w, self.w.fight
        who = f.current() if f and f.hero_turn() else None
        ts = f.targets() if (who and not f.acted) else []
        aim = (target if target in ts else f.aim(ts)) if ts else None
        hp0, n0 = (f.tok(aim)['Hp'] if aim else 0), self.swung

        def after(said):
            self.say(said)
            self.just_up(who)
            if aim and self.swung == n0 and aim in f.b.tokens:
                self.swing(who, aim, f.tok(aim)['Hp'] < hp0)
        self.order('attack', *([target] if target else []), then=after)

    def order(self, what, *args, then=None):
        """An order in the fight. 0.15.11: a player who rolls the fights too is asked for each d20 of a hero's first (put_die goes on
        from there). Returns what the fight said, or True while a die is wanted."""
        w = self.w
        ck = w.fight_ask(what, args)
        if ck:
            self.ask_die, self.typed = {'Order': (what, args), 'Then': then or self.say, 'Check': ck, 'Got': [], 'Told': len(ck['Before'])}, ''
            self.say(ck['Before'])
            return True
        said = w.fight_do(what, *args)
        (then or self.say)(said)
        return said

    def up_to(self, foe=None):
        """Fight.walk_up, asked every frame: worked out again only when something on the board has moved."""
        f = self.w.fight
        now = (id(f), f.round, f.current(), f.moved, f.acted, tuple((k, t['X'], t['Y'], t['Down']) for k, t in f.b.tokens.items()))
        if getattr(self, 'ups', (None,))[0] != now:
            self.ups = (now, {})
        if foe not in self.ups[1]:
            self.ups[1][foe] = f.walk_up(foe)
        return self.ups[1][foe]

    def walk_and_strike(self, foe=None):
        """0.15.9 (hand-play): a click on a foe a few steps off (or A twice) walks the hero up and strikes, as a player at a table would say it."""
        w, f = self.w, self.w.fight
        go = f.walk_up(foe)
        if not go:
            return False
        who = f.current()
        for dx, dy in f.path(*go[1]):
            if self.order('step', dx, dy) and self.ask_die:
                return True
            if f.over or f.current() != who:
                return True
        self.hero_says(who, 'Order')
        self.strike(go[0] if go[0] in f.targets() else None)
        return True

    def pointed(self, among=None):
        """0.15.11 (hand-play): the foe under the mouse. A strikes that one if it is in reach: it used to be the weakest, whoever was framed in red."""
        f, sq = self.w.fight, self.fight_square(self.mouse())
        k = f.b.at(*sq) if f and sq else None
        return k if k and f.tok(k)['Side'] == 'foe' and not f.tok(k)['Down'] and (among is None or k in among) else None

    def attack_key(self, was=None):
        """A: strike whoever the red mark is over. With nobody in reach, A says whom she can walk up to, and A again does it."""
        f = self.w.fight
        who = f.current() if f and f.hero_turn() else None
        at = self.pointed()
        if who and not f.acted and not f.targets():
            go, me = (at and f.walk_up(at)) or f.walk_up(), f.tok(who)
            if go and getattr(self, 'asked_up', None) == (who, f.round, go):
                self.asked_up = None
                return self.walk_and_strike(go[0])
            if go:
                self.asked_up = (who, f.round, go)
                return self.say(['Nobody in reach of %s\'s %s. A again walks up to %s and strikes%s. Or click a foe.' % (
                    me['Name'], me['Attack'][0], f.tok(go[0])['Name'], '' if f.lit(*go[1]) else ', in the dark')])
        self.hero_says(was or who, 'Order')
        self.strike(at if who and at in f.targets() else None)

    # ------------------------------------------------------------------ 0.16.0: the one thing each class can do besides the blow (ninthlamp/powers.py)
    c_unsaid = True                                             # nobody has said yet that there is a C
    choosing = None                                             # (hero, round): C is pressed, and whom it is for is not said yet

    def on_key(self, key):
        """What C, V or B is for the hero whose turn it is, or None."""
        f = self.w.fight
        return None if not f or f.over else f.power() if key == 'C' else f.gift(key)

    def choosing_now(self):
        """The ability a key has opened and whom it can go to, while the player says who; else None."""
        f = self.w.fight
        if not self.choosing or not f or f.over or not f.hero_turn() or self.choosing[:3] != (id(f), f.current(), f.round):
            self.choosing = None
            return None
        p = self.on_key(self.choosing[3])
        return dict(p, On=self.choosing[3]) if p and not p['Why'] else None

    def power_key(self, target=None, key='C'):
        """C, V or B, or its button, or a click on somebody while it asks for whom. The first time a hero does theirs, the key only says what it is."""
        f = self.w.fight
        p = self.on_key(key)
        if not p:
            if f and not f.over and f.hero_turn() and key != 'C':
                who = f.current()
                h = f.tok(who)['Hero']
                more = [(k, f.gift(k)) for k in 'VB' if k != key]
                self.say(['%s has nothing on %s. C is %s%s.' % (who, key, powers.of(h)[0], ''.join(', %s is %s' % (k, g['Name']) for k, g in more if g))])
            return
        who, open_ = f.current(), self.choosing_now()
        open_ = open_ if open_ and open_['On'] == key else None
        told = who if key == 'C' else (who, key)
        if p['Why']:
            self.choosing = None
            return self.say(['%s: %s' % (p['Name'], p['Says'])] * (told not in self.powers_told) + ['%s%s' % ('' if told not in self.powers_told else p['Name'] + ': ', p['Why'])])
        at = self.fight_square(self.mouse())
        at = next((k for k in p['Who'] if p['Of'] and at == (f.tok(k)['X'], f.tok(k)['Y'])), None)
        new, said = told not in self.powers_told, target in p['Who']
        target = target if said else at
        self.powers_told.add(told)
        if not said and not open_ and (new or (len(p['Who']) > 1 and not (at and p['Name'] == 'Lay on Hands'))):      # a mouse left lying on somebody is not a choice (hand-play: Sorrel's one Inspiration went to Hafren)
            self.choosing = (id(f), who, f.round, key)
            best = (at or f.best_of(p)) if p['Of'] else None
            often = '' if p['Says'].lower().startswith(p['Often']) else ' ' + p['Often']      # "once a day", and then once more
            line = '%s can do this%s: %s. %s' % (who, often, p['Name'], p['Says']) if new else '%s: %s?' % (p['Name'], 'for whom' if p['Of'] == 'friend' else 'at whom')
            if p['Name'] == 'Lay on Hands' and new:
                line = '%s: %s. %s (%s.)' % (who, p['Name'], p['Says'], p['Often'])
            return self.say([line, '%s again %s.%s' % (key, '%s %s' % ('for' if p['Of'] == 'friend' else 'at', self.of_whom(best, p)) if best else 'does it', ' Or click one of the green squares.' if len(p['Who']) > 1 else '')])
        self.choosing = None

        def after(said):
            self.say(said)
            self.just_up(who)
        self.hero_says(who, 'Order')
        if key == 'C':
            self.order('power', *([target] if target else []), then=after)
        else:
            self.order('gift', key, *([target] if target else []), then=after)

    def of_whom(self, k, p=None):
        t = self.w.fight.tok(k)
        if powers.of(self.w.fight.tok(self.w.fight.current())['Hero'])[0] == 'Inspiration' and not (p or {}).get('Key'):
            return t['Name']
        return '%s (%s)' % (t['Name'], 'down' if t['Down'] else '%d of %d' % (t['Hp'], t['Max']))

    # 0.15.8: a blow ends the turn by itself. Whoever strikes and then presses Space out of habit used to throw the next hero's turn away.
    fresh = None                                                # (hero, round) whose turn began because somebody struck, and who has done nothing yet

    def just_up(self, who):
        f = self.w.fight
        self.fresh = (f.current(), f.round) if f and not f.over and f.hero_turn() and f.current() != who else None

    def end_turn(self, by_key=False, soft=False):
        """Space, or the button, or a click on your own square. The first one right after somebody else's blow only says whose turn it is."""
        f = self.w.fight
        was = f.current() if f and f.hero_turn() else None
        fresh, self.fresh = self.fresh, None
        if by_key and was and getattr(self, 'fight_known', None) is not f and f.round == 1:       # 0.15.9 (hand-play): Enter to read on, and the fight's first turn was gone
            fresh = (was, f.round)
        self.fight_known = f
        if was and fresh == (was, f.round) and not f.moved and not f.acted and was not in f.spent:
            return self.say(['It is %s\'s turn now, and nothing is done with it yet. Space again to end it.' % f.tok(was)['Name']])
        if soft and was and not f.acted and f.targets() and getattr(self, 'let_go', None) != (id(f), was, f.round):      # 0.16.0 (hand-play): a second click where the foe had stood, and Hafren's blow was gone
            self.let_go = (id(f), was, f.round)
            return self.say(['%s can still strike %s. Click here again, or Space, to end the turn all the same.' % (f.tok(was)['Name'], f.tok(f.aim(f.targets()))['Name'])])

        def after(said):
            self.say(said)
            now = self.w.fight.current() if self.w.fight and self.w.fight.hero_turn() else None
            if now and now != was:
                self.hero_says(now, 'Select')                       # Shakespeare 12-07: the hero whose turn begins answers
        self.order('end', then=after)

    def draw_cords(self, cx, cy):
        """0.15.11 (hand-play): chapter 3 says every third mile-post has grey cord tied round it, and the posts on the road stood bare."""
        w = self.w
        if w.chapter != 'ch03' or w.map_id != 'overworld':
            return
        posts = [(x, y) for y, r in enumerate(w.m()['Rows']) for x, c in enumerate(r) if c == 'k']
        for n, (x, y) in enumerate(posts[1::3]):
            if (n == 0 and 'grey-cord' in w.items) or not (0 <= x - cx < COLS and 0 <= y - cy < ROWS):       # the one they untied and kept
                continue
            px, py = (x - cx) * TS + 16, (y - cy) * TS + 20
            for dx, dy, wd, ht, col in ((0, 0, 16, 7, (30, 30, 36)), (1, 1, 14, 2, (128, 130, 138)), (1, 4, 14, 2, (104, 106, 116)),
                                        (6, -1, 5, 9, (30, 30, 36)), (7, 0, 3, 6, (146, 148, 156)), (5, 7, 2, 7, (112, 114, 124)), (10, 7, 2, 5, (112, 114, 124))):
                pygame.draw.rect(self.screen, col, (px + dx, py + dy, wd, ht))

    def tile_img(self, kind, x, y):
        k = (kind, x % 7, y % 5)
        if k not in self.tiles:
            self.tiles[k] = pygame.transform.scale(tile(kind, x % 7, y % 5), (TS, TS))
        return self.tiles[k]

    def wrap(self, text, font, width):
        words, lines, cur = text.split(), [], ''
        for wd in words:
            t = (cur + ' ' + wd).strip()
            if font.size(t)[0] > width and cur:
                lines.append(cur)
                cur = wd
            else:
                cur = t
        if cur:
            lines.append(cur)
        return lines

    # ------------------------------------------------------------------ NL 0.3.0: the start screens
    def voice_list(self):
        """The voices on this PC (Piper's, then Windows' own). Looked up once; empty off Windows."""
        if self.voices is None:
            self.voices = []
            if os.name == 'nt':
                try:
                    self.voices = [label for label, _ in speech.piper_voices()] + list(speech.windows_voices())
                except Exception:
                    self.voices = []
        return self.voices

    def hero_says(self, name, kind):
        """A hero with a chosen voice says one of their short lines (Select, Order or Low), by their class family."""
        h = next((x for x in self.w.party if x['Name'] == name), None)
        if not h or not h.get('Voice'):
            return
        if h['Hp'] * 4 < h['MaxHp']:
            kind = 'Low'
        lines = looks.voice_lines(h['Class']).get(kind) or []
        if lines:
            self.try_voice(h, lines[self.t % len(lines)])

    def try_voice(self, seat_or_hero, text):
        try:
            speech.stop(self.voice_job)
            self.voice_job = speech.speak(text, voice=seat_or_hero.get('Voice', '')) if seat_or_hero.get('Voice') else None
        except Exception:
            self.voice_job = None

    def setup_ground(self, dim):
        """The first pages stand in Aldersford, before its lamp is lit again (0.15.10). dim: how much of the picture is taken back, 0 to 255."""
        key = ('ground', dim)
        if getattr(self, '_ground', (None,))[0] != key:
            s = stand.backdrop('aldersford.png', W, H).copy()
            veil = pygame.Surface((W, H), pygame.SRCALPHA)
            for y in range(H):
                pygame.draw.line(veil, BG + (min(255, dim + int((255 - dim) * .75 * (y / float(H)) ** 2)),), (0, y), (W, y))
            s.blit(veil, (0, 0))
            self._ground = key, s
        self.screen.blit(self._ground[1], (0, 0))

    def panel(self, r, on=False):
        """A dark sheet for words to lie on, so they never lie on a picture."""
        s = pygame.Surface(r.size, pygame.SRCALPHA)
        pygame.draw.rect(s, (54, 42, 26, 236) if on else (20, 17, 27, 232), s.get_rect(), border_radius=8)
        self.screen.blit(s, r)
        pygame.draw.rect(self.screen, GOLD if on else (96, 88, 74), r, 2 if on else 1, border_radius=8)

    def draw_setup(self):
        st, scr = self.setup, self.screen
        self.setup_rects = []                                  # NL-20 (Doc 12-08): every start screen answers a click or a tap
        step = st['Step']
        if step == 'welcome':
            self.draw_title()
            if self.leaving:
                self.draw_leave()
            return self.show()
        self.setup_ground(120 if step != 'seats' else 205)
        scr.blit(self.big.render('THE NINTH LAMP', True, GOLD), (40, 14))
        bx = 40                                                # NL 0.5.0: the whole road of making a company, and where you are
        for name, state in looks.step_bar(st):
            label = ('+ ' if state == 'done' else '') + name
            tw = self.small.size(label)[0] + 18
            col = GOLD if state == 'on' else ((150, 184, 136) if state == 'done' else (156, 148, 132))
            r = pygame.Rect(bx, 50, tw, 24)
            pygame.draw.rect(scr, GOLD if state == 'on' else (24, 21, 30), r, border_radius=6)
            pygame.draw.rect(scr, col, r, 1, border_radius=6)
            scr.blit(self.small.render(label, True, (20, 18, 14) if state == 'on' else col), (bx + 9, 54))
            bx += tw + 6
        y = 88
        if step in ('style', 'dice'):
            self.draw_question(step)
        elif st.get('Ask'):                                        # 0.18.0
            self.draw_growth(st['Ask'], pygame.Rect(24, y - 6, W - 48, H - y - 56), st['Seats'][st['Seat']], self.setup_rects, 'Leave it')
            self.screen.blit(self.small.render(GROW_KEYS + 'Esc puts it back as it was', True, DIM), (40, H - 40))
        elif st.get('Pick') is not None:
            self.draw_skills(st, y)
        else:
            self.draw_seat(st, y)
        if self.leaving:
            self.draw_leave()
        self.show()

    def draw_title(self):
        """The first page: the town, the name of the game, and the four who may walk with you."""
        scr = self.screen
        self.setup_ground(70)
        if not hasattr(self, 'name_font'):
            self.name_font = letters.font(92)
        for dx, dy, c in ((3, 4, (10, 8, 12)), (0, 0, GOLD)):
            img = self.name_font.render('THE NINTH LAMP', True, c)
            scr.blit(img, ((W - img.get_width()) // 2 + dx, 42 + dy))
        credit = self.wrap(looks.CREDIT, self.small, W - 100)
        foot = H - 40 - 20 * len(credit)
        if not self.kept:                                          # the four, on the table's edge
            self.table_edge(looks.party.READY, foot - 14, 330)
        y = 130
        said = sum((self.wrap(l, self.font, W - 180) for l in looks.WELCOME), [])
        r = pygame.Rect(66, y, W - 132, 28 * len(said) + 26)
        self.panel(r)
        for i, ll in enumerate(said):
            scr.blit(self.font.render(ll, True, INK), (r.x + 24, y + 14 + 28 * i))
        y = r.bottom
        if self.kept:                                              # GEM-521: somebody has been here before
            y = self.draw_carry_on(y + 20)
        else:
            img = self.font.render('Enter  begin', True, GOLD)
            r = pygame.Rect((W - img.get_width() - 60) // 2, y + 14, img.get_width() + 60, 40)
            self.panel(r, True)
            scr.blit(img, (r.x + 30, r.y + 11))
            self.setup_rects.append((r, ('key', pygame.K_RETURN)))
            y = r.bottom
        note = self.setup_note or ('%d save%s here could not be read. Nothing was deleted.' % (self.shelf.unread, '' if self.shelf.unread == 1 else 's')
                                   if self.shelf is not None and self.shelf.unread else '')
        if note:
            rows = self.wrap(note, self.small, W - 180)
            r = pygame.Rect(66, y + 10, W - 132, 20 * len(rows) + 16)
            self.panel(r)
            for i, ll in enumerate(rows):
                scr.blit(self.small.render(ll, True, (240, 170, 120)), (r.x + 24, r.y + 9 + 20 * i))
            y = r.bottom
        if self.kept and foot - 26 - y > 170:
            self.table_edge(self.kept_party() or looks.party.READY, foot - 14, min(330, foot - 26 - y))
        self.panel(pygame.Rect(26, foot - 8, W - 52, 20 * len(credit) + 14))
        for i, ll in enumerate(credit):
            scr.blit(self.small.render(ll, True, (176, 170, 156)), (50, foot + 20 * i))
        scr.blit(self.small.render('Up and Down choose   Enter go on   Esc leave' if self.kept else 'Enter begins   Esc leaves', True, DIM), (50, H - 24))

    def draw_question(self, step):
        """How to play, and who rolls: one card to an answer, side by side, with somebody from the road on it (0.15.10)."""
        st, scr = self.setup, self.screen
        q = 'How do you want the road to treat you?' if step == 'style' else 'Who rolls the dice?'
        img = self.big.render(q, True, INK)
        r = pygame.Rect(30, 96, img.get_width() + 40, 44)
        self.panel(r)
        scr.blit(img, (r.x + 20, r.y + 12))
        opts = list(looks.STYLES) if step == 'style' else [(k,) + tuple(looks.DICE_NAMES[k]) for k, _ in looks.DICE]
        cur = st['Style'] if step == 'style' else st['Dice']
        gap, n = 18, len(opts)
        wide = min(300, (W - 60 - gap * (n - 1)) // n)
        x = (W - wide * n - gap * (n - 1)) // 2
        for i, (k, name, text) in enumerate(opts):
            on = k == cur
            r = pygame.Rect(x, 166, wide, 490)
            self.panel(r, on)
            if step == 'style':
                who = looks.STYLE_FIGURES[k]
                p = stand.piece(stand.painted(who), figure(looks.READY_LOOKS['Galen']), 300, None, 1.0)
                clip = scr.get_clip()
                scr.set_clip(r.inflate(-8, -8))
                scr.blit(p[0], (r.centerx - p[1], r.y + 312 - p[2]))
                scr.set_clip(clip)
            else:
                if not hasattr(self, 'face_font'):
                    self.face_font = letters.font(60)
                stand.die(scr, r.centerx, r.y + 172, 104, 17 if k == 'game' else '?', self.face_font)
            scr.blit(self.big.render('%d  %s' % (i + 1, name), True, GOLD if on else INK), (r.x + 20, r.y + 324))
            for j, ll in enumerate(self.wrap(text, self.font, wide - 40)):
                scr.blit(self.font.render(ll, True, INK), (r.x + 20, r.y + 358 + 26 * j))
            self.setup_rects.append((r, ('pick', i)))              # a tap picks it and goes on
            x += wide + gap
        scr.blit(self.small.render('Left and Right choose, or press its number   Enter goes on   Esc back', True, DIM), (40, H - 40))

    def draw_seat(self, st, y):
        """One hero's page: who they are at the left, what can be changed at the right, and under it what the row you are on means."""
        scr = self.screen
        seat = st['Seats'][st['Seat']]
        rows = looks.seat_rows(seat) + ['Next']
        me = looks.build_party(st)[st['Seat']]
        st['Row'] = min(st['Row'], len(rows) - 1)
        self.panel(pygame.Rect(24, y - 6, W - 48, H - y - 56))
        btn_img = self.small.render('F4  Take the Four Lamplighters', True, GOLD)       # 0.18.5 (P1_GEM-735): one-click ready-made party front-and-center
        btn = pygame.Rect(W - btn_img.get_width() - 56, 12, btn_img.get_width() + 32, 32)
        self.panel(btn, True)
        scr.blit(btn_img, (btn.x + 16, btn.y + 8))
        self.setup_rects.append((btn, ('ready', 0)))
        cue = 'Hero %d of 4. Ready to walk? Take the Four Lamplighters (ready-made) or build your own company (4 heroes). You can rename anyone before you leave.' % (st['Seat'] + 1)
        for ci, cl in enumerate(self.wrap(cue, self.fine, W - 80)[:2]):
            scr.blit(self.fine.render(cl, True, INK), (40, y + 1 + 16 * ci))
        for i, s2 in enumerate(st['Seats']):                       # the four seats along the top
            fx = 40 + i * 76
            scr.blit(face(s2, 64), (fx, y + 36))
            self.setup_rects.append((pygame.Rect(fx, y + 36, 64, 64), ('seat', i)))
            pygame.draw.rect(scr, GOLD if i == st['Seat'] else (70, 66, 60), (fx, y + 36, 64, 64), 2 if i == st['Seat'] else 1)
        px, py = 40, y + 116                                       # the picture and the figure, large
        scr.blit(face(seat, 190), (px, py))
        pygame.draw.rect(scr, GOLD, (px, py, 190, 190), 2)
        fig = figure(hero_look(seat), frame=(self.t // 12) % 2)
        own = stand.of_hero(seat)
        p = stand.piece(own, fig, 280, None, stand.SMALL.get(seat['Species'], 1.0) if own else 1.0)
        room = p[0].get_width() / 176.0                            # a long sword reaches over the picture's edge, never over the rows
        scr.blit(p[0], (min(px + 298 - p[1], 432 - p[0].get_width()) if room > 1 else px + 298 - p[1], py + 284 - p[2]))
        ty = py + 296
        came = looks.as_they_came(seat)
        for ll in sum((self.wrap(t, self.small, 384) for t in looks.sheet_lines(st, st['Seat']) + ['Still as they came: %s.' % ', '.join(came) if came else 'All of this hero is yours now.']), []):
            scr.blit(self.small.render(ll, True, INK), (px, ty))
            ty += 20
        rx, ry = 440, y + 36
        for i, r in enumerate(rows):
            on = i == st['Row']
            if r == 'Next':
                label, val = ('Set out on the road' if st['Seat'] == 3 else 'Take %s as they came' % seat['Name'] if len(looks.as_they_came(seat)) == len(looks.AS_THEY_CAME) else 'Next hero'), ''
            elif r == 'Name':
                label, val = 'Name', seat['Name'] + ('_' if on and (self.t // 15) % 2 else '')
            elif r == 'Figure':
                label, val = 'Figure', dict(looks.FIGURES)[looks.figure_of(seat)]
            elif r == 'Portrait':
                label, val = 'Picture', seat['Portrait'] or "(the figure's own)"
            elif r == 'Voice':
                label, val = 'Voice', seat['Voice'] or ('(the reader\'s own)' if self.voice_list() else '(no voices found on this PC)')
            elif r in ('Species', 'Class'):
                label, val = r, seat[r]
            elif r == 'Swap':
                label, val = 'Abilities', ' '.join('%s %d' % (k, me['Abilities'][k]) for k in looks.order_of(seat))
            elif r == 'Background':                                # 0.18.0
                label, val = 'Before', '%s: %s' % (me['Made']['back']['Name'], looks.growth.points_short(me['Made']['back']))
            elif r == 'More':
                label, val = 'And one more', me['Made']['people']['Skills'][0]
            elif r == 'Style':
                label, val = 'Style', me['Made']['style']['Style']
            elif r == 'Skills':
                label, val = 'Skills', ', '.join(looks.skills.theirs(seat, looks.suggested(seat), looks.from_before(st)))
            elif r in looks.THREAD_ROWS:
                label, val = r, ('(theirs)  ' if not seat.get(r) else '%d of %d  ' % (seat[r], len(looks.offered()[r]))) + looks.thread_text(seat, r)
            else:
                label, val = looks.LAYER_NAMES[r], seat['Look'][r]
                if r == 'Cloak' and val == 'none' and looks.figure_of(seat) != 'drawn':
                    val = 'as painted'
            f2 = self.small
            if on:
                pygame.draw.rect(scr, (54, 42, 26), (rx - 6, ry - 4, W - rx - 26, 22), border_radius=4)
            scr.blit(f2.render(('> ' if on else '   ') + label, True, GOLD if on else INK), (rx, ry))
            hit = pygame.Rect(rx, ry - 2, W - rx - 32, 22)
            if r in ('Next', 'Name', 'Skills') or r in looks.ASKS or not on:
                self.setup_rects.append((hit, ('row', i)))
            else:                                                  # the row you are on: tap the left half for <, the right half for >
                mid = rx + 118 + (W - (rx + 118) - 32) // 2
                self.setup_rects.append((pygame.Rect(rx, ry - 2, mid - rx, 22), ('key', pygame.K_LEFT)))
                self.setup_rects.append((pygame.Rect(mid, ry - 2, W - 32 - mid, 22), ('key', pygame.K_RIGHT)))
            if val:
                shown = ('<  %s  >' % val) if on and r not in ('Name', 'Skills') and r not in looks.ASKS else val
                room = W - (rx + 118) - 34
                while f2.size(shown)[0] > room and len(shown) > 8:
                    shown = shown[:-5] + '...'
                scr.blit(f2.render(shown, True, GOLD if on else INK), (rx + 118, ry))
            step, gap = row_step(len(rows))
            ry += step if r not in ('Voice', 'Weapon') and rows[min(i + 1, len(rows) - 1)] not in ('Person', 'Next') else gap
        head, said = looks.row_says(st, rows[st['Row']])           # 0.15.10: what this row is, in full
        r = pygame.Rect(rx - 8, ry + 4, W - rx - 24, H - 74 - ry)
        pygame.draw.rect(scr, (32, 27, 38), r, border_radius=6)
        pygame.draw.rect(scr, (120, 104, 70), r, 1, border_radius=6)
        f2 = self.font if self.font.size(head)[0] <= r.w - 22 else self.small        # 0.18.4: "four of ten, and two from before" ran out of its box
        scr.blit(f2.render(head, True, GOLD), (r.x + 12, r.y + 9))
        yy = r.y + 38
        for f2, step in ((self.font, 25), (self.small, 19), (self.fine, 16)):       # the largest type in which it all fits
            lines = sum((self.wrap(t, f2, r.w - 26) for t in said), [])
            if len(lines) * step <= r.bottom - yy - 4:
                break
        for ll in lines:
            scr.blit(f2.render(ll, True, INK), (r.x + 12, yy))
            yy += step
        scr.blit(self.small.render('Enter goes on   Up and Down pick a row   Left and Right change it   Tab %s   Esc back' % ('next hero' if st['Seat'] < 3 else 'set out'), True, DIM), (40, H - 40))

    def draw_skills(self, st, y):
        """0.17.0: what this hero is good at: the class's own list, and what each of them is for."""
        scr, seat = self.screen, st['Seats'][st['Seat']]
        rows = looks.skill_rows(st)
        n = looks.skills.of(seat['Class'])[0]
        back = looks.from_before(st)
        got = sum(1 for r in rows if r[1] and r[0] not in back)
        self.panel(pygame.Rect(24, y - 6, W - 48, H - y - 56))
        scr.blit(face(seat, 64), (40, y + 6))
        pygame.draw.rect(scr, GOLD, (40, y + 6, 64, 64), 2)
        name = seat['Name'].strip() or 'This hero'
        scr.blit(self.big.render('What is %s good at?' % name, True, GOLD), (120, y + 10))
        scr.blit(self.font.render('A %s picks %s of these. %s.' % (seat['Class'], looks.NUMBER[n], ('Both are picked' if n == 2 else 'All %s are picked' % looks.NUMBER[n]) if got == n else '%s to go' % {1: 'One', 2: 'Two', 3: 'Three', 4: 'Four'}[n - got]), True, INK), (120, y + 42))
        ry, step = y + 88, 26 if len(rows) > 12 else 32
        for i, (k, taken, num, _, _, who) in enumerate(rows):
            on = i == st['Pick']
            r = pygame.Rect(36, ry - 4, W - 72, step - 2)
            if on:
                pygame.draw.rect(scr, (54, 42, 26), r, border_radius=4)
            box = pygame.Rect(46, ry, 16, 16)
            pygame.draw.rect(scr, GOLD if taken else (120, 112, 96), box, 0 if taken else 1, border_radius=3)
            if taken:
                pygame.draw.lines(scr, (20, 18, 14), False, [(49, ry + 8), (53, ry + 12), (59, ry + 4)], 2)
            col = GOLD if on else INK
            scr.blit(self.font.render(k, True, col), (74, ry - 1))
            scr.blit(self.small.render('d20%+d  %s' % (num, rules.SKILLS[k]), True, col), (250, ry + 1))
            if k in back:                                          # 0.18.0
                who = ['from before the road'] + who[:0]
                scr.blit(self.small.render(who[0], True, DIM), (370, ry + 1))
            elif who:
                scr.blit(self.small.render('%s %s it' % (' and '.join(who) if len(who) < 3 else ', '.join(who[:-1]) + ' and ' + who[-1], 'has' if len(who) == 1 else 'have'), True, DIM), (370, ry + 1))
            asks = looks.skills.asked()[k]                         # a mark for each time the road asks
            for j in range(min(asks, 10)):
                pygame.draw.circle(scr, (196, 158, 84), (W - 60 - j * 11, ry + 8), 3)
            self.setup_rects.append((r, ('skill', i)))
            ry += step
        k, taken, num, says, often, who = rows[st['Pick']]
        r = pygame.Rect(36, ry + 6, W - 72, 92)
        pygame.draw.rect(scr, (32, 27, 38), r, border_radius=6)
        pygame.draw.rect(scr, (120, 104, 70), r, 1, border_radius=6)
        scr.blit(self.font.render('%s. %s' % (k, says), True, GOLD), (r.x + 12, r.y + 9))
        more = [often] + ([st['PickSays']] if st.get('PickSays') else looks.nobody(st))
        yy = r.y + 36
        for ll in sum((self.wrap(t, self.small, r.w - 26) for t in more), [])[:3]:
            scr.blit(self.small.render(ll, True, INK), (r.x + 12, yy))
            yy += 18
        scr.blit(self.small.render('Up and Down pick a row   Space takes it or puts it back   Enter, Tab or Esc: done   A dot for each time the road asks', True, DIM), (40, H - 40))

    def draw_leave(self):
        """GEM-521: Esc never closes the game by itself. What is kept is said before the player answers."""
        w = self.w
        x, y, wd = 150, 200, W - 300
        if self.setup:
            said = ('Your companies are kept as they are.' if self.kept else 'Nothing is lost: no company has set out yet.') if self.setup['Step'] == 'welcome' else ('The company you are making is kept as it stands. You find it on the first screen.' if self.making else 'Nothing is lost: you have not changed anybody yet.')
        elif saves.can_keep(w):
            said = 'Your company is kept as it stands. "Carry on" brings you back here.'
        elif w.fight:
            said = 'A fight is not kept. "Carry on" brings you back to just before it.'
        else:
            said = 'The price is not paid yet. "Carry on" brings you back to just before it.'
        rows = self.wrap(said, self.font, wd - 40)
        self.box(x, y, wd, 112 + 26 * len(rows))
        self.screen.blit(self.big.render('LEAVE THE GAME?', True, GOLD), (x + 20, y + 14))
        yy = y + 50
        for l in rows:
            self.screen.blit(self.font.render(l, True, INK), (x + 20, yy))
            yy += 26
        self.leave_rects = []
        hover = self.mouse()
        bx = x + 20
        for text, go in (('Y  leave', True), ('Esc  stay', False)):
            r = pygame.Rect(bx, yy + 12, self.font.size(text)[0] + 32, 34)
            pygame.draw.rect(self.screen, (70, 52, 26) if r.collidepoint(hover) else (30, 26, 32), r, border_radius=6)
            pygame.draw.rect(self.screen, GOLD, r, 1, border_radius=6)
            self.screen.blit(self.font.render(text, True, GOLD), (r.x + 16, r.y + 8))
            self.leave_rects.append((r, go))
            bx += r.w + 14

    def draw_carry_on(self, y):
        """The first screen when companies are kept here: each on a row, and a new one under them."""
        scr = self.screen
        img = self.font.render('Carry on with', True, INK)
        self.panel(pygame.Rect(30, y - 10, img.get_width() + 36, 36))
        scr.blit(img, (48, y))
        y += 40
        n = len(self.kept)
        first = min(max(0, self.kept_at - CARRY_ROWS + 1), max(0, n - CARRY_ROWS)) if self.kept_at < n else max(0, n - CARRY_ROWS)
        rows = [(i, '%d  %s' % (i + 1, self.kept[i][1]), self.kept[i][2]) for i in range(first, min(n, first + CARRY_ROWS))]
        rows.append((n, 'N  A new company', 'Your kept companies stay as they are.'))
        for i, text, when in rows:
            on = i == self.kept_at
            if i == n:
                y += 14
            r = pygame.Rect(30, y - 6, W - 60, 50)
            pygame.draw.rect(scr, (54, 42, 26) if on else (28, 24, 30), r, border_radius=6)
            pygame.draw.rect(scr, GOLD if on else (90, 86, 78), r, 1, border_radius=6)
            while self.font.size(text)[0] > r.w - 40:
                text = text[:-5] + '...'
            scr.blit(self.font.render(text, True, GOLD if on else INK), (48, y))
            scr.blit(self.small.render(when, True, DIM), (68, y + 23))
            self.setup_rects.append((r, ('carry', i)))
            y += 58
        if first or first + CARRY_ROWS < n:
            scr.blit(self.small.render('%d companies are kept here. Up and Down show the others.' % n, True, DIM), (48, y))
            y += 24
        return y

    def draw_ask_die(self):
        ck = self.ask_die['Check']
        x, y, wd = (120, 200, W - 240) if not self.ask_die.get('Order') else (4, H - 260, W - 240)      # 0.15.11: in a fight under the board, over the news, so that you see whom it is for
        pygame.draw.rect(self.screen, (20, 17, 27), (x, y, wd, 256))     # solid: nothing shows through while you count pips
        self.box(x, y, wd, 256)
        bits = ' '.join('%+d %s' % (a, n) for a, n in ck['Parts'])
        self.screen.blit(self.big.render('YOUR ROLL', True, GOLD), (x + 20, y + 14))
        if self.ask_die.get('Order'):                          # what it is for beside the title, what is added to it on the row below
            top = self.wrap('%s, %s' % (ck['Hero'], self.ask_die['Check']['Skill']), self.font, wd - 190)
            for i, l in enumerate(top[:2]):
                self.screen.blit(self.font.render(l, True, INK), (x + 170, y + (17 if len(top) < 2 else 6) + 21 * i))
        dice, got = ck.get('Dice') or [ck['Hero']], self.ask_die.get('Got') or []
        who = dice[len(got)]
        order = self.ask_die.get('Order')
        what = '%s, %s: d20 %s against DC %d.' % (who, ck['Skill'], bits, ck['Dc']) if len(set(dice)) < 2 else '%s, %s: a d20 against DC %d. One of you is enough.' % (who, ck['Skill'], ck['Dc'])
        what = what if not order else '%s: d20 %s against %s.' % (who, bits, ('%s %d' % (ck.get('Against', 'DC'), ck['Dc'])).strip())
        self.screen.blit(self.font.render(what, True, INK), (x + 20, y + 52))
        nth = '' if order or len(dice) < 2 else (' (die %d of %d%s)' % (len(got) + 1, len(dice), '' if len(set(dice)) > 1 else ', the better counts'))
        self.screen.blit(self.font.render('Roll a d20%s, type what it shows, Enter:  %s%s' % (nth, self.typed, '_' if (self.t // 15) % 2 else ''), True, GOLD), (x + 20, y + 84))
        back = '' if got or not ck.get('Own', True) else '   Esc: choose again.'
        before = ([l.strip() for l in ck.get('Before') or [] if l.strip()] or [''])[-1]      # the news lies under this box: its last line is said here
        if before:
            back = '   ' + self.wrap(before, self.small, wd - 60 - self.small.size('G: the game rolls this one.')[0])[-1]
        self.screen.blit(self.small.render(self.ask_die.get('Note') or 'G: the game rolls this one.' + back, True, (240, 170, 120) if self.ask_die.get('Note') else DIM), (x + 20, y + 116))
        self.die_rects = []                                    # and the twenty faces, for a mouse or a finger
        hover = self.mouse()
        cw = (wd - 40 - 9 * 6) // 10
        for n in range(1, 21):
            r = pygame.Rect(x + 20 + (n - 1) % 10 * (cw + 6), y + 146 + (n - 1) // 10 * 36, cw, 30)
            self.die_rects.append((r, n))
        r = pygame.Rect(x + 20, y + 218, self.small.size('The game rolls it')[0] + 24, 28)
        self.die_rects.append((r, 0))
        for r, n in self.die_rects:
            pygame.draw.rect(self.screen, (70, 52, 26) if r.collidepoint(hover) else (30, 26, 32), r, border_radius=6)
            pygame.draw.rect(self.screen, GOLD, r, 1, border_radius=6)
            t = self.small.render(str(n) if n else 'The game rolls it', True, GOLD)
            self.screen.blit(t, (r.centerx - t.get_width() // 2, r.centery - t.get_height() // 2))

    def cam(self):
        """The map tile drawn at the window's top left corner."""
        w = self.w
        mw, mh = w.size()
        cx = min(max(w.x - COLS // 2, 0), max(0, mw - COLS)) if mw > COLS else -(COLS - mw) // 2
        cy = min(max(w.y - ROWS // 2, 0), max(0, mh - ROWS)) if mh > ROWS else -(ROWS - mh) // 2
        return cx, cy

    def tile_at(self, pos):
        """The map tile under a window point, or None below the map (the panel) or off the map."""
        mx, my = pos
        if not (0 <= mx < COLS * TS and 0 <= my < ROWS * TS):
            return None
        cx, cy = self.cam()
        x, y = cx + mx // TS, cy + my // TS
        return (x, y) if self.w.ch(x, y) is not None else None

    def stop_walk(self):
        self.route, self.route_to, self.route_talk = [], None, None

    def click_map(self, pos):
        """A left click on the map: walk there. On a person: walk up to them and talk. Returns the lines to show."""
        w = self.w
        at = self.tile_at(pos)
        self.stop_walk()
        if at is None or w.scene or w.talking or w.over:
            return []
        way, spot = getattr(self, '_way', (None, None))[1], getattr(self, 'way_at', None)
        if way and spot and abs(pos[0] - spot[0]) <= 16 and abs(pos[1] - spot[1]) <= 16:         # 0.15.9: a click on the gold arrow walks the way it shows
            steps = w.way_steps()
            if steps:
                self.route, self.route_to, self.route_talk, self.route_wait = steps, way[:2], None, 0
                return []
        thing = w.thing_at(*at)                                 # the lamp house: a click on the book, the bed, the oil
        if thing:
            if max(abs(thing[0] - w.x), abs(thing[1] - w.y)) <= 1:
                return w._spot_scene(-9, -9)                     # beside it already: look again
            at = thing
        who = w.person_at(*at)
        if who and abs(at[0] - w.x) <= 1 and abs(at[1] - w.y) <= 1:
            return w.talk_start(who)
        if at == (w.x, w.y) and w.m().get('Exit') == 'edge':               # standing on the map's edge: a click on her own tile leaves by it
            mw, mh = w.size()
            out = [d for d, on in (('E', w.x == mw - 1), ('W', w.x == 0), ('S', w.y == mh - 1), ('N', w.y == 0)) if on]
            if out:
                self.route, self.route_to, self.route_wait = out[:1], at, WALK_EVERY
                return []
        steps = w.path_to(*at)
        if not steps and abs(at[0] - w.x) + abs(at[1] - w.y) == 1:      # the tile beside her: the same as the arrow key
            steps = [d for d, (dx, dy) in DIRS_XY.items() if (w.x + dx, w.y + dy) == at]      # (a gate says its words, a wall says Blocked)
        if not steps:
            return [] if at == (w.x, w.y) else [w.gate_between(*at) or 'No way there from here.']
        self.route, self.route_to, self.route_talk, self.route_wait = steps, at, who, 0
        return []

    def walk_tick(self):
        """Once a frame: take the next step of a clicked walk. Anything that happens on the way stops the walk."""
        w = self.w
        if not self.route:
            return
        if w.scene or w.talking or w.over or self.journal_open or self.life_open is not None:
            return self.stop_walk()
        self.route_wait += 1
        if self.route_wait < WALK_EVERY:
            return
        self.route_wait = 0
        before = (w.map_id, w.x, w.y)
        d = self.route.pop(0)
        lines = w.step(d)
        self.say(lines)
        moved = (w.map_id, w.x + 0, w.y + 0) == (before[0], before[1] + DIRS_XY[d][0], before[2] + DIRS_XY[d][1])
        if not moved or w.scene or w.talking:
            return self.stop_walk()                     # blocked, somewhere new or a scene: the player decides
        if any(lines or []):                            # 0.15.11: the dark says something: long enough to read it, and on (it used to end the walk, and there was nothing to decide)
            self.route_wait = -45
        if not self.route:
            who = self.route_talk
            self.stop_walk()
            if who and w.person_at(*who['At']) is who and abs(who['At'][0] - w.x) <= 1 and abs(who['At'][1] - w.y) <= 1:
                self.say(w.talk_start(who))

    def draw(self):
        w, scr = self.w, self.screen
        self.t += 1
        now = bool(self.w.fight and self.w.scene and self.w.scene['Stage'] == 'fight')
        if self.at_board and not now:
            self.board_left = self.t
        self.at_board = now
        if self.setup:
            return self.draw_setup()
        scr.fill(BG)
        cx, cy = self.cam()
        lit = w.lit_set()
        shade = pygame.Surface((TS, TS), pygame.SRCALPHA)
        pic = self.room_picture(w.m().get('Picture'))             # NL 0.4.0: a room is one picture (Dexter); Rows is only where you can walk
        if pic:
            scr.blit(pic, (-cx * TS, -cy * TS))
            self.draw_cords(cx, cy)
        for sy in range(ROWS):
            for sx in range(COLS):
                x, y = cx + sx, cy + sy
                c = w.ch(x, y)
                if c is None:
                    continue
                leg = w.legend(c)
                kind = leg.get('Tile', 'grass')
                if not pic:
                    scr.blit(self.tile_img('cobble' if kind == 'lamp' else kind, x, y), (sx * TS, sy * TS))
                if (x, y) not in lit:
                    shade.fill((8, 12, 30, 105 if pic else 185))            # a painted room is already dim
                    scr.blit(shade, (sx * TS, sy * TS))
                elif not w.lamp_light(x, y):
                    shade.fill((20, 20, 40, 80))                      # by the hand-lamp only: dimmer
                    scr.blit(shade, (sx * TS, sy * TS))
                if kind in ('water', 'ford') and (x, y) in lit:      # ART-08: the water moves where you can see it
                    self.glints(sx * TS, sy * TS, TS, Z, (w.map_id, x, y))
        glow = self.room_glow(w.m().get('Picture')) if pic else None
        if glow:                                                     # Dexter NL-149: lit windows stay lit in the dark
            scr.blit(glow, (-cx * TS, -cy * TS))
        # the great lamps: one iron post and glass head over the 2x2 'L' (the Legend's L), a flame when lit
        for n, l in enumerate(w.m().get('Lamps', [])):            # ART-04: the great lamp's sprite over its 2x2 'L', its light laid by the frame
            if l.get('Sprite') is False:                            # Dexter NL-119: a light with no post (the Arrears, the Patience, inside the oldest lamp)
                continue
            lx, ly = l['At'][0] - cx, l['At'][1] - cy
            if -2 <= lx < COLS + 1 and -2 <= ly < ROWS + 1:
                bx, by = lx * TS, ly * TS
                on = w.lamp_lit(l)
                if on:                                            # ART-09: walls, roofs and trees round the lamp throw its shadows
                    ax, ay = l['At']
                    solid = set((x - ax, y - ay) for y in range(ay - 7, ay + 8) for x in range(ax - 7, ax + 8)
                                if w.ch(x, y) is not None and w.legend(w.ch(x, y)).get('Tile') in MAP_SOLID)
                    self.lay_light(bx, by, TS, [{'X': 0.5, 'Y': 0, 'R': 2.8, 'Colour': (96, 70, 28)}], (0, 0, COLS * TS, ROWS * TS), solid)
                spr = lamp_sprite(on, (self.t // 9) % 2)
                scr.blit(spr, (bx + TS - spr.get_width() // 2, by + TS * 2 - spr.get_height() - 2))
        if not w.scene and not w.talking and not self.journal_open and self.life_open is None:        # click to move: the tile under the mouse, and where she is going
            hov = self.tile_at(self.mouse())
            if hov and hov != (w.x, w.y):
                pygame.draw.rect(scr, GOLD if (w.can_stand(*hov) or w.person_at(*hov) or w.place_at(*hov)) else DIM,
                                 ((hov[0] - cx) * TS, (hov[1] - cy) * TS, TS, TS), 1)
            if self.route_to:
                gx, gy = (self.route_to[0] - cx) * TS, (self.route_to[1] - cy) * TS
                pygame.draw.rect(scr, GOLD, (gx + 3, gy + 3, TS - 6, TS - 6), 2)
        self.draw_names(cx, cy)
        self.draw_way_on(cx, cy)
        for p, (px, py) in w.people():
            sx, sy = px - cx, py - cy
            if 0 <= sx < COLS and 0 <= sy < ROWS and ((px, py) in lit or p.get('Lit') is False):
                pid = p['Talk'].split(':')[1]
                scr.blit(pygame.transform.scale(figure(NPC_LOOKS.get('%s@%s' % (pid, w.chapter)) or NPC_LOOKS.get(pid, PLAIN), pale=(pid == 'fence' or pid == 'amory' and self.w.chapter != 'in07')), (TS, FH * Z)), (sx * TS, sy * TS - (FH - T) * Z))
        # the party: the leader on the tile, the other three a half step behind
        px, py = (w.x - cx) * TS, (w.y - cy) * TS
        back = {'E': (-1, 0), 'W': (1, 0), 'N': (0, 1), 'S': (0, -1)}[w.facing]
        if 'hand-lamp' in w.items:
            glow = pygame.Surface((TS * 3, TS * 3), pygame.SRCALPHA)
            pygame.draw.circle(glow, (255, 210, 120, 40), (TS * 3 // 2, TS * 3 // 2), TS + 10)
            scr.blit(glow, (px - TS, py - TS))
        # Dexter 12-07: the three followers walk in a file behind the leader, 22 px apart with a small stagger, all at
        # full size, drawn from the top of the screen down so the nearer one overlaps the farther
        side = (back[1], back[0])
        file = []
        for i in range(min(4, len(w.party))):                         # Dexter push 3: three walk on after the crown or the lamp takes one
            st = (5 if i % 2 else -5) * (i > 0)
            file.append((py + back[1] * 22 * i + side[1] * st, px + back[0] * 22 * i + side[0] * st, i))
        alone = teller(w)                                            # Dexter NL-128: an interlude told by one person shows that one person
        if alone:
            img = pygame.transform.scale(figure(NPC_LOOKS.get('%s@%s' % (alone.get('Look'), w.chapter)) or NPC_LOOKS.get(alone.get('Look'), PLAIN), frame=w.steps % 2), (TS, FH * Z))
            scr.blit(img, (px, py - (FH - T) * Z))
        for fy, fx, i in ([] if alone else sorted(file)):
            img = pygame.transform.scale(figure(hero_look(w.party[i]), frame=(w.steps + i) % 2), (TS, FH * Z))
            scr.blit(img, (fx, fy - (FH - T) * Z))
        self.draw_panel()
        if w.grow_now and not self.grow and not self.page_open() and not self.ask_die and not (w.scene and w.scene.get('Stage') in ('after', 'fight', 'choose')) and not self.leaving:
            self.grow_open()                                         # 0.18.0: when what the night said has been read
        if w.scene and w.scene.get('Stage') == 'fight' and w.fight:
            self.draw_fight()
            if self.journal_open:                                    # 0.18.3: the pages open over a fight too
                self.draw_pack() if self.journal_open == PACK else self.draw_journal()
            elif self.life_open is not None:
                self.draw_life()
        elif self.grow:
            self.grow_rects = []
            self.draw_growth(self.grow, pygame.Rect(40, 24, W - 80, ROWS * TS - 48), self.grow.hero, self.grow_rects, 'Later')
            self.screen.blit(self.small.render(GROW_KEYS + 'Esc: later', True, DIM), (276, ROWS * TS - 54))
        elif self.journal_open:                                      # GEM-521: over a scene too, and over the price
            self.draw_pack() if self.journal_open == PACK else self.draw_journal()
        elif self.life_open is not None:
            self.draw_life()
        elif w.scene and w.scene.get('Stage') == 'choose':
            self.draw_choose()
        elif w.scene:
            self.draw_scene()
        elif w.talking:
            self.draw_talk()
        elif self.the_end():
            self.draw_end()
        elif self.chapter_done():
            self.draw_chapter_end()
        if self.ask_die:
            self.draw_ask_die()
        if self.leaving:
            self.draw_leave()
        self.show()

    at_board, board_left = False, -99                            # when the last fight's board went away (see main)

    def draw_names(self, cx, cy):
        """0.17.0, by hand: on the open road a town was nine roof tiles and a lamp, and nothing said which town. Its name stands under it."""
        w = self.w
        if w.m().get('Kind') != 'overworld' or self.journal_open or self.life_open is not None or w.scene or w.talking:
            return
        for p in w.m().get('Places', []):
            (x0, _), (x1, y1) = p['Area']
            if not p.get('Goes'):
                continue
            t = self.small.render(p['Name'], True, INK)
            r = t.get_rect(midtop=(((x0 + x1 + 1) * TS) // 2 - cx * TS, (y1 + 1 - cy) * TS + 6)).inflate(14, 6)
            if r.bottom < ROWS * TS and r.right > 0 and r.left < W:
                plate = pygame.Surface(r.size, pygame.SRCALPHA)
                pygame.draw.rect(plate, (20, 18, 26, 210), plate.get_rect(), border_radius=5)
                self.screen.blit(plate, r)
                self.screen.blit(t, (r.x + 7, r.y + 3))

    def draw_way_on(self, cx, cy):
        """0.15.9: a small gold arrow where the story goes on (World.way_on): over the tile when it is in view, and at the
        side of the view that looks toward it when it is not. Nobody has to guess which of a town's lanes is the road."""
        w = self.w
        key = (w.chapter, w.map_id, w.x, w.y, len(w.played), len(w.flags), bool(w.scene or w.talking or w.over))
        if getattr(self, '_way', (None, None))[0] != key:
            self._way = (key, w.way_on())
        at, self.way_at = self._way[1], None
        if not at or self.journal_open or self.life_open is not None:
            return
        px, py = (at[0] - cx) * TS + TS // 2, (at[1] - cy) * TS + TS // 2
        x, y = max(16, min(COLS * TS - 16, px)), max(16, min(ROWS * TS - 16, py))
        d = at[2] or 'S'
        if (x, y) == (px, py) and not at[2]:
            y = max(16, py - TS // 2 - 6)                        # over the tile, pointing down at it
        elif (x, y) != (px, py):
            d = ('E' if px > x else 'W') if abs(px - x) >= abs(py - y) else ('S' if py > y else 'N')
        self.way_at = (x, y)
        dx, dy = DIRS_XY[d]
        bob = (self.t // 12) % 3
        x, y = x - dx * bob, y - dy * bob
        tri = [(x + dx * 10, y + dy * 10), (x - dx * 5 + dy * 10, y - dy * 5 + dx * 10), (x - dx * 5 - dy * 10, y - dy * 5 - dx * 10)]
        pygame.draw.polygon(self.screen, GOLD, tri)
        pygame.draw.polygon(self.screen, (28, 24, 30), tri, 2)

    def draw_panel(self):
        w, scr = self.w, self.screen
        top = ROWS * TS
        pygame.draw.rect(scr, (28, 24, 30), (0, top, W, PANEL))
        pygame.draw.line(scr, GOLD, (0, top), (W, top), 2)
        head = w.where()
        f = self.big if self.big.size(head)[0] < W - 260 else self.small
        scr.blit(f.render(head, True, GOLD), (12, top + 8))
        # NL 0.3.0: the four, each with their picture (or their token), name and hit points, down the right of the panel
        pw = 232
        fz = w.fight if (w.fight and not w.fight.over) else None
        alone = teller(w)                                           # Dexter NL-130: an interlude's teller in the panel, not the four
        if alone and not fz:
            look = alone.get('Look')
            fx, fy = W - pw + pw // 4, top + 8
            fig = figure(NPC_LOOKS.get('%s@%s' % (look, w.chapter)) or NPC_LOOKS.get(look, PLAIN))
            box = pygame.Surface((56, 56)); box.fill((40, 34, 42))
            img = pygame.transform.scale(fig, (fig.get_width() * 56 // fig.get_height(), 56))
            box.blit(img, ((56 - img.get_width()) // 2, 0))
            box = stand.bust(stand.of_person(look, w.chapter), 56) or box      # 0.15.9: where they are painted, their own face
            scr.blit(box, (fx, fy))
            pygame.draw.rect(scr, GOLD, (fx, fy, 56, 56), 1)
            scr.blit(self.small.render(alone.get('Name') or (w.teller_name() if look == 'oswin' else '') or {'king': 'The king'}.get(look, (look or '').capitalize()), True, INK), (fx, fy + 58))
            scr.blit(self.small.render('tells this part', True, DIM), (fx, fy + 76))
        for i, h in enumerate([] if (alone and not fz) else w.party):
            fx, fy = W - pw + (i % 2) * (pw // 2), top + 8 + (i // 2) * 84
            hp = h['Hp']
            if fz:                                       # Doc 12-08 mouse fight: in a fight the panel shows the fight's hit points
                try:
                    hp = fz.tok(h['Name'])['Hp']
                except (KeyError, TypeError):
                    pass
            scr.blit(face(h, 56), (fx, fy))
            pygame.draw.rect(scr, GOLD if hp > 0 else (120, 60, 60), (fx, fy, 56, 56), 1)
            scr.blit(self.small.render(h['Name'][:9], True, INK), (fx, fy + 58))
            bar = int(54 * max(0, hp) / max(1, h['MaxHp']))
            pygame.draw.rect(scr, (60, 20, 20), (fx + 60, fy + 4, 8, 50))
            pygame.draw.rect(scr, (110, 200, 110), (fx + 60, fy + 4 + 50 - bar * 50 // 54, 8, bar * 50 // 54))
            scr.blit(self.small.render('%d/%d' % (hp, h['MaxHp']) if hp < h['MaxHp'] or hp < 100 else '%d' % hp, True, DIM), (fx + 60, fy + 58))     # 0.15.9: "100/100" ran into the next hero's name
        W_TEXT = W - pw - 12
        scr.blit(self.small.render(('%s%s' if (alone and not fz) else 'Level %d   %s%s' % (w.party[0]['Level'], '%s', '%s')) % (   # NL-134: an interlude has no level
                                   dict((k, n) for k, n, _ in looks.STYLES).get(w.style, ''), ''), True, DIM), (12, top + 36))
        self.dice_rect = self.draw_who_rolls(12 + self.small.size(self.level_words())[0] + 14, top + 36)
        cnt = w.data.get('Past') or (w.count_line() if hasattr(w, 'count_line') else '')          # NL-71 (K15 s3): the count, on screen from chapter 5 for good
        if cnt:
            cf = self.small
            cnt = cnt.replace('THE COUNT: ', '')
            left = self.dice_rect.right + 16
            if W - pw - 12 - cf.size(cnt)[0] >= left:
                scr.blit(cf.render(cnt, True, GOLD), (W - pw - 12 - cf.size(cnt)[0], top + 36))
                cnt = ''
        y = top + 58
        for ll in self.wrap(cnt, self.small, W_TEXT - 12) if cnt and not fz else []:     # GEM-523: too long to stand beside the level: a row of its own (in a fight the news needs the room)
            scr.blit(self.small.render(ll, True, GOLD), (12, y - 4))
            y += 18
        if fz and hasattr(fz, 'goal'):                               # GEM-523: what the fight is for stays, whatever is said under it
            for ll in self.wrap('Goal: ' + fz.goal() + (' The gold corners show where.' if fz.goal_squares() else ''), self.small, W_TEXT - 12):
                scr.blit(self.small.render(ll, True, GOLD), (12, y))
                y += 18
            y += 3
        lines = []
        for m in self.msgs[-8:] if not self.news_back else self.msgs:
            lines += self.wrap(m, self.small, W_TEXT - 12)
        room = max(1, (top + PANEL - 26 - y) // 18)
        self.news_back = max(0, min(self.news_back, len(lines) - room))      # GEM-523: Page Up, or the wheel over the panel
        end = len(lines) - self.news_back
        for l in lines[max(0, end - room):end]:
            scr.blit(self.small.render(l, True, INK if not l.startswith('[ROLL]') else (150, 200, 240)), (12, y))
            y += 18
        if self.news_back:
            keys = 'You are reading older news.   Page Down, or the wheel, for newer'
        else:
            keys = KEYS_LINE if not fz else FIGHT_KEYS_LINE     # NL-44: the browser copy sets its own (web/main.py)
            if fz and w.fight and w.fight.can_light():
                keys = keys.replace('   L lives', '')            # L has a use of its own then, on its button
            if not fz and w.waiting():                          # 0.18.0
                keys = 'G something to choose   ' + keys.replace('Click or arrows walk', 'Arrows walk')
        scr.blit(self.small.render(keys, True, DIM), (12, top + PANEL - 20))

    def level_words(self):
        w, style = self.w, dict((k, n) for k, n, _ in looks.STYLES).get(self.w.style, '')
        return style if teller(w) and not (w.fight and not w.fight.over) else 'Level %d   %s' % (w.party[0]['Level'], style)

    WHO_ROLLS = {(False, False): "game's dice", (True, False): 'story dice', (True, True): 'own dice'}

    def draw_who_rolls(self, x, y):
        """0.15.11: who rolls the d20s, beside the level. F3 or a click changes it, at any time: it used to be settled on the first page for good."""
        img = self.small.render('F3 ' + self.WHO_ROLLS[bool(self.w.own_dice), bool(self.w.own_fight)], True, GOLD if self.dice_hot((x, y)) else DIM)
        self.screen.blit(img, (x, y))
        return pygame.Rect(x - 3, y - 3, img.get_width() + 6, img.get_height() + 6)

    dice_rect = pygame.Rect(0, 0, 0, 0)

    def dice_hot(self, at):
        return self.dice_rect.topleft == (at[0] - 3, at[1] - 3) and self.dice_rect.collidepoint(self.mouse())

    def change_dice(self):
        w = self.w
        if self.ask_die:
            return
        w.own_dice, w.own_fight = {(False, False): (True, False), (True, False): (True, True)}.get((bool(w.own_dice), bool(w.own_fight)), (False, False))
        self.say([{(False, False): 'From now on the game rolls the dice. F3 again to roll your own.',
                   (True, False): 'From now on you roll your own d20 for the story checks. F3 again to roll it in fights too.',
                   (True, True): 'From now on you roll your own d20 for the story checks and for your four in a fight. F3 again and the game rolls.'}[w.own_dice, w.own_fight]])

    def turn_news(self, d):
        """Older news (1) or newer (-1), a few rows at a time."""
        self.news_back = max(0, self.news_back + 4 * d)

    def box(self, x, y, wd, ht):
        s = pygame.Surface((wd, ht), pygame.SRCALPHA)
        s.fill((14, 12, 20, 235))
        self.screen.blit(s, (x, y))
        pygame.draw.rect(self.screen, GOLD, (x, y, wd, ht), 2)

    class Chose(str):
        """A row that says what the player picked: drawn in a quieter gold."""

    def scene_rows(self):
        """What the scene has to say, in rows: (its own words, what was just said, the replies)."""
        w, wd = self.w, W - 80
        body, said = [], []
        for p in w.scene_text() if not (w.scene['Stage'] == 'after' and w.scene.get('Fought')) else []:   # after a fight, what came of it
            body += pages.lines(self.wrap(p, self.font, wd - 40)) + ['']
        if w.scene['Stage'] == 'pick':
            if w.scene.get('Oil'):                   # K10 s6: the question, under what was just said
                for l in w.scene.get('Said', []):
                    said += pages.lines(self.wrap(l, self.font, wd - 40))
            opts = [('%d  %s' % (i + 1, r)) for i, r in enumerate(w.replies())]
        else:
            for l in w.scene.get('Said', []):
                said += pages.lines(self.wrap(l, self.font, wd - 40))
            opts = ['Space  go on']
            chose = w.scene.get('Chose')
            if chose and said and not w.scene.get('Fought'):         # 0.15.9 (hand-play): "She softens." At what? The reply stands above what came of it
                rows = [self.Chose(l) for l in self.wrap(chose, self.font, wd - 40)]
                if len(body) + len(said) + len(rows) <= (ROWS * TS - 110 - 26) // 24:      # only where the page has room for it
                    said = rows + said
            if said and len(body) + len(said) < (ROWS * TS - 110 - 26) // 24:                # and a breath before "Space  go on"
                said = said + ['']
        return body, said, opts

    def scene_page(self, body, said, opts, stands=0):
        """GEM-523: (the rows to show now, page, how many). One page when everything fits, as ever. If not, the replies stand on the last
        page, and what was just said starts a page of its own: that is where the player is taken."""
        most = ROWS * TS - 40 - 70 - stands
        room = (most - 26 * sum(len(self.wrap(o, self.font, W - 140)) for o in opts)) // 24
        if len(body) + len(said) <= room:
            self.scene_at = None
            return body + said, 0, 1
        first = pages.cut(body, most // 24 - 2, room - 1 if not said else None) if body else []
        got = first + (pages.cut(said, most // 24 - 2, room - 1) if said else [])
        what = (self.w.scene['Id'], self.w.scene['Stage'], bool(self.w.scene.get('Oil')), len(said), len(got))
        if not self.scene_at or self.scene_at[0] != what:
            self.scene_at = [what, len(first) if said else 0, len(got)]
        return got[self.scene_at[1]], self.scene_at[1], len(got)

    def turn_scene(self, d):
        """A page on (1) or back (-1) in a long scene. False when there is no such page: the key means what it always did."""
        at = self.scene_at
        if not at or not self.w.scene or at[0][:2] != (self.w.scene['Id'], self.w.scene['Stage']) or not 0 <= at[1] + d < at[2]:
            return False
        at[1] += d
        return True

    def draw_scene(self):
        w = self.w
        s = w.scenes[w.scene['Id']]
        x, y, wd = 40, 30, W - 80
        body, said, opts = self.scene_rows()
        ht = 70 + 24 * (len(body) + len(said)) + 26 * sum(len(self.wrap(o, self.font, wd - 60)) for o in opts)
        panels = self.scene_panels(w.scene['Id'])                # ART-33: a panel pair above the words, where art exists
        who = None if panels else self.scene_cast()               # GEM-721: no picture for this scene: whoever speaks in it stands on the table
        ph = next((h for h in PANEL_HEIGHTS + (() if panels else TABLE_LOW) if ht + h + 14 <= ROWS * TS - 40), 0) if panels or who is not None else 0   # the words always fit first
        self.plate_up = bool(panels) and not ph and getattr(self, '_plate_seen', None) != w.scene['Id']
        if self.plate_up:                                        # too many words to share the box: the pictures first, large, then the words
            return self.draw_plate(s, panels, x, y, wd)
        stands = TABLE_LOW[-1] + 14 if who and not ph and ht <= ROWS * TS - 40 and not said else 0      # 0.18.1 (Webz): one page, nearly full, and whoever speaks was not drawn: two pages, then, and room to stand
        body, at, many = self.scene_page(body, said, opts, stands)
        more = at < many - 1
        if many > 1:
            ht = ROWS * TS - 40
            if who is not None:                                  # 0.15.9 (hand-play): a page has room under its words; the king said the four endings to an empty box
                used = 46 + 24 * len(body) + (44 if more else 26 + 26 * sum(len(self.wrap(o, self.font, wd - 60)) for o in opts))
                ph = next((h for h in PANEL_HEIGHTS + TABLE_LOW if used + h + 14 <= ROWS * TS - 40), 0)
        self.box(x, y, wd, min(ht + (ph + 14 if ph else 0), ROWS * TS - 40))
        self.screen.blit(self.big.render(s['Name'].upper(), True, GOLD), (x + 20, y + 14))
        if many > 1:
            img = self.small.render('page %d of %d' % (at + 1, many), True, DIM)
            self.screen.blit(img, (x + wd - 20 - img.get_width(), y + 18))
        yy = y + 46
        if ph and who is not None:                               # 0.15.7: and with nobody there, the company by itself (Dexter: Rest In The Dark)
            self.draw_table(pygame.Rect(x + 20, yy, wd - 40, ph), who)
            yy += ph + 14
        elif ph:
            pw = ph * 16 // 9
            gap = 20
            px = x + (wd - (pw * len(panels) + gap * (len(panels) - 1))) // 2
            for raw in panels:
                key = (id(raw), ph)
                if key not in self._panel_scaled:
                    self._panel_scaled[key] = pygame.transform.smoothscale(raw, (pw, ph))
                self.screen.blit(self._panel_scaled[key], (px, yy))
                pygame.draw.rect(self.screen, (18, 14, 20), (px - 2, yy - 2, pw + 4, ph + 4), 2)     # ink
                pygame.draw.rect(self.screen, DIM, (px - 3, yy - 3, pw + 6, ph + 6), 1)             # and the frame's thin line
                px += pw + gap
            yy += ph + 14
        for l in body:
            self.screen.blit(self.font.render(l, True, (196, 164, 96) if isinstance(l, self.Chose) else INK if not l.startswith('[ROLL]') else (150, 200, 240)), (x + 20, yy))
            yy += 24
        self.reply_rects = []
        if more:                                                 # the replies wait on the last page
            self.screen.blit(self.font.render('Space  more below', True, GOLD), (x + 20, y + ROWS * TS - 40 - 36))
            return
        if many > 1:
            yy += 14
        hover = self.mouse()
        for n, o in enumerate(opts):
            top = yy
            rows = self.wrap(o, self.font, wd - 60)
            bar = pygame.Rect(x + 12, top - 2, wd - 24, 26 * len(rows))
            hot = w.scene['Stage'] == 'pick' and bar.collidepoint(hover)
            self.reply_bar(bar, hot)                             # Dexter 12-07: a bar behind the reply under the mouse
            for i, l in enumerate(rows):
                self.screen.blit(self.font.render(('    ' if i else '') + l, True, (255, 244, 214) if hot else GOLD), (x + 20, yy))
                yy += 26
            self.reply_rects.append((pygame.Rect(x + 12, top - 2, wd - 24, yy - top), n))
        if self.dice and any(l.startswith('[ROLL]') for l in said):     # the die the words tell of
            self.draw_dice(x + wd - 44 - (120 if many > 1 else 0), y + 5, 19, many=1, words=False)
        self.scene_low = yy                                      # how far down the words went: the tests hold it inside the box

    def scene_cast(self):
        """Who stands on the table in this scene: whoever its words show here, or the one an interlude is told by."""
        w = self.w
        alone = teller(w)
        if w.scene['Id'] in stand.WALK_IN:
            who = stand.walk_in(w.scene['Id'], w.flags)
            return [p for p in who if p in stand.WHO and w.scene['Id'] != 'ch02:s09'] if w.scene.get('Fought') and w.scene['Stage'] == 'after' else who     # the ones you fought are gone
        who = stand.cast(' '.join(w.scene_text()), w.scene['Id'])
        if alone:
            return [p for p in who if p != alone.get('Look')] or []
        return who

    def token_piece(self, k, t, tall, ring=None):
        """A foe or an ally by the name on the fight board, standing: painted, or drawn on a base."""
        path, tint = stand.of_token(k, t), None
        clerk = t.get('Kind') == 'clerk'
        ally = NPC_LOOKS.get(str(k).lower()) if t['Side'] == 'ally' else None   # Dexter NL-136: Viggo's company as themselves
        img = figure(CLERK if clerk else (ally or (foe_look(k) if t['Side'] != 'ally' else None) or PLAIN), pale=(t['Side'] != 'ally' and not clerk and 'out of the dark' not in str(k)))   # NL-71: Viggo's company stand with you, not pale
        if t['Side'] != 'ally' and ' rat' in ' ' + str(k):          # Dexter NL-137: the undercroft's rats are rats
            img = rat_sprite(('giant', 'second', 'third').index(str(k).split()[1]) if str(k).split()[1:2] and str(k).split()[1] in ('giant', 'second', 'third') else 0)
        if (clerk or ' dun' in str(k)) and not t.get('Down'):   # Dexter NL-77: a clerk's candle, so the ones who will wrap the lamp read at a glance (NL-139: and the duns')
            img = with_candle(img)
        if ' rat' in ' ' + str(k) and path:                      # one painting, three rats
            tint = {'second': (255, 226, 196), 'third': (206, 206, 226)}.get((str(k).split() + ['', ''])[1])
        if not path and t['Side'] != 'ally':
            path, tint = stand.loan(k)
        return stand.piece(path, img, tall, ring, 1.0, tint)

    def person_piece(self, pid, tall, ring=None):
        if pid not in stand.WHO:                                 # not one of the people: somebody from the fight board, at its door
            if folk_look(pid) and 'with the empty' not in pid:
                return stand.piece(stand.painted(*stand.file_names(pid)), figure(folk_look(pid)), tall, ring)
            return self.token_piece(pid, {'Side': 'foe', 'Kind': 'clerk' if pid.startswith('clerk ') else ''}, int(tall * (1.12 if 'guardian' in pid else 1)), ring)
        look = NPC_LOOKS.get('%s@%s' % (pid, self.w.chapter)) or NPC_LOOKS.get(pid, PLAIN)
        path, tint = stand.of_person(pid, self.w.chapter), None
        if not path and pid in stand.LENT and self.w.chapter != 'in07':        # Captain Amory is alive there
            path, tint = stand.loan(pid)
        if pid == 'ninth':                                       # about eight years old: as tall as that
            tall = int(tall * .74)
        elif path and look.get('Build') == 'small':
            tall = int(tall * .85)
        return stand.piece(path, figure(look, pale=(pid == 'fence' or pid == 'amory' and self.w.chapter != 'in07')), tall, ring, 1.0, tint)

    def draw_table(self, r, who, us=None):
        """GEM-721: the table: the place behind, the company on the left, whoever they are talking to on the right, one lamp's light."""
        w, scr = self.w, self.screen
        clip = scr.get_clip()
        scr.set_clip(r)
        inside = stand.BEHIND.get((w.scene or {}).get('Id') or '')
        scr.blit(stand.backdrop(inside or w.m().get('Picture'), r.w, r.h, not inside and any(w.lamp_lit(l) for l in w.m().get('Lamps', []))), r.topleft)
        stand.table(scr, r, self.glow_disc(int(r.h * .8), (92, 66, 30)))
        floor = r.bottom - r.h // 12
        tall = int(r.h * .80)                                    # one height for everybody (Dexter 19:13)
        alone = teller(w)
        ours = []
        if alone:
            ours.append(self.person_piece(alone.get('Look'), tall))
        else:
            for h in (us or w.party)[:4]:
                path = stand.of_hero(h)
                ours.append(stand.piece(path, figure(hero_look(h)), tall, None, stand.SMALL.get(h['Species'], 1.0) if path else 1.0))
        near = int(r.w * .42) if who else r.w // 2 + (len(ours) - 1) * int(r.h * .21)     # with nobody across from them, in the middle
        step = min(int(r.h * .42), (int(r.w * .42) - int(r.h * .2)) // max(1, len(ours) - 1))      # all four in sight, overlapping as they must
        for i in reversed(range(len(ours))):                     # the leader nearest the lamp, and in front
            p = ours[i]
            x = r.x + near - i * step - (0 if len(ours) > 1 else step // 2)
            scr.blit(p[0], (x - p[1], floor - (i % 2) * (r.h // 14) - p[2]))
        apart = min(int(r.h * .55), (int(r.w * .32) - int(r.h * .26)) // max(1, len(who) - 1))     # and all of these in sight too
        for i, pid in enumerate(who):
            p = self.person_piece(pid, tall)
            scr.blit(p[0], (r.x + int(r.w * .68) + i * apart - p[1], floor - (i % 2) * (r.h // 16) - p[2]))
        scr.set_clip(clip)
        pygame.draw.rect(scr, (18, 14, 20), r.inflate(4, 4), 2)
        pygame.draw.rect(scr, DIM, r.inflate(6, 6), 1)

    def person_name(self, pid):
        """What to call somebody: their name once they have told it, or once a scene has; until then, what the eye sees."""
        w = self.w
        name = (stand.WHO.get(pid) or (pid.replace('-', ' ').capitalize(),))[0]
        if name.split()[0] in ('The', 'A') or 'met=%s' % pid in w.flags or self.knows(pid):
            return name
        return ''

    def knows(self, pid):
        word = stand.CALLED.get(pid)
        if not word:
            return False
        said = ' '.join(l.get('Text') or l.get('Kept') or '' for l in self.w.journal.lines) + ' '.join(self.msgs)
        for sid, s in self.w.scenes.items():
            if self.w.cond('scene:' + sid):
                said += ' '.join(s['Text'])
        return bool(re.search(r'\b(?:%s)\b' % word, said)) or self.w.told_before(word)

    def talk_said(self):
        """The last answer in this talk: what the player asked, and every line of what was said to it."""
        at = max([i for i, m in enumerate(self.msgs) if m.startswith('> ')] or [-1])
        got = self.msgs[at + 1:] if at >= 0 else self.msgs[-2:]
        return ('' if at < 0 else self.msgs[at][2:]), [m for m in got if not m.startswith('(Type a word')]

    def draw_talk(self):
        """GEM-721: a talk is held at the table: the person large, the company across from them, the last answer whole, and every word they
        have given you to ask about, to click or to type."""
        w, scr, x, y, wd = self.w, self.screen, 40, 14, W - 80
        pid = w.talking
        ht = ROWS * TS - 28
        self.box(x, y, wd, ht)
        name = self.person_name(pid)
        scr.blit(self.big.render((name or 'A stranger').upper(), True, GOLD), (x + 20, y + 10))
        asked, said = self.talk_said()
        rows = []
        for l in said:
            rows += self.wrap(l, self.font, wd - 40)
        words = w.known_words()
        chips, cx, cy = [], x + 20, 0
        for i, word in enumerate(words):                         # the words to ask about, as many rows as they need
            cw = self.font.size(word)[0] + 22
            if cx + cw > x + wd - 16:
                cx, cy = x + 20, cy + 34
            chips.append((pygame.Rect(cx, cy, cw, 28), word))
            cx += cw + 10
        foot = cy + 34 + 34                                      # the words, and the line you type on
        room = ht - 44 - foot - 24 - 24 * max(2, len(rows)) - (22 if asked else 0)
        high = max(120, min(330, room))
        self.draw_table(pygame.Rect(x + 20, y + 42, wd - 40, high), [pid])
        yy = y + 42 + high + 12
        if asked:
            scr.blit(self.small.render('You ask about: ' + asked, True, DIM), (x + 20, yy))
            yy += 22
        most = max(1, (y + ht - foot - 8 - yy) // 24)
        self.talk_more = max(0, len(rows) - most)
        self.talk_at = max(0, min(getattr(self, 'talk_at', 0), self.talk_more))
        for l in rows[self.talk_at:self.talk_at + most]:
            scr.blit(self.font.render(l, True, INK), (x + 20, yy))
            yy += 24
        if self.talk_more:
            img = self.small.render('the wheel: more' if self.talk_at < self.talk_more else 'the wheel: back', True, GOLD)
            scr.blit(img, (x + wd - 24 - img.get_width(), y + ht - foot - 24))
        top, hover = y + ht - foot, self.mouse()
        self.word_rects = []
        for r, word in chips:
            r = r.move(0, top)
            hot = r.collidepoint(hover)
            pygame.draw.rect(scr, (92, 62, 24) if hot else (44, 36, 34), r)
            pygame.draw.rect(scr, GOLD if hot or word not in self.asked_words() else DIM, r, 1)
            scr.blit(self.font.render(word, True, GOLD if word not in self.asked_words() else DIM), (r.x + 11, r.y + 4))
            self.word_rects.append((r, word))
        scr.blit(self.font.render('> ' + self.typed + ('_' if (self.t // 15) % 2 else ''), True, GOLD), (x + 20, y + ht - 30))
        img = self.small.render('Click a word, or type one and press Enter.   Esc says goodbye', True, DIM)
        scr.blit(img, (x + wd - 20 - img.get_width(), y + ht - 28))

    def asked_words(self):
        """The words already asked in this talk (they stay, and grow quiet)."""
        got = getattr(self, '_asked', None)
        if not got or got[0] != self.w.talking:
            got = self._asked = (self.w.talking, set())
        return got[1]

    def ask_word(self, word):
        """One word put to the person across the table, typed or clicked."""
        w = self.w
        self.asked_words().add(word.strip().upper())
        self.talk_at = 0
        self.say(['> ' + word.upper()] + w.ask(word))

    def draw_plate(self, s, panels, x, y, wd):
        """ART-33: a scene's panels on their own, before its words: a pair side by side, or one large. Space or a click reads on."""
        pw = (wd - 60) // 2 if len(panels) > 1 else wd - 60
        ph = pw * 9 // 16
        self.box(x, y, wd, 46 + ph + 58)
        self.screen.blit(self.big.render(s['Name'].upper(), True, GOLD), (x + 20, y + 14))
        px, yy = x + 20, y + 46
        for raw in panels:
            key = (id(raw), ph)
            if key not in self._panel_scaled:
                self._panel_scaled[key] = pygame.transform.smoothscale(raw, (pw, ph))
            self.screen.blit(self._panel_scaled[key], (px, yy))
            pygame.draw.rect(self.screen, (18, 14, 20), (px - 2, yy - 2, pw + 4, ph + 4), 2)
            pygame.draw.rect(self.screen, DIM, (px - 3, yy - 3, pw + 6, ph + 6), 1)
            px += pw + 20
        self.screen.blit(self.font.render('Space  read on', True, GOLD), (x + 20, yy + ph + 18))
        self.reply_rects = []

    def plate_done(self):
        """The player has looked: on to the scene's words. True if a plate was up (the key or click is used up)."""
        if getattr(self, 'plate_up', False) and self.w.scene:
            self._plate_seen, self.plate_up = self.w.scene['Id'], False
            return True
        return False

    def scene_panels(self, sid):
        """ART-33 (Dexter): up to two comic panels for a scene, from data/story/panels: <ch>-<sNN>_1 and _2 (.webp, .png or .jpg,
        16:9). Read when the scene starts (its first draw); only the scene on screen is kept. None made: an empty list, and the
        scene draws as it always has."""
        if getattr(self, '_panel_sid', None) != sid:
            self._panel_sid, self._panel_raw, self._panel_scaled = sid, [], {}
            stem = sid.replace(':', '-')
            for n in (1, 2):
                for ext in ('.webp', '.png', '.jpg'):
                    path = os.path.join(PANELS, '%s_%d%s' % (stem, n, ext))
                    if os.path.exists(path):
                        try:
                            self._panel_raw.append(pygame.image.load(path).convert())
                        except Exception:
                            pass
                        break
        return self._panel_raw

    def reply_bar(self, rect, hot):
        """The bar behind a reply. Hot (the mouse is on it): a warm fill, a gold edge on the left and a small arrow, so
        the eye knows which reply a click will take. Not hot: a thin rule under it, so the replies read as a list."""
        if not hot:
            pygame.draw.line(self.screen, (52, 44, 40), (rect.x + 8, rect.bottom - 1), (rect.right - 8, rect.bottom - 1), 1)
            return
        s = pygame.Surface(rect.size, pygame.SRCALPHA)
        for i in range(rect.w):                                  # the fill fades to the right
            a = int(150 * (1.0 - 0.75 * i / float(rect.w)))
            pygame.draw.line(s, (120, 78, 24, a), (i, 0), (i, rect.h))
        self.screen.blit(s, rect.topleft)
        pygame.draw.rect(self.screen, GOLD, (rect.x, rect.y, 4, rect.h))
        cy = rect.y + 13
        pygame.draw.polygon(self.screen, (255, 232, 170), [(rect.right - 22, cy - 6), (rect.right - 12, cy), (rect.right - 22, cy + 6)])

    def draw_fight(self):
        """The 7x7 board over the map (K5): lit squares bright, dark squares cold, every token named."""
        w, f, scr = self.w, self.w.fight, self.screen
        if self.c_unsaid and f.hero_turn() and f.power():             # 0.16.0: once a sitting, at the first fight
            self.c_unsaid = False
            self.say(['Each of your four can do one thing of their own in a fight, besides the blow: C, or the button under the board.'])
        cs = 76
        ox, oy = (W - cs * 7) // 2, 30
        self._board_name = None
        weir = (not f.lamp and [str(r) for r in f.rows] == WEIR_ROWS)   # Dexter NL-42: chapter 2's drowned weir is a painted 7x7 board
        clerks = bool(getattr(f, 'flicker', False))                  # Dexter NL-65: chapter 3's clerk's road, the half-wrapped lamp
        under = (not f.lamp and len(f.rows) == 6 and str(f.rows[0]) == UNDERCROFT_TOP)   # Dexter NL-75: chapter 4's undercroft
        doorf = hasattr(f, 'SHOVE_DC')                            # Dexter NL-108: chapter 10's stair to the sixth door
        sqf = hasattr(f, 'SURVIVE')                               # Dexter NL-108: chapter 9's square of the oldest lamp
        eighthf = hasattr(f, 'MIDNIGHT')                         # Dexter NL-114: chapter 11's Eighth at Wickmere Cross (before the Third Gate: both have ROUNDS)
        if eighthf:
            board = self.board_picture('eighth-board.png')
        elif hasattr(f, 'shelves'):                                # Dexter NL-119: chapter 12's Arrears, the grey slope and the king's chair
            board = self.board_picture('arrears-shelves-board.png')
        elif doorf:
            board = self.board_picture('sixth-door-board.png')
        elif sqf:
            board = self.board_picture('oldest-lamp-square-board.png')
        elif clerks:
            board = self.board_picture('clerks-board-torn.png' if getattr(f, 'steady', False) else 'clerks-board.png')
        elif under:                                               # the rats' fight starts three abreast at the far wall: the nest is theirs
            board = self.board_picture('undercroft-board-nest.png' if str(f.rows[1]).count('E') > 1 else 'undercroft-board.png')
        elif len(f.rows) == 7 and str(f.rows[3]) == '~~...~~':   # Dexter NL-98: chapter 8's ford at Coldbrook (the three ford squares)
            board = self.board_picture('coldbrook-ford.png')
        elif [str(r) for r in f.rows] == GREEN_ROWS:             # Dexter NL-125: chapter 1's ring on the green, the game's first fight
            board = self.board_picture('aldersford-green-board.png')
        elif str(f.rows[0]) == CRYPT_TOP:                         # Dexter NL-98: chapter 8's undercroft, the stone table and the Seal
            board = self.board_picture('coldbrook-undercroft.png')
        elif str(f.rows[0]) == ARREARS_TOP:                       # Dexter NL-93: chapter 7's House of Arrears; the hand-lamp set down is painted
            board = self.board_picture('arrears-board.png')
        elif hasattr(f, 'overboard') or str(f.rows[0]) == DECK_TOP:   # Dexter NL-83: chapter 6's deck (NL-80's DeckFight walls the sea); the stern lamp is painted
            board = self.board_picture('patience-deck-board.png')
        elif hasattr(f, 'ROUNDS'):                                # Dexter NL-77: chapter 5's Third Gate, the gatehouse roof; wrapped, the cloth on the lamp
            board = self.board_picture('third-gate-board-wrapped.png' if getattr(f, 'wrapped', False) else 'third-gate-board.png')
        else:
            board = self.board_picture('weir-board.png') if weir else (self.board_picture('cellar-board.png') if (not f.lamp and len(f.rows) == 5) else None)
        deck = hasattr(f, 'overboard') or str(f.rows[0]) == DECK_TOP
        arrears = str(f.rows[0]) == ARREARS_TOP
        cford = len(f.rows) == 7 and str(f.rows[3]) == '~~...~~'
        ccrypt = str(f.rows[0]) == CRYPT_TOP
        greenf = [str(r) for r in f.rows] == GREEN_ROWS             # Dexter NL-125: the green is a full 7x7 board, not an inset
        inset = bool(board) and not greenf and not weir and not clerks and not under and not deck and not arrears and not cford and not ccrypt and not hasattr(f, 'ROUNDS') and not doorf and not sqf
        if inset:                                                 # Dexter 12-07: the cellar is a painted board; its 5x5 floor is the middle
            ox, oy = ox + cs, oy + cs
        self.fight_geom = (ox, oy, cs)
        fx0, fy0 = (ox - cs, oy - cs) if inset else (ox, oy)      # the frame's corner: the board's, not the floor's
        self.box(fx0 - 16, fy0 - 26, cs * 7 + 32, cs * 7 + 84)          # room for two rows of orders under the board (the fight by mouse)
        defend = hasattr(f, 'ROUNDS')                              # NL-71 (K15 s4): the Third Gate, round n of 8
        square = hasattr(f, 'SURVIVE')                             # NL-105 (K19 s5): the square of the oldest lamp, round n of 6
        head = ('THE ARREARS   round %d of %d   %d of 12 shelves stand%s   the dark counts %d' % (f.round, f.ROUNDS, f.shelves_up(), '   %d with nobody beside %s' % (len(f.alone()), 'it' if len(f.alone()) == 1 else 'them') if f.alone() else '', f.tally.points)) if hasattr(f, 'shelves') else ('THE EIGHTH   round %d of %d   %s   the dark counts %d' % (f.round, f.ROUNDS, 'the lamp is LIT' if f.lamp_lit else 'the lamp is DARK: the ring has closed', f.tally.points)) if hasattr(f, 'hero_paid') else ('THE SIXTH DOOR   round %d   pushed back %d   the dark counts %d' % (f.round, f.pushed, f.tally.points)) if hasattr(f, 'SHOVE_DC') else ('THE SQUARE OF THE OLDEST LAMP   round %d of %d   the lamp is OUT   the dark counts %d' % (f.round, f.SURVIVE, f.tally.points)) if square else ('THE THIRD GATE   round %d of %d   the lamp is %s   the dark counts %d' % (f.round, f.ROUNDS, 'LIT' if f.lamp_lit else 'WRAPPED', f.tally.points)) if defend else '%s   round %d   the dark counts %d' % ("THE CLERK'S ROAD" if clerks else 'THE UNDERCROFT' if under else 'THE PATIENCE' if deck else 'THE HOUSE OF ARREARS' if arrears else 'THE FORD AT COLDBROOK' if cford else 'THE UNDERCROFT AT COLDBROOK' if ccrypt else ('THE RING ON THE GREEN' if f.lamp else ('THE DROWNED WEIR' if weir else 'THE OIL CELLAR')), f.round, f.tally.points)
        rows, name = [], True                                     # 0.15.7: on a card beside the board; over it the back row's heads stood on the words
        for part in head.split('   '):
            rows += [(l, GOLD if name else INK) for l in self.wrap(part[:1].upper() + part[1:], self.font if name else self.small, fx0 - 16 - 10 - 10 - 24)]
            name = False
        self.box(10, fy0 - 26, fx0 - 16 - 10 - 10, 22 * len(rows) + 20)
        for i, (l, ink) in enumerate(rows):
            scr.blit((self.font if ink == GOLD else self.small).render(l, True, ink), (22, fy0 - 14 + 22 * i))
        if board:
            scr.blit(board, (fx0, fy0))
        kinds = {'#': 'wall', '~': 'marsh', 'L': 'cobble', '.': 'grass', 'P': 'grass', 'E': 'grass'}
        shade = pygame.Surface((cs, cs), pygame.SRCALPHA)
        cur = f.current() if f.hero_turn() else None
        for y, row in enumerate(f.rows):
            if board and oy + y * cs >= fy0 + board.get_height():    # 0.15.5: the Arrears' eighth row is a wall below the picture; its dark lay over the panel
                break
            for x, c in enumerate(row):
                if not board:
                    key = (kinds.get(c, 'grass'), x, y, cs)                 # OPT-01 (NetRunner): each square's ground drawn once, not every frame
                    img = _FIGHT_TILES.get(key)
                    if img is None:
                        if len(_FIGHT_TILES) > 4096:
                            _FIGHT_TILES.clear()
                        img = _FIGHT_TILES[key] = pygame.transform.scale(tile(kinds.get(c, 'grass'), x, y), (cs, cs))
                    scr.blit(img, (ox + x * cs, oy + y * cs))
                if not f.lit(x, y):
                    shade.fill((8, 12, 30, 105 if board else 170))  # Doc: the dark over a picture is 105
                    scr.blit(shade, (ox + x * cs, oy + y * cs))
                elif weir:                                          # Dexter NL-42 hand-play: the night river is dark already; the hand-lamp's squares get warm
                    shade.fill((255, 196, 110, 46))
                    scr.blit(shade, (ox + x * cs, oy + y * cs))
                if not board:
                    pygame.draw.rect(scr, (40, 40, 50), (ox + x * cs, oy + y * cs, cs, cs), 1)
                if c == '~' and not sqf:                             # ART-08: water squares move (the square's ~ is broken paving, NL-108) (only just, in the dark)
                    self.glints(ox + x * cs, oy + y * cs, cs, 4, ('fight', x, y), dim=not f.lit(x, y))
        area = (fx0, fy0, cs * 7, board.get_height() if board else cs * len(f.rows))   # ART-02: painted lights on the picture's squares, the great lamp on the floor's; never past the board
        solid = solid_of(f.rows)                                    # ART-09: the board's walls, for shadows
        if board and self._board_name:
            self.lay_light(fx0, fy0, cs, self.board_lights(self._board_name), area, solid if (fx0, fy0) == (ox, oy) else set((x + 1, y + 1) for x, y in solid))
        if hasattr(f, 'shelves'):                                               # NL-114: the twelve shelves, standing or over, and the king (no art yet)
            for (sx, sy), up in f.shelves.items():                              # Dexter NL-119: a shelf of folded lines, standing or over
                spr = shelf_sprite(up, (sx * 7 + sy * 3) % 4, cs)
                scr.blit(spr, (ox + sx * cs, oy + sy * cs + cs - spr.get_height()))
            if f.king:                                                          # the king, a clerk who was told he would be a king, by his chair
                p = stand.piece(stand.of_person('king'), figure(NPC_LOOKS['king']), STAND)     # NL-135: the same king as on the map
                scr.blit(p[0], (ox + f.king[0] * cs + cs // 2 - p[1], oy + f.king[1] * cs + cs - 4 - p[2]))
        if f.lamp and f.lamp_lit and not deck and not arrears:
            self.lay_light(ox, oy, cs, [{'X': f.lamp[0], 'Y': f.lamp[1], 'R': 2.6, 'Colour': (120, 86, 34)}], area, solid)
        if f.lamp and not deck and not arrears:                                   # the cellar has no great lamp (K10); NL-83: the Patience's stern lamp is an ordinary one, painted
            lx, ly = f.lamp
            bx, by = ox + lx * cs, oy + ly * cs
            stone, _ = stand.base(cs * 3 // 4)                      # GEM-721: the lamp stands on the table as the figures do
            scr.blit(stone, (bx + (cs - stone.get_width()) // 2, by + cs - stone.get_height() - 1))
            spr = lamp_sprite(f.lamp_lit, (self.t // 9) % 2, 2)     # ART-04: the same lamp as on the map, x2 to stand in its square
            scr.blit(spr, (bx + (cs - spr.get_width()) // 2, by + cs - spr.get_height() - 14))
        if not hasattr(self, '_slide') or getattr(self, '_slide_fight', None) is not f:
            self._slide, self._slide_fight = {}, f                   # ART-08: where each token was, so a move slides
        rims = []                                                   # ART-09: the lights a figure can catch, in floor squares
        if f.lamp and f.lamp_lit and not deck and not arrears:
            rims.append((f.lamp[0] + 0.5, f.lamp[1] + 0.5, 2.6 * FILL_REACH, (150, 110, 50)))
        if board and self._board_name:
            dxy = 0 if (fx0, fy0) == (ox, oy) else 1                  # a picture's lights are counted from its own corner
            rims += [(L['X'] + 0.5 - dxy, L['Y'] + 0.5 - dxy, L.get('R', 2.2) * FILL_REACH, tuple(min(255, int(c * 1.4)) for c in L.get('Colour', (110, 76, 30))))
                     for L in self.board_lights(self._board_name) if not L.get('Cold')]
        for x, y in (f.goal_squares() if not f.over else ()):        # 0.15.9: the bank, the master's door: two gold corners on every square the goal speaks of
            bx, by = ox + x * cs + 5, oy + y * cs + 5
            e, n = cs - 11, 14
            for pts in (((bx, by + n), (bx, by), (bx + n, by)), ((bx + e - n, by + e), (bx + e, by + e), (bx + e, by + e - n))):
                pygame.draw.lines(scr, (20, 16, 12), False, pts, 5)
                pygame.draw.lines(scr, GOLD, False, pts, 2)
        for x, y in (f.reach() if cur and not f.over else ()):      # 0.15.8: a dot where a foot could stand: every square the hero can still get to
            pygame.draw.circle(scr, (20, 16, 12), (ox + x * cs + cs // 2, oy + y * cs + cs * 11 // 20), 5)          # 0.15.9: a little higher, clear of the head of whoever stands in front
            pygame.draw.circle(scr, GOLD, (ox + x * cs + cs // 2, oy + y * cs + cs * 11 // 20), 3)
        for k, t in sorted(f.b.tokens.items(), key=lambda kt: (kt[1]['Down'] is False or not kt[1]['Down'], kt[1]['Y'])):     # GEM-721: the fallen first, then the far row to the near
            if t['Down'] and t['Side'] != 'party' and t['Hp'] > 0:   # 0.15.9 (hand-play, the Third Gate): one that remembered something and left was lying there with all its hit points
                continue
            tx, ty = ox + t['X'] * cs, oy + t['Y'] * cs
            was = self._slide.get(k)
            if was is None or was[2:4] != (t['X'], t['Y']):
                self._slide[k] = (was[2] if was else t['X'], was[3] if was else t['Y'], t['X'], t['Y'], self.t)
            sx0, sy0, _, _, st0 = self._slide[k]
            u = min(1.0, (self.t - st0) / 6.0)                        # six frames from the old square to the new
            if u < 1.0:
                tx, ty = int(ox + (sx0 + (t['X'] - sx0) * u) * cs), int(oy + (sy0 + (t['Y'] - sy0) * u) * cs)
            if t['Side'] == 'party':
                i = next(j for j, h in enumerate(w.party) if h['Name'] == k)
                img = figure(hero_look(w.party[i]))
                path, small = stand.of_hero(w.party[i]), stand.SMALL.get(w.party[i]['Species'], 1.0)
                p = stand.piece(path, img, STAND, stand.RINGS['party'] if k == cur else None, small if path else 1.0)     # the drawn short folk are drawn short
            else:
                p = self.token_piece(k, t, int(STAND * (1.22 if 'guardian' in k else 1)), stand.RINGS['party'] if k == cur else None)      # 0.15.9: "larger than the rest"
            img, px_, py_ = p
            if t['Down'] and t.get('Climbing'):                      # 0.15.9 (hand-play, the Patience): who is on the ladder looks over the rail; they lay there like the dead
                img = img.subsurface((0, 0, img.get_width(), max(1, int(img.get_height() * .45))))
                py_ = img.get_height() + 4
            elif t['Down']:
                img = stand.fallen(p, cs - 4)
                px_, py_ = img.get_width() // 2, img.get_height()
            ddx = ddy = 0
            for x in getattr(self, 'fx', []):                    # Dexter 12-07: the attack frames
                if x['T0'] <= self.t < x['T0'] + SWING and x['Who'] in f.b.tokens and x['At'] in f.b.tokens:
                    a_, b_ = f.b.tokens[x['Who']], f.b.tokens[x['At']]
                    fr = swing_frame((self.t - x['T0']) / float(SWING), (a_['X'], a_['Y']), (b_['X'], b_['Y']), cs, x['Hit'])
                    if x['Who'] == k:
                        ddx, ddy = fr['Lunge']
                    if x['At'] == k:
                        ddx += fr['Shake']
                        if fr['Flash'] > 0:
                            img = img.copy()
                            v_ = int(200 * fr['Flash'])
                            img.fill((v_, v_, v_, 0), special_flags=pygame.BLEND_RGBA_ADD)
            if not t['Down'] and rims:                                # ART-09: the side of a figure that faces a lamp catches it
                img = self.rim_lit(img, t['X'], t['Y'], rims, solid)
            hop = int(9 * math.sin(math.pi * u)) if u < 1.0 and not t['Down'] else 0      # GEM-721: a piece moved by hand is lifted a little
            if k == cur:
                pygame.draw.rect(scr, GOLD, (tx + 1, ty + 1, cs - 2, cs - 2), 3)
            scr.blit(img, (tx + cs // 2 - px_ + ddx, ty + cs - 5 - py_ + ddy - hop))
            bar = int((cs - 26) * t['Hp'] / max(1, t['Max']))         # on the base's edge; a nearer figure's head may stand before it
            pygame.draw.rect(scr, (18, 12, 16), (tx + 12, ty + cs - 9, cs - 24, 7))
            pygame.draw.rect(scr, (90, 30, 30), (tx + 13, ty + cs - 8, cs - 26, 5))
            pygame.draw.rect(scr, (110, 200, 110) if t['Side'] in ('party', 'ally') else (190, 200, 226), (tx + 13, ty + cs - 8, bar, 5))
        if self.dice:                                                # the dice of this turn, on a tray beside the board
            left = fx0 + cs * 7 + 26
            self.box(left, fy0 - 26, W - 10 - left, 104 * len(self.dice) + 14)
            self.draw_dice((left + W - 10) // 2, fy0 - 16, 30)
        want = self.choosing_now()                                   # 0.16.0: whom an ability can go to, and whom C gives it to
        if want and want['Of']:
            best = f.best_of(want)
            for k in want['Who']:
                t = f.tok(k)
                bx, by = ox + t['X'] * cs, oy + t['Y'] * cs
                pygame.draw.rect(scr, (110, 200, 110), (bx + 3, by + 3, cs - 6, cs - 6), 4 if k == best else 2)
            hov = f.b.at(*(self.fight_square(self.mouse()) or (-1, -1)))
            hit = f.takes_in(want, hov if hov in want['Who'] else best)
            for k in hit if len(hit) > 1 else ():                  # 0.18.0: who else is on the breath's line, or stands round about
                t = f.tok(k)
                pygame.draw.rect(scr, (232, 150, 70), (ox + t['X'] * cs + 9, oy + t['Y'] * cs + 9, cs - 18, cs - 18), 2)
            t = f.tok(best)
            ax, ay = ox + t['X'] * cs + cs // 2, oy + t['Y'] * cs - (0 if t['Down'] else 30) - (self.t // 12) % 3
            pygame.draw.polygon(scr, (20, 16, 12), [(ax - 9, ay - 8), (ax + 9, ay - 8), (ax, ay + 5)])
            pygame.draw.polygon(scr, (110, 200, 110), [(ax - 6, ay - 6), (ax + 6, ay - 6), (ax, ay + 2)])
        for k, t in f.b.tokens.items():                              # what an ability has left on somebody
            tag = None if t['Down'] else self.power_tag(t)
            if tag:
                img = self.small.render(tag, True, GOLD)
                bx, by = ox + t['X'] * cs + 4, oy + t['Y'] * cs + 3
                pygame.draw.rect(scr, (22, 18, 26), (bx, by, img.get_width() + 6, img.get_height() + 1))
                scr.blit(img, (bx + 3, by))
        aims = f.targets() if cur and not f.acted and not f.over and not want else []
        if aims:                                                     # 0.15.9 (hand-play): with two in reach, whom A strikes: the weakest, and now it is shown
            a = f.tok(self.pointed(aims) or f.aim(aims))
            ax, ay = ox + a['X'] * cs + cs // 2, oy + a['Y'] * cs - 30 - (self.t // 12) % 3
            pygame.draw.polygon(scr, (20, 16, 12), [(ax - 9, ay - 8), (ax + 9, ay - 8), (ax, ay + 5)])
            pygame.draw.polygon(scr, (232, 96, 74), [(ax - 6, ay - 6), (ax + 6, ay - 6), (ax, ay + 2)])
        if greenf and not f.over:                                    # 0.18.5 (P1_GEM-735): first fight 1-line dual-win objective banner at top of 7x7 board
            if not hasattr(self, 'banner_font'):
                self.banner_font = letters.font(13)
            banner = "Two ways to win: beat the owed dead, or move one hero beside the dark lamp (L) and Light it (costs 1 chosen memory, clears the Dark's count)."
            b_img = self.banner_font.render(banner, True, GOLD)
            br = pygame.Rect(fx0 - 14, fy0 - 24, cs * 7 + 28, 22)
            pygame.draw.rect(scr, (28, 22, 34), br, border_radius=4)
            pygame.draw.rect(scr, GOLD, br, 1, border_radius=4)
            scr.blit(b_img, (br.centerx - b_img.get_width() // 2, br.y + (br.h - b_img.get_height()) // 2))
        self.name_tag(ox, oy, cs)
        for x in getattr(self, 'fx', []):                        # blades, bolts and misses go over every token
            if x['T0'] <= self.t < x['T0'] + SWING and x['Who'] in f.b.tokens and x['At'] in f.b.tokens:
                a_, b_ = f.b.tokens[x['Who']], f.b.tokens[x['At']]
                fr = swing_frame((self.t - x['T0']) / float(SWING), (a_['X'], a_['Y']), (b_['X'], b_['Y']), cs, x['Hit'])
                acx, acy = ox + a_['X'] * cs + cs // 2, oy + a_['Y'] * cs + cs // 2
                bcx, bcy = ox + b_['X'] * cs + cs // 2, oy + b_['Y'] * cs + cs // 2
                cold = a_['Side'] != 'party'
                if fr['Slash']:
                    (x0, y0), (x1, y1) = fr['Slash']
                    pygame.draw.line(scr, (170, 200, 230) if cold else (255, 250, 230), (bcx + x0, bcy + y0), (bcx + x1, bcy + y1), 5)
                    pygame.draw.line(scr, (255, 255, 255), (bcx + x1 - 3, bcy + y1 - 3), (bcx + x1, bcy + y1), 3)
                if fr['Bolt']:
                    px_, py_ = acx + fr['Bolt'][0], acy + fr['Bolt'][1]
                    fire = 'bolt' in (a_.get('Attack') or ('',))[0]
                    pygame.draw.circle(scr, (255, 150, 60) if fire else (236, 220, 170), (px_, py_), 6 if fire else 3)
                    pygame.draw.line(scr, (255, 220, 120) if fire else (150, 120, 80), (px_, py_),
                                     (px_ - (bcx - acx) // 6, py_ - (bcy - acy) // 6), 3 if fire else 2)
                if fr['Whiff']:
                    pygame.draw.arc(scr, (150, 150, 160), (bcx - cs // 2 + 6, bcy - cs // 2 + 6, cs - 12, cs - 12), 0.4, 1.6, 2)
        y = fy0 + cs * 7 + 4
        self.fight_buttons = []
        if cur:
            t = f.tok(cur)
            hov, near = self.fight_square(self.mouse()), f.reach()
            if hov and hov != (t['X'], t['Y']):                # the fight by mouse: what a click here would do
                foe = f.b.at(*hov)
                if foe and not f.acted and f.tok(foe)['Side'] == 'foe' and (foe in f.targets() or self.up_to(foe)):
                    pygame.draw.rect(scr, (230, 90, 70), (ox + hov[0] * cs + 2, oy + hov[1] * cs + 2, cs - 4, cs - 4), 3)
                elif hov in near or (f.lamp and hov == tuple(f.lamp) and f.can_light()):
                    pygame.draw.rect(scr, GOLD, (ox + hov[0] * cs + 2, oy + hov[1] * cs + 2, cs - 4, cs - 4), 1)
            bits = [('%s: %d of %d moves' % (t['Name'], fight_speed() - f.moved, fight_speed()), None)]
            if f.targets() and not f.acted:
                bits.append(('A attack (%s)' % t['Attack'][0], 'attack'))
            elif not f.acted and self.up_to():                     # 0.15.9
                bits.append(('A walk up and strike (%s)' % t['Attack'][0], 'attack'))
            p = f.power()                                      # 0.16.0
            if p:
                bits.append(('C %s%s' % (p['Name'], ' (%s)' % p['Often'].split(' of ')[0] if p['Name'] == 'Lay on Hands' and not p['Why'] else ''), 'power'))
            offs = {'power': p} if p and p['Why'] else {}
            tips = {'power': p}
            for key in 'VB':                                   # 0.18.0
                g = f.gift(key)
                if g:
                    bits.append(('%s %s' % (key, g['Name']), key))
                    tips[key] = g
                    if g['Why']:
                        offs[key] = g
            if f.can_light():
                bits.append(('L set the shelf back on its feet: %s DC %d' % (fight_mod.shelf_parts(t['Hero'])[1], f.RIGHT_DC) if hasattr(f, 'shelves') else   # NL-114 (K22 s3)
                             'L "Let me." Pay in %s place: one memory' % ('Oswin\'s' if f.OLD[:5] == 'Oswin' else 'the old man\'s') if hasattr(f, 'hero_paid') else   # NL-112 (K21 s3)
                             'L push a guard %s: Athletics DC %d' % ('out of the door' if f.out_with() else 'three squares back', f.SHOVE_DC) if hasattr(f, 'SHOVE_DC') else   # NL-106 (K20 s4)
                             'L say the lamp\'s words: no price; he steps aside' if getattr(f, 'words', False) else   # K14 s3 (PX-92, Shakespeare 14:22; was Dexter's stand-in)
                             'L tear the cloth away: Athletics DC 12, no price' if (getattr(f, 'flicker', False) or hasattr(f, 'ROUNDS')) else   # NL-71: K13 and K15, the cloth costs nothing
                             'L say "Enough": it costs nothing, and they stop' if getattr(f, 'parley', False) else   # 0.18.2 (hand-play): it said that a lamp would be lit, at a ford
                             'L light the lamp: it will take a memory [choose which]', 'light'))
            bits.append(('Space end turn', 'end'))
            x = fx0 - 8
            if len(self.order_rows(bits, cs * 7 + 16)) > 2:    # 0.16.0 (hand-play, the Sixth Door): the third row was under the panel
                bits = [(re.sub(r'(: .*| \[.*| It will take.*)$', '', t) if c == 'light' else t, c) for t, c in bits]      # 0.18.0
            if len(self.order_rows(bits, cs * 7 + 16)) > 2:
                bits = [(re.sub(r' \([^)]*\)$', '', t) if c in ('attack', 'power') else t.replace(' moves', '') if not c else t, c) for t, c in bits]
            for text, cmd in bits:                             # each order is a word you can click
                off = cmd in offs
                img = self.small.render(text, True, DIM if off else GOLD)
                if x + img.get_width() > fx0 + cs * 7 + 8 and x > fx0 - 8:      # no room on this row: the next
                    x, y = fx0 - 8, y + 24
                scr.blit(img, (x, y))
                if cmd:
                    r = pygame.Rect(x - 4, y - 3, img.get_width() + 8, img.get_height() + 6)
                    pygame.draw.rect(scr, (GOLD if not off else (70, 66, 60)), r, 1)
                    self.fight_buttons.append((r, cmd))
                    if tips.get(cmd) and r.collidepoint(self.mouse()):
                        g = tips[cmd]
                        self.tag([g['Name'] + ', ' + g['Often']] + self.wrap(g['Says'], self.small, 300) + (self.wrap(g['Why'], self.small, 300) if off else []), r.centerx, r.top - 4)
                x += img.get_width() + 22

    def order_rows(self, bits, wide):
        """The orders under the board as they fall into rows of that width."""
        rows, x = [[]], 0
        for t, c in bits:
            w = self.small.size(t)[0]
            if x + w > wide and rows[-1]:
                rows.append([])
                x = 0
            rows[-1].append(t)
            x += w + 22
        return rows

    def name_tag(self, ox, oy, cs):
        """GEM-721: the figure under the mouse says who it is, and Shakespeare's line for it when there is one."""
        at = self.fight_square(self.mouse())
        f = self.w.fight
        here = [t for k, t in f.b.tokens.items() if at == (t['X'], t['Y'])] if at else []
        t = next((t for t in here if not t['Down']), None) or next((t for t in here if t['Side'] == 'party' and not t.get('Overboard')), None)
        if not t:
            return
        name = t['Name'][:1].upper() + t['Name'][1:]
        rows = [name, 'Down' if t['Down'] else '%d of %d hit points%s' % (t['Hp'], t['Max'], ', and %d for this fight' % t['Extra'] if t.get('Extra') else '')] + self.wrap(stand.line_for(stand.file_names(t['Name'])), self.small, 260)      # 0.16.0: how they are, for whoever is about to mend them
        rows += [r for l in self.power_words(t) for r in self.wrap(l, self.small, 260)]
        self.tag([l for l in rows if l], ox + at[0] * cs + cs // 2, oy + at[1] * cs - 28)

    @staticmethod
    def power_tag(t):
        """The short word over a figure an ability is at work on."""
        return ('rage' if t.get('Rage') else '+d%d' % t.get('LentDie', 6) if t.get('Lent') else 'down' if t.get('Prone') else 'held' if t.get('HeldBy') else 'marked' if t.get('Mark') else
                {'Flurry': '+1 blow', 'Sneak Attack': 'sneak'}.get(t.get('Armed')) or ('+1d10' if t.get('Giant') else 'twice' if t.get('Again') else 'sacred' if t.get('Sacred') else None))

    def power_words(self, t):
        """The same, in full, for whoever points at it."""
        out = []
        if t.get('Rage'):
            out.append('Raging: +2 damage, and half from every blow.')
        if t.get('Lent'):
            out.append('A d%d from %s goes on the next d20.' % (t.get('LentDie', 6), t['Lent']))
        for k, line in (('Giant', '1d10 more, on the next blow that lands.'), ('Again', 'The next roll that fails is thrown again.'), ('Sacred', 'Charisma goes on every roll to hit.'), ('Prone', 'Down: blows from the next square get two dice.')):
            if t.get(k) and not t['Down']:
                out.append(line)
        if t.get('HeldBy') and not t['Down']:
            out.append('Held by %s: it cannot walk.' % t['Held'])
        if t.get('Mark') and not t['Down']:
            out.append('%s\'s blows do 1d6 more to it.' % t['Mark'])
        if t.get('Armed'):
            out.append('One more blow, at the next strike.' if t['Armed'] == 'Flurry' else '1d6 more, on the next blow that lands with a friend beside the foe.')
        return out

    def tag(self, rows, cx, bottom):
        """A small dark label over a point: the first row in gold."""
        wide = max(self.small.size(l)[0] for l in rows) + 14
        x = max(4, min(W - wide - 4, cx - wide // 2))
        y = max(2, bottom - 6 - 18 * len(rows))
        pygame.draw.rect(self.screen, (22, 18, 26), (x, y, wide, 18 * len(rows) + 6))
        pygame.draw.rect(self.screen, DIM, (x, y, wide, 18 * len(rows) + 6), 1)
        for i, l in enumerate(rows):
            self.screen.blit(self.small.render(l, True, GOLD if not i else INK), (x + 7, y + 3 + i * 18))

    def fight_square(self, pos):
        """The board square under a window point, or None."""
        if not self.fight_geom or not self.w.fight:
            return None
        ox, oy, cs = self.fight_geom
        x, y = (pos[0] - ox) // cs, (pos[1] - oy) // cs
        rows = self.w.fight.rows
        return (x, y) if 0 <= y < len(rows) and 0 <= x < len(rows[0]) and pos[0] >= ox and pos[1] >= oy else None

    def click_fight(self, pos):
        """The fight by mouse (Doc 16:02; NetRunner): click a foe in reach to attack it, an empty square to walk there,
        the lamp to light it, your own square or 'end turn' to end the turn. Every click is a key's order."""
        w, f = self.w, self.w.fight
        if not f or f.over or not f.hero_turn():
            return
        was = f.current()
        order = next((cmd for r, cmd in self.fight_buttons if r.collidepoint(pos)), None)
        sq = self.fight_square(pos)
        me = f.tok(was)
        want = self.choosing_now()                              # 0.16.0: C has asked for whom
        if want and sq and not order:
            here = next((k for k in want['Who'] if sq == (f.tok(k)['X'], f.tok(k)['Y'])), None)
            if here and want['Of']:
                return self.power_key(here, want['On'])
            self.choosing = None
            if want['Of']:
                return self.say(['%s is put away: nobody it can go to was there. %s opens it again.' % (want['Name'], want['On'])])
        if not order and sq:
            who = f.b.at(*sq)
            if sq == (me['X'], me['Y']):
                return self.end_turn(soft=True)
            elif who and f.tok(who)['Side'] != 'party':
                if f.acted:
                    return self.say(['%s has struck already this turn.' % me['Name']])
                if who not in f.targets() and self.walk_and_strike(who):         # 0.15.9: she walks up to him, and strikes
                    return
                if who in f.near_enough() and who not in f.targets():
                    return self.say(['There is a wall between %s and %s.' % (me['Name'], f.tok(who)['Name'])])
                if who not in f.targets():
                    return self.say(['%s is out of reach of %s\'s %s.' % (f.tok(who)['Name'], me['Name'], me['Attack'][0])])
                self.hero_says(was, 'Order')
                return self.strike(who)
            elif f.lamp and sq == tuple(f.lamp):
                order = 'light' if f.can_light() else None
                if not order:
                    return self.say(['%s must stand beside the lamp to say the words.' % me['Name']])
            elif who:
                return
            else:
                steps = f.path(*sq)
                if not steps:
                    return self.say(['No way there.'])
                if f.far(*sq) > fight_speed() - f.moved:         # 0.15.8: she used to set off the long way round and stop somewhere nobody chose
                    return self.say(['Too far for %s this turn: %d moves away, and %d left. The dots show how far.' % (me['Name'], f.far(*sq), fight_speed() - f.moved)])
                for dx, dy in steps:
                    if self.order('step', dx, dy):              # out of movement, or something in the way, or a die to roll
                        break
                return
        if order in ('power', 'V', 'B'):
            return self.power_key(key='C' if order == 'power' else order)
        self.choosing = None
        if order == 'attack':
            self.attack_key(was)
        elif order == 'light':
            self.order('light')
        elif order == 'end':
            self.end_turn()

    def draw_choose(self):
        """The lamp's price (bible 4.3): the player picks the line; it is shown, then it is gone."""
        w = self.w
        ch = w.price_choices()
        x, y, wd = 50, 30, W - 100
        kind = ch[0].get('Kind') if ch else 'memory'
        title, lead = 'THE PRICE', ('There is only one thing it can take.' if len(ch) == 1 else
                                    'The lamp takes one thing you remember. Pick it gladly and it hurts less. It is shown once, then gone.')
        if kind == 'memory' and w.scene.get('EighthOwed'):          # 0.16.0 (hand-play): Hafren said it, and the first line on the page was Brogan's
            lead = '%s said "Let me." %s' % (w.payer(), lead if any(l['Who'] == w.payer() for l in ch) else 'They have no memory of their own left to pay with, so it takes one that any of you keep. It is shown once, then gone.')
        if kind != 'memory' and w.scene.get('Said'):               # 0.15.5: the crown, a shelf, the Scale and the Bell ask their own question; the lamp's words stood here
            lead = w.scene['Said'][-1]
            if kind in ('hero', 'shelf', 'again'):
                title = (w.scenes.get(w.scene['Id'], {}).get('Name') or title).upper()
            if w.scene.get('ChooseTaker') is not None:             # 0.16.0
                title = {'BURN-THREAD': 'THE SCALE', 'MARK-THREAD': 'THE BELL', 'YEARS-GIVEN': 'THE ROD'}.get(w.relic(w.scenes[w.scene['Id']]['Replies'][w.scene['ChooseTaker']]['Leads'])[0], title)

        def words(i, l):
            who = '%s: ' % l['Who'] if kind == 'memory' and l['Who'] != 'party' else ''
            return self.wrap('%d  %s%s' % (i + 1, who, 'The promise ' + l['Text'] if l['Text'].startswith('to ') else l['Text'][:1].upper() + l['Text'][1:]), self.font, wd - 50)
        head = self.wrap(lead, self.small, wd - 40)
        rows = sum((words(i, l) for i, l in enumerate(ch[:9])), [])
        ht = 92 + 18 * len(head) + 26 * len(rows)
        asked = w.payer() if kind == 'memory' else (ch[0].get('Who') if ch else None)
        pays = [h for h in w.party if kind == 'hero' or h['Name'] == asked] or list(w.party)      # 0.15.9: who it is asked of stands by the light
        ph = 0 if teller(w) else next((h for h in PANEL_HEIGHTS if ht + h + 10 <= ROWS * TS - 40), 0)
        self.box(x, y, wd, ht + (ph + 10 if ph else 0))
        if ph:
            self.draw_table(pygame.Rect(x + 20, y + ht - 8, wd - 40, ph), [], pays)
        self.screen.blit(self.big.render(title, True, GOLD), (x + 20, y + 14))
        yy = y + 46
        for row in head:
            self.screen.blit(self.small.render(row, True, INK), (x + 20, yy))
            yy += 18
        yy += 12
        self.price_rects = []
        hover = self.mouse()
        for i, l in enumerate(ch[:9]):                             # the same rows, one choice at a time, so each can be clicked
            mine = words(i, l)
            r = pygame.Rect(x + 12, yy - 2, wd - 24, 26 * len(mine))
            for row in mine:
                self.screen.blit(self.font.render(row, True, (255, 232, 170) if r.collidepoint(hover) else GOLD), (x + 20, yy))
                yy += 26
            self.price_rects.append((r, i))
        self.scene_low = yy

    def paged(self, rows, room):
        """GEM-523: the page of rows that is open, for the journal and the lives. They open at the newest."""
        got = pages.cut(rows, room)
        self.page_n = len(got)
        at = self.page_n - 1 if self.page_at is None else max(0, min(self.page_n - 1, self.page_at))
        self.page_at = None if at == self.page_n - 1 else at
        return got[at], at

    def turn_page(self, d):
        at = self.page_n - 1 if self.page_at is None else self.page_at
        self.page_at = max(0, min(self.page_n - 1, at + d))

    def open_page(self, journal=False, life=None):
        self.journal_open, self.life_open, self.page_at, self.page_n = journal, life, 0 if journal == PACK else None, 1     # the journal and the lives open at the newest

    def whose_page(self):
        """The life that L opens: in a fight, of whoever's turn it is."""
        f = self.w.fight
        name = f.current() if f and f.hero_turn() else None
        return next((i for i, h in enumerate(self.w.party) if h['Name'] == name), 0)

    def page_bar(self, x, y, wd, at, words):
        """The foot of a page: earlier, later, close, each a word to click, and the keys."""
        hover = self.mouse()
        xx = x + 20
        for text, cmd, there in (('< Earlier', 'back', at > 0), ('Later >', 'on', at < self.page_n - 1), ('Close', 'close', True)):
            if self.page_n < 2 and cmd != 'close':
                continue
            img = self.small.render(text, True, GOLD if there else (92, 88, 82))
            r = pygame.Rect(xx - 8, y - 5, img.get_width() + 16, 25)
            if there and r.collidepoint(hover):
                pygame.draw.rect(self.screen, (70, 52, 26), r, border_radius=6)
            pygame.draw.rect(self.screen, GOLD if there else (70, 66, 60), r, 1, border_radius=6)
            self.screen.blit(img, (xx, y))
            if there:
                self.page_rects.append((r, cmd))
            xx = r.right + 18
        img = self.small.render(('Page %d of %d.   ' % (at + 1, self.page_n) if self.page_n > 1 else '') + words, True, DIM)
        self.screen.blit(img, (x + wd - 20 - img.get_width(), y))

    def draw_journal(self):
        w = self.w
        x, y, wd = 60, 24, W - 120
        rows = []
        for l in w.journal.lines:
            text = ('%s: ' % l['Who'] if l['Who'] != 'party' else '') + (l['Text'] if not l['Gone'] else '. . .  (something here is gone)')
            rows += [(ll if not i else pages.On('     ' + ll), DIM if l['Gone'] else INK) for i, ll in enumerate(self.wrap(text, self.small, wd - 70))]
        most = ROWS * TS - 48
        shown, at = self.paged(rows, (most - 44 - 46) // 22)
        self.page_rects = []
        self.box(x, y, wd, most if self.page_n > 1 else min(most, 100 + 22 * len(shown)))
        self.screen.blit(self.big.render('THE JOURNAL', True, GOLD), (x + 20, y + 12))
        yy = y + 44
        for l, col in [r for r in shown if r]:
            self.screen.blit(self.small.render(l, True, col), (x + 20, yy))
            yy += 22
        self.page_bar(x, (y + most if self.page_n > 1 else yy + 34) - 30, wd, at, 'Left and Right turn   J or Esc close' if self.page_n > 1 else 'J or Esc close')

    def draw_pack(self):
        """0.18.3 (hand-play): what they carry, and what each thing is for. The game said "You have the Scale." once and never again."""
        x, y, wd = 60, 24, W - 120
        got, rows = carried.rows(self.w), []
        for i, (name, what, relic) in enumerate(got):
            if i and not relic and got[i - 1][2]:
                rows += [('The story asks you, where one of these can be used.', DIM), (pages.On(''), DIM)]
            rows += [(name, GOLD)] + [(pages.On('     ' + ll), INK) for ll in self.wrap(what, self.small, wd - 70)]
        rows = rows or [('Nothing yet but what they stand up in.', DIM)]
        most = ROWS * TS - 48
        shown, at = self.paged(rows, (most - 44 - 46) // 22)
        self.page_rects = []
        self.box(x, y, wd, most if self.page_n > 1 else min(most, 100 + 22 * len(shown)))
        self.screen.blit(self.big.render('WHAT YOU CARRY', True, GOLD), (x + 20, y + 12))
        yy = y + 44
        for l, col in [r for r in shown if r]:
            self.screen.blit(self.small.render(l, True, col), (x + 20, yy))
            yy += 22
        self.page_bar(x, (y + most if self.page_n > 1 else yy + 34) - 30, wd, at, 'Left and Right turn   P or Esc close' if self.page_n > 1 else 'P or Esc close')

    def draw_life(self):
        """One hero's life so far (NL 0.5.0): the face, the sheet in a line, the threads, and what they have done."""
        w = self.w
        h = w.party[self.life_open % len(w.party)]
        x, y, wd, ht = 40, 24, W - 80, ROWS * TS - 48
        self.box(x, y, wd, ht)
        scr = self.screen
        self.page_rects = []
        for i, o in enumerate(w.party):                       # the four along the top; the open one in gold
            fx = x + 20 + i * 64
            self.page_rects.append((pygame.Rect(fx, y + 14, 48, 48), i))
            scr.blit(face(o, 48), (fx, y + 14))
            pygame.draw.rect(scr, GOLD if o is h else (70, 66, 60), (fx, y + 14, 48, 48), 2 if o is h else 1)
        scr.blit(self.big.render(h['Name'] + ': a life so far.', True, GOLD), (x + 290, y + 22))
        scr.blit(face(h, 160), (x + 20, y + 78))
        pygame.draw.rect(scr, GOLD, (x + 20, y + 78, 160, 160), 2)
        ab = h['Abilities']
        left = ['Level %d %s %s' % (h['Level'], h['Species'], h['Class']), '%d of %d hit points' % (w.fight.tok(h['Name'])['Hp'] if w.fight and not w.fight.over else h['Hp'], h['MaxHp']),
                '  '.join('%s %d' % (k, ab[k]) for k in list(ab)[:3]), '  '.join('%s %d' % (k, ab[k]) for k in list(ab)[3:]),
                'Skilled: ' + ', '.join(h['Skills'])] + ['Feats: ' + ', '.join(looks.growth.feats(h))] * bool(looks.growth.feats(h)) + ['Style: ' + looks.growth.style(h)] * bool(looks.growth.style(h)) + [looks.in_a_fight(h),
                'Memories kept: %d' % w.journal.memories(h['Name'])]
        yy = y + 248
        for l in left:
            if l.endswith(' hit points'):
                hands = w.hands_for(h['Name'])
            for ll in self.wrap(l, self.small, 182):           # 0.16.0: "Survival" ran into the page beside it
                scr.blit(self.small.render(ll, True, INK), (x + 20, yy))
                yy += 20
            if l.endswith(' hit points') and hands:              # 0.16.0
                img = self.small.render('H  %s: %d back (%d left)' % (hands['Name'][:8], min(powers.HANDS, powers.pool(hands), h['MaxHp'] - h['Hp']), powers.pool(hands)), True, GOLD)
                r = pygame.Rect(x + 16, yy, img.get_width() + 10, 21)
                if r.collidepoint(self.mouse()):
                    pygame.draw.rect(scr, (70, 52, 26), r, border_radius=6)
                pygame.draw.rect(scr, GOLD, r, 1, border_radius=6)
                scr.blit(img, (x + 21, yy + 2))
                self.page_rects.append((r, 'hands'))
                yy += 25
        if (y + ht - 40) - yy > 120:                           # 0.15.10: and the figure itself, where there is room under the numbers
            own = stand.of_hero(h)
            p = stand.piece(own, figure(hero_look(h)), min(230, (y + ht - 40) - yy - 6), None, stand.SMALL.get(h['Species'], 1.0) if own else 1.0)
            scr.blit(p[0], (x + 104 - p[1], (y + ht - 40) - 4 - p[2]))
        rx, ry, rw = x + 210, y + 78, wd - 230
        thr = w.threads_of(h)                                  # GEM-524: the journal's own, so a burned one is a gap here too
        for k in ('person', 'place', 'promise'):
            if k in thr:
                for j, ll in enumerate(self.wrap('%s: %s' % (k.title(), thr[k] or world.GAP), self.small, rw)):
                    scr.blit(self.small.render(ll, True, DIM), (rx, ry))
                    ry += 19
        ry += 6
        for l in [powers.sheet_line(h)] + looks.gifts.sheet_lines(h)[::-1]:      # 0.16.0: the one thing of their own in a fight, in full; 0.18.0: and what level 3 and their people give
            for ll in self.wrap(l, self.small, rw):
                scr.blit(self.small.render(ll, True, INK), (rx, ry))
                ry += 19
        if looks.growth.due(h) and not teller(w) and not w.fight:
            img = self.small.render('G  Something to choose', True, GOLD)
            r = pygame.Rect(rx, ry + 3, img.get_width() + 14, 22)
            pygame.draw.rect(scr, GOLD, r, 1, border_radius=6)
            scr.blit(img, (r.x + 7, r.y + 3))
            self.page_rects.append((r, 'grow'))
            ry += 28
        ry += 8
        scr.blit(self.font.render('What they have done', True, GOLD), (rx, ry))
        ry += 30
        lines = sum((pages.lines(self.wrap('- ' + t, self.small, rw)) for t in (h.get('Life') or ['Nothing yet worth the ink. Give it a day.'])), [])
        shown, at = self.paged(lines, max(1, (y + ht - 44 - ry) // 20))
        for ll in shown:
            scr.blit(self.small.render(ll, True, INK), (rx, ry))
            ry += 20
        self.page_bar(x, y + ht - 28, wd, at, ('Up and Down turn   ' if self.page_n > 1 else '') + 'Left and Right the next hero   L or Esc close')

    ENDINGS = (('ending-relit', 'RELIGHT AND SEAL'), ('ending-named', 'A NAME AND A DEATH'), ('ending-crowned', 'THE CROWN'),
               ('ending-fourth', 'THE FOURTH'), ('ending-fourth-ysmay', 'THE FOURTH'))     # as chapter 13 calls its own scenes

    def the_end(self):
        """True when the last chapter is over: the game has nowhere further to go."""
        w = self.w
        if not w.over or w.scene or w.talking:
            return False
        if getattr(self, '_end_of', None) is not w:
            self._end_of, self._end_is = w, w.next_chapter_id() is None and any(f in w.flags for f, _ in self.ENDINGS)
        return self._end_is

    def chapter_done(self):
        """0.15.11 (hand-play): True at the end of a chapter that another follows. It was one small line under the map."""
        w = self.w
        return bool(w.over and not w.scene and not w.talking and not self.the_end() and w.next_chapter_id())

    def four_lives(self, x, wd, top, bottom, own, felled=True):
        """The four, two by two, each with the lines that are theirs, the newest that there is room for."""
        w, scr, cw = self.w, self.screen, (wd - 60) // 2
        for i, h in enumerate(w.party):
            cx, cy = x + 20 + (i % 2) * (cw + 20), top + (i // 2) * ((bottom - top) // 2)
            scr.blit(face(h, 72), (cx, cy))
            pygame.draw.rect(scr, GOLD, (cx, cy, 72, 72), 1)
            scr.blit(self.font.render('%s' % h['Name'], True, GOLD), (cx + 84, cy - 2))
            n, rows = w.felled.get(h['Name'], 0) if felled else 0, []
            for l in own[h['Name']][::-1]:                      # the newest, as many as there is room for
                more = self.wrap(l, self.small, cw - 96)
                if sum(len(m) for _, m in rows) + len(more) > (5 if felled else 6) - bool(n):
                    break
                rows.append((h['Life'].index(l) if l in h.get('Life', []) else -1, more))
            rows = sum((m for _, m in sorted(rows, key=lambda q: q[0])), [])
            quiet = ('Walked every step of it with the others.', 'Kept the pace, and kept watch.', 'Was there for all of it, and said little.', 'Carried what needed carrying.')[i % 4]
            said = [(l, INK) for l in rows] + ([('Put %s down in the fights.' % (('one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine')[n - 1] if n < 10 else n), DIM)] if n else [])
            for j, (l, col) in enumerate(said or [(quiet, DIM)]):
                scr.blit(self.small.render(l, True, col), (cx + 84, cy + 24 + 18 * j))

    def draw_chapter_end(self):
        """What the four did in this chapter, together and each alone, in the words of their own lives, and what comes next."""
        w, scr = self.w, self.screen
        x, y, wd, ht = 40, 24, W - 80, 588
        self.box(x, y, wd, ht)
        kind = 'INTERLUDE' if w.chapter.startswith('in') else 'CHAPTER'
        nid = w.next_chapter_id()

        def mid(img, yy):
            scr.blit(img, (x + (wd - img.get_width()) // 2, yy))
        mid(self.small.render('THE END OF %s %d' % (kind, int(w.chapter[2:])), True, DIM), y + 18)
        mid(self.big.render(w.title_of(w.chapter), True, GOLD), y + 40)
        yy = y + 84
        teller_ = teller(w)
        if teller_:
            fig = stand.of_person(teller_.get('Look'), w.chapter)
            p = stand.piece(fig, figure(NPC_LOOKS.get('%s@%s' % (teller_.get('Look'), w.chapter)) or NPC_LOOKS.get(teller_.get('Look'), PLAIN)), 330, None, 1.0)
            scr.blit(p[0], (x + wd // 2 - p[1], y + 440 - p[2]))
        else:
            both, own = w.this_chapter()
            for l in both[-6:]:
                for j, ll in enumerate(self.wrap(l, self.font, wd - 60)[:2]):
                    mid(self.font.render(ll, True, INK), yy)
                    yy += 24
            self.four_lives(x, wd, max(yy + 16, y + 236), y + ht - 62, own)
        self.chapter_rects, hover, xx = [], self.mouse(), 0
        words = [('Enter  on to %s %d, %s' % ('interlude' if nid.startswith('in') else 'chapter', int(nid[2:]), w.title_of(nid)), 'next'), ('J  the journal', 'journal'), ('L  the lives', 'lives'), ('P  the pack', 'pack')]
        xx = x + (wd - sum(self.small.size(t_)[0] + 40 for t_, _ in words) + 16) // 2
        for t_, cmd in words:
            img = self.small.render(t_, True, GOLD)
            r_ = pygame.Rect(xx, y + ht - 46, img.get_width() + 24, 30)
            pygame.draw.rect(scr, (70, 52, 26) if r_.collidepoint(hover) else (30, 26, 32), r_, border_radius=6)
            pygame.draw.rect(scr, GOLD, r_, 1, border_radius=6)
            scr.blit(img, (xx + 12, r_.y + 7))
            self.chapter_rects.append((r_, cmd))
            xx = r_.right + 16

    chapter_rects = ()

    def draw_end(self):
        """GEM-523: the last page: which ending it was, what the count came to, who walked home, and the way to begin again."""
        w, scr = self.w, self.screen
        x, y, wd, ht = 40, 24, W - 80, 588                        # 0.16.0 (hand-play): four faces and a number, after thirteen chapters: now what each of them did
        rows = []
        for part in w.count_line().replace('THE COUNT: ', '').split('. '):
            rows += self.wrap(part.strip().rstrip('.') + '.', self.font, wd - 60) if part.strip() else []
        kept = [l for l in w.journal.lines if l.get('Kind') == 'memory' and l.get('Who') != world.GAP]     # as the read back counts them
        rows.append('The journal kept %d of its %d lines.' % (sum(1 for l in kept if not l['Gone']), len(kept)))
        self.box(x, y, wd, ht)

        def mid(img, yy):
            scr.blit(img, (x + (wd - img.get_width()) // 2, yy))
        mid(self.small.render('THE END OF THE NINTH LAMP', True, DIM), y + 18)
        mid(self.big.render(next(n for f, n in self.ENDINGS if f in w.flags), True, GOLD), y + 40)
        yy = y + 84
        for l in rows:
            mid(self.font.render(l, True, INK), yy)
            yy += 26
        self.four_lives(x, wd, max(yy + 24, y + 210), y + ht - 62, w.own_lives(), felled=False)
        yy = y + ht - 46
        self.end_rects, hover = [], self.mouse()
        words = [('Enter  a new company', 'new'), ('J  the journal', 'journal'), ('L  the lives', 'lives'), ('P  the pack', 'pack')] + ([] if on_page() else [('Esc  leave', 'leave')])
        xx = x + (wd - sum(self.small.size(t_)[0] + 40 for t_, _ in words) + 16) // 2
        for t_, cmd in words:
            img = self.small.render(t_, True, GOLD)
            r_ = pygame.Rect(xx, yy, img.get_width() + 24, 30)
            pygame.draw.rect(scr, (70, 52, 26) if r_.collidepoint(hover) else (30, 26, 32), r_, border_radius=6)
            pygame.draw.rect(scr, GOLD, r_, 1, border_radius=6)
            scr.blit(img, (xx + 12, yy + 7))
            self.end_rects.append((r_, cmd))
            xx = r_.right + 16


def on_page():
    """True in the browser copy: the page keeps the game itself, and has no window to close."""
    return sys.platform == 'emscripten' or KEYS_LINE == WEB_KEYS_LINE


def save(w):
    """The game as one plain file at SAVE: what the browser copy (web/main.py) hands to the page. The PC keeps its saves on v.shelf."""
    os.makedirs(os.path.dirname(SAVE), exist_ok=True)
    text = json.dumps(saves.state_of(w), indent=1)
    with open(SAVE, 'w', encoding='utf-8') as h:
        h.write(text)


def load(w):
    """The plain file at SAVE, into this world. False when there is none; saves.SaveRefused, and w as it was, when it is no good."""
    if not os.path.exists(SAVE):
        return False
    try:
        with open(SAVE, encoding='utf-8') as h:
            d = json.load(h)
    except (OSError, ValueError):
        raise saves.SaveRefused('That save could not be read. It looks cut off or damaged.')
    nw = saves.world_from(d)
    w.__dict__.clear()
    w.__dict__.update(nw.__dict__)
    rules.STYLE = getattr(w, 'style', 'thick')
    return True


WALK_EVERY = 4                            # frames between the steps of a clicked walk (30 a second: about 7 steps a second)
DIRS_XY = {'N': (0, -1), 'S': (0, 1), 'E': (1, 0), 'W': (-1, 0)}
KEYS = {pygame.K_UP: 'N', pygame.K_w: 'N', pygame.K_DOWN: 'S', pygame.K_s: 'S', pygame.K_LEFT: 'W', pygame.K_a: 'W', pygame.K_RIGHT: 'E', pygame.K_d: 'E'}


def new_seed():
    """GEM-522: every new company gets its own dice. The save keeps them."""
    return random.SystemRandom().randint(1, 2000000000)


BY_LETTER = {'\r': pygame.K_RETURN, '\n': pygame.K_RETURN, '\x1b': pygame.K_ESCAPE, '\x08': pygame.K_BACKSPACE, '\t': pygame.K_TAB}


def plain(ev):
    """Some keyboards, and programs that press keys for you, send the letter and no key: Enter then comes as '\\r' with key 0. Give it its key."""
    ch = getattr(ev, 'unicode', '') or ''
    if ev.type == pygame.KEYDOWN and ev.key in (0, None) and (ch in BY_LETTER or (len(ch) == 1 and 32 <= ord(ch.lower()) < 127)):
        return pygame.event.Event(ev.type, dict(ev.dict, key=BY_LETTER.get(ch) or ord(ch.lower())))
    return ev


def handle_setup(v, ev):
    """The start screens: welcome, how to play, who rolls, then the four heroes (NL 0.3.0, the house rule)."""
    st = v.setup
    step = st['Step']
    if step == 'seats' and st.get('Ask'):                              # 0.18.0: a page of growth.py
        p = st['Ask']
        if ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_TAB):
            if not p.ready():
                p.note = p.left()
                return True
            looks.answer(st, p)
            st['Row'] += 1
        if ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_TAB, pygame.K_ESCAPE):
            st.pop('Ask')
        else:
            grow_row(p, ev.key)
        return True
    if step == 'seats' and st.get('Pick') is not None:                # 0.17.0: the page of skills
        seat, L = st['Seats'][st['Seat']], looks.skills.of(st['Seats'][st['Seat']]['Class'])[1]
        if ev.key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_TAB):
            if seat.get('Skills') is not None:                        # fewer than they may have: what the class suggests comes back
                seat['Skills'] = list(looks.skills.theirs(seat, looks.suggested(seat), looks.from_before(st)))
                if set(seat['Skills']) == set(looks.skills.theirs(dict(seat, Skills=None), looks.suggested(seat), looks.from_before(st))):
                    seat.pop('Skills')
            st.pop('Pick')
            st.pop('PickSays', None)
            st['Row'] += ev.key != pygame.K_ESCAPE                     # Enter all the way down the page does not come back in here
        elif ev.key in (pygame.K_UP, pygame.K_DOWN):
            st['Pick'] = (st['Pick'] + (1 if ev.key == pygame.K_DOWN else -1)) % len(L)
            st.pop('PickSays', None)
        elif ev.key in (pygame.K_SPACE, pygame.K_LEFT, pygame.K_RIGHT):
            st['PickSays'] = looks.skills.press(seat, L[st['Pick']], looks.suggested(seat), looks.from_before(st))
        return True
    if ev.key == pygame.K_ESCAPE:
        order = ['welcome', 'style', 'dice', 'seats']
        if step == 'welcome':
            return ask_leave(v)
        if step == 'seats' and st['Seat'] > 0:
            st['Seat'] -= 1
            st['Row'] = len(looks.seat_rows(st['Seats'][st['Seat']]))
        else:
            st['Step'] = order[order.index(step) - 1]
            if st['Step'] == 'welcome' and v.making:                 # it stands on the first screen now
                v.look_for_saves()
        return True
    if step == 'welcome':
        n = len(v.kept)
        if ev.key in (pygame.K_UP, pygame.K_DOWN) and n:
            v.kept_at = (v.kept_at + (-1 if ev.key == pygame.K_UP else 1)) % (n + 1)
        elif ev.key == pygame.K_n and n:
            v.new_making()
        elif pygame.K_1 <= ev.key <= pygame.K_9 and ev.key - pygame.K_1 < n:
            v.kept_at = ev.key - pygame.K_1
            v.carry_on(v.kept_at)
        elif ev.key == pygame.K_F9 and n:
            v.carry_on(0)
        elif ev.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
            if v.kept_at < n:
                v.carry_on(v.kept_at)
            else:
                v.new_making()
    elif step in ('style', 'dice'):
        keys = [k for k, _, _ in looks.STYLES] if step == 'style' else [k for k, _ in looks.DICE]
        field = 'Style' if step == 'style' else 'Dice'
        if ev.key in (pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT):
            st[field] = looks.cycle(keys, st[field], -1 if ev.key in (pygame.K_UP, pygame.K_LEFT) else 1)
        elif pygame.K_1 <= ev.key < pygame.K_1 + len(keys):      # a number picks it and goes on, as a click does (0.15.8)
            st[field] = keys[ev.key - pygame.K_1]
            st['Step'] = 'dice' if step == 'style' else 'seats'
        elif ev.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
            st['Step'] = 'dice' if step == 'style' else 'seats'
    else:
        seat = st['Seats'][st['Seat']]
        rows = looks.seat_rows(seat) + ['Next']
        st['Row'] = min(st['Row'], len(rows) - 1)
        row = rows[st['Row']]

        def set_out():
            v.w = world.World(seed=new_seed(), heroes=looks.build_party(st), style=st['Style'], own_dice=(st['Dice'] != 'game'), own_fight=(st['Dice'] == 'all'))
            v.setup, v.made, v.making, v.making_was = None, v.making, '', None
            v.msgs = []
            if v.shelf is not None:
                v.shelf.new_company(v.w)                     # GEM-521: a file of its own, so the company before it stays

        def onward():
            if st['Seat'] < 3:
                st['Seat'] += 1
                st['Row'] = len(looks.seat_rows(st['Seats'][st['Seat']]))                 # 0.15.8: on "Take ... as they came", so Enter alone sets out
            else:
                set_out()
        if ev.key == pygame.K_F4:                                  # 0.18.5 (P1_GEM-735): one-click / F4 Four Lamplighters ready-made party
            set_out()
        elif ev.key == pygame.K_UP:
            st['Row'] = (st['Row'] - 1) % len(rows)
        elif ev.key == pygame.K_DOWN:
            st['Row'] = (st['Row'] + 1) % len(rows)
        elif ev.key == pygame.K_TAB:
            if st['Seat'] == 3 and row != 'Next':                  # 0.18.2 (hand-play): Tab on the fourth hero set out at once
                st['Row'] = len(rows) - 1
            else:
                onward()
        elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER) or (ev.key == pygame.K_SPACE and row == 'Next'):
            if row == 'Next':
                onward()
            elif row == 'Skills':
                st['Pick'] = 0
            elif row in looks.ASKS:
                st['Ask'] = looks.ask(st, row)
            else:
                st['Row'] = (st['Row'] + 1) % len(rows)
        elif row == 'Skills' and ev.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_SPACE):
            st['Pick'] = 0
        elif row in looks.ASKS and ev.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_SPACE):
            st['Ask'] = looks.ask(st, row)
        elif row == 'Name':
            if ev.key == pygame.K_BACKSPACE:
                seat['Name'] = seat['Name'][:-1]
            elif ev.unicode and (ev.unicode.isalpha() or ev.unicode in " '-") and len(seat['Name']) < 14:
                seat['Name'] += ev.unicode
        elif ev.key in (pygame.K_LEFT, pygame.K_RIGHT) and row != 'Next':
            looks.change(st, row, -1 if ev.key == pygame.K_LEFT else 1, looks.portraits(), v.voice_list())
            if row == 'Voice':
                spec = next(s3 for s3 in looks.party.READY if s3['Name'] == seat['Ready'])
                v.try_voice(seat, spec['First'])
    return True


def choose(v, w, i):
    """One of the lines on the page that asks for one."""
    v.say(w.choose_price(i))
    if w.scene and w.scene.get('Retry') is not None and w.scene['Stage'] == 'pick':      # 0.18.0: a second try with the player's own die
        pick_reply(v, w, w.scene.pop('Retry'))


def pick_reply(v, w, i):
    """Reply i of the scene on screen, by key or by click: her own d20 first if she rolls her own."""
    if i >= len(w.replies()):
        return
    w.asks_again = True                                      # 0.18.0: a human's second try is asked here
    ck = w.reply_check(i) if w.own_dice else None
    if ck:
        v.ask_die, v.typed = {'I': i, 'Check': ck, 'Got': []}, ''
    else:
        v.say(w.pick(i))
        if w.scene and w.scene['Stage'] == 'after' and not w.scene.get('Said'):
            v.say(w.go_on())                                     # 0.15.5: 124 of 414 replies say nothing back; the same page stood there again with "Space go on"
        if w.scene and w.scene.get('Hero'):
            v.hero_says(w.scene['Hero'], 'Order')            # the one who stepped forward answers in their voice


GROW_KEYS = 'Up and Down pick a row   Space takes it   Enter: done   '


def grow_row(p, key):
    """The keys that move and press on a page of growth.py, here and in the game."""
    if key in (pygame.K_UP, pygame.K_DOWN):
        p.at, p.note = (p.at + (1 if key == pygame.K_DOWN else -1)) % len(p.rows), ''
    elif key in (pygame.K_SPACE, pygame.K_LEFT, pygame.K_RIGHT):
        p.note = p.press(p.at)


def handle_grow(v, ev):
    """0.18.0: the page a hero is asked on as they rise. Enter takes what is lit, Esc leaves it for later."""
    p = v.grow
    if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
        what, n = next((w for r, w in v.grow_rects if r.collidepoint(ev.pos)), (None, 0))
        if what == 'grow':
            p.note = p.press(n)
        elif what == 'key':
            v.grow_take()
        elif what == 'later':
            v.grow_later()
    elif ev.type == pygame.KEYDOWN:
        if ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            v.grow_take()
        elif ev.key == pygame.K_ESCAPE:
            v.grow_later()
        elif ev.key in FILE_KEYS:
            file_key(v, ev.key)
        else:
            grow_row(p, ev.key)
    return True


def click_setup(v, pos):
    """NL-20 (Doc 12-08; NetRunner's NL-05 live check: only the Enter key went on): a click or a tap on the start screens."""
    st = v.setup

    def key(k):
        handle_setup(v, pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode='\r' if k == pygame.K_RETURN else '', scancode=0))
    for rect, (what, n) in getattr(v, 'setup_rects', []):
        if not rect.collidepoint(pos):
            continue
        if what == 'key':
            key(n)
        elif what == 'carry':
            v.kept_at = n
            key(pygame.K_RETURN)
        elif what == 'pick':
            keys = [k for k, _, _ in looks.STYLES] if st['Step'] == 'style' else [k for k, _ in looks.DICE]
            st['Style' if st['Step'] == 'style' else 'Dice'] = keys[n]
            key(pygame.K_RETURN)
        elif what == 'seat':
            st['Seat'], st['Row'] = n, len(looks.seat_rows(st['Seats'][n]))
        elif what == 'row':
            rows = looks.seat_rows(st['Seats'][st['Seat']]) + ['Next']
            if st['Row'] == n and rows[n] == 'Next':
                key(pygame.K_RETURN)
            else:
                st['Row'] = n
                if rows[n] in ('Next', 'Skills') or rows[n] in looks.ASKS:
                    key(pygame.K_RETURN)
        elif what == 'skill':
            st['Pick'] = n
            key(pygame.K_SPACE)
        elif what == 'grow':
            st['Ask'].note = st['Ask'].press(n)
        elif what == 'ready':
            key(pygame.K_F4)
        elif what == 'later':
            key(pygame.K_ESCAPE)
        return


def put_die(v, n):
    """One d20 of the player's for the check on screen: 1 to 20; 0, the game rolls this one; anything else is asked for again."""
    ask, got = v.ask_die, v.ask_die.setdefault('Got', [])
    typed, v.typed = v.typed, ''
    if not 0 <= n <= 20 or (n == 0 and typed.isdecimal()):         # never the game's number in place of yours, unasked
        ask['Note'] = 'A d20 shows 1 to 20. Type yours, or G and the game rolls this one.'
        return
    ask['Note'] = ''
    got.append(n or (rng.aside(len(got), 1, 20) if ask.get('Order') else rng.randint(1, 20)))      # in a fight the order is tried again from the same place
    if ask.get('Order'):                                         # 0.15.11: a hero's die in a fight; there may be another
        what, args = ask['Order']
        ck = v.w.fight_ask(what, args, got)
        if ck:
            v.say(ck['Before'][ask['Told']:])
            ask['Told'], ask['Check'] = len(ck['Before']), ck
            return
        v.ask_die = None
        rules.OWN_D20[:] = got
        said = v.w.fight_do(what, *args)
        rules.OWN_D20[:] = []
        return ask['Then'](said[ask['Told']:])
    who = (ask['Check'].get('Dice') or [''])[len(got) - 1]
    if got[-1] == 1 and n and ask.get('Luck') != len(got) - 1 and any(h['Name'] == who and h['Species'] == 'Halfling' for h in v.w.party):      # 0.18.0: a halfling's 1 is thrown again
        ask['Check']['Dice'].insert(len(got), who)
        ask['Luck'], ask['Note'] = len(got), 'A 1, and %s is a halfling: throw that one again.' % who
    if len(got) < len(ask['Check'].get('Dice') or [0]):
        return
    v.ask_die = None
    rules.OWN_D20[:] = got
    v.w.asks_again = True
    v.say(v.w.pick(ask['I']))
    rules.OWN_D20[:] = []                                        # nothing is left over for a later check


def handle_click(v, pos):
    """The left mouse button (NetRunner, click to move): a reply in a scene, 'go on', or a tile to walk to."""
    w = v.w
    if v.leaving:
        for rect, go in v.leave_rects:
            if rect.collidepoint(pos):
                v.leaving = False
                return not go
        return
    if v.setup:
        return click_setup(v, pos)
    if v.ask_die:
        for rect, n in getattr(v, 'die_rects', []):
            if rect.collidepoint(pos):
                return put_die(v, n)
        return
    if v.dice_rect.collidepoint(pos) and not v.page_open() and not v.the_end():
        return v.change_dice()
    if w.talking:
        for rect, word in getattr(v, 'word_rects', []):          # GEM-721: a word to ask about can be clicked
            if rect.collidepoint(pos):
                v.typed = ''
                return v.ask_word(word)
        return
    if v.page_open():
        for rect, what in v.page_rects:
            if rect.collidepoint(pos):
                if what == 'hands':
                    return v.say(w.lay_hands(w.party[v.life_open % len(w.party)]['Name']))
                if what == 'grow':
                    v.grow_open(w.party[v.life_open % len(w.party)]['Name'])
                elif what == 'close':
                    v.open_page()
                elif what in ('back', 'on'):
                    v.turn_page(1 if what == 'on' else -1)
                else:
                    v.open_page(life=what)
        return
    if v.the_end():
        for rect, what in v.end_rects:
            if rect.collidepoint(pos):
                return end_choice(v, what)
        return
    if w.scene:
        if w.scene['Stage'] in ('pick', 'after') and v.turn_scene(1):      # GEM-523: a long scene: a click reads on
            return
        if w.scene['Stage'] == 'fight':
            return v.click_fight(pos)
        if w.scene['Stage'] == 'choose':
            for rect, i in v.price_rects:
                if rect.collidepoint(pos):
                    return choose(v, w, i)
            return
        if w.scene['Stage'] == 'pick':
            for rect, i in v.reply_rects:
                if rect.collidepoint(pos):
                    return pick_reply(v, w, i)
        elif w.scene['Stage'] == 'after':
            v.say(w.go_on())
        return
    v.say(v.click_map(pos))


def end_choice(v, what):
    """The last page's four words. A new company starts at the first screen; the one that came home stays in "Carry on"."""
    if what == 'new':
        v.autosave(now=True)
        v.w, v.setup, v.msgs, v.making, v.making_was = world.World(), looks.new_setup(), [], '', None
        v.open_page()
        v.look_for_saves()
    elif what == 'journal':
        v.open_page(journal=True)
    elif what == 'pack':
        v.open_page(journal=PACK)
    elif what == 'lives':
        v.open_page(life=0)
    elif what == 'leave':
        return ask_leave(v)
    return True


def wheel(v, d):
    """The mouse wheel, up 1 and down -1: an open page, a long scene, or the news in the panel."""
    if v.setup or v.leaving or v.ask_die:
        return
    if v.page_open():
        v.turn_page(-d)
    elif v.w.talking and v.mouse()[1] < ROWS * TS:
        v.talk_at = getattr(v, 'talk_at', 0) - d
    elif v.w.scene and v.w.scene['Stage'] in ('pick', 'after') and v.mouse()[1] < ROWS * TS:
        v.turn_scene(-d)
    else:
        v.turn_news(d)


def turn_key(v, w, key):
    """GEM-523: the keys that turn pages. True when one was turned (or the key was a page's own)."""
    d = 1 if key in TURN_ON else -1 if key in TURN_BACK else 0
    if v.journal_open:
        if d:
            v.turn_page(d)
        return bool(d)
    if v.life_open is not None:
        if key in (pygame.K_UP, pygame.K_PAGEUP, pygame.K_DOWN, pygame.K_PAGEDOWN):
            v.turn_page(d)
            return True
        if key == pygame.K_h:                                   # 0.16.0: Lay on Hands, for whoever's page this is
            v.say(w.lay_hands(w.party[v.life_open % len(w.party)]['Name']))
            return True
        if key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_TAB):
            v.open_page(life=(v.life_open + (-1 if key == pygame.K_LEFT else 1)) % len(w.party))
            return True
        return False
    if w.scene and w.scene['Stage'] in ('pick', 'after'):
        if d:
            v.turn_scene(d)
            return True
        if key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_KP_ENTER):
            return v.turn_scene(1)
        if pygame.K_1 <= key <= pygame.K_9 and v.turn_scene(1):      # the replies are not on the screen yet: read on to them, answer nothing
            while v.turn_scene(1):
                pass
            return True
        return False
    if key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN):
        v.turn_news(1 if key == pygame.K_PAGEUP else -1)
        return True
    return False


def page_key(v, key):
    """J, L and P open their page and close it; from one of them another opens. Space and Enter close whatever is open."""
    if key == pygame.K_j:
        v.open_page(journal=v.journal_open is not True)
    elif key == pygame.K_p:
        v.open_page(journal=v.journal_open != PACK and PACK)
    elif key == pygame.K_l:
        v.open_page(life=None if v.life_open is not None else v.whose_page())
    elif key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_KP_ENTER):
        v.open_page()


def next_chapter(v):
    """NL-43: at a chapter's end, Enter or a click goes on to the next, the same company."""
    nw = v.w.next_chapter() if v.w.over else None
    if nw is None:
        return False
    v.w, v.msgs = nw, []
    v.say(['%s %d. %s.' % ('INTERLUDE' if nw.chapter.startswith('in') else 'CHAPTER', int(nw.chapter[2:]), nw.title_of(nw.chapter))] + list(getattr(nw, 'log', [])[-3:]))
    return True


def ask_leave(v):
    """Esc with nothing open: the question, not the door. On a web page there is no window to close, so it says "quit" as it always did."""
    if on_page():
        return False
    v.leaving = True
    return True


def file_key(v, key):
    """F5 and F9, anywhere past the start screens: in a scene, in a talk, on the map."""
    w = v.w
    if v.shelf is None:                                      # no shelf (a test, or the page): the one plain file
        if key == pygame.K_F5:
            if not saves.can_keep(w):
                return v.say(['Not in the middle of this. Save when it is over.'])
            save(w)
            return v.say(['Saved.'])
        try:
            return v.say(['Loaded.'] if load(w) else ['No save yet.'])
        except saves.SaveRefused as no:
            return v.say([str(no)])
    try:
        if key == pygame.K_F5:
            if not saves.can_keep(w):
                return v.say(['Not in the middle of this. Save when it is over.'])
            v.shelf.keep(w)
            return v.say(['Saved.'])
        got = v.shelf.open_kept(w)
        if got is None:
            return v.say(['No save yet: F5 makes one. The game also keeps itself, for "Carry on" on the first screen.'])
        nw, _dice, info = got
        v.take(nw, None, ([info.why] if info.why else []) + ['Loaded. %s.' % saves.name_of(nw)])     # the dice run on, as they always have
    except saves.SaveRefused as no:
        v.say([str(no)])


def handle(v, w, ev):
    ev = plain(ev)
    if v.leaving:                                            # GEM-521: the question takes every key until it is answered
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            return handle_click(v, ev.pos) is not False
        if ev.type == pygame.KEYDOWN:
            if ev.key == pygame.K_y:
                v.leaving = False
                return False
            if ev.key in (pygame.K_ESCAPE, pygame.K_n):
                v.leaving = False
        return True
    if v.grow and not v.setup:
        return handle_grow(v, ev)
    if v.chapter_done() and not v.page_open() and ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
        what = next((c for r, c in v.chapter_rects if r.collidepoint(ev.pos)), None)
        if what in ('journal', 'lives', 'pack'):
            v.open_page(**({'journal': True} if what == 'journal' else {'journal': PACK} if what == 'pack' else {'life': 0}))
            return True
    if w.over and not w.talking and not v.page_open() and ((ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1) or (ev.type == pygame.KEYDOWN and ev.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER))):
        if next_chapter(v):
            return True
    if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
        if v.page_open() or not v.plate_done():              # ART-33: a click on a scene's picture plate reads on
            handle_click(v, ev.pos)
        return True
    if ev.type == pygame.MOUSEWHEEL and ev.y:
        wheel(v, 1 if ev.y > 0 else -1)
        return True
    if ev.type != pygame.KEYDOWN:
        return True
    if ev.key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_KP_ENTER) and not v.page_open() and v.plate_done():
        return True
    v.stop_walk()                                            # any key ends a clicked walk
    if v.setup:
        return handle_setup(v, ev)
    w = v.w
    if ev.key == pygame.K_F3:
        v.change_dice()
        return True
    if ev.key in FILE_KEYS:
        file_key(v, ev.key)
        return True
    if ev.key == pygame.K_g and not v.ask_die and not w.talking and not teller(w) and not (w.scene and w.scene['Stage'] in ('fight', 'choose')):      # 0.18.0
        v.grow_open(w.party[v.life_open % len(w.party)]['Name'] if v.life_open is not None and looks.growth.due(w.party[v.life_open % len(w.party)]) else None)
        return True
    if v.ask_die:                                            # NL 0.3.0: the player's own d20 for a story check
        ask = v.ask_die
        got = ask.setdefault('Got', [])
        ask['Note'] = ''
        if ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_g):
            if ev.key == pygame.K_g:
                v.typed = ''
            put_die(v, 0 if ev.key == pygame.K_g else (int(v.typed) if v.typed.isdecimal() else -1))
        elif ev.key == pygame.K_ESCAPE:
            if got:
                ask['Note'] = 'Your first die is down, so this one is being tried.'
            elif not ask['Check'].get('Own', True):
                ask['Note'] = 'They have moved already. This one has to be rolled.'
            else:
                v.ask_die, v.typed = None, ''
        elif ev.key == pygame.K_BACKSPACE:
            v.typed = v.typed[:-1]
        elif ev.unicode and ev.unicode in '0123456789' and len(v.typed) < 2:
            v.typed += ev.unicode
        return True
    if w.talking:
        if ev.key == pygame.K_RETURN:
            if v.typed.strip():
                v.ask_word(v.typed)
            v.typed = ''
        elif ev.key == pygame.K_ESCAPE:
            v.say(w.ask('BYE'))
        elif ev.key == pygame.K_BACKSPACE:
            v.typed = v.typed[:-1]
        elif ev.unicode and ev.unicode.isalpha() and len(v.typed) < 20:
            v.typed += ev.unicode
        return True
    if ev.key == pygame.K_ESCAPE:
        if v.page_open():
            v.open_page()
            return True
        return ask_leave(v)
    if turn_key(v, w, ev.key):
        return True
    if v.the_end() and not v.page_open() and ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_n):
        return end_choice(v, 'new')
    if w.scene and w.scene['Stage'] == 'fight':
        if v.page_open() or (ev.key in PAGE_KEYS and not (ev.key == pygame.K_l and w.fight and w.fight.can_light())):
            page_key(v, ev.key)                                # 0.18.3 (hand-play): the line of keys promised J and L in a fight since 0.15.5, and neither opened
            return True
        moves = {pygame.K_UP: (0, -1), pygame.K_w: (0, -1), pygame.K_DOWN: (0, 1), pygame.K_s: (0, 1), pygame.K_LEFT: (-1, 0),
                 pygame.K_RIGHT: (1, 0), pygame.K_d: (1, 0), pygame.K_KP8: (0, -1), pygame.K_KP2: (0, 1), pygame.K_KP4: (-1, 0), pygame.K_KP6: (1, 0),
                 pygame.K_KP7: (-1, -1), pygame.K_KP9: (1, -1), pygame.K_KP1: (-1, 1), pygame.K_KP3: (1, 1)}      # 0.15.8: at a slant too
        was = w.fight.current() if w.fight and w.fight.hero_turn() else None
        if ev.key in (pygame.K_c, pygame.K_v, pygame.K_b):    # 0.16.0: the class ability; 0.18.0: what level 3 gives, and the people's
            v.power_key(key={pygame.K_c: 'C', pygame.K_v: 'V', pygame.K_b: 'B'}[ev.key])
            return True
        v.choosing = None
        if ev.key in moves:
            v.order('step', *moves[ev.key])
        elif ev.key == pygame.K_a:
            v.attack_key(was)
        elif ev.key == pygame.K_l:
            v.order('light')
        elif ev.key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_e):
            v.end_turn(by_key=True)
        return True
    if w.scene and (v.page_open() or ev.key in PAGE_KEYS):   # GEM-521: the pages open over a scene; behind one, no reply is picked
        page_key(v, ev.key)
        return True
    if w.scene and w.scene['Stage'] == 'choose':
        if pygame.K_1 <= ev.key <= pygame.K_9:
            choose(v, w, ev.key - pygame.K_1)
        return True
    if w.scene:
        if w.scene['Stage'] == 'pick' and pygame.K_1 <= ev.key <= pygame.K_9:
            pick_reply(v, w, ev.key - pygame.K_1)
        elif w.scene['Stage'] == 'after' and ev.key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_KP_ENTER):
            v.say(w.go_on())
        return True
    if v.page_open() and ev.key in KEYS:
        return True
    if ev.key in KEYS:
        v.say(w.step(KEYS[ev.key]))
    elif ev.key == pygame.K_t:
        p = w.next_to()
        v.say(w.talk_start(p) if p else ['Nobody is close enough to talk to.'])
    elif ev.key in PAGE_KEYS:
        page_key(v, ev.key)
    return True


def main():
    pygame.init()
    pygame.display.set_caption('The Ninth Lamp')
    import winicon                              # view/winicon.py: our icon, not the snake
    winicon.put_on('ninthlamp.ico')
    import window                               # view/window.py (GEM-523): our canvas on a window of any size
    win = window.Window((W, H))
    v = View(win.canvas, world.World())
    v.window = win
    v.setup = looks.new_setup()                              # the house rule: welcome, how to play, who rolls, your heroes
    v.shelf = saves.Shelf(os.path.dirname(os.path.abspath(SAVE)))
    v.look_for_saves()                                       # GEM-521: "Carry on" when a company is kept here
    clock = pygame.time.Clock()
    run = True
    while run:
        for ev in pygame.event.get():
            ev = win.event(ev)
            if ev.type == pygame.QUIT:
                run = False
            elif ev.type == pygame.KEYDOWN and (ev.key == pygame.K_F11 or (ev.key == pygame.K_RETURN and ev.mod & pygame.KMOD_ALT)):
                win.toggle()
            elif ev.type == pygame.MOUSEBUTTONDOWN and v.t - v.board_left < 20:
                pass                                             # 0.17.0 (by hand): a click meant for the board, a moment after the last foe fell, read past how it ended
            else:
                run = handle(v, v.w, ev) and run
        v.walk_tick()
        v.autosave()
        v.draw()
        clock.tick(30)
    v.autosave(now=True)                                     # the way out, by the question or by the window's own X
    pygame.quit()


def shots(folder):
    """Plays chapter 1 by itself (first reply each time, walking east) and saves what it saw."""
    os.makedirs(folder, exist_ok=True)
    pygame.init()
    screen = pygame.display.set_mode((W, H))
    w = world.World(seed=3)
    v = View(screen, w)
    n = [0]

    def snap(name):
        v.draw()
        pygame.image.save(screen, os.path.join(folder, '%02d_%s.png' % (n[0], name)))
        n[0] += 1

    snap('scene1')
    seen = set()
    for _ in range(400):
        if w.over:
            break
        if w.scene and w.scene['Stage'] == 'fight':
            if 'fight' not in seen:
                seen.add('fight')
                snap('fight_start')
            v.say(w.auto('lamp'))
            if w.scene and w.scene['Stage'] != 'fight':
                snap('fight_end')
            continue
        if w.scene and w.scene['Stage'] == 'choose':
            snap('price')
            v.say(w.choose_price(0))
            continue
        if w.scene:
            sid = w.scene['Id']
            if w.scene['Stage'] == 'pick':
                v.say(w.pick(0))
                if sid not in seen and sid in ('ch01:s04', 'ch01:s07', 'ch01:s11'):
                    snap(sid.replace(':', '_') + '_after')
                seen.add(sid)
            else:
                v.say(w.go_on())
            continue
        if w.map_id == 'wickmere':
            d = 'E' if w.y == 8 else ('S' if w.y < 8 else 'N')
        elif w.map_id == 'overworld':
            d = 'E'
            if w.x in (8, 30, 40, 50) and 'road%d' % w.x not in seen:
                seen.add('road%d' % w.x)
                snap('road_%d' % w.x)
        else:
            # Aldersford: to the green and the lamp
            d = 'E' if w.x < 10 else ('N' if w.y > 6 else 'E')
            if 'ald' not in seen:
                seen.add('ald')
                snap('aldersford')
        if w.talking:
            w.ask('BYE')
        v.say(w.step(d))
    snap('end')
    w2 = world.World(seed=3)
    v.w = w2
    w2.scene = None
    w2.x, w2.y = 9, 9
    v.say(w2.talk_start(w2.people()[0][0]) + ['> NAME'] + w2.ask('NAME') + ['> LAMP'] + w2.ask('LAMP'))
    v.typed = 'price'
    snap('talk_oswin')
    pygame.quit()
    return n[0]


if __name__ == '__main__':
    if '--shots' in sys.argv:
        print('shots:', shots(sys.argv[sys.argv.index('--shots') + 1]))
    else:
        main()

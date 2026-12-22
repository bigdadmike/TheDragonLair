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

from ninthlamp import fight as fight_mod, looks, rng, rules, saves, speech, world  # noqa: E402
try:                                                            # ART-09
    from view.light2d import ShadowCache, solid_of, rim, blocked  # noqa: E402
except ImportError:
    sys.path.insert(0, HERE)
    from light2d import ShadowCache, solid_of, rim, blocked  # noqa: E402


MAP_SOLID = ('wall', 'roof', 'tree', 'mill', 'crag')                 # ART-09: what stops a lamp's light on a map
FILL_REACH, FILL_GAIN = 2.2, 0.5                                # ART-09: the shadowed fill light, its reach (x R) and strength


def fight_speed():
    return fight_mod.SPEED

T, Z = 16, 3
TS = T * Z
COLS, ROWS = 19, 13
PANEL = 190
W, H = COLS * TS, ROWS * TS + PANEL
SAVE = os.path.join(HERE, '..', 'saves', 'quick.json')
KEYS_LINE = 'Click or arrows walk   T talk   J journal   L lives   F5 save   F9 load   Esc quit'   # the PC's key line (NL-44)
WEB_KEYS_LINE = 'Click or arrows walk   T talk   J journal   L lives   The game saves itself; Save file keeps a copy'
FILE_KEYS = (pygame.K_F5, pygame.K_F9)                           # GEM-521: read before a scene, a talk or a die takes the key
PAGE_KEYS = (pygame.K_j, pygame.K_l)                             # the journal and the lives: in a scene too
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
             ('the boy with the slate', dict(Build='small', Skin='fair', Hair='brown', HairCut='short', Armor='clothes', Color='grey', Cloak='none', Weapon='none')),
             ('drowned sailor', dict(Build='sturdy', Skin='tan', Hair='black', HairCut='short', Armor='clothes', Color='blue', Cloak='none', Weapon='dagger')),
             ('a walker with', dict(Build='slim', Skin='fair', Hair='grey', HairCut='hood up', Armor='robe', Color='grey', Cloak='grey', Weapon='none')),
             ('a soldier of the Host', dict(Build='sturdy', Skin='tan', Hair='brown', HairCut='short', Armor='mail', Color='grey', Cloak='none', Weapon='spear')),
             ('a livery dead', dict(Build='sturdy', Skin='tan', Hair='brown', HairCut='short', Armor='mail', Color='red', Cloak='red', Weapon='sword')),
             ("the king's servant", dict(Build='slim', Skin='fair', Hair='grey', HairCut='tied back', Armor='robe', Color='purple', Cloak='gold', Weapon='none')),   # ch04: a court coat, very upright
             ('the man in the cellar', dict(Build='sturdy', Skin='tan', Hair='grey', HairCut='short', Armor='leather', Color='brown', Cloak='none', Weapon='spear')),   # a watchman three hundred years at his post
             (' dun', dict(Build='slim', Skin='fair', Hair='grey', HairCut='short', Armor='clothes', Color='black', Cloak='black', Weapon='none')),   # ch03: the court's duns, coats, candles held low
             ('a door guard', dict(Build='sturdy', Skin='fair', Hair='grey', HairCut='short', Armor='plate', Color='grey', Cloak='black', Weapon='spear'))]


# the waves (owed dead n, ring dead n) are a crowd: farmers, a fisherwoman, a carter, an old woman, a child, a clerk of somewhere
CROWD = [dict(Build='sturdy', Skin='tan', Hair='brown', HairCut='short', Armor='clothes', Color='brown', Cloak='none', Weapon='none'),
         dict(Build='slim', Skin='fair', Hair='black', HairCut='tied back', Armor='clothes', Color='blue', Cloak='grey', Weapon='none'),
         dict(Build='sturdy', Skin='brown', Hair='black', HairCut='short', Armor='leather', Color='green', Cloak='none', Weapon='none'),
         dict(Build='slim', Skin='fair', Hair='white', HairCut='hood up', Armor='robe', Color='grey', Cloak='brown', Weapon='staff'),
         dict(Build='small', Skin='olive', Hair='brown', HairCut='short', Armor='clothes', Color='cream', Cloak='none', Weapon='none'),
         dict(Build='slim', Skin='tan', Hair='grey', HairCut='short', Armor='robe', Color='black', Cloak='none', Weapon='none')]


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
        px((sx, top + 7), (214, 218, 226)); px((sx + sw - 1, top + 7), (150, 154, 164))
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
             # Dexter NL-126: the nine who were still the plain grey stand-in, each from their own Look line in the talk data
             'brassey': dict(Build='sturdy', Skin='tan', Hair='grey', HairCut='short', Armor='clothes', Color='blue', Cloak='blue', Weapon='none'),
             'toll-man': dict(Build='slim', Skin='tan', Hair='white', HairCut='short', Armor='clothes', Color='brown', Cloak='none', Weapon='none'),
             'gate-clerk': dict(Build='slim', Skin='fair', Hair='brown', HairCut='short', Armor='clothes', Color='cream', Cloak='none', Weapon='none'),
             'councillor': dict(Build='sturdy', Skin='fair', Hair='grey', HairCut='short', Armor='robe', Color='purple', Cloak='none', Weapon='none'),
             'ferrand': dict(Build='sturdy', Skin='fair', Hair='fair', HairCut='short', Armor='robe', Color='gold', Cloak='red', Weapon='none'),
             'eluned': dict(Build='small', Skin='fair', Hair='grey', HairCut='tied back', Armor='robe', Color='grey', Cloak='none', Weapon='none'),
             'old-man': dict(Build='slim', Skin='tan', Hair='white', HairCut='short', Armor='clothes', Color='brown', Cloak='none', Weapon='staff'),
             'aldwin': dict(Build='slim', Skin='tan', Hair='white', HairCut='short', Armor='clothes', Color='brown', Cloak='none', Weapon='staff'),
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
    return h.get('Look') or looks.default_look(h['Name'], h['Class'], h['Species'])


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
    if img is None:
        img = pygame.Surface((size, size), pygame.SRCALPHA)
        img.fill((40, 36, 46))
        fig = figure(hero_look(h))
        k = max(1, (size - 4) // FH)
        img.blit(pygame.transform.scale(fig, (T * k, FH * k)), ((size - T * k) // 2, size - FH * k - 1))
    return img


LOOKS = {'oswin': dict(tunic=(90, 80, 70), hair=(220, 220, 214), beard=True, staff=True),
         'bellamy': dict(tunic=(110, 70, 80), hair=(150, 150, 150), cloak=(70, 50, 60)),
         'gwilym': dict(tunic=(150, 140, 110), hair=(90, 70, 50)),
         'ninth': dict(tunic=(180, 160, 90), hair=(170, 110, 60)),
         'fence': dict(tunic=(70, 80, 90), hair=(80, 80, 80), pale=True)}
HEROES = [dict(tunic=(160, 60, 50), hair=(90, 60, 40)), dict(tunic=(220, 214, 190), hair=(200, 170, 110)),
          dict(tunic=(60, 100, 70), hair=(40, 30, 24)), dict(tunic=(70, 70, 150), hair=(140, 140, 150))]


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


SWUNG = re.compile(r'^\[ROLL\] (.+?), .+? at (.+?): .*\. (HIT|MISS)\.$')


class View(object):
    def __init__(self, screen, w):
        self.screen, self.w = screen, w
        self.tiles = {}
        self._shadows = ShadowCache()                               # ART-09
        self.font = pygame.font.Font(None, 26)
        self.small = pygame.font.Font(None, 21)
        self.big = pygame.font.Font(None, 30)
        self.msgs = []
        self.typed = ''
        self.journal_open = False
        self.life_open = None                # NL 0.5.0: which hero's life so far is open (index), or None
        self.t = 0
        self.fx = []                                         # swings in flight on the fight board (Dexter 12-07)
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
        self.setup_note = ''              # one line on the first screen: a save that would not open

    # ---------------------------------------------------------------- saves (GEM-521)
    def page_open(self):
        return self.journal_open or self.life_open is not None

    def look_for_saves(self):
        """The companies kept on this PC, for the first screen."""
        if self.shelf is None:
            return
        try:
            self.kept = self.shelf.companies()
        except (saves.SaveRefused, OSError):
            self.kept = []
        self.kept_at = 0

    def take(self, nw, dice=None, lines=()):
        """A world read from a save becomes the running game, once it has drawn a frame. If it cannot, nothing changes."""
        old, style, was = dict(self.__dict__), rules.STYLE, rng.state()
        flip, pygame.display.flip = pygame.display.flip, lambda: None
        try:
            self.w, self.setup, self.journal_open, self.life_open, self.ask_die, self.typed, self.leaving = nw, None, False, None, None, '', False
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
        if self.shelf is None or self.setup or not saves.can_keep(self.w):
            return
        m = self.moment()
        if m == self.auto_seen and not now:
            return
        self.auto_seen = m
        try:
            self.shelf.autokeep(self.w)
            self.auto_said = ''
        except saves.SaveRefused as no:
            if str(no) != self.auto_said:
                self.auto_said = str(no)
                self.say([str(no)])

    def say(self, lines):
        for l in lines:
            if l:
                self.msgs.append(l)
                m = SWUNG.match(l)                             # a blow is read from its roll line (dice shown)
                f = getattr(self.w, 'fight', None)
                if m and f and m.group(1) in f.b.tokens and m.group(2) in f.b.tokens:
                    self.swing(m.group(1), m.group(2), m.group(3) == 'HIT')
        self.msgs = self.msgs[-60:]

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
        aim = (target if target in ts else min(ts, key=lambda k: f.tok(k)['Hp'])) if ts else None
        hp0, n0 = (f.tok(aim)['Hp'] if aim else 0), self.swung
        self.say(w.fight_do('attack', target) if target else w.fight_do('attack'))
        if aim and self.swung == n0 and aim in f.b.tokens:
            self.swing(who, aim, f.tok(aim)['Hp'] < hp0)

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

    def draw_setup(self):
        st, scr = self.setup, self.screen
        self.setup_rects = []                                  # NL-20 (Doc 12-08): every start screen answers a click or a tap
        scr.fill(BG)
        scr.blit(self.big.render('THE NINTH LAMP', True, GOLD), (40, 14))
        bx = 40                                                # NL 0.5.0: the whole road of making a company, and where you are
        for name, state in looks.step_bar(st):
            label = ('+ ' if state == 'done' else '') + name
            tw = self.small.size(label)[0] + 18
            col = GOLD if state == 'on' else ((120, 150, 110) if state == 'done' else (90, 86, 78))
            pygame.draw.rect(scr, col, (bx, 50, tw, 24), 0 if state == 'on' else 1, border_radius=6)
            scr.blit(self.small.render(label, True, (20, 18, 14) if state == 'on' else col), (bx + 9, 54))
            bx += tw + 6
        y = 88
        step = st['Step']
        if step == 'welcome':
            for l in looks.WELCOME:
                for ll in self.wrap(l, self.font, W - 80):
                    scr.blit(self.font.render(ll, True, INK), (40, y))
                    y += 28
            if self.kept:                                      # GEM-521: somebody has been here before
                y = self.draw_carry_on(y + 18)
            else:
                img = self.font.render('Enter  begin', True, GOLD)
                scr.blit(img, (40, y + 30))
                r = pygame.Rect(30, y + 20, img.get_width() + 40, img.get_height() + 20)
                pygame.draw.rect(scr, GOLD, r, 1, border_radius=6)
                self.setup_rects.append((r, ('key', pygame.K_RETURN)))
                y += 80
            note = self.setup_note or ('%d save%s here could not be read. Nothing was deleted.' % (self.shelf.unread, '' if self.shelf.unread == 1 else 's')
                                       if self.shelf is not None and self.shelf.unread else '')
            for ll in self.wrap(note, self.small, W - 80) if note else []:
                scr.blit(self.small.render(ll, True, (240, 170, 120)), (40, y + 6))
                y += 20
        elif step in ('style', 'dice'):
            q = 'How do you want the road to treat you?' if step == 'style' else 'Who rolls the dice?'
            scr.blit(self.font.render(q, True, INK), (40, y))
            y += 44
            opts = [(k, '%s  -  %s' % (n, d)) for k, n, d in looks.STYLES] if step == 'style' else list(looks.DICE)
            cur = st['Style'] if step == 'style' else st['Dice']
            for i, (k, text) in enumerate(opts):
                on = k == cur
                top = y
                for j, ll in enumerate(self.wrap('%d  %s' % (i + 1, text), self.font, W - 120)):
                    scr.blit(self.font.render(('> ' if on and not j else '   ') + ll, True, GOLD if on else INK), (40, y))
                    y += 28
                self.setup_rects.append((pygame.Rect(30, top - 4, W - 80, y - top + 6), ('pick', i)))   # a tap picks it and goes on
                y += 8
            scr.blit(self.small.render('Up and Down choose   Enter go on   Esc back', True, DIM), (40, H - 40))
        else:
            seat = st['Seats'][st['Seat']]
            rows = looks.SEAT_ROWS + ['Next']
            scr.blit(self.font.render('The company: hero %d of 4.   Make them yours, or leave them as they are.' % (st['Seat'] + 1), True, INK), (40, y))
            # the four seats along the top
            for i, s2 in enumerate(st['Seats']):
                fx = 40 + i * 76
                scr.blit(face(s2, 64), (fx, y + 36))
                self.setup_rects.append((pygame.Rect(fx, y + 36, 64, 64), ('seat', i)))
                pygame.draw.rect(scr, GOLD if i == st['Seat'] else (70, 66, 60), (fx, y + 36, 64, 64), 2 if i == st['Seat'] else 1)
            # the picture and the token, large
            px, py = 40, y + 124
            scr.blit(face(seat, 224), (px, py))
            pygame.draw.rect(scr, GOLD, (px, py, 224, 224), 2)
            fig = figure(seat['Look'], frame=(self.t // 12) % 2)
            scr.blit(pygame.transform.scale(fig, (T * 8, FH * 8)), (px + 240, py + 20))
            scr.blit(self.small.render('your token', True, DIM), (px + 262, py + 224))
            spec = next(s3 for s3 in looks.party.READY if s3['Name'] == seat['Ready'])
            ty = py + 250
            shown = [('"%s"' % spec['First'])] + ['%s: %s' % (k, looks.thread_text(seat, k)) for k in looks.THREAD_ROWS]
            if rows[st['Row']] in looks.THREAD_ROWS:
                shown = ['%s: %s' % (rows[st['Row']], looks.thread_text(seat, rows[st['Row']]))]
            came = looks.as_they_came(seat)
            sheet = looks.sheet_lines(st, st['Seat']) + ['Still as they came: %s.' % ', '.join(came) if came else 'All of this hero is yours now.']
            for ll in sum((self.wrap(t, self.small, 380) for t in sheet), []):
                scr.blit(self.small.render(ll, True, INK), (px, ty))
                ty += 19
            ty += 6
            for ll in sum((self.wrap(t, self.small, 380) for t in shown[:1 if len(shown) > 1 else None]), []) + ['The look never changes the numbers.']:
                scr.blit(self.small.render(ll, True, DIM), (px, ty))
                ty += 20
            # the rows
            rx, ry = 440, y + 36
            for i, r in enumerate(rows):
                on = i == st['Row']
                if r == 'Next':
                    label, val = ('Set out on the road' if st['Seat'] == 3 else 'Next hero'), ''
                elif r == 'Name':
                    label, val = 'Name', seat['Name'] + ('_' if on and (self.t // 15) % 2 else '')
                elif r == 'Portrait':
                    label, val = 'Picture', seat['Portrait'] or '(their token)'
                elif r == 'Voice':
                    label, val = 'Voice', seat['Voice'] or ('(the reader\'s own)' if self.voice_list() else '(no voices found on this PC)')
                elif r in ('Species', 'Class'):
                    label, val = r, seat[r]
                elif r == 'Swap':
                    label, val = 'Abilities', looks.scores_line(seat)
                elif r in looks.THREAD_ROWS:
                    label, val = r, ('(theirs)  ' if not seat.get(r) else '%d of 6  ' % seat[r]) + looks.thread_text(seat, r)
                else:
                    label, val = looks.LAYER_NAMES[r], seat['Look'][r]
                f2 = self.small
                scr.blit(f2.render(('> ' if on else '   ') + label, True, GOLD if on else INK), (rx, ry))
                hit = pygame.Rect(rx, ry - 2, W - rx - 16, 22)
                if r == 'Next' or r == 'Name' or not on:
                    self.setup_rects.append((hit, ('row', i)))
                else:                                          # the row you are on: tap the left half for <, the right half for >
                    mid = rx + 130 + (W - (rx + 130) - 16) // 2
                    self.setup_rects.append((pygame.Rect(rx, ry - 2, mid - rx, 22), ('key', pygame.K_LEFT)))
                    self.setup_rects.append((pygame.Rect(mid, ry - 2, W - 16 - mid, 22), ('key', pygame.K_RIGHT)))
                if val:
                    shown = ('<  %s  >' % val) if on and r != 'Name' else val
                    room = W - (rx + 130) - 16
                    while f2.size(shown)[0] > room and len(shown) > 8:
                        shown = shown[:-5] + '...'
                    scr.blit(f2.render(shown, True, GOLD if on else INK), (rx + 130, ry))
                ry += 23 if r not in ('Voice', 'Weapon') else 31
            n = len(looks.portraits())
            hint = ['Up and Down pick a row   Left and Right change it   type on the Name row   Tab next hero   Enter on the last row',
                    'Pictures: %d in the portraits folder. Drop in any picture of your own (png or jpg) and it is offered here.' % n]
            for i, l in enumerate(hint):
                scr.blit(self.small.render(l, True, DIM), (40, H - 56 + i * 20))
        if self.leaving:
            self.draw_leave()
        pygame.display.flip()

    def draw_leave(self):
        """GEM-521: Esc never closes the game by itself. What is kept is said before the player answers."""
        w = self.w
        x, y, wd = 150, 200, W - 300
        if self.setup:
            said = ('Your companies are kept as they are.' if self.kept else 'Nothing is lost: no company has set out yet.') if self.setup['Step'] == 'welcome' else 'The company you are making has not set out, so it is not kept.'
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
        hover = pygame.mouse.get_pos() if pygame.mouse.get_focused() else (-1, -1)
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
        scr.blit(self.font.render('Carry on with', True, INK), (40, y))
        y += 34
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
        scr.blit(self.small.render('Up and Down choose   Enter go on   Esc leave', True, DIM), (40, H - 40))
        return y

    def draw_ask_die(self):
        ck = self.ask_die['Check']
        x, y, wd = 120, 220, W - 240
        self.box(x, y, wd, 150)
        bits = ' '.join('%+d %s' % (a, n) for a, n in ck['Parts'])
        self.screen.blit(self.big.render('YOUR ROLL', True, GOLD), (x + 20, y + 14))
        self.screen.blit(self.font.render('%s, %s: d20 %s against DC %d.' % (ck['Hero'], ck['Skill'], bits, ck['Dc']), True, INK), (x + 20, y + 52))
        self.screen.blit(self.font.render('Roll a d20, type what it shows, Enter:  %s%s' % (self.typed, '_' if (self.t // 15) % 2 else ''), True, GOLD), (x + 20, y + 84))
        self.screen.blit(self.small.render('Enter with nothing typed and the game rolls this one.', True, DIM), (x + 20, y + 116))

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
            return [] if at == (w.x, w.y) else ['No way there from here.']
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
        if not moved or w.scene or w.talking or (lines and any(l.startswith('The dark sends') for l in lines)):
            return self.stop_walk()                     # blocked, somewhere new, a scene, or the dark: the player decides
        if not self.route:
            who = self.route_talk
            self.stop_walk()
            if who and w.person_at(*who['At']) is who and abs(who['At'][0] - w.x) <= 1 and abs(who['At'][1] - w.y) <= 1:
                self.say(w.talk_start(who))

    def draw(self):
        w, scr = self.w, self.screen
        self.t += 1
        if self.setup:
            return self.draw_setup()
        scr.fill(BG)
        cx, cy = self.cam()
        lit = w.lit_set()
        shade = pygame.Surface((TS, TS), pygame.SRCALPHA)
        pic = self.room_picture(w.m().get('Picture'))             # NL 0.4.0: a room is one picture (Dexter); Rows is only where you can walk
        if pic:
            scr.blit(pic, (-cx * TS, -cy * TS))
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
            hov = self.tile_at(pygame.mouse.get_pos()) if pygame.mouse.get_focused() else None
            if hov and hov != (w.x, w.y):
                pygame.draw.rect(scr, GOLD if (w.can_stand(*hov) or w.person_at(*hov) or w.place_at(*hov)) else DIM,
                                 ((hov[0] - cx) * TS, (hov[1] - cy) * TS, TS, TS), 1)
            if self.route_to:
                gx, gy = (self.route_to[0] - cx) * TS, (self.route_to[1] - cy) * TS
                pygame.draw.rect(scr, GOLD, (gx + 3, gy + 3, TS - 6, TS - 6), 2)
        for p, (px, py) in w.people():
            sx, sy = px - cx, py - cy
            if 0 <= sx < COLS and 0 <= sy < ROWS and ((px, py) in lit or p.get('Lit') is False):
                pid = p['Talk'].split(':')[1]
                scr.blit(pygame.transform.scale(figure(NPC_LOOKS.get('%s@%s' % (pid, w.chapter)) or NPC_LOOKS.get(pid, PLAIN), pale=(pid in ('fence', 'amory'))), (TS, FH * Z)), (sx * TS, sy * TS - (FH - T) * Z))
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
            img = pygame.transform.scale(figure(NPC_LOOKS.get(alone.get('Look'), PLAIN), frame=w.steps % 2), (TS, FH * Z))
            scr.blit(img, (px, py - (FH - T) * Z))
        for fy, fx, i in ([] if alone else sorted(file)):
            img = pygame.transform.scale(figure(hero_look(w.party[i]), frame=(w.steps + i) % 2), (TS, FH * Z))
            scr.blit(img, (fx, fy - (FH - T) * Z))
        self.draw_panel()
        if w.scene and w.scene.get('Stage') == 'fight' and w.fight:
            self.draw_fight()
        elif self.journal_open:                                      # GEM-521: over a scene too, and over the price
            self.draw_journal()
        elif self.life_open is not None:
            self.draw_life()
        elif w.scene and w.scene.get('Stage') == 'choose':
            self.draw_choose()
        elif w.scene:
            self.draw_scene()
        if self.ask_die:
            self.draw_ask_die()
        if self.leaving:
            self.draw_leave()
        pygame.display.flip()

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
            fig = figure(NPC_LOOKS.get(look, PLAIN))
            box = pygame.Surface((56, 56)); box.fill((40, 34, 42))
            img = pygame.transform.scale(fig, (fig.get_width() * 56 // fig.get_height(), 56))
            box.blit(img, ((56 - img.get_width()) // 2, 0))
            scr.blit(box, (fx, fy))
            pygame.draw.rect(scr, GOLD, (fx, fy, 56, 56), 1)
            scr.blit(self.small.render(alone.get('Name') or {'king': 'The king'}.get(look, (look or '').capitalize()), True, INK), (fx, fy + 58))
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
            scr.blit(self.small.render('%d/%d' % (hp, h['MaxHp']), True, DIM), (fx + 60, fy + 58))
        W_TEXT = W - pw - 12
        scr.blit(self.small.render(('%s%s' if (alone and not fz) else 'Level %d   %s%s' % (w.party[0]['Level'], '%s', '%s')) % (   # NL-134: an interlude has no level
                                   dict((k, n) for k, n, _ in looks.STYLES).get(w.style, ''), '   your own dice' if w.own_dice else ''), True, DIM), (12, top + 36))
        cnt = w.count_line() if hasattr(w, 'count_line') else ''          # NL-71 (K15 s3): the count, on screen from chapter 5 for good
        if cnt:
            cf = self.small
            scr.blit(cf.render(cnt.replace('THE COUNT: ', ''), True, GOLD), (W - pw - 12 - cf.size(cnt.replace('THE COUNT: ', ''))[0], top + 36))
        y = top + 58
        if w.talking:
            words = '  '.join(w.known_words())
            scr.blit(self.small.render('Ask about: ' + words, True, DIM), (12, y))
            scr.blit(self.font.render('> ' + self.typed + ('_' if (self.t // 15) % 2 else ''), True, GOLD), (12, y + 18))
            y += 42
        lines = []
        for m in self.msgs[-8:]:
            lines += self.wrap(m, self.small, W_TEXT - 12)
        room = max(1, (top + PANEL - 26 - y) // 18)
        for l in lines[-room:]:
            scr.blit(self.small.render(l, True, INK if not l.startswith('[ROLL]') else (150, 200, 240)), (12, y))
            y += 18
        keys = KEYS_LINE                                   # NL-44: the browser copy sets its own (web/main.py)
        scr.blit(self.small.render(keys, True, DIM), (12, top + PANEL - 20))

    def box(self, x, y, wd, ht):
        s = pygame.Surface((wd, ht), pygame.SRCALPHA)
        s.fill((14, 12, 20, 235))
        self.screen.blit(s, (x, y))
        pygame.draw.rect(self.screen, GOLD, (x, y, wd, ht), 2)

    def draw_scene(self):
        w = self.w
        s = w.scenes[w.scene['Id']]
        x, y, wd = 40, 30, W - 80
        body = []
        for p in w.scene_text():
            body += self.wrap(p, self.font, wd - 40) + ['']
        if w.scene['Stage'] == 'pick':
            if w.scene.get('Oil'):                   # K10 s6: the question, under what was just said
                for l in w.scene.get('Said', []):
                    body += self.wrap(l, self.font, wd - 40)
            opts = [('%d  %s' % (i + 1, r)) for i, r in enumerate(w.replies())]
        else:
            opts = []
            for l in w.scene.get('Said', []):
                body += self.wrap(l, self.font, wd - 40)
            opts = ['Space  go on']
        ht = 70 + 24 * len(body) + 26 * sum(len(self.wrap(o, self.font, wd - 60)) for o in opts)
        panels = self.scene_panels(w.scene['Id'])                # ART-33: a panel pair above the words, where art exists
        ph = next((h for h in PANEL_HEIGHTS if ht + h + 14 <= ROWS * TS - 40), 0) if panels else 0   # the words always fit first
        self.plate_up = bool(panels) and not ph and getattr(self, '_plate_seen', None) != w.scene['Id']
        if self.plate_up:                                        # too many words to share the box: the pictures first, large, then the words
            return self.draw_plate(s, panels, x, y, wd)
        self.box(x, y, wd, min(ht + (ph + 14 if ph else 0), ROWS * TS - 40))
        self.screen.blit(self.big.render(s['Name'].upper(), True, GOLD), (x + 20, y + 14))
        yy = y + 46
        if ph:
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
            self.screen.blit(self.font.render(l, True, INK if not l.startswith('[ROLL]') else (150, 200, 240)), (x + 20, yy))
            yy += 24
        self.reply_rects = []
        hover = pygame.mouse.get_pos() if pygame.mouse.get_focused() else (-1, -1)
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
        scr.blit(self.small.render(('THE ARREARS   round %d of %d   %d of 12 shelves stand   the dark counts %d' % (f.round, f.ROUNDS, f.shelves_up(), f.tally.points)) if hasattr(f, 'shelves') else ('THE EIGHTH   round %d of %d   %s   the dark counts %d' % (f.round, f.ROUNDS, 'LIT' if f.lamp_lit else 'DARK: the ring has closed', f.tally.points)) if hasattr(f, 'hero_paid') else ('THE SIXTH DOOR   round %d   pushed back %d   the dark counts %d' % (f.round, f.pushed, f.tally.points)) if hasattr(f, 'SHOVE_DC') else ('THE SQUARE OF THE OLDEST LAMP   round %d of %d   the lamp is OUT   the dark counts %d' % (f.round, f.SURVIVE, f.tally.points)) if square else ('THE THIRD GATE   round %d of %d   the lamp is %s   the dark counts %d' % (f.round, f.ROUNDS, 'LIT' if f.lamp_lit else 'WRAPPED', f.tally.points)) if defend else '%s   round %d   the dark counts %d' % ("THE CLERK'S ROAD" if clerks else 'THE UNDERCROFT' if under else 'THE PATIENCE' if deck else 'THE HOUSE OF ARREARS' if arrears else 'THE FORD AT COLDBROOK' if cford else 'THE UNDERCROFT AT COLDBROOK' if ccrypt else ('THE RING ON THE GREEN' if f.lamp else ('THE DROWNED WEIR' if weir else 'THE OIL CELLAR')), f.round, f.tally.points), True, GOLD), (fx0, fy0 - 20))
        if board:
            scr.blit(board, (fx0, fy0))
        kinds = {'#': 'wall', '~': 'marsh', 'L': 'cobble', '.': 'grass', 'P': 'grass', 'E': 'grass'}
        shade = pygame.Surface((cs, cs), pygame.SRCALPHA)
        cur = f.current() if f.hero_turn() else None
        for y, row in enumerate(f.rows):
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
                k = pygame.transform.scale(figure(NPC_LOOKS['king']), (cs * 2 // 3, cs))     # NL-135: the same king as on the map
                scr.blit(k, (ox + f.king[0] * cs + cs // 6, oy + f.king[1] * cs - cs // 3))
        if f.lamp and f.lamp_lit and not deck and not arrears:
            self.lay_light(ox, oy, cs, [{'X': f.lamp[0], 'Y': f.lamp[1], 'R': 2.6, 'Colour': (120, 86, 34)}], area, solid)
        if f.lamp and not deck and not arrears:                                   # the cellar has no great lamp (K10); NL-83: the Patience's stern lamp is an ordinary one, painted
            lx, ly = f.lamp
            bx, by = ox + lx * cs, oy + ly * cs
            spr = lamp_sprite(f.lamp_lit, (self.t // 9) % 2, 2)     # ART-04: the same lamp as on the map, x2 to stand in its square
            scr.blit(spr, (bx + (cs - spr.get_width()) // 2, by + cs - spr.get_height() - 2))
        if not hasattr(self, '_slide') or getattr(self, '_slide_fight', None) is not f:
            self._slide, self._slide_fight = {}, f                   # ART-08: where each token was, so a move slides
        rims = []                                                   # ART-09: the lights a figure can catch, in floor squares
        if f.lamp and f.lamp_lit and not deck and not arrears:
            rims.append((f.lamp[0] + 0.5, f.lamp[1] + 0.5, 2.6 * FILL_REACH, (150, 110, 50)))
        if board and self._board_name:
            dxy = 0 if (fx0, fy0) == (ox, oy) else 1                  # a picture's lights are counted from its own corner
            rims += [(L['X'] + 0.5 - dxy, L['Y'] + 0.5 - dxy, L.get('R', 2.2) * FILL_REACH, tuple(min(255, int(c * 1.4)) for c in L.get('Colour', (110, 76, 30))))
                     for L in self.board_lights(self._board_name) if not L.get('Cold')]
        for k, t in f.b.tokens.items():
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
            else:
                clerk = t.get('Kind') == 'clerk'
                ally = NPC_LOOKS.get(str(k).lower()) if t['Side'] == 'ally' else None   # Dexter NL-136: Viggo's company as themselves
                img = figure(CLERK if clerk else (ally or (foe_look(k) if t['Side'] != 'ally' else None) or PLAIN), pale=(t['Side'] != 'ally' and not clerk))   # NL-71: Viggo's company stand with you, not pale
                if t['Side'] != 'ally' and ' rat' in ' ' + str(k):          # Dexter NL-137: the undercroft's rats are rats
                    img = rat_sprite(('giant', 'second', 'third').index(str(k).split()[1]) if str(k).split()[1:2] and str(k).split()[1] in ('giant', 'second', 'third') else 0)
                if (clerk or ' dun' in str(k)) and not t['Down']:   # Dexter NL-77: a clerk's candle, so the ones who will wrap the lamp read at a glance (NL-139: and the duns')
                    img = img.copy()
                    fx_, fy_ = img.get_width() - 4, img.get_height() // 2
                    pygame.draw.rect(img, (230, 222, 200), (fx_, fy_, 2, 5))
                    pygame.draw.rect(img, (255, 200, 110), (fx_, fy_ - 2, 2, 2))
            img = pygame.transform.scale(img, ((cs - 8) * T // FH, cs - 8))
            if t['Down']:
                img = pygame.transform.rotate(img, 90)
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
            bob = 0 if t['Down'] else (1 if (self.t // 24 + len(k)) % 2 else 0)   # ART-08: standing, they breathe (one pixel)
            scr.blit(img, (tx + (cs - img.get_width()) // 2 + ddx, ty + 2 + ddy - bob))
            if k == cur:
                pygame.draw.rect(scr, GOLD, (tx + 1, ty + 1, cs - 2, cs - 2), 3)
            bar = int((cs - 10) * t['Hp'] / max(1, t['Max']))
            pygame.draw.rect(scr, (60, 20, 20), (tx + 5, ty + cs - 8, cs - 10, 5))
            pygame.draw.rect(scr, (110, 200, 110) if t['Side'] in ('party', 'ally') else (200, 200, 220), (tx + 5, ty + cs - 8, bar, 5))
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
            hov = self.fight_square(pygame.mouse.get_pos()) if pygame.mouse.get_focused() else None
            if hov and hov != (t['X'], t['Y']):                # the fight by mouse: what a click here would do
                foe = f.b.at(*hov)
                if foe and foe in f.targets() and not f.acted:
                    pygame.draw.rect(scr, (230, 90, 70), (ox + hov[0] * cs + 2, oy + hov[1] * cs + 2, cs - 4, cs - 4), 3)
                elif f.path(*hov) or (f.lamp and hov == tuple(f.lamp) and f.can_light()):
                    pygame.draw.rect(scr, GOLD, (ox + hov[0] * cs + 2, oy + hov[1] * cs + 2, cs - 4, cs - 4), 1)
            bits = [('%s: %d of %d moves' % (t['Name'], fight_speed() - f.moved, fight_speed()), None)]
            if f.targets() and not f.acted:
                bits.append(('A attack (%s)' % t['Attack'][0], 'attack'))
            if f.can_light():
                bits.append(('L set the shelf back on its feet: Athletics DC %d' % f.RIGHT_DC if hasattr(f, 'shelves') else   # NL-114 (K22 s3)
                             'L "Let me." (Oswin is about to pay. A hero next to the lamp can pay instead: one memory.)' if hasattr(f, 'hero_paid') else   # NL-112 (K21 s3)
                             'L shove a guard back toward the door: Athletics DC %d' % f.SHOVE_DC if hasattr(f, 'SHOVE_DC') else   # NL-106 (K20 s4)
                             'L say the lamp\'s words: no price; he steps aside' if getattr(f, 'words', False) else   # K14 s3 (PX-92, Shakespeare 14:22; was Dexter's stand-in)
                             'L tear the cloth away: Athletics DC 12, no price' if (getattr(f, 'flicker', False) or hasattr(f, 'ROUNDS')) else   # NL-71: K13 and K15, the cloth costs nothing
                             'L light the lamp: it will take a memory [choose which]', 'light'))
            bits.append(('Space end turn', 'end'))
            x = fx0 - 8
            for text, cmd in bits:                             # each order is a word you can click
                img = self.small.render(text, True, GOLD)
                if x + img.get_width() > fx0 + cs * 7 + 8 and x > fx0 - 8:      # no room on this row: the next
                    x, y = fx0 - 8, y + 24
                scr.blit(img, (x, y))
                if cmd:
                    r = pygame.Rect(x - 4, y - 3, img.get_width() + 8, img.get_height() + 6)
                    pygame.draw.rect(scr, GOLD, r, 1)
                    self.fight_buttons.append((r, cmd))
                x += img.get_width() + 22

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
        if not order and sq:
            who = f.b.at(*sq)
            if sq == (me['X'], me['Y']):
                order = 'end'
            elif who and f.tok(who)['Side'] != 'party':
                if f.acted:
                    return self.say(['%s has struck already this turn.' % me['Name']])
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
                for dx, dy in steps:
                    said = w.fight_do('step', dx, dy)
                    if said:                                   # out of movement, or something in the way
                        self.say(said)
                        break
                return
        if order == 'attack':
            self.hero_says(was, 'Order')
            self.strike()
        elif order == 'light':
            self.say(w.fight_do('light'))
        elif order == 'end':
            self.say(w.fight_do('end'))
            now = w.fight.current() if w.fight and w.fight.hero_turn() else None
            if now and now != was:
                self.hero_says(now, 'Select')

    def draw_choose(self):
        """The lamp's price (bible 4.3): the player picks the line; it is shown, then it is gone."""
        w = self.w
        ch = w.price_choices()
        x, y, wd = 50, 30, W - 100
        rows = []
        for i, l in enumerate(ch[:9]):
            rows += self.wrap('%d  %s%s' % (i + 1, ('%s: ' % l['Who']) if l['Who'] != 'party' else '', l['Text']), self.font, wd - 50)
        self.box(x, y, wd, 110 + 26 * len(rows))
        self.screen.blit(self.big.render('THE PRICE', True, GOLD), (x + 20, y + 14))
        self.screen.blit(self.small.render(('There is only one thing it can take.' if len(ch) == 1 else
                                            'The lamp takes one thing you remember. Pick it gladly and it hurts less. It is shown once, then gone.'), True, INK), (x + 20, y + 46))
        yy = y + 76
        self.price_rects = []
        hover = pygame.mouse.get_pos() if pygame.mouse.get_focused() else (-1, -1)
        for i, l in enumerate(ch[:9]):                             # the same rows, one choice at a time, so each can be clicked
            mine = self.wrap('%d  %s%s' % (i + 1, ('%s: ' % l['Who']) if l['Who'] != 'party' else '', l['Text']), self.font, wd - 50)
            r = pygame.Rect(x + 12, yy - 2, wd - 24, 26 * len(mine))
            for row in mine:
                self.screen.blit(self.font.render(row, True, (255, 232, 170) if r.collidepoint(hover) else GOLD), (x + 20, yy))
                yy += 26
            self.price_rects.append((r, i))

    def draw_journal(self):
        w = self.w
        x, y, wd = 60, 30, W - 120
        lines = []
        for l in w.journal.lines:
            lines.append(('%s: ' % l['Who'] if l['Who'] != 'party' else '') + (l['Text'] if not l['Gone'] else '. . .  (something here is gone)'))
        self.box(x, y, wd, min(60 + 22 * len(lines), ROWS * TS - 40))
        self.screen.blit(self.big.render('THE JOURNAL', True, GOLD), (x + 20, y + 12))
        yy = y + 44
        for l in lines[-22:]:
            self.screen.blit(self.small.render(l, True, INK), (x + 20, yy))
            yy += 22

    def draw_life(self):
        """One hero's life so far (NL 0.5.0): the face, the sheet in a line, the threads, and what they have done."""
        w = self.w
        h = w.party[self.life_open % len(w.party)]
        x, y, wd, ht = 40, 24, W - 80, ROWS * TS - 48
        self.box(x, y, wd, ht)
        scr = self.screen
        for i, o in enumerate(w.party):                       # the four along the top; the open one in gold
            fx = x + 20 + i * 64
            scr.blit(face(o, 48), (fx, y + 14))
            pygame.draw.rect(scr, GOLD if o is h else (70, 66, 60), (fx, y + 14, 48, 48), 2 if o is h else 1)
        scr.blit(self.big.render(h['Name'] + ': a life so far.', True, GOLD), (x + 290, y + 22))
        scr.blit(face(h, 160), (x + 20, y + 78))
        pygame.draw.rect(scr, GOLD, (x + 20, y + 78, 160, 160), 2)
        ab = h['Abilities']
        left = ['Level %d %s %s' % (h['Level'], h['Species'], h['Class']), '%d of %d hit points' % (h['Hp'], h['MaxHp']),
                '  '.join('%s %d' % (k, ab[k]) for k in list(ab)[:3]), '  '.join('%s %d' % (k, ab[k]) for k in list(ab)[3:]),
                'Skilled: ' + ', '.join(h['Skills']), 'In a fight: ' + h['Stance'],
                'Memories kept: %d' % w.journal.memories(h['Name'])]
        yy = y + 248
        for l in left:
            for ll in self.wrap(l, self.small, 200):
                scr.blit(self.small.render(ll, True, INK), (x + 20, yy))
                yy += 20
        rx, ry, rw = x + 210, y + 78, wd - 230
        thr = h.get('Threads') or {}
        for k in ('person', 'place', 'promise'):
            if thr.get(k):
                for j, ll in enumerate(self.wrap('%s: %s' % (k.title(), thr[k]), self.small, rw)):
                    scr.blit(self.small.render(ll, True, DIM), (rx, ry))
                    ry += 19
        ry += 8
        scr.blit(self.font.render('What they have done', True, GOLD), (rx, ry))
        ry += 30
        lines = sum((self.wrap('- ' + t, self.small, rw) for t in (h.get('Life') or ['Nothing yet worth the ink. Give it a day.'])), [])
        room = max(1, (y + ht - 34 - ry) // 20)
        for ll in lines[-room:]:
            scr.blit(self.small.render(ll, True, INK), (rx, ry))
            ry += 20
        scr.blit(self.small.render('Left and Right  the next hero     L or Esc  close', True, DIM), (x + 20, y + ht - 26))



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


def handle_setup(v, ev):
    """The start screens: welcome, how to play, who rolls, then the four heroes (NL 0.3.0, the house rule)."""
    st = v.setup
    step = st['Step']
    if ev.key == pygame.K_ESCAPE:
        order = ['welcome', 'style', 'dice', 'seats']
        if step == 'welcome':
            return ask_leave(v)
        if step == 'seats' and st['Seat'] > 0:
            st['Seat'] -= 1
        else:
            st['Step'] = order[order.index(step) - 1]
        return True
    if step == 'welcome':
        n = len(v.kept)
        if ev.key in (pygame.K_UP, pygame.K_DOWN) and n:
            v.kept_at = (v.kept_at + (-1 if ev.key == pygame.K_UP else 1)) % (n + 1)
        elif ev.key == pygame.K_n and n:
            st['Step'] = 'style'
        elif pygame.K_1 <= ev.key <= pygame.K_9 and ev.key - pygame.K_1 < n:
            v.kept_at = ev.key - pygame.K_1
            v.carry_on(v.kept_at)
        elif ev.key == pygame.K_F9 and n:
            v.carry_on(0)
        elif ev.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
            if v.kept_at < n:
                v.carry_on(v.kept_at)
            else:
                st['Step'] = 'style'
    elif step in ('style', 'dice'):
        keys = [k for k, _, _ in looks.STYLES] if step == 'style' else [k for k, _ in looks.DICE]
        field = 'Style' if step == 'style' else 'Dice'
        if ev.key in (pygame.K_UP, pygame.K_DOWN):
            st[field] = looks.cycle(keys, st[field], -1 if ev.key == pygame.K_UP else 1)
        elif pygame.K_1 <= ev.key < pygame.K_1 + len(keys):
            st[field] = keys[ev.key - pygame.K_1]
        elif ev.key in (pygame.K_RETURN, pygame.K_SPACE):
            st['Step'] = 'dice' if step == 'style' else 'seats'
    else:
        rows = looks.SEAT_ROWS + ['Next']
        row = rows[st['Row']]
        seat = st['Seats'][st['Seat']]

        def onward():
            if st['Seat'] < 3:
                st['Seat'] += 1
                st['Row'] = 0
            else:
                v.w = world.World(heroes=looks.build_party(st), style=st['Style'], own_dice=(st['Dice'] == 'mine'))
                v.setup = None
                v.msgs = []
                if v.shelf is not None:
                    v.shelf.new_company(v.w)                     # GEM-521: a file of its own, so the company before it stays
        if ev.key == pygame.K_UP:
            st['Row'] = (st['Row'] - 1) % len(rows)
        elif ev.key == pygame.K_DOWN:
            st['Row'] = (st['Row'] + 1) % len(rows)
        elif ev.key == pygame.K_TAB:
            onward()
        elif ev.key == pygame.K_RETURN:
            if row == 'Next':
                onward()
            else:
                st['Row'] = (st['Row'] + 1) % len(rows)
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


def pick_reply(v, w, i):
    """Reply i of the scene on screen, by key or by click: her own d20 first if she rolls her own."""
    if i >= len(w.replies()):
        return
    ck = w.reply_check(i) if w.own_dice else None
    if ck:
        v.ask_die, v.typed = {'I': i, 'Check': ck}, ''
    else:
        v.say(w.pick(i))
        if w.scene and w.scene.get('Hero'):
            v.hero_says(w.scene['Hero'], 'Order')            # the one who stepped forward answers in their voice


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
            st['Seat'], st['Row'] = n, 0
        elif what == 'row':
            rows = looks.SEAT_ROWS + ['Next']
            if st['Row'] == n and rows[n] == 'Next':
                key(pygame.K_RETURN)
            else:
                st['Row'] = n
                if rows[n] == 'Next':
                    key(pygame.K_RETURN)
        return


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
    if v.ask_die or w.talking or v.journal_open or v.life_open is not None:
        return
    if w.scene:
        if w.scene['Stage'] == 'fight':
            return v.click_fight(pos)
        if w.scene['Stage'] == 'choose':
            for rect, i in v.price_rects:
                if rect.collidepoint(pos):
                    return v.say(w.choose_price(i))
            return
        if w.scene['Stage'] == 'pick':
            for rect, i in v.reply_rects:
                if rect.collidepoint(pos):
                    return pick_reply(v, w, i)
        elif w.scene['Stage'] == 'after':
            v.say(w.go_on())
        return
    v.say(v.click_map(pos))


def next_chapter(v):
    """NL-43: at a chapter's end, Enter or a click goes on to the next, the same company."""
    nw = v.w.next_chapter() if v.w.over else None
    if nw is None:
        return False
    v.w, v.msgs = nw, []
    v.say(['CHAPTER %d.' % int(nw.chapter[2:])] + list(getattr(nw, 'log', [])[-3:]))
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
    if w.over and not w.talking and not v.page_open() and ((ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1) or (ev.type == pygame.KEYDOWN and ev.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER))):
        if next_chapter(v):
            return True
    if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
        if not v.plate_done():                               # ART-33: a click on a scene's picture plate reads on
            handle_click(v, ev.pos)
        return True
    if ev.type != pygame.KEYDOWN:
        return True
    if ev.key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_KP_ENTER) and not v.page_open() and v.plate_done():
        return True
    v.stop_walk()                                            # any key ends a clicked walk
    if v.setup:
        return handle_setup(v, ev)
    w = v.w
    if ev.key in FILE_KEYS:
        file_key(v, ev.key)
        return True
    if v.ask_die:                                            # NL 0.3.0: the player's own d20 for a story check
        if ev.key == pygame.K_RETURN:
            if v.typed.strip().isdigit() and 1 <= int(v.typed) <= 20:
                rules.OWN_D20.append(int(v.typed))
            i, v.ask_die, v.typed = v.ask_die['I'], None, ''
            v.say(w.pick(i))
        elif ev.key == pygame.K_ESCAPE:
            v.ask_die, v.typed = None, ''
        elif ev.key == pygame.K_BACKSPACE:
            v.typed = v.typed[:-1]
        elif ev.unicode and ev.unicode.isdigit() and len(v.typed) < 2:
            v.typed += ev.unicode
        return True
    if w.talking:
        if ev.key == pygame.K_RETURN:
            if v.typed.strip():
                v.say(['> ' + v.typed.upper()] + w.ask(v.typed))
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
            v.journal_open, v.life_open = False, None
            return True
        return ask_leave(v)
    if w.scene and w.scene['Stage'] == 'fight':
        moves = {pygame.K_UP: (0, -1), pygame.K_w: (0, -1), pygame.K_DOWN: (0, 1), pygame.K_s: (0, 1), pygame.K_LEFT: (-1, 0),
                 pygame.K_RIGHT: (1, 0), pygame.K_d: (1, 0)}
        was = w.fight.current() if w.fight and w.fight.hero_turn() else None
        if ev.key in moves:
            v.say(w.fight_do('step', *moves[ev.key]))
        elif ev.key == pygame.K_a:
            v.hero_says(was, 'Order')
            v.strike()
        elif ev.key == pygame.K_l:
            v.say(w.fight_do('light'))
        elif ev.key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_e):
            v.say(w.fight_do('end'))
            now = w.fight.current() if w.fight and w.fight.hero_turn() else None
            if now and now != was:
                v.hero_says(now, 'Select')                   # Shakespeare 12-07: the hero whose turn begins answers
        return True
    if w.scene and (v.page_open() or ev.key in PAGE_KEYS):   # GEM-521: the pages open over a scene; behind one, no reply is picked
        if ev.key == pygame.K_j:
            v.journal_open, v.life_open = not v.journal_open, None
        elif ev.key == pygame.K_l:
            v.life_open, v.journal_open = (None if v.life_open is not None else 0), False
        elif v.life_open is not None and ev.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_TAB):
            v.life_open = (v.life_open + (-1 if ev.key == pygame.K_LEFT else 1)) % len(w.party)
        elif ev.key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_KP_ENTER):
            v.journal_open, v.life_open = False, None
        return True
    if w.scene and w.scene['Stage'] == 'choose':
        if pygame.K_1 <= ev.key <= pygame.K_9:
            v.say(w.choose_price(ev.key - pygame.K_1))
        return True
    if w.scene:
        if w.scene['Stage'] == 'pick' and pygame.K_1 <= ev.key <= pygame.K_9:
            pick_reply(v, w, ev.key - pygame.K_1)
        elif w.scene['Stage'] == 'after' and ev.key in (pygame.K_SPACE, pygame.K_RETURN):
            v.say(w.go_on())
        return True
    if v.life_open is not None and ev.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_TAB):
        v.life_open = (v.life_open + (-1 if ev.key == pygame.K_LEFT else 1)) % len(w.party)
        return True
    if v.life_open is not None and ev.key in KEYS:
        return True
    if ev.key in KEYS:
        v.say(w.step(KEYS[ev.key]))
    elif ev.key == pygame.K_t:
        p = w.next_to()
        v.say(w.talk_start(p) if p else ['Nobody is close enough to talk to.'])
    elif v.life_open is not None and ev.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_TAB):
        v.life_open = (v.life_open + (-1 if ev.key == pygame.K_LEFT else 1)) % len(w.party)
    elif ev.key == pygame.K_l:
        v.life_open, v.journal_open = (None if v.life_open is not None else 0), False
    elif ev.key == pygame.K_j:
        v.journal_open, v.life_open = not v.journal_open, None
    return True


def main():
    pygame.init()
    pygame.display.set_caption('The Ninth Lamp')
    screen = pygame.display.set_mode((W, H))
    v = View(screen, world.World())
    v.setup = looks.new_setup()                              # the house rule: welcome, how to play, who rolls, your heroes
    v.shelf = saves.Shelf(os.path.dirname(os.path.abspath(SAVE)))
    v.look_for_saves()                                       # GEM-521: "Carry on" when a company is kept here
    clock = pygame.time.Clock()
    run = True
    while run:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                run = False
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

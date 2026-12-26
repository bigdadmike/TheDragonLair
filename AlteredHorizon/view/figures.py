"""figures.py - the slim 16x24 figure, portraits and faces, shared with The Ninth Lamp (Dexter's figure(), 12-07).
Copied from NinthLamp\\frame\\view\\play.py 0.3.1 so the two games draw people the same way. Our own pixels."""
import os

import pygame

from altered import looks

T, FH = 16, 24
_PORTRAITS = {}


def hero_look(h):
    return h.get('Look') or looks.default_look(h)


def _sh(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c[:3])


def figure(look, pale=False, frame=0):
    """A slim figure from a token's layers (looks.LAYERS): build, skin, hair and cut, armour, colour, cloak, in hand.
    16 x 24 of our own pixels; frame 1 is the other foot forward (the walk). Dexter 12-07: redrawn. A 5-wide head on a
    neck, shoulders that taper to a waist, lit from the upper left (a light column, a dark column), legs that step and
    arms that swing, and a dark rim so it reads on a painted map. Layer names, size and the two frames are unchanged."""
    s = pygame.Surface((T, FH), pygame.SRCALPHA)
    look = looks.draw_look(look)                              # Altered Horizon's layer names -> the shapes this draws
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
    elif hand == 'deck':                                       # Dexter 12-07 (AH-2): a deck at the hip, its screen lit, a lead up to the neck
        for dx in (0, 1, 2):
            px((hx - 1 + dx, rh), (40, 46, 60)); px((hx - 1 + dx, rh + 1), (40, 46, 60))
        px((hx, rh), (90, 240, 220)); px((hx + 1, rh), (60, 200, 255) if not f else (160, 255, 240))
        for i in range(1, rh - top - 6):
            px((hx - 1, rh - i), (60, 200, 255) if (i + f) % 3 == 0 else (30, 60, 90))
    elif hand == 'med kit':                                    # a white case with a red cross, carried low
        for dy in (0, 1, 2):
            for dx in (0, 1, 2):
                px((hx - 1 + dx, rh + dy), (236, 238, 240))
        px((hx, rh), (220, 50, 50)); px((hx, rh + 1), (220, 50, 50)); px((hx, rh + 2), (220, 50, 50)); px((hx - 1, rh + 1), (220, 50, 50)); px((hx + 1, rh + 1), (220, 50, 50))
        px((hx, rh - 1), (120, 124, 130))
    elif hand == 'long gun':                                   # carried muzzle up: a dark barrel, a stock at the hand
        for i in range(0, 9):
            px((hx, rh - i), (58, 62, 72) if i < 7 else (30, 32, 38))
        px((hx - 1, rh), wood); px((hx - 1, rh + 1), wood); px((hx, rh + 1), wood)
        px((hx + 1, rh - 3), (30, 32, 38)); px((hx, rh - 9), (150, 154, 162))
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



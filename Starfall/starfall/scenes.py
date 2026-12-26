"""scenes.py - Starfall's places as pictures, and your hold as a grid (Doc SF-5; owner 2026-12-02 00:48 "They both need
the full treatment": Ashfall's banners, store and backpack, for Starfall).

  port(): the port you are in, painted pixel by pixel in the old-console way (a low picture scaled up with hard
          edges): the sky and its stars, the ground by what the port is (fields, pits, sea and barges, foundry glow,
          tank farms, yards, a haven's wrecks, or a hub's ring station over its world), the port's lights in its flag's
          colour, and your ship on the pad. The same world is always the same picture.
  jump(): the long fall between ports: stars stretching into lines.
  hold(): your cargo lots as a grid of tiles, each good with its own icon (and an empty tile for a free lot), plus
          fuel and hull. Hover a tile for the good's card (glossary).
paint_rows() is pure (the tests read it); the rest draws on a Tk canvas."""
import os
import random
import zlib

try:
    import tkinter as tk
except ImportError:           # the tests read paint_rows() without a window
    tk = None

FLAG_LIGHTS = {'CH': (159, 180, 217), 'VA': (224, 122, 95), 'HA': (242, 193, 78), 'SA': (179, 146, 240), 'OS': (111, 211, 255), 'DO': (201, 162, 107),
               'CV': (123, 220, 181), 'RW': (255, 93, 93), 'LL': (255, 148, 77), 'FH': (184, 233, 134), '-': (139, 147, 168)}
GROUND = {'farm': ((70, 120, 50), (98, 150, 64)), 'mine': ((96, 80, 66), (128, 108, 88)), 'market': ((30, 70, 110), (50, 100, 140)),
          'foundry': ((50, 40, 40), (80, 56, 46)), 'depot': ((80, 84, 92), (104, 108, 116)), 'yard': ((60, 66, 76), (90, 96, 108)),
          'haven': ((60, 44, 40), (84, 60, 50)), 'hub': None, None: ((70, 66, 70), (92, 88, 92))}


def _c(t):
    return '#%02x%02x%02x' % tuple(max(0, min(255, int(v))) for v in t)


def _mix(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def paint_rows(name, pattern, flag, w=180, h=40):
    """The picture as h rows of w colours ('#rrggbb')."""
    r = random.Random(zlib.crc32(('%s|%s' % (name, pattern)).encode('utf-8')))
    _rr = r.randrange
    r.randrange = lambda a, b=None: _rr(a) if b is None else _rr(a, max(a + 1, b))      # narrow pictures never run out of room
    light = FLAG_LIGHTS.get(flag, FLAG_LIGHTS['-'])
    top, low = (4, 6, 16), (18, 22, 46)
    px = [[_mix(top, low, y / float(h)) for _ in range(w)] for y in range(h)]

    def put(x, y, c):
        if 0 <= x < w and 0 <= y < h:
            px[y][x] = c

    def box(x0, y0, x1, y1, c):
        for yy in range(int(y0), int(y1) + 1):
            for xx in range(int(x0), int(x1) + 1):
                put(xx, yy, c)
    for _ in range(w * h // 40):                                   # stars
        put(r.randrange(w), r.randrange(int(h * 0.7)), r.choice(((255, 255, 255), (180, 190, 210), (110, 120, 150))))
    ground_y = int(h * 0.72)
    if pattern == 'hub' or GROUND.get(pattern, GROUND[None]) is None:
        cx, cy, rad = int(w * 0.25), h + int(h * 0.9), int(h * 1.35)   # a world's limb below, and the ring station over it
        base = (40 + r.randrange(40), 70 + r.randrange(50), 110 + r.randrange(60))
        for y in range(h):
            for x in range(w):
                d = ((x - cx) ** 2 + ((y - cy) * 1.0) ** 2) ** 0.5
                if d < rad:
                    shade = 0.55 + 0.45 * max(0.0, min(1.0, (rad - d) / 10.0))
                    band = 1.0 + 0.08 * ((y // 3) % 2)
                    px[y][x] = tuple(v * shade * band for v in base)
                elif d < rad + 2:
                    px[y][x] = _mix(px[y][x], (120, 170, 230), 0.6)        # the air's thin glow
        sx, sy = int(w * 0.62), int(h * 0.42)
        for k in range(-26, 27):                                   # the ring, seen edge-on as an ellipse
            for t in (-1, 1):
                yy = sy + int(t * 7 * (1 - (k / 26.0) ** 2) ** 0.5)
                put(sx + k, yy, (150, 156, 170))
        box(sx - 3, sy - 9, sx + 3, sy + 9, (120, 126, 140))       # the spindle
        box(sx - 1, sy - 12, sx + 1, sy - 10, light)
        for k in range(-24, 25, 6):
            put(sx + k, sy, light)
        ground_y = h
    else:
        g1, g2 = GROUND.get(pattern, GROUND[None])
        for y in range(ground_y, h):
            for x in range(w):
                px[y][x] = g1 if (x // 6 + y // 2) % 3 else g2
        if pattern == 'farm':                                      # rows in the fields, silos
            for y in range(ground_y + 1, h, 2):
                for x in range(w):
                    if (x + y) % 9 < 4:
                        put(x, y, (120, 170, 70))
            for k in range(3):
                x0 = r.randrange(10, w - 20)
                box(x0, ground_y - 9, x0 + 4, ground_y - 1, (200, 196, 180))
                box(x0, ground_y - 10, x0 + 4, ground_y - 10, (150, 70, 50))
        elif pattern == 'mine':                                    # pits and a headframe
            for k in range(4):
                x0 = r.randrange(0, w - 16)
                box(x0, ground_y + 2, x0 + 12, ground_y + 4, (52, 44, 38))
            x0 = r.randrange(20, w - 40)
            for k in range(12):
                put(x0 + k // 2, ground_y - k, (150, 150, 156))
                put(x0 + 12 - k // 2, ground_y - k, (150, 150, 156))
            box(x0 + 4, ground_y - 13, x0 + 8, ground_y - 12, light)
        elif pattern == 'market':                                  # sea, barges with stalls
            for y in range(ground_y, h):
                for x in range(w):
                    if (x * 3 + y * 7) % 11 == 0:
                        put(x, y, (110, 160, 210))
            for k in range(5):
                x0 = r.randrange(0, w - 18)
                y0 = ground_y + r.randrange(1, h - ground_y - 2)
                box(x0, y0, x0 + 14, y0 + 1, (120, 84, 50))
                for s in range(0, 14, 4):
                    box(x0 + s, y0 - 2, x0 + s + 2, y0 - 1, r.choice(((220, 80, 70), (240, 200, 90), (90, 180, 220), light)))
        elif pattern == 'foundry':                                 # stacks with glow and smoke
            for k in range(4):
                x0 = r.randrange(5, w - 10)
                hh = r.randrange(8, 16)
                box(x0, ground_y - hh, x0 + 3, ground_y, (70, 60, 60))
                box(x0, ground_y - hh - 1, x0 + 3, ground_y - hh - 1, (255, 140, 60))
                for s in range(6):
                    put(x0 + 1 + s, ground_y - hh - 3 - s, (100, 96, 96))
            for x in range(w):
                if r.random() < 0.08:
                    put(x, ground_y, (255, 120, 40))
        elif pattern == 'depot':                                   # tank farms
            for k in range(6):
                x0 = r.randrange(0, w - 10)
                box(x0, ground_y - 6, x0 + 7, ground_y - 1, (170, 174, 182))
                box(x0, ground_y - 7, x0 + 7, ground_y - 7, (130, 134, 142))
                put(x0 + 3, ground_y - 8, light)
        elif pattern == 'yard':                                    # gantries with a hull in them
            for k in range(3):
                x0 = r.randrange(10, w - 30)
                for y in range(ground_y - 18, ground_y):
                    put(x0, y, (180, 170, 90))
                    put(x0 + 20, y, (180, 170, 90))
                box(x0, ground_y - 18, x0 + 20, ground_y - 18, (180, 170, 90))
                box(x0 + 3, ground_y - 9, x0 + 17, ground_y - 6, (110, 116, 128))
        elif pattern == 'haven':                                   # wrecks pulled up on the ground, a red light
            for k in range(5):
                x0 = r.randrange(0, w - 20)
                for s in range(14):
                    box(x0 + s, ground_y - (s % 5) - 2, x0 + s, ground_y - 1, (90 - s * 2, 70, 64))
            put(r.randrange(w), ground_y - 9, (255, 60, 60))
        for k in range(r.randrange(3, 6)):                         # the port: towers with lit windows
            x0 = r.randrange(int(w * 0.35), w - 8)
            hh = r.randrange(6, 14)
            box(x0, ground_y - hh, x0 + 4, ground_y - 1, (36, 40, 52))
            for y in range(ground_y - hh + 1, ground_y - 1, 2):
                for x in (x0 + 1, x0 + 3):
                    if r.random() < 0.6:
                        put(x, y, light if r.random() < 0.5 else (250, 220, 150))
            put(x0 + 2, ground_y - hh - 1, (255, 70, 70))
        pad_x = int(w * 0.12)                                      # the landing pad
        box(pad_x - 2, ground_y - 1, pad_x + 26, ground_y, (130, 130, 140))
        for x in range(pad_x - 2, pad_x + 27, 4):
            put(x, ground_y - 1, light)
    return [[_c(c) for c in row] for row in px], ground_y


SHIP = ["......xxxxxx............", "....xxxxxxxxxx..........", "..gxxxwwxxxxxxxxx.......", "eexxxxxxxxxxxxxxxxxx....",
        "eexxxxxxxxxxxxxxxxxxxx..", "eexxxxxxxxxxxxxxxxxx....", "..gxxxxxxxxxxxxxx.......", "....xxxxxxxxxx..........", "......xxxxxx............"]

_IMG = {}


def port_image(name, pattern, flag, w, h, zoom):
    key = (name, pattern, flag, w, h, zoom)
    if key not in _IMG:
        rows, gy = paint_rows(name, pattern, flag, w, h)
        pad_x = int(w * 0.12)
        pal = {'x': '#8aa4c0', 'w': '#9fd8ff', 'e': '#ffb040', 'g': '#c0c0c8'}
        sy = (gy - len(SHIP) - 1) if gy < h else int(h * 0.5)
        sx = pad_x if gy < h else int(w * 0.85) - 24
        for y, row in enumerate(SHIP):                             # your ship, on the pad (or riding near the station)
            for x, ch in enumerate(row):
                if ch in pal and 0 <= sy + y < h and 0 <= sx + x < w:
                    rows[sy + y][sx + x] = pal[ch]
        img = tk.PhotoImage(width=w, height=h)
        img.put(' '.join('{' + ' '.join(r) + '}' for r in rows))
        _IMG[key] = img.zoom(zoom, zoom)
        if len(_IMG) > 30:
            _IMG.pop(next(iter(_IMG)))
    return _IMG[key]


# ---------------------------------------------------------------- cargo icons (8 x 8: x body, w light, d dark)
CARGO = {
    'ore': (["........", "..xxx...", ".xwxxx..", "xxxxdxx.", "xxdxxxxx", ".xxxxdx.", "..xxxx..", "........"], (150, 130, 110)),
    'provisions': (["........", ".xxxxxx.", ".xwwwwx.", ".xdxxdx.", ".xxddxx.", ".xdxxdx.", ".xxxxxx.", "........"], (190, 150, 90)),
    'machinery': (["...x....", ".x.x.x..", "..xxx...", "xxxdxxx.", "..xxx...", ".x.x.x..", "...x....", "........"], (170, 176, 190)),
    # Gandor s18.1's five new bulk goods: Dexter's icons (data-drafts\cargo_icons_new.json, 16:36).
    'textiles': (["........", ".xxxxxx.", "xwwwwwxx", "xdxdxdxx", "xwwwwwxx", "xdxdxdxx", ".xxxxxx.", "........"], (170, 130, 190)),
    'chemicals': (["...xx...", "...xx...", "..xwwx..", ".xwxxdx.", "xwxxxxdx", "xxdddddx", ".xxxxxx.", "........"], (120, 200, 160)),
    'electronics': (["x.x.x.x.", "xxxxxxxx", "xwwddwwx", "xwdxxdwx", "xwdxxdwx", "xwwddwwx", "xxxxxxxx", "x.x.x.x."], (90, 150, 210)),
    'water': (["...x....", "..xwx...", ".xwwxx..", "xwwxxxx.", "xwxxxdx.", "xxxxddx.", ".xxdxx..", "..xxx..."], (120, 190, 230)),
    'munitions': (["........", ".x..x..x", "xwx.xw.x", "xwxxxwxx", "xxxxxxxx", "xdxxdxxd", "xdxxdxxd", "xxxxxxxx"], (170, 150, 90)),
    'stillwort': (["...xx...", "..xwwx..", ".xwxxwx.", "..xwwx..", "...xx...", "..x.x...", ".x..x...", "....x..."], (200, 170, 230)),          # Dexter's (16:36), for Gandor s19
    'medicine': (["........", "..xxxx..", ".xwwwwx.", ".xwddwx.", ".xddddx.", ".xwddwx.", "..xxxx..", "........"], (230, 230, 236)),
    'luxuries': (["........", "...w....", "..xwx...", ".xxwxx..", "xxxxxxx.", ".xxdxx..", "..xdx...", "...x...."], (210, 120, 230)),
    'data': (["x.x.x.x.", "xxxxxxx.", "xwwwwwx.", "xwddwwx.", "xwwwwwx.", "xxxxxxx.", "x.x.x.x.", "........"], (80, 200, 230)),
    'livecargo': (["xxxxxxx.", "x.x.x.x.", "x.xwx.x.", "x.xxx.x.", "x.x.x.x.", "x.x.x.x.", "xxxxxxx.", "........"], (160, 140, 110)),
    'arms': (["........", "........", "xxxxxxx.", "xwwwwxx.", ".xx.....", ".xx.....", ".x......", "........"], (120, 124, 130)),
    'contraband': (["........", ".xxxxxx.", ".xdwwdx.", ".xddwdx.", ".xddwdx.", ".xddddx.", ".xxwxxx.", "........"], (120, 60, 60)),
    'shipparts': (["........", ".xx.....", ".xwx....", "..xwx...", "...xwx..", "....xx..", ".....xx.", "........"], (190, 190, 200)),
    'raremetals': (["........", "........", "..xxxx..", ".xwwwwx.", "xxxxxxxx", "xddddddx", "........", "........"], (230, 200, 90)),
    'salvage': (["........", ".x..x...", ".xx.xx..", "xxdxdxx.", ".xxxxdx.", "..xdxx..", "...x....", "........"], (140, 110, 80)),
    'relics': (["........", "..xxx...", "...x....", "..xxx...", ".xwwdx..", ".xwddx..", "..xxx...", "........"], (200, 170, 120)),
    'coffee': (["........", ".xxxxx..", ".xwwwxx.", ".xdddxx.", ".xdddx..", ".xxxxx..", "........", "........"], (150, 90, 50)),
    'sealed': (["........", ".xxxxxx.", ".xwwwwx.", ".xdwwdx.", ".xwddwx.", ".xwddwx.", ".xxxxxx.", "........"], (190, 60, 60)),
    'dreamleaf': (["....xx..", "...xwx..", "..xwxx..", ".xwxxx..", ".xxxx...", "..xx....", ".x......", "........"], (140, 220, 110)),
}
CARGO.setdefault('freight', (["........", ".xxxxxx.", ".xwdwdx.", ".xxxxxx.", ".xwdwdx.", ".xxxxxx.", ".x....x.", "........"], (200, 160, 90)))
CARGO.setdefault('mail', (["........", ".xxxxxx.", ".xwwwwx.", ".xdwwdx.", ".xwddwx.", ".xxxxxx.", "........", "........"], (120, 170, 230)))
CARGO.setdefault('settlers', (["...xx...", "..xwwx..", "...xx...", ".xxxxxx.", "x.xxxx.x", "..x..x..", "..x..x..", "........"], (210, 190, 150)))
CARGO.setdefault('berth', (["........", "..xxxx..", ".xwwwwx.", ".xwddwx.", ".xwwwwx.", "..xxxx..", "........", "........"], (160, 220, 220)))
_ICON = {}


def cargo_icon(good, zoom=4):
    key = (good, zoom)
    if key not in _ICON:
        rows, col = CARGO.get(good, CARGO['provisions'])
        pal = {'x': _c(col), 'w': _c(tuple(min(255, v * 1.4) for v in col)), 'd': _c(tuple(v * 0.55 for v in col))}
        img = tk.PhotoImage(width=8, height=8)
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch in pal:
                    img.put(pal[ch], (x, y))
        _ICON[key] = img.zoom(zoom, zoom)
    return _ICON[key]


def good_name(good):
    from . import core
    t = core.by_file('trade.json')
    if good == 'sealed':
        return 'a sealed lot'
    words = {'freight': 'Freight (the shipper\'s)', 'mail': 'The Charter mail', 'settlers': 'Settlers', 'berth': 'A sleeper\'s berth'}
    if good in words:
        return words[good]
    for g in t.get('Bulk', []) + t.get('Specialty', []):
        if g['Id'] == good:
            return g['Name']
    return good.title()


def lots(ship, state=None):
    """[(good or None)] one per cargo lot: what fills each, empty lots last. SF-48 (owner 18:00 "I have half a hold
    available" while the hold said 8/8): with the state, every lot the hold counts is drawn - freight, the mail lot,
    settlers, a sleeper's berth - so the picture and the number always agree."""
    out = []
    for good, n in sorted((ship.get('Cargo') or {}).items()):
        out += [good] * int(round(float(n)))
    out += ['sealed'] * int(ship.get('Sealed', 0) or 0)       # a commission's sealed lot (SF-6: the tile showed empty)
    spec = [l['Id'] for l in (ship.get('Spec') or [])]          # SF-16: specialty lots, two half-lots of data share a tile
    data = spec.count('data')
    out += sorted(g for g in spec if g != 'data') + ['data'] * ((data + 1) // 2)
    if state is not None:
        from . import freight as _fr
        out += ['freight'] * sum(int(f.get('Lots', 0)) for f in ship.get('Freight', []))
        out += ['mail'] * (1 if state.get('MailContract') else 0)
        out += ['settlers'] * ((int(ship.get('Settlers', 0) or 0) + 9) // 10)
        out += ['berth'] * (1 if 'boat-survivor-aboard' in state.get('Flags', []) and 'survivor-known' not in state.get('Flags', []) else 0)
    out = out[:int(ship.get('Holds', 8))]
    return out + [None] * (int(ship.get('Holds', 8)) - len(out))


SHORT = {'ore': 'ORE', 'provisions': 'FOOD', 'machinery': 'MACH', 'sealed': 'SEAL', 'data': 'DATA', 'freight': 'FRT', 'mail': 'MAIL',
         'settlers': 'PPL', 'berth': 'BED', 'textiles': 'TEXT', 'chemicals': 'CHEM', 'electronics': 'ELEC', 'water': 'WATR',
         'munitions': 'MUNI', 'stillwort': 'WORT'}


def hold(cv, x, y, ship, on_hover=None, paid=None, state=None):
    """The hold at (x, y), framed (owner 16:05 "not plain enough still, maybe a frame"): the tiles, each with a short
    name under its picture, and beside them THE MANIFEST - what is aboard in words, how many, and what you paid."""
    cells = lots(ship, state)
    many = len(cells)                                     # GEM-503: a big ship's hold keeps to the picture's height
    cols, size, gap, zoom = (4, 36, 3, 3) if many <= 12 else ((6, 24, 2, 2) if many <= 24 else (8, 17, 2, 1 if many > 48 else 2) if many <= 40 else (12, 11, 2, 1))
    full = sum(1 for c in cells if c)
    rows = (many + cols - 1) // cols
    wide = 4 * 39
    mx = x + wide + 10
    bottom = y + 22 + rows * (size + gap) + 32
    cv.create_rectangle(x - 6, y - 4, x + wide + 176, bottom, outline='#3a4a7a', width=1)
    cv.create_text(x, y, anchor='nw', text='HOLD %d/%d' % (full, len(cells)),
                   fill='#f2c14e', font=('Consolas', 9, 'bold'))
    imgs = []
    for i, good in enumerate(cells):
        cx, cy = x + (i % cols) * (size + gap), y + 18 + (i // cols) * (size + gap)
        tag = 'lot%d' % i
        cv.create_rectangle(cx, cy, cx + size, cy + size, fill='#131a30', outline='#4a5a8c' if good else '#1d2747', tags=tag)
        if good:
            im = cargo_icon(good, zoom)
            imgs.append(im)
            cv.create_image(cx + size // 2, cy + size // 2 - (5 if zoom == 3 else 0), image=im, tags=tag)
            zoom == 3 and cv.create_text(cx + size // 2, cy + size - 6, text=SHORT.get(good, good[:4].upper()), fill='#d7deee', font=('Consolas', 7, 'bold'), tags=tag)
            if on_hover:
                cv.tag_bind(tag, '<Enter>', lambda e, g=good: on_hover(good_name(g), e), add='+')
                cv.tag_bind(tag, '<Leave>', lambda e: on_hover(None, e), add='+')
        elif zoom == 3:
            cv.create_text(cx + size // 2, cy + size // 2, text='empty', fill='#7f8bab', font=('Consolas', 7), tags=tag)
    cv.create_text(mx, y, anchor='nw', text=ship['Name'].upper()[:20], fill='#f2c14e', font=('Consolas', 9, 'bold'))
    counts = {}
    for c in cells:
        if c:
            counts[c] = counts.get(c, 0) + 1
    ly = y + 18
    if not counts:
        cv.create_text(mx, ly, anchor='nw', text='the hold is empty', fill='#7f8bab', font=('Consolas', 9))
    for good, n in sorted(counts.items(), key=lambda kv: -kv[1]):
        cv.create_text(mx, ly, anchor='nw', text='%d  %s' % (n, good_name(good)), fill='#d7deee', font=('Consolas', 9, 'bold'))
        if paid and paid.get(good):
            cv.create_text(mx + 14, ly + 13, anchor='nw', text='paid %s a lot' % '{:,}'.format(int(paid[good])), fill='#7f8bab', font=('Consolas', 8))
            ly += 13
        ly += 16
    if counts and len(cells) - full:
        cv.create_text(mx, ly, anchor='nw', text='%d  empty' % (len(cells) - full), fill='#7f8bab', font=('Consolas', 9))
    yb = y + 22 + rows * (size + gap)
    fuel, top = int(ship.get('Fuel', 0)), int(ship.get('MaxFuel', 1))
    cv.create_text(x, yb, anchor='nw', text='FUEL', fill='#7f8bab', font=('Consolas', 8))
    for k in range(top):
        cv.create_rectangle(x + 36 + k * 18, yb + 1, x + 50 + k * 18, yb + 10, fill='#6fd3ff' if k < fuel else '#1d2747', outline='')
    cv.create_text(x, yb + 16, anchor='nw', text='HULL', fill='#7f8bab', font=('Consolas', 8))
    frac = max(0.0, min(1.0, ship['Hp'] / float(ship['MaxHp'] or 1)))
    cv.create_rectangle(x + 36, yb + 17, x + 36 + 120, yb + 26, fill='#1d2747', outline='')
    cv.create_rectangle(x + 36, yb + 17, x + 36 + int(120 * frac), yb + 26, fill='#8fe08f' if frac > 0.25 else '#ff7a6b', outline='')
    cv.create_text(x + 160, yb + 14, anchor='nw', text='%d/%d' % (ship['Hp'], ship['MaxHp']), fill='#d7deee', font=('Consolas', 8))
    cv._hold_imgs = imgs
    return wide + 176


def jump(cv, root, gen_holder, w, h, frames=16):
    """The long fall: stars stretch into lines from the centre, then settle."""
    r = random.Random()
    stars = [(r.uniform(-1, 1), r.uniform(-1, 1)) for _ in range(90)]
    gen_holder._jump = gen = getattr(gen_holder, '_jump', 0) + 1
    cx, cy = w / 2.0, h / 2.0

    def frame(k):
        if not cv.winfo_exists() or gen_holder._jump != gen:
            return
        cv.delete('jump')
        s = k / float(frames)
        if k < frames - 2:
            cv.create_rectangle(0, 0, w, h, fill='#02030a', outline='', tags='jump')     # out in the dark, until you arrive
        for dx, dy in stars:
            x1, y1 = cx + dx * cx * (0.2 + s), cy + dy * cy * (0.2 + s)
            x2, y2 = cx + dx * cx * (0.2 + s * 2.2), cy + dy * cy * (0.2 + s * 2.2)
            x1, x2 = max(0, min(w, x1)), max(0, min(w, x2))
            y1, y2 = max(0, min(h, y1)), max(0, min(h, y2))
            cv.create_line(x1, y1, x2, y2, fill='#c8d8ff' if k < frames - 3 else '#5a6480', tags='jump')
        if k < frames:
            root.after(40, lambda: frame(k + 1))
        else:
            cv.delete('jump')
    frame(0)


# ---------------------------------------------------------------- the title (SF-7; owner 00:48 "the full treatment":
# Ashfall's title is animated, so Starfall's is too): three layers of stars drifting at their own speeds, a lane buoy
# blinking, and now and then a packet crossing with her drive lit; the name over it all.
def title(cv, root, holder, w, h):
    r = random.Random(11)
    layers = [[(r.uniform(0, w), r.uniform(0, h)) for _ in range(n)] for n in (90, 50, 24)]
    speeds, cols, sizes = (0.3, 0.8, 1.8), ('#4a5470', '#9aa6c4', '#ffffff'), (1, 1, 2)
    holder._title_gen = gen = getattr(holder, '_title_gen', 0) + 1
    ship = ship_photo('#8aa4c0', 3)
    cv._title_ship = ship
    mark = cv._title_mark = wordmark(w, root)

    def frame(k):
        try:
            if not cv.winfo_exists() or holder._title_gen != gen:
                return
        except Exception:
            return
        cv.delete('all')
        cv.create_rectangle(0, 0, w, h, fill='#03050c', outline='')
        for layer, sp, col, sz in zip(layers, speeds, cols, sizes):
            for x, y in layer:
                xx = (x - k * sp) % w
                cv.create_rectangle(xx, y, xx + sz, y + sz, fill=col, outline='')
        bx, by = int(w * 0.8), int(h * 0.7)                       # a lane buoy
        cv.create_line(bx, by - 8, bx, by + 8, fill='#5a6480')
        if (k // 10) % 3 == 0:
            cv.create_oval(bx - 3, by - 11, bx + 3, by - 5, fill='#f2c14e', outline='')
        t = k % 260                                               # a packet crossing, now and then
        if t < 140:
            sx = -80 + t * (w + 160) / 140.0
            cv.create_image(sx, h * 0.62, image=ship)
            for j in range(6):
                cv.create_line(sx - 40 - j * 6, h * 0.62 - 3 + (j % 2) * 6, sx - 46 - j * 6, h * 0.62 - 3 + (j % 2) * 6, fill='#ffb040')
        if mark:                                                  # 0.15.8: Dexter's wordmark (GEM-724); the words alone if it will not load
            cv.create_image(w // 2, h // 2, image=mark)
        else:
            cv.create_text(w // 2, h * 0.34, text='THE MARIGOLD COMPACT', fill='#f2c14e', font=('Consolas', 34, 'bold'))
            cv.create_text(w // 2, h * 0.34 + 44, text='A Space Trading Game', fill='#f5b233', font=('Consolas', 14, 'bold'))
        root.after(60, lambda: frame(k + 1))
    frame(0)


def wordmark(w, root):
    """The title as a picture, the wide one or the small one, or None."""
    here = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data')
    try:
        return tk.PhotoImage(master=root, file=os.path.join(here, 'wordmark-780.png' if w >= 840 else 'wordmark-560.png'))
    except Exception:
        return None


_SHIPS = {}


def ship_photo(colour, zoom):
    key = (colour, zoom)
    if key not in _SHIPS:
        pal = {'x': colour, 'w': '#9fd8ff', 'e': '#ffb040', 'g': '#c0c0c8'}
        img = tk.PhotoImage(width=24, height=len(SHIP))
        for y, row in enumerate(SHIP):
            for x, ch in enumerate(row):
                if ch in pal:
                    img.put(pal[ch], (x, y))
        _SHIPS[key] = img.zoom(zoom, zoom)
    return _SHIPS[key]


# ---------------------------------------------------------------- the Long (SF-9; Ashfall's camp, for Starfall)
def galley_rows(seed, w=150, h=40):
    """The ship's galley in the Long, as h rows of w colours: ribbed hull, a long porthole with the stars stretched into
    lines, a table, a lamp. Same seed, same room."""
    r = random.Random(zlib.crc32(str(seed).encode('utf-8')))
    wall, rib, floor = (28, 32, 44), (40, 46, 62), (18, 20, 28)
    px = [[wall for _ in range(w)] for _ in range(h)]

    def box(x0, y0, x1, y1, c):
        for yy in range(max(0, y0), min(h, y1 + 1)):
            for xx in range(max(0, x0), min(w, x1 + 1)):
                px[yy][xx] = c
    for x in range(0, w, 12):                                     # the ribs
        box(x, 0, x + 1, h - 1, rib)
    box(0, h - 8, w - 1, h - 1, floor)
    px0, py0, px1, py1 = int(w * 0.3), 4, int(w * 0.9), 16        # the porthole, the Long outside
    box(px0 - 1, py0 - 1, px1 + 1, py1 + 1, (90, 96, 110))
    box(px0, py0, px1, py1, (4, 6, 16))
    for _ in range(26):
        y = r.randrange(py0, py1 + 1)
        x = r.randrange(px0, px1 - 6)
        ln = r.randrange(3, 9)
        for k in range(ln):
            if x + k <= px1:
                c = 120 + int(135 * k / ln)
                px[y][x + k] = (c, c, min(255, c + 30))
    box(int(w * 0.18), h - 15, int(w * 0.82), h - 13, (96, 70, 48))   # the table
    box(int(w * 0.2), h - 12, int(w * 0.21), h - 9, (70, 52, 36))
    box(int(w * 0.79), h - 12, int(w * 0.8), h - 9, (70, 52, 36))
    lx = int(w * 0.5)                                             # the lamp over it
    box(lx, 0, lx, 5, (60, 60, 66))
    box(lx - 2, 6, lx + 2, 7, (242, 193, 78))
    for k in range(3):                                            # mugs
        mx = int(w * 0.3) + k * int(w * 0.18)
        box(mx, h - 17, mx + 1, h - 16, (200, 196, 186))
    return [[_c(c) for c in row] for row in px]


_GALLEY = {}


def galley(cv, x, y, seed, w, h, zoom, faces):
    """The galley picture with the crew's faces round the table. faces: [PhotoImage] (32 px each)."""
    key = (seed, w, h, zoom)
    if key not in _GALLEY:
        img = tk.PhotoImage(width=w, height=h)
        img.put(' '.join('{' + ' '.join(r) + '}' for r in galley_rows(seed, w, h)))
        _GALLEY[key] = img.zoom(zoom, zoom)
        if len(_GALLEY) > 8:
            _GALLEY.pop(next(iter(_GALLEY)))
    cv.create_image(x, y, anchor='nw', image=_GALLEY[key])
    n = len(faces)
    table_y = y + (h - 15) * zoom
    for i, f in enumerate(faces[:5]):
        fx = x + int(w * zoom * (0.24 + 0.52 * (i + 0.5) / max(1, min(n, 5))))
        cv.create_image(fx, table_y - 2, anchor='s', image=f)
    return _GALLEY[key]

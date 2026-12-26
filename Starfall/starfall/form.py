"""form.py - how your wanderer looks, chosen in the character maker (Doc 1.9.25; owner 2026-12-01 23:22: "we want them to
feel like they can customize their form, which is dictated by role and origin").

A portrait is a 32x32 grid of colours, built in layers: backdrop, body and coat, the head your ORIGIN gives you (a
changed human's growths, a beast's stock, rootfolk leaves, a machine's head), then the kit your ROLE gives you. Each
layer has a few choices. No Tk and no Pillow here: grid() returns rows of colours, which the window turns into a picture.
The same form always draws the same picture (its own Random from the choices, never the game's dice).
"""
import random
import zlib

SKIN = {'Pale': (232, 196, 160), 'Fair': (214, 168, 128), 'Olive': (186, 140, 98), 'Brown': (150, 100, 66), 'Deep': (104, 68, 44),
        'Ashen': (176, 170, 160)}
HAIR = {'Black': (30, 26, 24), 'Brown': (90, 60, 36), 'Red': (150, 64, 34), 'Blond': (200, 170, 100), 'Grey': (150, 146, 140),
        'White': (226, 222, 214)}
COAT = {'Rust': (150, 74, 40), 'Ash': (92, 84, 76), 'Olive': (84, 92, 52), 'Navy': (48, 56, 84), 'Wine': (110, 44, 54),
        'Sand': (170, 140, 96), 'Black': (40, 36, 34), 'Teal': (40, 96, 96)}
GLOWS = {'Green': (130, 230, 100), 'Violet': (190, 120, 255), 'Amber': (250, 190, 80), 'Blue': (100, 180, 255), 'Red': (255, 90, 70)}
FUR = {'Tan': (170, 128, 80), 'Brown': (110, 76, 46), 'Grey': (130, 126, 120), 'Black': (46, 42, 40), 'White': (220, 214, 204),
       'Ginger': (200, 110, 50)}
BARK = {'Oak': (118, 92, 62), 'Birch': (200, 194, 176), 'Dark': (70, 54, 40), 'Moss': (92, 110, 60)}
METAL = {'Steel': (120, 118, 124), 'Brass': (170, 140, 70), 'Rust': (140, 80, 50), 'White': (210, 210, 214), 'Black': (54, 54, 60)}

COMMON = [('Hair', ['Short', 'Long', 'Shaved', 'Hood', 'Crest', 'Braid']), ('HairColour', list(HAIR)), ('Coat', list(COAT)),
          ('Marks', ['None', 'Scar', 'Paint', 'Freckles'])]
ORIGIN_PARTS = {
    'pure': [('Skin', list(SKIN))],
    'changed': [('Skin', list(SKIN)), ('Growth', ['Crown', 'Horns', 'Ridge', 'Third eye']), ('Glow', list(GLOWS))],
    'beast': [('Fur', list(FUR)), ('Eyes', ['Amber', 'Green', 'Blue', 'Red'])],
    'root': [('Bark', list(BARK)), ('Crown', ['Leaves', 'Blossoms', 'Moss', 'Thorns']), ('Glow', list(GLOWS))],
    'machine': [('Head', ['Box', 'Dome', 'Visor']), ('Plating', list(METAL)), ('Glow', list(GLOWS)), ('Antenna', ['Yes', 'No'])],
}
ROLE_KIT = {'warden': ['Plates', 'Helmet', 'Spiked collar'], 'tinker': ['Goggles', 'Welding mask', 'Headlamp'],
            'psion': ['Glow band', 'Brow mark', 'Rune hood'], 'speaker': ['Wide hat', 'Earrings', 'Long scarf'],
            'rover': ['Bandolier', 'Hood and scarf', 'Spyglass']}
WORDS = {'Hair': 'Hair', 'HairColour': 'Hair colour', 'Coat': 'Coat', 'Marks': 'Marks', 'Skin': 'Skin', 'Growth': 'Growth',
         'Glow': 'Glow', 'Fur': 'Fur', 'Eyes': 'Eyes', 'Bark': 'Bark', 'Crown': 'Crown', 'Head': 'Head', 'Plating': 'Plating',
         'Antenna': 'Antenna', 'Kit': 'Kit'}
EYE = {'Amber': (240, 180, 80), 'Green': (130, 210, 100), 'Blue': (110, 170, 230), 'Red': (230, 80, 60)}


DICE = {'Bone': ((226, 214, 190), (40, 30, 20)), 'Rust': ((170, 84, 44), (250, 230, 200)), 'Jade': ((60, 140, 100), (240, 250, 230)),
        'Night': ((40, 40, 60), (220, 200, 120)), 'Blood': ((140, 30, 36), (250, 220, 200)), 'Glass': ((110, 170, 210), (20, 30, 50)),
        'Brass': ((190, 150, 60), (40, 30, 10)), 'Ash': ((90, 86, 82), (240, 236, 226))}            # body, ink
CRITS = {'Gold': (255, 210, 80), 'Glow': (150, 255, 110), 'White fire': (255, 250, 230), 'Violet': (200, 130, 255), 'Ember': (255, 120, 50)}


def dice_of(f):
    """(body, ink, crit) colours of someone's dice: the set they chose in the character maker, else bone and gold."""
    f = f or {}
    body, ink = DICE.get(f.get('Dice'), DICE['Bone'])
    return body, ink, CRITS.get(f.get('Crit'), CRITS['Gold'])


def parts(origin, role):
    """[(key, [choices])] for this origin and role: the origin's body first, then the role's kit, then the rest.
    Beasts and machines have no hair; machines have no marks."""
    out = list(ORIGIN_PARTS.get(origin, ORIGIN_PARTS['pure']))
    out.append(('Kit', ROLE_KIT.get(role, ['Plates'])))
    for k, v in COMMON:
        if origin in ('beast', 'machine') and k in ('Hair', 'HairColour'):
            continue
        if origin == 'root' and k in ('Hair', 'HairColour'):
            continue
        if origin == 'machine' and k == 'Marks':
            continue
        out.append((k, v))
    return out


def default(origin, role, name='', stock=''):
    """A starting look, steady for the same name (so a ready-made wanderer always looks the same)."""
    r = random.Random(zlib.crc32(('%s|%s|%s|%s' % (origin, role, name, stock)).encode('utf-8')))
    f = {'Origin': origin, 'Role': role, 'Stock': stock}
    for k, v in parts(origin, role):
        f[k] = r.choice(v)
    if 'Marks' in f and r.random() < 0.5:
        f['Marks'] = 'None'
    f['Dice'] = r.choice(list(DICE))
    f['Crit'] = 'Gold'
    return f


def randomise(f, seed):
    r = random.Random(seed)
    for k, v in parts(f.get('Origin', 'pure'), f.get('Role', 'warden')):
        f[k] = r.choice(v)
    return f


def fit(f, origin, role, stock=''):
    """Keep what still fits after the origin or role changed; fill the rest from a default."""
    base = default(origin, role, '', stock)
    out = {'Origin': origin, 'Role': role, 'Stock': stock}
    for k, v in parts(origin, role):
        out[k] = f.get(k) if f.get(k) in v else base[k]
    out['Dice'] = f.get('Dice') if f.get('Dice') in DICE else base['Dice']
    out['Crit'] = f.get('Crit') if f.get('Crit') in CRITS else base['Crit']
    return out


# ------------------------------------------------------------------ drawing
def _mix(a, b, t):
    return tuple(int(x + (y - x) * t) for x, y in zip(a, b))


def _dark(c, f=0.7):
    return tuple(int(v * f) for v in c)


class _Canvas(object):
    def __init__(self, n=32, bg=(40, 33, 27)):
        self.n = n
        self.px = [[bg] * n for _ in range(n)]

    def put(self, x, y, c):
        if 0 <= x < self.n and 0 <= y < self.n and c is not None:
            self.px[y][x] = c

    def rect(self, x0, y0, x1, y1, c):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.put(x, y, c)

    def line(self, x0, y0, x1, y1, c):
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(n + 1):
            self.put(int(round(x0 + (x1 - x0) * i / float(n))), int(round(y0 + (y1 - y0) * i / float(n))), c)

    def oval(self, x0, y0, x1, y1, c):
        cx, cy, rx, ry = (x0 + x1) / 2.0, (y0 + y1) / 2.0, (x1 - x0) / 2.0 + 0.5, (y1 - y0) / 2.0 + 0.5
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1.0:
                    self.put(x, y, c)


def grid(f):
    """Rows of (r, g, b) for this form: the 32x32 portrait."""
    o, role = f.get('Origin', 'pure'), f.get('Role', 'warden')
    r = random.Random(zlib.crc32(repr(sorted((k, v) for k, v in f.items() if k not in ('Dice', 'Crit'))).encode('utf-8')))
    glow = GLOWS.get(f.get('Glow'), (240, 180, 80))
    cv = _Canvas()
    for y in range(32):                                           # backdrop: a dithered glow behind the head
        for x in range(32):
            d = ((x - 16) ** 2 + (y - 13) ** 2) ** 0.5 / 16.0
            if d < 0.9 and r.random() < (0.9 - d):
                cv.put(x, y, _mix((52, 43, 35), glow, 0.35) if d < 0.5 else (52, 43, 35))
    for _ in range(14):
        cv.put(r.randrange(32), r.randrange(32), (110, 100, 90))
    coat = COAT.get(f.get('Coat'), (92, 78, 60))
    if o == 'machine':
        coat = _mix(METAL.get(f.get('Plating'), (120, 118, 124)), coat, 0.35)
    cv.rect(6, 24, 25, 31, coat)                                  # shoulders and chest
    cv.rect(4, 26, 27, 31, coat)
    cv.line(6, 24, 25, 24, _mix(coat, (255, 255, 255), 0.2))
    cv.line(15, 25, 15, 31, _dark(coat))
    if o == 'machine':
        _machine(cv, f, glow)
    elif o == 'beast':
        _beast(cv, f)
    elif o == 'root':
        _root(cv, f, glow)
    else:
        _human(cv, f, glow, o == 'changed')
    _kit(cv, f, role, coat, glow)
    return cv.px


def _face_box(cv, skin, x0=11, y0=8, w=10, h=13, eyes=(30, 24, 20)):
    cv.rect(13, 20, 18, 24, _dark(skin, 0.82))                    # neck
    cv.rect(x0, y0, x0 + w - 1, y0 + h - 1, skin)
    cv.rect(x0, y0 + h - 2, x0 + w - 1, y0 + h - 1, _dark(skin, 0.85))
    cv.put(x0 - 1, y0 + 6, skin)
    cv.put(x0 + w, y0 + 6, skin)
    for x in (x0 + 2, x0 + 3, x0 + w - 4, x0 + w - 3):
        cv.put(x, y0 + 5, eyes)
    cv.line(x0 + 3, y0 + 9, x0 + w - 4, y0 + 9, _mix(skin, (120, 60, 50), 0.5))


def _hair(cv, f, skin):
    style, col = f.get('Hair', 'Short'), HAIR.get(f.get('HairColour'), (90, 60, 36))
    if style == 'Short':
        cv.rect(10, 6, 21, 9, col)
        cv.rect(10, 10, 10, 13, col)
        cv.rect(21, 10, 21, 13, col)
    elif style == 'Long':
        cv.rect(10, 6, 21, 9, col)
        cv.rect(9, 9, 10, 24, col)
        cv.rect(21, 9, 22, 24, col)
    elif style == 'Shaved':
        cv.line(11, 7, 20, 7, _mix(skin, col, 0.4))
    elif style == 'Hood':
        hood = _mix(COAT.get(f.get('Coat'), (92, 78, 60)), (0, 0, 0), 0.25)
        cv.oval(7, 3, 24, 26, hood)
        cv.rect(11, 8, 20, 20, skin)
        cv.rect(11, 8, 20, 8, _dark(hood))
    elif style == 'Crest':
        cv.rect(14, 2, 17, 8, col)
        cv.rect(15, 1, 16, 1, col)
    elif style == 'Braid':
        cv.rect(10, 6, 21, 9, col)
        for y in range(9, 26, 2):
            cv.put(22, y, col)
            cv.put(23, y + 1, col)


def _marks(cv, f, skin):
    m = f.get('Marks', 'None')
    if m == 'Scar':
        cv.line(17, 10, 19, 16, _mix(skin, (150, 70, 60), 0.6))
    elif m == 'Paint':
        cv.line(11, 15, 14, 15, (180, 50, 40))
        cv.line(17, 15, 20, 15, (180, 50, 40))
    elif m == 'Freckles':
        for x, y in ((12, 15), (14, 16), (17, 15), (19, 16), (13, 17)):
            cv.put(x, y, _dark(skin, 0.72))


def _human(cv, f, glow, changed):
    skin = SKIN.get(f.get('Skin'), (214, 168, 128))
    if f.get('Hair') == 'Hood':
        _face_box(cv, skin)
        _hair(cv, f, skin)
        for x in (13, 14, 17, 18):
            cv.put(x, 13, (30, 24, 20))
        cv.line(14, 17, 17, 17, _mix(skin, (120, 60, 50), 0.5))
    else:
        _face_box(cv, skin)
        _hair(cv, f, skin)
    _marks(cv, f, skin)
    if changed:
        g = f.get('Growth', 'Crown')
        bump = _mix(skin, (150, 130, 110), 0.6)
        if g == 'Crown':
            for x, y, rr in ((11, 6, 1), (15, 4, 2), (20, 5, 2), (22, 8, 1)):
                cv.oval(x - rr, y - rr, x + rr, y + rr, bump)
        elif g == 'Horns':
            cv.line(11, 8, 8, 2, (200, 190, 170))
            cv.line(12, 8, 9, 3, (180, 170, 150))
            cv.line(20, 8, 23, 2, (200, 190, 170))
            cv.line(19, 8, 22, 3, (180, 170, 150))
        elif g == 'Ridge':
            for y in range(4, 12, 2):
                cv.rect(15, y, 16, y + 1, _mix(bump, glow, 0.3))
        elif g == 'Third eye':
            cv.rect(15, 10, 16, 11, glow)
        cv.put(13, 13, glow)
        cv.put(14, 13, glow)


BEAST_HEADS = {
    # stock: (ears, muzzle) shapes, drawn by _beast
    'hound': 'pointy', 'bear': 'round', 'raptor': 'beak', 'hare': 'long', 'rat': 'round', 'cat': 'pointy', 'crow': 'beak',
    'turtle': 'shell', 'boar': 'tusk', 'bat': 'wing', 'otter': 'round', 'goat': 'horn',
}


def _beast(cv, f):
    fur = FUR.get(f.get('Fur'), (150, 112, 72))
    fur2 = _dark(fur, 0.78)
    eye = EYE.get(f.get('Eyes'), (240, 180, 80))
    kind = BEAST_HEADS.get(f.get('Stock') or 'hound', 'pointy')
    cv.rect(13, 20, 18, 24, fur2)
    cv.rect(11, 8, 20, 20, fur)
    if kind in ('beak',):
        cv.rect(18, 13, 25, 16, (210, 170, 60))
        cv.line(19, 16, 24, 16, (170, 130, 40))
    elif kind == 'shell':
        cv.oval(9, 5, 22, 12, (80, 100, 60))
        cv.rect(18, 13, 23, 17, fur)
    elif kind == 'tusk':
        cv.rect(18, 13, 25, 18, fur)
        cv.put(25, 15, (30, 24, 20))
        cv.line(19, 18, 20, 15, (230, 220, 200))
    else:
        cv.rect(18, 13, 25, 18, fur)
        cv.put(25, 14, (30, 24, 20))
    if kind == 'pointy':
        cv.line(11, 9, 9, 1, fur2)
        cv.line(12, 8, 10, 2, fur2)
        cv.line(16, 7, 18, 0, fur2)
        cv.line(17, 8, 19, 1, fur2)
    elif kind == 'round':
        cv.oval(9, 4, 13, 8, fur2)
        cv.oval(18, 4, 22, 8, fur2)
    elif kind == 'long':
        cv.rect(11, 0, 12, 8, fur2)
        cv.rect(16, 0, 17, 8, fur2)
    elif kind == 'horn':
        cv.line(12, 8, 9, 2, (200, 190, 160))
        cv.line(18, 8, 21, 2, (200, 190, 160))
    elif kind == 'wing':
        cv.line(11, 9, 6, 3, fur2)
        cv.line(20, 9, 25, 3, fur2)
        cv.line(6, 3, 10, 7, fur2)
        cv.line(25, 3, 21, 7, fur2)
    cv.put(17, 12, eye)
    cv.put(18, 12, eye)


def _root(cv, f, glow):
    bark = BARK.get(f.get('Bark'), (118, 92, 62))
    cv.rect(13, 20, 18, 24, _dark(bark))
    cv.rect(11, 8, 20, 20, bark)
    for x in range(11, 21, 2):
        cv.line(x, 8, x + 1, 20, _dark(bark, 0.82))
    for x in (13, 14, 17, 18):
        cv.put(x, 13, glow)
    crown = f.get('Crown', 'Leaves')
    spots = ((10, 5), (13, 3), (17, 2), (21, 4), (23, 7), (8, 8))
    for x, y in spots:
        if crown == 'Leaves':
            cv.rect(x, y, x + 2, y + 1, (84, 150, 70))
            cv.put(x + 1, y + 2, (60, 110, 50))
        elif crown == 'Blossoms':
            cv.rect(x, y, x + 1, y + 1, (230, 150, 180))
            cv.put(x + 1, y + 1, (250, 220, 120))
        elif crown == 'Moss':
            cv.rect(x - 1, y + 1, x + 2, y + 3, (92, 120, 60))
        elif crown == 'Thorns':
            cv.line(x + 1, y + 4, x + 1, y, (60, 44, 30))
            cv.put(x + 1, y - 1, (140, 120, 100))


def _machine(cv, f, glow):
    metal = METAL.get(f.get('Plating'), (120, 118, 124))
    head = f.get('Head', 'Box')
    cv.rect(13, 20, 18, 24, _dark(metal, 0.6))
    if head == 'Dome':
        cv.oval(9, 5, 22, 21, metal)
        cv.line(11, 9, 20, 9, _mix(metal, (255, 255, 255), 0.25))
    else:
        cv.rect(10, 7, 21, 20, metal)
        cv.rect(10, 7, 21, 8, _mix(metal, (255, 255, 255), 0.25))
    if head == 'Visor':
        cv.rect(11, 12, 20, 14, (20, 20, 24))
        cv.line(12, 13, 19, 13, glow)
    else:
        cv.rect(14, 11, 17, 14, glow)
        cv.put(15, 12, _mix(glow, (255, 255, 255), 0.6))
    cv.rect(12, 18, 19, 19, _dark(metal, 0.6))
    for x in (11, 20):
        cv.put(x, 9, _dark(metal, 0.6))
        cv.put(x, 18, _dark(metal, 0.6))
    if f.get('Antenna', 'Yes') == 'Yes':
        cv.line(19, 7, 21, 1, _dark(metal, 0.75))
        cv.put(21, 1, glow)
        cv.put(22, 1, glow)


def _kit(cv, f, role, coat, glow):
    k = f.get('Kit', '')
    steel, leather = (130, 128, 136), (100, 72, 46)
    if k == 'Plates':
        for x0 in (4, 21):
            cv.rect(x0, 23, x0 + 6, 26, steel)
            cv.line(x0, 23, x0 + 6, 23, (170, 168, 176))
    elif k == 'Helmet':
        cv.rect(10, 5, 21, 8, steel)
        cv.line(10, 5, 21, 5, (170, 168, 176))
        cv.rect(15, 8, 16, 12, steel)
    elif k == 'Spiked collar':
        cv.rect(10, 22, 21, 24, leather)
        for x in range(11, 21, 3):
            cv.put(x, 21, (200, 200, 210))
    elif k == 'Goggles':
        cv.rect(10, 9, 21, 10, leather)
        for x in (12, 17):
            cv.rect(x, 8, x + 2, 10, (60, 60, 64))
            cv.put(x + 1, 9, (240, 180, 80))
    elif k == 'Welding mask':
        cv.rect(10, 3, 21, 7, (70, 72, 70))
        cv.rect(12, 5, 19, 6, (30, 60, 40))
    elif k == 'Headlamp':
        cv.rect(10, 8, 21, 8, leather)
        cv.rect(14, 6, 17, 8, (200, 200, 190))
        cv.put(15, 5, (255, 250, 200))
        cv.put(16, 5, (255, 250, 200))
    elif k == 'Glow band':
        cv.line(10, 9, 21, 9, _dark(glow, 0.5))
        cv.put(15, 9, glow)
        cv.put(16, 9, glow)
        for x, y in ((8, 6), (23, 6), (15, 2)):
            cv.put(x, y, glow)
    elif k == 'Brow mark':
        cv.put(15, 10, glow)
        cv.put(16, 10, glow)
        cv.put(15, 9, _dark(glow, 0.7))
    elif k == 'Rune hood':
        for x in range(8, 24, 3):
            cv.put(x, 27, glow)
        cv.line(7, 24, 24, 24, _dark(glow, 0.5))
    elif k == 'Wide hat':
        cv.rect(6, 6, 25, 7, (60, 40, 30))
        cv.rect(10, 2, 21, 6, (70, 48, 34))
        cv.line(10, 5, 21, 5, (170, 40, 40))
    elif k == 'Earrings':
        cv.put(10, 16, (240, 200, 90))
        cv.put(21, 16, (240, 200, 90))
        cv.put(10, 17, (240, 200, 90))
        cv.line(9, 25, 22, 25, (240, 200, 90))
    elif k == 'Long scarf':
        cv.rect(10, 20, 21, 23, (170, 40, 40))
        cv.rect(19, 23, 21, 30, (170, 40, 40))
    elif k == 'Bandolier':
        cv.line(6, 24, 25, 31, leather)
        for i in range(4):
            cv.put(9 + i * 4, 25 + i * 2, (200, 170, 90))
    elif k == 'Hood and scarf':
        cv.rect(10, 18, 21, 22, (120, 100, 70))
        cv.line(10, 6, 21, 6, _dark(coat))
    elif k == 'Spyglass':
        cv.line(4, 30, 10, 24, (170, 140, 70))
        cv.line(5, 30, 11, 24, (130, 100, 50))


def describe(f):
    """The look in a few words, for the sheet and the reader."""
    bits = []
    for k, v in sorted(f.items()):
        if k in ('Origin', 'Role', 'Stock', 'Dice', 'Crit') or v in ('None', 'No', None, ''):
            continue
        bits.append('%s: %s' % (WORDS.get(k, k), v))
    return '; '.join(bits)


# ---------------------------------------------------------------- 1.9.31: the people you meet have faces too
import re as _re

_SPEAKS = _re.compile(r"\b((?:Doc |Mayor |Elder |Brother |Sister |Old |Reeve |Granny |Trader )?[A-Z][a-z]+(?: [A-Z][a-z]+)?)(?:, [^.\"]{0,40},)? "
                      r"(?:says|said|asks|asked|nods|smiles|grins|shrugs|whispers|calls|shouts|tells|laughs|sighs|snaps|mutters|wipes|pours|holds|looks)\b")
_NOT_NAMES = {'The', 'A', 'An', 'He', 'She', 'They', 'It', 'You', 'Your', 'Someone', 'Nobody', 'Everyone', 'Folk', 'One', 'His', 'Her',
              'This', 'That', 'Then', 'Now', 'We', 'I', 'Our', 'Their', 'There', 'Somebody', 'Each', 'Every', 'Nothing', 'Something',
              'Another', 'Whoever', 'Hand', 'Old', 'Doc', 'Mayor', 'Elder', 'Brother', 'Sister', 'Reeve', 'Granny', 'Trader', 'Everybody',
              'When', 'If', 'As', 'But', 'And', 'So', 'Still', 'At', 'In', 'On', 'For', 'With', 'All', 'Both', 'Most', 'Some', 'No'}


def speakers(text, limit=3):
    """The named people who speak or act in a scene's words, first seen first (at most `limit`)."""
    out = []
    for m in _SPEAKS.finditer(text or ''):
        n = m.group(1)
        if n.split()[0] in _NOT_NAMES and n.split()[0] not in ('Doc', 'Mayor', 'Elder', 'Brother', 'Sister', 'Reeve', 'Granny', 'Trader'):
            continue
        if n.split()[0] in ('Doc', 'Mayor', 'Elder', 'Brother', 'Sister', 'Reeve', 'Granny', 'Trader') and len(n.split()) < 2:
            continue
        if n not in out:
            out.append(n)
        if len(out) >= limit:
            break
    return out


KNOWN = {}   # Starfall: no one's look is fixed by the words yet


def stranger(name):
    """A steady look for someone you meet: the same name always has the same face."""
    if name in KNOWN:
        o, r, st, extra = KNOWN[name]
        f = default(o, r, name, st)
        f.update(extra)
        return f
    h = zlib.crc32(name.encode('utf-8'))
    origin = 'machine' if h % 10 == 8 else 'pure'      # Starfall: spacers are people (and now and then a ship's robot)
    role = ['warden', 'tinker', 'psion', 'speaker', 'rover'][(h // 10) % 5]
    stock = ['hound', 'bear', 'hare', 'rat', 'cat', 'goat', 'otter', 'crow'][(h // 50) % 8] if origin == 'beast' else ''
    return default(origin, role, name, stock)


def for_character(c):
    """A look for someone who has none yet (a companion from an older save): their own origin and role, and the known
    look for a known name."""
    f = default(c.get('Origin', 'pure'), c.get('Role', 'warden'), c.get('Name', ''), c.get('Stock', ''))
    k = KNOWN.get(c.get('Name', ''))
    if k and k[0] == f['Origin']:
        f.update(k[3])
    return f


CAREER_ROLE = {'navy': 'warden', 'marines': 'warden', 'survey': 'rover', 'merchant': 'speaker', 'rockjack': 'tinker', 'agent': 'rover',
               'portside': 'speaker', 'scholar': 'psion'}


def captain(pc):
    """The captain's look: a person, kitted by their career (Starfall SF-4)."""
    f = pc.get('Form')
    role = CAREER_ROLE.get(pc.get('Career', ''), 'speaker')
    if f:
        if f.get('Role') != role:                      # the career changed after the look was made: keep what still fits
            f = fit(f, 'pure', role)
            pc['Form'] = f
        return f
    f = default('pure', role, pc.get('Name', ''))
    f['Dice'], f['Crit'] = 'Glass', 'Gold'          # a captain's own dice stand out from everyone else's bone ones
    return f

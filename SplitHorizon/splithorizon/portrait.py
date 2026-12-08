"""portrait.py - a pixel portrait for anyone with a name, drawn by code (the Shadowrun character screen, owner
2026-11-25 23:33). The same name always gives the same face: a hash picks the skin, the hair and its cut, the eyes,
the jacket, the backdrop; the runner's implants show (a glowing eye for optics, a jack at the temple for a
neural port, chrome at the jaw for armour). 24 x 28 pixels, drawn with hard edges and scaled up, the way the old games
did it. rows() is pure (the tests read it); photo() makes a Tk image."""
import zlib

W, H = 24, 28
SKIN = [('#F1C9A5', '#D9A982', '#B98864'), ('#E0AC7E', '#C48D61', '#9F6E47'), ('#B57A4D', '#965F38', '#774729'),
        ('#7E5234', '#643F26', '#4B2E1B'), ('#5A3A26', '#452C1C', '#2F1E13'), ('#F3D8C2', '#DDBBA0', '#BF9A7E')]
HAIR = ['#141018', '#3B2414', '#7A4A22', '#C9A15A', '#E8E8E8', '#FF2BD6', '#28E0FF', '#7CFF4F', '#B31E2E', '#6A4CFF']
JACKET = [('#1D2433', '#2C364C'), ('#2A1A1A', '#4A2626'), ('#14241C', '#20402F'), ('#2B2B2B', '#444444'), ('#2A1E38', '#45305E')]
BACK = [('#0B0F1E', '#16234A'), ('#160A16', '#3A1340'), ('#06140F', '#0F3A2C'), ('#140F06', '#3A2A0F')]
GLOW = ['#28E0FF', '#FF2BD6', '#FFB000', '#7CFF4F', '#FF4040']


def _pick(name, salt, n):
    return zlib.crc32(('%s|%s' % (name, salt)).encode('utf-8')) % n


OUTFITS = {'street': None, 'smart': ('#2E3440', '#4C566A', '#C9CED3'), 'corp': ('#101418', '#20262C', '#FFD34D')}   # coat, lapel, tie/pin


PREMADE = [('Vex', 'm'), ('Harlan', 'm'), ('Kito', 'm'), ('Bram', 'm'), ('Dace', 'm'), ('Oyelaran', 'm'), ('Sato', 'm'), ('Rook-9', 'm'),
           ('Teague', 'm'), ('Marlow', 'm'), ('Ishaan', 'm'), ('Cobb', 'm'), ('Jory', 'm'), ('Wilder', 'm'), ('Nasser', 'm'),
           ('Ilse', 'f'), ('Mara', 'f'), ('Yuki', 'f'), ('Odalys', 'f'), ('Petra', 'f'), ('Nkechi', 'f'), ('Sable', 'f'), ('Lio', 'f'),
           ('Rhea', 'f'), ('Tamsin', 'f'), ('Anouk', 'f'), ('Zara', 'f'), ('Cass', 'f'), ('Mireille', 'f'), ('Juniper', 'f')]   # SSI-style picks (owner 00:04)


# SH2-20 (owner 2026-12-01 23:22, for Ashfall and then 2026-12-02 00:30 "Split Horizon 2 ... need this too"): you can change
# your face, not only pick one. A changed face travels as its seed with the changes after it ('Vex#L:2,5,-1,...'), so
# every place that already draws your face from your seed draws the changed one, and a save keeps it.
PARTS = [('Skin', len(SKIN)), ('Hair', len(HAIR)), ('Cut', 5), ('Jacket', len(JACKET)), ('Backdrop', len(BACK)), ('Glow', len(GLOW)),
         ('Cyber-eye', 2), ('Chrome jaw', 2), ('Ink', 5)]
INKS = ['none', 'cheek bars', 'circuit at the brow', 'a tear', 'neck code']    # SH2-26: tattoos (backlog #17); a seed has none
CUTS = ['crop', 'long', 'mohawk', 'shaved', 'hood']
MARK = '#L:'


def split(name):
    """'Vex#L:2,5,...' -> ('Vex', {'Skin': 2, 'Hair': 5, ...}); a plain name -> (name, {})."""
    name = str(name or 'runner')
    if MARK not in name:
        return name, {}
    base, _, code = name.partition(MARK)
    look = {}
    for (part, n), value in zip(PARTS, code.split(',')):
        try:
            v = int(value)
        except ValueError:
            continue
        if 0 <= v < n:
            look[part] = v
    return base, look


def join(seed, look):
    """The seed with these changes after it (the seed alone when nothing is changed)."""
    base = split(seed)[0]
    look = {k: v for k, v in (look or {}).items() if v is not None}
    if not look:
        return base
    return base + MARK + ','.join(str(look.get(part, -1)) for part, _ in PARTS)


def step(seed, part, gender=''):
    """The seed with one part moved on to its next choice (from what the face shows now)."""
    base, look = split(seed)
    n = dict(PARTS)[part]
    look[part] = (shown(seed, gender)[part] + 1) % n
    return join(base, look)


def shown(seed, gender=''):
    """What each part of this face is now, changed or by its seed: {'Skin': 2, ..., 'Cyber-eye': 0 or 1}."""
    base, look = split(seed)
    cut = _pick(base, 'cut', 5)
    if gender == 'f':
        cut = (1, 1, 4, 0, 2)[_pick(base, 'cut', 5)]
    elif gender == 'm':
        cut = (0, 2, 3, 3, 4, 0)[_pick(base, 'cut', 6)]
    now = {'Skin': _pick(base, 'skin', len(SKIN)), 'Hair': _pick(base, 'hair', len(HAIR)), 'Cut': cut, 'Jacket': _pick(base, 'coat', len(JACKET)),
           'Backdrop': _pick(base, 'back', len(BACK)), 'Glow': _pick(base, 'glow', len(GLOW)),
           'Cyber-eye': int(_pick(base, 'optic', 4) == 0), 'Chrome jaw': int(_pick(base, 'chrome', 5) == 0), 'Ink': 0}
    now.update(look)
    return now


def for_state(state):
    """(seed name, gender) for the runner: the portrait picked at creation, or the handle."""
    pick = state.get('Portrait') or {}
    return str(pick.get('Seed') or state.get('Handle', 'runner')), str(pick.get('Gender', ''))


def rows(name, implants=(), role='', outfit='', gender=''):
    """The portrait as H rows of W colours ('#rrggbb')."""
    look = shown(name, gender)                  # 0 crop, 1 long, 2 mohawk, 3 shaved, 4 hood; the seed's, or changed (SH2-20)
    name = split(name)[0]
    skin, shade, deep = SKIN[look['Skin']]
    hair = HAIR[look['Hair']]
    cut = look['Cut']
    coat, coat_hi = JACKET[look['Jacket']]
    back, back_hi = BACK[look['Backdrop']]
    glow = GLOW[look['Glow']]
    implants = [str(i).lower() for i in implants]
    optic = any('eye' in i or 'optic' in i or 'lens' in i for i in implants) or bool(look['Cyber-eye'])
    jack = any('jack' in i or 'neural' in i or 'port' in i or 'link' in i for i in implants) or role.lower() in ('decker', 'runner', '')
    chrome = any('armor' in i or 'armour' in i or 'derm' in i or 'plate' in i for i in implants) or bool(look['Chrome jaw'])
    px = [[back for _ in range(W)] for _ in range(H)]
    for y in range(H):                          # backdrop: a neon band behind the head, scanlines
        for x in range(W):
            if (x + y) % 7 == 0 and y < 18:
                px[y][x] = back_hi
            if y % 2 == 1:
                px[y][x] = _dim(px[y][x])

    def put(x, y, c):
        if 0 <= x < W and 0 <= y < H:
            px[y][x] = c

    def box(x0, y0, x1, y1, c):
        for yy in range(y0, y1 + 1):
            for xx in range(x0, x1 + 1):
                put(xx, yy, c)
    # shoulders and jacket
    for y in range(21, H):
        spread = min(11, 4 + (y - 21) * 2)
        box(12 - spread, y, 11 + spread, y, coat)
    box(9, 21, 14, 22, coat_hi)
    for y in range(22, H):                      # collar V and a seam
        put(11, y, coat_hi)
        put(12, y, coat_hi)
    dress = OUTFITS.get(str(outfit or 'street'))
    if dress:                                   # the clothes you bought (owner 23:41): a jacket and lapels, a tie or a gold pin
        coat_c, lapel, accent = dress
        for y in range(21, H):
            spread = min(11, 4 + (y - 21) * 2)
            box(12 - spread, y, 11 + spread, y, coat_c)
        for y in range(21, H):
            put(12 - (y - 20) // 2 - 1, y, lapel)
            put(11 + (y - 20) // 2 + 1, y, lapel)
        box(11, 21, 12, 22, '#F4F4F4')          # the shirt
        if outfit == 'corp':
            box(11, 23, 12, H - 1, '#1A1A1A'); put(9, 25, accent)
        else:
            box(11, 23, 12, H - 1, accent)
    box(10, 19, 13, 21, shade)                  # neck
    # head: an oval
    for y in range(6, 20):
        half = {6: 3, 7: 4, 8: 5, 9: 5, 10: 5, 11: 5, 12: 5, 13: 5, 14: 5, 15: 5, 16: 4, 17: 4, 18: 3, 19: 2}[y]
        box(12 - half, y, 11 + half, y, skin)
        put(12 - half, y, shade)
        put(11 + half, y, shade)
    box(15, 9, 16, 17, shade)                   # the light falls from the left
    # eyes, brows, nose, mouth
    eye = '#101010'
    put(9, 12, '#F4F4F4'); put(10, 12, eye)
    put(13, 12, eye); put(14, 12, '#F4F4F4')
    box(9, 11, 10, 11, _dim(hair)); box(13, 11, 14, 11, _dim(hair))
    put(12, 14, deep); put(12, 15, shade)
    box(11, 17, 13, 17, deep)
    if gender == 'f':                           # lashes and colour on the lips
        put(9, 11, '#101010'); put(14, 11, '#101010'); box(11, 17, 13, 17, '#B0405A')
        put(7, 18, shade); put(16, 18, shade)
    elif gender == 'm':
        box(9, 11, 10, 11, _dim(_dim(hair))); box(13, 11, 14, 11, _dim(_dim(hair)))
        if _pick(name, 'beard', 3) == 0:        # stubble along the jaw
            for x, y in ((8, 17), (9, 18), (10, 18), (13, 18), (14, 18), (15, 17), (11, 18), (12, 18)):
                put(x, y, _dim(_dim(hair)))
    if optic:                                   # a cyber eye: the right one glows
        put(13, 12, glow); put(14, 12, glow); put(13, 11, '#9AA3AA'); put(15, 12, '#9AA3AA'); put(14, 13, '#9AA3AA')
    if jack:                                    # a datajack at the left temple
        put(7, 12, '#C9CED3'); put(7, 13, '#5E666C'); put(6, 12, glow)
    if chrome:                                  # chrome along the jaw
        for x, y in ((14, 16), (15, 15), (15, 16), (14, 17), (16, 14)):
            put(x, y, '#B9BEC3')
        put(15, 16, '#E4E8EB')
    ink = look.get('Ink', 0)
    if ink:                                     # SH2-26: tattoos, in the colour of the face's glow, a shade down
        tat = _dim(glow)
        if ink == 1:                            # two bars on the left cheek
            for y in (14, 16):
                box(8, y, 9, y, tat)
        elif ink == 2:                          # a circuit trace over the right brow
            for x, y in ((13, 10), (14, 10), (15, 10), (15, 9), (16, 9)):
                put(x, y, tat)
            put(16, 8, glow)
        elif ink == 3:                          # a tear under the left eye
            put(9, 13, tat); put(9, 14, tat)
        else:                                   # a line of code down the neck
            for y in (19, 20, 21):
                put(10, y, tat); put(13, y, tat if y % 2 else _dim(tat))
    # hair
    if cut == 0:
        box(7, 5, 16, 7, hair); box(7, 8, 8, 10, hair); box(15, 8, 16, 9, hair)
    elif cut == 1:
        box(7, 5, 16, 8, hair); box(6, 8, 7, 20, hair); box(16, 8, 17, 20, hair)
    elif cut == 2:
        box(10, 1, 13, 7, hair); box(11, 0, 12, 0, hair)
        box(7, 8, 8, 9, _dim(shade)); box(15, 8, 16, 9, _dim(shade))
    elif cut == 3:
        box(8, 6, 15, 7, _dim(shade))
    else:                                       # a hood
        for y in range(3, 21):
            half = min(8, 3 + (y - 3))
            for x in (12 - half, 11 + half, 12 - half + 1, 11 + half - 1):
                put(x, y, coat_hi)
        box(6, 3, 17, 5, coat_hi)
    return px


def _dim(color):
    r, g, b = int(color[1:3], 16), int(color[3:5], 16), int(color[5:7], 16)
    return '#%02X%02X%02X' % (r * 3 // 4, g * 3 // 4, b * 3 // 4)


def photo(tk, master, name, implants=(), role='', scale=5, outfit='', gender=''):
    """A Tk PhotoImage of the portrait, scale x bigger (keep a reference to it)."""
    image = tk.PhotoImage(master=master, width=W, height=H)
    image.put(' '.join('{' + ' '.join(row) + '}' for row in rows(name, implants, role, outfit, gender)))
    return image.zoom(scale, scale)

"""pixel.py - small pixel sprites for the fight board, drawn from letter grids (Doc 1.9.20, owner 2026-12-01 22:46:
"borrow" the Ninth Lamp look for Ashfall's fights). Tk only, no extra installs: each sprite is a 16x16 grid of letters,
each letter a colour, turned into a Tk image and zoomed. A painted picture in data/art/creature/ wins over these.
"""
PEOPLE = [
    "................",
    ".....hhhhhh.....",
    ".....hhhhhh.....",
    ".....ssssss.....",
    ".....sesses.....",
    ".....ssssss.....",
    "......ssss......",
    "....tttttttt....",
    "...stttttttts...",
    "...stttttttts...",
    "....tttttttt....",
    ".....tt..tt.....",
    ".....ll..ll.....",
    ".....ll..ll.....",
    "....bbb..bbb....",
    "................",
]
BEAST = [
    "................",
    "................",
    "..........aa....",
    ".........aaaa...",
    "......f..aeaan..",
    ".....fffffaaaa..",
    "....ffffffff....",
    "...fffffffff....",
    "..ffffffffff....",
    ".f.ffffffffff...",
    "...ff.ff..ff.ff.",
    "...ff.ff..ff.ff.",
    "...ll.ll..ll.ll.",
    "................",
    "................",
    "................",
]
MACHINE = [
    "................",
    ".......a........",
    ".......a........",
    ".....mmmmmm.....",
    "....mmmmmmmm....",
    "....mmmoommm....",
    "....mmmoommm....",
    "....mmmmmmmm....",
    "..ww.mmmmmm.ww..",
    ".www..mmmm..www.",
    "......mmmm......",
    ".......mm.......",
    "......kkkk......",
    "................",
    "................",
    "................",
]
CRAWLER = [
    "................",
    "................",
    "................",
    "................",
    "......cccc......",
    "....cccccccc....",
    "...ccecccecc....",
    "..cccccccccccc..",
    ".cccccccccccccc.",
    ".c.c.c.cc.c.c.c.",
    "c..c..c..c..c..c",
    "................",
    "................",
    "................",
    "................",
    "................",
]
FLYER = [
    "................",
    "................",
    "c.............c.",
    "cc...........cc.",
    "ccc...kk....ccc.",
    ".ccc.kcck..ccc..",
    ".cccccecccccc...",
    "..ccccccccccc...",
    "...cc.cccc.cc...",
    "......cccc......",
    ".......cc.......",
    ".......k........",
    "................",
    "................",
    "................",
    "................",
]
SPECTER = [
    "................",
    "......cccc......",
    ".....cccccc.....",
    "....cceccecc....",
    "....cccccccc....",
    "....cckkkkcc....",
    "...cccccccccc...",
    "..c.cccccccc.c..",
    "....cccccccc....",
    "....cccccccc....",
    "....ccc.cccc....",
    "....cc..c.cc....",
    "....c...c..c....",
    "...........c....",
    "................",
    "................",
]
PLANT = [
    "................",
    "......c..c......",
    ".....ccc.cc.....",
    "....cceccecc....",
    "....cccccccc....",
    "..c..cckkcc..c..",
    "..cc..cccc..cc..",
    "...cc.cccc.cc...",
    "....cccccccc....",
    "......cccc......",
    "......kkkk......",
    ".....kk..kk.....",
    "....kk....kk....",
    "...k........k...",
    "................",
    "................",
]
BRUTE = [
    "................",
    ".....cccccc.....",
    ".....ceccec.....",
    ".....cccccc.....",
    "..cccccccccccc..",
    ".cccccccccccccc.",
    ".cccwccccccwccc.",
    ".ccc.cccccc.ccc.",
    ".ccc.cccccc.ccc.",
    ".kk..cccccc..kk.",
    ".kk..cccccc..kk.",
    ".....ccc.ccc....",
    ".....ccc.ccc....",
    "....kkkk.kkkk...",
    "................",
    "................",
]
SERPENT = [
    "................",
    "................",
    "................",
    "..........ccc...",
    ".........ccecc..",
    ".........cccccn.",
    "........ccc.....",
    "...cc..ccc......",
    "..cccccccc......",
    ".ccc.cccc.......",
    ".cc.....ccc.....",
    "..cc.....ccc....",
    "...cccc...cc....",
    "......ccccc.....",
    "................",
    "................",
]
MAW = [
    "................",
    "................",
    "................",
    "....cccccccc....",
    "...cceccccecc...",
    "..cccccccccccc..",
    "..cwkwkwkwkwkc..",
    "..ckkkkkkkkkkc..",
    "..ckkkkkkkkkkc..",
    "..cwkwkwkwkwkc..",
    "..cccccccccccc..",
    "...cc.cc.cc.cc..",
    "...kk.kk.kk.kk..",
    "................",
    "................",
    "................",
]
SHAPES = {'people': PEOPLE, 'beast': BEAST, 'machine': MACHINE, 'crawler': CRAWLER, 'flyer': FLYER, 'specter': SPECTER,
          'plant': PLANT, 'brute': BRUTE, 'serpent': SERPENT, 'maw': MAW}

BEAST_WORDS = ('hound', 'dog', 'wolf', 'cat', 'bear', 'boar', 'rat', 'hog', 'goat', 'stag', 'lizard', 'raptor', 'hare', 'horse', 'beast', 'jackal', 'mule')
MACHINE_WORDS = ('drone', 'sentry', 'bot', 'robot', 'machine', 'turret', 'warden-unit', 'automaton', 'mech', 'unit', 'crawler-unit', 'servitor')
CRAWLER_WORDS = ('crawler', 'beetle', 'crab', 'spider', 'tick', 'worm', 'slug', 'swarm', 'ant', 'mite', 'roach', 'scorpion', 'centipede', 'leech')


FLYER_WORDS = ('bat', 'moth', 'wasp', 'crow', 'magpie', 'airwhale', 'windrider', 'gnat', 'hawk')
SPECTER_WORDS = ('ghost', 'wraith', 'wight', 'wisp', 'shade', 'ghast', 'ghoul', 'flicker', 'gloam', 'fraylight', 'hushrobe')
PLANT_WORDS = ('vine', 'bloom', 'mold', 'mould', 'thorn', 'bark', 'root', 'seed', 'sap', 'blight', 'reed', 'thistle', 'straw',
               'husk', 'whistlecap', 'snare')
BRUTE_WORDS = ('brute', 'hulk', 'golem', 'knight', 'frame', 'greatdam', 'gong', 'anvil', 'treadhulk')
SERPENT_WORDS = ('eel', 'wyrm', 'coil', 'gar', 'snake', 'serpent')
MAW_WORDS = ('maw', 'jaw', 'mole', 'toad', 'grub', 'mouth')


def shape_for(name):
    """Which figure a foe gets, by the words in its name (1.9.24: ten figures, not four)."""
    n = name.lower()
    for words, shape in ((MACHINE_WORDS, 'machine'), (SPECTER_WORDS, 'specter'), (FLYER_WORDS, 'flyer'), (SERPENT_WORDS, 'serpent'),
                         (MAW_WORDS, 'maw'), (CRAWLER_WORDS, 'crawler'), (PLANT_WORDS, 'plant'), (BRUTE_WORDS, 'brute'),
                         (BEAST_WORDS, 'beast')):
        if any(w in n for w in words):
            return shape
    return 'people'


FOE_TINTS = {'people': ('#8a6a52', '#6a5a4a', '#7a5040', '#5a6070'), 'beast': ('#9a5a32', '#7a6040', '#6a4a3a'),
             'machine': ('#7a7f88', '#8a8070', '#6a7480'), 'crawler': ('#5a6a3a', '#7a5a3a', '#4a5a5a'),
             'flyer': ('#5a4a5a', '#4a4a4a', '#6a5a4a'), 'specter': ('#9ab0b8', '#a8a0c8', '#8ac0a0'),
             'plant': ('#4a7a3a', '#6a7a3a', '#5a6a4a'), 'brute': ('#7a5a4a', '#6a6a6a', '#8a6a4a'),
             'serpent': ('#3a6a7a', '#4a7a5a', '#6a5a7a'), 'maw': ('#7a4a4a', '#6a5a3a', '#5a4a5a')}


def foe_tint(name):
    """A steady colour for a foe: the same name always gets the same one (no game dice used)."""
    shape = shape_for(name)
    opts = FOE_TINTS.get(shape, ('#7a7f88',))
    import zlib
    return opts[zlib.crc32(name.encode('utf-8')) % len(opts)]


OUTLINE = '#120d0a'

SKY_LIFT, SIDE_LIFT, UNDER_SHADE = 1.32, 1.14, 0.74   # AF-R3: the baked key light (from above, a little left) and its shade
NO_LIGHT = 'eo'                                        # eyes keep their own colour


def _filled(rows, x, y):
    return 0 <= y < len(rows) and 0 <= x < len(rows[y]) and rows[y][x] != '.'


def lit(rows, x, y, col, ch=''):
    """AF-R3 (Dexter 12-09): form lighting, computed into the sprite (Tk has no alpha). A pixel with open sky above it
    catches the light; one open to the left catches a little; one with open ground below and nothing lighting it sits
    in its own shade. One native pixel deep, on the sprite's own colours: the legacy look, lit the modern way."""
    if ch in NO_LIGHT or not col.startswith('#') or len(col) != 7:
        return col
    if not _filled(rows, x, y - 1):
        return _shade(col, SKY_LIFT)
    if not _filled(rows, x - 1, y):
        return _shade(col, SIDE_LIFT)
    if not _filled(rows, x, y + 1) or not _filled(rows, x + 1, y):
        return _shade(col, UNDER_SHADE)
    return col



def palette(kind, tint):
    """kind: 'hero' or 'foe'; tint: the main colour (hex)."""
    base = {'h': '#5a4632', 's': '#d6aa82', 'e': '#1e1814', 't': tint, 'l': '#3c2e24', 'b': '#2a201a',
            'f': tint, 'a': tint, 'n': '#1e1814', 'm': tint, 'o': '#9fe070' if kind == 'hero' else '#ff7a3c', 'w': '#6a6a70', 'k': '#3a3a40',
            'c': tint}
    if kind == 'foe':
        base['e'] = '#ff7a3c'
    return base


def image(shape, kind, tint, zoom=4, origin=''):
    """A Tk PhotoImage of the sprite, zoomed. origin tweaks a hero: machine and beast heroes use those shapes."""
    import tkinter as tk
    rows = SHAPES.get(shape, PEOPLE)
    pal = palette(kind, tint)
    img = tk.PhotoImage(width=16, height=16)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch != '.':
                img.put(lit(rows, x, y, pal.get(ch, tint), ch), (x, y))
            elif any(0 <= y + dy < 16 and 0 <= x + dx < len(rows[y + dy]) and rows[y + dy][x + dx] != '.'
                     for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                img.put(OUTLINE, (x, y))                   # AF-R2 (Dexter 12-09, the remaster): a 1-pixel ink line round every figure
    return img.zoom(zoom, zoom)


HERO_TINTS = {'warden': '#9a3c2e', 'tinker': '#b08a3a', 'psion': '#4e8a58', 'speaker': '#7a4e9a', 'rover': '#5e6e3a'}


def hero_shape(ch):
    o = ch.get('Origin', '')
    return 'machine' if o == 'machine' else 'people'      # an uplifted beast stands upright like the rest


# 1.9.21 (owner 22:50, "how does this change our puzzles"): the six marks of an Old World device, as 8x8 glyphs, so the
# code puzzle shows as the face of the thing itself: keys that light, a four-mark window, and LIT and WARM lamps.
GLYPHS = {
    'Gear': ["..x..x..", ".xxxxxx.", "xxx..xxx", ".x....x.", ".x....x.", "xxx..xxx", ".xxxxxx.", "..x..x.."],
    'Bolt': ["....xx..", "...xx...", "..xx....", ".xxxxxx.", "....xx..", "...xx...", "..xx....", ".xx....."],
    'Eye':  ["........", "..xxxx..", ".x....x.", "x..xx..x", "x..xx..x", ".x....x.", "..xxxx..", "........"],
    'Leaf': [".....xxx", "...xxxxx", "..xxx.xx", ".xxx.xxx", ".xx.xxx.", ".x.xxx..", "x.xx....", "x......."],
    'Star': ["...xx...", "...xx...", "xxxxxxxx", ".xxxxxx.", "..xxxx..", ".xx..xx.", ".x....x.", "........"],
    'Drop': ["...x....", "...xx...", "..xxx...", ".xxxxx..", ".xxxxxx.", "xxxxxxx.", ".xxxxx..", "..xxx..."],
}
GLYPH_COLOURS = {'Gear': '#c8a060', 'Bolt': '#f0d050', 'Eye': '#a0c8f0', 'Leaf': '#80c860', 'Star': '#f0a050', 'Drop': '#60a8e0'}


def glyph(name, colour=None, zoom=3):
    """A Tk image of one mark (unknown names give a blank)."""
    import tkinter as tk
    rows = GLYPHS.get(name)
    img = tk.PhotoImage(width=8, height=8)
    if rows:
        col = colour or GLYPH_COLOURS.get(name, '#d0c0a0')
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                if ch == 'x':
                    img.put(col, (x, y))
    return img.zoom(zoom, zoom)


# 1.9.22 (owner 22:55: character sheets, backpack, stores, "Phantasy Star as our guide"): an 8x8 icon for every item,
# chosen by what it is. Letters: x = the item's colour, d = a darker shade, w = a highlight.
ICONS = {
    'blade':  ["......wx", ".....wx.", "....wx..", "...wx...", "..wx....", "dd......", ".d......", "d.d....."],
    'club':   [".....xxx", "....xxxx", "...xxxx.", "..ddx...", ".dd.....", "dd......", "d.......", "........"],
    'gun':    ["........", "xxxxxxxw", "xxxxxxx.", "..dd....", "..dd....", "..d.....", "........", "........"],
    'bow':    ["..x.....", ".x.w....", "x...w...", "x....w..", "x....w..", "x...w...", ".x.w....", "..x....."],
    'armor':  [".x....x.", "xxx..xxx", "xxxxxxxx", ".xxwwxx.", ".xxxxxx.", ".xxxxxx.", ".xxxxxx.", ".dddddd."],
    'ring':   ["...ww...", "..xxxx..", ".x....x.", ".x....x.", ".x....x.", "..xxxx..", "........", "........"],
    'heal':   ["...xx...", "...xx...", ".xxxxxx.", ".xxxxxx.", "...xx...", "...xx...", "........", "........"],
    'rad':    ["........", "..dddd..", ".dxxxxd.", ".dxwwxd.", ".dxxxxd.", "..dddd..", "........", "........"],
    'tool':   [".x...x..", ".xx.xx..", "..xxx...", "...d....", "...d....", "...d....", "...d....", "...dd..."],
    'water':  ["...x....", "..xxx...", ".xxxxx..", "xxwxxxx.", "xwxxxxx.", "xxxxxxx.", ".xxxxx..", "........"],
    'food':   ["........", ".dxxxxd.", "dxxwxxxd", "dxxxxxxd", "dxxxxxxd", ".dxxxxd.", "........", "........"],
    'ammo':   ["........", ".w.w.w..", ".x.x.x..", ".x.x.x..", ".x.x.x..", ".d.d.d..", "........", "........"],
    'goods':  ["........", "dddddddd", "dxxxxxxd", "dxwxxwxd", "dxxxxxxd", "dxxxxxxd", "dddddddd", "........"],
    'unknown': ["..xxxx..", ".x....x.", ".....x..", "....x...", "...x....", "........", "...x....", "........"],
}
ICON_COLOURS = {'blade': '#c8c8d0', 'club': '#a07850', 'gun': '#8a8a94', 'bow': '#a07850', 'armor': '#8a7a5a', 'ring': '#e0c060',
                'heal': '#d04a3a', 'rad': '#6ac060', 'tool': '#b0a080', 'water': '#5aa0e0', 'food': '#b0703a', 'ammo': '#d0a050',
                'goods': '#8a6a40', 'unknown': '#7ae0c0'}


def icon_kind(name, item=None):
    """Which icon an item gets: by its kind first, then by its name."""
    it = item or {}
    kind = it.get('Kind', '')
    n = name.lower()
    if kind == 'weapon':
        if it.get('Range'):
            return 'bow' if 'bow' in n else 'gun'
        return 'club' if any(w in n for w in ('club', 'maul', 'staff')) else 'blade'
    if kind in ('armor', 'ring', 'heal', 'rad', 'tool', 'unknown'):
        return kind
    if 'water' in n:
        return 'water'
    if any(w in n for w in ('jerky', 'ration', 'seeds')):
        return 'food'
    if 'ammo' in n:
        return 'ammo'
    return 'goods'


def icon(name, item=None, zoom=3):
    import tkinter as tk
    k = icon_kind(name, item)
    col = ICON_COLOURS[k]
    pal = {'x': col, 'd': _shade(col, 0.6), 'w': _shade(col, 1.4)}
    img = tk.PhotoImage(width=8, height=8)
    for y, row in enumerate(ICONS[k]):
        for x, ch in enumerate(row):
            if ch in pal:
                img.put(pal[ch], (x, y))
    return img.zoom(zoom, zoom)


def _shade(hexcol, f):
    r, g, b = [int(hexcol[i:i + 2], 16) for i in (1, 3, 5)]
    return '#%02x%02x%02x' % tuple(max(0, min(255, int(v * f))) for v in (r, g, b))


def kind_icon(kind, zoom=2):
    """An icon by its kind straight away ('food', 'heal', 'goods', ...), for signs on the town's street (1.9.27)."""
    import tkinter as tk
    k = kind if kind in ICONS else 'goods'
    col = ICON_COLOURS[k]
    pal = {'x': col, 'd': _shade(col, 0.6), 'w': _shade(col, 1.4)}
    img = tk.PhotoImage(width=8, height=8)
    for y, row in enumerate(ICONS[k]):
        for x, ch in enumerate(row):
            if ch in pal:
                img.put(pal[ch], (x, y))
    return img.zoom(zoom, zoom)


# 1.9.46 (owner 12-02 08:28: "make the ribbon nicer... icons on each button"): an 8x8 mark for every ribbon button, in the
# same hand as the item icons. x = the icon's colour, d = a darker shade, w = a highlight.
RIBBON = {
    'new':      ["...xx...", "...xx...", ".xxxxxx.", ".xxwwxx.", "...xx...", "...xx...", "........", "........"],
    'play':     [".x......", ".xx.....", ".xwx....", ".xxxx...", ".xxxx...", ".xwx....", ".xx.....", ".x......"],
    'save':     ["xxxxxxx.", "xwwwwxxx", "xwwwwx.x", "xxxxxxxx", "xddddddx", "xdwwwwdx", "xdwwwwdx", "xxxxxxxx"],
    'qsave':    ["xxxxx.w.", "xwwwx.ww", "xxxxx.w.", "xdddx.w.", "xdwwdx..", "xdwwdx..", "xxxxxx..", "........"],
    'load':     ["xxx.....", "xwwxxxxx", "xddddddx", "xdwwwwdx", "xdwwwwdx", "xdwwwwdx", "xddddddx", "xxxxxxxx"],
    'cog':      ["..x..x..", ".xxxxxx.", "xxxddxxx", ".xd..dx.", ".xd..dx.", "xxxddxxx", ".xxxxxx.", "..x..x.."],
    'quit':     ["x......x", ".x....x.", "..x..x..", "...xx...", "...xx...", "..x..x..", ".x....x.", "x......x"],
    'person':   ["...xx...", "..xwwx..", "..xxxx..", "...xx...", ".xxxxxx.", "x.xxxx.x", "..x..x..", "..x..x.."],
    'pack':     ["..dddd..", ".d....d.", "xxxxxxxx", "xwxxxxwx", "xxxddxxx", "xxxwwxxx", "xxxxxxxx", ".dd..dd."],
    'people':   [".xx..dd.", "xwwxdwwd", ".xx..dd.", "xxxxdddd", "x.xxd.dd", ".x..d..d", ".x..d..d", "........"],
    'fire':     ["...w....", "..wx....", "..xxw...", ".xxwx...", ".xwwxx..", "..xxx...", "d.d.d.d.", ".d.d.d.."],
    'moon':     ["..xxx...", ".xx.....", "xx......", "xx......", "xx......", "xxw.....", ".xxw..w.", "..xxxx.."],
    'map':      ["xddxxddx", "xwdxwdxx", "xddxxddx", "xdwxxwdx", "xddxxddx", "xxdwxddx", "xddxxdwx", "xddxxddx"],
    'quest':    [".xxxxxx.", "x..ww..x", "x..ww..x", "x..ww..x", "x..ww..x", "x......x", "x..ww..x", ".xxxxxx."],
    'book':     ["xxx..xxx", "xwwxxwwx", "xwwxxwwx", "xwwxxwwx", "xwwxxwwx", "xwwxxwwx", "xxxxxxxx", "...dd..."],
    'sun':      ["x..x..x.", ".x.x.x..", "..www...", "xxwwwxx.", "..www...", ".x.x.x..", "x..x..x.", "........"],
    'scroll':   [".xxxxxx.", "xwwwwwwx", ".d.dddd.", ".x....x.", ".d.ddd..", ".x....x.", "xwwwwwwx", ".xxxxxx."],
    'speak':    [".xxxxxx.", "xwwwwwwx", "xw.w.w.x", "xwwwwwwx", ".xxxxxx.", "..xx....", ".xx.....", "........"],
    'again':    ["..xxxx..", ".x....xw", "x.....xx", "x.......", "x.......", "x.....x.", ".x...x..", "..xxx..."],
    'stop':     ["........", ".xxxxxx.", ".xwwwwx.", ".xwddwx.", ".xwddwx.", ".xwwwwx.", ".xxxxxx.", "........"],
    'list':     ["x.xxxxxx", "........", "x.xxxxx.", "........", "x.xxxxxx", "........", "x.xxxx..", "........"],
    'd20':      ["...xx...", "..xwwx..", ".xwxxwx.", "xwx..xwx", "xxwxxwxx", ".xxwwxx.", "..xxxx..", "...xx..."],
    'speed':    ["x...x...", ".x...x..", "..x...x.", "...x...x", "..x...x.", ".x...x..", "x...x...", "........"],
    'mic':      ["..xxx...", "..xwx...", "..xwx...", "..xxx...", "x.xxx.x.", ".x...x..", "..xxx...", "...x...."],
    'bigger':   ["...x....", "..xwx...", ".x...x..", ".xxxxx..", "x.....x.", "x.....x.", "......xx", ".....xxx"],
    'smaller':  ["........", "........", "..x.....", ".x.x....", ".xxx....", "x...x...", "........", "xxx....."],
    'full':     ["xxx..xxx", "x......x", "x......x", "........", "........", "x......x", "x......x", "xxx..xxx"],
    'die':      ["xxxxxxxx", "xw....wx", "x......x", "x..ww..x", "x..ww..x", "x......x", "xw....wx", "xxxxxxxx"],
    'bulb':     ["..xxxx..", ".xwwwwx.", ".xwwwwx.", ".xwwwwx.", "..xwwx..", "..dddd..", "..dddd..", "...dd..."],
    'type':     ["xxxxxx..", "..xx....", "..xx....", "..xx....", "..xx..w.", "..xx..w.", "..xx..w.", "......w."],
    'speaker':  ["...x....", "..xx..w.", "xxxx.w..", "xxwx.w.w", "xxwx.w.w", "xxxx.w..", "..xx..w.", "...x...."],
    'mute':     ["...x....", "..xx....", "xxxx.w.w", "xxwx..w.", "xxwx.w.w", "xxxx....", "..xx....", "...x...."],
    'spark':    ["...x....", "x..x..x.", ".x.w.x..", "..www...", "xxwwwxx.", "..www...", ".x.w.x..", "x..x..x."],
    'wind':     ["xxxxxx..", "......x.", ".xxxxx..", "........", "xxxxxxx.", ".......x", "..xxxxx.", "........"],
    'note':     ["...xxxxx", "...xwwwx", "...x...x", "...x...x", "...x...x", "xxxx.xxx", "xwwx.xwx", "xxx..xx."],
    'noteoff':  ["w..xxxxx", ".w.xwwwx", "..wx...x", "...w...x", "...xw..x", "xxxx.wxx", "xwwx.xwx", "xxx..xxw"],
    'help':     ["..xxxx..", ".x....x.", ".....x..", "....x...", "...x....", "........", "...x....", "........"],
    'flag':     ["x.......", "xxxxx...", "xwwwxxx.", "xwwwwwx.", "xxxxxxx.", "x.......", "x.......", "x......."],
    'key':      [".xxx....", "x...x...", "x.w.xxxx", "x...x.x.", ".xxx..x.", "........", "........", "........"],
    'info':     ["...x....", "........", "..xx....", "...x....", "...x....", "...x....", "..xxx...", "........"],
}
RIBBON_COLOURS = {'new': '#7ac060', 'play': '#e6ad4f', 'save': '#5aa0e0', 'qsave': '#5aa0e0', 'load': '#c0a060', 'cog': '#a0a0a8',
                  'quit': '#d04a3a', 'person': '#e6ad4f', 'pack': '#a07850', 'people': '#e6ad4f', 'fire': '#e07030', 'moon': '#c8d0e0',
                  'map': '#b0a080', 'quest': '#e6ad4f', 'book': '#8a6a40', 'sun': '#e6c050', 'scroll': '#c8b890', 'speak': '#a0c8e0',
                  'again': '#7ac060', 'stop': '#d04a3a', 'list': '#c8b890', 'd20': '#e6ad4f', 'speed': '#7ac0e0', 'mic': '#a0a0a8',
                  'bigger': '#e6ad4f', 'smaller': '#c8b890', 'full': '#a0c8e0', 'die': '#e0e0e0', 'bulb': '#e6d060', 'type': '#c8b890',
                  'speaker': '#e6ad4f', 'mute': '#8a7a6a', 'spark': '#e6c050', 'wind': '#a0c0d0', 'note': '#e6ad4f', 'noteoff': '#8a7a6a',
                  'help': '#7ae0c0', 'flag': '#d04a3a', 'key': '#e0c060', 'info': '#7ae0c0'}
RIBBON_FOR = [  # the start of a button's words -> its mark (first that fits wins)
    ('New game', 'new'), ('Continue', 'play'), ('Quick save', 'qsave'), ('Save', 'save'), ('Load', 'load'), ('Settings', 'cog'),
    ('Quit', 'quit'), ('Sheet', 'person'), ('Gear', 'pack'), ('Companions', 'people'), ('Short rest', 'fire'), ('Long rest', 'moon'),
    ('Map', 'map'), ('Quests', 'quest'), ('Field guide', 'book'), ('Sky', 'sun'), ('Story so far', 'scroll'), ('Reader', 'speak'),
    ('Read again', 'again'), ('Stop', 'stop'), ('Choices', 'list'), ('Rolls', 'd20'), ('Speed', 'speed'), ('Voice', 'mic'),
    ('Text +', 'bigger'), ('Text -', 'smaller'), ('Full screen', 'full'), ('Dice', 'die'), ('Tips', 'bulb'), ('Type-out', 'type'),
    ('All sound: OFF', 'mute'), ('All sound', 'speaker'), ('Effects', 'spark'), ('Ambience', 'wind'), ('Music: off', 'noteoff'),
    ('Music off', 'noteoff'), ('Music', 'note'), ('Style', 'spark'), ('Help', 'help'), ('Start here', 'flag'), ('Keys', 'key'), ('About', 'info'),
]
_RIBBON_CACHE = {}


def ribbon_icon(label, zoom=2):
    """A Tk image for a ribbon button, by its words (None when no mark fits). Made once each and kept."""
    name = next((n for start, n in RIBBON_FOR if str(label).startswith(start)), None)
    if name is None:
        return None
    if (name, zoom) not in _RIBBON_CACHE:
        import tkinter as tk
        col = RIBBON_COLOURS.get(name, '#d0c0a0')
        dark, hi = _shade(col, 0.6), _shade(col, 1.35)
        img = tk.PhotoImage(width=8, height=8)
        for y, row in enumerate(RIBBON[name]):
            for x, ch in enumerate(row):
                if ch in 'xdw':
                    img.put({'x': col, 'd': dark, 'w': hi}[ch], (x, y))
        _RIBBON_CACHE[(name, zoom)] = img.zoom(zoom, zoom)
    return _RIBBON_CACHE[(name, zoom)]

"""icons.py - an 8x8 mark for every ribbon button (Doc SF-17, from Ashfall 1.9.46; owner 2026-12-02 09:18: "ribbon icons,
and the stuff we did for ashfall really makes a difference in the look and feel of the UI"). x = the icon's colour,
d = a darker shade, w = a highlight."""


def _shade(hexcol, f):
    r, g, b = [int(hexcol[i:i + 2], 16) for i in (1, 3, 5)]
    return '#%02x%02x%02x' % tuple(max(0, min(255, int(v * f))) for v in (r, g, b))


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
    'pics':     ["xxxxxxxx", "x......x", "x.w....x", "x....x.x", "x...xxdx", "x.xxxddx", "xxdddddx", "xxxxxxxx"],
    'ship':     ["...x....", "..xwx...", "..xxx...", ".xxxxx..", "xxxwxxx.", "x.xxx.x.", "..d.d...", ".d...d.."],
    'coin':     ["..xxxx..", ".xwwwwx.", "xwxddxwx", "xwxdwxwx", "xwxddxwx", "xwxxxxwx", ".xddddx.", "..xxxx.."],
    'drop':     ["...x....", "...x....", "..xwx...", "..xwx...", ".xwxxx..", ".xwxxx..", ".xxxdx..", "..xxx..."],
    'crate':    ["xxxxxxxx", "xwdddddx", "xdwdddwx", "xddwdwdx", "xddwdwdx", "xdwdddwx", "xwdddddx", "xxxxxxxx"],
    'shield':   ["xxxxxxx.", "xwwwwdx.", "xwwwwdx.", "xwwwddx.", ".xwwdx..", ".xwddx..", "..xdx...", "...x...."],
    'star':     ["...x....", "...x....", "..xwx...", "xxxwxxx.", ".xwwwx..", "..xxx...", ".xx.xx..", ".x...x.."],
    'up':       ["...x....", "..xwx...", ".xwwwx..", "xxxwxxx.", "..xwx...", "..xwx...", "..xxx...", "........"],
    'trophy':   ["xxxxxxx.", "xwwwwdx.", ".xwwdx..", "..xdx...", "...x....", "..xxx...", ".xxxxx..", "........"],
    'info':     ["...x....", "........", "..xx....", "...x....", "...x....", "...x....", "..xxx...", "........"],
}
RIBBON_COLOURS = {'new': '#7ac060', 'play': '#e6ad4f', 'save': '#5aa0e0', 'qsave': '#5aa0e0', 'load': '#c0a060', 'cog': '#a0a0a8',
                  'quit': '#d04a3a', 'person': '#e6ad4f', 'pack': '#a07850', 'people': '#e6ad4f', 'fire': '#e07030', 'moon': '#c8d0e0',
                  'map': '#b0a080', 'quest': '#e6ad4f', 'book': '#8a6a40', 'sun': '#e6c050', 'scroll': '#c8b890', 'speak': '#a0c8e0',
                  'again': '#7ac060', 'stop': '#d04a3a', 'list': '#c8b890', 'd20': '#e6ad4f', 'speed': '#7ac0e0', 'mic': '#a0a0a8',
                  'bigger': '#e6ad4f', 'smaller': '#c8b890', 'full': '#a0c8e0', 'die': '#e0e0e0', 'bulb': '#e6d060', 'type': '#c8b890',
                  'speaker': '#e6ad4f', 'mute': '#8a7a6a', 'spark': '#e6c050', 'wind': '#a0c0d0', 'note': '#e6ad4f', 'noteoff': '#8a7a6a',
                  'help': '#7ae0c0', 'flag': '#d04a3a', 'pics': '#6fd3ff', 'ship': '#c0c8d8', 'key': '#e0c060', 'info': '#7ae0c0',
                  'trophy': '#e6c050', 'coin': '#e6c050', 'drop': '#6fd3ff', 'crate': '#b08850', 'shield': '#7ac0e0', 'star': '#e6ad4f', 'up': '#7ac060'}
STATUS_FOR = {'Day': 'sun', 'Marks': 'coin', 'Hull': 'ship', 'Soak': 'shield', 'Fuel': 'drop', 'Hold': 'crate', 'Paper due': 'scroll',
              'Rating': 'star', 'Level': 'up'}      # SF-17: a mark before each word of the status line


def mark(name, zoom=2):
    """A mark by its own name (the status line), made once and kept."""
    if name not in RIBBON:
        return None
    for start, n in RIBBON_FOR:
        if n == name:
            return ribbon_icon(start, zoom)
    RIBBON_FOR.append(('\x00' + name, name))
    return ribbon_icon('\x00' + name, zoom)
RIBBON_FOR = [  # the start of a button's words -> its mark (first that fits wins)
    ('New', 'new'), ('Save', 'save'), ('Load', 'load'), ('Quit', 'quit'), ('Sheet', 'person'), ('Ship', 'ship'), ('Dice', 'die'),
    ('Pictures', 'pics'), ('Text +', 'bigger'), ('Text -', 'smaller'), ('Full screen', 'full'), ('All sound: off', 'mute'),
    ('All sound', 'speaker'), ('Ambience', 'wind'), ('Music: off', 'noteoff'), ('Music off', 'noteoff'), ('Music', 'note'),
    ('Style', 'spark'), ('Reader', 'speak'), ('Read again', 'again'), ('Stop', 'stop'), ('Voice', 'mic'), ('Speed', 'speed'),
    ('Keys', 'key'), ('Chart', 'map'), ('Achievements', 'trophy'), ('About', 'info'), ('Glossary', 'book'),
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

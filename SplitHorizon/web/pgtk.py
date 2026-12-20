"""pgtk.py - the tkinter our games use, drawn with pygame (web-common, 2026-12-20).

Starfall, Split Horizon and Ashfall were written for tkinter. A browser cannot run tkinter, so their web copies only showed
words. This module is a stand-in: the same names (Tk, Frame, Label, Button, Canvas, Text, Toplevel, PhotoImage, pack, grid,
bind, after...) drawn on one pygame surface. The game's own window code runs unchanged, on the PC and in the browser.

    import pgtk; pgtk.install()          # before the game imports tkinter
    import tkinter as tk                 # now pgtk
    root = tk.Tk(); ...; root.mainloop() # PC. The browser calls root.step() from its async loop instead.

Only what our games use is here. Unknown options are kept and ignored, so a new option never crashes a window.
"""
import math
import os
import sys
import time
import types

import pygame

HERE = os.path.dirname(os.path.abspath(__file__))
WEB = sys.platform == 'emscripten'


class TclError(Exception):
    pass


# ---------------------------------------------------------------------------------------------- colours
NAMED = {'black': (0, 0, 0), 'white': (255, 255, 255), 'red': (255, 0, 0), 'green': (0, 128, 0), 'blue': (0, 0, 255),
         'yellow': (255, 255, 0), 'cyan': (0, 255, 255), 'magenta': (255, 0, 255), 'gray': (190, 190, 190), 'grey': (190, 190, 190),
         'orange': (255, 165, 0), 'purple': (160, 32, 240), 'brown': (165, 42, 42), 'pink': (255, 192, 203), 'gold': (255, 215, 0),
         'darkgray': (169, 169, 169), 'darkgrey': (169, 169, 169), 'lightgray': (211, 211, 211), 'lightgrey': (211, 211, 211),
         'dimgray': (105, 105, 105), 'navy': (0, 0, 128), 'darkred': (139, 0, 0), 'darkgreen': (0, 100, 0), 'silver': (192, 192, 192),
         'systembuttonface': (240, 240, 240), 'systemwindow': (255, 255, 255), 'systembuttontext': (0, 0, 0)}
_CCACHE = {}


def colour(c, default=None):
    """'#rgb', '#rrggbb', '#rrrrggggbbbb', a name, or a tuple -> (r, g, b); '' or None -> default."""
    if c is None or c == '':
        return default
    if isinstance(c, tuple):
        return c[:3]
    got = _CCACHE.get(c)
    if got is not None:
        return got
    s = str(c).strip().lower()
    out = default
    if s.startswith('#'):
        h = s[1:]
        try:
            if len(h) == 3:
                out = tuple(int(ch * 2, 16) for ch in h)
            elif len(h) == 6:
                out = (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
            elif len(h) == 12:
                out = (int(h[0:2], 16), int(h[4:6], 16), int(h[8:10], 16))
            elif len(h) == 9:
                out = (int(h[0:2], 16), int(h[3:5], 16), int(h[6:8], 16))
        except ValueError:
            out = default
    else:
        s2 = s.replace(' ', '')
        if s2 in NAMED:
            out = NAMED[s2]
        elif s2.startswith(('gray', 'grey')) and s2[4:].isdigit():
            v = int(int(s2[4:]) * 255 / 100)
            out = (v, v, v)
    _CCACHE[c] = out
    return out


# ---------------------------------------------------------------------------------------------- fonts
FONT_DIR = os.path.join(HERE, 'fonts')
MONO = ('consolas', 'courier', 'courier new', 'lucida console', 'terminal', 'fixedsys', 'menlo', 'monaco', 'dejavu sans mono', 'fixed', 'tkfixedfont')
SCALE = 96.0 / 72.0          # Tk points on a 96-dpi screen (Windows): 10 pt is 13 px
_FONTS = {}
_FILES = {}


REGISTERED_NAMES = []
REGISTERED = {}         # a game's own fonts: family (lower case) -> .ttf path


def register_font(family, path):
    """A font file the game brings (Split Horizon's VT323, Share Tech Mono): its family name now draws with that file."""
    if os.path.isfile(path):
        REGISTERED[str(family).lower()] = path
        if family not in REGISTERED_NAMES:
            REGISTERED_NAMES.append(family)
        for k in [k for k in _FONTS if k[0] == str(family).lower()]:
            _FONTS.pop(k, None)
        return True
    return False


def _font_file(mono, bold, italic):
    names = (['DejaVuSansMono-BoldOblique.ttf'] if bold and italic else []) + \
            (['DejaVuSansMono-Bold.ttf'] if bold else []) + (['DejaVuSansMono-Oblique.ttf'] if italic else []) + ['DejaVuSansMono.ttf'] \
        if mono else (['DejaVuSans-Bold.ttf'] if bold else []) + ['DejaVuSans.ttf']
    for n in names:
        key = n
        if key not in _FILES:
            p = os.path.join(FONT_DIR, n)
            _FILES[key] = p if os.path.isfile(p) else None
        if _FILES[key]:
            return _FILES[key], n
    return None, None


def parse_font(spec):
    """A Tk font spec -> (family, size_pt, bold, italic, underline)."""
    if isinstance(spec, Font):
        return spec.family, spec.size, spec.weight == 'bold', spec.slant == 'italic', spec.underline
    if spec is None or spec == '':
        return 'Segoe UI', 9, False, False, False
    if isinstance(spec, str):
        if spec.lower() in ('tkdefaultfont', 'tktextfont', 'tkmenufont', 'tkheadingfont', 'tkcaptionfont', 'tksmallcaptionfont', 'tkiconfont', 'tktooltipfont'):
            return 'Segoe UI', 9, False, False, False
        if spec.lower() == 'tkfixedfont':
            return 'Consolas', 10, False, False, False
        if spec.startswith('{'):
            fam, _, rest = spec[1:].partition('}')
            parts = [fam] + rest.split()
        else:
            parts = spec.split()
        spec = tuple(parts)
    spec = tuple(spec)
    family = str(spec[0]) if spec else 'Segoe UI'
    size = 9
    if len(spec) > 1:
        try:
            size = int(float(spec[1]))
        except (TypeError, ValueError):
            size = 9
    styles = ' '.join(str(s) for s in spec[2:]).lower()
    return family, size, 'bold' in styles, 'italic' in styles, 'underline' in styles


def pyfont(spec):
    """A pygame Font for a Tk spec, cached."""
    fam, size, bold, italic, underline = parse_font(spec)
    key = (fam.lower(), size, bold, italic, underline)
    f = _FONTS.get(key)
    if f is not None:
        return f
    px = -size if size < 0 else max(6, int(round(size * SCALE)))
    mono = fam.lower() in MONO
    if fam.lower() in REGISTERED:
        path, name = REGISTERED[fam.lower()], ''
    else:
        path, name = _font_file(mono, bold, italic)
    try:
        f = pygame.font.Font(path, px)
    except Exception:
        f = pygame.font.Font(None, int(px * 1.25))
    if bold and (not name or 'Bold' not in name):
        f.set_bold(True)
    if italic and (not name or 'Oblique' not in name):
        f.set_italic(True)
    if underline:
        f.set_underline(True)
    _FONTS[key] = f
    return f


class Font(object):
    """tkinter.font.Font: measure() and metrics() are what the games ask."""

    def __init__(self, root=None, font=None, family='Segoe UI', size=9, weight='normal', slant='roman', underline=False, **kw):
        if font is not None:
            fam, sz, b, i, u = parse_font(font)
            family, size, weight, slant, underline = fam, sz, 'bold' if b else 'normal', 'italic' if i else 'roman', u
        self.family, self.size, self.weight, self.slant, self.underline = family, size, weight, slant, underline

    def spec(self):
        return (self.family, self.size) + (('bold',) if self.weight == 'bold' else ()) + (('italic',) if self.slant == 'italic' else ())

    def measure(self, text, displayof=None):
        return pyfont(self.spec()).size(str(text))[0]

    def metrics(self, *which, **kw):
        f = pyfont(self.spec())
        d = {'ascent': f.get_ascent(), 'descent': -f.get_descent(), 'linespace': f.get_linesize(), 'fixed': int(self.family.lower() in MONO)}
        return d[which[0]] if which else d

    def actual(self, option=None):
        d = {'family': self.family, 'size': self.size, 'weight': self.weight, 'slant': self.slant, 'underline': int(self.underline)}
        return d[option] if option else d

    def configure(self, **kw):
        for k, v in kw.items():
            setattr(self, k, v)
    config = configure

    def cget(self, k):
        return getattr(self, k)

    def copy(self):
        return Font(family=self.family, size=self.size, weight=self.weight, slant=self.slant, underline=self.underline)

    def __str__(self):
        return '{%s} %d%s' % (self.family, self.size, ' bold' if self.weight == 'bold' else '')


def families(root=None, displayof=None):
    return tuple(REGISTERED_NAMES) + ('Consolas', 'Courier New', 'Courier', 'Segoe UI', 'Arial', 'DejaVu Sans Mono', 'DejaVu Sans', 'Georgia', 'Times New Roman')


def nametofont(name, root=None):
    return Font(font=name)


_RCACHE = {}


def render(f, text, fg):
    """f.render(text, True, fg), remembered: the same words in the same font and colour are drawn once."""
    key = (id(f), text, fg)
    img = _RCACHE.get(key)
    if img is None:
        if len(_RCACHE) > 6000:
            _RCACHE.clear()
        img = f.render(text, True, fg)
        _RCACHE[key] = img
    return img


def line_h(spec):
    return pyfont(spec).get_linesize()


def text_w(spec, s):
    return pyfont(spec).size(s)[0]


_WCACHE = {}


def wrap_lines(spec, text, width):
    """Text wrapped to a pixel width (Tk's wraplength), keeping its own newlines."""
    f = pyfont(spec)
    key = (id(f), text, width)
    got = _WCACHE.get(key)
    if got is not None:
        return got
    if len(_WCACHE) > 4000:
        _WCACHE.clear()
    got = _WCACHE[key] = _wrap(f, text, width)
    return got


def _wrap(f, text, width):
    out = []
    for para in str(text).split('\n'):
        if width is None or width <= 0 or f.size(para)[0] <= width:
            out.append(para)
            continue
        words = para.split(' ')
        cur = ''
        for w in words:
            trial = w if not cur else cur + ' ' + w
            if f.size(trial)[0] <= width or not cur:
                cur = trial
                while f.size(cur)[0] > width and len(cur) > 1:       # one word wider than the line: break it
                    k = len(cur)
                    while k > 1 and f.size(cur[:k])[0] > width:
                        k -= 1
                    out.append(cur[:k])
                    cur = cur[k:]
            else:
                out.append(cur)
                cur = w
        out.append(cur)
    return out


# ---------------------------------------------------------------------------------------------- images
class PhotoImage(object):
    """tkinter.PhotoImage on a pygame Surface: width/height, file=, data= (PPM bytes), put(), get(), zoom(), subsample()."""
    _n = 0

    def __init__(self, name=None, cnf=None, master=None, width=0, height=0, file=None, data=None, format=None, **kw):
        PhotoImage._n += 1
        self.name = name or 'pyimage%d' % PhotoImage._n
        self.surf = None
        if file:
            try:
                self.surf = pygame.image.load(str(file))
                try:
                    self.surf = self.surf.convert_alpha()
                except Exception:
                    pass
            except Exception as e:
                raise TclError('couldn\'t open "%s": %s' % (file, e))
        elif data:
            self.surf = _decode_data(data)
        if self.surf is None:
            self.surf = pygame.Surface((max(1, int(width or 1)), max(1, int(height or 1))), pygame.SRCALPHA)
            self.surf.fill((0, 0, 0, 0))
            self._blank_size = (int(width or 0), int(height or 0))
        self.version = 0

    def width(self):
        return self.surf.get_width()

    def height(self):
        return self.surf.get_height()

    def put(self, data, to=None):
        """put('#rrggbb', (x, y)) for one pixel, or put('{#.. #..} {#.. #..}', to=(x, y)) for rows."""
        self.version += 1
        if isinstance(to, (tuple, list)) and len(to) >= 2:
            x0, y0 = int(to[0]), int(to[1])
        else:
            x0, y0 = 0, 0
        if isinstance(data, str) and not data.strip().startswith('{') and ' ' not in data.strip():
            c = colour(data)
            if c is not None:
                if isinstance(to, (tuple, list)) and len(to) == 4:          # a rectangle filled
                    self.surf.fill(c + (255,), pygame.Rect(int(to[0]), int(to[1]), int(to[2]) - int(to[0]), int(to[3]) - int(to[1])))
                else:
                    self._grow(x0 + 1, y0 + 1)
                    self.surf.set_at((x0, y0), c + (255,))
            return
        rows = _rows(data)
        if not rows:
            return
        self._grow(x0 + max(len(r) for r in rows), y0 + len(rows))
        for j, row in enumerate(rows):
            for i, cs in enumerate(row):
                c = colour(cs)
                if c is not None:
                    self.surf.set_at((x0 + i, y0 + j), c + (255,))

    def _grow(self, w, h):
        bw, bh = getattr(self, '_blank_size', (1, 1))
        if (bw == 0 or bh == 0) and (w > self.surf.get_width() or h > self.surf.get_height()):
            s = pygame.Surface((max(w, self.surf.get_width()), max(h, self.surf.get_height())), pygame.SRCALPHA)
            s.fill((0, 0, 0, 0))
            s.blit(self.surf, (0, 0))
            self.surf = s

    def get(self, x, y):
        c = self.surf.get_at((int(x), int(y)))
        return (c[0], c[1], c[2])

    def transparency_get(self, x, y):
        return self.surf.get_at((int(x), int(y)))[3] == 0

    def transparency_set(self, x, y, flag):
        c = self.surf.get_at((int(x), int(y)))
        self.surf.set_at((int(x), int(y)), (c[0], c[1], c[2], 0 if flag else 255))

    def zoom(self, x, y=None):
        y = x if y is None else y
        out = PhotoImage(width=1, height=1)
        out.surf = pygame.transform.scale(self.surf, (max(1, self.surf.get_width() * int(x)), max(1, self.surf.get_height() * int(y))))
        return out

    def subsample(self, x, y=None):
        y = x if y is None else y
        out = PhotoImage(width=1, height=1)
        w, h = max(1, self.surf.get_width() // int(x)), max(1, self.surf.get_height() // int(y))
        out.surf = pygame.transform.scale(self.surf, (w, h))
        return out

    def copy(self):
        out = PhotoImage(width=1, height=1)
        out.surf = self.surf.copy()
        return out

    def blank(self):
        self.surf.fill((0, 0, 0, 0))
        self.version += 1

    def configure(self, **kw):
        if kw.get('file'):
            self.surf = PhotoImage(file=kw['file']).surf
        if kw.get('data'):
            self.surf = _decode_data(kw['data'])
        self.version += 1
    config = configure

    def cget(self, k):
        return {'width': self.width(), 'height': self.height()}.get(k, '')

    def write(self, filename, format=None, from_coords=None):
        pygame.image.save(self.surf, filename)

    def __str__(self):
        return self.name


BitmapImage = PhotoImage


def _rows(data):
    s = data.decode('ascii', 'replace') if isinstance(data, bytes) else str(data)
    s = s.strip()
    rows = []
    if s.startswith('{'):
        for part in s.split('}'):
            part = part.strip().lstrip('{').strip()
            if part:
                rows.append(part.split())
    else:
        rows.append(s.split())
    return rows


def _decode_data(data):
    if isinstance(data, str):
        try:
            import base64
            raw = base64.b64decode(data)
        except Exception:
            raw = data.encode('latin-1')
    else:
        raw = bytes(data)
    if raw[:2] in (b'P6', b'P5'):
        return _ppm(raw)
    try:
        import io
        return pygame.image.load(io.BytesIO(raw))
    except Exception:
        return pygame.Surface((1, 1), pygame.SRCALPHA)


def _ppm(raw):
    parts = []
    i = 2
    while len(parts) < 3:
        while raw[i:i + 1].isspace():
            i += 1
        if raw[i:i + 1] == b'#':
            while raw[i:i + 1] not in (b'\n', b''):
                i += 1
            continue
        j = i
        while not raw[j:j + 1].isspace():
            j += 1
        parts.append(int(raw[i:j]))
        i = j
    i += 1
    w, h, mx = parts
    body = raw[i:]
    if raw[:2] == b'P5':
        body = bytes(b for b in body[:w * h] for _ in range(3))
    surf = pygame.image.frombuffer(bytes(body[:w * h * 3]), (w, h), 'RGB')
    return surf.copy()


# ---------------------------------------------------------------------------------------------- variables
class Variable(object):
    _default = ''

    def __init__(self, master=None, value=None, name=None):
        self._v = self._default if value is None else value
        self._traces = []

    def get(self):
        return self._v

    def set(self, v):
        self._v = v
        for mode, cb in list(self._traces):
            try:
                cb('', '', 'write')
            except TypeError:
                cb()
        _APP.dirty = True

    def trace_add(self, mode, cb):
        self._traces.append((mode, cb))
        return str(len(self._traces))

    def trace(self, mode, cb):
        return self.trace_add(mode, cb)
    trace_variable = trace

    def trace_remove(self, mode, name):
        pass


class StringVar(Variable):
    _default = ''


class IntVar(Variable):
    _default = 0

    def get(self):
        try:
            return int(self._v)
        except (TypeError, ValueError):
            return 0


class DoubleVar(Variable):
    _default = 0.0


class BooleanVar(Variable):
    _default = False

    def get(self):
        return bool(self._v)


# ---------------------------------------------------------------------------------------------- events
class Event(object):
    def __init__(self, widget, x=0, y=0, **kw):
        self.widget = widget
        self.x, self.y = x, y
        self.x_root, self.y_root = kw.pop('x_root', x), kw.pop('y_root', y)
        self.keysym, self.char, self.keycode, self.num, self.delta, self.state = '', '', 0, 0, 0, 0
        self.width = self.height = 0
        self.type = ''
        for k, v in kw.items():
            setattr(self, k, v)


KEYSYMS = {pygame.K_RETURN: 'Return', pygame.K_KP_ENTER: 'Return', pygame.K_ESCAPE: 'Escape', pygame.K_TAB: 'Tab', pygame.K_BACKSPACE: 'BackSpace',
           pygame.K_DELETE: 'Delete', pygame.K_LEFT: 'Left', pygame.K_RIGHT: 'Right', pygame.K_UP: 'Up', pygame.K_DOWN: 'Down',
           pygame.K_HOME: 'Home', pygame.K_END: 'End', pygame.K_PAGEUP: 'Prior', pygame.K_PAGEDOWN: 'Next', pygame.K_SPACE: 'space',
           pygame.K_LSHIFT: 'Shift_L', pygame.K_RSHIFT: 'Shift_R', pygame.K_LCTRL: 'Control_L', pygame.K_RCTRL: 'Control_R',
           pygame.K_LALT: 'Alt_L', pygame.K_RALT: 'Alt_R', pygame.K_INSERT: 'Insert'}
for _i in range(1, 13):
    KEYSYMS[getattr(pygame, 'K_F%d' % _i)] = 'F%d' % _i
PUNCT = {'+': 'plus', '=': 'equal', '-': 'minus', '_': 'underscore', ',': 'comma', '.': 'period', '/': 'slash', '?': 'question',
         ';': 'semicolon', ':': 'colon', "'": 'apostrophe', '"': 'quotedbl', '[': 'bracketleft', ']': 'bracketright', '\\': 'backslash',
         '`': 'grave', '~': 'asciitilde', '!': 'exclam', '@': 'at', '#': 'numbersign', '$': 'dollar', '%': 'percent', '^': 'asciicircum',
         '&': 'ampersand', '*': 'asterisk', '(': 'parenleft', ')': 'parenright', ' ': 'space', '<': 'less', '>': 'greater', '|': 'bar',
         '{': 'braceleft', '}': 'braceright'}


def norm_seq(seq):
    """'<Control-m>' -> ('Key', 'm', {'Control'}); '<Button-1>' -> ('Button', '1', set()); 'a' -> ('Key', 'a', set())."""
    s = seq.strip()
    if not (s.startswith('<') and s.endswith('>')):
        return ('Key', PUNCT.get(s, s), frozenset())
    parts = s[1:-1].split('-')
    mods = set()
    while len(parts) > 1 and parts[0] in ('Control', 'Shift', 'Alt', 'Command', 'Double', 'Any', 'Option', 'Mod1', 'Lock', 'Triple'):
        mods.add(parts.pop(0))
    head = parts[0]
    rest = '-'.join(parts[1:]) if len(parts) > 1 else ''
    if head in ('Button', 'ButtonPress'):
        return ('Button', rest or '', frozenset(mods))
    if head == 'ButtonRelease':
        return ('ButtonRelease', rest or '', frozenset(mods))
    if head in ('Key', 'KeyPress'):
        return ('Key', PUNCT.get(rest, rest), frozenset(mods))
    if head == 'KeyRelease':
        return ('KeyRelease', PUNCT.get(rest, rest), frozenset(mods))
    if head in ('Enter', 'Leave', 'Motion', 'Configure', 'MouseWheel', 'Destroy', 'FocusIn', 'FocusOut', 'Map', 'Unmap', 'Visibility', 'Expose', 'Activate', 'Deactivate', 'Return'):
        if head == 'Return':
            return ('Key', 'Return', frozenset(mods))
        if head == 'Motion' and mods & {'B1', 'Button1'}:
            return ('B1-Motion', '', frozenset())
        return (head, '', frozenset(mods))
    if head.startswith('B1') and 'Motion' in s:
        return ('B1-Motion', '', frozenset())
    if head.isdigit():
        return ('Button', head, frozenset(mods))
    return ('Key', head, frozenset(mods))


# ---------------------------------------------------------------------------------------------- the app (one pygame window)
class _AppState(object):
    def __init__(self):
        self.root = None
        self.screen = None
        self.size = (1280, 800)
        self.toplevels = []          # root first, then Toplevels in stacking order
        self.afters = {}             # id -> (due, fn, args)
        self._after_n = 0
        self.dirty = True
        self.layout_dirty = True
        self.focus = None
        self.hover = []              # the widget chain under the mouse
        self.grab = None             # the widget the mouse button went down on
        self.mouse = (0, 0)
        self.all_bindings = {}
        self.cursor = None
        self.pos_reader = None       # the browser's own mouse reader (webwrap: the canvas is scaled)
        self.mods = set()
        self.running = True
        self.fullscreen = False
        self.clock = None
        self.drag = None             # (toplevel, dx, dy) while a title bar is dragged
        self.text_hover = None


_APP = _AppState()


def _now_ms():
    return time.time() * 1000.0


def _parse_pad(p):
    if p is None or p == '':
        return 0, 0
    if isinstance(p, (tuple, list)):
        if len(p) == 1:
            return int(p[0]), int(p[0])
        return int(p[0]), int(p[1])
    if isinstance(p, str) and ' ' in p.strip():
        a, b = p.split()[:2]
        return int(float(a)), int(float(b))
    try:
        v = int(float(p))
    except (TypeError, ValueError):
        v = 0
    return v, v


def _dist(p):
    """Tk distances: 10, '10', '2m', '1c', '12p'."""
    if p is None or p == '':
        return 0
    if isinstance(p, (int, float)):
        return int(p)
    s = str(p).strip()
    try:
        if s.endswith('m'):
            return int(float(s[:-1]) * 3.78)
        if s.endswith('c'):
            return int(float(s[:-1]) * 37.8)
        if s.endswith('p'):
            return int(float(s[:-1]) * SCALE)
        if s.endswith('i'):
            return int(float(s[:-1]) * 96)
        return int(float(s))
    except ValueError:
        return 0


SIZE_KEYS = {'text', 'image', 'font', 'width', 'height', 'padx', 'pady', 'bd', 'borderwidth', 'wraplength', 'compound',
             'highlightthickness', 'textvariable', 'scrollregion', 'orient', 'length', 'values', 'label', 'showvalue', 'menu', 'indicatoron'}


class Misc(object):
    """What every widget (and the root) shares: options, bindings, after, winfo, geometry managers."""
    _defaults = {}
    _kind = 'Frame'

    def _init(self, master, opts):
        self.master = master
        self.children = {}
        self._kids = []
        self.opts = dict(self._defaults)
        for k, v in opts.items():
            self.opts[k.rstrip('_')] = v
        self._bind = {}
        self._mgr = None          # 'pack' | 'grid' | 'place' | None
        self._pk = {}             # its manager's options
        self.x = self.y = 0       # absolute position on the screen surface
        self.w = self.h = 1
        self._laid = False
        self._alive = True
        self._last_size = None
        self._gcol = {}
        self._grow = {}
        self._propagate = True
        self._name = '!%s%d' % (self._kind.lower(), id(self) % 100000)
        if master is not None:
            master._kids.append(self)
            master.children[self._name] = self
        _APP.layout_dirty = _APP.dirty = True

    # ---- options
    def configure(self, cnf=None, **kw):
        if cnf:
            kw.update(cnf)
        if not kw:
            return dict((k, (k, '', '', '', v)) for k, v in self.opts.items())
        for k, v in kw.items():
            self.opts[k.rstrip('_')] = v
        self._changed(kw)
        _APP.dirty = True
        if set(k.rstrip('_') for k in kw) & SIZE_KEYS:
            _APP.layout_dirty = True
    config = configure

    def _changed(self, kw):
        pass

    def cget(self, key):
        return self.opts.get(key.rstrip('_'), '')

    def __getitem__(self, key):
        return self.cget(key)

    def __setitem__(self, key, value):
        self.configure(**{key: value})

    def keys(self):
        return list(self.opts.keys())

    # ---- bindings
    def bind(self, seq=None, func=None, add=None):
        if seq is None:
            return list(self._bind.keys())
        key = norm_seq(seq)
        if func is None:
            return self._bind.get(key)
        if add:
            self._bind.setdefault(key, []).append(func)
        else:
            self._bind[key] = [func]
        return '%d' % id(func)

    def unbind(self, seq, funcid=None):
        self._bind.pop(norm_seq(seq), None)

    def bind_all(self, seq, func=None, add=None):
        key = norm_seq(seq)
        if add:
            _APP.all_bindings.setdefault(key, []).append(func)
        else:
            _APP.all_bindings[key] = [func]

    def unbind_all(self, seq):
        _APP.all_bindings.pop(norm_seq(seq), None)

    def bind_class(self, cls, seq, func=None, add=None):
        pass

    def event_generate(self, seq, **kw):
        k = norm_seq(seq)
        _fire(self._bind.get(k), Event(self, **kw))

    def bindtags(self, tags=None):
        return ()

    # ---- after
    def after(self, ms, func=None, *args):
        if func is None:
            time.sleep(ms / 1000.0)
            return None
        _APP._after_n += 1
        aid = 'after#%d' % _APP._after_n
        _APP.afters[aid] = (_now_ms() + float(ms), func, args)
        return aid

    def after_idle(self, func, *args):
        return self.after(0, func, *args)

    def after_cancel(self, aid):
        _APP.afters.pop(aid, None)

    # ---- the loop
    def update_idletasks(self):
        _layout_all()

    def update(self):
        _layout_all()
        if not WEB:
            _pump(False)
            _render()

    def mainloop(self, n=0):
        _APP.clock = pygame.time.Clock()
        while _APP.running and _APP.root is not None and _APP.root._alive:
            step()
            _APP.clock.tick(60)

    def quit(self):
        _APP.running = False

    def wait_window(self, window=None):
        w = window or self
        while _APP.running and w._alive and not WEB:
            step()
            pygame.time.wait(16)

    def wait_variable(self, var=None):
        if WEB:
            return
        start = var.get() if var is not None else None
        seen = [False]
        if var is not None:
            var.trace_add('write', lambda *a: seen.__setitem__(0, True))
        while _APP.running and not seen[0]:
            step()
            pygame.time.wait(16)
    waitvar = wait_variable

    def wait_visibility(self, w=None):
        _layout_all()

    def grab_set(self):
        pass

    def grab_release(self):
        pass

    def focus_set(self):
        _APP.focus = self
    focus = focus_set
    focus_force = focus_set

    def focus_get(self):
        return _APP.focus

    def focus_displayof(self):
        return _APP.focus

    def tk_focusNext(self):
        return self

    def winfo_toplevel(self):
        w = self
        while w is not None and not isinstance(w, (Tk, Toplevel)):
            w = w.master
        return w

    # ---- winfo
    def winfo_width(self):
        return self.w if self._laid else 1

    def winfo_height(self):
        return self.h if self._laid else 1

    def winfo_reqwidth(self):
        return self._req()[0]

    def winfo_reqheight(self):
        return self._req()[1]

    def winfo_x(self):
        return self.x - (self.master.x if self.master is not None else 0)

    def winfo_y(self):
        return self.y - (self.master.y if self.master is not None else 0)

    def winfo_rootx(self):
        return self.x

    def winfo_rooty(self):
        return self.y

    def winfo_screenwidth(self):
        return _APP.size[0]

    def winfo_screenheight(self):
        return _APP.size[1]

    def winfo_exists(self):
        return 1 if self._alive else 0

    def winfo_ismapped(self):
        if not self._alive:
            return 0
        w = self
        while w is not None:
            if isinstance(w, (Tk, Toplevel)):
                return 0 if getattr(w, '_withdrawn', False) else 1
            if w._mgr is None:
                return 0
            w = w.master
        return 1

    def winfo_viewable(self):
        return self.winfo_ismapped()

    def winfo_children(self):
        return [k for k in self._kids if k._alive and not isinstance(k, Toplevel)] + [k for k in self._kids if k._alive and isinstance(k, Toplevel)]

    def winfo_pointerxy(self):
        return _APP.mouse

    def winfo_pointerx(self):
        return _APP.mouse[0]

    def winfo_pointery(self):
        return _APP.mouse[1]

    def winfo_containing(self, x, y):
        return _hit(x, y)

    def winfo_class(self):
        return self._kind

    def winfo_fpixels(self, d):
        return float(_dist(d))

    def winfo_pixels(self, d):
        return _dist(d)

    def winfo_rgb(self, c):
        r, g, b = colour(c, (0, 0, 0))
        return r * 257, g * 257, b * 257

    def winfo_id(self):
        return id(self)

    def winfo_name(self):
        return self._name

    def winfo_manager(self):
        return self._mgr or ''

    def winfo_geometry(self):
        return '%dx%d+%d+%d' % (self.w, self.h, self.winfo_x(), self.winfo_y())

    def nametowidget(self, name):
        return self

    def register(self, func, *a):
        return func

    def option_add(self, *a, **kw):
        pass

    def tk_setPalette(self, *a, **kw):
        pass

    def clipboard_clear(self):
        _APP.clip = ''

    def clipboard_append(self, s):
        _APP.clip = getattr(_APP, 'clip', '') + str(s)

    def clipboard_get(self):
        return getattr(_APP, 'clip', '')

    def bell(self):
        pass

    def lift(self, above=None):
        """A window comes to the front; any other widget goes above its siblings (drawn last, clicked first)."""
        if isinstance(self, (Tk, Toplevel)):
            if self in _APP.toplevels and self is not _APP.root:
                _APP.toplevels.remove(self)
                _APP.toplevels.append(self)
        elif self.master is not None and self in self.master._kids:
            self.master._kids.remove(self)
            self.master._kids.append(self)
        _APP.dirty = True
    tkraise = lift

    def lower(self, below=None):
        if isinstance(self, (Tk, Toplevel)):
            if self in _APP.toplevels and self is not _APP.root:
                _APP.toplevels.remove(self)
                _APP.toplevels.insert(1, self)
        elif self.master is not None and self in self.master._kids:
            self.master._kids.remove(self)
            self.master._kids.insert(0, self)
        _APP.dirty = True

    # ---- destroy
    def destroy(self):
        if not self._alive:
            return
        for k in list(self._kids):
            k.destroy()
        self._alive = False
        _fire(self._bind.get(('Destroy', '', frozenset())), Event(self))
        if self.master is not None:
            if self in self.master._kids:
                self.master._kids.remove(self)
            self.master.children.pop(self._name, None)
        if self in _APP.toplevels:
            _APP.toplevels.remove(self)
        if _APP.focus is self:
            _APP.focus = None
        _APP.hover = [w for w in _APP.hover if w is not self]
        if _APP.grab is self:
            _APP.grab = None
        _APP.layout_dirty = _APP.dirty = True

    # ---- geometry: pack
    def pack(self, cnf=None, **kw):
        if cnf:
            kw.update(cnf)
        m = kw.get('in_') or self.master
        before, after = kw.pop('before', None), kw.pop('after', None)
        if self._mgr != 'pack':
            self._forget_mgr()
            self._mgr = 'pack'
            self._pk = {'side': 'top', 'fill': 'none', 'expand': False, 'padx': 0, 'pady': 0, 'ipadx': 0, 'ipady': 0, 'anchor': 'center'}
            m._packlist().append(self)
        self._pk.update(kw)
        lst = m._packlist()
        if before is not None or after is not None:
            if self in lst:
                lst.remove(self)
            ref = before if before is not None else after
            if ref in lst:
                i = lst.index(ref)
                lst.insert(i if before is not None else i + 1, self)
            else:
                lst.append(self)
        _APP.layout_dirty = _APP.dirty = True
    pack_configure = pack

    def _packlist(self):
        if not hasattr(self, '_pl'):
            self._pl = []
        return self._pl

    def pack_forget(self):
        if self._mgr == 'pack' and self.master is not None and self in self.master._packlist():
            self.master._packlist().remove(self)
        self._mgr = None
        _APP.layout_dirty = _APP.dirty = True

    def pack_info(self):
        return dict(self._pk, **{'in': self.master})

    def pack_slaves(self):
        return list(self._packlist())

    def pack_propagate(self, flag=None):
        if flag is None:
            return self._propagate
        self._propagate = bool(flag)
        _APP.layout_dirty = True
    propagate = pack_propagate

    # ---- geometry: grid
    def grid(self, cnf=None, **kw):
        if cnf:
            kw.update(cnf)
        if self._mgr != 'grid':
            self._forget_mgr()
            self._mgr = 'grid'
            self._pk = {'row': None, 'column': 0, 'rowspan': 1, 'columnspan': 1, 'sticky': '', 'padx': 0, 'pady': 0, 'ipadx': 0, 'ipady': 0}
        self._pk.update(kw)
        if self._pk.get('row') is None:
            used = [k._pk.get('row') or 0 for k in self.master._kids if k._mgr == 'grid' and k is not self and k._pk.get('row') is not None]
            self._pk['row'] = (max(used) + 1) if used else 0
        _APP.layout_dirty = _APP.dirty = True
    grid_configure = grid

    def grid_forget(self):
        self._mgr = None
        _APP.layout_dirty = _APP.dirty = True
    grid_remove = grid_forget

    def grid_info(self):
        return dict(self._pk)

    def grid_columnconfigure(self, index, cnf=None, **kw):
        if cnf:
            kw.update(cnf)
        for i in (index if isinstance(index, (list, tuple)) else [index]):
            self._gcol.setdefault(int(i), {}).update(kw)
        _APP.layout_dirty = True
    columnconfigure = grid_columnconfigure

    def grid_rowconfigure(self, index, cnf=None, **kw):
        if cnf:
            kw.update(cnf)
        for i in (index if isinstance(index, (list, tuple)) else [index]):
            self._grow.setdefault(int(i), {}).update(kw)
        _APP.layout_dirty = True
    rowconfigure = grid_rowconfigure

    def grid_propagate(self, flag=None):
        return self.pack_propagate(flag)

    def grid_slaves(self, row=None, column=None):
        return [k for k in self._kids if k._mgr == 'grid' and k._alive and (row is None or k._pk.get('row') == row) and (column is None or k._pk.get('column') == column)]

    def grid_size(self):
        ks = self.grid_slaves()
        return (max([k._pk['column'] + k._pk.get('columnspan', 1) for k in ks] or [0]), max([k._pk['row'] + k._pk.get('rowspan', 1) for k in ks] or [0]))

    def grid_bbox(self, *a):
        return (0, 0, self.w, self.h)

    # ---- geometry: place
    def place(self, cnf=None, **kw):
        if cnf:
            kw.update(cnf)
        if self._mgr != 'place':
            self._forget_mgr()
            self._mgr = 'place'
            self._pk = {}
        self._pk.update(kw)
        _APP.layout_dirty = _APP.dirty = True
    place_configure = place

    def place_forget(self):
        self._mgr = None
        _APP.layout_dirty = _APP.dirty = True

    def place_info(self):
        return dict(self._pk)

    def _forget_mgr(self):
        if self._mgr == 'pack':
            self.pack_forget()
        self._mgr = None

    # ---- requested size
    def _own_req(self):
        """The widget's own wanted size, before children (width/height options)."""
        bd = self._border()
        return (_dist(self.opts.get('width', 0)) or 0) + 2 * bd, (_dist(self.opts.get('height', 0)) or 0) + 2 * bd

    def _border(self):
        return _dist(self.opts.get('bd', self.opts.get('borderwidth', 0))) + _dist(self.opts.get('highlightthickness', 0))

    def _req(self):
        kids_pack = [k for k in self._packlist() if k._alive and k._mgr == 'pack']
        kids_grid = [k for k in self._kids if k._alive and k._mgr == 'grid']
        ow, oh = self._own_req()
        if not self._propagate or (not kids_pack and not kids_grid):
            return ow, oh
        bd = self._border()
        if kids_grid:
            cw, rh = _grid_sizes(self, kids_grid)
            w, h = sum(cw.values()), sum(rh.values())
            if kids_pack:
                pw, ph = _pack_req(kids_pack)
                w, h = max(w, pw), max(h, ph)
        else:
            w, h = _pack_req(kids_pack)
        return w + 2 * bd, h + 2 * bd

    # ---- drawing (overridden)
    def _draw(self, surf, clip):
        bg = colour(self.opts.get('bg', self.opts.get('background')))
        if bg is not None:
            surf.fill(bg, pygame.Rect(self.x, self.y, self.w, self.h).clip(clip))
        self._draw_border(surf, clip)

    def _draw_border(self, surf, clip):
        ht = _dist(self.opts.get('highlightthickness', 0))
        if ht > 0:
            hc = colour(self.opts.get('highlightbackground'), None) or colour(self.opts.get('highlightcolor'), (90, 90, 90))
            if _APP.focus is self and self.opts.get('highlightcolor'):
                hc = colour(self.opts['highlightcolor'], hc)
            r = pygame.Rect(self.x, self.y, self.w, self.h)
            old = surf.get_clip()
            surf.set_clip(clip)
            pygame.draw.rect(surf, hc, r, ht)
            surf.set_clip(old)
        bd = _dist(self.opts.get('bd', self.opts.get('borderwidth', 0)))
        relief = self.opts.get('relief', 'flat')
        if bd > 0 and relief not in ('flat', None, ''):
            bg = colour(self.opts.get('bg', self.opts.get('background')), (60, 60, 60))
            light = tuple(min(255, int(c * 1.4 + 30)) for c in bg)
            dark = tuple(int(c * 0.55) for c in bg)
            if relief in ('sunken',):
                light, dark = dark, light
            r = pygame.Rect(self.x + ht, self.y + ht, self.w - 2 * ht, self.h - 2 * ht)
            old = surf.get_clip()
            surf.set_clip(clip)
            if relief in ('solid',):
                pygame.draw.rect(surf, colour(self.opts.get('highlightbackground'), (0, 0, 0)) if False else (0, 0, 0), r, bd)
            elif relief in ('groove', 'ridge'):
                pygame.draw.rect(surf, dark, r, 1)
                pygame.draw.rect(surf, light, r.inflate(-2, -2), 1)
            else:
                for i in range(bd):
                    pygame.draw.line(surf, light, (r.left + i, r.top + i), (r.right - 1 - i, r.top + i))
                    pygame.draw.line(surf, light, (r.left + i, r.top + i), (r.left + i, r.bottom - 1 - i))
                    pygame.draw.line(surf, dark, (r.left + i, r.bottom - 1 - i), (r.right - 1 - i, r.bottom - 1 - i))
                    pygame.draw.line(surf, dark, (r.right - 1 - i, r.top + i), (r.right - 1 - i, r.bottom - 1 - i))
            surf.set_clip(old)

    def _visible_kids(self):
        return [k for k in self._kids if k._alive and k._mgr is not None and not isinstance(k, Toplevel)]

    def _event(self, kind, ev):
        """Mouse and key events this widget handles itself (buttons, text, scrollbars). True = handled."""
        return False

    def __str__(self):
        return '.' + self._name

    def __repr__(self):
        return '<pgtk.%s %s>' % (self._kind, self._name)


def _report():
    """A callback failed: print it and carry on, as Tk does (one bad button must never end the window or the page)."""
    import traceback
    traceback.print_exc()
    _APP.errors = getattr(_APP, 'errors', 0) + 1


def _fire(handlers, ev):
    out = None
    for fn in list(handlers or []):
        try:
            try:
                r = fn(ev)
            except TypeError as e:
                if ('positional argument' in str(e) or 'takes 0' in str(e)) and e.__traceback__.tb_next is None:
                    r = fn()
                else:
                    raise
        except Exception:
            _report()
            r = None
        if r == 'break':
            out = 'break'
    _APP.dirty = True
    return out


def _pack_req(kids):
    width = height = maxw = maxh = 0
    for k in kids:
        rw, rh = k._req()
        pl, pr = _parse_pad(k._pk.get('padx'))
        pt, pb = _parse_pad(k._pk.get('pady'))
        ix, iy = 2 * _dist(k._pk.get('ipadx', 0)), 2 * _dist(k._pk.get('ipady', 0))
        if k._pk.get('side', 'top') in ('top', 'bottom'):
            maxw = max(maxw, rw + pl + pr + ix + width)
            height += rh + pt + pb + iy
        else:
            maxh = max(maxh, rh + pt + pb + iy + height)
            width += rw + pl + pr + ix
    return max(maxw, width), max(maxh, height)


def _expansion(kids, i, cavity, horizontal):
    """Tk's XExpansion/YExpansion: how much extra a packed child that expands may take."""
    min_exp, n = cavity, 0
    for k in kids[i:]:
        rw, rh = k._req()
        pl, pr = _parse_pad(k._pk.get('padx'))
        pt, pb = _parse_pad(k._pk.get('pady'))
        ix, iy = 2 * _dist(k._pk.get('ipadx', 0)), 2 * _dist(k._pk.get('ipady', 0))
        side = k._pk.get('side', 'top')
        if horizontal:
            child = rw + pl + pr + ix
            if side in ('top', 'bottom'):
                if n:
                    cur = (cavity - child) // n
                    min_exp = min(min_exp, cur)
            else:
                cavity -= child
                if _true(k._pk.get('expand')):
                    n += 1
        else:
            child = rh + pt + pb + iy
            if side in ('left', 'right'):
                if n:
                    cur = (cavity - child) // n
                    min_exp = min(min_exp, cur)
            else:
                cavity -= child
                if _true(k._pk.get('expand')):
                    n += 1
    if n:
        min_exp = min(min_exp, cavity // n)
    return max(0, min_exp)


def _true(v):
    if isinstance(v, str):
        return v.lower() in ('1', 'true', 'yes', 'on', 'both', 'x', 'y')
    return bool(v)


def _place_in_frame(k, fx, fy, fw, fh):
    rw, rh = k._req()
    pl, pr = _parse_pad(k._pk.get('padx'))
    pt, pb = _parse_pad(k._pk.get('pady'))
    ix, iy = 2 * _dist(k._pk.get('ipadx', 0)), 2 * _dist(k._pk.get('ipady', 0))
    fill = str(k._pk.get('fill', 'none'))
    w = rw + ix
    if fill in ('x', 'both') or w > fw - pl - pr:
        w = fw - pl - pr
    h = rh + iy
    if fill in ('y', 'both') or h > fh - pt - pb:
        h = fh - pt - pb
    anchor = str(k._pk.get('anchor', 'center'))
    ax = fx + pl + ((fw - pl - pr - w) // 2)
    ay = fy + pt + ((fh - pt - pb - h) // 2)
    if 'w' in anchor:
        ax = fx + pl
    elif 'e' in anchor:
        ax = fx + fw - pr - w
    if anchor.startswith('n'):
        ay = fy + pt
    elif anchor.startswith('s'):
        ay = fy + fh - pb - h
    k._set_geom(ax, ay, max(0, w), max(0, h))


def _arrange_pack(m, kids, bd):
    cx, cy = m.x + bd, m.y + bd
    cw, ch = m.w - 2 * bd, m.h - 2 * bd
    for i, k in enumerate(kids):
        rw, rh = k._req()
        pl, pr = _parse_pad(k._pk.get('padx'))
        pt, pb = _parse_pad(k._pk.get('pady'))
        ix, iy = 2 * _dist(k._pk.get('ipadx', 0)), 2 * _dist(k._pk.get('ipady', 0))
        side = k._pk.get('side', 'top')
        if side in ('top', 'bottom'):
            fw = cw
            fh = rh + pt + pb + iy
            if _true(k._pk.get('expand')):
                fh += _expansion(kids, i, ch, False)
            ch -= fh
            if ch < 0:
                fh += ch
                ch = 0
            fx = cx
            if side == 'top':
                fy = cy
                cy += fh
            else:
                fy = cy + ch
        else:
            fh = ch
            fw = rw + pl + pr + ix
            if _true(k._pk.get('expand')):
                fw += _expansion(kids, i, cw, True)
            cw -= fw
            if cw < 0:
                fw += cw
                cw = 0
            fy = cy
            if side == 'left':
                fx = cx
                cx += fw
            else:
                fx = cx + cw
        if fw <= 0 or fh <= 0:
            k._set_geom(fx, fy, 0, 0)
            k._hidden = True
            continue
        k._hidden = False
        _place_in_frame(k, fx, fy, fw, fh)


def _grid_sizes(m, kids):
    cols, rows = {}, {}
    for k in kids:
        rw, rh = k._req()
        pl, pr = _parse_pad(k._pk.get('padx'))
        pt, pb = _parse_pad(k._pk.get('pady'))
        ix, iy = 2 * _dist(k._pk.get('ipadx', 0)), 2 * _dist(k._pk.get('ipady', 0))
        c, r = int(k._pk.get('column', 0) or 0), int(k._pk.get('row', 0) or 0)
        cs, rs = int(k._pk.get('columnspan', 1) or 1), int(k._pk.get('rowspan', 1) or 1)
        if cs == 1:
            cols[c] = max(cols.get(c, 0), rw + pl + pr + ix)
        else:
            for j in range(c, c + cs):
                cols.setdefault(j, 0)
        if rs == 1:
            rows[r] = max(rows.get(r, 0), rh + pt + pb + iy)
        else:
            for j in range(r, r + rs):
                rows.setdefault(j, 0)
    for k in kids:                                    # spans: share what is still missing
        rw, rh = k._req()
        pl, pr = _parse_pad(k._pk.get('padx'))
        pt, pb = _parse_pad(k._pk.get('pady'))
        c, r = int(k._pk.get('column', 0) or 0), int(k._pk.get('row', 0) or 0)
        cs, rs = int(k._pk.get('columnspan', 1) or 1), int(k._pk.get('rowspan', 1) or 1)
        if cs > 1:
            have = sum(cols.get(j, 0) for j in range(c, c + cs))
            need = rw + pl + pr - have
            if need > 0:
                ws = [int(m._gcol.get(j, {}).get('weight', 0) or 0) for j in range(c, c + cs)]
                tot = sum(ws)
                for n, j in enumerate(range(c, c + cs)):
                    cols[j] += (need * ws[n] // tot) if tot else (need // cs + (1 if n < need % cs else 0))
        if rs > 1:
            have = sum(rows.get(j, 0) for j in range(r, r + rs))
            need = rh + pt + pb - have
            if need > 0:
                for n, j in enumerate(range(r, r + rs)):
                    rows[j] += need // rs + (1 if n < need % rs else 0)
    for j, o in m._gcol.items():
        if j in cols or o.get('minsize') or o.get('weight'):
            cols[j] = max(cols.get(j, 0), _dist(o.get('minsize', 0)))
    for j, o in m._grow.items():
        if j in rows or o.get('minsize') or o.get('weight'):
            rows[j] = max(rows.get(j, 0), _dist(o.get('minsize', 0)))
    for o, d in ((m._gcol, cols), (m._grow, rows)):        # uniform groups
        groups = {}
        for j, opt in o.items():
            if opt.get('uniform') and j in d:
                groups.setdefault(opt['uniform'], []).append(j)
        for js in groups.values():
            top = max(d[j] for j in js)
            for j in js:
                d[j] = top
    return cols, rows


def _arrange_grid(m, kids, bd):
    cols, rows = _grid_sizes(m, kids)
    if not cols or not rows:
        return
    avail_w, avail_h = m.w - 2 * bd, m.h - 2 * bd
    for d, conf, avail in ((cols, m._gcol, avail_w), (rows, m._grow, avail_h)):
        extra = avail - sum(d.values())
        ws = dict((j, int(conf.get(j, {}).get('weight', 0) or 0)) for j in d)
        tot = sum(ws.values())
        if tot and extra != 0:
            given = 0
            items = [j for j in sorted(d) if ws[j]]
            for n, j in enumerate(items):
                add = extra * ws[j] // tot if n < len(items) - 1 else extra - given
                given += add
                d[j] = max(0, d[j] + add)
    cx, x = {}, m.x + bd
    if not any(int(m._gcol.get(j, {}).get('weight', 0) or 0) for j in cols):        # no weights: the grid sits centred
        x += max(0, (avail_w - sum(cols.values())) // 2) if False else 0
    for j in sorted(cols):
        cx[j] = x
        x += cols[j]
    ry, y = {}, m.y + bd
    for j in sorted(rows):
        ry[j] = y
        y += rows[j]
    for k in kids:
        c, r = int(k._pk.get('column', 0) or 0), int(k._pk.get('row', 0) or 0)
        cs, rs = int(k._pk.get('columnspan', 1) or 1), int(k._pk.get('rowspan', 1) or 1)
        fx, fy = cx.get(c, m.x), ry.get(r, m.y)
        fw = sum(cols.get(j, 0) for j in range(c, c + cs))
        fh = sum(rows.get(j, 0) for j in range(r, r + rs))
        rw, rh = k._req()
        pl, pr = _parse_pad(k._pk.get('padx'))
        pt, pb = _parse_pad(k._pk.get('pady'))
        ix, iy = 2 * _dist(k._pk.get('ipadx', 0)), 2 * _dist(k._pk.get('ipady', 0))
        st = str(k._pk.get('sticky', '') or '').lower().replace(',', '').replace(' ', '')
        w, h = min(rw + ix, fw - pl - pr), min(rh + iy, fh - pt - pb)
        if 'e' in st and 'w' in st:
            w = fw - pl - pr
        if 'n' in st and 's' in st:
            h = fh - pt - pb
        ax = fx + pl + (fw - pl - pr - w) // 2
        if 'w' in st and 'e' not in st:
            ax = fx + pl
        elif 'e' in st and 'w' not in st:
            ax = fx + fw - pr - w
        ay = fy + pt + (fh - pt - pb - h) // 2
        if 'n' in st and 's' not in st:
            ay = fy + pt
        elif 's' in st and 'n' not in st:
            ay = fy + fh - pb - h
        k._hidden = w <= 0 or h <= 0
        k._set_geom(ax, ay, max(0, w), max(0, h))


def _arrange_place(m, k):
    pk = k._pk
    ref = pk.get('in') or pk.get('in_')
    if ref is not None and ref is not m and isinstance(ref, Misc) and ref._alive:
        m = ref                                       # place(in_=sibling): measured from the sibling, drawn as the master's child
    rw, rh = k._req()
    w = _dist(pk.get('width')) if pk.get('width') not in (None, '') else rw
    h = _dist(pk.get('height')) if pk.get('height') not in (None, '') else rh
    if pk.get('relwidth') not in (None, ''):
        w = int(float(pk['relwidth']) * m.w) + _dist(pk.get('width', 0) or 0)
    if pk.get('relheight') not in (None, ''):
        h = int(float(pk['relheight']) * m.h) + _dist(pk.get('height', 0) or 0)
    x = m.x + _dist(pk.get('x', 0) or 0) + int(float(pk.get('relx', 0) or 0) * m.w)
    y = m.y + _dist(pk.get('y', 0) or 0) + int(float(pk.get('rely', 0) or 0) * m.h)
    a = str(pk.get('anchor', 'nw'))
    if a in ('n', 's', 'center'):
        x -= w // 2
    elif 'e' in a:
        x -= w
    if a in ('w', 'e', 'center'):
        y -= h // 2
    elif a.startswith('s'):
        y -= h
    k._hidden = False
    k._set_geom(x, y, w, h)


def _layout(w):
    bd = w._border()
    packs = [k for k in w._packlist() if k._alive and k._mgr == 'pack']
    grids = [k for k in w._kids if k._alive and k._mgr == 'grid']
    if packs:
        _arrange_pack(w, packs, bd)
    if grids:
        _arrange_grid(w, grids, bd)
    for k in w._kids:
        if k._alive and k._mgr == 'place':
            _arrange_place(w, k)
    w._layout_inner()
    for k in w._kids:
        if k._alive and k._mgr is not None and not isinstance(k, Toplevel):
            _layout(k)


class _Geom(object):
    def _set_geom(self, x, y, w, h):
        self.x, self.y, self.w, self.h = int(x), int(y), int(w), int(h)
        self._laid = True
        if self._last_size != (self.w, self.h):
            first = self._last_size is None
            self._last_size = (self.w, self.h)
            hs = self._bind.get(('Configure', '', frozenset()))
            if hs:
                _APP.configure_queue.append((self, hs))

    def _layout_inner(self):
        pass


Misc._set_geom = _Geom._set_geom
Misc._layout_inner = _Geom._layout_inner
_APP.configure_queue = []


_APP.memo = None


def _memo_req(fn):
    def req(self):
        m = _APP.memo
        if m is None:
            return fn(self)
        k = id(self)
        got = m.get(k)
        if got is None:
            got = m[k] = fn(self)
        return got
    req._memo = True
    return req


def _layout_all():
    if not _APP.layout_dirty:
        return
    for _ in range(4):
        _APP.layout_dirty = False
        _APP.memo = {}
        for tl in list(_APP.toplevels):
            if tl._alive:
                tl._layout_top()
        _APP.memo = None
        q, _APP.configure_queue = _APP.configure_queue, []
        for w, hs in q:
            if w._alive:
                _fire(hs, Event(w, width=w.w, height=w.h))
        if not _APP.layout_dirty:
            break
    _APP.dirty = True


# ---------------------------------------------------------------------------------------------- windows
TITLE_H = 24


class Tk(Misc):
    _kind = 'Tk'
    _defaults = {'bg': '#f0f0f0'}

    def __init__(self, screenName=None, baseName=None, className='Tk', useTk=1, **kw):
        if _APP.root is not None and _APP.root._alive:
            _APP.root.destroy()
        self._init(None, kw)
        _APP.root = self
        _APP.toplevels = [self]
        _APP.running = True
        self._title = className
        self._protocol = {}
        self._menu = None
        self._withdrawn = False
        self._geo = None
        _ensure_display()
        self.x, self.y = 0, 0
        self.w, self.h = _APP.size
        self._laid = True

    # wm
    def title(self, t=None):
        if t is None:
            return self._title
        self._title = str(t)
        try:
            pygame.display.set_caption(self._title)
        except Exception:
            pass
    wm_title = title

    def geometry(self, g=None):
        if g is None:
            return '%dx%d+0+0' % _APP.size
        size, _, _ = _split_geo(g)
        if size and not WEB and not _APP.fullscreen:
            _set_mode(size)
        _APP.layout_dirty = True
    wm_geometry = geometry

    def protocol(self, name, func=None):
        self._protocol[name] = func
    wm_protocol = protocol

    def state(self, s=None):
        if s is None:
            return 'withdrawn' if self._withdrawn else 'normal'
        if s == 'zoomed' and not WEB:
            try:
                info = pygame.display.Info()
                if hasattr(pygame.display, 'get_desktop_sizes'):
                    dw, dh = pygame.display.get_desktop_sizes()[0]
                    _set_mode((dw, dh - 70))
            except Exception:
                pass
    wm_state = state

    def attributes(self, *args):
        if len(args) >= 2 and str(args[0]) == '-fullscreen':
            _set_full(bool(args[1]))
        if len(args) == 1 and str(args[0]) == '-fullscreen':
            return 1 if _APP.fullscreen else 0
        return ''
    wm_attributes = attributes

    def configure(self, cnf=None, **kw):
        if cnf:
            kw.update(cnf)
        if 'menu' in kw:
            m = kw.pop('menu')
            self._menu = m if isinstance(m, Menu) else None
            _APP.layout_dirty = _APP.dirty = True
        Misc.configure(self, **kw) if kw else None
    config = configure

    def minsize(self, w=None, h=None):
        pass
    maxsize = resizable = iconphoto = iconbitmap = iconify = deiconify = transient = overrideredirect = iconname = wm_iconphoto = wm_iconbitmap = minsize

    def withdraw(self):
        pass

    def focus_set(self):
        _APP.focus = self

    def _layout_top(self):
        self.x, self.y = 0, 0
        self.w, self.h = _APP.size
        top = 0
        if self._menu is not None:
            top = self._menu._bar_h()
            self._menu._bar_rect = pygame.Rect(0, 0, self.w, top)
        self._content_top = top
        bd = 0
        packs = [k for k in self._packlist() if k._alive and k._mgr == 'pack']
        grids = [k for k in self._kids if k._alive and k._mgr == 'grid']
        saved = (self.y, self.h)
        self.y, self.h = top, self.h - top
        if packs:
            _arrange_pack(self, packs, bd)
        if grids:
            _arrange_grid(self, grids, bd)
        for k in self._kids:
            if k._alive and k._mgr == 'place':
                _arrange_place(self, k)
        self.y, self.h = saved
        for k in self._kids:
            if k._alive and k._mgr is not None and not isinstance(k, Toplevel):
                _layout(k)

    def destroy(self):
        Misc.destroy(self)
        _APP.running = False
        _APP.afters.clear()          # the closed window's timers die with it
        _APP.popup = None
        _APP.hover = []
        _APP.grab = None
        _APP.focus = None

    def winfo_toplevel(self):
        return self

    def report_callback_exception(self, *a):
        import traceback
        traceback.print_exception(*a)

    def step(self):
        step()


def _split_geo(g):
    g = str(g)
    size = pos = None
    s = g
    if '+' in g or '-' in g[1:]:
        i = min([k for k in (g.find('+'), g.find('-', 1)) if k >= 0])
        s, p = g[:i], g[i:]
        nums = []
        cur = ''
        for ch in p:
            if ch in '+-':
                if cur:
                    nums.append(int(cur))
                cur = ch
            else:
                cur += ch
        if cur:
            nums.append(int(cur))
        if len(nums) >= 2:
            pos = (nums[0], nums[1])
    if 'x' in s:
        a, b = s.split('x')[:2]
        try:
            size = (int(a), int(b))
        except ValueError:
            size = None
    return size, pos, g


class Toplevel(Misc):
    _kind = 'Toplevel'
    _defaults = {'bg': '#f0f0f0'}

    def __init__(self, master=None, cnf=None, **kw):
        if cnf:
            kw.update(cnf)
        master = master or _APP.root
        self._init(master, kw)
        self._title = ''
        self._protocol = {}
        self._size = None
        self._pos = None
        self._override = False
        self._withdrawn = False
        self._menu = kw.get('menu')
        self._resizable = True
        _APP.toplevels.append(self)
        n = len(_APP.toplevels)
        self._cascade = (80 + 24 * (n % 8), 60 + 24 * (n % 8))
        _APP.focus = self

    def title(self, t=None):
        if t is None:
            return self._title
        self._title = str(t)
        _APP.dirty = True
    wm_title = title

    def geometry(self, g=None):
        if g is None:
            return '%dx%d+%d+%d' % (self.w, self.h, self.x, self.y)
        size, pos, _ = _split_geo(g)
        if size:
            self._size = size
        if pos:
            self._pos = pos
        _APP.layout_dirty = _APP.dirty = True
    wm_geometry = geometry

    def protocol(self, name, func=None):
        self._protocol[name] = func
    wm_protocol = protocol

    def overrideredirect(self, flag=None):
        if flag is None:
            return self._override
        self._override = bool(flag)
        _APP.layout_dirty = True
    wm_overrideredirect = overrideredirect

    def withdraw(self):
        self._withdrawn = True
        _APP.dirty = True

    def deiconify(self):
        self._withdrawn = False
        self.lift()

    def iconify(self):
        self.withdraw()

    def state(self, s=None):
        if s is None:
            return 'withdrawn' if self._withdrawn else 'normal'
        if s == 'normal':
            self.deiconify()
        elif s in ('withdrawn', 'iconic'):
            self.withdraw()

    def attributes(self, *a):
        return ''
    wm_attributes = attributes

    def resizable(self, w=None, h=None):
        self._resizable = bool(w) or bool(h)

    def transient(self, master=None):
        pass
    minsize = maxsize = iconphoto = iconbitmap = iconname = group = transient

    def winfo_toplevel(self):
        return self

    def _chrome(self):
        return 0 if self._override else TITLE_H

    def _layout_top(self):
        rw, rh = self._req()
        w, h = self._size or (max(rw, 120), max(rh, 40))
        if self._pos is not None:
            x, y = self._pos
        else:
            x, y = max(0, (_APP.size[0] - w) // 2), max(0, (_APP.size[1] - h - self._chrome()) // 3)
            self._pos = (x, y)
        ch = self._chrome()
        x = max(-w + 60, min(x, _APP.size[0] - 60))
        y = max(0, min(y, _APP.size[1] - ch - 20))
        self.frame = pygame.Rect(x, y, w, h + ch)
        self.x, self.y, self.w, self.h = x, y + ch, w, h
        if self._last_size != (w, h):
            self._last_size = (w, h)
            hs = self._bind.get(('Configure', '', frozenset()))
            if hs:
                _APP.configure_queue.append((self, hs))
        self._laid = True
        _layout(self)

    def winfo_rootx(self):
        return self.x

    def winfo_rooty(self):
        return self.y

    def _close(self):
        fn = self._protocol.get('WM_DELETE_WINDOW')
        if fn:
            fn()
        else:
            self.destroy()


class Frame(Misc):
    _kind = 'Frame'
    _defaults = {}

    def __init__(self, master=None, cnf=None, **kw):
        if cnf:
            kw.update(cnf)
        self._init(master or _APP.root, kw)


class LabelFrame(Frame):
    _kind = 'Labelframe'
    _defaults = {'bd': 2, 'relief': 'groove'}

    def _border(self):
        return Misc._border(self) + (line_h(self.opts.get('font')) // 2 + 2 if self.opts.get('text') else 0)

    def _draw(self, surf, clip):
        bg = colour(self.opts.get('bg', self.opts.get('background')))
        if bg is not None:
            surf.fill(bg, pygame.Rect(self.x, self.y, self.w, self.h).clip(clip))
        t = self.opts.get('text')
        lh = line_h(self.opts.get('font')) if t else 0
        r = pygame.Rect(self.x + 1, self.y + lh // 2, self.w - 2, self.h - lh // 2 - 1)
        old = surf.get_clip()
        surf.set_clip(clip)
        pygame.draw.rect(surf, colour(self.opts.get('highlightbackground'), (110, 110, 120)), r, 1)
        if t:
            img = pyfont(self.opts.get('font')).render(str(t), True, colour(self.opts.get('fg', self.opts.get('foreground')), (0, 0, 0)))
            surf.fill(bg or (240, 240, 240), pygame.Rect(self.x + 8, self.y, img.get_width() + 6, lh))
            surf.blit(img, (self.x + 11, self.y))
        surf.set_clip(old)


def _content_draw(w, surf, clip, text, image, compound, fg, font, anchor, justify, wrap, inner):
    """Text and/or an image laid out in a rectangle, the way Label and Button do it."""
    img = image.surf if isinstance(image, PhotoImage) else None
    lines = wrap_lines(font, text, wrap) if text != '' else []
    f = pyfont(font)
    lh = f.get_linesize()
    tw = max([f.size(l)[0] for l in lines] or [0])
    th = lh * len(lines)
    iw, ih = (img.get_width(), img.get_height()) if img is not None else (0, 0)
    gap = 2 if img is not None and lines else 0
    comp = compound if img is not None and lines else ('image' if img is not None else 'text')
    if comp in ('left', 'right'):
        cw, chh = iw + gap + tw, max(ih, th)
    elif comp in ('top', 'bottom'):
        cw, chh = max(iw, tw), ih + gap + th
    elif comp == 'image':
        cw, chh = iw, ih
    elif comp == 'center':
        cw, chh = max(iw, tw), max(ih, th)
    else:
        cw, chh = tw, th
    x = inner.x + (inner.w - cw) // 2
    y = inner.y + (inner.h - chh) // 2
    a = anchor or 'center'
    if 'w' in a:
        x = inner.x
    elif 'e' in a:
        x = inner.right - cw
    if a.startswith('n'):
        y = inner.y
    elif a.startswith('s'):
        y = inner.bottom - chh
    old = surf.get_clip()
    surf.set_clip(clip.clip(inner.inflate(2, 2)))
    if comp == 'left':
        ipos, tpos = (x, y + (chh - ih) // 2), (x + iw + gap, y + (chh - th) // 2)
    elif comp == 'right':
        ipos, tpos = (x + tw + gap, y + (chh - ih) // 2), (x, y + (chh - th) // 2)
    elif comp == 'top':
        ipos, tpos = (x + (cw - iw) // 2, y), (x, y + ih + gap)
    elif comp == 'bottom':
        ipos, tpos = (x + (cw - iw) // 2, y + th + gap), (x, y)
    else:
        ipos, tpos = (x + (cw - iw) // 2, y + (chh - ih) // 2), (x + (cw - tw) // 2 if comp == 'center' else x, y + (chh - th) // 2)
    if img is not None and comp != 'text':
        surf.blit(img, ipos)
    if lines and comp != 'image':
        for i, l in enumerate(lines):
            if not l:
                continue
            ls = render(f, l, fg)
            lx = tpos[0]
            if justify == 'center':
                lx += (tw - ls.get_width()) // 2
            elif justify == 'right':
                lx += tw - ls.get_width()
            surf.blit(ls, (lx, tpos[1] + i * lh))
    surf.set_clip(old)
    return cw, chh


def _content_size(text, image, compound, font, wrap, width_chars, height_lines):
    img = image.surf if isinstance(image, PhotoImage) else None
    lines = wrap_lines(font, text, wrap) if text != '' else []
    f = pyfont(font)
    lh = f.get_linesize()
    tw = max([f.size(l)[0] for l in lines] or [0])
    th = lh * len(lines) if lines else 0
    iw, ih = (img.get_width(), img.get_height()) if img is not None else (0, 0)
    gap = 2 if img is not None and lines else 0
    comp = compound if img is not None and lines else ('image' if img is not None else 'text')
    if comp in ('left', 'right'):
        w, h = iw + gap + tw, max(ih, th)
    elif comp in ('top', 'bottom'):
        w, h = max(iw, tw), ih + gap + th
    elif comp == 'image':
        w, h = iw, ih
    elif comp == 'center':
        w, h = max(iw, tw), max(ih, th)
    else:
        w, h = tw, th
    if width_chars:
        w = int(width_chars) * (f.size('0')[0] if img is None or comp == 'text' else 1)
    if height_lines:
        h = int(height_lines) * (lh if img is None or comp == 'text' else 1)
    return w, max(h, lh if (text == '' and img is None) else h)


class Label(Misc):
    _kind = 'Label'
    _defaults = {'bd': 2, 'padx': 1, 'pady': 1, 'text': '', 'anchor': 'center', 'justify': 'center', 'compound': 'none'}

    def __init__(self, master=None, cnf=None, **kw):
        if cnf:
            kw.update(cnf)
        self._init(master or _APP.root, kw)

    def _text(self):
        tv = self.opts.get('textvariable')
        if tv is not None and hasattr(tv, 'get'):
            return str(tv.get())
        return str(self.opts.get('text', ''))

    def _fg(self):
        if self.opts.get('state') == 'disabled':
            return colour(self.opts.get('disabledforeground'), (140, 140, 140))
        return colour(self.opts.get('fg', self.opts.get('foreground')), (0, 0, 0))

    def _own_req(self):
        b = self._border()
        cw, ch = _content_size(self._text(), self.opts.get('image'), self.opts.get('compound', 'none'), self.opts.get('font'),
                               _dist(self.opts.get('wraplength', 0)), self.opts.get('width', 0), self.opts.get('height', 0))
        return cw + 2 * _dist(self.opts.get('padx', 0)) + 2 * b, ch + 2 * _dist(self.opts.get('pady', 0)) + 2 * b

    def _req(self):
        if self._packlist() or any(k._mgr == 'grid' for k in self._kids):
            return Misc._req(self)
        return self._own_req()

    def _bgc(self):
        return colour(self.opts.get('bg', self.opts.get('background')))

    def _draw(self, surf, clip):
        bg = self._bgc()
        if bg is not None:
            surf.fill(bg, pygame.Rect(self.x, self.y, self.w, self.h).clip(clip))
        self._draw_border(surf, clip)
        b = self._border()
        px, py = _dist(self.opts.get('padx', 0)), _dist(self.opts.get('pady', 0))
        inner = pygame.Rect(self.x + b + px, self.y + b + py, max(0, self.w - 2 * (b + px)), max(0, self.h - 2 * (b + py)))
        _content_draw(self, surf, clip, self._text(), self.opts.get('image'), self.opts.get('compound', 'none'), self._fg(),
                      self.opts.get('font'), self.opts.get('anchor', 'center'), self.opts.get('justify', 'center'),
                      _dist(self.opts.get('wraplength', 0)), inner)


Message = Label


class Button(Label):
    _kind = 'Button'
    _defaults = {'bd': 2, 'padx': 3, 'pady': 1, 'text': '', 'anchor': 'center', 'justify': 'center', 'compound': 'none',
                 'relief': 'raised', 'highlightthickness': 0, 'bg': '#f0f0f0', 'fg': '#000000'}

    def __init__(self, master=None, cnf=None, **kw):
        Label.__init__(self, master, cnf, **kw)
        self._pressed = False

    def _bgc(self):
        if self._pressed and self.opts.get('state') != 'disabled':
            return colour(self.opts.get('activebackground'), None) or colour(self.opts.get('bg', self.opts.get('background')))
        return colour(self.opts.get('bg', self.opts.get('background')))

    def _fg(self):
        if self.opts.get('state') == 'disabled':
            return colour(self.opts.get('disabledforeground'), (140, 140, 140))
        if self._pressed and self.opts.get('activeforeground'):
            return colour(self.opts['activeforeground'])
        return colour(self.opts.get('fg', self.opts.get('foreground')), (0, 0, 0))

    def _event(self, kind, ev):
        if self.opts.get('state') == 'disabled':
            return False
        if kind == 'press':
            self._pressed = True
            _APP.dirty = True
        elif kind == 'release':
            was = self._pressed
            self._pressed = False
            _APP.dirty = True
            if was and pygame.Rect(self.x, self.y, self.w, self.h).collidepoint(ev.x_root, ev.y_root):
                self.invoke()
        elif kind == 'leave' and self._pressed:
            self._pressed = False
        return False

    def invoke(self):
        fn = self.opts.get('command')
        if fn and self.opts.get('state') != 'disabled':
            try:
                r = fn()
            except Exception:
                _report()
                r = None
            _APP.dirty = True
            return r

    def flash(self):
        pass


class Checkbutton(Button):
    _kind = 'Checkbutton'
    _defaults = {'bd': 2, 'padx': 1, 'pady': 1, 'text': '', 'anchor': 'center', 'justify': 'left', 'compound': 'none',
                 'relief': 'flat', 'onvalue': 1, 'offvalue': 0, 'indicatoron': 1}

    def __init__(self, master=None, cnf=None, **kw):
        Button.__init__(self, master, cnf, **kw)
        if self.opts.get('variable') is None:
            self.opts['variable'] = IntVar()

    def _on(self):
        v = self.opts.get('variable')
        try:
            return v.get() == self.opts.get('onvalue', 1) or (isinstance(v, BooleanVar) and v.get() and self.opts.get('onvalue', 1) in (1, True))
        except Exception:
            return False

    def _box(self):
        return 0 if not _true(self.opts.get('indicatoron', 1)) else line_h(self.opts.get('font')) - 4 + 6

    def _own_req(self):
        w, h = Label._own_req(self)
        return w + self._box(), h

    def _bgc(self):
        if not _true(self.opts.get('indicatoron', 1)) and self._on():
            return colour(self.opts.get('selectcolor'), None) or colour(self.opts.get('activebackground'), None) or Label._bgc(self)
        return Label._bgc(self)

    def _draw(self, surf, clip):
        bx = self._box()
        if bx:
            bg = self._bgc()
            if bg is not None:
                surf.fill(bg, pygame.Rect(self.x, self.y, self.w, self.h).clip(clip))
            s = bx - 6
            r = pygame.Rect(self.x + 3, self.y + (self.h - s) // 2, s, s)
            old = surf.get_clip()
            surf.set_clip(clip)
            sel = colour(self.opts.get('selectcolor'), (255, 255, 255))
            surf.fill(sel, r)
            pygame.draw.rect(surf, (90, 90, 90), r, 1)
            if self._on():
                self._mark(surf, r)
            surf.set_clip(old)
            sub = pygame.Rect(self.x + bx, self.y, self.w - bx, self.h)
            b = self._border()
            px, py = _dist(self.opts.get('padx', 0)), _dist(self.opts.get('pady', 0))
            inner = pygame.Rect(sub.x + px, sub.y + b + py, max(0, sub.w - 2 * (b + px)), max(0, sub.h - 2 * (b + py)))
            _content_draw(self, surf, clip, self._text(), self.opts.get('image'), self.opts.get('compound', 'none'), self._fg(),
                          self.opts.get('font'), self.opts.get('anchor', 'w') if self.opts.get('anchor') != 'center' else 'w',
                          self.opts.get('justify', 'left'), _dist(self.opts.get('wraplength', 0)), inner)
        else:
            Label._draw(self, surf, clip)

    def _mark(self, surf, r):
        pygame.draw.lines(surf, (20, 20, 20), False, [(r.x + 2, r.centery), (r.x + r.w // 2 - 1, r.bottom - 3), (r.right - 2, r.y + 2)], 2)

    def invoke(self):
        v = self.opts.get('variable')
        v.set(self.opts.get('offvalue', 0) if self._on() else self.opts.get('onvalue', 1))
        return Button.invoke(self)

    def select(self):
        self.opts['variable'].set(self.opts.get('onvalue', 1))

    def deselect(self):
        self.opts['variable'].set(self.opts.get('offvalue', 0))

    def toggle(self):
        self.invoke()


class Radiobutton(Checkbutton):
    _kind = 'Radiobutton'
    _defaults = dict(Checkbutton._defaults, value='')

    def _on(self):
        v = self.opts.get('variable')
        try:
            return v.get() == self.opts.get('value')
        except Exception:
            return False

    def _mark(self, surf, r):
        pygame.draw.circle(surf, (20, 20, 20), r.center, max(2, r.w // 4))

    def invoke(self):
        self.opts['variable'].set(self.opts.get('value'))
        return Button.invoke(self)


class Entry(Misc):
    _kind = 'Entry'
    _defaults = {'bd': 2, 'relief': 'sunken', 'width': 20, 'bg': '#ffffff', 'fg': '#000000', 'highlightthickness': 1}

    def __init__(self, master=None, cnf=None, **kw):
        if cnf:
            kw.update(cnf)
        self._init(master or _APP.root, kw)
        self._s = ''
        self._cur = 0
        tv = self.opts.get('textvariable')
        if tv is not None:
            self._s = str(tv.get())

    def _val(self):
        tv = self.opts.get('textvariable')
        return str(tv.get()) if tv is not None else self._s

    def _setv(self, s):
        tv = self.opts.get('textvariable')
        if tv is not None:
            tv.set(s)
        self._s = s
        _APP.dirty = True

    def get(self):
        return self._val()

    def insert(self, index, s):
        v = self._val()
        i = self._idx(index)
        self._setv(v[:i] + str(s) + v[i:])
        self._cur = i + len(str(s))

    def delete(self, first, last=None):
        v = self._val()
        a = self._idx(first)
        b = a + 1 if last is None else self._idx(last)
        self._setv(v[:a] + v[b:])
        self._cur = a

    def _idx(self, i):
        if i in ('end', 'END'):
            return len(self._val())
        if i in ('insert', 'INSERT'):
            return self._cur
        try:
            return max(0, min(len(self._val()), int(i)))
        except (TypeError, ValueError):
            return len(self._val())

    def icursor(self, i):
        self._cur = self._idx(i)

    def index(self, i):
        return self._idx(i)

    def select_range(self, a, b):
        pass
    selection_range = select_range

    def select_clear(self):
        pass
    selection_clear = select_clear

    def xview(self, *a):
        pass
    xview_moveto = xview

    def _own_req(self):
        b = self._border()
        f = pyfont(self.opts.get('font'))
        return int(self.opts.get('width', 20) or 20) * f.size('0')[0] + 2 * b + 4, f.get_linesize() + 2 * b + 2

    def _event(self, kind, ev):
        if self.opts.get('state') in ('disabled', 'readonly'):
            return False
        if kind == 'press':
            _APP.focus = self
            self._cur = len(self._val())
        elif kind == 'key':
            v = self._val()
            if ev.keysym == 'BackSpace':
                if self._cur > 0:
                    self._setv(v[:self._cur - 1] + v[self._cur:])
                    self._cur -= 1
            elif ev.keysym == 'Delete':
                self._setv(v[:self._cur] + v[self._cur + 1:])
            elif ev.keysym == 'Left':
                self._cur = max(0, self._cur - 1)
            elif ev.keysym == 'Right':
                self._cur = min(len(v), self._cur + 1)
            elif ev.keysym == 'Home':
                self._cur = 0
            elif ev.keysym == 'End':
                self._cur = len(v)
            elif ev.char and ev.char.isprintable() and not (ev.state & 4):
                self._setv(v[:self._cur] + ev.char + v[self._cur:])
                self._cur += len(ev.char)
            else:
                return False
            _APP.dirty = True
            return False
        return False

    def _draw(self, surf, clip):
        Misc._draw(self, surf, clip)
        b = self._border()
        f = pyfont(self.opts.get('font'))
        v = self._val()
        if self.opts.get('show'):
            v = self.opts['show'][0] * len(v)
        fg = colour(self.opts.get('fg', self.opts.get('foreground')), (0, 0, 0))
        img = render(f, v, fg)
        inner = pygame.Rect(self.x + b + 2, self.y + b, self.w - 2 * b - 4, self.h - 2 * b)
        old = surf.get_clip()
        surf.set_clip(clip.clip(inner))
        cx = f.size(v[:self._cur])[0]
        off = max(0, cx - inner.w + 4)
        surf.blit(img, (inner.x - off, inner.y + (inner.h - f.get_linesize()) // 2))
        if _APP.focus is self and int(time.time() * 2) % 2 == 0:
            c = colour(self.opts.get('insertbackground'), fg)
            pygame.draw.line(surf, c, (inner.x + cx - off, inner.y + 3), (inner.x + cx - off, inner.bottom - 3))
        surf.set_clip(old)


class Spinbox(Entry):
    _kind = 'Spinbox'


class Scrollbar(Misc):
    _kind = 'Scrollbar'
    _defaults = {'orient': 'vertical', 'width': 16, 'bd': 0}

    def __init__(self, master=None, cnf=None, **kw):
        if cnf:
            kw.update(cnf)
        self._init(master or _APP.root, kw)
        self._first, self._last = 0.0, 1.0
        self._drag = None

    def set(self, first, last):
        self._first, self._last = float(first), float(last)
        _APP.dirty = True

    def get(self):
        return self._first, self._last

    def _vert(self):
        return str(self.opts.get('orient', 'vertical')).startswith('v')

    def _own_req(self):
        t = _dist(self.opts.get('width', 16)) or 16
        return (t, 20) if self._vert() else (20, t)

    def _thumb(self):
        if self._vert():
            span = self.h
            a, b = int(self.y + self._first * span), int(self.y + self._last * span)
            return pygame.Rect(self.x + 2, a, self.w - 4, max(12, b - a))
        span = self.w
        a, b = int(self.x + self._first * span), int(self.x + self._last * span)
        return pygame.Rect(a, self.y + 2, max(12, b - a), self.h - 4)

    def _draw(self, surf, clip):
        tr = colour(self.opts.get('troughcolor'), (34, 40, 58))
        surf.fill(tr, pygame.Rect(self.x, self.y, self.w, self.h).clip(clip))
        if self._first <= 0.0 and self._last >= 1.0:
            return
        old = surf.get_clip()
        surf.set_clip(clip)
        pygame.draw.rect(surf, colour(self.opts.get('bg', self.opts.get('background')), None) or (96, 108, 140), self._thumb(), border_radius=3)
        surf.set_clip(old)

    def _event(self, kind, ev):
        cmd = self.opts.get('command')
        if not cmd:
            return False
        pos = ev.y_root if self._vert() else ev.x_root
        start, span = (self.y, self.h) if self._vert() else (self.x, self.w)
        th = self._thumb()
        if kind == 'press':
            tpos = th.y if self._vert() else th.x
            tlen = th.h if self._vert() else th.w
            if tpos <= pos <= tpos + tlen:
                self._drag = (pos, self._first)
            else:
                cmd('scroll', -1 if pos < tpos else 1, 'pages')
        elif kind == 'motion' and self._drag:
            p0, f0 = self._drag
            cmd('moveto', max(0.0, f0 + (pos - p0) / float(max(1, span))))
        elif kind == 'release':
            self._drag = None
        return False


# ---------------------------------------------------------------------------------------------- canvas
STIPPLE = {'gray12': 40, 'gray25': 70, 'gray50': 128, 'gray75': 190, 'grey12': 40, 'grey25': 70, 'grey50': 128, 'grey75': 190}


class _Item(object):
    __slots__ = ('id', 'kind', 'coords', 'opts', 'tags')

    def __init__(self, iid, kind, coords, opts, tags):
        self.id, self.kind, self.coords, self.opts, self.tags = iid, kind, coords, opts, tags


def _flat(args):
    out = []
    for a in args:
        if isinstance(a, (list, tuple)):
            out.extend(_flat(a))
        else:
            out.append(float(a))
    return out


def _tags(t):
    if t is None or t == '':
        return []
    if isinstance(t, str):
        return t.split()
    return [str(x) for x in t]


class Canvas(Misc):
    _kind = 'Canvas'
    _defaults = {'bg': '#ffffff', 'highlightthickness': 2, 'bd': 0, 'width': 378, 'height': 265}

    def __init__(self, master=None, cnf=None, **kw):
        if cnf:
            kw.update(cnf)
        self._init(master or _APP.root, kw)
        self._items = {}
        self._order = []
        self._n = 0
        self._tb = {}            # (tag, seqkey) -> [funcs]
        self._yoff = self._xoff = 0
        self._cur = None         # the item under the mouse
        self._ver = 0
        self._cache = None

    def _own_req(self):
        b = self._border()
        return _dist(self.opts.get('width', 0)) + 2 * b, _dist(self.opts.get('height', 0)) + 2 * b

    def _req(self):
        return self._own_req()

    def _touch(self):
        self._ver += 1
        _APP.dirty = True

    def _new(self, kind, coords, kw):
        self._n += 1
        tags = _tags(kw.pop('tags', kw.pop('tag', None)))
        it = _Item(self._n, kind, _flat(coords), kw, tags)
        self._items[self._n] = it
        self._order.append(self._n)
        if kind == 'window' and kw.get('window') is not None:
            w = kw['window']
            w._mgr = 'canvas'
            w._canvas_item = self._n
            _APP.layout_dirty = True
        self._touch()
        return self._n

    def create_rectangle(self, *a, **kw):
        return self._new('rectangle', a, kw)

    def create_oval(self, *a, **kw):
        return self._new('oval', a, kw)

    def create_line(self, *a, **kw):
        return self._new('line', a, kw)

    def create_polygon(self, *a, **kw):
        return self._new('polygon', a, kw)

    def create_arc(self, *a, **kw):
        return self._new('arc', a, kw)

    def create_text(self, *a, **kw):
        return self._new('text', a, kw)

    def create_image(self, *a, **kw):
        return self._new('image', a, kw)

    def create_bitmap(self, *a, **kw):
        return self._new('image', a, kw)

    def create_window(self, *a, **kw):
        return self._new('window', a, kw)

    def _find(self, tag):
        if tag is None:
            return []
        if isinstance(tag, int) or (isinstance(tag, str) and tag.isdigit()):
            t = int(tag)
            return [t] if t in self._items else []
        if tag == 'all':
            return list(self._order)
        if tag == 'current':
            return [self._cur] if self._cur in self._items else []
        return [i for i in self._order if tag in self._items[i].tags]

    def find_withtag(self, tag):
        return tuple(self._find(tag))

    def find_all(self):
        return tuple(self._order)

    def gettags(self, tag):
        f = self._find(tag)
        return tuple(self._items[f[0]].tags) + (('current',) if f and f[0] == self._cur else ()) if f else ()

    def type(self, tag):
        f = self._find(tag)
        return self._items[f[0]].kind if f else None

    def delete(self, *tags):
        for t in tags:
            for i in self._find(t):
                it = self._items.pop(i, None)
                if i in self._order:
                    self._order.remove(i)
                if it is not None and it.kind == 'window' and it.opts.get('window') is not None:
                    it.opts['window']._mgr = None
        self._touch()

    def coords(self, tag, *new):
        f = self._find(tag)
        if not f:
            return []
        if new:
            self._items[f[0]].coords = _flat(new)
            self._touch()
            if self._items[f[0]].kind == 'window':
                _APP.layout_dirty = True
            return None
        return list(self._items[f[0]].coords)

    def move(self, tag, dx, dy):
        for i in self._find(tag):
            c = self._items[i].coords
            self._items[i].coords = [v + (dx if n % 2 == 0 else dy) for n, v in enumerate(c)]
        self._touch()
        _APP.layout_dirty = True

    def moveto(self, tag, x='', y=''):
        b = self.bbox(tag)
        if b:
            self.move(tag, (float(x) - b[0]) if x != '' else 0, (float(y) - b[1]) if y != '' else 0)

    def scale(self, tag, ox, oy, sx, sy):
        for i in self._find(tag):
            c = self._items[i].coords
            self._items[i].coords = [(ox + (v - ox) * sx) if n % 2 == 0 else (oy + (v - oy) * sy) for n, v in enumerate(c)]
        self._touch()

    def itemconfigure(self, tag, cnf=None, **kw):
        if cnf:
            kw.update(cnf)
        for i in self._find(tag):
            it = self._items[i]
            if 'tags' in kw:
                it.tags = _tags(kw.pop('tags'))
            it.opts.update(kw)
        self._touch()
    itemconfig = itemconfigure

    def itemcget(self, tag, opt):
        f = self._find(tag)
        if not f:
            return ''
        if opt == 'tags':
            return ' '.join(self._items[f[0]].tags)
        return self._items[f[0]].opts.get(opt, '')

    def addtag_withtag(self, new, tag):
        for i in self._find(tag):
            if new not in self._items[i].tags:
                self._items[i].tags.append(new)

    def addtag_all(self, new):
        self.addtag_withtag(new, 'all')

    def dtag(self, tag, rm=None):
        rm = rm or tag
        for i in self._find(tag):
            if rm in self._items[i].tags:
                self._items[i].tags.remove(rm)

    def tag_raise(self, tag, above=None):
        f = self._find(tag)
        for i in f:
            self._order.remove(i)
        if above is not None and self._find(above):
            k = max(self._order.index(j) for j in self._find(above) if j in self._order) + 1
            self._order[k:k] = f
        else:
            self._order.extend(f)
        self._touch()
    lift_item = tag_raise

    def tag_lower(self, tag, below=None):
        f = self._find(tag)
        for i in f:
            self._order.remove(i)
        if below is not None and self._find(below):
            k = min(self._order.index(j) for j in self._find(below) if j in self._order)
            self._order[k:k] = f
        else:
            self._order[0:0] = f
        self._touch()

    def lift(self, *a):
        if a:
            return self.tag_raise(*a)
        return Misc.lift(self)
    tkraise = lift

    def lower(self, *a):
        if a:
            return self.tag_lower(*a)
        return Misc.lower(self)

    def tag_bind(self, tag, seq=None, func=None, add=None):
        key = (str(tag), norm_seq(seq))
        if add:
            self._tb.setdefault(key, []).append(func)
        else:
            self._tb[key] = [func]

    def tag_unbind(self, tag, seq, funcid=None):
        self._tb.pop((str(tag), norm_seq(seq)), None)

    def canvasx(self, x, gridspacing=None):
        return float(x) + self._xoff

    def canvasy(self, y, gridspacing=None):
        return float(y) + self._yoff

    # ---- scrolling
    def _region(self):
        sr = self.opts.get('scrollregion')
        if not sr:
            return None
        if isinstance(sr, str):
            sr = sr.split()
        return [float(v) for v in sr]

    def _sync(self):
        r = self._region()
        for opt, off, size, i in (('yscrollcommand', self._yoff, self.h, 1), ('xscrollcommand', self._xoff, self.w, 0)):
            fn = self.opts.get(opt)
            if fn and r:
                lo, hi = r[i], r[i + 2]
                span = max(1.0, hi - lo)
                fn(str(max(0.0, (off - lo) / span)), str(min(1.0, (off + size - lo) / span)))

    def _scroll(self, axis, first):
        r = self._region()
        if not r:
            return
        lo, hi = (r[1], r[3]) if axis == 'y' else (r[0], r[2])
        size = self.h if axis == 'y' else self.w
        span = hi - lo
        val = lo + first * span
        val = max(lo, min(val, hi - size)) if span > size else lo
        if axis == 'y':
            self._yoff = val
        else:
            self._xoff = val
        self._sync()
        self._touch()
        _APP.layout_dirty = True

    def yview(self, *a):
        if not a:
            r = self._region()
            if not r:
                return (0.0, 1.0)
            span = max(1.0, r[3] - r[1])
            return ((self._yoff - r[1]) / span, (self._yoff + self.h - r[1]) / span)
        self._view('y', a)

    def xview(self, *a):
        if not a:
            return (0.0, 1.0)
        self._view('x', a)

    def _view(self, axis, a):
        r = self._region()
        if not r:
            return
        lo, hi = (r[1], r[3]) if axis == 'y' else (r[0], r[2])
        span = max(1.0, hi - lo)
        cur = ((self._yoff if axis == 'y' else self._xoff) - lo) / span
        size = (self.h if axis == 'y' else self.w) / span
        if a[0] == 'moveto':
            self._scroll(axis, float(a[1]))
        elif a[0] == 'scroll':
            n = int(float(a[1]))
            unit = size if str(a[2]).startswith('p') else max(0.02, 20.0 / span)
            self._scroll(axis, cur + n * unit)

    def yview_moveto(self, f):
        self._view('y', ('moveto', f))

    def xview_moveto(self, f):
        self._view('x', ('moveto', f))

    def yview_scroll(self, n, what):
        self._view('y', ('scroll', n, what))

    def xview_scroll(self, n, what):
        self._view('x', ('scroll', n, what))

    # ---- geometry of items
    def _text_lines(self, it):
        o = it.opts
        txt = str(o.get('text', ''))
        return wrap_lines(o.get('font'), txt, _dist(o.get('width', 0)) if o.get('width') else None)

    def _text_box(self, it):
        o = it.opts
        lines = self._text_lines(it)
        f = pyfont(o.get('font'))
        lh = f.get_linesize()
        w = max([f.size(l)[0] for l in lines] or [0])
        h = lh * max(1, len(lines))
        x, y = it.coords[0], it.coords[1]
        return _anchored(x, y, w, h, o.get('anchor', 'center')), lines, f, lh, w

    def _bbox_item(self, it):
        c = it.coords
        if it.kind == 'text':
            (x, y), _, _, _, w = self._text_box(it)
            lines = self._text_lines(it)
            return [x, y, x + w, y + pyfont(it.opts.get('font')).get_linesize() * max(1, len(lines))]
        if it.kind == 'image':
            img = it.opts.get('image')
            if not isinstance(img, PhotoImage):
                return [c[0], c[1], c[0], c[1]]
            w, h = img.width(), img.height()
            x, y = _anchored(c[0], c[1], w, h, it.opts.get('anchor', 'center'))
            return [x, y, x + w, y + h]
        if it.kind == 'window':
            win = it.opts.get('window')
            w = _dist(it.opts.get('width', 0)) or (win._req()[0] if win else 0)
            h = _dist(it.opts.get('height', 0)) or (win._req()[1] if win else 0)
            x, y = _anchored(c[0], c[1], w, h, it.opts.get('anchor', 'center'))
            return [x, y, x + w, y + h]
        if len(c) < 2:
            return None
        xs, ys = c[0::2], c[1::2]
        lw = float(it.opts.get('width', 1) or 1)
        pad = lw / 2.0 + 1
        return [min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad]

    def bbox(self, *tags):
        boxes = []
        for t in tags or ('all',):
            for i in self._find(t):
                it = self._items[i]
                if it.opts.get('state') == 'hidden':
                    continue
                b = self._bbox_item(it)
                if b:
                    boxes.append(b)
        if not boxes:
            return None
        return (int(min(b[0] for b in boxes)), int(min(b[1] for b in boxes)), int(math.ceil(max(b[2] for b in boxes))), int(math.ceil(max(b[3] for b in boxes))))

    def _hit_item(self, x, y):
        """The topmost item under canvas point (x, y)."""
        for i in reversed(self._order):
            it = self._items[i]
            if it.opts.get('state') in ('hidden', 'disabled') or it.kind == 'window':
                continue
            b = self._bbox_item(it)
            if not b:
                continue
            if it.kind in ('rectangle', 'oval', 'polygon', 'arc') and not it.opts.get('fill') and it.kind != 'polygon':
                lw = float(it.opts.get('width', 1) or 1) + 3
                if not (b[0] <= x <= b[2] and b[1] <= y <= b[3]):
                    continue
                if b[0] + lw < x < b[2] - lw and b[1] + lw < y < b[3] - lw:
                    continue
                return i
            if b[0] <= x <= b[2] and b[1] <= y <= b[3]:
                return i
        return None

    def find_closest(self, x, y, halo=None, start=None):
        i = self._hit_item(x, y)
        if i is None and self._order:
            best, bd = None, None
            for j in self._order:
                b = self._bbox_item(self._items[j])
                if not b:
                    continue
                cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
                d = (cx - x) ** 2 + (cy - y) ** 2
                if bd is None or d < bd:
                    best, bd = j, d
            i = best
        return (i,) if i else ()

    def find_overlapping(self, x1, y1, x2, y2):
        out = []
        for i in self._order:
            b = self._bbox_item(self._items[i])
            if b and not (b[2] < x1 or b[0] > x2 or b[3] < y1 or b[1] > y2):
                out.append(i)
        return tuple(out)

    def find_enclosed(self, x1, y1, x2, y2):
        out = []
        for i in self._order:
            b = self._bbox_item(self._items[i])
            if b and b[0] >= x1 and b[2] <= x2 and b[1] >= y1 and b[3] <= y2:
                out.append(i)
        return tuple(out)

    def postscript(self, **kw):
        return ''

    # ---- layout of embedded windows
    def _layout_inner(self):
        b = self._border()
        for i in self._order:
            it = self._items[i]
            if it.kind != 'window':
                continue
            win = it.opts.get('window')
            if win is None or not win._alive:
                continue
            bx = self._bbox_item(it)
            win._set_geom(self.x + b + bx[0] - self._xoff, self.y + b + bx[1] - self._yoff, bx[2] - bx[0], bx[3] - bx[1])
            win._hidden = it.opts.get('state') == 'hidden'

    def _visible_kids(self):
        return [k for k in self._kids if k._alive and k._mgr is not None and not isinstance(k, Toplevel) and k._mgr != 'canvas'] + \
            [self._items[i].opts['window'] for i in self._order if self._items[i].kind == 'window' and self._items[i].opts.get('window') is not None
             and self._items[i].opts['window']._alive and self._items[i].opts.get('state') != 'hidden']

    # ---- drawing
    def _draw(self, surf, clip):
        Misc._draw(self, surf, clip)
        b = self._border()
        inner = pygame.Rect(self.x + b, self.y + b, max(0, self.w - 2 * b), max(0, self.h - 2 * b))
        vis = inner.clip(clip)
        if vis.w <= 0 or vis.h <= 0:
            return
        key = (self._ver, inner.size, self._xoff, self._yoff, _image_versions(self))
        if self._cache is None or self._cache[0] != key:
            layer = pygame.Surface(inner.size, pygame.SRCALPHA)
            layer.fill((0, 0, 0, 0))
            ox, oy = -self._xoff, -self._yoff
            for i in self._order:
                it = self._items.get(i)
                if it is None or it.opts.get('state') == 'hidden':
                    continue
                try:
                    _draw_item(self, layer, it, ox, oy)
                except Exception as e:
                    if os.environ.get('PGTK_DEBUG'):
                        print('pgtk canvas item', it.kind, e)
            self._cache = (key, layer)
        old = surf.get_clip()
        surf.set_clip(vis)
        surf.blit(self._cache[1], inner.topleft)
        surf.set_clip(old)

    # ---- events: item bindings
    def _item_event(self, kind, ev):
        b = self._border()
        cx, cy = ev.x - b + self._xoff, ev.y - b + self._yoff
        ev.x, ev.y = ev.x - b, ev.y - b
        hit = self._hit_item(cx, cy) if kind != 'leave' else None
        out = None
        if hit != self._cur:
            if self._cur in self._items:
                for t in [str(self._cur)] + list(self._items[self._cur].tags):
                    if _fire(self._tb.get((t, ('Leave', '', frozenset()))), ev) == 'break':
                        out = 'break'
            self._cur = hit
            if hit is not None:
                for t in [str(hit)] + list(self._items[hit].tags):
                    if _fire(self._tb.get((t, ('Enter', '', frozenset()))), ev) == 'break':
                        out = 'break'
        if hit is None:
            return out
        seq = {'press': ('Button', str(ev.num), frozenset()), 'release': ('ButtonRelease', str(ev.num), frozenset()), 'motion': ('Motion', '', frozenset()),
               'drag': ('B1-Motion', '', frozenset()), 'wheel': ('MouseWheel', '', frozenset())}.get(kind)
        if seq is None:
            return out
        tags = [str(hit)] + list(self._items[hit].tags) + ['all']
        for t in tags:
            hs = self._tb.get((t, seq))
            if not hs and seq[0] == 'Button':
                hs = self._tb.get((t, ('Button', '', frozenset())))
            if hs and _fire(hs, ev) == 'break':
                out = 'break'
        return out


def _image_versions(cv):
    v = 0
    for it in cv._items.values():
        if it.kind == 'image':
            img = it.opts.get('image')
            if isinstance(img, PhotoImage):
                v += img.version * 7 + id(img.surf) % 997
    return v


def _anchored(x, y, w, h, anchor):
    a = str(anchor or 'center')
    if a == 'center':
        return x - w / 2.0, y - h / 2.0
    ax = x - w / 2.0
    if 'w' in a:
        ax = x
    elif 'e' in a:
        ax = x - w
    ay = y - h / 2.0
    if a.startswith('n'):
        ay = y
    elif a.startswith('s'):
        ay = y - h
    return ax, ay


def _rgba(c, stipple=None):
    rgb = colour(c)
    if rgb is None:
        return None
    a = STIPPLE.get(str(stipple), 255) if stipple else 255
    return rgb + (a,)


def _draw_item(cv, layer, it, ox, oy):
    o = it.opts
    c = it.coords
    k = it.kind
    stip = o.get('stipple')
    if k == 'rectangle':
        if len(c) < 4:
            return
        x1, y1, x2, y2 = min(c[0], c[2]) + ox, min(c[1], c[3]) + oy, max(c[0], c[2]) + ox, max(c[1], c[3]) + oy
        r = pygame.Rect(int(round(x1)), int(round(y1)), max(1, int(round(x2 - x1))), max(1, int(round(y2 - y1))))
        fill = _rgba(o.get('fill'), stip)
        if fill is not None:
            if fill[3] < 255:
                s = pygame.Surface(r.size, pygame.SRCALPHA)
                s.fill(fill)
                layer.blit(s, r.topleft)
            else:
                layer.fill(fill, r)
        out = _rgba(o.get('outline', 'black'))
        lw = int(round(float(o.get('width', 1) or 0)))
        if out is not None and lw > 0:
            rr = pygame.Rect(r.x - lw // 2, r.y - lw // 2, r.w + lw, r.h + lw) if lw > 1 else pygame.Rect(r.x, r.y, r.w + 1, r.h + 1)
            pygame.draw.rect(layer, out, rr, lw)
    elif k == 'oval':
        if len(c) < 4:
            return
        x1, y1, x2, y2 = min(c[0], c[2]) + ox, min(c[1], c[3]) + oy, max(c[0], c[2]) + ox, max(c[1], c[3]) + oy
        r = pygame.Rect(int(round(x1)), int(round(y1)), max(1, int(round(x2 - x1))), max(1, int(round(y2 - y1))))
        fill = _rgba(o.get('fill'), stip)
        if fill is not None:
            if fill[3] < 255:
                s = pygame.Surface((r.w + 1, r.h + 1), pygame.SRCALPHA)
                pygame.draw.ellipse(s, fill, pygame.Rect(0, 0, r.w, r.h))
                layer.blit(s, r.topleft)
            else:
                pygame.draw.ellipse(layer, fill, r)
        out = _rgba(o.get('outline', 'black'))
        lw = int(round(float(o.get('width', 1) or 0)))
        if out is not None and lw > 0:
            pygame.draw.ellipse(layer, out, r, max(1, lw))
    elif k == 'line':
        pts = [(c[i] + ox, c[i + 1] + oy) for i in range(0, len(c) - 1, 2)]
        if len(pts) < 2:
            return
        if _true(o.get('smooth')) and len(pts) > 2:
            pts = _smooth(pts)
        col = _rgba(o.get('fill', 'black'), stip)
        if col is None:
            return
        lw = max(1, int(round(float(o.get('width', 1) or 1))))
        dash = o.get('dash')
        if dash:
            _dashed(layer, col, pts, lw, dash)
        else:
            if lw == 1:
                pygame.draw.aalines(layer, col, False, pts) if False else pygame.draw.lines(layer, col, False, pts, 1)
            else:
                pygame.draw.lines(layer, col, False, pts, lw)
                if str(o.get('capstyle', 'butt')) == 'round' or lw >= 3:
                    for p in pts:
                        pygame.draw.circle(layer, col, (int(p[0]), int(p[1])), lw // 2)
        arrow = str(o.get('arrow', 'none'))
        if arrow in ('last', 'both'):
            _arrowhead(layer, col, pts[-2], pts[-1], lw)
        if arrow in ('first', 'both'):
            _arrowhead(layer, col, pts[1], pts[0], lw)
    elif k == 'polygon':
        pts = [(c[i] + ox, c[i + 1] + oy) for i in range(0, len(c) - 1, 2)]
        if len(pts) < 2:
            return
        if _true(o.get('smooth')) and len(pts) > 2:
            pts = _smooth(pts + [pts[0]], closed=True)
        fill = _rgba(o.get('fill', 'black'), stip)
        if fill is not None and len(pts) >= 3:
            if fill[3] < 255:
                xs, ys = [p[0] for p in pts], [p[1] for p in pts]
                x0, y0 = int(min(xs)), int(min(ys))
                s = pygame.Surface((int(max(xs)) - x0 + 2, int(max(ys)) - y0 + 2), pygame.SRCALPHA)
                pygame.draw.polygon(s, fill, [(p[0] - x0, p[1] - y0) for p in pts])
                layer.blit(s, (x0, y0))
            else:
                pygame.draw.polygon(layer, fill, pts)
        out = _rgba(o.get('outline'))
        lw = int(round(float(o.get('width', 1) or 0)))
        if out is not None and lw > 0 and len(pts) >= 2:
            pygame.draw.polygon(layer, out, pts, max(1, lw))
    elif k == 'arc':
        if len(c) < 4:
            return
        x1, y1, x2, y2 = min(c[0], c[2]) + ox, min(c[1], c[3]) + oy, max(c[0], c[2]) + ox, max(c[1], c[3]) + oy
        r = pygame.Rect(int(x1), int(y1), max(1, int(x2 - x1)), max(1, int(y2 - y1)))
        start = math.radians(float(o.get('start', 0)))
        ext = math.radians(float(o.get('extent', 90)))
        style = str(o.get('style', 'pieslice'))
        a0, a1 = (start, start + ext) if ext >= 0 else (start + ext, start)
        cxy = r.center
        rx, ry = r.w / 2.0, r.h / 2.0
        n = max(6, int(abs(ext) * max(rx, ry) / 4))
        arcpts = [(cxy[0] + rx * math.cos(a0 + (a1 - a0) * t / n), cxy[1] - ry * math.sin(a0 + (a1 - a0) * t / n)) for t in range(n + 1)]
        fill = _rgba(o.get('fill'), stip)
        if style == 'pieslice' and fill is not None:
            pygame.draw.polygon(layer, fill, [cxy] + arcpts)
        elif style == 'chord' and fill is not None:
            pygame.draw.polygon(layer, fill, arcpts)
        out = _rgba(o.get('outline', 'black'))
        lw = max(1, int(round(float(o.get('width', 1) or 1))))
        if out is not None:
            pts = arcpts if style == 'arc' else ([cxy] + arcpts + [cxy] if style == 'pieslice' else arcpts + [arcpts[0]])
            pygame.draw.lines(layer, out, False, pts, lw)
    elif k == 'text':
        txt = str(o.get('text', ''))
        if not txt:
            return
        col = colour(o.get('fill', 'black'))
        if col is None:
            return
        (x, y), lines, f, lh, w = cv._text_box(it)
        just = str(o.get('justify', 'left'))
        alpha = STIPPLE.get(str(stip), 255) if stip else 255
        for n, line in enumerate(lines):
            if not line:
                continue
            img = f.render(line, True, col)
            if alpha < 255:
                img.set_alpha(alpha)
            lx = x
            if just == 'center':
                lx = x + (w - img.get_width()) / 2.0
            elif just == 'right':
                lx = x + w - img.get_width()
            angle = float(o.get('angle', 0) or 0)
            if angle:
                img = pygame.transform.rotate(img, angle)
            layer.blit(img, (int(round(lx + ox)), int(round(y + oy + n * lh))))
    elif k == 'image':
        img = o.get('image')
        if not isinstance(img, PhotoImage):
            return
        w, h = img.width(), img.height()
        x, y = _anchored(c[0], c[1], w, h, o.get('anchor', 'center'))
        layer.blit(img.surf, (int(round(x + ox)), int(round(y + oy))))


def _smooth(pts, closed=False, steps=8):
    """Tk's smooth=True: a quadratic B-spline through the points' midpoints."""
    if len(pts) < 3:
        return pts
    out = [pts[0]] if not closed else []
    seq = pts
    for i in range(1, len(seq) - 1):
        p0 = ((seq[i - 1][0] + seq[i][0]) / 2.0, (seq[i - 1][1] + seq[i][1]) / 2.0) if (i > 1 or closed) else seq[0]
        p1 = seq[i]
        p2 = ((seq[i][0] + seq[i + 1][0]) / 2.0, (seq[i][1] + seq[i + 1][1]) / 2.0) if (i < len(seq) - 2 or closed) else seq[-1]
        for s in range(1, steps + 1):
            t = s / float(steps)
            x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
            y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
            out.append((x, y))
    return out


def _dashed(layer, col, pts, lw, dash):
    if isinstance(dash, str):
        pat = [len(dash) * 2 or 4, 4]
    else:
        pat = [max(1, int(d)) for d in (dash if isinstance(dash, (tuple, list)) else [dash])]
        if len(pat) == 1:
            pat = pat * 2
    on, idx, left = True, 0, pat[0]
    for a, b in zip(pts, pts[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy)
        pos = 0.0
        while pos < L:
            step = min(left, L - pos)
            if on:
                p = (a[0] + dx * pos / L, a[1] + dy * pos / L)
                q = (a[0] + dx * (pos + step) / L, a[1] + dy * (pos + step) / L)
                pygame.draw.line(layer, col, p, q, lw)
            pos += step
            left -= step
            if left <= 0:
                idx = (idx + 1) % len(pat)
                left = pat[idx]
                on = not on


def _arrowhead(layer, col, a, b, lw):
    ang = math.atan2(b[1] - a[1], b[0] - a[0])
    L = 8 + lw * 2
    p1 = (b[0] - L * math.cos(ang - 0.4), b[1] - L * math.sin(ang - 0.4))
    p2 = (b[0] - L * math.cos(ang + 0.4), b[1] - L * math.sin(ang + 0.4))
    pygame.draw.polygon(layer, col, [b, p1, p2])


# ---------------------------------------------------------------------------------------------- text
import re as _re
_MOD = _re.compile(r'\s*([+-])\s*(\d+)\s*(c|chars?|l|lines?|display\s*chars?|display\s*lines?|i|indices)\b|\s*(linestart|lineend|wordstart|wordend|display\s+linestart|display\s+lineend)')


class _TLine(object):
    __slots__ = ('ch', 'tg', 'lay', 'ver')

    def __init__(self):
        self.ch, self.tg, self.lay, self.ver = [], [], None, 0


class _Img(object):
    __slots__ = ('image', 'padx', 'pady', 'align', 'name')

    def __init__(self, image, padx=0, pady=0, align='center', name=''):
        self.image, self.padx, self.pady, self.align, self.name = image, _dist(padx), _dist(pady), align, name


class _Win(object):
    __slots__ = ('window', 'padx', 'pady', 'align')

    def __init__(self, window, padx=0, pady=0, align='center'):
        self.window, self.padx, self.pady, self.align = window, _dist(padx), _dist(pady), align


class Text(Misc):
    _kind = 'Text'
    _defaults = {'bg': '#ffffff', 'fg': '#000000', 'bd': 1, 'highlightthickness': 1, 'padx': 1, 'pady': 1, 'width': 80, 'height': 24,
                 'wrap': 'char', 'font': 'TkFixedFont', 'spacing1': 0, 'spacing2': 0, 'spacing3': 0, 'state': 'normal'}

    def __init__(self, master=None, cnf=None, **kw):
        if cnf:
            kw.update(cnf)
        self._init(master or _APP.root, kw)
        self._lines = [_TLine()]
        self._wins = []
        self._tagopt = {}
        self._tagorder = []
        self._tb = {}
        self._marks = {'insert': (0, 0), 'current': (0, 0)}
        self._top = 0
        self._tagver = 0
        self._heights = None
        self._hover_tags = ()
        self._sent = None
        self._style_cache = {}

    def _changed(self, kw):
        if set(kw) & {'font', 'fg', 'foreground', 'padx', 'wrap', 'spacing1', 'spacing2', 'spacing3', 'width'}:
            self._tagver += 1
            self._style_cache = {}
            self._heights = None

    def _own_req(self):
        b = self._border()
        f = pyfont(self.opts.get('font'))
        return (int(self.opts.get('width', 80) or 80) * f.size('0')[0] + 2 * (b + _dist(self.opts.get('padx', 0))),
                int(self.opts.get('height', 24) or 24) * f.get_linesize() + 2 * (b + _dist(self.opts.get('pady', 0))))

    def _req(self):
        return self._own_req()

    # ---- indices
    def _end(self):
        return (len(self._lines) - 1, len(self._lines[-1].ch))

    def _pos(self, index, clamp=True):
        """An index -> (line0, col), and whether it was past the end ('end')."""
        s = str(index).strip()
        m = _re.match(r'^(\d+)\.(\d+|end)', s)
        past = False
        if m:
            li = int(m.group(1)) - 1
            if li >= len(self._lines):
                li, col, past = len(self._lines) - 1, len(self._lines[-1].ch), True
            elif li < 0:
                li, col = 0, 0
            else:
                col = len(self._lines[li].ch) if m.group(2) == 'end' else min(int(m.group(2)), len(self._lines[li].ch))
            rest = s[m.end():]
        elif s.startswith('end'):
            li, col = self._end()
            past = True
            rest = s[3:]
        elif s.startswith('@'):
            m2 = _re.match(r'^@(-?\d+),(-?\d+)', s)
            li, col = self._at(int(m2.group(1)), int(m2.group(2)))
            rest = s[m2.end():]
        else:
            m3 = _re.match(r'^([A-Za-z_][\w]*)(\.first|\.last)?', s)
            if not m3:
                raise TclError('bad text index "%s"' % s)
            name, which = m3.group(1), m3.group(2)
            rest = s[m3.end():]
            if which:
                rng = self._ranges(name)
                if not rng:
                    raise TclError('text doesn\'t contain any characters tagged with "%s"' % name)
                li, col = rng[0][0] if which == '.first' else rng[-1][1]
            elif name in self._marks:
                li, col = self._marks[name]
                li = min(li, len(self._lines) - 1)
                col = min(col, len(self._lines[li].ch))
            else:
                raise TclError('bad text index "%s"' % s)
        while rest.strip():
            mm = _MOD.match(rest)
            if not mm:
                break
            rest = rest[mm.end():]
            if mm.group(4):
                word = mm.group(4).split()[-1]
                ln = self._lines[li].ch
                if word == 'linestart':
                    col = 0
                elif word == 'lineend':
                    col = len(ln)
                elif word == 'wordstart':
                    while col > 0 and isinstance(ln[col - 1], str) and (ln[col - 1].isalnum() or ln[col - 1] == '_'):
                        col -= 1
                elif word == 'wordend':
                    while col < len(ln) and isinstance(ln[col], str) and (ln[col].isalnum() or ln[col] == '_'):
                        col += 1
                past = False
                continue
            n = int(mm.group(2)) * (1 if mm.group(1) == '+' else -1)
            unit = mm.group(3).replace(' ', '')
            if unit.startswith('l') or unit.startswith('displayl'):
                li = max(0, min(len(self._lines) - 1, li + n))
                col = min(col, len(self._lines[li].ch))
                past = False
            else:
                if past and n < 0:
                    n += 1                       # 'end-1c' is the end of the last line
                    past = False
                li, col, past = self._step(li, col, n, past)
        return li, col, past

    def _step(self, li, col, n, past=False):
        while n > 0:
            if col < len(self._lines[li].ch):
                k = min(n, len(self._lines[li].ch) - col)
                col += k
                n -= k
            elif li < len(self._lines) - 1:
                li, col = li + 1, 0
                n -= 1
            else:
                return li, col, True
        while n < 0:
            if col > 0:
                k = min(-n, col)
                col -= k
                n += k
            elif li > 0:
                li -= 1
                col = len(self._lines[li].ch)
                n += 1
            else:
                break
        return li, col, past

    def _p(self, index):
        li, col, past = self._pos(index)
        return li, col

    def index(self, index):
        li, col, past = self._pos(index)
        if past:
            return '%d.0' % (len(self._lines) + 1)
        return '%d.%d' % (li + 1, col)

    def compare(self, a, op, b):
        pa, pb = self._pos(a), self._pos(b)
        ka, kb = (pa[2], pa[0], pa[1]), (pb[2], pb[0], pb[1])
        return {'<': ka < kb, '<=': ka <= kb, '==': ka == kb, '>=': ka >= kb, '>': ka > kb, '!=': ka != kb}[op]

    # ---- content
    def _touch(self, li=None):
        if li is not None and 0 <= li < len(self._lines):
            self._lines[li].ver += 1
            self._lines[li].lay = None
        self._heights = None
        _APP.dirty = _APP.layout_dirty = True

    def insert(self, index, chars, *args):
        if self.opts.get('state') == 'disabled':
            return
        li, col = self._p(index)
        pieces = [(chars, args[0] if args else None)]
        rest = args[1:]
        while len(rest) >= 1:
            pieces.append((rest[0], rest[1] if len(rest) > 1 else None))
            rest = rest[2:]
        for text, tags in pieces:
            if text is None or text == '':
                continue
            tg = tuple(_tags(tags))
            for t in tg:
                self._tagdef(t)
            li, col = self._insert_cells(li, col, list(str(text)), tg)
        self._marks['insert'] = (li, col)

    def _insert_cells(self, li, col, cells, tg):
        line = self._lines[li]
        tail_ch, tail_tg = line.ch[col:], line.tg[col:]
        del line.ch[col:]
        del line.tg[col:]
        self._touch(li)
        for c in cells:
            if isinstance(c, str) and c == '\n':
                new = _TLine()
                self._lines.insert(li + 1, new)
                li += 1
                line = new
                col = 0
                continue
            line.ch.append(c)
            line.tg.append(tg)
            col += 1
        line.ch.extend(tail_ch)
        line.tg.extend(tail_tg)
        self._touch(li)
        return li, col

    def delete(self, index1, index2=None):
        if self.opts.get('state') == 'disabled':
            return
        a = self._pos(index1)
        if index2 is None:
            b = self._step(a[0], a[1], 1)
        else:
            b = self._pos(index2)
        (l1, c1), (l2, c2) = (a[0], a[1]), (b[0], b[1])
        if (l2, c2) < (l1, c1):
            return
        if index2 is not None and b[2] and l2 == len(self._lines) - 1:
            c2 = len(self._lines[l2].ch)
        first = self._lines[l1]
        last = self._lines[l2]
        if self._wins:
            for i in range(l1, l2 + 1):
                for c in self._lines[i].ch[(c1 if i == l1 else 0):(c2 if i == l2 else len(self._lines[i].ch))]:
                    if isinstance(c, _Win):
                        if c.window is not None:
                            c.window._mgr = None
                        if c in self._wins:
                            self._wins.remove(c)
        first.ch[c1:] = last.ch[c2:] if l2 != l1 else first.ch[c2:]
        first.tg[c1:] = last.tg[c2:] if l2 != l1 else first.tg[c2:]
        if l2 > l1:
            del self._lines[l1 + 1:l2 + 1]
        self._touch(l1)
        if not self._lines:
            self._lines = [_TLine()]

    def get(self, index1, index2=None):
        a = self._pos(index1)
        b = self._step(a[0], a[1], 1) if index2 is None else self._pos(index2)
        out = []
        l1, c1, l2, c2 = a[0], a[1], b[0], b[1]
        for i in range(l1, l2 + 1):
            row = self._lines[i].ch[(c1 if i == l1 else 0):(c2 if i == l2 else len(self._lines[i].ch))]
            out.append(''.join(c for c in row if isinstance(c, str)))
        s = '\n'.join(out)
        if b[2] and index2 is not None and not a[2]:
            s += '\n'
        return s

    def image_create(self, index, cnf=None, **kw):
        if cnf:
            kw.update(cnf)
        if self.opts.get('state') == 'disabled':
            return ''
        li, col = self._p(index)
        PhotoImage._n += 1
        name = kw.get('name') or 'image%d' % PhotoImage._n
        self._insert_cells(li, col, [_Img(kw.get('image'), kw.get('padx', 0), kw.get('pady', 0), kw.get('align', 'center'), name)], ())
        return name

    def window_create(self, index, cnf=None, **kw):
        if cnf:
            kw.update(cnf)
        li, col = self._p(index)
        win = kw.get('window')
        if win is not None:
            win._mgr = 'text'
        cell = _Win(win, kw.get('padx', 0), kw.get('pady', 0), kw.get('align', 'center'))
        self._wins.append(cell)
        self._insert_cells(li, col, [cell], ())
        _APP.layout_dirty = True

    def image_names(self):
        return [c.name for l in self._lines for c in l.ch if isinstance(c, _Img)]

    def count(self, a, b, *what):
        pa, pb = self._p(a), self._p(b)
        if 'lines' in what or 'displaylines' in what:
            return (pb[0] - pa[0],)
        n = 0
        li, col = pa
        while (li, col) < pb:
            li, col, _ = self._step(li, col, 1)
            n += 1
        return (n,)

    def search(self, pattern, index, stopindex=None, forwards=None, backwards=None, exact=None, regexp=None, nocase=None, count=None, elide=None):
        li, col = self._p(index)
        for i in range(li, len(self._lines)):
            s = ''.join(c if isinstance(c, str) else '\x00' for c in self._lines[i].ch)
            k = s.lower().find(pattern.lower(), col if i == li else 0) if nocase else s.find(pattern, col if i == li else 0)
            if k >= 0:
                return '%d.%d' % (i + 1, k)
        return ''

    # ---- marks
    def mark_set(self, name, index):
        self._marks[name] = self._p(index)

    def mark_unset(self, *names):
        for n in names:
            self._marks.pop(n, None)

    def mark_names(self):
        return tuple(self._marks)

    def mark_gravity(self, name, g=None):
        return 'right'

    # ---- tags
    def _tagdef(self, t):
        if t not in self._tagopt:
            self._tagopt[t] = {}
            self._tagorder.append(t)

    def tag_configure(self, tag, cnf=None, **kw):
        if cnf:
            kw.update(cnf)
        self._tagdef(tag)
        if not kw:
            return self._tagopt[tag]
        for k, v in kw.items():
            self._tagopt[tag][k.rstrip('_')] = v
        self._tagver += 1
        self._style_cache = {}
        self._heights = None
        for l in self._lines:
            l.lay = None
        _APP.dirty = True
    tag_config = tag_configure

    def tag_cget(self, tag, opt):
        return self._tagopt.get(tag, {}).get(opt, '')

    def tag_raise(self, tag, above=None):
        self._tagdef(tag)
        self._tagorder.remove(tag)
        self._tagorder.append(tag)
        self._tagver += 1
        self._style_cache = {}

    def tag_lower(self, tag, below=None):
        self._tagdef(tag)
        self._tagorder.remove(tag)
        self._tagorder.insert(0, tag)
        self._tagver += 1
        self._style_cache = {}

    def tag_delete(self, *tags):
        for t in tags:
            self._tagopt.pop(t, None)
            if t in self._tagorder:
                self._tagorder.remove(t)
            self.tag_remove(t, '1.0', 'end')

    def tag_names(self, index=None):
        if index is None:
            return tuple(self._tagorder)
        li, col = self._p(index)
        if col < len(self._lines[li].tg):
            return tuple(self._lines[li].tg[col])
        return ()

    def tag_add(self, tag, index1, *more):
        self._tagdef(tag)
        idx = [index1] + list(more)
        if len(idx) % 2:
            idx.append(None)
        for a, b in zip(idx[0::2], idx[1::2]):
            pa = self._p(a)
            pb = self._step(pa[0], pa[1], 1)[:2] if b is None else self._p(b)
            self._retag(pa, pb, tag, True)

    def tag_remove(self, tag, index1, index2=None):
        pa = self._p(index1)
        pb = self._step(pa[0], pa[1], 1)[:2] if index2 is None else self._p(index2)
        self._retag(pa, pb, tag, False)

    def _retag(self, pa, pb, tag, add):
        for i in range(pa[0], pb[0] + 1):
            line = self._lines[i]
            a = pa[1] if i == pa[0] else 0
            b = pb[1] if i == pb[0] else len(line.ch)
            ch = False
            for c in range(a, min(b, len(line.tg))):
                t = line.tg[c]
                if add and tag not in t:
                    line.tg[c] = t + (tag,)
                    ch = True
                elif not add and tag in t:
                    line.tg[c] = tuple(x for x in t if x != tag)
                    ch = True
            if ch:
                self._touch(i)

    def _ranges(self, tag):
        out = []
        start = None
        for i, line in enumerate(self._lines):
            for c, t in enumerate(line.tg):
                if tag in t:
                    if start is None:
                        start = (i, c)
                else:
                    if start is not None:
                        out.append((start, (i, c)))
                        start = None
            if start is not None and i < len(self._lines) - 1:
                pass
        if start is not None:
            out.append((start, self._end()))
        return out

    def tag_ranges(self, tag):
        out = []
        for a, b in self._ranges(tag):
            out += ['%d.%d' % (a[0] + 1, a[1]), '%d.%d' % (b[0] + 1, b[1])]
        return tuple(out)

    def _run_at(self, tag, li, col):
        line = self._lines[li]
        a = col
        while a > 0 and tag in line.tg[a - 1]:
            a -= 1
        b = col
        while b < len(line.tg) and tag in line.tg[b]:
            b += 1
        return ('%d.%d' % (li + 1, a), '%d.%d' % (li + 1, b))

    def tag_prevrange(self, tag, index1, index2=None):
        li, col = self._p(index1)
        stop = self._p(index2) if index2 else (0, 0)
        while (li, col) > stop:
            if col == 0:
                li -= 1
                col = len(self._lines[li].ch)
                continue
            col -= 1
            if tag in self._lines[li].tg[col]:
                a, b = self._run_at(tag, li, col)
                return (a, b)
        return ()

    def tag_nextrange(self, tag, index1, index2=None):
        li, col = self._p(index1)
        stop = self._p(index2) if index2 else self._end()
        while (li, col) < stop:
            if col >= len(self._lines[li].ch):
                if li >= len(self._lines) - 1:
                    break
                li, col = li + 1, 0
                continue
            if tag in self._lines[li].tg[col]:
                a = col
                b = col
                while b < len(self._lines[li].tg) and tag in self._lines[li].tg[b]:
                    b += 1
                return ('%d.%d' % (li + 1, a), '%d.%d' % (li + 1, b))
            col += 1
        return ()

    def tag_bind(self, tag, seq=None, func=None, add=None):
        key = (tag, norm_seq(seq))
        if add:
            self._tb.setdefault(key, []).append(func)
        else:
            self._tb[key] = [func]

    def tag_unbind(self, tag, seq, funcid=None):
        self._tb.pop((tag, norm_seq(seq)), None)

    def edit_modified(self, flag=None):
        return 0

    def edit_reset(self):
        pass
    edit_separator = edit_undo = edit_redo = edit_reset

    def xview(self, *a):
        return (0.0, 1.0)
    xview_moveto = xview_scroll = xview

    # ---- styles and layout
    def _style(self, tags):
        key = tags
        st = self._style_cache.get(key)
        if st is not None:
            return st
        font = self.opts.get('font')
        fg = colour(self.opts.get('fg', self.opts.get('foreground')), (0, 0, 0))
        bg = None
        ul = False
        over = False
        lm1 = lm2 = rm = 0
        sp1, sp3 = _dist(self.opts.get('spacing1', 0)), _dist(self.opts.get('spacing3', 0))
        just = 'left'
        off = 0
        elide = False
        for t in self._tagorder:
            if t in tags:
                o = self._tagopt.get(t, {})
                if o.get('font'):
                    font = o['font']
                if o.get('foreground', o.get('fg')):
                    fg = colour(o.get('foreground', o.get('fg')), fg)
                if o.get('background', o.get('bg')):
                    bg = colour(o.get('background', o.get('bg')), bg)
                if 'underline' in o:
                    ul = _true(o['underline'])
                if 'overstrike' in o:
                    over = _true(o['overstrike'])
                if 'lmargin1' in o:
                    lm1 = _dist(o['lmargin1'])
                if 'lmargin2' in o:
                    lm2 = _dist(o['lmargin2'])
                if 'rmargin' in o:
                    rm = _dist(o['rmargin'])
                if 'spacing1' in o:
                    sp1 = _dist(o['spacing1'])
                if 'spacing3' in o:
                    sp3 = _dist(o['spacing3'])
                if 'justify' in o:
                    just = o['justify']
                if 'offset' in o:
                    off = _dist(o['offset'])
                if 'elide' in o:
                    elide = _true(o['elide'])
        st = {'font': font, 'f': pyfont(font), 'fg': fg, 'bg': bg, 'ul': ul, 'over': over, 'lm1': lm1, 'lm2': lm2, 'rm': rm, 'sp1': sp1, 'sp3': sp3,
              'just': just, 'off': off, 'elide': elide}
        self._style_cache[key] = st
        return st

    def _inner(self):
        b = self._border()
        px, py = _dist(self.opts.get('padx', 0)), _dist(self.opts.get('pady', 0))
        return pygame.Rect(self.x + b + px, self.y + b + py, max(1, self.w - 2 * (b + px)), max(1, self.h - 2 * (b + py)))

    def _lay(self, line, width):
        """A logical line -> rows: [(y, h, base, [(x, w, kind, payload, style, c0, c1)])] and the line's height."""
        key = (width, line.ver, self._tagver)
        if line.lay is not None and line.lay[0] == key:
            return line.lay[1], line.lay[2]
        wrap = str(self.opts.get('wrap', 'char'))
        base_style = self._style(line.tg[0] if line.tg else ())
        sp1, sp3 = base_style['sp1'], base_style['sp3']
        sp2 = _dist(self.opts.get('spacing2', 0))
        rows = []
        cur = []
        x = base_style['lm1']
        dflt = pyfont(self.opts.get('font'))

        def flush():
            hs = [dflt.get_linesize()] if not cur else []
            asc = [dflt.get_ascent()] if not cur else []
            for p in cur:
                if p[2] == 't':
                    hs.append(p[4]['f'].get_linesize())
                    asc.append(p[4]['f'].get_ascent())
                elif p[2] == 'i':
                    hs.append(p[3].image.height() + 2 * p[3].pady if isinstance(p[3].image, PhotoImage) else 0)
                elif p[2] == 'w':
                    hs.append((p[3].window._req()[1] if p[3].window else 0) + 2 * p[3].pady)
            rows.append([0, max(hs), max(asc or [0]), list(cur)])
            del cur[:]

        n = len(line.ch)
        i = 0
        # group the line into runs of one style (text) or single images/windows
        runs = []
        while i < n:
            c = line.ch[i]
            if isinstance(c, (_Img, _Win)):
                runs.append(('i' if isinstance(c, _Img) else 'w', c, line.tg[i], i, i + 1))
                i += 1
                continue
            t = line.tg[i]
            j = i
            while j < n and isinstance(line.ch[j], str) and line.tg[j] == t:
                j += 1
            runs.append(('t', ''.join(line.ch[i:j]), t, i, j))
            i = j
        for kind, payload, tg, c0, c1 in runs:
            st = self._style(tg)
            if st['elide']:
                continue
            if kind == 'i':
                img = payload.image
                iw = (img.width() if isinstance(img, PhotoImage) else 0) + 2 * payload.padx
                if x + iw > width and cur and wrap != 'none':
                    flush()
                    x = st['lm2']
                cur.append((x, iw, 'i', payload, st, c0, c1))
                x += iw
                continue
            if kind == 'w':
                win = payload.window
                ww = (win._req()[0] if win else 0) + 2 * payload.padx
                if x + ww > width and cur and wrap != 'none':
                    flush()
                    x = st['lm2']
                cur.append((x, ww, 'w', payload, st, c0, c1))
                x += ww
                continue
            f = st['f']
            text = payload.replace('\t', '    ')
            if wrap == 'none':
                w = f.size(text)[0]
                cur.append((x, w, 't', text, st, c0, c1))
                x += w
                continue
            if wrap == 'word':
                tokens = _re.findall(r'\S+\s*|\s+', text)
            else:
                tokens = list(text)
            k = c0
            seg, segx, seg0 = '', x, c0
            for tok in tokens:
                tw = f.size(seg + tok)[0]
                if segx + tw <= width or (not seg and not cur and segx <= st['lm2']):
                    if segx + tw > width and not seg:              # one word longer than the line: break it by characters
                        for ch in tok:
                            if segx + f.size(seg + ch)[0] > width and seg:
                                cur.append((segx, f.size(seg)[0], 't', seg, st, seg0, k))
                                flush()
                                segx = x = st['lm2']
                                seg, seg0 = '', k
                            seg += ch
                            k += 1
                        continue
                    seg += tok
                    k += len(tok)
                    continue
                stripped = tok.rstrip(' ')
                if seg or cur:
                    if seg:
                        cur.append((segx, f.size(seg.rstrip(' '))[0], 't', seg, st, seg0, k))
                    flush()
                    segx = x = st['lm2']
                    seg, seg0 = '', k
                if f.size(tok)[0] > width - segx and len(stripped) > 1:
                    for ch in tok:
                        if segx + f.size(seg + ch)[0] > width and seg:
                            cur.append((segx, f.size(seg)[0], 't', seg, st, seg0, k))
                            flush()
                            segx = x = st['lm2']
                            seg, seg0 = '', k
                        seg += ch
                        k += 1
                else:
                    seg = tok
                    k += len(tok)
            if seg:
                w = f.size(seg)[0]
                cur.append((segx, w, 't', seg, st, seg0, k))
                x = segx + w
            else:
                x = segx
        flush()
        y = sp1
        for n2, r in enumerate(rows):
            r[0] = y
            y += r[1] + (sp2 if n2 < len(rows) - 1 else 0)
        total = y + sp3
        just = base_style['just']
        if just in ('center', 'right'):
            for r in rows:
                if r[3]:
                    used = r[3][-1][0] + r[3][-1][1]
                    shift = (width - used) // (2 if just == 'center' else 1)
                    r[3] = [(p[0] + shift,) + tuple(p[1:]) for p in r[3]]
        line.lay = (key, rows, total)
        return rows, total

    def _heights_now(self):
        width = self._inner().w
        if self._heights is not None and self._heights[0] == (width, self._tagver):
            return self._heights[1], self._heights[2]
        tops, y = [], 0
        for line in self._lines:
            tops.append(y)
            y += self._lay(line, width)[1]
        self._heights = ((width, self._tagver), tops, y)
        return tops, y

    def _clamp_top(self):
        tops, total = self._heights_now()
        vis = self._inner().h
        self._top = max(0, min(self._top, max(0, total - vis)))

    def _sync(self):
        tops, total = self._heights_now()
        vis = self._inner().h
        a = (self._top / float(total)) if total else 0.0
        b = min(1.0, (self._top + vis) / float(total)) if total else 1.0
        if (a, b) != self._sent:
            self._sent = (a, b)
            fn = self.opts.get('yscrollcommand')
            if fn:
                fn(str(a), str(b))

    def _layout_inner(self):
        self._clamp_top()
        self._sync()
        inner = self._inner()
        width = inner.w
        tops, total = self._heights_now()
        for c in self._wins:
            if c.window is not None:
                c.window._hidden = True
        import bisect
        start = max(0, bisect.bisect_right(tops, self._top) - 1)
        for li in range(start, len(self._lines)):
            ly = tops[li] - self._top
            if ly > inner.h:
                break
            rows, h = self._lay(self._lines[li], width)
            for ry, rh, base, pieces in rows:
                for p in pieces:
                    if p[2] == 'w' and p[3].window is not None:
                        win = p[3].window
                        ww, wh = win._req()
                        win._set_geom(inner.x + p[0] + p[3].padx, inner.y + ly + ry + (rh - wh) // 2, ww, wh)
                        win._hidden = False

    def _visible_kids(self):
        out = [k for k in self._kids if k._alive and k._mgr not in (None, 'text') and not isinstance(k, Toplevel)]
        for c in self._wins:
            if c.window is not None and c.window._alive and not getattr(c.window, '_hidden', True):
                out.append(c.window)
        return out

    # ---- scrolling
    def yview(self, *a):
        if not a:
            tops, total = self._heights_now()
            vis = self._inner().h
            return ((self._top / float(total)) if total else 0.0, min(1.0, (self._top + vis) / float(total)) if total else 1.0)
        if a[0] == 'moveto':
            return self.yview_moveto(a[1])
        if a[0] == 'scroll':
            return self.yview_scroll(a[1], a[2])
        li, col = self._p(a[0])
        _layout_all()
        tops, total = self._heights_now()
        rows, h = self._lay(self._lines[li], self._inner().w)
        y = tops[li]
        for ry, rh, base, pieces in rows:
            if pieces and pieces[0][5] <= col:
                y = tops[li] + ry
        self._top = y
        self._clamp_top()
        self._sync()
        _APP.dirty = True
        _APP.layout_dirty = True

    def yview_moveto(self, f):
        tops, total = self._heights_now()
        self._top = int(float(f) * total)
        self._clamp_top()
        self._sync()
        _APP.dirty = True
        _APP.layout_dirty = True

    def yview_scroll(self, n, what):
        n = int(float(n))
        if str(what).startswith('p'):
            self._top += n * max(20, self._inner().h - 20)
        else:
            self._top += n * pyfont(self.opts.get('font')).get_linesize()
        self._clamp_top()
        self._sync()
        _APP.dirty = True
        _APP.layout_dirty = True

    def see(self, index):
        li, col = self._p(index)
        tops, total = self._heights_now()
        rows, h = self._lay(self._lines[li], self._inner().w)
        y0, y1 = tops[li], tops[li] + h
        for ry, rh, base, pieces in rows:
            if pieces and pieces[0][5] <= col:
                y0, y1 = tops[li] + ry, tops[li] + ry + rh
        vis = self._inner().h
        if y0 < self._top:
            self._top = y0
        elif y1 > self._top + vis:
            self._top = y1 - vis
        self._clamp_top()
        self._sync()
        _APP.dirty = True
        _APP.layout_dirty = True

    def bbox(self, index):
        li, col = self._p(index)
        tops, total = self._heights_now()
        inner = self._inner()
        rows, h = self._lay(self._lines[li], inner.w)
        for ry, rh, base, pieces in rows:
            for p in pieces:
                if p[5] <= col < p[6]:
                    if p[2] == 't':
                        f = p[4]['f']
                        x = p[0] + f.size(p[3][:col - p[5]])[0]
                        w = f.size(p[3][col - p[5]:col - p[5] + 1])[0]
                    else:
                        x, w = p[0], p[1]
                    return (inner.x - self.x + x, inner.y - self.y + tops[li] + ry - self._top, w, rh)
        return None

    def dlineinfo(self, index):
        b = self.bbox(index)
        return (b[0], b[1], b[2], b[3], b[3]) if b else None

    def _at(self, x, y):
        """Widget-relative pixels -> (line, col)."""
        import bisect
        inner = self._inner()
        tops, total = self._heights_now()
        yy = y - (inner.y - self.y) + self._top
        xx = x - (inner.x - self.x)
        li = max(0, min(len(self._lines) - 1, bisect.bisect_right(tops, yy) - 1))
        rows, h = self._lay(self._lines[li], inner.w)
        ly = yy - tops[li]
        row = rows[-1]
        for r in rows:
            if ly < r[0] + r[1]:
                row = r
                break
        pieces = row[3]
        if not pieces:
            return li, 0
        for p in pieces:
            if xx < p[0] + p[1]:
                if xx < p[0]:
                    return li, p[5]
                if p[2] == 't':
                    f = p[4]['f']
                    for k in range(len(p[3])):
                        if f.size(p[3][:k + 1])[0] > xx - p[0]:
                            return li, min(p[5] + k, p[6])
                    return li, p[6]
                return li, p[5]
        last = pieces[-1]
        return li, last[6] if last[6] <= len(self._lines[li].ch) else len(self._lines[li].ch)

    # ---- drawing
    def _draw(self, surf, clip):
        Misc._draw(self, surf, clip)
        inner = self._inner()
        vis = inner.clip(clip)
        if vis.w <= 0 or vis.h <= 0:
            return
        import bisect
        tops, total = self._heights_now()
        self._clamp_top()
        old = surf.get_clip()
        surf.set_clip(vis)
        start = max(0, bisect.bisect_right(tops, self._top) - 1)
        for li in range(start, len(self._lines)):
            ly = inner.y + tops[li] - self._top
            if ly > inner.bottom:
                break
            rows, h = self._lay(self._lines[li], inner.w)
            for ry, rh, base, pieces in rows:
                yy = ly + ry
                if yy > inner.bottom or yy + rh < inner.y:
                    continue
                for x, w, kind, payload, st, c0, c1 in pieces:
                    px = inner.x + x
                    if kind == 't':
                        if st['bg'] is not None:
                            surf.fill(st['bg'], pygame.Rect(px, yy, w, rh))
                        f = st['f']
                        txt = payload.rstrip('\n')
                        if not txt.strip() and not st['ul']:
                            continue
                        img = render(f, txt, st['fg'])
                        ty = yy + base - f.get_ascent() - st['off']
                        surf.blit(img, (px, ty))
                        if st['ul']:
                            uy = ty + f.get_ascent() + 1
                            pygame.draw.line(surf, st['fg'], (px, uy), (px + f.size(txt.rstrip(' '))[0], uy))
                        if st['over']:
                            oy = ty + f.get_ascent() // 2 + 1
                            pygame.draw.line(surf, st['fg'], (px, oy), (px + f.size(txt)[0], oy))
                    elif kind == 'i':
                        img = payload.image
                        if isinstance(img, PhotoImage):
                            iy = yy + (rh - img.height()) // 2 if payload.align == 'center' else (yy if payload.align == 'top' else yy + rh - img.height())
                            surf.blit(img.surf, (px + payload.padx, iy))
        surf.set_clip(old)

    # ---- events
    def _event(self, kind, ev):
        if kind == 'wheel':
            self.yview_scroll(-int(ev.delta / 120.0 * 3) or (-1 if ev.delta > 0 else 1), 'units')
            return False
        if kind == 'press' and self.opts.get('state') != 'disabled':
            _APP.focus = self
        return False

    def _tag_event(self, kind, ev):
        """Tag bindings (links): Enter/Leave as the mouse crosses tagged text, Motion and clicks on it."""
        if kind == 'leave':
            tags = ()
        else:
            try:
                li, col = self._at(ev.x, ev.y)
                self._marks['current'] = (li, col)
                line = self._lines[li]
                inside = False
                b = self.bbox('%d.%d' % (li + 1, col)) if col < len(line.ch) else None
                if b and b[0] <= ev.x <= b[0] + b[2] + 1 and b[1] <= ev.y <= b[1] + b[3]:
                    inside = True
                tags = tuple(line.tg[col]) if inside and col < len(line.tg) else ()
            except Exception:
                tags = ()
        out = None
        old = self._hover_tags
        for t in old:
            if t not in tags:
                if _fire(self._tb.get((t, ('Leave', '', frozenset()))), ev) == 'break':
                    out = 'break'
        for t in tags:
            if t not in old:
                if _fire(self._tb.get((t, ('Enter', '', frozenset()))), ev) == 'break':
                    out = 'break'
        self._hover_tags = tags
        seq = {'press': ('Button', str(ev.num), frozenset()), 'release': ('ButtonRelease', str(ev.num), frozenset()),
               'motion': ('Motion', '', frozenset())}.get(kind)
        if seq:
            for t in tags:
                hs = self._tb.get((t, seq)) or (self._tb.get((t, ('Button', '', frozenset()))) if seq[0] == 'Button' else None)
                if hs and _fire(hs, ev) == 'break':
                    out = 'break'
        return out


# ---------------------------------------------------------------------------------------------- listbox, scale
class Listbox(Misc):
    _kind = 'Listbox'
    _defaults = {'bg': '#ffffff', 'fg': '#000000', 'bd': 1, 'highlightthickness': 1, 'width': 20, 'height': 10,
                 'selectbackground': '#0078d7', 'selectforeground': '#ffffff', 'selectmode': 'browse'}

    def __init__(self, master=None, cnf=None, **kw):
        if cnf:
            kw.update(cnf)
        self._init(master or _APP.root, kw)
        self._items = []
        self._sel = set()
        self._top = 0
        self._icfg = {}

    def _lh(self):
        return pyfont(self.opts.get('font')).get_linesize()

    def _own_req(self):
        b = self._border()
        f = pyfont(self.opts.get('font'))
        return int(self.opts.get('width', 20) or 20) * f.size('0')[0] + 2 * b + 4, int(self.opts.get('height', 10) or 10) * f.get_linesize() + 2 * b + 2

    def _req(self):
        return self._own_req()

    def _i(self, i):
        if i in ('end', 'END'):
            return len(self._items)
        if i in ('active', 'anchor'):
            return min(self._sel) if self._sel else 0
        if isinstance(i, str) and i.startswith('@'):
            return self.nearest(int(i.split(',')[1]))
        return int(i)

    def insert(self, index, *items):
        i = self._i(index)
        for n, it in enumerate(items):
            self._items.insert(i + n, str(it))
        self._sync()

    def delete(self, first, last=None):
        a = self._i(first)
        b = a if last is None else self._i(last) if last not in ('end', 'END') else len(self._items) - 1
        del self._items[a:b + 1]
        self._sel = set(s for s in self._sel if s < len(self._items))
        self._sync()

    def get(self, first, last=None):
        a = self._i(first)
        if last is None:
            return self._items[a] if 0 <= a < len(self._items) else ''
        b = len(self._items) - 1 if last in ('end', 'END') else self._i(last)
        return tuple(self._items[a:b + 1])

    def size(self):
        return len(self._items)

    def curselection(self):
        return tuple(sorted(self._sel))

    def selection_set(self, first, last=None):
        a = self._i(first)
        b = a if last is None else (len(self._items) - 1 if last in ('end', 'END') else self._i(last))
        for k in range(a, b + 1):
            self._sel.add(k)
        _APP.dirty = True
    select_set = selection_set

    def selection_clear(self, first, last=None):
        a = self._i(first)
        b = a if last is None else (len(self._items) - 1 if last in ('end', 'END') else self._i(last))
        for k in range(a, b + 1):
            self._sel.discard(k)
        _APP.dirty = True
    select_clear = selection_clear

    def selection_includes(self, i):
        return self._i(i) in self._sel

    def activate(self, i):
        pass

    def see(self, i):
        i = self._i(i)
        rows = max(1, (self.h - 4) // self._lh())
        if i < self._top:
            self._top = i
        elif i >= self._top + rows:
            self._top = i - rows + 1
        self._sync()

    def nearest(self, y):
        return max(0, min(len(self._items) - 1, self._top + (int(y) - self._border()) // self._lh()))

    def itemconfigure(self, i, **kw):
        self._icfg.setdefault(self._i(i), {}).update(kw)
        _APP.dirty = True
    itemconfig = itemconfigure

    def _sync(self):
        rows = max(1, (self.h - 4) // self._lh()) if self._laid else 10
        n = max(1, len(self._items))
        self._top = max(0, min(self._top, max(0, len(self._items) - rows)))
        fn = self.opts.get('yscrollcommand')
        if fn:
            fn(str(self._top / float(n)), str(min(1.0, (self._top + rows) / float(n))))
        _APP.dirty = True

    def yview(self, *a):
        if not a:
            rows = max(1, (self.h - 4) // self._lh())
            n = max(1, len(self._items))
            return (self._top / float(n), min(1.0, (self._top + rows) / float(n)))
        if a[0] == 'moveto':
            self._top = int(float(a[1]) * len(self._items))
        elif a[0] == 'scroll':
            rows = max(1, (self.h - 4) // self._lh())
            self._top += int(a[1]) * (rows if str(a[2]).startswith('p') else 1)
        self._sync()

    def yview_moveto(self, f):
        self.yview('moveto', f)

    def yview_scroll(self, n, what):
        self.yview('scroll', n, what)

    def _draw(self, surf, clip):
        Misc._draw(self, surf, clip)
        b = self._border()
        f = pyfont(self.opts.get('font'))
        lh = f.get_linesize()
        inner = pygame.Rect(self.x + b, self.y + b, self.w - 2 * b, self.h - 2 * b)
        old = surf.get_clip()
        surf.set_clip(inner.clip(clip))
        fg = colour(self.opts.get('fg'), (0, 0, 0))
        for n, it in enumerate(self._items[self._top:]):
            k = self._top + n
            y = inner.y + 1 + n * lh
            if y > inner.bottom:
                break
            cfg = self._icfg.get(k, {})
            if k in self._sel:
                surf.fill(colour(self.opts.get('selectbackground'), (0, 120, 215)), pygame.Rect(inner.x, y, inner.w, lh))
                c = colour(self.opts.get('selectforeground'), (255, 255, 255))
            else:
                if cfg.get('bg') or cfg.get('background'):
                    surf.fill(colour(cfg.get('bg') or cfg.get('background')), pygame.Rect(inner.x, y, inner.w, lh))
                c = colour(cfg.get('fg') or cfg.get('foreground'), fg)
            surf.blit(f.render(it, True, c), (inner.x + 3, y))
        surf.set_clip(old)

    def _event(self, kind, ev):
        if kind == 'press':
            k = self.nearest(ev.y)
            if 0 <= k < len(self._items):
                if self.opts.get('selectmode') in ('multiple',):
                    self._sel ^= {k}
                else:
                    self._sel = {k}
                _APP.dirty = True
                self.after_idle(lambda: _fire(self._bind.get(('Virtual', 'ListboxSelect', frozenset())), Event(self)))
        elif kind == 'wheel':
            self.yview_scroll(-1 if ev.delta > 0 else 1, 'units')
        return False


class Scale(Misc):
    _kind = 'Scale'
    _defaults = {'from': 0, 'to': 100, 'orient': 'vertical', 'resolution': 1, 'showvalue': 1, 'length': 100, 'width': 15, 'sliderlength': 30,
                 'bd': 1, 'highlightthickness': 0, 'troughcolor': '#c8c8c8'}

    def __init__(self, master=None, cnf=None, **kw):
        if cnf:
            kw.update(cnf)
        self._init(master or _APP.root, kw)
        self._v = float(self.opts.get('from', 0))
        if self.opts.get('variable') is not None:
            try:
                self._v = float(self.opts['variable'].get())
            except Exception:
                pass
        self._drag = False

    def _horiz(self):
        return str(self.opts.get('orient', 'vertical')).startswith('h')

    def get(self):
        v = self.opts.get('variable')
        if v is not None:
            try:
                return v.get()
            except Exception:
                pass
        r = float(self.opts.get('resolution', 1) or 1)
        return int(self._v) if r >= 1 else self._v

    def set(self, v):
        lo, hi = float(self.opts.get('from', 0)), float(self.opts.get('to', 100))
        r = float(self.opts.get('resolution', 1) or 1)
        v = round(float(v) / r) * r
        v = max(min(lo, hi), min(max(lo, hi), v))
        self._v = v
        var = self.opts.get('variable')
        if var is not None:
            var.set(int(v) if r >= 1 else v)
        _APP.dirty = True

    def _own_req(self):
        f = pyfont(self.opts.get('font'))
        L, W = _dist(self.opts.get('length', 100)), _dist(self.opts.get('width', 15))
        extra = (f.get_linesize() + 4 if _true(self.opts.get('showvalue', 1)) else 0) + (f.get_linesize() if self.opts.get('label') else 0)
        return (L + 8, W + extra + 6) if self._horiz() else (W + 50, L + 8)

    def _trough(self):
        f = pyfont(self.opts.get('font'))
        W = _dist(self.opts.get('width', 15))
        top = (f.get_linesize() if self.opts.get('label') else 0) + (f.get_linesize() + 2 if _true(self.opts.get('showvalue', 1)) else 0)
        if self._horiz():
            return pygame.Rect(self.x + 4, self.y + top + 2, self.w - 8, W)
        return pygame.Rect(self.x + (self.w - W) // 2, self.y + 4, W, self.h - 8)

    def _draw(self, surf, clip):
        Misc._draw(self, surf, clip)
        old = surf.get_clip()
        surf.set_clip(clip)
        f = pyfont(self.opts.get('font'))
        fg = colour(self.opts.get('fg'), (0, 0, 0))
        tr = self._trough()
        surf.fill(colour(self.opts.get('troughcolor'), (200, 200, 200)), tr)
        lo, hi = float(self.opts.get('from', 0)), float(self.opts.get('to', 100))
        t = 0.0 if hi == lo else (float(self.get()) - lo) / (hi - lo)
        sl = _dist(self.opts.get('sliderlength', 30))
        if self._horiz():
            sx = tr.x + int(t * (tr.w - sl))
            pygame.draw.rect(surf, colour(self.opts.get('activebackground'), (120, 120, 140)), pygame.Rect(sx, tr.y, sl, tr.h))
            if self.opts.get('label'):
                surf.blit(f.render(str(self.opts['label']), True, fg), (self.x + 4, self.y))
            if _true(self.opts.get('showvalue', 1)):
                img = f.render(str(self.get()), True, fg)
                surf.blit(img, (sx + sl // 2 - img.get_width() // 2, tr.y - f.get_linesize() - 1))
        else:
            sy = tr.y + int(t * (tr.h - sl))
            pygame.draw.rect(surf, colour(self.opts.get('activebackground'), (120, 120, 140)), pygame.Rect(tr.x, sy, tr.w, sl))
        surf.set_clip(old)

    def _event(self, kind, ev):
        if kind in ('press', 'motion') and (kind == 'press' or self._drag):
            self._drag = True
            tr = self._trough()
            sl = _dist(self.opts.get('sliderlength', 30))
            if self._horiz():
                t = (ev.x_root - tr.x - sl / 2.0) / float(max(1, tr.w - sl))
            else:
                t = (ev.y_root - tr.y - sl / 2.0) / float(max(1, tr.h - sl))
            t = max(0.0, min(1.0, t))
            lo, hi = float(self.opts.get('from', 0)), float(self.opts.get('to', 100))
            before = self.get()
            self.set(lo + t * (hi - lo))
            if self.get() != before and self.opts.get('command'):
                self.opts['command'](str(self.get()))
        elif kind == 'release':
            self._drag = False
        return False


# ---------------------------------------------------------------------------------------------- menus and pop-up lists
class Menu(Misc):
    _kind = 'Menu'
    _defaults = {'bg': '#f0f0f0', 'fg': '#000000', 'activebackground': '#91c9f7', 'activeforeground': '#000000', 'tearoff': 1}

    def __init__(self, master=None, cnf=None, **kw):
        if cnf:
            kw.update(cnf)
        self._init(master or _APP.root, kw)
        self._mgr = None
        self._entries = []

    def _add(self, kind, kw):
        kw = dict((k.rstrip('_'), v) for k, v in kw.items())
        kw['type'] = kind
        self._entries.append(kw)
        _APP.dirty = _APP.layout_dirty = True

    def add_command(self, cnf=None, **kw):
        self._add('command', dict(cnf or {}, **kw))

    def add_cascade(self, cnf=None, **kw):
        self._add('cascade', dict(cnf or {}, **kw))

    def add_separator(self, cnf=None, **kw):
        self._add('separator', dict(cnf or {}, **kw))

    def add_checkbutton(self, cnf=None, **kw):
        self._add('checkbutton', dict(cnf or {}, **kw))

    def add_radiobutton(self, cnf=None, **kw):
        self._add('radiobutton', dict(cnf or {}, **kw))

    def add(self, kind, cnf=None, **kw):
        self._add(kind, dict(cnf or {}, **kw))

    def insert_command(self, index, **kw):
        self.add_command(**kw)
        self._entries.insert(self._ix(index), self._entries.pop())

    def _ix(self, i):
        if i in ('end', 'last'):
            return len(self._entries) - 1
        if isinstance(i, str) and not i.isdigit():
            for n, e in enumerate(self._entries):
                if e.get('label') == i:
                    return n
            return 0
        return int(i)

    def index(self, i):
        if i in ('end', 'last'):
            return len(self._entries) - 1 if self._entries else None
        return self._ix(i)

    def delete(self, a, b=None):
        ia = self._ix(a)
        ib = ia if b is None else self._ix(b)
        del self._entries[ia:ib + 1]
        _APP.dirty = True

    def entryconfigure(self, i, **kw):
        self._entries[self._ix(i)].update(dict((k.rstrip('_'), v) for k, v in kw.items()))
        _APP.dirty = True
    entryconfig = entryconfigure

    def entrycget(self, i, opt):
        return self._entries[self._ix(i)].get(opt, '')

    def type(self, i):
        return self._entries[self._ix(i)]['type']

    def invoke(self, i):
        self._run(self._entries[self._ix(i)])

    def _run(self, e):
        if e.get('state') == 'disabled':
            return
        v = e.get('variable')
        if e['type'] == 'checkbutton' and v is not None:
            on = e.get('onvalue', 1)
            v.set(e.get('offvalue', 0) if v.get() == on or (v.get() is True and on == 1) else on)
        elif e['type'] == 'radiobutton' and v is not None:
            v.set(e.get('value', e.get('label')))
        if e.get('command'):
            e['command']()
        _APP.dirty = True

    def post(self, x, y):
        _APP.popup = _MenuPopup(self, int(x), int(y))
        _APP.dirty = True
    tk_popup = post

    def unpost(self):
        if isinstance(_APP.popup, _MenuPopup) and _APP.popup.menu is self:
            _APP.popup = None
        _APP.dirty = True

    def _font(self):
        return pyfont(self.opts.get('font'))

    def _bar_h(self):
        return self._font().get_linesize() + 8

    def _bar_items(self):
        f = self._font()
        x = 4
        out = []
        for e in self._entries:
            if e['type'] == 'separator':
                continue
            w = f.size(str(e.get('label', '')))[0] + 16
            out.append((pygame.Rect(x, 0, w, self._bar_h()), e))
            x += w
        return out

    def _draw_bar(self, surf):
        r = self._bar_rect
        surf.fill(colour(self.opts.get('bg'), (240, 240, 240)), r)
        f = self._font()
        fg = colour(self.opts.get('fg'), (0, 0, 0))
        open_e = _APP.popup.entry if isinstance(_APP.popup, _MenuPopup) else None
        for rect, e in self._bar_items():
            if e is open_e:
                surf.fill(colour(self.opts.get('activebackground'), (145, 201, 247)), rect)
            surf.blit(f.render(str(e.get('label', '')), True, fg), (rect.x + 8, rect.y + 4))

    def _bar_click(self, pos):
        for rect, e in self._bar_items():
            if rect.collidepoint(pos):
                if e['type'] == 'cascade' and e.get('menu') is not None:
                    _APP.popup = _MenuPopup(e['menu'], rect.x, rect.bottom, entry=e)
                else:
                    self._run(e)
                return True
        return False


class _MenuPopup(object):
    def __init__(self, menu, x, y, entry=None, parent=None):
        self.menu, self.entry, self.parent = menu, entry, parent
        f = menu._font()
        self.lh = f.get_linesize() + 6
        w = 60
        for e in menu._entries:
            if e['type'] != 'separator':
                w = max(w, f.size(str(e.get('label', '')))[0] + f.size(str(e.get('accelerator', '')))[0] + 60)
        h = sum(7 if e['type'] == 'separator' else self.lh for e in menu._entries) + 4
        x = min(x, _APP.size[0] - w - 2)
        y = min(y, _APP.size[1] - h - 2)
        self.rect = pygame.Rect(x, y, w, h)
        self.hot = None
        self.child = None

    def _rows(self):
        y = self.rect.y + 2
        for e in self.menu._entries:
            h = 7 if e['type'] == 'separator' else self.lh
            yield pygame.Rect(self.rect.x + 2, y, self.rect.w - 4, h), e
            y += h

    def draw(self, surf):
        m = self.menu
        f = m._font()
        sh = pygame.Surface((self.rect.w, self.rect.h), pygame.SRCALPHA)
        sh.fill((0, 0, 0, 90))
        surf.blit(sh, (self.rect.x + 4, self.rect.y + 4))
        surf.fill(colour(m.opts.get('bg'), (240, 240, 240)), self.rect)
        pygame.draw.rect(surf, (120, 120, 130), self.rect, 1)
        fg = colour(m.opts.get('fg'), (0, 0, 0))
        for r, e in self._rows():
            if e['type'] == 'separator':
                pygame.draw.line(surf, (160, 160, 170), (r.x + 4, r.centery), (r.right - 4, r.centery))
                continue
            dis = e.get('state') == 'disabled'
            if e is self.hot and not dis:
                surf.fill(colour(m.opts.get('activebackground'), (145, 201, 247)), r)
            c = (150, 150, 150) if dis else (colour(m.opts.get('activeforeground'), fg) if e is self.hot else fg)
            v = e.get('variable')
            mark = ''
            if e['type'] == 'checkbutton' and v is not None and (v.get() == e.get('onvalue', 1) or v.get() is True):
                mark = 'x'
            if e['type'] == 'radiobutton' and v is not None and v.get() == e.get('value', e.get('label')):
                mark = '*'
            if mark:
                surf.blit(f.render(mark, True, c), (r.x + 6, r.y + 3))
            surf.blit(f.render(str(e.get('label', '')), True, c), (r.x + 22, r.y + 3))
            if e.get('accelerator'):
                a = f.render(str(e['accelerator']), True, c)
                surf.blit(a, (r.right - a.get_width() - 8, r.y + 3))
            if e['type'] == 'cascade':
                surf.blit(f.render('>', True, c), (r.right - 14, r.y + 3))
        if self.child:
            self.child.draw(surf)

    def contains(self, pos):
        return self.rect.collidepoint(pos) or (self.child is not None and self.child.contains(pos))

    def motion(self, pos):
        if self.child and self.child.contains(pos):
            return self.child.motion(pos)
        self.hot = None
        for r, e in self._rows():
            if r.collidepoint(pos) and e['type'] != 'separator':
                self.hot = e
                if e['type'] == 'cascade' and e.get('menu') is not None:
                    if not self.child or self.child.menu is not e['menu']:
                        self.child = _MenuPopup(e['menu'], self.rect.right - 2, r.y, entry=e, parent=self)
                elif self.child and not self.child.contains(pos):
                    self.child = None
        _APP.dirty = True

    def click(self, pos):
        if self.child and self.child.contains(pos):
            return self.child.click(pos)
        for r, e in self._rows():
            if r.collidepoint(pos) and e['type'] not in ('separator', 'cascade'):
                _APP.popup = None
                self.menu._run(e)
                return


class _ListPopup(object):
    """A combobox's drop-down."""

    def __init__(self, owner, items, rect, pick):
        self.owner, self.items, self.pick = owner, list(items), pick
        f = pyfont(owner.opts.get('font'))
        self.lh = f.get_linesize() + 4
        h = min(len(self.items), 12) * self.lh + 4
        y = rect.bottom if rect.bottom + h < _APP.size[1] else rect.y - h
        self.rect = pygame.Rect(rect.x, y, max(rect.w, 80), h)
        self.top = 0
        self.hot = -1

    def contains(self, pos):
        return self.rect.collidepoint(pos)

    def motion(self, pos):
        self.hot = self.top + (pos[1] - self.rect.y - 2) // self.lh
        _APP.dirty = True

    def wheel(self, d):
        self.top = max(0, min(len(self.items) - 12, self.top - d))

    def click(self, pos):
        k = self.top + (pos[1] - self.rect.y - 2) // self.lh
        _APP.popup = None
        if 0 <= k < len(self.items):
            self.pick(k)

    def draw(self, surf):
        f = pyfont(self.owner.opts.get('font'))
        surf.fill((250, 250, 252), self.rect)
        pygame.draw.rect(surf, (100, 100, 110), self.rect, 1)
        for n, it in enumerate(self.items[self.top:self.top + 12]):
            r = pygame.Rect(self.rect.x + 1, self.rect.y + 2 + n * self.lh, self.rect.w - 2, self.lh)
            if self.top + n == self.hot:
                surf.fill((145, 201, 247), r)
            surf.blit(f.render(str(it), True, (0, 0, 0)), (r.x + 4, r.y + 2))


# ---------------------------------------------------------------------------------------------- ttk
class _Style(object):
    def __init__(self, master=None):
        pass

    def configure(self, *a, **kw):
        return {}

    def map(self, *a, **kw):
        return {}

    def theme_use(self, *a):
        return 'default'

    def theme_names(self):
        return ('default',)

    def lookup(self, *a, **kw):
        return ''

    def layout(self, *a, **kw):
        return []

    def element_create(self, *a, **kw):
        pass


class Combobox(Entry):
    _kind = 'TCombobox'
    _defaults = dict(Entry._defaults, values=(), state='normal')

    def _own_req(self):
        w, h = Entry._own_req(self)
        return w + 18, h

    def _values(self):
        v = self.opts.get('values') or ()
        return list(v.split() if isinstance(v, str) else v)

    def current(self, i=None):
        vals = self._values()
        if i is None:
            return vals.index(self.get()) if self.get() in vals else -1
        self._setv(str(vals[int(i)]))

    def set(self, v):
        self._setv(str(v))

    def _event(self, kind, ev):
        if kind == 'press' and self.opts.get('state') != 'disabled':
            vals = self._values()

            def pick(k):
                self._setv(str(vals[k]))
                _fire(self._bind.get(('Virtual', 'ComboboxSelected', frozenset())), Event(self))
            _APP.popup = _ListPopup(self, vals, pygame.Rect(self.x, self.y, self.w, self.h), pick)
            return False
        if self.opts.get('state') == 'readonly':
            return False
        return Entry._event(self, kind, ev)

    def _draw(self, surf, clip):
        Entry._draw(self, surf, clip)
        old = surf.get_clip()
        surf.set_clip(clip)
        r = pygame.Rect(self.x + self.w - 18, self.y + 2, 16, self.h - 4)
        surf.fill((220, 222, 230), r)
        cx, cy = r.centerx, r.centery
        pygame.draw.polygon(surf, (60, 60, 70), [(cx - 4, cy - 2), (cx + 4, cy - 2), (cx, cy + 3)])
        surf.set_clip(old)


class Notebook(Frame):
    _kind = 'TNotebook'

    def __init__(self, master=None, cnf=None, **kw):
        Frame.__init__(self, master, cnf, **kw)
        self._tabs = []          # [child, opts]
        self._cur = None

    def _tab_h(self):
        return pyfont(self.opts.get('font')).get_linesize() + 10

    def add(self, child, **kw):
        for t in self._tabs:
            if t[0] is child:
                t[1].update(kw)
                return
        self._tabs.append([child, dict(kw)])
        child._mgr = 'notebook'
        if self._cur is None:
            self._cur = child
        _APP.layout_dirty = True

    def insert(self, pos, child, **kw):
        self.add(child, **kw)

    def forget(self, tab):
        c = self._child(tab)
        self._tabs = [t for t in self._tabs if t[0] is not c]
        if self._cur is c:
            self._cur = self._tabs[0][0] if self._tabs else None
        _APP.layout_dirty = True

    def hide(self, tab):
        self._child_opts(tab)['state'] = 'hidden'
        _APP.layout_dirty = True

    def _child(self, tab):
        if isinstance(tab, Misc):
            return tab
        if isinstance(tab, int) or (isinstance(tab, str) and tab.isdigit()):
            return self._tabs[int(tab)][0]
        if tab == 'current':
            return self._cur
        for t in self._tabs:
            if str(t[0]) == str(tab):
                return t[0]
        return None

    def _child_opts(self, tab):
        c = self._child(tab)
        for t in self._tabs:
            if t[0] is c:
                return t[1]
        return {}

    def select(self, tab=None):
        if tab is None:
            return str(self._cur) if self._cur is not None else ''
        c = self._child(tab)
        if c is not None and c is not self._cur:
            self._cur = c
            _APP.layout_dirty = _APP.dirty = True
            _fire(self._bind.get(('Virtual', 'NotebookTabChanged', frozenset())), Event(self))

    def index(self, tab):
        if tab == 'end':
            return len(self._tabs)
        c = self._child(tab)
        for n, t in enumerate(self._tabs):
            if t[0] is c:
                return n
        return -1

    def tabs(self):
        return tuple(str(t[0]) for t in self._tabs)

    def tab(self, tab, option=None, **kw):
        o = self._child_opts(tab)
        if kw:
            o.update(kw)
            _APP.dirty = True
            return
        return o.get(option, '') if option else o

    def _req(self):
        w = h = 0
        for c, o in self._tabs:
            rw, rh = c._req()
            w, h = max(w, rw), max(h, rh)
        return max(w, _dist(self.opts.get('width', 0))), max(h, _dist(self.opts.get('height', 0))) + self._tab_h()

    def _layout_inner(self):
        th = self._tab_h()
        for c, o in self._tabs:
            if c is self._cur:
                c._set_geom(self.x, self.y + th, self.w, self.h - th)
                c._hidden = False
            else:
                c._hidden = True

    def _visible_kids(self):
        return [c for c, o in self._tabs if c is self._cur and c._alive] + [k for k in self._kids if k._alive and k._mgr in ('pack', 'grid', 'place')]

    def _tab_rects(self):
        f = pyfont(self.opts.get('font'))
        x = self.x + 2
        for c, o in self._tabs:
            if o.get('state') == 'hidden':
                continue
            w = f.size(str(o.get('text', '')))[0] + 20
            yield pygame.Rect(x, self.y, w, self._tab_h()), c, o
            x += w + 2

    def _draw(self, surf, clip):
        Frame._draw(self, surf, clip)
        old = surf.get_clip()
        surf.set_clip(clip)
        f = pyfont(self.opts.get('font'))
        for r, c, o in self._tab_rects():
            on = c is self._cur
            surf.fill((70, 80, 110) if on else (40, 46, 64), r)
            pygame.draw.rect(surf, (110, 120, 150), r, 1)
            surf.blit(f.render(str(o.get('text', '')), True, (240, 240, 250) if on else (180, 186, 200)), (r.x + 10, r.y + 5))
        surf.set_clip(old)

    def _event(self, kind, ev):
        if kind == 'press':
            for r, c, o in self._tab_rects():
                if r.collidepoint(ev.x_root, ev.y_root):
                    self.select(c)
        return False


class Progressbar(Misc):
    _kind = 'TProgressbar'
    _defaults = {'length': 100, 'maximum': 100, 'value': 0, 'orient': 'horizontal'}

    def __init__(self, master=None, cnf=None, **kw):
        if cnf:
            kw.update(cnf)
        self._init(master or _APP.root, kw)

    def _own_req(self):
        L = _dist(self.opts.get('length', 100))
        return (L, 16) if str(self.opts.get('orient')).startswith('h') else (16, L)

    def _req(self):
        return self._own_req()

    def _draw(self, surf, clip):
        surf.fill((40, 44, 60), pygame.Rect(self.x, self.y, self.w, self.h).clip(clip))
        v = self.opts.get('variable').get() if self.opts.get('variable') is not None else self.opts.get('value', 0)
        t = max(0.0, min(1.0, float(v) / float(self.opts.get('maximum', 100) or 100)))
        surf.fill((90, 170, 110), pygame.Rect(self.x, self.y, int(self.w * t), self.h).clip(clip))

    def step(self, n=1):
        self.opts['value'] = float(self.opts.get('value', 0)) + n
        _APP.dirty = True

    def start(self, *a):
        pass
    stop = start


class Separator(Frame):
    _kind = 'TSeparator'

    def _own_req(self):
        return (2, 2)

    def _draw(self, surf, clip):
        surf.fill((110, 110, 120), pygame.Rect(self.x, self.y, self.w, self.h).clip(clip))


class Treeview(Listbox):
    _kind = 'Treeview'


def _ttk_wrap(base, name):
    class W(base):
        _kind = name

        def __init__(self, master=None, cnf=None, **kw):
            kw.pop('style', None)
            base.__init__(self, master, cnf, **kw)
    W.__name__ = name
    return W


# ---------------------------------------------------------------------------------------------- dialogs
def _dialog(title, message, buttons, parent=None):
    """A small window with a message and buttons. On the PC it waits for an answer; in a browser it cannot wait, so it
    returns the first button's answer and leaves the window up for the player to read."""
    t = Toplevel(_APP.root)
    t.title(title or '')
    t.configure(bg='#1b2238')
    Label(t, text=message, bg='#1b2238', fg='#e6eaf4', font=('Segoe UI', 10), wraplength=420, justify='left', padx=18, pady=14).pack(fill='x')
    row = Frame(t, bg='#1b2238')
    row.pack(pady=(0, 12))
    ans = [None]

    def done(v):
        ans[0] = v
        t.destroy()
    for label, val in buttons:
        Button(row, text=label, width=8, command=lambda v=val: done(v), bg='#2c3a64', fg='#f2f4fa', relief='flat', bd=0, padx=10, pady=4).pack(side='left', padx=6)
    t.protocol('WM_DELETE_WINDOW', lambda: done(buttons[-1][1]))
    if WEB:
        return buttons[0][1]
    t.wait_window()
    return ans[0] if ans[0] is not None else buttons[-1][1]


def _mb():
    m = types.ModuleType('tkinter.messagebox')
    m.showinfo = lambda title=None, message=None, **kw: _dialog(title, message, [('OK', 'ok')], kw.get('parent'))
    m.showwarning = m.showinfo
    m.showerror = m.showinfo
    m.askyesno = lambda title=None, message=None, **kw: _dialog(title, message, [('Yes', True), ('No', False)], kw.get('parent'))
    m.askokcancel = lambda title=None, message=None, **kw: _dialog(title, message, [('OK', True), ('Cancel', False)], kw.get('parent'))
    m.askretrycancel = lambda title=None, message=None, **kw: _dialog(title, message, [('Retry', True), ('Cancel', False)], kw.get('parent'))
    m.askyesnocancel = lambda title=None, message=None, **kw: _dialog(title, message, [('Yes', True), ('No', False), ('Cancel', None)], kw.get('parent'))
    m.askquestion = lambda title=None, message=None, **kw: _dialog(title, message, [('Yes', 'yes'), ('No', 'no')], kw.get('parent'))
    m.YES, m.NO, m.OK, m.CANCEL, m.INFO, m.WARNING, m.ERROR, m.QUESTION = 'yes', 'no', 'ok', 'cancel', 'info', 'warning', 'error', 'question'
    return m


def _fd():
    m = types.ModuleType('tkinter.filedialog')
    m.askopenfilename = lambda **kw: ''
    m.asksaveasfilename = lambda **kw: ''
    m.askdirectory = lambda **kw: ''
    m.askopenfilenames = lambda **kw: ()
    m.askopenfile = lambda **kw: None
    m.asksaveasfile = lambda **kw: None
    return m


def _sd():
    m = types.ModuleType('tkinter.simpledialog')

    def ask(title=None, prompt=None, initialvalue='', conv=str, **kw):
        if WEB:
            return None
        t = Toplevel(_APP.root)
        t.title(title or '')
        t.configure(bg='#1b2238')
        Label(t, text=prompt or '', bg='#1b2238', fg='#e6eaf4', padx=14, pady=10).pack()
        e = Entry(t, width=30)
        e.pack(padx=14)
        e.insert(0, str(initialvalue or ''))
        e.focus_set()
        ans = [None]

        def ok(*a):
            try:
                ans[0] = conv(e.get())
            except ValueError:
                ans[0] = None
            t.destroy()
        e.bind('<Return>', ok)
        Button(t, text='OK', command=ok).pack(pady=8)
        t.wait_window()
        return ans[0]
    m.askstring = lambda title=None, prompt=None, **kw: ask(title, prompt, kw.get('initialvalue', ''), str)
    m.askinteger = lambda title=None, prompt=None, **kw: ask(title, prompt, kw.get('initialvalue', ''), int)
    m.askfloat = lambda title=None, prompt=None, **kw: ask(title, prompt, kw.get('initialvalue', ''), float)
    m.Dialog = object
    return m


# ---------------------------------------------------------------------------------------------- the loop
_APP.popup = None
_APP.first_input = []        # called once, on the first click or key (a browser lets sound start only then)
_APP.last_click = (0, None, (0, 0))
_APP.text_skip = 0


def _ensure_display():
    if _APP.screen is not None:
        return
    pygame.init()
    try:
        pygame.key.set_repeat(400, 40)
    except Exception:
        pass
    flags = 0 if WEB else pygame.RESIZABLE
    _APP.screen = pygame.display.set_mode(_APP.size, flags)
    try:
        pygame.key.start_text_input()
    except Exception:
        pass


def _set_mode(size):
    _APP.size = (int(size[0]), int(size[1]))
    if _APP.screen is not None and not WEB:
        _APP.screen = pygame.display.set_mode(_APP.size, pygame.RESIZABLE)
    _APP.layout_dirty = _APP.dirty = True


def _set_full(on):
    if WEB:
        try:
            import platform
            platform.window.eval('(function(){var d=document;if(%s){var e=d.documentElement;(e.requestFullscreen||e.webkitRequestFullscreen||function(){}).call(e);}'
                                 'else if(d.fullscreenElement){(d.exitFullscreen||d.webkitExitFullscreen||function(){}).call(d);}})()' % ('true' if on else 'false'))
        except Exception:
            pass
        _APP.fullscreen = on
        return
    if on == _APP.fullscreen:
        return
    _APP.fullscreen = on
    if on:
        _APP.windowed = _APP.size
        try:
            dw, dh = pygame.display.get_desktop_sizes()[0]
        except Exception:
            info = pygame.display.Info()
            dw, dh = info.current_w, info.current_h
        _APP.size = (dw, dh)
        _APP.screen = pygame.display.set_mode(_APP.size, pygame.FULLSCREEN)
    else:
        _APP.size = getattr(_APP, 'windowed', (1280, 800))
        _APP.screen = pygame.display.set_mode(_APP.size, pygame.RESIZABLE)
    _APP.layout_dirty = _APP.dirty = True


def _chain(w):
    """The widget and its parents up to (not including) its toplevel."""
    out = []
    while w is not None and not isinstance(w, (Tk, Toplevel)):
        out.append(w)
        w = w.master
    return out


def _hit(x, y):
    for tl in reversed(_APP.toplevels):
        if not tl._alive or getattr(tl, '_withdrawn', False):
            continue
        if isinstance(tl, Toplevel):
            fr = getattr(tl, 'frame', None)
            if fr is None or not fr.collidepoint(x, y):
                continue
            if y < tl.y:
                return tl
        w = tl
        while True:
            nxt = None
            for k in reversed(w._visible_kids()):
                if not k._alive or getattr(k, '_hidden', False) or k.w <= 0 or k.h <= 0:
                    continue
                if k.x <= x < k.x + k.w and k.y <= y < k.y + k.h:
                    nxt = k
                    break
            if nxt is None:
                return w
            w = nxt
    return None


def _best(binds, kind, key, mods):
    """The binding Tk would pick: the exact key with the most matching modifiers, else <Key>."""
    if not binds:
        return None
    best, score = None, -1
    for (k, d, m), fns in binds.items():
        if k != kind:
            continue
        if d not in (key, '') or not m <= mods:
            continue
        s = len(m) * 2 + (1 if d == key else 0) + (10 if d == key else 0)
        if s > score:
            best, score = fns, s
    return best


def _mods():
    m = set()
    km = pygame.key.get_mods()
    if km & pygame.KMOD_SHIFT:
        m.add('Shift')
    if km & pygame.KMOD_CTRL:
        m.add('Control')
    if km & pygame.KMOD_ALT:
        m.add('Alt')
    return m


def _state_bits(mods):
    return (1 if 'Shift' in mods else 0) | (4 if 'Control' in mods else 0) | (0x20008 if 'Alt' in mods else 0)


def _key(keysym, char):
    mods = _mods()
    if keysym in ('Shift_L', 'Shift_R', 'Control_L', 'Control_R', 'Alt_L', 'Alt_R'):
        return
    tl_top = next((t for t in reversed(_APP.toplevels) if t._alive and not getattr(t, '_withdrawn', False)), _APP.root)
    target = _APP.focus if (_APP.focus is not None and _APP.focus._alive and _APP.focus.winfo_toplevel() is tl_top) else tl_top
    ev = Event(target, keysym=keysym, char=char, state=_state_bits(mods), keycode=ord(char) if len(char) == 1 else 0, type='KeyPress')
    _APP.dirty = True
    if _fire(_best(target._bind, 'Key', keysym, mods), ev) == 'break':
        return
    target._event('key', ev)
    top = target.winfo_toplevel()
    if top is not None and top is not target:
        if _fire(_best(top._bind, 'Key', keysym, mods), ev) == 'break':
            return
    _fire(_best(_APP.all_bindings, 'Key', keysym, mods), ev)


def _mouse_chain_fire(w, seq, ev, kind):
    """Tk's order: the widget's item/tag bindings, the widget, its class behaviour, its toplevel, then bind_all."""
    if w is None:
        return
    ev.widget = w
    ev.x, ev.y = ev.x_root - w.x, ev.y_root - w.y
    if isinstance(w, Canvas):
        if w._item_event(kind, Event(w, ev.x, ev.y, x_root=ev.x_root, y_root=ev.y_root, num=ev.num, delta=ev.delta)) == 'break':
            return
    if isinstance(w, Text):
        if w._tag_event(kind, Event(w, ev.x, ev.y, x_root=ev.x_root, y_root=ev.y_root, num=ev.num, delta=ev.delta)) == 'break':
            return
    binds = w._bind.get(seq)
    if not binds and seq[0] == 'Button':
        binds = w._bind.get(('Button', '', frozenset()))
    if _fire(binds, ev) == 'break':
        return
    w._event(kind, ev)
    top = w.winfo_toplevel()
    if top is not None and top is not w:
        tb = top._bind.get(seq)
        if not tb and seq[0] == 'Button':
            tb = top._bind.get(('Button', '', frozenset()))
        ev.x, ev.y = ev.x_root - top.x, ev.y_root - top.y
        if _fire(tb, ev) == 'break':
            return
    _fire(_APP.all_bindings.get(seq), ev)


def _hover(x, y, ev):
    w = _hit(x, y)
    new = _chain(w)
    old = _APP.hover
    for o in old:
        if o not in new and o._alive:
            le = Event(o, x - o.x, y - o.y, x_root=x, y_root=y)
            _fire(o._bind.get(('Leave', '', frozenset())), le)
            o._event('leave', le)
            if isinstance(o, Canvas):
                o._item_event('leave', le)
            if isinstance(o, Text):
                o._tag_event('leave', le)
    for n in reversed(new):
        if n not in old:
            ee = Event(n, x - n.x, y - n.y, x_root=x, y_root=y)
            _fire(n._bind.get(('Enter', '', frozenset())), ee)
            n._event('enter', ee)
    if new != old:
        _APP.dirty = True
    _APP.hover = new
    cur = None
    for n in new:
        c = n.opts.get('cursor')
        if c:
            cur = c
            break
    want = pygame.SYSTEM_CURSOR_HAND if cur in ('hand2', 'hand1', 'pointinghand') else (pygame.SYSTEM_CURSOR_IBEAM if cur == 'xterm' else pygame.SYSTEM_CURSOR_ARROW)
    if want != _APP.cursor:
        _APP.cursor = want
        try:
            pygame.mouse.set_cursor(want)
        except Exception:
            pass
    return w


def _pos(e):
    if _APP.pos_reader is not None:
        p = _APP.pos_reader()
        if p is not None:
            return p
    return getattr(e, 'pos', _APP.mouse)


def _pump(block=False):
    for e in pygame.event.get():
        try:
            _one(e)
        except Exception:
            _report()


def _one(e):
    if True:
        if e.type != pygame.MOUSEMOTION:
            _APP.dirty = True
            if e.type in (pygame.MOUSEBUTTONDOWN, pygame.KEYDOWN, pygame.TEXTINPUT) and _APP.first_input:
                hooks, _APP.first_input = _APP.first_input, []
                for fn in hooks:
                    try:
                        fn()
                    except Exception as ex:
                        print('pgtk first input:', ex)
        if e.type == pygame.QUIT:
            if _APP.root is not None:
                fn = _APP.root._protocol.get('WM_DELETE_WINDOW')
                if fn:
                    fn()
                else:
                    _APP.root.destroy()
            return
        if e.type == pygame.VIDEORESIZE and not WEB and not _APP.fullscreen:
            _APP.size = (max(400, e.w), max(300, e.h))
            _APP.screen = pygame.display.get_surface()
            _APP.layout_dirty = True
            return
        if getattr(pygame, 'WINDOWSIZECHANGED', None) == e.type and not WEB:
            s = pygame.display.get_surface()
            if s is not None and s.get_size() != _APP.size:
                _APP.size = s.get_size()
                _APP.screen = s
                _APP.layout_dirty = True
            return
        if e.type == pygame.MOUSEMOTION:
            x, y = _pos(e)
            _APP.mouse = (x, y)
            if _APP.drag:
                tl, dx, dy = _APP.drag
                tl._pos = (x - dx, y - dy)
                _APP.layout_dirty = _APP.dirty = True
                return
            if _APP.popup is not None and _APP.popup.contains((x, y)):
                _APP.popup.motion((x, y))
                return
            if _APP.root is not None and _APP.root._menu is not None and isinstance(_APP.popup, _MenuPopup) and _APP.popup.parent is None \
                    and getattr(_APP.root._menu, '_bar_rect', pygame.Rect(0, 0, 0, 0)).collidepoint(x, y):
                for rect, en in _APP.root._menu._bar_items():
                    if rect.collidepoint(x, y) and en is not _APP.popup.entry and en['type'] == 'cascade':
                        _APP.popup = _MenuPopup(en['menu'], rect.x, rect.bottom, entry=en)
            if _APP.grab is not None and _APP.grab._alive and e.buttons[0]:
                g = _APP.grab
                ev = Event(g, x_root=x, y_root=y, x=x - g.x, y=y - g.y)
                _mouse_chain_fire(g, ('B1-Motion', '', frozenset()), ev, 'drag')
                g._event('motion', ev)
                return
            w = _hover(x, y, e)
            if w is not None and not isinstance(w, (Tk, Toplevel)) or isinstance(w, (Tk, Toplevel)):
                ev = Event(w, x_root=x, y_root=y)
                _mouse_chain_fire(w, ('Motion', '', frozenset()), ev, 'motion')
            return
        if e.type == pygame.MOUSEBUTTONDOWN and e.button in (1, 2, 3):
            x, y = _pos(e)
            _APP.mouse = (x, y)
            if _APP.popup is not None:
                if _APP.popup.contains((x, y)):
                    _APP.popup.click((x, y))
                    return
                _APP.popup = None
                if _APP.root._menu is not None and getattr(_APP.root._menu, '_bar_rect', pygame.Rect(0, 0, 0, 0)).collidepoint(x, y):
                    return
            if _APP.root is not None and _APP.root._menu is not None and getattr(_APP.root._menu, '_bar_rect', pygame.Rect(0, 0, 0, 0)).collidepoint(x, y):
                _APP.root._menu._bar_click((x, y))
                return
            w = _hover(x, y, e)
            if isinstance(w, Toplevel) and y < w.y:
                if e.button == 1:
                    if x >= w.frame.right - TITLE_H:
                        w._close()
                    else:
                        _APP.drag = (w, x - w.frame.x, y - w.frame.y)
                        w.lift()
                return
            if w is not None:
                tl = w.winfo_toplevel()
                if isinstance(tl, Toplevel) and _APP.toplevels[-1] is not tl:
                    tl.lift()
                now = time.time()
                double = e.button == 1 and _APP.last_click[1] is w and now - _APP.last_click[0] < 0.4
                _APP.last_click = (0 if double else now, w, (x, y))
                _APP.grab = w
                ev = Event(w, x_root=x, y_root=y, num=e.button)
                seq = ('Button', str(e.button), frozenset(['Double'])) if double else ('Button', str(e.button), frozenset())
                if double and not (w._bind.get(seq)):
                    seq = ('Button', str(e.button), frozenset())
                if e.button == 1:
                    _mouse_chain_fire(w, seq, ev, 'press')
                else:
                    _mouse_chain_fire(w, seq, ev, 'press3')
            return
        if e.type == pygame.MOUSEBUTTONUP and e.button in (1, 2, 3):
            x, y = _pos(e)
            if _APP.drag:
                _APP.drag = None
                return
            g = _APP.grab
            _APP.grab = None
            if g is not None and g._alive:
                ev = Event(g, x_root=x, y_root=y, num=e.button)
                _mouse_chain_fire(g, ('ButtonRelease', str(e.button), frozenset()), ev, 'release' if e.button == 1 else 'release3')
            _hover(x, y, e)
            return
        if e.type == pygame.MOUSEWHEEL:
            x, y = _APP.mouse
            if _APP.popup is not None and isinstance(_APP.popup, _ListPopup) and _APP.popup.contains((x, y)):
                _APP.popup.wheel(e.y)
                return
            w = _hit(x, y)
            if w is not None:
                ev = Event(w, x_root=x, y_root=y, delta=int(120 * e.y), num=4 if e.y > 0 else 5)
                _mouse_chain_fire(w, ('MouseWheel', '', frozenset()), ev, 'wheel')
                if not w._bind.get(('MouseWheel', '', frozenset())):
                    _mouse_chain_fire(w, ('Button', '4' if e.y > 0 else '5', frozenset()), Event(w, x_root=x, y_root=y, num=4 if e.y > 0 else 5), 'none')
            return
        if e.type == pygame.KEYDOWN:
            mods = _mods()
            if e.key in KEYSYMS and e.key != pygame.K_SPACE:
                ks = KEYSYMS[e.key]
                ch = {'Return': '\r', 'Tab': '\t', 'BackSpace': '\b', 'Escape': '\x1b', 'Delete': '\x7f'}.get(ks, '')
                if ks == 'Tab' and 'Shift' in mods:
                    ks = 'ISO_Left_Tab'
                _key(ks, ch)
            elif mods & {'Control', 'Alt'}:
                name = pygame.key.name(e.key)
                ks = {'=': 'equal', '-': 'minus', '+': 'plus', '[+]': 'plus', '[-]': 'minus', 'space': 'space'}.get(name, PUNCT.get(name, name))
                if 'Shift' in mods and ks == 'equal':
                    ks = 'plus'
                _APP.text_skip = 1
                _key(ks, '')
            return
        if e.type == pygame.TEXTINPUT:
            if _APP.text_skip:
                _APP.text_skip = 0
                return
            for ch in e.text:
                _key(PUNCT.get(ch, ch), ch)
            return


def _render():
    surf = _APP.screen
    if surf is None:
        return
    for tl in _APP.toplevels:
        if not tl._alive or getattr(tl, '_withdrawn', False):
            continue
        if isinstance(tl, Tk):
            surf.fill(colour(tl.opts.get('bg'), (240, 240, 240)))
            if tl._menu is not None and hasattr(tl._menu, '_bar_rect'):
                tl._menu._draw_bar(surf)
            clip = pygame.Rect(0, 0, _APP.size[0], _APP.size[1])
            for k in tl._visible_kids():
                _draw_tree(k, surf, clip)
            continue
        fr = getattr(tl, 'frame', None)
        if fr is None:
            continue
        sh = pygame.Surface(fr.size, pygame.SRCALPHA)
        sh.fill((0, 0, 0, 110))
        surf.blit(sh, (fr.x + 6, fr.y + 6))
        surf.fill(colour(tl.opts.get('bg'), (240, 240, 240)), pygame.Rect(tl.x, tl.y, tl.w, tl.h))
        if not tl._override:
            tb = pygame.Rect(fr.x, fr.y, fr.w, TITLE_H)
            active = tl is _APP.toplevels[-1]
            surf.fill((44, 54, 88) if active else (34, 40, 60), tb)
            f = pyfont(('Segoe UI', 9, 'bold'))
            surf.blit(f.render(tl._title, True, (232, 236, 246)), (tb.x + 10, tb.y + (TITLE_H - f.get_linesize()) // 2))
            xr = pygame.Rect(tb.right - TITLE_H, tb.y, TITLE_H, TITLE_H)
            hot = xr.collidepoint(_APP.mouse)
            if hot:
                surf.fill((196, 43, 28), xr)
            cx, cy = xr.center
            pygame.draw.line(surf, (240, 240, 245), (cx - 5, cy - 5), (cx + 5, cy + 5), 2)
            pygame.draw.line(surf, (240, 240, 245), (cx - 5, cy + 5), (cx + 5, cy - 5), 2)
        pygame.draw.rect(surf, (70, 84, 130), fr, 1)
        clip = pygame.Rect(tl.x, tl.y, tl.w, tl.h)
        tl._draw_border(surf, clip)
        for k in tl._visible_kids():
            _draw_tree(k, surf, clip)
    if _APP.popup is not None:
        _APP.popup.draw(surf)
    _APP.dirty = False


def _draw_tree(w, surf, clip):
    if not w._alive or getattr(w, '_hidden', False) or w.w <= 0 or w.h <= 0:
        return
    r = pygame.Rect(w.x, w.y, w.w, w.h).clip(clip)
    if r.w <= 0 or r.h <= 0:
        return
    w._draw(surf, r)
    for k in w._visible_kids():
        _draw_tree(k, surf, r)


_APP.blink = 0


def step():
    """One turn of the loop: events, timers, layout, drawing. The PC calls it from mainloop(); a browser from its async loop."""
    _ensure_display()
    _pump()
    now = _now_ms()
    due = sorted(((t, aid) for aid, (t, fn, a) in list(_APP.afters.items()) if t <= now), key=lambda p: p[0])   # a worker thread may add one
    for t, aid in due[:200]:
        item = _APP.afters.pop(aid, None)
        if item is None:
            continue
        try:
            item[1](*item[2])
        except Exception:
            _report()
        _APP.dirty = True
    _layout_all()
    if isinstance(_APP.focus, Entry) and int(now / 500) != _APP.blink:
        _APP.blink = int(now / 500)
        _APP.dirty = True
    if _APP.dirty and _APP.screen is not None:
        _render()
        try:
            pygame.display.flip()
        except Exception:
            pass


def mainloop(n=0):
    if _APP.root is not None:
        _APP.root.mainloop()


def getint(v):
    return int(v)


def getdouble(v):
    return float(v)


def getboolean(v):
    return _true(v)


def image_names():
    return ()


def _default_root():
    return _APP.root


for _cls in list(globals().values()):
    if isinstance(_cls, type) and issubclass(_cls, Misc) and '_req' in _cls.__dict__ and not getattr(_cls.__dict__['_req'], '_memo', False):
        _cls._req = _memo_req(_cls.__dict__['_req'])


# ---------------------------------------------------------------------------------------------- install as "tkinter"
Widget = Misc
Wm = Misc
BaseWidget = Misc
CallWrapper = object
_tkinter = types.ModuleType('_tkinter')
_tkinter.TclError = TclError
TkVersion = 8.6
TclVersion = 8.6
END, INSERT, CURRENT, SEL, SEL_FIRST, SEL_LAST, ANCHOR, ACTIVE, ALL = 'end', 'insert', 'current', 'sel', 'sel.first', 'sel.last', 'anchor', 'active', 'all'
LEFT, RIGHT, TOP, BOTTOM, BOTH, X, Y, NONE, CENTER = 'left', 'right', 'top', 'bottom', 'both', 'x', 'y', 'none', 'center'
N, S, E, W, NW, NE, SW, SE, NS, EW, NSEW = 'n', 's', 'e', 'w', 'nw', 'ne', 'sw', 'se', 'ns', 'ew', 'nsew'
HORIZONTAL, VERTICAL, NORMAL, DISABLED, HIDDEN, READONLY = 'horizontal', 'vertical', 'normal', 'disabled', 'hidden', 'readonly'
RAISED, SUNKEN, FLAT, GROOVE, RIDGE, SOLID = 'raised', 'sunken', 'flat', 'groove', 'ridge', 'solid'
WORD, CHAR, YES, NO, TRUE, FALSE, ON, OFF = 'word', 'char', 1, 0, 1, 0, 1, 0
BROWSE, SINGLE, MULTIPLE, EXTENDED = 'browse', 'single', 'multiple', 'extended'
MOVETO, SCROLL, UNITS, PAGES = 'moveto', 'scroll', 'units', 'pages'
ARC, CHORD, PIESLICE, FIRST, LAST, BUTT, ROUND, PROJECTING, BEVEL, MITER = 'arc', 'chord', 'pieslice', 'first', 'last', 'butt', 'round', 'projecting', 'bevel', 'miter'


def install():
    """Make 'import tkinter' (and its submodules) give this module. Call before the game's window code is imported."""
    me = sys.modules[__name__]
    font = types.ModuleType('tkinter.font')
    font.Font, font.families, font.nametofont, font.NORMAL, font.BOLD, font.ITALIC, font.ROMAN = Font, families, nametofont, 'normal', 'bold', 'italic', 'roman'
    ttk = types.ModuleType('tkinter.ttk')
    ttk.Style = _Style
    ttk.Combobox, ttk.Notebook, ttk.Progressbar, ttk.Separator, ttk.Treeview = Combobox, Notebook, Progressbar, Separator, Treeview
    for name, base in (('Frame', Frame), ('Label', Label), ('Button', Button), ('Checkbutton', Checkbutton), ('Radiobutton', Radiobutton),
                       ('Entry', Entry), ('Scrollbar', Scrollbar), ('Scale', Scale), ('LabelFrame', LabelFrame), ('Labelframe', LabelFrame),
                       ('Spinbox', Spinbox), ('Menubutton', Button), ('Sizegrip', Frame), ('PanedWindow', Frame), ('Panedwindow', Frame)):
        setattr(ttk, name, _ttk_wrap(base, name))
    sc = types.ModuleType('tkinter.scrolledtext')

    class ScrolledText(Text):
        pass
    sc.ScrolledText = ScrolledText
    cc = types.ModuleType('tkinter.colorchooser')
    cc.askcolor = lambda *a, **kw: (None, None)
    con = types.ModuleType('tkinter.constants')
    for k in dir(me):
        if k.isupper():
            setattr(con, k, getattr(me, k))
    mb, fd, sd = _mb(), _fd(), _sd()
    me.messagebox, me.font, me.ttk, me.filedialog, me.simpledialog, me.scrolledtext, me.colorchooser, me.constants = mb, font, ttk, fd, sd, sc, cc, con
    me.PanedWindow = Frame
    me.Menubutton = Button
    me.OptionMenu = lambda master, variable, value, *values, **kw: Combobox(master, values=(value,) + values, textvariable=variable, state='readonly')
    sys.modules.update({'tkinter': me, 'tkinter.font': font, 'tkinter.ttk': ttk, 'tkinter.messagebox': mb, 'tkinter.filedialog': fd,
                        'tkinter.simpledialog': sd, 'tkinter.scrolledtext': sc, 'tkinter.colorchooser': cc, 'tkinter.constants': con,
                        '_tkinter': _tkinter})
    return me


def web_safe():
    """In a browser there are no threads: a thread that would watch or wait in the background simply does not start."""
    import threading
    if WEB:
        threading.Thread.start = lambda self: None

# RADFALL: the Card Game - browser build (pygbag). The same game files as the PC: view/play.py (the old table) and
# view/table2.py (the Arena table) are not changed. This file only does what a page needs:
#   - the two tables' own loops, read from their files and made to yield to the browser once a frame;
#   - the Arena table opens first (Michael, Dec 28 2026); each table's own button still leads to the other, and the page remembers;
#   - kept games, the story, the wall, settings and your own decks live in this browser's storage and come back on the next visit;
#   - the mouse is read from the page in the canvas's own pixels (the page scales the canvas);
#   - the built-in letters are a hair wider in a browser than on a PC, so each size steps down until its words are no wider.
import asyncio, json, os, re, sys, traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'view'))
SAVES = os.path.join(HERE, 'saves')
os.environ['RADFALL_SAVES'] = SAVES
sys.argv = [os.path.join(HERE, 'view', 'play.py')]

import pygame
import websave

try:
    import wave                              # the Arena table's sound file asks for it; a browser's Python has none
except ImportError:
    import struct, types

    class _WavOut(object):
        """The little of `wave` the game uses: one PCM file written into a buffer."""
        def __init__(self, f):
            self.f, self.ch, self.width, self.rate, self.data = f, 1, 2, 22050, bytearray()

        def setnchannels(self, n): self.ch = n
        def setsampwidth(self, n): self.width = n
        def setframerate(self, n): self.rate = int(n)
        def writeframes(self, b): self.data.extend(b)
        writeframesraw = writeframes

        def close(self):
            if self.f is None:
                return
            n, f = len(self.data), self.f
            f.write(b'RIFF' + struct.pack('<I', 36 + n) + b'WAVEfmt ' + struct.pack(
                '<IHHIIHH', 16, 1, self.ch, self.rate, self.rate * self.ch * self.width, self.ch * self.width, self.width * 8)
                + b'data' + struct.pack('<I', n) + bytes(self.data))
            self.f = None

        def __enter__(self): return self
        def __exit__(self, *a): self.close()

    def _wav_open(f, mode='wb'):
        if 'w' not in mode:
            raise OSError('this page can only write sound files')
        return _WavOut(open(f, 'wb') if isinstance(f, str) else f)

    wave = types.ModuleType('wave')
    wave.open, wave.Error = _wav_open, OSError
    sys.modules['wave'] = wave

SIZE = (1920, 1080)                          # the Arena table's own size, so it is drawn once and not scaled again
KEY = 'radfallcards'
DECKS = os.path.join(HERE, 'radfall', 'data', 'decks')

try:
    import platform
    WIN = platform.window
    WIN.eval("""(function(){
      function hook(){
        const c = document.querySelector('canvas');
        if (!c) { setTimeout(hook, 200); return; }
        function h(e){ const r = c.getBoundingClientRect();
          window.__rfm = [Math.round((e.clientX - r.left) * c.width / r.width), Math.round((e.clientY - r.top) * c.height / r.height)]; }
        ['mousedown','mousemove','mouseup'].forEach(function(t){ c.addEventListener(t, h, true); });
      }
      hook();
      window.__shift = false;
      ['keydown','keyup'].forEach(function(t){ window.addEventListener(t, function(e){ window.__shift = !!e.shiftKey; }, true); });
    })()""")
except Exception as e:                       # not in a browser: the game's own mouse
    WIN = None
    print('web mouse: off', e)


# ---------------------------------------------------------------- what the player keeps
def _mine():
    """Every file the game wrote for this player: {name: text}. saves/*.json(.bak) and data/decks/my_*.json(.bak)."""
    out = {}
    for tag, top, want in (('s', SAVES, lambda n: True), ('d', DECKS, lambda n: n.startswith('my_'))):
        try:
            names = os.listdir(top)
        except OSError:
            continue
        for n in names:
            if not (n.endswith('.json') or n.endswith('.bak')) or not want(n):
                continue
            try:
                with open(os.path.join(top, n), encoding='utf-8') as f:
                    out[tag + '/' + n] = f.read()
            except (OSError, UnicodeDecodeError):
                pass
    return out


def bring_back():
    """Before the game looks for them: the files this browser kept go back where the game wrote them."""
    kept = websave.get(KEY + ':files')
    if not isinstance(kept, dict):
        return 0
    n = 0
    for name, text in kept.items():
        tag, _, base = str(name).partition('/')
        top = {'s': SAVES, 'd': DECKS}.get(tag)
        if top is None or not base or '/' in base or '\\' in base or base.startswith('.') or not isinstance(text, str):
            continue
        if tag == 'd' and not base.startswith('my_'):
            continue
        try:
            os.makedirs(top, exist_ok=True)
            with open(os.path.join(top, base), 'w', encoding='utf-8') as f:
                f.write(text)
            n += 1
        except OSError:
            pass
    return n


class Keeper(object):
    """Looks about once a second; when a file of the player's changed or went, the browser's copy follows."""
    def __init__(self):
        self.seen, self.n, self.full = None, 0, False

    def stamp(self):
        got = []
        for top, want in ((SAVES, lambda n: True), (DECKS, lambda n: n.startswith('my_'))):
            try:
                for n in os.listdir(top):
                    if (n.endswith('.json') or n.endswith('.bak')) and want(n):
                        st = os.stat(os.path.join(top, n))
                        got.append((top, n, st.st_mtime, st.st_size))
            except OSError:
                pass
        return sorted(got)

    def tick(self, now=False):
        self.n += 1
        if not now and self.n % 30:
            return
        s = self.stamp()
        if s == self.seen:
            return
        self.seen = s
        self.full = not websave.put(KEY + ':files', _mine()) and websave.ok()


KEEP = Keeper()


# ---------------------------------------------------------------- letters
_PC = dict(zip(range(8, 100), (185, 231, 231, 259, 289, 289, 361, 385, 416, 416, 444, 492, 492, 541, 550, 550, 596, 628, 628, 675, 723, 723, 754, 801, 809, 809, 860, 907, 907, 935, 965, 965, 1037, 1061, 1061, 1092, 1119, 1119, 1167, 1216, 1225, 1225, 1271, 1304, 1304, 1351, 1399, 1399, 1430, 1477, 1477, 1485, 1535, 1535, 1582, 1610, 1640, 1640, 1710, 1737, 1737, 1768, 1795, 1795, 1843, 1892, 1892, 1901, 1947, 1947, 1979, 2026, 2074, 2074, 2105, 2152, 2152, 2161, 2211, 2211, 2258, 2286, 2286, 2316, 2386, 2386, 2412, 2443, 2470, 2470, 2518, 2567,)))   # how wide the PC's built-in letters draw one fixed line, size by size (pygame 2.6.1)
_LINE = "The quick brown fox jumps over 13 lazy dogs: Citadel, Stockpile, Reckoning."
_Font, _fit = pygame.font.Font, {}


def _size_for(size):
    """The largest size, not above the one asked for, whose words are no wider here than on the PC."""
    if size not in _fit:
        t = size
        want = _PC.get(size)
        if want is not None:
            while t > 8 and _Font(None, t).size(_LINE)[0] > want * 1.005:
                t -= 1
        _fit[size] = t
    return _fit[size]


def Font(name=None, size=20):
    if name is None and isinstance(size, int):
        return _Font(None, _size_for(size))
    return _Font(name, size)


# ---------------------------------------------------------------- mouse and keys from the page
_get_pos, _get = pygame.mouse.get_pos, pygame.event.get
PEND = []


def page_pos():
    try:
        p = WIN.__rfm
        return (int(p[0]), int(p[1]))
    except Exception:
        return None


def page_shift():
    try:
        return bool(WIN.__shift)
    except Exception:
        return False


def fix(ev):
    if WIN is not None and ev.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION):
        p = page_pos()
        if p:
            d = dict(ev.dict)
            d['pos'] = p
            return pygame.event.Event(ev.type, d)
    if ev.type == pygame.KEYDOWN and getattr(ev, 'unicode', '') and WIN is not None:
        ch = ev.unicode
        if ch.isalpha() and (getattr(ev, 'mod', 0) & pygame.KMOD_SHIFT or pygame.key.get_mods() & pygame.KMOD_SHIFT or page_shift()):
            ch = ch.upper()
        PEND.append(ch.lower())
        del PEND[:-8]
        if ch != ev.unicode:
            d = dict(ev.dict); d['unicode'] = ch
            return pygame.event.Event(pygame.KEYDOWN, d)
        return ev
    if ev.type == pygame.TEXTINPUT and ev.text and ev.text[0].lower() in PEND:
        PEND.remove(ev.text[0].lower())
        return None
    if ev.type == pygame.TEXTINPUT and ev.text and WIN is not None:
        ch = ev.text[0]
        try:
            k = pygame.key.key_code(ch.lower()) if ch.isalnum() else ord(ch)
        except Exception:
            k = ord(ch)
        return pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode=ch, scancode=0)
    if ev.type == pygame.KEYDOWN and not getattr(ev, 'unicode', '') and 32 <= getattr(ev, 'key', 0) < 127 and WIN is not None:
        return None                                      # its TEXTINPUT twin brings it, with the character
    return ev


def events(*a, **k):
    """What the tables read. A page has no window to close, to resize or to make full screen: those never reach the game."""
    out = []
    for ev in _get(*a, **k):
        if ev.type in (pygame.QUIT, pygame.VIDEORESIZE) or (ev.type == pygame.KEYDOWN and ev.key == pygame.K_F11):
            continue
        ev = fix(ev)
        if ev is not None:
            out.append(ev)
    return out


# ---------------------------------------------------------------- the tables' own loops, yielding
def yielding(module, cls, after):
    """cls.loop as the file has it, as an async method cls.aloop: one line added, after the line that holds `after`."""
    path = module.__file__
    with open(path, encoding='utf-8') as f:
        text = f.read()
    at = re.search(r'\nclass %s\b' % cls.__name__, text).start()
    a = text.index('\n    def loop(self):', at) + 1
    m = re.search(r'\n(?=    \S|\S)', text[a + 10:])
    body = text[a:a + 10 + m.start()] if m else text[a:]
    lines = [l[4:] if l.strip() else '' for l in body.split('\n')]
    assert lines[0] == 'def loop(self):', lines[0]
    lines[0] = 'async def aloop(self):'
    hit = [i for i, l in enumerate(lines) if after in l]
    assert len(hit) == 1, (cls.__name__, after, len(hit))
    pad = lines[hit[0]][:len(lines[hit[0]]) - len(lines[hit[0]].lstrip())]
    if lines[hit[0]].rstrip().endswith(':'):
        pad += '    '
    lines.insert(hit[0] + 1, pad + 'await __import__("asyncio").sleep(0)')
    box = {}
    exec(compile('\n'.join(lines), path + ' (loop, for the page)', 'exec'), module.__dict__, box)
    cls.aloop = box['aloop']


_flip = pygame.display.flip


def notice(lines):
    """A plain page of words when a table cannot open or stops: the page stays, and says so."""
    s = pygame.display.get_surface() or _set_mode(SIZE)
    s.fill((26, 28, 30))
    f, y = _Font(None, 44), 380
    for l in lines:
        img = f.render(l, True, (242, 236, 222))
        s.blit(img, ((s.get_width() - img.get_width()) // 2, y))
        y += 60
    _flip()


def flip():
    KEEP.tick()
    _flip()


_set_mode = pygame.display.set_mode


def set_mode(*a, **k):
    """A page has one canvas, and it stays the size it is: full screen and a resized window are the browser's own business
    (the table has a full-screen switch, and a second canvas would lose the page)."""
    s = pygame.display.get_surface()
    return s if s is not None and s.get_size() == SIZE else _set_mode(SIZE)


async def main():
    pygame.init()
    back = bring_back()
    pygame.font.Font = Font
    pygame.event.get = events
    pygame.mouse.get_pos = lambda: page_pos() or _get_pos()
    pygame.display.flip = flip
    pygame.display.set_mode = set_mode
    pygame.display.set_mode(SIZE)
    notice(['RADFALL: the Card Game', 'Setting the table...'])
    await asyncio.sleep(0)
    try:
        import play as V
        import table2 as T2
        V.first_size = lambda: SIZE
        T2.fit_window_size = lambda *a, **k: SIZE
        yielding(V, V.App, 'self.clock.tick(')
        yielding(T2, T2.Table2App, 'while not self.switch:')
    except Exception as e:
        traceback.print_exc()
        notice(['The game could not start in this browser. It is our fault, not yours.',
                '%s: %s' % (type(e).__name__, str(e)[:70]), 'Please tell us: mtkinsac@gmail.com'])
        while True:
            await asyncio.sleep(1)
    arena = websave.get(KEY + ':table') != 'old'
    trips = 0
    print('RADFALL cards on a page: %d kept files brought back; the %s table opens' % (back, 'Arena' if arena else 'old'))
    while True:
        app = None
        try:
            app = T2.Table2App() if arena else V.App()
            await asyncio.sleep(0)
            await app.aloop()
            trips = 0
        except Exception:
            traceback.print_exc()
            trips += 1
            try:
                if app is not None:
                    app.keep()
            except Exception:
                pass
            KEEP.tick(now=True)
            notice(['The game stopped with an error. It is ours, not yours.', 'Your game was kept up to your last choice.',
                    'Click or press a key to go back to the table.' if trips < 3 else 'Please load the page again.'])
            while True:
                await asyncio.sleep(0.05)
                if trips < 3 and any(ev.type in (pygame.MOUSEBUTTONDOWN, pygame.KEYDOWN) for ev in events()):
                    break
            continue
        KEEP.tick(now=True)
        if getattr(app, 'switch', False):
            arena = not arena
            websave.put(KEY + ':table', 'arena' if arena else 'old')
        await asyncio.sleep(0)


asyncio.run(main())

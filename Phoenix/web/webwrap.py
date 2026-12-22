# webwrap.py - shared browser wrapper for Dragon Lair pygame games (WEB-00 + P0_GEM-530).
import asyncio
import pygame
import websave

try:
    import platform
    WIN = platform.window
    WIN.eval("""(function(){
        function hook(){
            const c = document.querySelector('canvas');
            if (!c) { setTimeout(hook, 200); return; }
            function h(e){ const r = c.getBoundingClientRect();
                window.__nlm = [Math.round((e.clientX - r.left) * c.width / r.width), Math.round((e.clientY - r.top) * c.height / r.height)]; }
            ['mousedown','mousemove','mouseup'].forEach(function(t){ c.addEventListener(t, h, true); });
        }
        hook();
        window.__shift = false;
        ['keydown','keyup'].forEach(function(t){ window.addEventListener(t, function(e){ window.__shift = !!e.shiftKey; }, true); });
    })()""")
except Exception:
    WIN = None

_get_pos = pygame.mouse.get_pos
PEND = []


def page_shift():
    try:
        return bool(WIN.__shift)
    except Exception:
        return False


def page_pos():
    try:
        p = WIN.__nlm
        return (int(p[0]), int(p[1]))
    except Exception:
        return None


pygame.mouse.get_pos = lambda: page_pos() or _get_pos()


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
            d = dict(ev.dict)
            d['unicode'] = ch
            return pygame.event.Event(pygame.KEYDOWN, d)
        return ev
    if ev.type == pygame.TEXTINPUT and ev.text and ev.text[0].lower() in PEND:
        PEND.remove(ev.text[0].lower())
        return pygame.event.Event(pygame.NOEVENT)
    if ev.type == pygame.TEXTINPUT and ev.text:
        ch = ev.text[0]
        try:
            k = pygame.key.key_code(ch.lower()) if ch.isalnum() else ord(ch)
        except Exception:
            k = ord(ch)
        return pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode=ch, scancode=0)
    if ev.type == pygame.KEYDOWN and not getattr(ev, 'unicode', '') and 32 <= getattr(ev, 'key', 0) < 127 and WIN is not None:
        return pygame.event.Event(pygame.NOEVENT)
    return ev


def setup(title, key, filename, size, make, snapshot, restore, keys=(), bar_y=6, needs_enter=None):
    pygame.init()
    pygame.display.set_caption(title)
    screen = pygame.display.set_mode(size)
    v = make(screen)
    bar = websave.Bar(pygame, size[0], keys=keys, y=bar_y)
    ne_cb = (lambda: bool(needs_enter(v))) if callable(needs_enter) else None
    keeper = websave.Keeper(key, filename, lambda: snapshot(v), lambda obj: restore(v, obj), bar, needs_enter=ne_cb)
    keeper.start()
    _flip = pygame.display.flip

    def flip():
        keeper.tick()
        bar.draw(screen)
        _flip()
    pygame.display.flip = flip
    return screen, v, keeper


async def loop(v, keeper, handle, tick=None, draw=None, fps=30):
    clock = pygame.time.Clock()
    while True:
        for ev in pygame.event.get():
            ev = fix(ev)
            if ev.type == pygame.QUIT:
                continue
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and keeper.click(ev.pos):
                continue
            handle(v, ev)
            if ev.type in (pygame.MOUSEBUTTONDOWN, pygame.KEYDOWN):
                keeper.moved()
        if tick:
            tick(v, clock.get_time() / 1000.0)
        if draw:
            draw(v)
        pygame.display.flip()
        clock.tick(fps)
        await asyncio.sleep(0)


def run(title, key, filename, size, make, handle, snapshot, restore, tick=None, draw=None, keys=(), fps=30, bar_y=6, needs_enter=None):
    screen, v, keeper = setup(title, key, filename, size, make, snapshot, restore, keys, bar_y, needs_enter=needs_enter)
    asyncio.run(loop(v, keeper, handle, tick, draw, fps))

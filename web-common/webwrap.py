# webwrap.py - the one browser wrapper for every Dragon Lair pygame game (WEB-00, Doc 12-09).
# The PC game is the master. A game's web/main.py only says how to make its view and how to save it:
#
#     import webwrap
#     from phoenix import game
#     import play
#     webwrap.run('Children of the Rift', 'phoenix', 'ChildrenOfTheRift-save.json', (play.W, play.H),
#                 make=lambda screen: play.View(screen, game.new_game()),
#                 handle=lambda v, ev: play.handle(v, ev),
#                 tick=lambda v, dt: v.tick(dt), draw=lambda v: v.draw(),
#                 snapshot=lambda v: {'St': v.st}, restore=lambda v, obj: v.st.update(obj['St']),
#                 keys=(('Type', 0), ('Log', pygame.K_l)))
#
# What it does for every game, so no game does it by hand again:
#   - the async loop pygbag needs (yields to the browser each frame);
#   - the mouse read from the page, in the canvas's own pixels (a scaled canvas sent clicks to the wrong place);
#   - typing: a browser letter comes as TEXTINPUT, Shift is read from the page, each key lands once;
#   - saves in the browser after every move, and the Menu / Save file / Load file / New game bar (websave.py);
#   - Esc never ends the page (AH-06): only the PC window quits.
import traceback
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
except Exception as e:                                   # not in a browser (a test): the game's own mouse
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
    """One event as the PC game expects it: the page's mouse position, one KEYDOWN per typed key, Shift honoured."""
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


def setup(title, key, filename, size, make, snapshot, restore, keys=(), bar_y=6):
    """Make the screen, the view, the bar and the keeper; restore a saved game. Returns (screen, view, keeper)."""
    pygame.init()
    pygame.display.set_caption(title)
    screen = pygame.display.set_mode(size)
    v = make(screen)
    bar = websave.Bar(pygame, size[0], keys=keys, y=bar_y)
    keeper = websave.Keeper(key, filename, lambda: snapshot(v), lambda obj: restore(v, obj), bar)
    keeper.start()
    _flip = pygame.display.flip

    def flip():
        keeper.tick()
        bar.draw(screen)
        _flip()
    pygame.display.flip = flip
    return screen, v, keeper


async def loop(v, keeper, handle, tick=None, draw=None, fps=30):
    """One frame after another. A step that cannot be shown does not stop the page: the game goes back to the last one that could."""
    clock = pygame.time.Clock()
    good, trips = keeper.snapshot(), 0
    while True:
        try:
            acted = False
            for ev in pygame.event.get():
                ev = fix(ev)
                if ev.type == pygame.QUIT:
                    continue                                   # a page cannot quit
                if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and keeper.click(ev.pos):
                    continue
                handle(v, ev)                                  # Esc's False ends the PC window, never the page (AH-06)
                if ev.type in (pygame.MOUSEBUTTONDOWN, pygame.KEYDOWN):
                    acted = True
            if tick:
                tick(v, clock.get_time() / 1000.0)
            if draw:
                draw(v)
            if acted:                                          # it drew, so it may be saved
                keeper.moved()
                good = keeper.snapshot() or good
            pygame.display.flip()
            trips = 0
        except Exception:
            traceback.print_exc()
            trips += 1
            keeper.dirty = False
            if good is None or trips > 2:                      # nothing good to go back to: a copy is kept, and a fresh start
                if good is not None:
                    websave.put(keeper.key + ':bad', good)
                websave.clear(keeper.key)
                keeper.bar.say('That game could not go on. A copy is kept; here is a new one.', 300)
                websave.reload_page()
                good, trips = None, 0
            else:
                keeper.restore(good)
                websave.put(keeper.key, good)
                keeper.bar.say('That step did not work. Your game is back where it was.', 300)
        clock.tick(fps)
        await asyncio.sleep(0)


def run(title, key, filename, size, make, handle, snapshot, restore, tick=None, draw=None, keys=(), fps=30, bar_y=6):
    screen, v, keeper = setup(title, key, filename, size, make, snapshot, restore, keys, bar_y)
    asyncio.run(loop(v, keeper, handle, tick, draw, fps))

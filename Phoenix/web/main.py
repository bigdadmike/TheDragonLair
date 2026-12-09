# Children of the Rift - browser build (pygbag). Same game as view/play.py; the loop yields to the browser each frame.
# PX-50 (Doc 12-09): saves in the browser, typed dice, the Menu/Save/Load/New bar, as the other five games.
# Doc 12-08: the page scales the canvas, and clicks landed on the wrong tile. The mouse is read from the page here,
# in the canvas's own pixels, and handed to the game as if pygame had said it.
import asyncio, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'view'))
import pygame
import json, tempfile
import play
import websave
from phoenix import game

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
except Exception as e:                       # not in a browser: the game's own mouse
    WIN = None
    print('web mouse: off', e)

_get_pos = pygame.mouse.get_pos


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


def mouse_pos():
    return page_pos() or _get_pos()


pygame.mouse.get_pos = mouse_pos
SHOWN = [0]


PEND = []


def fix(ev):
    if WIN is not None and ev.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION):
        p = page_pos()
        if p:
            if ev.type == pygame.MOUSEBUTTONDOWN and SHOWN[0] < 5:
                SHOWN[0] += 1
                print('web mouse: pygame said %s, the page says %s' % (ev.pos, p))
            d = dict(ev.dict)
            d['pos'] = p
            return pygame.event.Event(ev.type, d)
    if ev.type == pygame.KEYDOWN and getattr(ev, 'unicode', '') and WIN is not None:
        ch = ev.unicode
        if ch.isalpha() and (getattr(ev, 'mod', 0) & pygame.KMOD_SHIFT or pygame.key.get_mods() & pygame.KMOD_SHIFT or page_shift()):
            ch = ch.upper()                              # the browser hands the letter over lower-case even with Shift held
        PEND.append(ch.lower())                          # Doc 12-08: a KEYDOWN that already has its letter; its TEXTINPUT twin is dropped
        del PEND[:-8]
        if ch != ev.unicode:
            d = dict(ev.dict); d['unicode'] = ch
            return pygame.event.Event(pygame.KEYDOWN, d)
        return ev
    if ev.type == pygame.TEXTINPUT and ev.text and ev.text[0].lower() in PEND:
        PEND.remove(ev.text[0].lower())
        return pygame.event.Event(pygame.NOEVENT)
    if ev.type == pygame.TEXTINPUT and ev.text:          # Doc 12-08 (owner 16:18 "did not accept key presses"): in the browser a letter
        ch = ev.text[0]                                  # comes as TEXTINPUT, and its KEYDOWN carries no character: the game reads KEYDOWN
        try:
            k = pygame.key.key_code(ch.lower()) if ch.isalnum() else ord(ch)
        except Exception:
            k = ord(ch)
        return pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode=ch, scancode=0)
    if ev.type == pygame.KEYDOWN and not getattr(ev, 'unicode', '') and 32 <= getattr(ev, 'key', 0) < 127 and WIN is not None:
        return pygame.event.Event(pygame.NOEVENT)        # its TEXTINPUT twin brings it, with the character
    return ev


play.SAVE = os.path.join(tempfile.gettempdir(), 'phoenix_web.json')     # F5/F9 still work, in the page's own disk


async def main():
    pygame.init()
    pygame.display.set_caption('Children of the Rift')
    screen = pygame.display.set_mode((play.W, play.H))
    v = play.View(screen, game.new_game())

    def snapshot():
        return json.loads(json.dumps({'St': v.st, 'Log': v.log[-300:]}))   # the state is plain data; the copy keeps a half-made move out

    def restore(obj):
        st = obj['St'] if isinstance(obj, dict) and 'St' in obj else obj
        v.st.clear()
        v.st.update(st)
        v.log = list(obj.get('Log', [])) if isinstance(obj, dict) else []
        v.log.append('Welcome back. The Rift kept your place.')
        v.cut_t = 0.0

    bar = websave.Bar(pygame, play.W, keys=(('Type', 0), ('Log', pygame.K_l)))
    keeper = websave.Keeper('phoenix', 'ChildrenOfTheRift-save.json', snapshot, restore, bar)
    keeper.start()
    _flip = pygame.display.flip

    def flip():
        keeper.tick()
        bar.draw(screen)
        _flip()
    pygame.display.flip = flip
    clock = pygame.time.Clock()
    run = True
    while run:
        for ev in pygame.event.get():
            ev = fix(ev)
            if ev.type == pygame.QUIT:
                run = False
                continue
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and keeper.click(ev.pos):
                continue
            play.handle(v, ev)                # AH-06 (Gandor): a page cannot quit; Esc's False ends the PC window, never the browser loop
            if ev.type in (pygame.MOUSEBUTTONDOWN, pygame.KEYDOWN):
                keeper.moved()
        v.tick(clock.get_time() / 1000.0)
        v.draw()
        pygame.display.flip()
        clock.tick(30)
        await asyncio.sleep(0)


asyncio.run(main())

# Ninth Lamp - browser build (pygbag). Same game as view/play.py; the loop yields to the browser each frame.
# Doc 12-08: the page scales the canvas, and clicks landed on the wrong tile. The mouse is read from the page here,
# in the canvas's own pixels, and handed to the game as if pygame had said it.
import asyncio, os, sys, traceback
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'view'))
import pygame
import json, tempfile
import play
import websave
from ninthlamp import looks, saves, world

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


play.SAVE = os.path.join(tempfile.gettempdir(), 'ninthlamp_web.json')
play.KEYS_LINE = play.WEB_KEYS_LINE          # GEM-525: no F5, F9 or "Esc quit" on a page


async def main():
    pygame.init()
    pygame.display.set_caption('The Ninth Lamp')
    screen = pygame.display.set_mode((play.W, play.H))
    v = play.View(screen, world.World())
    v.setup = looks.new_setup()

    def snapshot():
        if v.setup is not None or not saves.can_keep(v.w):
            return None                                   # still making the company, mid-fight or at the price: the last calm moment stays
        play.save(v.w)
        with open(play.SAVE, encoding='utf-8') as h:
            return json.load(h)

    def draw_only():
        """One frame, not shown and not saved: does this game draw?"""
        flip_now, pygame.display.flip = pygame.display.flip, lambda: None
        try:
            v.draw()
        finally:
            pygame.display.flip = flip_now

    def restore(obj):
        """GEM-525: the save goes into a new world and is drawn there first; if it cannot be, the running game is untouched."""
        if not isinstance(obj, dict) or not isinstance(obj.get('party'), list) or not obj['party'] or 'map_id' not in obj:
            raise ValueError('not a Ninth Lamp save')
        kept, style = dict(v.__dict__), play.rules.STYLE
        try:
            with open(play.SAVE, 'w', encoding='utf-8') as h:
                json.dump(obj, h)
            nw = world.World()
            play.load(nw)
            if not (0 <= nw.y < len(nw.m(nw.map_id)['Rows']) and 0 <= nw.x < len(nw.m(nw.map_id)['Rows'][nw.y])):
                raise ValueError('that place is off the map')
            v.w, v.setup, v.journal_open, v.life_open, v.ask_die, v.typed = nw, None, False, None, None, ''
            v.stop_walk()
            draw_only()
            v.life_open = 0                                   # the company's pages read what the map does not
            draw_only()
            v.life_open, v.journal_open = None, True
            draw_only()
            v.journal_open = False
        except Exception:
            v.__dict__.clear()
            v.__dict__.update(kept)
            play.rules.STYLE = style
            raise
        v.say(['Welcome back. The lamp is where you left it.'])

    bar = websave.Bar(pygame, play.W, keys=(('Type', 0), ('Talk', pygame.K_t), ('Journal', pygame.K_j), ('Lives', pygame.K_l)))
    keeper = websave.Keeper('ninthlamp', 'NinthLamp-save.json', snapshot, restore, bar)
    keeper.start()
    _flip = pygame.display.flip

    def flip():
        keeper.tick()
        bar.draw(screen)
        _flip()
    pygame.display.flip = flip
    clock = pygame.time.Clock()
    good, trips = snapshot(), 0                               # the last calm moment that drew
    where = lambda: (getattr(v.w, 'map_id', None), getattr(v.w, 'x', None), getattr(v.w, 'y', None))
    while True:
        try:
            acted = False
            for ev in pygame.event.get():
                ev = fix(ev)
                if ev.type == pygame.QUIT or (ev.type == pygame.KEYDOWN and ev.key in (pygame.K_F5, pygame.K_F9)):
                    continue                                  # the PC's file keys: the page keeps the game itself
                if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and keeper.click(ev.pos):
                    continue
                play.handle(v, v.w, ev)                       # GEM-525: Esc says "quit" to the PC window; a page has nothing to quit to
                acted = acted or ev.type in (pygame.MOUSEBUTTONDOWN, pygame.KEYDOWN)
            at = where()
            v.walk_tick()
            acted = acted or where() != at                    # NL-05 (NetRunner): a clicked walk steps over many frames; save where it ends
            if acted:
                draw_only()                                   # it draws, so it may be saved
                keeper.moved()
                good = snapshot() or good
            v.draw()
            trips = 0
        except Exception:                                     # GEM-525: a step that cannot be shown does not stop the page
            traceback.print_exc()
            trips += 1
            keeper.dirty = False
            try:
                if good is None or trips > 2:
                    raise ValueError('nothing good to go back to')
                restore(good)
                websave.put(keeper.key, good)
                bar.say('That step did not work. Your game is back where it was.', 300)
            except Exception:
                if good is not None:
                    websave.put(keeper.key + ':bad', good)
                websave.clear(keeper.key)
                v.__init__(screen, world.World())
                v.setup = looks.new_setup()
                good, trips = None, 0
                bar.say('That game could not go on. A copy is kept; here is a new one.', 300)
        clock.tick(30)
        await asyncio.sleep(0)


asyncio.run(main())

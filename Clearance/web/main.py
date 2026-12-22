# CLEARANCE 0.4.3 - browser build (pygbag).
# The PC game (view/play.py + clearance/) is the master: this file wraps the 1920x1080
# five-panel framed card table with webwrap.run (async loop, scaled canvas mouse,
# browser typing + own-dice 1-20 entry, localStorage + Save/Load file bar, Esc guard).
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'view'))

import pygame
import webwrap
import play
from clearance import saves
from clearance.world import World

# Keep F5/F9 and debrief autosaves inside the browser page's writable temp disk
play.SAVE = os.path.join(tempfile.gettempdir(), 'clearance_web.json')
play.AUTO = os.path.join(tempfile.gettempdir(), 'clearance_autosave_web.json')
play.SAVE_PILL = 'Saves itself'                          # GEM-564: F5 reloads a page

# GEM-564: a browser has none of the PC's fonts, and pygame's stand-in comes out a third smaller than the size asked for.
FONTS = next((d for d in (os.path.join(HERE, 'web', 'fonts'), os.path.join(HERE, 'fonts')) if os.path.isdir(d)), None)
if FONTS:
    def _font(name, size, bold=False, italic=False):
        f = pygame.font.Font(os.path.join(FONTS, 'DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf'), size)
        f.set_italic(bool(italic))
        return f
    pygame.font.SysFont = _font


def page_words(x):
    """The cards name the PC's F5; a page saves by itself."""
    if isinstance(x, str):
        return x.replace('F5 keeps the team', 'this page keeps the team').replace('(use F5 in the window first to save your team)', '(this page has saved your team already)')
    if isinstance(x, dict):
        return dict((k, page_words(v)) for k, v in x.items())
    if isinstance(x, (list, tuple)):
        return type(x)(page_words(v) for v in x)
    return x


_make_card = World._make_card
World._make_card = lambda self, *a, **k: page_words(_make_card(self, *a, **k))
GONE_HOME = 'Your team is kept in this browser. Reload the page to carry on from the debrief, or press New game to start again.'
LAST = [None]                                            # the last debrief: "Go home" must not write a finished game over it


def make(screen):
    # display_surface=screen keeps 1:1 1920x1080 logical coordinates while webwrap scales CSS clicks
    return play.View(screen, display_surface=screen)


def handle(v, ev):
    if ev.type == pygame.MOUSEMOTION:
        v.motion(ev.pos)
    elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
        v.click(ev.pos)
    elif ev.type == pygame.MOUSEWHEEL:
        v.wheel(ev.y, pygame.mouse.get_pos())
    elif ev.type == pygame.KEYDOWN:
        if ev.key in (pygame.K_F5, pygame.K_F9):         # the PC's file keys: the page keeps the game itself
            return True
        v.key(ev)
        # Clear synthetic Type-button residue in webwrap.PEND so subsequent keyboard digits/letters are never dropped
        if getattr(ev, 'scancode', None) == 0 and getattr(webwrap, 'PEND', None):
            webwrap.PEND.clear()
    if v.w.screen == 'over' and v.said[-1:] != [GONE_HOME]:
        v.said.append(GONE_HOME)
        v.scroll = 0
    return True


def snapshot(v):
    # Wait until the player has chosen campaign difficulty and dice mode on the welcome desk
    if v.w.screen in ('welcome', 'style', 'dice'):
        return None
    if v.w.screen == 'over':
        return LAST[0]                                   # GEM-564: coming back brings the debrief, and the next mission
    LAST[0] = {
        'world': v.w.to_json(),
        'said': list(v.said[-160:]),
    }
    return LAST[0]


def restore(v, obj):
    """GEM-564: the save is built and drawn before it takes the place of the running game; if it cannot be, nothing changes."""
    if not isinstance(obj, dict):
        raise ValueError('Invalid CLEARANCE save object')
    keys = ('w', 'said', 'pending', 'typed', 'scroll', '_last_state_sig', 'note', 'sel_idx', 'tray_page')
    kept = dict((k, getattr(v, k)) for k in keys if hasattr(v, k))
    try:
        v.w, _ = saves.world_from(obj if 'world' in obj else {'world': obj})      # 0.4.3: the game's own check of a save
        said = obj.get('said')
        v.said = [str(x) for x in said[-160:]] if isinstance(said, list) and said else ['GLADHAVEN MUNICIPAL RECORDS \u2014 FILE RESTORED.']
        v.pending, v.typed, v.scroll, v._last_state_sig, v.sel_idx, v.tray_page = None, '', 0, None, 0, 0
        v.draw()
        snapshot(v)
    except Exception:
        for k, x in kept.items():
            setattr(v, k, x)
        raise
    v.said.append('SUNNY: "Welcome back, helper. Your file is right where we left it."')
    v.note = 'Restored.'


webwrap.run(
    'CLEARANCE',
    'clearance',
    'Clearance-save.json',
    (play.W, play.H),
    make=make,
    handle=handle,
    snapshot=snapshot,
    restore=restore,
    tick=None,
    draw=lambda v: v.draw(),
    keys=(('Type', 0), ('Prev', pygame.K_PAGEUP), ('Next', pygame.K_PAGEDOWN)),
    bar_y=play.H - 28,  # sits cleanly in the bottom-right margin below the Volunteer Team sidebar
)

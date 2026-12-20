# CLEARANCE 0.4.2 - browser build (pygbag).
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
from clearance.world import World

# Keep F5/F9 and debrief autosaves inside the browser page's writable temp disk
play.SAVE = os.path.join(tempfile.gettempdir(), 'clearance_web.json')
play.AUTO = os.path.join(tempfile.gettempdir(), 'clearance_autosave_web.json')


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
        if ev.key == pygame.K_F9:
            v.pending, v.typed = None, ''
        v.key(ev)
        # Clear synthetic Type-button residue in webwrap.PEND so subsequent keyboard digits/letters are never dropped
        if getattr(ev, 'scancode', None) == 0 and getattr(webwrap, 'PEND', None):
            webwrap.PEND.clear()
    return True


def snapshot(v):
    # Wait until the player has chosen campaign difficulty and dice mode on the welcome desk
    if v.w.screen in ('welcome', 'style', 'dice'):
        return None
    return {
        'world': v.w.to_json(),
        'said': list(v.said[-160:]),
    }


def restore(v, obj):
    if not isinstance(obj, dict):
        raise ValueError('Invalid CLEARANCE save object')
    w_json = obj['world'] if 'world' in obj else obj
    v.w = World.from_json(w_json)
    if isinstance(obj.get('said'), list) and obj['said']:
        v.said = [str(x) for x in obj['said'][-160:]]
    else:
        v.said = ['GLADHAVEN MUNICIPAL RECORDS — FILE RESTORED.']
    v.said.append('SUNNY: "Welcome back, helper. Your file is right where we left it."')
    v.pending = None
    v.typed = ''
    v.scroll = 0
    v._last_state_sig = None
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

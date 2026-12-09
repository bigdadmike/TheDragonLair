# Children of the Rift - browser build (pygbag). The PC game is the master: this file only wraps view/play.py
# with the shared web wrapper (WEB-00: mouse, typing, browser saves, the bar, the async loop).
import os, sys, json, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'view'))
import pygame
import webwrap
import play
from phoenix import game

play.SAVE = os.path.join(tempfile.gettempdir(), 'phoenix_web.json')     # F5/F9 still work, in the page's own disk


def make(screen):
    return play.View(screen, game.new_game())


def snapshot(v):
    return json.loads(json.dumps({'St': v.st, 'Log': v.log[-300:]}))


def restore(v, obj):
    v.st.clear()
    v.st.update(obj['St'] if 'St' in obj else obj)
    v.log = list(obj.get('Log', []))
    v.log.append('Welcome back. The Rift kept your place.')
    v.cut_t = 0.0


webwrap.run('Children of the Rift', 'phoenix', 'ChildrenOfTheRift-save.json', (play.W, play.H),
            make=make, handle=play.handle, snapshot=snapshot, restore=restore,
            tick=lambda v, dt: v.tick(dt), draw=lambda v: v.draw(),
            keys=(('Type', 0), ('Log', pygame.K_l)),
            bar_y=play.H - 30)                    # the cutscenes' Go on / Skip sit top right: the bar goes to the bottom

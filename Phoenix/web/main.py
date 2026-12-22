# Children of the Rift - browser build (pygbag), P0_GEM-530 fixes.
# The PC game is the master: this file wraps view/play.py with webwrap/websave
# (C-01 friendly Prelude end, C-02 save validation & corrupt-save recovery,
#  C-19 Type sends Return only on 'roll', C-20 bottom bar clearance + Sound key).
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
from phoenix import game, saves

play.SAVE = os.path.join(tempfile.gettempdir(), 'phoenix_web.json')
play.BROWSER_MODE = True
play.CHOICE_BOTTOM = play.H - 36  # C-20: stop choices at y=684, clear of bottom bar at y=690..714

BAD_SAVE_MSG = 'That is not a Children of the Rift save'


def validate_state(obj):
    """C-02: Validate a Children of the Rift save BEFORE touching the running game.
    Returns (st_dict, log_list) or raises ValueError(BAD_SAVE_MSG)."""
    if not isinstance(obj, dict):
        raise ValueError(BAD_SAVE_MSG)
    if 'St' in obj:
        st = obj.get('St')
        log = obj.get('Log', [])
    else:
        st = obj
        log = []
    if not isinstance(st, dict):
        raise ValueError(BAD_SAVE_MSG)
    screen = st.get('Screen')
    crew = st.get('Crew')
    part = st.get('Part')
    if not isinstance(screen, str) or not screen.strip():
        raise ValueError(BAD_SAVE_MSG)
    if not isinstance(crew, list):
        raise ValueError(BAD_SAVE_MSG)
    if not isinstance(part, int) or isinstance(part, bool):
        raise ValueError(BAD_SAVE_MSG)
    if 'Clocks' in st and not isinstance(st['Clocks'], dict):
        raise ValueError(BAD_SAVE_MSG)
    if 'Flags' in st and not isinstance(st['Flags'], list):
        raise ValueError(BAD_SAVE_MSG)
    if not isinstance(log, list):
        log = []
    return st, log


def make(screen):
    return play.View(screen, game.new_game())


def snapshot(v):
    return json.loads(json.dumps({'St': v.st, 'Log': v.log[-300:]}))


def restore(v, obj):
    """C-02: Validate first; never clear v.st until the incoming save is verified."""
    st, log = validate_state(obj)
    clean_st = json.loads(json.dumps(st))
    # C-01: if an older browser save sat at 'tocity', land cleanly on the browser end page
    if clean_st.get('Screen') == 'tocity':
        clean_st['Screen'] = 'end'
    if clean_st['Screen'] != 'end':          # 0.7.4: the PC game's own door tries a copy first; parts an older save lacks are filled in
        try:
            clean_st = saves.built('prelude', {'Kind': 'prelude', 'St': clean_st})
        except saves.SaveRefused as no:
            raise ValueError(str(no))
    v.st.clear()
    v.st.update(clean_st)
    v.log = list(log)
    v.log.append('Welcome back. The Rift kept your place.')
    v.cut_t = 0.0


def needs_enter(v):
    """C-19: Only send Return after Type input when the game is waiting for a typed die roll."""
    return v.st.get('Screen') == 'roll'


def main():
    webwrap.run(
        'Children of the Rift',
        'phoenix',
        'ChildrenOfTheRift-save.json',
        (play.W, play.H),
        make=make,
        handle=play.handle,
        snapshot=snapshot,
        restore=restore,
        tick=lambda v, dt: v.tick(dt),
        draw=lambda v: v.draw(),
        keys=(('Type', 0), ('Log', pygame.K_l), ('Sound', pygame.K_n)),
        bar_y=play.H - 30,
        needs_enter=needs_enter,
    )


if __name__ == '__main__':
    main()

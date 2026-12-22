# Split Horizon 2 - browser build (pygbag): the PC window itself (splithorizon/window.py, the steel rig), drawn by pgtk, our
# tkinter on pygame (2026-12-20). Before this the browser copy had its own small window (text and buttons, and the run map
# drawn again by hand). Now the menu bar, the ribbon, the deck panel, the Lattice, the dossier and every bay are the PC's own.
#   - saves and settings: the PC's saves folder, kept in this browser's storage (webfiles)
#   - sound and the reader: pygame's mixer and the browser's own voice (pgsound); both start on the first click or key
#   - Quit goes back to the start; a page does not close
import asyncio
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'web'))

import pygame                     # noqa: E402
import pgtk                       # noqa: E402
pgtk.install()                    # 'import tkinter' is pgtk from here on
pgtk.web_safe()
import pgsound                    # noqa: E402
import webfiles                   # noqa: E402
import tkinter as tk              # noqa: E402
from splithorizon import console, sound, speech, window   # noqa: E402

try:                              # the page scales the canvas: read the mouse in the canvas's own pixels (as webwrap does)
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
    })()""")
except Exception as e:
    WIN = None
    print('web mouse: off', e)


def page_pos():
    try:
        p = WIN.__nlm
        return (int(p[0]), int(p[1]))
    except Exception:
        return None


def yes_no(question):
    """GEM-550: the game's own card waits for an answer, and a page cannot wait, so every question answered itself "No".
    The browser's own yes-or-no box can."""
    return bool(WIN.confirm(str(question)))


def board_mark(app):
    """Something worth keeping has changed on the board (None in a run, or with no runner)."""
    g = app.game
    if g is None or not g['SavePath'] or g['Run'] is not None or app.busy is not None:
        return None
    st = g['State']
    return (g['SavePath'], int(st['Day']), int(st['Level']), int(st['Credits']), int(st['Runs']),
            repr(st.get('Pending')), repr(st.get('PendingEvent')))


SIZE = (1440, 880)                # the rig's own size (window.py opens at up to 1440 x 880)
FONTS = os.path.join(console.DATA, 'fonts')


async def main():
    pgtk._APP.size = SIZE
    if WIN is not None:
        pgtk._APP.pos_reader = page_pos
    pgtk.register_font('Share Tech Mono', os.path.join(FONTS, 'ShareTechMono-Regular.ttf'))
    pgtk.register_font('VT323', os.path.join(FONTS, 'VT323-Regular.ttf'))
    webfiles.restore('splithorizon', window.SAVES)
    pgsound.install(sound, speech)
    while True:
        root = tk.Tk()
        app = window.App(root, tk, threaded=False, audio_process=False, confirm=yes_no if WIN is not None else None)
        app.start()
        kept = None
        while root._alive:
            pgtk.step()
            mark = board_mark(app)
            if mark is not None and mark != kept:             # GEM-550: closing the tab is how people leave a page, so the
                kept = mark                                   # board saves itself after creation, a scene, a day or a purchase
                app._save_game()
            webfiles.keep('splithorizon', window.SAVES)
            await asyncio.sleep(0)
        webfiles.keep('splithorizon', window.SAVES, every=0)
        pgtk._APP.running = True


asyncio.run(main())

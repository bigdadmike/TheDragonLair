# Starfall - browser build (pygbag): the PC window itself (starfall/ui.py), drawn by pgtk, our tkinter on pygame (2026-12-20).
# Before this the browser copy had its own small window (text and buttons, and the star chart drawn again by hand). Now the
# port pictures, the hold, the chart, the faces, the fight board, the dice tray and every pop-up are the PC's own.
#   - saves and settings: the PC's saves folder, kept in this browser's storage (webfiles)
#   - sound and the reader: pygame's mixer and the browser's own voice (pgsound); both start on the first click or key
#   - Quit goes back to the title; a page does not close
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
from starfall import sound, speech, ui   # noqa: E402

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


SIZE = (1280, 800)
SAVES = ui.saves_dir()


async def main():
    pgtk._APP.size = SIZE
    if WIN is not None:
        pgtk._APP.pos_reader = page_pos
    webfiles.restore('starfall', SAVES)
    pgsound.install(sound, speech)
    while True:
        root = tk.Tk()
        root.geometry('%dx%d' % SIZE)
        ui.App(root)
        while root._alive:
            pgtk.step()
            webfiles.keep('starfall', SAVES)
            await asyncio.sleep(0)
        webfiles.keep('starfall', SAVES, every=0)
        pgtk._APP.running = True          # Quit saved the game and closed the window: open it again at the title


asyncio.run(main())

"""Split Horizon 2 on pygame (2026-12-20): the same window as Play-SplitHorizon.cmd (splithorizon/window.py), drawn by pgtk,
our tkinter on pygame. It is the window the browser copy runs, so the PC and the browser look and play the same.
Sound and the reader stay Windows' own here. Run: python play_pygame.py  (needs pygame)."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'web'))      # pgtk and its fonts live with the browser copy
import pgtk                                         # noqa: E402
pgtk.install()
sys.path.insert(0, HERE)
from splithorizon import console, window            # noqa: E402

if __name__ == '__main__':
    fonts = os.path.join(console.DATA, 'fonts')
    pgtk.register_font('Share Tech Mono', os.path.join(fonts, 'ShareTechMono-Regular.ttf'))
    pgtk.register_font('VT323', os.path.join(fonts, 'VT323-Regular.ttf'))
    sys.exit(window.main())

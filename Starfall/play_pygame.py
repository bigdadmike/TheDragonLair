"""Starfall on pygame (2026-12-20): the same window as Play-Starfall.cmd (starfall/ui.py), drawn by pgtk, our tkinter on
pygame. It is the window the browser copy runs, so the PC and the browser look and play the same.
Sound and the reader stay Windows' own here. Run: python play_pygame.py  (needs pygame)."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'web'))      # pgtk and its fonts live with the browser copy
import pgtk                                         # noqa: E402
pgtk.install()
sys.path.insert(0, HERE)
from starfall import ui                             # noqa: E402

if __name__ == '__main__':
    ui.main()

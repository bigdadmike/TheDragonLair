"""winicon.py: the game's own icon on its window, in place of pygame's snake (GEM-717; seen on Windows by PC-Ops).
pygame cannot open an .ico that holds PNG pictures, so this takes the picture nearest to 64 pixels out of it."""
import io
import os
import struct

import pygame


def picture(path, want=64):
    with open(path, 'rb') as h:
        raw = h.read()
    best = None
    for i in range(struct.unpack_from('<H', raw, 4)[0]):
        w, _h, _c, _z, _p, _b, size, at = struct.unpack_from('<BBBBHHII', raw, 6 + 16 * i)
        w = w or 256
        if raw[at:at + 4] == b'\x89PNG' and (best is None or abs(w - want) < abs(best[0] - want)):
            best = (w, raw[at:at + size])
    return pygame.image.load(io.BytesIO(best[1]), 'icon.png') if best else None


def put_on(name):
    """name: the .ico in the game's folder. Without it, or in a browser, the game opens as before. Call it before set_mode."""
    try:
        pic = picture(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), name))
        if pic is not None:
            pygame.display.set_icon(pic)
        return pic is not None
    except Exception:
        return False

"""The game's own letters (0.18.1; Oracle's rule of 12-23: no game measures or draws with a library's built-in font).

The built-in one is the same file in pygame and in pygame-ce, and measures wider in the second: a line of 700 there is 736. A page that just fitted on the PC did not in
the browser, and a king was not drawn. Liberation Sans Bold measures the same in both. It is free to give away with a game (SIL Open Font License, beside it)."""
import os

import pygame

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'fonts', 'LiberationSans-Bold.ttf')


def font(size):
    """size: as pygame.font.Font(None, size) counts it, so that the pages keep the sizes they were drawn with."""
    return pygame.font.Font(PATH, max(6, int(size * 0.6875)))

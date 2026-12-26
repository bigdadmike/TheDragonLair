"""The game's own letters (0.10.0; Oracle's rule of 12-23: no game measures or draws with a library's built-in font).

The built-in one is the same file in pygame and in pygame-ce, and measures wider in the second: a line of 700 there is 736. A page that just fitted on the PC did not in
the browser, and in The Ninth Lamp a king was not drawn. Liberation Sans Bold measures the same in both. It is free to give away with a game (SIL Open Font License, beside it)."""
import os

import pygame

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'fonts', 'LiberationSans-Bold.ttf')


class Face(pygame.font.Font):
    """It says it is as tall as the letters it takes the place of: the pages were laid out by those, a row every 19 pixels, and these ask for one or two more and need none."""
    def __init__(self, n):
        pygame.font.Font.__init__(self, PATH, n)
        self.n = n

    def get_height(self):
        return self.n

    def get_linesize(self):
        return self.n + 2


def font(size):
    """size: as pygame.font.Font(None, size) counts it, so that the pages keep the sizes they were drawn with."""
    return Face(max(6, int(size * 0.6875)))

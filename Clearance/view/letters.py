"""0.4.12: the game's own letters (Oracle's list, 29). They come with the game, so that every PC and the browser copy break a page in the same places."""
import os
import pygame

HERE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'clearance', 'data', 'fonts')
_FACES = {(False, False): 'LiberationSans-Regular.ttf', (True, False): 'LiberationSans-Bold.ttf', (False, True): 'LiberationSans-Italic.ttf'}


def font(size, bold=False, italic=False):
    return pygame.font.Font(os.path.join(HERE, _FACES[bool(bold), bool(italic)]), size)

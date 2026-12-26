"""window.py: the game is drawn at its own size on a canvas, and this lays the canvas on a window of any size (GEM-562, from The Ninth Lamp's GEM-523).
The window opens as large as the screen has room for, can be pulled to any size, and F11 makes it full. The shape is kept: what is left
over is dark. The browser copy has no such window and draws straight on its page."""
import pygame

EDGE = (16, 88)                                                  # what the window's own frame and the task bar take from the screen
MOST = 2.0                                                       # no larger than this at the start: the pixels are the game's look
FEWEST = 0.35


def opening(size, desktop):
    """How large the window opens on this screen: all of it that fits, in the game's own shape."""
    w, h = size
    k = min((desktop[0] - EDGE[0]) / float(w), (desktop[1] - EDGE[1]) / float(h), MOST)
    k = max(FEWEST, k)
    return int(w * k), int(h * k)


def lay(size, real):
    """(scale, left, top) of a canvas of this size on a window of that size."""
    k = max(.05, min(real[0] / float(size[0]), real[1] / float(size[1])))
    return k, int(real[0] - size[0] * k) // 2, int(real[1] - size[1] * k) // 2


class Window(object):
    def __init__(self, size, desktop=None):
        self.size, self.full = size, False
        self.desktop = tuple(desktop or self.screen_size())
        self.small = opening(size, self.desktop)                 # the size to go back to from a full screen
        self.real = pygame.display.set_mode(self.small, pygame.RESIZABLE)
        self.canvas = pygame.Surface(size)

    def screen_size(self):
        try:
            return pygame.display.get_desktop_sizes()[0]
        except (AttributeError, pygame.error, IndexError):
            i = pygame.display.Info()
            return (i.current_w, i.current_h) if i.current_w > 0 else (1280, 800)

    def toggle(self):
        """F11: full screen, and back to the window as it was."""
        if not self.full:
            self.small = self.real.get_size()
        self.full = not self.full
        try:
            self.real = pygame.display.set_mode(self.desktop if self.full else self.small, pygame.FULLSCREEN if self.full else pygame.RESIZABLE)
        except pygame.error:                                     # a screen that will not: stay as we were
            self.full = not self.full
            self.real = pygame.display.set_mode(self.small, pygame.RESIZABLE)

    def to_game(self, pos):
        k, x, y = lay(self.size, self.real.get_size())
        return int((pos[0] - x) / k), int((pos[1] - y) / k)

    def event(self, ev):
        """The same event, with the mouse where the game thinks it is."""
        if ev.type in (pygame.VIDEORESIZE, getattr(pygame, 'WINDOWSIZECHANGED', -1)):
            self.real = pygame.display.get_surface() or self.real
        if ev.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION) and hasattr(ev, 'pos'):
            return pygame.event.Event(ev.type, dict(ev.dict, pos=self.to_game(ev.pos)))
        return ev

    def show(self):
        real = self.real
        k, x, y = lay(self.size, real.get_size())
        if real.get_size() == self.size:
            real.blit(self.canvas, (0, 0))
        else:
            real.fill((8, 7, 10))
            real.blit(pygame.transform.smoothscale(self.canvas.convert(real) if self.canvas.get_bitsize() < 24 else self.canvas,
                                                   (max(1, int(self.size[0] * k)), max(1, int(self.size[1] * k)))), (x, y))
        pygame.display.flip()

"""bigscreen.py - the whole screen for a page drawn at 1040 by 760 (0.1.14).

The page keeps its own numbers. A Canvas takes the same calls a pygame Surface does and draws them k times larger, and the
writing is set at the real size, so it is sharp and not a stretched picture. Nothing here is used by the tests' plain
Surface or by the browser copy: they draw as they always did.
"""
import os

import pygame

_plain = {}


def _n(v, k):
    return int(round(v * k))


def _pt(p, k):
    return (_n(p[0], k), _n(p[1], k))


def _rect(r, k):
    r = pygame.Rect(r)
    x, y = _n(r.x, k), _n(r.y, k)
    return pygame.Rect(x, y, _n(r.right, k) - x, _n(r.bottom, k) - y)      # edges that meet still meet


def _w(w, k):
    return w if w <= 0 else max(1, _n(w, k))


class Words(object):
    """A rendered line: its size is told in the page's numbers, its picture is k times that."""
    def __init__(self, picture, k):
        self.picture, self.k = picture, k

    def get_width(self):
        return int(round(self.picture.get_width() / self.k))

    def get_height(self):
        return int(round(self.picture.get_height() / self.k))

    def get_size(self):
        return self.get_width(), self.get_height()

    def get_rect(self, **at):
        r = pygame.Rect((0, 0), self.get_size())
        for key, value in at.items():
            setattr(r, key, value)
        return r

    def set_alpha(self, a):
        self.picture.set_alpha(a)


class Face(object):
    def __init__(self, size, k):
        self.k, self.font = k, pygame.font.Font(None, max(8, _n(size, k)))

    def size(self, text):
        w, h = self.font.size(text)
        return int(round(w / self.k)), int(round(h / self.k))

    def get_height(self):
        return int(round(self.font.get_height() / self.k))

    def get_linesize(self):
        return int(round(self.font.get_linesize() / self.k))

    def render(self, text, smooth, colour, *back):
        return Words(self.font.render(text, smooth, colour, *back), self.k)


class Canvas(object):
    def __init__(self, size, k):
        self.w, self.h, self.k = size[0], size[1], k
        self.s = pygame.Surface((_n(size[0], k), _n(size[1], k)))
        self.clip = None

    def face(self, size):
        return Face(size, self.k)

    def get_size(self):
        return self.w, self.h

    def get_width(self):
        return self.w

    def get_height(self):
        return self.h

    def get_rect(self):
        return pygame.Rect(0, 0, self.w, self.h)

    def get_clip(self):
        return pygame.Rect(self.clip) if self.clip else self.get_rect()

    def set_clip(self, r=None):
        self.clip = pygame.Rect(r) if r else None
        self.s.set_clip(_rect(r, self.k) if r else None)

    def fill(self, colour, r=None):
        return self.s.fill(colour, _rect(r, self.k) if r else None)

    def blit(self, what, at, area=None):
        at = pygame.Rect(at).topleft if len(at) == 4 else at
        if isinstance(what, Words):
            return self.s.blit(what.picture, _pt(at, self.k))
        if area is not None:
            what = what.subsurface(pygame.Rect(area).clip(what.get_rect()))
        w, h = what.get_size()
        if not w or not h:
            return None
        r = _rect((at[0], at[1], w, h), self.k)
        if r.size != (w, h):
            what = (pygame.transform.smoothscale if what.get_bitsize() in (24, 32) else pygame.transform.scale)(what, r.size)
        return self.s.blit(what, r.topleft)


def _wrap(name, how):
    real = _plain.setdefault(name, getattr(pygame.draw, name))

    def draw(surface, *a, **kw):
        if not isinstance(surface, Canvas):
            return real(surface, *a, **kw)
        return how(real, surface.s, surface.k, *a, **kw)
    draw.__name__ = name
    setattr(pygame.draw, name, draw)


def put_in():
    """Teaches pygame.draw to draw on a Canvas. A plain Surface goes straight through."""
    if _plain:
        return

    def rect(real, s, k, c, r, width=0, *radius, **kw):
        kw = {key: (v if v < 0 else _n(v, k)) for key, v in kw.items()}
        return real(s, c, _rect(r, k), _w(width, k), *[v if v < 0 else _n(v, k) for v in radius], **kw)

    def line(real, s, k, c, a, b, width=1):
        if width > 0 and (int(a[0]) == int(b[0]) or int(a[1]) == int(b[1])):
            # straight along or down: the whole row it stands for, so a sky painted row by row has no gaps in it
            x, y, w, h = min(a[0], b[0]), min(a[1], b[1]), abs(a[0] - b[0]) + 1, abs(a[1] - b[1]) + 1
            half = (width - 1) // 2
            if int(a[1]) == int(b[1]):
                y, h = y - half, width
            else:
                x, w = x - half, width
            return _plain['rect'](s, c, _rect((x, y, w, h), k))
        return real(s, c, _pt(a, k), _pt(b, k), _w(width, k))

    def lines(real, s, k, c, closed, pts, width=1):
        return real(s, c, closed, [_pt(p, k) for p in pts], _w(width, k))

    def circle(real, s, k, c, at, r, width=0, **kw):
        return real(s, c, _pt(at, k), max(1, _n(r, k)), _w(width, k), **kw)

    def ellipse(real, s, k, c, r, width=0):
        return real(s, c, _rect(r, k), _w(width, k))

    def polygon(real, s, k, c, pts, width=0):
        return real(s, c, [_pt(p, k) for p in pts], _w(width, k))

    def arc(real, s, k, c, r, a, b, width=1):
        return real(s, c, _rect(r, k), a, b, _w(width, k))

    for name, how in (('rect', rect), ('line', line), ('lines', lines), ('circle', circle), ('ellipse', ellipse), ('polygon', polygon), ('arc', arc)):
        _wrap(name, how)


class Window(object):
    """The real window: the whole screen, or a window of any size. F11 changes over, and the choice is kept."""

    def __init__(self, size, keep='', back=(10, 10, 18)):
        put_in()
        self.page, self.keep, self.back = size, keep, back
        self.full = self._read()
        self.open()

    def _read(self):
        try:
            with open(self.keep, encoding='utf-8') as h:
                return h.read().strip() != 'window'
        except (OSError, ValueError):
            return True

    def open(self):
        if self.full:
            self.real = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            try:
                wide, high = pygame.display.get_desktop_sizes()[0]
            except (AttributeError, IndexError, pygame.error):
                wide, high = 1366, 768
            k = max(0.5, min((wide - 40) / self.page[0], (high - 110) / self.page[1]))
            self.real = pygame.display.set_mode((int(self.page[0] * k), int(self.page[1] * k)), pygame.RESIZABLE)
        return self.fit()

    def fit(self):
        """A Canvas for the size the window has now, in its middle."""
        self.real = pygame.display.get_surface() or self.real
        wide, high = self.real.get_size()
        k = max(0.4, min(wide / self.page[0], high / self.page[1]))
        self.canvas = Canvas(self.page, k)
        self.at = ((wide - self.canvas.s.get_width()) // 2, (high - self.canvas.s.get_height()) // 2)
        return self.canvas

    def change(self):
        self.full = not self.full
        try:
            os.makedirs(os.path.dirname(self.keep), exist_ok=True)
            with open(self.keep, 'w', encoding='utf-8') as h:
                h.write('full' if self.full else 'window')
        except OSError:
            pass                                    # it opens the other way next time; nothing else is lost
        return self.open()

    def show(self):
        self.real.fill(self.back)
        self.real.blit(self.canvas.s, self.at)
        pygame.display.flip()

    def spot(self, pos):
        """A place on the real screen, in the page's numbers."""
        return int((pos[0] - self.at[0]) / self.canvas.k), int((pos[1] - self.at[1]) / self.canvas.k)

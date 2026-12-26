"""tiles.py - the district tiles on the city map, in pygame (Dexter, 12-07). A district's picture is chosen by the last
word of its name (city.SECOND: Reach, Sprawl, Stack, Basin, Harbor, Spire, Grid, Market, Yards, Heights), so a Harbor has
water, a hull and a crane and a Spire has a needle with a lamp. The shapes come from altered.citymap.tile_ops (pure rows);
this file only puts those rows on a surface. Bigger where it is more dangerous. t makes lamps blink and windows go out."""
import pygame

from altered import citymap


def _rgb(c):
    if isinstance(c, str):
        return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) if c else None
    return tuple(c)


def _hex(c):
    return '#%02x%02x%02x' % tuple(c[:3])


def rows(surface, ops):
    """Draw citymap's rows on a pygame surface (rect, line, poly, oval; text is left to the caller's fonts)."""
    for r in ops:
        k = r[0]
        if k == 'rect':
            x0, y0, x1, y1 = r[1:5]
            pygame.draw.rect(surface, _rgb(r[5]), (int(x0), int(y0), max(1, int(x1 - x0)), max(1, int(y1 - y0))))
        elif k == 'line':
            pygame.draw.line(surface, _rgb(r[5]), (int(r[1]), int(r[2])), (int(r[3]), int(r[4])), int(r[6]))
        elif k == 'poly':
            p = r[1]
            pygame.draw.polygon(surface, _rgb(r[2]), [(int(p[i]), int(p[i + 1])) for i in range(0, len(p), 2)])
        elif k == 'oval':
            rect = (int(r[1]), int(r[2]), max(2, int(r[3] - r[1])), max(2, int(r[4] - r[2])))
            if r[5]:
                pygame.draw.ellipse(surface, _rgb(r[5]), rect)
            if r[6]:
                pygame.draw.ellipse(surface, _rgb(r[6]), rect, 1)


def district(surface, name, x, y, colour, danger=1, ident=0, t=0.0, seen=True):
    """One district at (x, y): y is its ground line. colour: an (r, g, b). An unseen district is a plain dim block."""
    kind = name.split()[-1] if seen else 'Sprawl'
    s = size(danger) if seen else size(1)                        # an unseen district does not give its danger away
    rows(surface, citymap.tile_ops(kind, x, y - s * 0.5, s, _hex(colour), ident, t if seen else 0.0))


def size(danger):
    return 24 + 3 * max(1, min(5, danger))


_GROUND = {}


def ground(surface, rect, spots, links, key):
    """The city under the districts (Dexter 12-07, on AH-4): a faint street grid, a pool of light in its mood's colour
    under every district you have seen, and the links as lit roads. spots: [(x, y, colour or None)] in window pixels
    (None: not seen yet); links: [((x0, y0), (x1, y1))]. Painted once for a key (the city and what is seen) and kept."""
    rect = pygame.Rect(rect)
    if _GROUND.get('key') != key:
        g = pygame.Surface(rect.size)
        g.fill((14, 15, 28))
        for x in range(0, rect.w, 20):                            # streets: a fine grid, a broad avenue every fifth
            pygame.draw.line(g, (24, 26, 46) if x % 100 else (32, 35, 62), (x, 0), (x, rect.h))
        for y in range(0, rect.h, 20):
            pygame.draw.line(g, (24, 26, 46) if y % 100 else (32, 35, 62), (0, y), (rect.w, y))
        glow = pygame.Surface(rect.size, pygame.SRCALPHA)
        for x, y, c in spots:
            lx, ly = x - rect.x, y - rect.y - 10
            c = c or (70, 76, 110)
            for r, a in ((84, 10), (62, 14), (42, 20), (24, 26)) if c != (70, 76, 110) else ((46, 8), (28, 12)):
                pygame.draw.circle(glow, (c[0], c[1], c[2], a), (lx, ly), r)
        g.blit(glow, (0, 0))
        for (x0, y0), (x1, y1) in links:                          # a road: a dark bed and a pale line down it
            a, b = (x0 - rect.x, y0 - rect.y), (x1 - rect.x, y1 - rect.y)
            pygame.draw.line(g, (8, 9, 18), a, b, 7)
            pygame.draw.line(g, (58, 64, 104), a, b, 1)
        import random
        r_ = random.Random(str(key))
        for i in range(160):                                      # far windows, scattered, fixed for this city
            g.set_at((r_.randrange(rect.w), r_.randrange(rect.h)), (70, 74, 110) if i % 5 else (150, 120, 90))
        _GROUND['key'], _GROUND['img'] = key, g
    surface.blit(_GROUND['img'], rect.topleft)

"""ART-09 (Dexter 12-09): shadowed light, the remaster's first modern technique past bloom.

A light no longer shines through walls. For each light we march rays across the board's squares at a quarter-square grain:
a sample is lit when nothing solid stands between it and the light (the wall a ray stops on is lit on its face, so stone
catches the lamp the way it did in the old games). The quarter-square mask is then scaled up smoothly, which gives the
shadow edge a soft penumbra (the modern half) while the light itself stays the same banded disc (the legacy half).

Pure pygame, no numpy. Masks are cached by light square, radius and the walls in reach, so a board pays once.
The shared copy of this file lives in Fun\\SharedCore\\art\\light2d.py; games carry their own copy.
"""
import math

import pygame

GRAIN = 4          # samples per square side
SOFT = 0.22        # how much light leaks into a shadow's first quarter-square: the penumbra floor


def _blocked(solid, lx, ly, px, py):
    """True when a solid square lies strictly between the light (lx, ly) and the point (px, py), in square units.
    The light's own square and the point's own square never block."""
    dx, dy = px - lx, py - ly
    dist = math.hypot(dx, dy)
    if dist < 1e-6:
        return False
    steps = int(dist * 3) + 1
    own = (int(math.floor(lx)), int(math.floor(ly)))
    end = (int(math.floor(px)), int(math.floor(py)))
    for i in range(1, steps):
        t = i / float(steps)
        c = (int(math.floor(lx + dx * t)), int(math.floor(ly + dy * t)))
        if c != own and c != end and c in solid:
            return True
    return False


def shadow_mask(solid, lx, ly, radius, cs):
    """A grey surface (rpx*2 square) to multiply a light's glow by: white where the light reaches, dark in shadow.
    solid: set of (x, y) squares that stop light. (lx, ly): the light's centre in square units. radius in squares."""
    rpx = int(radius * cs)
    n = int(math.ceil(radius * 2 * GRAIN))
    small = pygame.Surface((n, n))
    for j in range(n):
        for i in range(n):
            px = lx - radius + (i + 0.5) / GRAIN
            py = ly - radius + (j + 0.5) / GRAIN
            cell = (int(math.floor(px)), int(math.floor(py)))
            if cell in solid:                  # a wall is lit as a whole face: by its nearest point to the light
                qx = min(max(lx, cell[0] + 0.02), cell[0] + 0.98)
                qy = min(max(ly, cell[1] + 0.02), cell[1] + 0.98)
                dark = _blocked(solid, lx, ly, qx, qy)
            else:
                dark = _blocked(solid, lx, ly, px, py)
            if dark:
                v = 0
            else:
                v = 255
            small.set_at((i, j), (v, v, v))
    big = pygame.transform.smoothscale(small, (rpx * 2, rpx * 2))
    if SOFT:                                   # lift the floor a touch: bounce light, so a shadow is deep, not a hole
        lift = int(255 * SOFT * 0.25)
        big.fill((lift, lift, lift), special_flags=pygame.BLEND_RGB_MAX)
    return big


class ShadowCache(object):
    """Caches masks per board. key: (lx, ly, radius, cs, walls in reach)."""

    def __init__(self):
        self.masks = {}
        self.work = {}

    def mask(self, solid, lx, ly, radius, cs):
        r = int(math.ceil(radius)) + 1
        near = frozenset(c for c in solid if abs(c[0] - lx) <= r and abs(c[1] - ly) <= r)
        key = (round(lx, 2), round(ly, 2), radius, cs, near)
        if key not in self.masks:
            if len(self.masks) > 64:
                self.masks.clear()
            self.masks[key] = shadow_mask(near, lx, ly, radius, cs) if near else None
        return self.masks[key]

    def shade(self, glow, solid, lx, ly, radius, cs):
        """The glow with the shadows cut out of it (a working surface, reused). None in the mask means open ground."""
        m = self.mask(solid, lx, ly, radius, cs)
        if m is None:
            return glow
        size = glow.get_size()
        if m.get_size() != size:
            return glow
        w = self.work.get(size)
        if w is None:
            w = self.work[size] = pygame.Surface(size)
        w.blit(glow, (0, 0))
        w.blit(m, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
        return w


def solid_of(rows, marks='#'):
    """The squares that stop light, from a board's rows."""
    return set((x, y) for y, row in enumerate(rows) for x, c in enumerate(row) if c in marks)


def rim(img, toward, colour, strength, px=1):
    """ART-09: a rim light. The sprite's edge pixels that face the light (toward = (dx, dy), any length) take a warm edge,
    one native pixel deep (px = screen pixels per native pixel, so the rim keeps the pixel grid). strength 0..1.
    Returns a new surface; the sprite's own pixels are never redrawn, only lifted."""
    dx, dy = toward
    d = math.hypot(dx, dy)
    if d < 1e-6 or strength <= 0.02:
        return img
    nx, ny = dx / d, dy / d                    # a diagonal light lifts both edges it faces
    sx = (1 if nx > 0.38 else -1 if nx < -0.38 else 0) * px
    sy = (1 if ny > 0.38 else -1 if ny < -0.38 else 0) * px
    if sx == 0 and sy == 0:
        return img
    m = pygame.mask.from_surface(img, 200)    # solid pixels only: a soft ground shadow takes no rim
    edge = m.copy()
    edge.erase(m, (-sx, -sy))                  # keep pixels whose neighbour toward the light is empty: the lit edge
    a = int(255 * max(0.0, min(1.0, strength)))
    glow = edge.to_surface(setcolor=(int(colour[0] * a / 255), int(colour[1] * a / 255), int(colour[2] * a / 255), 255),
                           unsetcolor=(0, 0, 0, 0))
    out = img.copy()
    out.blit(glow, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
    return out


def blocked(solid, lx, ly, px, py):
    """Public form of the ray test: True when a wall stands between the light and the point (square units)."""
    return _blocked(solid, lx, ly, px, py)

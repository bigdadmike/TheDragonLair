"""jobscene.py - the job, seen (Dexter, 12-07, on AH-6). While a job is on, the map's place shows the three beats as one
street at night, left to right: the way in (a door under a lamp), the take (a lit room behind glass), the way out (an
alley and its stair). She stands at the beat she is on. A beat that is done carries its mark over it (marks._icon: the
same signs as the right panel); a loud beat leaves its lamp red. Plain data in:

    jobscene.draw(surface, rect, look, beat, marks_list, colour, seed, t)

    look: her look (figures.hero_look). beat: 0, 1, 2 (3: all done). marks_list: game.beat_marks(st).
    colour: the district's mood colour (it tints the sky). seed: any number or string: the same job, the same street.
No words are drawn here."""
import math
import random

import pygame

import figures
import marks


def spots(rect):
    """Where she stands for each beat, and after the last: four (x, y) on the street's ground line."""
    rect = pygame.Rect(rect)
    g = rect.bottom - 70
    return [(rect.x + int(rect.w * k), g) for k in (0.08, 0.385, 0.74, 0.95)]      # beside each place, not over it


def draw(surface, rect, look, beat, marks_list, colour=(110, 120, 160), seed=0, t=0.0):
    rect = pygame.Rect(rect)
    clip = surface.get_clip()
    surface.set_clip(rect)
    R = random.Random(str(seed))
    g = rect.bottom - 70                                          # the ground line
    for y in range(rect.y, g):                                    # the sky: dark above, the district's colour low down
        k = (y - rect.y) / float(g - rect.y)
        c = tuple(int(10 + (colour[i] * 0.28) * k ** 2) for i in range(3))
        pygame.draw.line(surface, c, (rect.x, y), (rect.right, y))
    x = rect.x - 10
    while x < rect.right:                                         # far blocks
        w, h = R.randint(26, 60), R.randint(60, 190)
        pygame.draw.rect(surface, (20, 22, 40), (x, g - h, w, h))
        for _ in range(w * h // 420):
            wx, wy = x + R.randint(3, w - 5), g - h + R.randint(4, h - 8)
            pygame.draw.rect(surface, R.choice(((255, 150, 200), (90, 220, 255), (255, 208, 96), (60, 64, 96), (60, 64, 96))), (wx, wy, 3, 2))
        x += w + R.randint(2, 10)
    pygame.draw.rect(surface, (16, 16, 28), (rect.x, g, rect.w, rect.bottom - g))     # the street, wet
    for i in range(24):
        sx = rect.x + (i * 53 + int(t * 6)) % rect.w
        pygame.draw.line(surface, (36, 38, 66), (sx, g + 8 + (i * 7) % 50), (sx + 14, g + 8 + (i * 7) % 50))
    pygame.draw.line(surface, (255, 60, 160), (rect.x, g), (rect.right, g))
    third = rect.w // 3
    done = [m for m in (list(marks_list) + ['', '', ''])[:3]]
    for i in range(3):                                            # the three places
        x0 = rect.x + i * third + 14
        w = third - 28
        loud = done[i] == 'loud'
        now = (i == beat) and not done[i]
        wall = (34, 36, 60) if i != 1 else (28, 34, 52)
        if i == 0:                                                # the way in: a wall, a door, a lamp over it
            pygame.draw.rect(surface, wall, (x0, g - 150, w, 150))
            pygame.draw.rect(surface, (52, 56, 88), (x0, g - 150, w, 6))
            dx = x0 + w // 2 - 16
            pygame.draw.rect(surface, (12, 12, 22), (dx - 4, g - 70, 40, 70))
            pygame.draw.rect(surface, (70, 60, 56) if not done[i] else (20, 22, 34), (dx, g - 66, 32, 66))
            pygame.draw.circle(surface, (200, 190, 150), (dx + 26, g - 32), 2)
            lamp = (255, 70, 90) if loud else (255, 214, 140)
            pygame.draw.rect(surface, (80, 84, 110), (dx + 10, g - 86, 12, 6))
            cone = pygame.Surface((90, 86), pygame.SRCALPHA)
            a = 60 if not loud else int(60 + 40 * math.sin(t * 9))
            pygame.draw.polygon(cone, lamp + (max(20, a),), [(39, 0), (51, 0), (90, 86), (0, 86)])
            surface.blit(cone, (dx - 29, g - 80))
            pygame.draw.rect(surface, lamp, (dx + 12, g - 82, 8, 4))
            for k in range(3):                                    # a keypad by the door
                pygame.draw.rect(surface, (90, 220, 255) if (int(t * 2) + k) % 3 else (40, 60, 80), (dx + 44, g - 50 + k * 6, 4, 4))
        elif i == 1:                                              # the take: a room behind glass, a thing that glows in it
            pygame.draw.rect(surface, wall, (x0, g - 170, w, 170))
            pygame.draw.rect(surface, (52, 56, 88), (x0, g - 170, w, 6))
            gl = pygame.Rect(x0 + 14, g - 120, w - 28, 96)
            pygame.draw.rect(surface, (12, 18, 30), gl)
            glow = (255, 70, 90) if loud else (90, 220, 255)
            cx, cy = gl.centerx, gl.bottom - 30
            halo = pygame.Surface((120, 120), pygame.SRCALPHA)
            for r_, a in ((56, 18), (40, 30), (24, 50)):
                pygame.draw.circle(halo, glow + (int(a * (0.7 + 0.3 * math.sin(t * 3))) if not done[i] else a // 3,), (60, 60), r_)
            surface.blit(halo, (cx - 60, cy - 60))
            pygame.draw.rect(surface, (60, 64, 90), (cx - 22, cy + 8, 44, 22))                 # a plinth
            if not done[i] or done[i] in ('hurt', 'short', 'loud'):
                pygame.draw.rect(surface, glow, (cx - 9, cy - 10, 18, 18))                     # what she came for
                pygame.draw.rect(surface, (240, 250, 255), (cx - 5, cy - 6, 6, 5))
            for k in range(1, 4):                                 # the glass's bars
                pygame.draw.line(surface, (40, 48, 70), (gl.x + k * gl.w // 4, gl.y), (gl.x + k * gl.w // 4, gl.bottom))
            pygame.draw.rect(surface, (90, 98, 130), gl, 2)
        else:                                                     # the way out: an alley between two walls, a stair up, a far light
            pygame.draw.rect(surface, wall, (x0, g - 140, w // 3, 140))
            pygame.draw.rect(surface, wall, (x0 + w - w // 3, g - 160, w // 3, 160))
            ax = x0 + w // 3
            for k in range(6):                                    # the stair's flights
                y = g - 20 - k * 20
                pygame.draw.line(surface, (90, 96, 120), (ax + 4, y) if k % 2 else (ax + w // 3 - 4, y), (ax + w // 3 - 4, y - 20) if k % 2 else (ax + 4, y - 20), 2)
                pygame.draw.line(surface, (70, 76, 100), (ax + 2, y), (ax + w // 3 - 2, y), 1)
            far = (255, 70, 90) if loud else (120, 230, 170)
            pygame.draw.circle(surface, far, (ax + w // 6, g - 150), 5 if int(t * 2) % 2 or not now else 7)
            halo = pygame.Surface((60, 60), pygame.SRCALPHA)
            pygame.draw.circle(halo, far + (40,), (30, 30), 28)
            surface.blit(halo, (ax + w // 6 - 30, g - 180))
        cx = rect.x + i * third + third // 2                      # the beat's mark over its place
        marks._icon(surface, done[i], cx, rect.y + 26, 13, now, t)
        if i:
            pygame.draw.line(surface, marks.GREEN if done[i - 1] else marks.GREY, (cx - third + 20, rect.y + 26), (cx - 20, rect.y + 26), 2)
    sp = spots(rect)                                              # her, at the beat she is on
    hx, hy = sp[max(0, min(3, beat))]
    fig = figures.figure(look, frame=int(t * 2.5) % 2)
    pygame.draw.ellipse(surface, (6, 6, 12), (hx - 26, hy - 5, 52, 12))
    surface.blit(pygame.transform.scale(fig, (64, 96)), (hx - 32, hy - 96))
    pygame.draw.rect(surface, (40, 44, 70), rect, 1)
    surface.set_clip(clip)

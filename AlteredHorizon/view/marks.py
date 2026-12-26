"""marks.py - the small drawn marks on the right panel, in pygame (Dexter, 12-07, on AH-3).
beat(): one of the job's three beats as a picture and its name: a ring to come, a turning gold ring now, a green tick
for clean, a red burst for loud, a red cross for hurt, an amber half ring for short, a pale tick for forgiven.
heat(): five flames for your heat with a power; the word beside them is the game's (game.heat_word).
fog(): the mark over a district you have not seen. No words are made here: the caller passes every string."""
import math

import pygame

GREEN, RED, AMBER, GOLD, GREY, PALE = (90, 220, 150), (255, 80, 120), (255, 176, 64), (255, 208, 96), (70, 74, 100), (150, 200, 190)
MARK_COL = {'clean': GREEN, 'forgiven': PALE, 'loud': RED, 'hurt': RED, 'short': AMBER}


def lit(n):
    """How many of the five flames burn at heat n: one at 1, two at NOTICED (3), three at WATCHED (5), four at HUNTED (8), five at 10."""
    return sum(1 for lo in (1, 3, 5, 8, 10) if n >= lo)


def _icon(s, mark, cx, cy, r, now, t):
    if not mark:
        if now:                                                   # a gold ring with a bead going round it
            pygame.draw.circle(s, GOLD, (cx, cy), r, 2)
            a = t * 3.0
            pygame.draw.circle(s, (255, 244, 200), (int(cx + r * math.cos(a)), int(cy + r * math.sin(a))), 3)
            pygame.draw.circle(s, GOLD, (cx, cy), 2)
        else:
            pygame.draw.circle(s, GREY, (cx, cy), r, 1)
        return
    c = MARK_COL.get(mark, GREY)
    if mark in ('clean', 'forgiven'):
        pygame.draw.circle(s, c, (cx, cy), r, 0 if mark == 'clean' else 2)
        ink = (10, 12, 24) if mark == 'clean' else c
        pygame.draw.lines(s, ink, False, [(cx - r * 0.5, cy), (cx - r * 0.1, cy + r * 0.42), (cx + r * 0.55, cy - r * 0.4)], 3)
    elif mark == 'loud':                                          # a burst: eight spikes
        pts = []
        for i in range(16):
            a = i * math.pi / 8 - math.pi / 2
            q = r * (1.15 if i % 2 == 0 else 0.5)
            pts.append((cx + q * math.cos(a), cy + q * math.sin(a)))
        pygame.draw.polygon(s, c, pts)
        pygame.draw.circle(s, (255, 220, 200), (cx, cy), max(2, r // 4))
    elif mark == 'hurt':                                          # a cross in a ring
        pygame.draw.circle(s, c, (cx, cy), r, 2)
        pygame.draw.line(s, c, (cx - r * 0.5, cy), (cx + r * 0.5, cy), 4)
        pygame.draw.line(s, c, (cx, cy - r * 0.5), (cx, cy + r * 0.5), 4)
    else:                                                         # short, or a mark this file does not know: a half ring
        pygame.draw.circle(s, GREY, (cx, cy), r, 1)
        pygame.draw.arc(s, c, (cx - r, cy - r, 2 * r, 2 * r), math.pi / 2, math.pi * 1.5, 4)


def beat(surface, x, y, w, name, mark, now, font, t=0.0):
    """One beat in a box w wide at (x, y), 44 high: the picture, the beat's name, the mark's word under it."""
    c = MARK_COL.get(mark, GOLD if now else GREY)
    box = pygame.Rect(x, y, w, 44)
    pygame.draw.rect(surface, (18, 20, 36), box)
    pygame.draw.rect(surface, c, box, 2 if (mark or now) else 1)
    _icon(surface, mark, x + 14, y + 22, 12, now, t)
    word = font.render(name, True, (230, 232, 244) if (mark or now) else (120, 126, 150))
    surface.blit(word, (max(x + 22, min(x + 27, x + w - 5 - word.get_width())), y + 5))        # 'the way out' stays inside its box
    if mark:
        surface.blit(font.render(mark.upper(), True, c), (x + 27, y + 23))


def link(surface, x0, x1, y, done):
    """The short line joining one beat to the next."""
    pygame.draw.line(surface, GREEN if done else GREY, (x0, y), (x1, y), 2)


def flame(surface, x, y, on, t=0.0, i=0):
    """One flame 10 wide, 14 high, its foot at (x, y + 14)."""
    if not on:
        pygame.draw.polygon(surface, (50, 54, 80), [(x + 5, y + 2), (x + 9, y + 9), (x + 5, y + 14), (x + 1, y + 9)], 1)
        return
    k = 1.5 * math.sin(t * 7.0 + i * 1.7)
    pygame.draw.polygon(surface, (255, 96, 64), [(x + 5 + k, y), (x + 10, y + 9), (x + 5, y + 14), (x, y + 9)])
    pygame.draw.polygon(surface, (255, 208, 96), [(x + 5 + k * 0.5, y + 5), (x + 8, y + 10), (x + 5, y + 13), (x + 2, y + 10)])


def heat(surface, x, y, n, t=0.0):
    """Five flames from (x, y). Returns the x past the last one."""
    for i in range(5):
        flame(surface, x + i * 14, y, i < lit(n), t, i)
    return x + 5 * 14


def fog(surface, x, y, r, t=0.0):
    """Over a district not seen yet: a dashed ring that turns slowly, so the eye finds it."""
    for i in range(12):
        a0 = t * 0.4 + i * math.pi / 6
        pygame.draw.arc(surface, (120, 130, 176), (x - r, y - r, 2 * r, 2 * r), a0, a0 + math.pi / 12, 2)

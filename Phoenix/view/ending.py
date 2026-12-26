"""ending.py - the end of Part One in the city's window (0.9.0, GEM-712; Dexter's page of 2026-12-22, section 3).

pages(c)                      the ending's own picture, whole and wordless first, then its lines one at a time, then the black card
draw_door(v)                  the choice at the door, standing on the picture past her shoulder
draw_crew(surface, page)      the crew's page, 1024 wide: what this crew did, who remembers, what they carry. In the window it is 720 high,
                              and 768 as a picture
keep(page, folder)            writes that picture beside the saves. Returns its path
"""
import os
import re

import pygame

import typeface
from phoenix import act3

HERE = os.path.dirname(os.path.abspath(__file__))
INK, DIM, AMBER, VIOLET, BG = (236, 240, 245), (150, 156, 174), (255, 170, 70), (190, 150, 255), (10, 10, 18)
W, H, TALL = 1024, 720, 768
STILL = 2.0                                                          # seconds the picture stands alone before a word is said of what to press


def picture(look):
    for ext in ('.jpg', '.png'):
        p = os.path.join(HERE, '..', 'art', 'look_%s%s' % (look, ext))
        if os.path.exists(p):
            return p


def pages(c):
    out, last = [], None
    for pic, line in act3.ending(c):
        if pic != last:
            out.append((pic, [], 'still'))
        out.append((pic, [(line, INK)], 'over'))
        last = pic
    return out + [(None, [(x, INK) for x in act3.T('Last')], 'last')]


def wrap(text, font, width):
    out, line = [], ''
    for w in text.split(' '):
        t = (line + ' ' + w).strip()
        if font.size(t)[0] > width and line:
            out.append(line)
            line = w
        else:
            line = t
    return out + ([line] if line else [])


def band(s, top, bottom, dark=205):
    x = pygame.Surface((s.get_width(), bottom - top), pygame.SRCALPHA)
    x.fill((0, 0, 0, dark))
    s.blit(x, (0, top))


def draw_page(v, look, lines, kind):
    """One page of the ending, on the whole window."""
    s = v.screen
    s.fill((0, 0, 0))
    v.buttons = []
    if look:
        v.plate(look, (0, 0, W, H))
    if kind == 'last':
        big, small = v.big.render(lines[0][0], True, INK), v.small.render(lines[1][0], True, DIM)
        s.blit(big, ((W - big.get_width()) // 2, H // 2 - 30))
        s.blit(small, ((W - small.get_width()) // 2, H // 2 + 14))
    if kind == 'over':
        rows = wrap(lines[0][0], v.font, W - 160)
        fh = v.font.get_height() + 6
        top = H - 60 - fh * len(rows)
        band(s, top, H)
        for i, ln in enumerate(rows):
            t = v.font.render(ln, True, INK)
            s.blit(t, ((W - t.get_width()) // 2, top + 16 + i * fh))
    if v.t - v.page_since >= (STILL if kind != 'over' else 0.0):
        s.blit(v.small.render('Space', True, DIM), (W - 24 - v.small.size('Space')[0], H - 28))


def draw_door(v, options):
    """The choice on the picture, not on a page after it."""
    s = v.screen
    s.fill((0, 0, 0))
    v.plate(v.waiting()[0], (0, 0, W, H))
    fh = v.font.get_height() + 4
    said = [x for raw in v.door_said() for x in wrap(raw, v.font, W - 120)]
    rows = [(i, o, wrap(v.whole(o), v.font, W - 170)) for i, o in enumerate(options)]
    high = fh * len(said) + (12 if said else 0) + sum(fh * len(r) + 12 for _, _, r in rows) + 34
    y = H - high
    band(s, y, H, 215)
    y += 14
    for ln in said:
        s.blit(v.font.render(ln, True, INK), (60, y))
        y += fh
    y += 12 if said else 0
    v.buttons = []
    mouse = pygame.mouse.get_pos()
    moved, v.pointer = v.pointer is not None and mouse != v.pointer, mouse
    for i, o, r in rows:
        box = pygame.Rect(50, y, W - 100, fh * len(r) + 8)
        if moved and box.collidepoint(mouse):
            v.at = i
        live = o['cmd'] is not None
        pygame.draw.rect(s, (60, 24, 70) if i == v.at and live else (16, 14, 26), box, border_radius=6)
        pygame.draw.rect(s, INK if i == v.at and live else (90, 84, 112), box, 1, border_radius=6)
        s.blit(v.font.render('%d.' % (i + 1), True, AMBER if live else DIM), (64, y + 5))
        for k, ln in enumerate(r):
            s.blit(v.font.render(ln, True, INK if live else DIM), (96, y + 5 + k * fh))
        if live:
            v.buttons.append((box, o['cmd']))
        y += box.h + 4


def _cover(path, w, h):
    src = pygame.image.load(path)
    src = src.convert() if pygame.display.get_surface() else src
    sw, sh = src.get_size()
    hh, ww = min(sh, int(sw * h / float(w))), min(sw, int(round(sh * w / float(h))))
    return pygame.transform.smoothscale(src.subsurface(((sw - ww) // 2, (sh - hh) // 2, ww, hh)), (w, h))


def draw_crew(s, P, foot='', each=False):
    """Dexter's page: the picture in a band at the top with the ending's name on it, what they did on the left, who remembers on the right,
    and one line along the bottom. The oldest side stories are left off when there is no room, never the finale or the guard."""
    w, h = s.get_size()
    X = act3.T('Page', 'headings')
    big, mid, font, small = (typeface.font(n) for n in (44, 26, 24, 21))
    s.fill(BG)
    top = 300 if h >= TALL else 236
    s.blit(_cover(picture(P['picture']), w, top), (0, 0))
    band(s, top - 76, top)
    name = '  and  '.join(reversed(P['names'])) if len(P['names']) > 1 else P['name']
    s.blit(big.render(name, True, INK), (30, top - 68))
    s.blit(font.render(P['card'], True, INK), (32, top - 28))
    foot_h = 26 if foot else 0
    bottom = wrap(P['carry'], font, w - 60)                            # 0.10.2: a third line was cut off without a word
    low = h - 34 - 20 * max(2, len(bottom)) - foot_h
    y0 = top + 18
    x1, w1, x2, w2 = 30, 590, 660, 334
    did = list(P['each'] if each else P['did'])
    fh, gap, lf = 22, 5, font
    while True:
        rows = [wrap(t, lf, w1 - 18) for t in did]
        if y0 + 28 + sum(len(r) * fh + gap for r in rows) <= low or len(did) <= 4:
            break
        if fh == 22:                                                  # a full life: a size smaller before anything is left off
            fh, gap, lf = 19, 4, typeface.font(22)
            continue
        kept = set(act3.T('Page', 'the_means').values())               # how they got the pattern is Act 2's one line: a side story goes before it
        did.pop(next((i for i in range(1, len(did) - 2) if did[i] not in kept), 1))
    s.blit(small.render('WHAT EACH OF YOU DID' if each else X['left'], True, AMBER), (x1, y0))
    y = y0 + 28
    for r in rows:
        pygame.draw.circle(s, VIOLET, (x1 + 4, y + 8), 2)
        for ln in r:
            s.blit(lf.render(ln, True, INK), (x1 + 18, y))
            y += fh
        y += gap
    s.blit(small.render(X['right'], True, AMBER), (x2, y0))
    y = y0 + 28
    for who, what in P['remembers']:
        s.blit(mid.render(who, True, VIOLET), (x2, y))
        y += 22
        for ln in wrap(what, font, w2):
            s.blit(font.render(ln, True, INK), (x2, y))
            y += 22
        y += 8
    pygame.draw.line(s, (60, 58, 78), (30, low + 6), (w - 30, low + 6))
    s.blit(small.render(X['bottom'], True, AMBER), (30, low + 16))
    for i, ln in enumerate(bottom):
        s.blit(font.render(ln, True, INK), (30, low + 36 + i * 20))
    if foot:
        s.blit(small.render(foot, True, DIM), ((w - small.size(foot)[0]) // 2, h - 24))
    return len(did)


def keep(P, folder, each=False):
    s = pygame.Surface((W, TALL))
    draw_crew(s, P, 'Children of the Rift, Part One.  %s.  Day %d.' % (', '.join(P['crew']), P['day']), each)
    os.makedirs(folder, exist_ok=True)
    stem = re.sub(r'[^a-z0-9]+', '-', P['name'].lower()).strip('-')
    n, path = 1, os.path.join(folder, 'crew_%s.png' % stem)
    while os.path.exists(path):
        n += 1
        path = os.path.join(folder, 'crew_%s_%d.png' % (stem, n))
    pygame.image.save(s, path)
    return path

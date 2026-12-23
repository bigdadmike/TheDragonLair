"""The Ninth Lamp - a look mockup (Doc, 2026-12-01). Pygame, pixel art drawn in code, no borrowed art.

Two screens:
  1. Wickmere Cross at dusk: the First lamp lights the square; outside its reach the dark is blue and cold.
     Oswin, the old lamplighter, says the lamp words. The four heroes stand in the light. Owed dead wait in the dark.
  2. A fight on the grid (seven wide at most, K5): lit squares and dark squares, the party and the owed dead,
     the turn order, and the roll shown.

Run:  python mock.py            (opens a window; Space switches screen, arrows walk the lead hero, Esc quits)
      python mock.py --shots D  (writes the two screens as PNGs into folder D, no window)

The hero names are SAMPLES for the mockup only (Galen, Elspet, Celyn, Brannoc); they have not been through the
names check. Oswin and the lamp words are from the story bible.
"""
import math
import os
import random
import sys

import pygame

T = 16          # tile size in art pixels
Z = 3           # each art pixel drawn 3x3 on screen
TS = T * Z      # 48 screen pixels a tile
COLS, ROWS = 20, 13
W, H = COLS * TS, ROWS * TS + 120

PAL = {
    'grass': [(62, 92, 48), (70, 102, 52), (56, 84, 44), (78, 110, 58)],
    'cobble': [(118, 112, 104), (104, 98, 92), (132, 126, 116), (92, 86, 80)],
    'dirt': [(118, 92, 62), (108, 84, 56), (128, 100, 68)],
    'wall': [(148, 136, 120), (128, 116, 102), (160, 148, 130)],
    'roof': [(122, 58, 40), (104, 48, 34), (140, 70, 46)],
    'wood': [(96, 66, 40), (82, 56, 34), (110, 76, 46)],
    'water': [(46, 72, 104), (54, 84, 118), (40, 64, 94)],
    'leaf': [(42, 74, 40), (50, 86, 46), (36, 64, 34), (60, 96, 52)],
}


def tile(kind, seed):
    """One 16x16 tile, drawn pixel by pixel."""
    r = random.Random(hash((kind, seed)) & 0xffffffff)
    s = pygame.Surface((T, T))
    p = PAL.get(kind, PAL['grass'])
    if kind == 'cobble':
        s.fill((70, 66, 62))
        for y0 in range(0, T, 4):
            off = 2 if (y0 // 4) % 2 else 0
            for x0 in range(-off, T, 4):
                c = r.choice(p)
                pygame.draw.rect(s, c, (x0 + 1, y0 + 1, 3, 3))
                s.set_at((max(0, x0 + 1), y0 + 1), tuple(min(255, v + 18) for v in c))
    elif kind == 'wall':
        s.fill((96, 88, 78))
        for y0 in range(0, T, 4):
            off = 4 if (y0 // 4) % 2 else 0
            for x0 in range(-off, T, 8):
                pygame.draw.rect(s, r.choice(p), (x0 + 1, y0 + 1, 7, 3))
    elif kind == 'roof':
        s.fill((80, 36, 26))
        for y0 in range(0, T, 3):
            off = 2 if (y0 // 3) % 2 else 0
            for x0 in range(-off, T, 4):
                pygame.draw.rect(s, r.choice(p), (x0, y0, 3, 2))
    elif kind == 'water':
        s.fill(p[0])
        for _ in range(10):
            x, y = r.randrange(T - 3), r.randrange(T)
            pygame.draw.line(s, (90, 122, 150), (x, y), (x + 2, y))
    else:
        s.fill(p[0])
        for _ in range(60):
            s.set_at((r.randrange(T), r.randrange(T)), r.choice(p))
        if kind == 'grass':
            for _ in range(5):
                x, y = r.randrange(1, T - 1), r.randrange(2, T)
                s.set_at((x, y), (92, 126, 66))
                s.set_at((x, y - 1), (92, 126, 66))
    return s


def person(tunic, hair, skin=(214, 170, 130), cloak=None, pale=False, staff=False, beard=False):
    """A 16x16 person seen from the 3/4 view."""
    s = pygame.Surface((T, T), pygame.SRCALPHA)
    if pale:
        skin, tunic, hair = (170, 186, 196), (90, 104, 122), (120, 130, 140)
    pygame.draw.ellipse(s, (0, 0, 0, 90), (3, 13, 10, 3))                      # shadow
    if cloak:
        pygame.draw.polygon(s, cloak, [(4, 6), (12, 6), (13, 14), (3, 14)])
    pygame.draw.rect(s, tunic, (5, 7, 6, 5))                                   # body
    pygame.draw.rect(s, (60, 46, 36), (5, 12, 2, 3))                           # legs
    pygame.draw.rect(s, (60, 46, 36), (9, 12, 2, 3))
    pygame.draw.rect(s, skin, (5, 2, 6, 5))                                    # head
    pygame.draw.rect(s, hair, (5, 1, 6, 2))
    s.set_at((6, 4), (30, 24, 20) if not pale else (40, 50, 70))              # eyes
    s.set_at((9, 4), (30, 24, 20) if not pale else (40, 50, 70))
    if beard:
        pygame.draw.rect(s, (220, 220, 214), (5, 5, 6, 3))
    if staff:
        pygame.draw.line(s, (120, 92, 60), (13, 1), (13, 15))
        s.set_at((12, 1), (230, 190, 90))
    return s


def lamp_post():
    """A great lamp of the King's Road: an iron post two tiles tall and a glass head with a flame."""
    s = pygame.Surface((T, T * 2), pygame.SRCALPHA)
    pygame.draw.rect(s, (40, 36, 34), (7, 6, 2, 26))
    pygame.draw.rect(s, (40, 36, 34), (5, 28, 6, 3))
    pygame.draw.rect(s, (60, 54, 50), (4, 1, 8, 7))
    pygame.draw.rect(s, (255, 214, 120), (5, 2, 6, 5))
    pygame.draw.rect(s, (255, 248, 210), (7, 3, 2, 3))
    return s


def tree():
    s = pygame.Surface((T * 2, T * 2), pygame.SRCALPHA)
    r = random.Random(4)
    pygame.draw.rect(s, (82, 58, 36), (14, 18, 4, 12))
    for _ in range(140):
        a, d = r.uniform(0, 6.28), r.uniform(0, 11)
        x, y = 16 + math.cos(a) * d, 12 + math.sin(a) * d * 0.85
        pygame.draw.rect(s, r.choice(PAL['leaf']), (int(x), int(y), 2, 2))
    return s


def scale(surf):
    return pygame.transform.scale(surf, (surf.get_width() * Z, surf.get_height() * Z))


def outlined(font, text, colour, out=(0, 0, 0)):
    base = font.render(text, False, colour)
    s = pygame.Surface((base.get_width() + 2, base.get_height() + 2), pygame.SRCALPHA)
    for dx, dy in ((0, 1), (2, 1), (1, 0), (1, 2)):
        s.blit(font.render(text, False, out), (dx, dy))
    s.blit(base, (1, 1))
    return s


HEROES = [('Galen', (150, 60, 50), (70, 50, 40), 'fighter'), ('Elspet', (220, 210, 180), (180, 150, 90), 'cleric'),
          ('Celyn', (60, 90, 70), (40, 30, 26), 'rogue'), ('Brannoc', (70, 70, 140), (150, 150, 150), 'wizard')]


class Town:
    """Wickmere Cross at dusk."""
    LAMP = (9, 6)

    def __init__(self):
        self.map = [['grass'] * COLS for _ in range(ROWS)]
        for y in range(ROWS):
            for x in range(COLS):
                if 5 <= x <= 13 and 3 <= y <= 9:
                    self.map[y][x] = 'cobble'
                elif y == 6 or x == 9:
                    self.map[y][x] = 'dirt'
        for x in range(COLS):
            self.map[12][x] = 'water' if x > 14 else self.map[12][x]
        self.houses = [(1, 1, 4, 3), (15, 1, 4, 3), (1, 8, 3, 3), (15, 7, 4, 3)]
        self.lead = [8, 7]
        self.tiles = {}

    def light(self, x, y):
        """0 (dark) to 1 (full light): the First lamp's reach, plus the windows."""
        lx, ly = self.LAMP
        d = math.hypot(x - lx, y - ly)
        v = max(0.0, min(1.0, (4.6 - d) / 2.2))
        return v

    def draw(self, screen, font, small, t):
        for y in range(ROWS):
            for x in range(COLS):
                k = (self.map[y][x], (x * 7 + y * 13) % 5)
                if k not in self.tiles:
                    self.tiles[k] = scale(tile(*k))
                screen.blit(self.tiles[k], (x * TS, y * TS))
        for hx, hy, hw, hh in self.houses:                           # houses: roof rows, then the front wall
            for yy in range(hy, hy + hh):
                for xx in range(hx, hx + hw):
                    kind = 'roof' if yy < hy + hh - 1 else 'wall'
                    k = (kind, (xx + yy) % 5)
                    if k not in self.tiles:
                        self.tiles[k] = scale(tile(*k))
                    screen.blit(self.tiles[k], (xx * TS, yy * TS))
            fy = (hy + hh - 1) * TS
            pygame.draw.rect(screen, (70, 46, 28), (hx * TS + TS + 12, fy + 12, 24, 36))          # door
            pygame.draw.rect(screen, (255, 196, 96), (hx * TS + 9, fy + 12, 18, 15))               # a lit window
            if hw > 3:
                pygame.draw.rect(screen, (255, 196, 96), ((hx + hw - 1) * TS + 15, fy + 12, 18, 15))
        screen.blit(scale(tree()), (3 * TS - 12, 4 * TS))
        screen.blit(scale(tree()), (15 * TS, 10 * TS - 24))
        dead = [(2, 11), (18, 5), (17, 11), (1, 6)]
        for x, y in dead:                                            # the owed dead, waiting where the light ends
            screen.blit(scale(person(None, None, pale=True)), (x * TS, y * TS))
        lx, ly = self.LAMP
        screen.blit(scale(lamp_post()), (lx * TS, (ly - 1) * TS - 12))
        oswin = (10, 5)
        screen.blit(scale(person((92, 84, 70), (200, 200, 196), cloak=(70, 64, 56), staff=True, beard=True)), (oswin[0] * TS, oswin[1] * TS))
        pos = [tuple(self.lead), (self.lead[0] - 1, self.lead[1]), (self.lead[0], self.lead[1] + 1), (self.lead[0] - 1, self.lead[1] + 1)]
        for (x, y), (name, tunic, hair, _) in zip(pos, HEROES):
            screen.blit(scale(person(tunic, hair, cloak=(60, 50, 44) if name == 'Brannoc' else None)), (x * TS, y * TS))
        # dusk: everything darkens to cold blue, except where the lamp and the windows reach
        shade = pygame.Surface((W, ROWS * TS), pygame.SRCALPHA)
        for y in range(ROWS * 2):
            for x in range(COLS * 2):
                v = self.light(x / 2.0, y / 2.0)
                flick = 0.04 * math.sin(t * 7 + x * 0.3) if v > 0 else 0
                a = int(185 * (1 - min(1, v + flick)))
                shade.fill((10, 16, 40, a), (x * TS // 2, y * TS // 2, TS // 2, TS // 2))
        screen.blit(shade, (0, 0))
        glow = pygame.Surface((TS * 10, TS * 10))                    # a warm wash, strongest at the flame
        glow.fill((0, 0, 0))
        for r in range(TS * 5, 0, -4):
            k = (1 - r / (TS * 5.0)) ** 2
            pygame.draw.circle(glow, (int(70 * k), int(46 * k), int(16 * k)), (TS * 5, TS * 5), r)
        screen.blit(glow, ((lx + 0.5) * TS - TS * 5, (ly - 0.3) * TS - TS * 5), special_flags=pygame.BLEND_RGB_ADD)
        for x, y in dead:                                            # their eyes still show in the dark
            pygame.draw.rect(screen, (150, 200, 255), (x * TS + 18, y * TS + 12, 3, 3))
            pygame.draw.rect(screen, (150, 200, 255), (x * TS + 27, y * TS + 12, 3, 3))
        line1 = outlined(font, '"One for the road, and one for the door,', (255, 226, 140))
        line2 = outlined(font, 'and one for whoever comes after."', (255, 226, 140))
        bx = oswin[0] * TS + TS // 2
        screen.blit(line1, (bx - line1.get_width() // 2, oswin[1] * TS - 52))
        screen.blit(line2, (bx - line2.get_width() // 2, oswin[1] * TS - 30))
        name = outlined(small, 'Oswin, the old lamplighter', (220, 210, 190))
        screen.blit(name, (bx - name.get_width() // 2, oswin[1] * TS + TS + 2))
        self.footer(screen, font, small, 'Wickmere Cross. Dusk. The First lamp is lit.',
                    'You stand in the light. Past its edge the road is dark, and something in the dark is counting.')

    def footer(self, screen, font, small, a, b):
        y0 = ROWS * TS
        pygame.draw.rect(screen, (24, 19, 15), (0, y0, W, 120))
        pygame.draw.line(screen, (150, 110, 60), (0, y0), (W, y0), 2)
        screen.blit(outlined(font, a, (240, 200, 120)), (14, y0 + 10))
        screen.blit(small.render(b, True, (210, 200, 186)), (14, y0 + 38))
        for i, (name, tunic, hair, cls) in enumerate(HEROES):
            x = 14 + i * 236
            screen.blit(pygame.transform.scale(person(tunic, hair), (40, 40)), (x, y0 + 66))
            screen.blit(small.render('%s  (%s)' % (name, cls), True, (230, 220, 200)), (x + 46, y0 + 68))
            pygame.draw.rect(screen, (60, 30, 24), (x + 46, y0 + 90, 150, 9))
            pygame.draw.rect(screen, (110, 190, 90), (x + 46, y0 + 90, 150 - i * 18, 9))


class Board:
    """A fight on the grid: seven wide, five deep; lit squares near the lamp, dark squares beyond (K5)."""
    COLS, ROWS = 7, 5
    CELL = 96

    def draw(self, screen, font, small, t):
        screen.fill((18, 15, 12))
        ox, oy = (W - self.COLS * self.CELL) // 2, 64
        screen.blit(outlined(font, 'A FIGHT ON THE ROAD: the owed dead come out of the dark', (240, 200, 120)), (ox, 18))
        lit = {(x, y) for x in range(self.COLS) for y in range(self.ROWS) if math.hypot(x - 1, y - 2) < 2.6}
        for y in range(self.ROWS):
            for x in range(self.COLS):
                r = pygame.Rect(ox + x * self.CELL, oy + y * self.CELL, self.CELL, self.CELL)
                screen.blit(pygame.transform.scale(tile('cobble' if (x, y) in lit else 'dirt', x * 5 + y), (self.CELL, self.CELL)), r)
                if (x, y) not in lit:
                    sh = pygame.Surface((self.CELL, self.CELL), pygame.SRCALPHA)
                    sh.fill((10, 16, 44, 150))
                    screen.blit(sh, r)
                pygame.draw.rect(screen, (40, 34, 28), r, 1)
        lamp = pygame.transform.scale(lamp_post(), (self.CELL // 2, self.CELL))
        screen.blit(lamp, (ox + 1 * self.CELL + self.CELL // 4, oy + 2 * self.CELL - self.CELL // 2))
        tokens = [((0, 1), HEROES[0]), ((0, 3), HEROES[1]), ((2, 1), HEROES[2]), ((1, 4), HEROES[3])]
        for (x, y), (name, tunic, hair, _) in tokens:
            screen.blit(pygame.transform.scale(person(tunic, hair), (self.CELL - 16, self.CELL - 16)), (ox + x * self.CELL + 8, oy + y * self.CELL + 4))
            screen.blit(outlined(small, name, (235, 225, 205)), (ox + x * self.CELL + 6, oy + y * self.CELL + self.CELL - 20))
        foes = [(4, 1, 'Owed clerk'), (5, 2, 'Owed clerk'), (6, 3, 'Owed reeve')]
        for x, y, n in foes:
            screen.blit(pygame.transform.scale(person(None, None, pale=True), (self.CELL - 16, self.CELL - 16)), (ox + x * self.CELL + 8, oy + y * self.CELL + 4))
            screen.blit(outlined(small, n, (170, 200, 240)), (ox + x * self.CELL + 4, oy + y * self.CELL + self.CELL - 20))
        sel = pygame.Rect(ox + 2 * self.CELL, oy + 1 * self.CELL, self.CELL, self.CELL)
        pygame.draw.rect(screen, (255, 210, 110), sel, 3)
        y0 = oy + self.ROWS * self.CELL + 12
        screen.blit(small.render('Turns:  Celyn  >  Owed clerk  >  Galen  >  Elspet  >  Owed reeve  >  Brannoc  >  Owed clerk', True, (240, 200, 120)), (ox, y0))
        screen.blit(small.render('[ROLL] Celyn attacks the owed clerk: d20 14 +5 = 19 vs AC 12. HIT. 1d6+3 = 7.', True, (232, 180, 90)), (ox, y0 + 26))
        screen.blit(small.render('Lit squares: the lamp\'s reach. A turn begun in the dark adds to the dark\'s tally; the dark takes a journal line at the end.', True, (190, 180, 170)), (ox, y0 + 52))
        screen.blit(small.render('Celyn:  1 Attack   2 Move   3 Hide in the light\'s edge   4 Burn a memory to reroll (once)', True, (230, 220, 200)), (ox, y0 + 80))


def main():
    shots = None
    if '--shots' in sys.argv:
        shots = sys.argv[sys.argv.index('--shots') + 1]
        os.environ['SDL_VIDEODRIVER'] = 'dummy'
    pygame.init()
    screen = pygame.display.set_mode((W, H))
    pygame.display.set_caption('The Ninth Lamp - look mockup')
    font = pygame.font.SysFont('dejavuserif,georgia,serif', 20, bold=True)
    small = pygame.font.SysFont('dejavusans,segoeui,arial', 15)
    town, board = Town(), Board()
    if shots:
        os.makedirs(shots, exist_ok=True)
        town.draw(screen, font, small, 0.0)
        pygame.image.save(screen, os.path.join(shots, 'nl_town.png'))
        board.draw(screen, font, small, 0.0)
        pygame.image.save(screen, os.path.join(shots, 'nl_fight.png'))
        print('saved')
        return
    clock, which, t = pygame.time.Clock(), 0, 0.0
    while True:
        for e in pygame.event.get():
            if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
                return
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_SPACE:
                    which = 1 - which
                dx = {pygame.K_LEFT: -1, pygame.K_RIGHT: 1}.get(e.key, 0)
                dy = {pygame.K_UP: -1, pygame.K_DOWN: 1}.get(e.key, 0)
                town.lead[0] = max(1, min(COLS - 1, town.lead[0] + dx))
                town.lead[1] = max(0, min(ROWS - 2, town.lead[1] + dy))
        t += clock.tick(30) / 1000.0
        (town if which == 0 else board).draw(screen, font, small, t)
        pygame.display.flip()


if __name__ == '__main__':
    main()

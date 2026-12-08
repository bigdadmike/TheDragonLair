"""make_portraits.py - the starter gallery (AH-2): a dozen busts in our own pixels, written to portraits/ as PNGs.
The game treats them exactly like a picture the player drops in. Run: python tools/make_portraits.py"""
import os
import random
import sys

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
import pygame  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from altered import looks  # noqa: E402

N = 64


def shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c)


def bust(seed, skin, hair, cut, col, armor, small=False, beard=False, old=False, ears=False):
    r = random.Random(seed)
    s = pygame.Surface((N, N))
    # a lamp-lit wall behind: dark, warm at the upper left
    for y in range(N):
        for x in range(N):
            d = ((x - 14) ** 2 + (y - 10) ** 2) ** 0.5
            k = max(0.0, 1 - d / 70.0)
            s.set_at((x, y), (int(16 + 30 * k) + r.randint(-3, 3), int(14 + 20 * k) + r.randint(-3, 3), int(34 + 90 * k) + r.randint(-3, 3)))
    cy = 30 if not small else 33
    # shoulders and chest
    pygame.draw.ellipse(s, shade(col, 0.75), (6, cy + 16, 52, 40))
    pygame.draw.ellipse(s, col, (9, cy + 17, 42, 36))
    if armor in ('mail', 'plate'):
        for yy in range(cy + 22, N, 3):
            pygame.draw.line(s, (150, 152, 160) if armor == 'mail' else (176, 180, 190), (12, yy), (50, yy))
        pygame.draw.arc(s, (200, 204, 212), (18, cy + 12, 28, 16), 3.3, 6.1, 2)
    elif armor == 'leather':
        pygame.draw.line(s, (70, 50, 34), (22, cy + 20), (40, N - 2), 3)
    elif armor == 'robe':
        pygame.draw.polygon(s, shade(col, 0.6), [(26, cy + 18), (38, cy + 18), (32, cy + 34)])
    # neck, head
    pygame.draw.rect(s, shade(skin, 0.8), (27, cy + 8, 10, 12))
    pygame.draw.ellipse(s, skin, (19, cy - 18, 26, 32))
    pygame.draw.ellipse(s, shade(skin, 0.86), (33, cy - 16, 12, 30))                  # the side away from the lamp
    if ears:
        pygame.draw.polygon(s, skin, [(19, cy - 6), (13, cy - 12), (20, cy - 1)])
        pygame.draw.polygon(s, shade(skin, 0.86), [(45, cy - 6), (51, cy - 12), (44, cy - 1)])
    # eyes, brow, nose, mouth
    for ex in (26, 37):
        pygame.draw.rect(s, (240, 236, 226), (ex - 2, cy - 5, 5, 3))
        pygame.draw.rect(s, (40, 60, 80) if seed % 2 else (70, 50, 30), (ex, cy - 5, 2, 3))
        pygame.draw.line(s, shade(hair or (90, 70, 60), 0.7), (ex - 3, cy - 8), (ex + 3, cy - 8 - (1 if ex < 30 else 0)))
    pygame.draw.line(s, shade(skin, 0.7), (32, cy - 3), (33, cy + 3))
    pygame.draw.line(s, (130, 70, 66), (28, cy + 8), (36, cy + 8))
    if old:
        pygame.draw.line(s, shade(skin, 0.72), (23, cy + 2), (26, cy + 5))
        pygame.draw.line(s, shade(skin, 0.72), (41, cy + 2), (38, cy + 5))
    # hair
    if cut == 'hood up':
        pygame.draw.ellipse(s, shade(col, 0.55), (15, cy - 24, 34, 30), 6)
        pygame.draw.rect(s, shade(col, 0.55), (15, cy - 8, 5, 26))
        pygame.draw.rect(s, shade(col, 0.5), (44, cy - 8, 5, 26))
    elif hair:
        pygame.draw.ellipse(s, hair, (18, cy - 22, 28, 16))
        pygame.draw.rect(s, hair, (18, cy - 15, 4, 8))
        pygame.draw.rect(s, shade(hair, 0.8), (42, cy - 15, 4, 8))
        if cut == 'long':
            pygame.draw.rect(s, hair, (16, cy - 12, 5, 30))
            pygame.draw.rect(s, shade(hair, 0.8), (43, cy - 12, 5, 30))
        elif cut == 'tied back':
            pygame.draw.ellipse(s, shade(hair, 0.8), (42, cy - 6, 8, 14))
        for _ in range(14):
            x, y = r.randint(19, 44), r.randint(cy - 21, cy - 12)
            s.set_at((x, y), shade(hair, 1.2))
    if beard and hair:
        pygame.draw.polygon(s, hair, [(22, cy + 4), (42, cy + 4), (38, cy + 20), (26, cy + 20)])
        pygame.draw.line(s, (110, 60, 56), (29, cy + 8), (35, cy + 8))
    return pygame.transform.scale(s, (256, 256))


GALLERY = [  # name, skin, hair, cut, colour, wearing (drawn as), extras
    ('night-runner', 'tan', 'neon pink', 'short', 'yellow', 'leather', {}),
    ('quiet-fixer', 'brown', 'black', 'tied back', 'purple', 'robe', {}),
    ('wire-splicer', 'fair', 'neon blue', 'long', 'teal', 'clothes', {}),
    ('stairwell-medic', 'olive', 'black', 'short', 'white', 'leather', {}),
    ('door-enforcer', 'dark', 'none', 'short', 'black', 'mail', dict(beard=False)),
    ('tower-kid', 'fair', 'fair', 'long', 'blue', 'clothes', {}),
    ('yard-hand', 'tan', 'brown', 'short', 'orange', 'leather', dict(beard=True)),
    ('chrome-face', 'chrome', 'white', 'short', 'grey', 'plate', {}),
    ('hooded-courier', 'olive', 'black', 'hood up', 'red', 'leather', {}),
    ('old-clinic-hand', 'brown', 'white', 'tied back', 'olive', 'clothes', dict(old=True)),
    ('acid-singer', 'fair', 'acid green', 'long', 'purple', 'clothes', {}),
    ('market-shark', 'tan', 'black', 'short', 'red', 'robe', dict(beard=True)),
]


def main(folder=None):
    folder = folder or looks.PORTRAITS
    os.makedirs(folder, exist_ok=True)
    pygame.init()
    pygame.display.set_mode((8, 8))
    for i, (name, skin, hair, cut, col, armor, extra) in enumerate(GALLERY):
        img = bust(i + 1, looks.rgb(looks.SKINS, skin), looks.rgb(looks.HAIRS, hair), cut, looks.rgb(looks.COLORS, col), armor, **extra)
        pygame.image.save(img, os.path.join(folder, '%s.png' % name))
    return len(GALLERY)


if __name__ == '__main__':
    print('portraits:', main())

"""make_art.py - draws Split Horizon's scene pictures (the graphics push, owner 2026-11-25 12:37: "you can add graphics,
i wanted the core solid 1st"). Flat neon silhouettes in the splash style (Shakespeare's five splashes), drawn in code,
baked to PNG under data/art/. The game only loads the PNGs; run this again to redraw them.

    python tools/make_art.py            (needs Pillow; the game itself does not)

Each picture is 960x240: a strip that sits over the console, like the talking heads and scene panes of the old games.
"""
import json
import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'data', 'art')
W, H, S = 960, 240, 2                        # drawn at 2x, then halved: soft edges without a blur

NIGHT = (7, 6, 13)
INK = (2, 2, 6)
MAGENTA = (255, 46, 196)
CYAN = (32, 224, 255)
AMBER = (255, 176, 0)
GREEN = (124, 255, 178)
VIOLET = (201, 168, 255)
TEAL = (111, 227, 216)
RED = (255, 85, 85)
STEEL = (120, 128, 136)


def font(size):
    for name in ('DejaVuSansMono-Bold.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf', 'consolab.ttf'):
        try:
            return ImageFont.truetype(name, size * S)
        except OSError:
            continue
    return ImageFont.load_default()


class Pic:
    def __init__(self, sky_top, sky_bottom, seed):
        self.im = Image.new('RGB', (W * S, H * S), NIGHT)
        self.d = ImageDraw.Draw(self.im, 'RGBA')
        self.r = random.Random(seed)
        for y in range(H * S):
            t = y / (H * S - 1)
            c = tuple(int(a + (b - a) * t) for a, b in zip(sky_top, sky_bottom))
            self.d.line([(0, y), (W * S, y)], fill=c)

    def p(self, *xy):
        return [v * S for v in xy]

    def rect(self, x0, y0, x1, y1, fill, outline=None, width=1):
        self.d.rectangle(self.p(x0, y0, x1, y1), fill=fill, outline=outline, width=width * S)

    def poly(self, points, fill):
        self.d.polygon([(x * S, y * S) for x, y in points], fill=fill)

    def ellipse(self, x0, y0, x1, y1, fill=None, outline=None, width=1):
        self.d.ellipse(self.p(x0, y0, x1, y1), fill=fill, outline=outline, width=width * S)

    def line(self, points, fill, width=1):
        self.d.line([(x * S, y * S) for x, y in points], fill=fill, width=width * S)

    def text(self, x, y, words, fill, size=14, anchor='la'):
        self.d.text((x * S, y * S), words, fill=fill, font=font(size), anchor=anchor)

    def skyline(self, base, color, count=18, low=40, high=150, windows=None):
        x = -10
        while x < W:
            w = self.r.randint(30, 80)
            h = self.r.randint(low, high)
            self.rect(x, base - h, x + w, base, color)
            if windows:
                for wy in range(base - h + 8, base - 6, 12):
                    for wx in range(x + 6, x + w - 6, 10):
                        if self.r.random() < 0.18:
                            self.rect(wx, wy, wx + 4, wy + 5, windows + (150,))
            x += w + self.r.randint(-4, 6)

    def rain(self, count=260, color=(160, 170, 210, 70)):
        for _ in range(count):
            x, y = self.r.randint(0, W), self.r.randint(-20, H)
            self.line([(x, y), (x - 4, y + 18)], color)

    def sign(self, x, y, w, h, color, words='', ink=INK, size=14):
        self.rect(x - 2, y - 2, x + w + 2, y + h + 2, color[:3] + (60,))
        self.rect(x, y, x + w, y + h, color)
        if words:
            self.text(x + w / 2, y + h / 2, words, ink, size, anchor='mm')

    def person(self, x, ground, height, color=INK, hair=None, coat=False, rim=None):
        """A standing silhouette: head, shoulders, coat or legs. rim: a neon edge on one side."""
        head = height * 0.13
        top = ground - height
        self.ellipse(x - head / 2, top, x + head / 2, top + head, fill=color)
        if hair:
            self.poly([(x - head / 2, top + head * 0.3), (x + head * 0.2, top - 2), (x + head * 1.1, top + head * 0.5), (x + head / 2, top + head * 0.6)], color)
        body = [(x - head * 1.1, top + head * 1.2), (x + head * 1.1, top + head * 1.2), (x + head * (1.5 if coat else 0.8), ground), (x - head * (1.5 if coat else 0.8), ground)]
        self.poly(body, color)
        if rim:
            self.line([(x + head * 1.1, top + head * 1.2), (x + head * (1.5 if coat else 0.8), ground)], rim, 2)

    def caption(self, words, color=GREEN):
        self.rect(0, H - 22, W, H, (0, 0, 0, 150))
        self.text(12, H - 11, words, color, 11, anchor='lm')

    def save(self, name):
        out = self.im.resize((W, H), Image.LANCZOS)
        os.makedirs(OUT, exist_ok=True)
        out.save(os.path.join(OUT, name + '.png'), optimize=True)
        return name + '.png'


# ---------------------------------------------------------------- the pictures

def capsule():
    p = Pic((10, 8, 22), (22, 14, 38), 1)
    for i in range(6):                                   # a wall of capsule hatches
        for j in range(2):
            x, y = 40 + i * 150, 22 + j * 100
            p.rect(x, y, x + 130, y + 86, (26, 22, 44), outline=(60, 54, 90))
            p.ellipse(x + 40, y + 18, x + 90, y + 68, fill=(14, 12, 26), outline=(80, 72, 120))
    p.rect(330, 122, 460, 208, (40, 30, 20), outline=AMBER)    # one hatch open, lit
    p.rect(338, 130, 452, 200, (255, 176, 0, 70))
    p.rect(360, 168, 430, 186, (20, 20, 26), outline=GREEN)    # the deck on the shelf
    p.text(395, 177, 'sYn3rgy', GREEN, 9, anchor='mm')
    p.sign(700, 150, 180, 26, CYAN, 'CAPSULE 22', size=12)
    p.caption('Port Meridian. 04:40. A capsule hotel, a second-hand deck, and a program that came with it.')
    return p.save('capsule')


def noodle():
    p = Pic((12, 8, 24), (30, 16, 40), 2)
    p.skyline(150, (16, 12, 30), windows=MAGENTA)
    p.poly([(330, 92), (630, 92), (650, 112), (310, 112)], MAGENTA)
    p.rect(340, 80, 620, 92, AMBER)
    p.rect(350, 112, 610, 190, (14, 10, 20))
    p.rect(360, 118, 600, 160, (255, 176, 0, 200))
    p.rect(352, 160, 608, 166, CYAN)
    p.person(420, 160, 70, INK)                          # the cook
    p.person(520, 214, 120, INK, hair=True, coat=True, rim=CYAN)   # Marrow, waiting
    p.sign(60, 40, 40, 120, MAGENTA, '', size=12)
    p.sign(840, 50, 90, 34, AMBER, '24h', size=14)
    p.rain()
    p.caption('Neon Row. Marrow pays in cash at a noodle stand that has never served a noodle.', AMBER)
    return p.save('noodle')


def clinic():
    p = Pic((200, 226, 230), (150, 184, 196), 3)        # white light, for once
    p.rect(0, 170, W, H, (120, 150, 160))
    for x in range(60, W, 180):
        p.rect(x, 30, x + 120, 38, (255, 255, 255))
    p.rect(300, 120, 640, 150, (230, 240, 244), outline=(90, 110, 120))     # the bed
    p.ellipse(310, 104, 344, 132, fill=(40, 50, 60))
    p.rect(700, 60, 800, 130, (20, 30, 36), outline=(90, 110, 120), width=2)  # the monitor
    beat = [(705, 100), (725, 100), (732, 80), (740, 116), (748, 96), (760, 100), (795, 100)]
    p.line(beat, GREEN, 2)
    p.text(750, 72, 'RESTORE OK', GREEN, 8, anchor='mm')
    p.sign(60, 50, 210, 30, (40, 120, 200), 'BRIGHTWATER 14', ink=(255, 255, 255), size=13)
    p.person(860, 214, 130, (60, 76, 86))               # a nurse who does not look at you
    p.caption('Brightwater 14. "Welcome back. On a scale of one to five, how continuous do you feel?"', (230, 245, 250))
    return p.save('clinic')


def commons():
    p = Pic((8, 10, 24), (24, 18, 44), 4)
    p.skyline(214, (14, 12, 28), low=80, high=190, windows=CYAN)
    p.rect(0, 214, W, H, (10, 8, 18))
    for i in range(8):                                   # the Commons leaderboard, handles in rows
        p.rect(560, 40 + i * 18, 900, 54 + i * 18, (0, 40, 50, 200) if i % 2 else (0, 30, 40, 200))
        p.text(570, 47 + i * 18, '%d  %s' % (i + 1, ['SALTWIRE', 'MAKO', 'R1VET', 'KESTREL?', 'GHOSTGRID', 'NIGHTJAR', 'LOWTIDE', 'YOU'][i]), CYAN, 9, anchor='lm')
    p.sign(560, 18, 340, 18, CYAN, 'THE COMMONS', size=11)
    p.person(150, 214, 140, INK, coat=True, rim=MAGENTA)
    p.person(240, 214, 120, INK, hair=True, rim=CYAN)
    p.rain(200)
    p.caption('The Commons. The board is busier, and somebody is running your routes.', CYAN)
    return p.save('commons')


def yard():
    p = Pic((14, 10, 26), (34, 22, 40), 5)
    p.skyline(140, (18, 14, 30), low=30, high=90)
    p.rect(0, 140, W, H, (24, 20, 28))
    for x in (140, 330, 520, 710):                       # iron well caps, fish stalls on top
        p.ellipse(x - 70, 168, x + 70, 202, fill=(52, 46, 56), outline=(110, 100, 120))
        p.rect(x - 50, 120, x + 50, 176, (30, 24, 34))
        p.poly([(x - 60, 120), (x + 60, 120), (x + 50, 108), (x - 50, 108)], (90, 40, 60))
        p.ellipse(x - 90, 158, x + 90, 212, outline=VIOLET + (90,), width=2)    # the hum, rings in the ground
    p.person(560, 200, 120, INK, hair=True, rim=VIOLET)  # Wren
    for i in range(3):
        p.ellipse(560 - 40 - i * 30, 196 - 8 - i * 6, 560 + 40 + i * 30, 204 + 8 + i * 6, outline=VIOLET + (140 - i * 40,), width=2)
    p.sign(40, 30, 220, 26, TEAL, "SPINNER'S YARD", size=13)
    p.caption("The Spinner's Yard. Pavement is a lid. Put your hand on it.", VIOLET)
    return p.save('yard')


def juno():
    p = Pic((10, 8, 22), (26, 16, 36), 6)
    for i in range(6):
        p.rect(40 + i * 150, 30, 170 + i * 150, 116, (26, 22, 44), outline=(60, 54, 90))
    p.person(480, 220, 170, INK, coat=True, rim=(220, 220, 240))
    p.rect(456, 120, 504, 124, (210, 210, 230))         # silver at the cuffs
    p.ellipse(470, 98, 490, 112, outline=VIOLET, width=2)
    p.caption('Juno. Arcane school, corp-trained, a hall badge with the name filed off.', VIOLET)
    return p.save('juno')


def copy():
    p = Pic((4, 6, 12), (10, 12, 22), 7)
    for i in range(40):
        x = p.r.randint(0, W)
        p.line([(x, 0), (x, H)], (0, 80, 60, 40))
    p.person(300, 220, 170, (0, 40, 30), rim=GREEN)
    p.person(660, 220, 170, (0, 40, 30), rim=GREEN)
    for y in range(40, 200, 6):                         # the copy flickers
        if p.r.random() < 0.5:
            p.rect(600, y, 720, y + 2, (124, 255, 178, 60))
    p.text(480, 120, '=', GREEN, 40, anchor='mm')
    p.caption('COPY> You scan twice. You always take the side data. I know because I am you.', GREEN)
    return p.save('copy')


def remainder():
    p = Pic((6, 4, 14), (14, 8, 26), 8)
    for i in range(9):                                   # faces that are not faces
        x = 80 + i * 100
        y = 70 + (i % 3) * 20
        p.ellipse(x - 28, y, x + 28, y + 70, outline=(CYAN if i % 2 else MAGENTA) + (160,), width=2)
        for k in range(5):
            p.rect(x - 24, y + 10 + k * 12, x + 24 - p.r.randint(0, 20), y + 12 + k * 12, (255, 255, 255, 40))
    p.caption('REMAINDER> We are the ones who got out. We are not in a vault. We are in the floor.', MAGENTA)
    return p.save('remainder')


def raid():
    p = Pic((20, 6, 14), (50, 10, 20), 9)
    p.skyline(150, (18, 10, 20), low=40, high=110)
    p.rect(0, 150, W, H, (24, 14, 20))
    for x in (160, 420, 680):                            # Tessellate vans, light bars
        p.rect(x, 140, x + 170, 196, (30, 30, 40))
        p.rect(x + 120, 120, x + 170, 150, (30, 30, 40))
        p.rect(x + 10, 132, x + 60, 140, RED)
        p.rect(x + 62, 132, x + 112, 140, (60, 120, 255))
        p.text(x + 60, 170, 'TESSELLATE', (200, 200, 210), 10, anchor='mm')
    p.rain(300, (220, 120, 140, 70))
    p.caption('Tessellate is hunting. Same vans, same night.', RED)
    return p.save('raid')


def vault():
    p = Pic((4, 6, 12), (8, 10, 20), 10)
    for row in range(5):                                 # rows of copies, receding
        y = 40 + row * 34
        scale = 1 - row * 0.12
        for i in range(int(14 / scale)):
            x = 20 + i * 70 * scale
            p.rect(x, y, x + 50 * scale, y + 26 * scale, (0, 30, 40), outline=CYAN + (120,))
            p.ellipse(x + 18 * scale, y + 5 * scale, x + 32 * scale, y + 19 * scale, fill=CYAN + (80,))
    p.person(480, 236, 150, INK, rim=AMBER)
    p.caption('The Continuity Vault. Thousands of rows. One of them has your handle, and it is awake.', CYAN)
    return p.save('vault')


def lattice():
    p = Pic((2, 6, 10), (4, 14, 20), 11)
    horizon = 110
    for i in range(-20, 21):                             # the grid floor of the net
        p.line([(W / 2 + i * 12, horizon), (W / 2 + i * 70, H)], (0, 255, 160, 60))
    for k in range(10):
        y = horizon + (H - horizon) * (k / 10) ** 1.8
        p.line([(0, y), (W, y)], (0, 255, 160, 50))
    for x, h, c in ((60, 40, CYAN), (900, 34, MAGENTA)):          # far towers only: the game draws the real net in front
        p.rect(x - 10, horizon - h, x + 10, horizon, c + (40,), outline=c + (120,))
    p.caption('The Lattice. Every system in Meridian, and every one of them is watching the clock.', GREEN)
    return p.save('lattice')


DISTRICTS = {
    # where each faction's systems are on the map of Meridian (x, y of the pin, on the 960x240 strip). The eight canon
    # districts (K2; Gandor RULINGS 1 A1): the money went uphill to the Spires, the old streets are the Wash, the seawall
    # and the pumps are the Shelf. Two factions share the Spires (Halvorsen-Kato keeps the exchange floor there).
    # All eight sit between x 160 and 800, so a window that shows the strip's middle 740 still shows every pin.
    'tessellate': ('The Deep Racks', 160, 70), 'aurelian': ('The Spires', 330, 45), 'halvorsen': ('The Spires', 330, 45),
    'brightwater': ('Clinic Row', 210, 150), 'commons': ('Lantern Market', 400, 200), '': ('Neon Row', 500, 110),
    'washline': ('The Wash', 590, 200), 'corvid': ('Dockside', 690, 145), 'authority': ('The Shelf', 790, 190),
}


def meridian():
    p = Pic((6, 8, 18), (10, 14, 26), 12)
    p.poly([(0, 0), (W, 0), (W, 120), (880, 200), (700, 240), (0, 240)], (16, 22, 34))   # land; the harbor bites in
    p.poly([(980, 120), (880, 200), (700, 250), (980, 250)], (6, 20, 40))
    for k in range(12):                                  # streets
        p.line([(k * 90, 0), (k * 90 - 60, 240)], (40, 52, 70), 1)
        p.line([(0, k * 22), (W, k * 22 + 30)], (30, 40, 56), 1)
    p.line([(0, 196), (300, 170), (560, 210), (700, 160), (960, 180)], VIOLET + (90,), 3)     # the ley, faint
    p.line([(120, 0), (330, 120), (500, 240)], VIOLET + (70,), 3)
    p.ellipse(380, 120, 420, 150, outline=VIOLET + (120,), width=2)   # the big crossing (the vault is over it)
    for name, x, y in dict.fromkeys(DISTRICTS.values()):      # one label a district, though two factions share one
        p.text(x, y - 18, name.upper(), (150, 170, 200), 9, anchor='mm')
    p.text(930, 225, 'HARBOR', (60, 110, 170), 10, anchor='rm')
    return p.save('meridian')


# ---------------------------------------------------------------- portraits: the talking heads (240x240)

class Head(Pic):
    def __init__(self, top, bottom, seed):
        global W, H
        W, H = 240, 240
        Pic.__init__(self, top, bottom, seed)

    def bust(self, skin, rim, hair=None, collar=None, hood=False, eyes=None):
        cx = 120
        self.poly([(30, 240), (60, 186), (180, 186), (210, 240)], skin)            # shoulders
        if collar:
            self.poly([(78, 186), (120, 214), (162, 186), (150, 170), (90, 170)], collar)
        self.rect(104, 150, 136, 190, skin)                                          # neck
        if hood:
            self.ellipse(60, 40, 180, 190, fill=skin)
        self.ellipse(78, 62, 162, 162, fill=skin)                                    # head
        self.line([(162, 112), (156, 150), (136, 168)], rim, 3)                      # rim light, one side
        self.line([(210, 240), (180, 186)], rim, 3)
        if hair:
            hair(self)
        if eyes:
            self.line([(96, 112), (112, 112)], eyes, 3)
            self.line([(128, 112), (144, 112)], eyes, 3)

    def plate(self, words, color):
        self.rect(0, 214, 240, 240, (0, 0, 0, 170))
        self.text(120, 227, words, color, 12, anchor='mm')

    def save(self, name):
        global W, H
        name = Pic.save(self, name)
        W, H = 960, 240
        return name


def p_marrow():
    p = Head((40, 20, 30), (70, 30, 40), 21)
    p.bust(INK, AMBER, hair=lambda q: q.poly([(74, 120), (78, 70), (120, 52), (166, 72), (168, 122), (150, 92), (92, 92)], (30, 20, 20)),
           collar=(60, 40, 20), eyes=AMBER)
    p.ellipse(158, 132, 166, 140, fill=AMBER)
    p.plate('MARROW', AMBER)
    return p.save('p_marrow')


def p_saltwire():
    p = Head((8, 20, 30), (12, 40, 60), 22)
    p.bust(INK, CYAN, hood=True, eyes=None)
    p.rect(88, 104, 152, 120, CYAN + (200,))                                         # a visor band
    p.plate('SALTWIRE', CYAN)
    return p.save('p_saltwire')


def p_wren():
    p = Head((26, 16, 40), (50, 30, 60), 23)
    p.bust(INK, VIOLET, hair=lambda q: (q.poly([(76, 110), (84, 64), (126, 54), (164, 76), (160, 100), (120, 80), (90, 96)], (20, 14, 28)),
                                         q.poly([(150, 120), (176, 160), (168, 210), (156, 208), (158, 160)], (20, 14, 28))), eyes=VIOLET)
    for i in range(3):
        p.ellipse(60 - i * 14, 196 - i * 6, 180 + i * 14, 236 + i * 6, outline=VIOLET + (120 - i * 35,), width=2)
    p.plate('WREN', VIOLET)
    return p.save('p_wren')


def p_juno():
    p = Head((16, 14, 30), (36, 30, 56), 24)
    p.bust(INK, (230, 230, 245), hair=lambda q: q.poly([(78, 104), (84, 66), (124, 56), (162, 70), (164, 96), (130, 76)], (24, 24, 34)),
           collar=(40, 40, 60), eyes=(230, 230, 245))
    p.rect(60, 228, 100, 232, (210, 210, 230))
    p.ellipse(110, 196, 130, 212, outline=VIOLET, width=2)                           # the filed-off badge
    p.plate('JUNO', VIOLET)
    return p.save('p_juno')


def p_odile():
    p = Head((30, 8, 24), (60, 16, 40), 25)
    p.bust(INK, MAGENTA, hair=lambda q: (q.poly([(56, 84), (184, 84), (170, 74), (70, 74)], (20, 10, 20)),
                                          q.poly([(84, 76), (94, 40), (146, 40), (156, 76)], (20, 10, 20))), collar=(50, 20, 40), eyes=MAGENTA)
    p.plate('ODILE', MAGENTA)
    return p.save('p_odile')


def p_copy():
    p = Head((2, 12, 8), (4, 24, 16), 26)
    p.bust((0, 40, 26), GREEN, eyes=GREEN)
    for y in range(40, 214, 5):
        if p.r.random() < 0.55:
            p.rect(60, y, 180, y + 1, (124, 255, 178, 50))
    p.plate('COPY', GREEN)
    return p.save('p_copy')


def p_remainder():
    p = Head((10, 4, 16), (24, 8, 30), 27)
    for i in range(4):
        x = 60 + i * 24
        p.ellipse(x, 50 + (i % 2) * 10, x + 80, 170 + (i % 2) * 10, outline=(CYAN if i % 2 else MAGENTA) + (170,), width=2)
    for k in range(9):
        p.rect(70, 70 + k * 12, 170 - p.r.randint(0, 50), 72 + k * 12, (255, 255, 255, 50))
    p.plate('THE REMAINDER', MAGENTA)
    return p.save('p_remainder')


def p_synergy():
    p = Head((4, 8, 6), (8, 18, 12), 28)
    p.rect(40, 40, 200, 170, (30, 34, 30), outline=(90, 100, 90), width=3)          # an old CRT
    p.rect(54, 52, 186, 150, (4, 20, 10))
    p.text(120, 90, 'sYn3rgy', GREEN, 16, anchor='mm')
    p.text(120, 120, ':)', GREEN, 22, anchor='mm')
    p.rect(90, 170, 150, 190, (30, 34, 30))
    p.rect(60, 190, 180, 200, (30, 34, 30))
    p.plate('sYn3rgy', GREEN)
    return p.save('p_synergy')


ART = {
    'Scenes': {
        'a1-wake': 'capsule', 'a1-sysop': 'capsule', 'a1-first-win': 'noodle', 'a1-first-flatline': 'clinic',
        'a2-open': 'commons', 'a2-hum': 'yard', 'a2-saltwire': 'commons', 'a2-roster': 'clinic', 'a2-clause': 'clinic',
        'a3-open': 'commons', 'a3-wren': 'yard', 'a3-juno': 'juno', 'a3-nemesis': 'copy',
        'a4-open': 'remainder', 'a4-remainder': 'remainder', 'a4-wells': 'remainder', 'a4-raid': 'raid',
        'a5-open': 'raid', 'a5-hunt': 'raid', 'a6-vault': 'vault',
        'end-release': 'vault', 'end-erase': 'vault', 'end-acquire': 'vault', 'end-walk': 'vault'},
    'Run': 'lattice', 'Board': 'meridian', 'Districts': {k: list(v) for k, v in DISTRICTS.items()},
    'Portraits': {'MARROW': 'p_marrow', 'SALTWIRE': 'p_saltwire', 'WREN': 'p_wren', 'JUNO': 'p_juno', 'ODILE': 'p_odile',
                  'COPY': 'p_copy', 'REMAINDER': 'p_remainder', 'sYn3rgy': 'p_synergy'},
}


def main():
    made = [f() for f in (capsule, noodle, clinic, commons, yard, juno, copy, remainder, raid, vault, lattice, meridian,
                          p_marrow, p_saltwire, p_wren, p_juno, p_odile, p_copy, p_remainder, p_synergy)]
    with open(os.path.join(OUT, 'art.json'), 'w', encoding='utf-8', newline='\n') as handle:
        json.dump(dict(ART, _about='Scene pictures (tools/make_art.py draws them). Scenes: scene id -> picture. Run: the picture while jacked in. '
                       'Board: the map of Meridian; Districts: faction -> [district name, x, y] for the job pins. '
                       'Portraits: speaker tag -> a 240x240 talking head, shown at the right of the strip when that speaker talks.', Files=made), handle, indent=1)
    print('\n'.join(made))


if __name__ == '__main__':
    sys.exit(main())

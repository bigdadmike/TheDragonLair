"""make_pixel_banners.py - a pixel-art banner for every place in the story (Doc 1.9.24, owner 2026-12-01 23:07 "impress
me"; Phantasy Star as the guide, 22:55). Each banner is drawn on a 128x32 grid and blown up to 1024x256 with hard
edges, like the Cinder Hollow one. Painted art in data/art/scene/ still wins: this never overwrites a picture that is
not one of ours (it only writes the names below). Needs Pillow (a build tool only).

    python tools/make_pixel_banners.py
"""
import math
import os
import random

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', 'data', 'art', 'scene')
W, H = 128, 32
INK = (20, 16, 12)
AMBER, GLOW, RUST = (240, 180, 80), (130, 210, 100), (190, 92, 48)


def sky(top, bottom, seed, specks=(120, 100, 90), n=50, upto=0.6):
    im = Image.new('RGB', (W, H))
    d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / float(H - 1)
        d.line((0, y, W, y), fill=tuple(int(a + (b - a) * t) for a, b in zip(top, bottom)))
    r = random.Random(seed)
    for _ in range(n):
        im.putpixel((r.randrange(W), r.randrange(int(H * upto))), specks)
    return im, d, r


def ground(d, y, col, edge=None):
    d.rectangle((0, y, W, H), fill=col)
    if edge:
        d.line((0, y, W, y), fill=edge)


def skyline(d, r, base, lo, hi, col, lights=0.0, gap=(0, 2), roofs=0.3):
    x = 0
    while x < W:
        bw, bh = r.randint(4, 10), r.randint(lo, hi)
        d.rectangle((x, base - bh, x + bw, base), fill=col)
        if r.random() < roofs:
            d.polygon([(x, base - bh), (x + bw // 2, base - bh - 3), (x + bw, base - bh)], fill=col)
        for _ in range(r.randint(0, 2)):
            if r.random() < lights:
                d.point((x + r.randint(1, max(1, bw - 1)), base - bh + r.randint(2, max(2, bh - 2))), fill=AMBER)
        x += bw + r.randint(*gap)


def save(im, name):
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, name + '.png')
    im.resize((W * 8, H * 8), Image.NEAREST).save(p, optimize=True)
    return p


# ------------------------------------------------------------------ the places
def tut():                       # the vault you wake in: a round steel door, lit panels
    im, d, r = sky((34, 36, 40), (22, 22, 26), 1, specks=(46, 48, 54), n=80, upto=1.0)
    for x in range(0, W, 16):
        d.line((x, 0, x, H), fill=(28, 30, 34))
    d.ellipse((48, 2, 80, 34), fill=(70, 72, 80), outline=(100, 102, 110))
    d.ellipse((54, 8, 74, 28), fill=(56, 58, 66), outline=(90, 92, 100))
    for a in range(0, 360, 45):
        x, y = 64 + 13 * math.cos(math.radians(a)), 18 + 13 * math.sin(math.radians(a))
        d.point((int(x), int(y)), fill=(130, 132, 140))
    for x in (12, 28, 100, 116):
        d.rectangle((x, 10, x + 8, 16), fill=(30, 40, 30))
        d.point((x + 2, 12), fill=GLOW)
        d.point((x + 5, 13), fill=AMBER)
    ground(d, 29, (30, 30, 34), (50, 50, 56))
    return save(im, 'tut')


def cross():                     # Tallow Cross: a crossroads market under strings of lamps
    im, d, r = sky((60, 34, 40), (150, 80, 50), 2)
    skyline(d, r, 26, 6, 16, (36, 26, 20), lights=0.8, gap=(0, 1), roofs=0.6)
    for k in range(3):           # strings of lamps
        y0 = 8 + k * 3
        for x in range(0, W, 2):
            y = y0 + int(2 * math.sin(x / 9.0 + k))
            d.point((x, y), fill=(60, 44, 34))
            if x % 8 == k * 2:
                d.point((x, y + 1), fill=AMBER)
    ground(d, 26, (48, 38, 30), (70, 56, 42))
    d.rectangle((60, 26, 68, 31), fill=(62, 50, 38))         # the crossing roads
    d.rectangle((0, 28, W, 29), fill=(62, 50, 38))
    return save(im, 'cross')


def ember():                     # the Ember Road: a burnt road and a burning sky
    im, d, r = sky((50, 16, 10), (200, 90, 30), 3, specks=(255, 160, 60), n=70, upto=0.8)
    for x in range(0, W, 5):
        h = r.randint(2, 7)
        d.polygon([(x, 24), (x + 2, 24 - h), (x + 4, 24)], fill=(30, 18, 12))
    ground(d, 24, (34, 22, 16))
    d.polygon([(60, 24), (68, 24), (100, 32), (28, 32)], fill=(60, 44, 34))
    for _ in range(20):
        d.point((r.randrange(W), r.randrange(24, 32)), fill=(230, 110, 40))
    return save(im, 'ember')


def gvault():                    # the Green Vault: a dome swallowed by trees
    im, d, r = sky((30, 44, 34), (90, 120, 80), 4, specks=(160, 200, 140))
    d.ellipse((34, 6, 94, 50), fill=(70, 80, 76), outline=(96, 110, 100))
    for x in range(36, 94, 6):
        d.line((x, 10, x + 2, 26), fill=(56, 64, 60))
    for _ in range(40):
        x, y = r.randrange(W), r.randrange(10, 28)
        d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=r.choice([(40, 80, 40), (56, 104, 48), (34, 66, 34)]))
    ground(d, 27, (34, 52, 30), (50, 80, 40))
    return save(im, 'gvault')


def harrow():                    # Limewash Gate (was Harrow Gate, Gandor 15:35): a great wall and its gate
    im, d, r = sky((40, 34, 40), (120, 90, 70), 5)
    d.rectangle((0, 10, W, 28), fill=(70, 60, 50))
    for x in range(0, W, 6):
        d.rectangle((x, 7, x + 3, 10), fill=(70, 60, 50))
    for y in range(12, 28, 4):
        d.line((0, y, W, y), fill=(60, 50, 42))
    d.rectangle((54, 14, 74, 28), fill=(30, 24, 20))
    d.polygon([(54, 14), (64, 9), (74, 14)], fill=(30, 24, 20))
    for x in (50, 78):
        d.rectangle((x, 4, x + 3, 28), fill=(84, 72, 60))
        d.point((x + 1, 3), fill=AMBER)
    ground(d, 28, (44, 36, 28))
    return save(im, 'harrow')


def mall():                      # the Drowned Mall: roofs and signs out of still water
    im, d, r = sky((40, 50, 60), (110, 120, 120), 6, specks=(150, 160, 160))
    d.rectangle((20, 8, 108, 22), fill=(60, 64, 70))
    d.rectangle((20, 8, 108, 10), fill=(80, 84, 90))
    for x in range(24, 106, 10):
        d.rectangle((x, 13, x + 6, 20), fill=(36, 40, 46))
    d.rectangle((52, 3, 76, 7), fill=(50, 54, 60))
    for x in range(54, 76, 3):
        d.point((x, 5), fill=(200, 90, 70) if x % 2 else (90, 160, 200))
    d.rectangle((0, 20, W, H), fill=(36, 64, 80))
    for y in range(21, H, 2):
        for x in range(r.randrange(4), W, 9):
            d.line((x, y, x + 3, y), fill=(70, 110, 130))
    return save(im, 'mall')


def north():                     # Northlight: snow roofs under an aurora
    im, d, r = sky((12, 20, 34), (40, 60, 80), 7, specks=(220, 230, 240), n=60)
    for x in range(W):
        y = 8 + int(3 * math.sin(x / 11.0)) + int(2 * math.sin(x / 4.0))
        for k in range(4):
            if r.random() < 0.7:
                d.point((x, y + k), fill=(80, 200, 160) if k < 2 else (60, 140, 160))
    skyline(d, r, 27, 5, 11, (40, 44, 52), lights=0.7, roofs=0.9)
    for x in range(0, W, 1):
        d.point((x, 27 - 0), fill=(220, 230, 236))
    ground(d, 27, (200, 212, 220), (236, 242, 246))
    return save(im, 'north')


def orchard():                   # the Bone Orchard: white dead trees in rows
    im, d, r = sky((44, 36, 44), (130, 100, 90), 8)
    ground(d, 24, (54, 44, 36), (70, 58, 46))
    for row, (base, size) in enumerate(((24, 10), (28, 14), (31, 18))):
        for x in range(4 + row * 5, W, 18 + row * 3):
            d.line((x, base, x, base - size), fill=(220, 214, 200))
            for k in range(3):
                y = base - size + k * 3
                d.line((x, y, x - 3 + k, y - 3), fill=(220, 214, 200))
                d.line((x, y + 1, x + 3 - k, y - 2), fill=(200, 194, 180))
    return save(im, 'orchard')


def psalm():                     # the Iron Psalm: a monastery of iron bells on its hill
    im, d, r = sky((30, 28, 40), (110, 80, 80), 9)
    d.pieslice((20, 16, 108, 60), 180, 360, fill=(54, 46, 40))
    d.rectangle((52, 6, 76, 22), fill=(70, 64, 60))
    d.polygon([(50, 6), (64, 0), (78, 6)], fill=(80, 74, 70))
    for x in (56, 64, 72):
        d.rectangle((x - 1, 10, x + 1, 13), fill=(30, 28, 26))
        d.point((x, 14), fill=(150, 150, 160))
    d.rectangle((80, 4, 82, 12), fill=(64, 56, 50))
    ground(d, 29, (44, 38, 32))
    return save(im, 'psalm')


def rain():                      # the Long Rain
    im, d, r = sky((26, 30, 36), (60, 70, 80), 10, n=0)
    skyline(d, r, 27, 6, 14, (30, 34, 40), lights=0.3)
    ground(d, 27, (40, 46, 52), (70, 80, 90))
    for _ in range(140):
        x, y = r.randrange(W), r.randrange(H)
        d.line((x, y, x - 1, y + 2), fill=(120, 140, 160))
    return save(im, 'rain')


def road():                      # on the road: the road running away to the horizon
    im, d, r = sky((70, 44, 40), (180, 120, 70), 11)
    ground(d, 20, (60, 48, 36))
    d.polygon([(60, 20), (68, 20), (110, 32), (18, 32)], fill=(80, 66, 50))
    for y in range(21, 32, 3):
        w = (y - 20) // 2
        d.line((64 - w // 3, y, 64 + w // 3, y), fill=(140, 120, 90))
    for x in (8, 30, 100, 118):
        d.line((x, 20, x, 13), fill=(40, 30, 24))
    d.line((8, 14, 118, 14), fill=(40, 30, 24))
    return save(im, 'road')


def ruins():                     # the ruins: broken towers
    im, d, r = sky((50, 40, 44), (140, 100, 80), 12)
    x = 0
    while x < W:
        bw, bh = r.randint(6, 12), r.randint(10, 28)
        d.rectangle((x, 30 - bh, x + bw, 30), fill=(34, 28, 24))
        for k in range(r.randint(1, 3)):
            d.polygon([(x + r.randint(0, bw), 30 - bh), (x + bw, 30 - bh + r.randint(2, 6)), (x + bw, 30 - bh)], fill=sky_col(im, x, 30 - bh))
        for yy in range(30 - bh + 3, 29, 4):
            for xx in range(x + 2, x + bw - 1, 3):
                if r.random() < 0.6:
                    d.point((xx, yy), fill=(20, 16, 14))
        x += bw + r.randint(2, 8)
    ground(d, 30, (44, 36, 30))
    return save(im, 'ruins')


def sky_col(im, x, y):
    return im.getpixel((min(W - 1, x), max(0, y - 1)))


def salt():                      # the Salt Kings: white flats and banners on tall poles
    im, d, r = sky((60, 60, 80), (200, 180, 150), 13, n=10)
    ground(d, 20, (226, 220, 204), (246, 242, 230))
    for _ in range(30):
        x, y = r.randrange(W), r.randrange(21, H)
        d.line((x, y, x + r.randint(2, 6), y), fill=(200, 194, 178))
    for x in (30, 50, 78, 96):
        d.polygon([(x - 6, 20), (x, 12), (x + 6, 20)], fill=(150, 110, 70))
        d.line((x, 12, x, 4), fill=(60, 50, 40))
        d.rectangle((x + 1, 4, x + 5, 7), fill=(170, 40, 40))
    return save(im, 'salt')


def seams():                     # the Seams: the world split by violet light
    im, d, r = sky((24, 16, 34), (70, 40, 80), 14, specks=(200, 150, 240))
    ground(d, 24, (36, 28, 40))
    for x0 in (30, 72, 104):
        x = x0
        for y in range(0, 32, 2):
            x += r.choice((-1, 0, 1))
            d.line((x, y, x, y + 2), fill=(200, 150, 255))
            d.point((x - 1, y), fill=(140, 90, 200))
            d.point((x + 1, y + 1), fill=(140, 90, 200))
    return save(im, 'seams')


def spire():                     # the Spire: a white needle into the cloud
    im, d, r = sky((30, 30, 44), (120, 110, 120), 15)
    d.polygon([(62, 32), (64, 0), (66, 32)], fill=(240, 234, 216))
    d.line((64, 0, 64, 32), fill=(255, 250, 236))
    for _ in range(26):                                   # the cloud the needle goes into
        x, y = r.randint(30, 98), r.randint(3, 9)
        d.ellipse((x - 6, y - 2, x + 6, y + 2), fill=r.choice([(90, 88, 100), (104, 102, 114), (80, 78, 90)]))
    d.line((64, 9, 64, 32), fill=(255, 250, 236))
    skyline(d, r, 30, 2, 6, (34, 30, 30))
    ground(d, 30, (40, 36, 34))
    return save(im, 'spire')


def well():                      # the Well: a stone well alone on the ash
    im, d, r = sky((50, 40, 44), (150, 110, 80), 16)
    ground(d, 24, (54, 44, 36), (70, 58, 46))
    d.rectangle((56, 18, 72, 26), fill=(90, 84, 76))
    d.rectangle((56, 18, 72, 19), fill=(110, 104, 96))
    d.line((58, 18, 58, 8), fill=(60, 48, 36))
    d.line((70, 18, 70, 8), fill=(60, 48, 36))
    d.line((57, 8, 71, 8), fill=(60, 48, 36))
    d.line((64, 8, 64, 15), fill=(160, 150, 120))
    return save(im, 'well')


def garden():                    # Wenna's garden: green rows in the grey
    im, d, r = sky((50, 44, 50), (150, 120, 90), 17)
    ground(d, 22, (54, 44, 36))
    for y in range(23, 32, 3):
        for x in range(10, 118, 4):
            d.point((x, y), fill=(80, 160, 70))
            d.point((x + 1, y - 1), fill=(100, 190, 80))
    d.rectangle((96, 12, 112, 22), fill=(70, 56, 42))
    d.polygon([(94, 12), (104, 6), (114, 12)], fill=(90, 70, 50))
    return save(im, 'garden')


def kessler():                   # Kessler's door: a sealed hatch in a hillside
    im, d, r = sky((40, 36, 44), (130, 100, 80), 18)
    d.pieslice((10, 8, 118, 70), 180, 360, fill=(60, 50, 40))
    d.rectangle((54, 14, 74, 30), fill=(90, 92, 96), outline=(120, 122, 126))
    d.line((64, 14, 64, 30), fill=(60, 62, 66))
    d.point((70, 22), fill=AMBER)
    ground(d, 30, (44, 36, 30))
    return save(im, 'kessler')


def deep():                      # a Deep Place: the glow in the walls of the dark
    im, d, r = sky((10, 10, 10), (20, 18, 16), 19, specks=(30, 28, 24), n=40, upto=1.0)
    for x in range(0, W, 3):
        d.line((x, 0, x, r.randint(2, 8)), fill=(30, 26, 22))
        d.line((x, H, x, H - r.randint(2, 6)), fill=(30, 26, 22))
    for _ in range(18):
        x, y = r.randrange(W), r.randrange(6, 26)
        d.point((x, y), fill=GLOW)
        if r.random() < 0.5:
            d.point((x + 1, y), fill=(80, 140, 60))
    return save(im, 'deep')


def main():
    made = [f() for f in (tut, cross, ember, gvault, harrow, mall, north, orchard, psalm, rain, road, ruins, salt, seams, spire,
                          well, garden, kessler, deep)]
    print('made %d pixel banners' % len(made))


if __name__ == '__main__':
    main()

"""make_pixel_art.py - the stand-in pictures in pixel style (Doc 1.9.20; owner 22:46: borrow the Ninth Lamp look).
Each picture is drawn on a small grid (32x32 portraits, 64x16 banner) and blown up with hard edges, so it reads as
pixel art. Needs Pillow (a build tool only). Replaces the neon stand-ins of 1.9.19; painted art still wins over these.

    python tools/make_pixel_art.py
"""
import os
import random

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, '..', 'data', 'art')
INK, ASH, ASH2 = (20, 16, 12), (40, 33, 27), (52, 43, 35)
SKIN, SKIN2 = (214, 168, 128), (180, 136, 100)
GLOW, AMBER, RUST = (130, 210, 100), (240, 180, 80), (190, 92, 48)


def backdrop(n, glow, seed):
    im = Image.new('RGB', (n, n), ASH)
    d = ImageDraw.Draw(im)
    r = random.Random(seed)
    for y in range(n):                                   # a dithered glow behind the head
        for x in range(n):
            dist = ((x - n / 2) ** 2 + (y - n * 0.42) ** 2) ** 0.5 / (n * 0.5)
            if dist < 0.9 and r.random() < (0.9 - dist) * 0.9:
                im.putpixel((x, y), tuple(int(a * 0.55 + b * 0.45) for a, b in zip(ASH2, glow)) if dist < 0.5 else ASH2)
    for _ in range(n // 2):                              # falling ash
        im.putpixel((r.randrange(n), r.randrange(n)), (110, 100, 90))
    return im, d


def bust(d, n, coat, coat2):
    d.rectangle((6, 24, 25, 31), fill=coat)              # shoulders
    d.rectangle((4, 26, 27, 31), fill=coat)
    d.line((6, 24, 25, 24), fill=coat2)
    d.rectangle((13, 20, 18, 24), fill=SKIN2)            # neck


def face(d, x0=11, y0=8, w=10, h=13, skin=SKIN, eyes=INK):
    d.rectangle((x0, y0, x0 + w - 1, y0 + h - 1), fill=skin)
    d.rectangle((x0, y0 + h - 2, x0 + w - 1, y0 + h - 1), fill=SKIN2)
    d.point([(x0 + 2, y0 + 5), (x0 + 3, y0 + 5), (x0 + w - 4, y0 + 5), (x0 + w - 3, y0 + 5)], fill=eyes)
    d.line((x0 + 3, y0 + 9, x0 + w - 4, y0 + 9), fill=(150, 100, 80))


def save(im, path, size):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.resize(size, Image.NEAREST).save(path, optimize=True)
    return path


def portrait(name, draw, glow, seed):
    im, d = backdrop(32, glow, seed)
    draw(d)
    return save(im, os.path.join(ART, 'portrait', name + '.png'), (256, 256))


def p_pure(d):                                           # a hooded survivor with a scarf
    bust(d, 32, (92, 78, 60), (120, 104, 80))
    d.polygon([(8, 22), (10, 6), (16, 3), (22, 6), (24, 22)], fill=(80, 66, 50))
    face(d)
    d.rectangle((10, 19, 21, 23), fill=(150, 60, 44))     # the scarf
    d.line((10, 20, 21, 20), fill=(176, 80, 56))


def p_changed(d):                                        # growths on the crown, one green eye
    bust(d, 32, (70, 84, 60), (92, 108, 76))
    face(d, skin=(196, 170, 136))
    for x, y, r in ((11, 7, 2), (15, 5, 2), (20, 6, 3), (23, 9, 1)):
        d.ellipse((x - r, y - r, x + r, y + r), fill=(150, 130, 110))
    d.point([(13, 13), (14, 13)], fill=GLOW)
    d.point([(13, 12)], fill=(220, 255, 200))


def p_hound(d):                                          # an uplifted hound in a coat
    bust(d, 32, (110, 80, 50), (136, 100, 64))
    fur, fur2 = (150, 112, 72), (120, 88, 56)
    d.rectangle((11, 8, 20, 20), fill=fur)
    d.rectangle((18, 13, 25, 18), fill=fur)              # muzzle
    d.point([(25, 14)], fill=INK)
    d.polygon([(11, 9), (9, 1), (14, 7)], fill=fur2)      # ears
    d.polygon([(16, 7), (18, 0), (20, 8)], fill=fur2)
    d.point([(17, 12), (18, 12)], fill=AMBER)


def p_root(d):                                           # bark and leaves
    bust(d, 32, (70, 56, 38), (90, 72, 48))
    face(d, skin=(118, 92, 62), eyes=(200, 240, 120))
    for x in range(10, 23, 2):
        d.line((x, 8, x + 1, 20), fill=(96, 74, 50))
    for x, y in ((10, 5), (13, 3), (17, 2), (21, 4), (23, 7), (8, 8)):
        d.rectangle((x, y, x + 2, y + 1), fill=(84, 150, 70))
        d.point([(x + 1, y + 2)], fill=(60, 110, 50))


def p_machine(d):                                        # a woken machine with one optic
    bust(d, 32, (88, 86, 90), (112, 110, 116))
    d.rectangle((10, 7, 21, 20), fill=(120, 118, 124))
    d.rectangle((10, 7, 21, 8), fill=(150, 148, 154))
    d.rectangle((14, 11, 17, 14), fill=AMBER)
    d.point([(15, 12)], fill=(255, 240, 200))
    d.line((19, 7, 21, 1), fill=(90, 90, 96))
    d.point([(21, 1), (22, 1)], fill=AMBER)
    d.rectangle((12, 18, 19, 19), fill=(70, 70, 76))
    for x in (11, 20):
        d.point([(x, 9), (x, 18)], fill=(70, 70, 76))


def creature(name, draw, glow, seed):
    """1.9.21: monsters stand on a clear ground (no square behind them), so the battle screen shows the place behind."""
    im = Image.new('RGBA', (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    draw(d)
    return save(im, os.path.join(ART, 'creature', name + '.png'), (256, 256))


def c_whelp(d, big=False):                               # a rust-hound: spiky back, red eye
    body = (150, 74, 40)
    d.rectangle((6, 16, 22, 23), fill=body)
    d.rectangle((20, 13, 27, 20), fill=body)
    d.rectangle((26, 16, 29, 19), fill=body)
    d.point([(24, 15)], fill=(255, 110, 60))
    for x in range(6, 22, 3):
        d.polygon([(x, 16), (x + 1, 12 - (x % 2)), (x + 2, 16)], fill=(190, 100, 56))
    for x in (7, 11, 17, 21):
        d.rectangle((x, 23, x + 1, 28), fill=(110, 54, 30))
    d.line((6, 18, 2, 14), fill=body)


def c_drone(d):                                          # a sentry drone with a hanging gun
    d.ellipse((9, 10, 23, 21), fill=(110, 120, 130))
    d.polygon([(9, 15), (2, 12), (3, 17)], fill=(90, 98, 108))
    d.polygon([(23, 15), (30, 12), (29, 17)], fill=(90, 98, 108))
    d.ellipse((14, 13, 18, 17), fill=(255, 110, 60))
    d.rectangle((15, 21, 16, 27), fill=(70, 76, 84))
    d.line((16, 10, 16, 5), fill=(70, 76, 84))


def banner_hollow():
    """Cinder Hollow from the road at dusk, 128x32 pixels blown up to 1024x256."""
    W, H = 128, 32
    im = Image.new('RGB', (W, H))
    d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / float(H)
        d.line((0, y, W, y), fill=(int(84 - 40 * t), int(46 - 16 * t), int(36 - 14 * t)))
    r = random.Random(3)
    for _ in range(60):
        im.putpixel((r.randrange(W), r.randrange(H // 2)), (120, 96, 80))
    x = 0
    while x < W:
        bw, bh = r.randint(4, 10), r.randint(8, 20)
        d.rectangle((x, H - bh, x + bw, H), fill=(26, 20, 16))
        if r.random() < 0.4:
            d.polygon([(x, H - bh), (x + bw // 2, H - bh - 3), (x + bw, H - bh)], fill=(26, 20, 16))
        for _ in range(r.randint(0, 2)):
            im.putpixel((x + r.randint(1, max(1, bw - 1)), H - bh + r.randint(2, bh - 2)), AMBER)
        x += bw + r.randint(0, 1)
    for i in range(10):                                  # forge smoke
        d.rectangle((40 + i, 10 - i, 42 + i, 11 - i), fill=(90, 80, 74))
    d.rectangle((0, H - 3, W, H), fill=(36, 28, 22))     # the wall
    for k in range(0, W, 4):
        d.rectangle((k, H - 5, k + 1, H - 4), fill=(36, 28, 22))
    return save(im, os.path.join(ART, 'scene', 'hollow.png'), (1024, 256))


# 1.9.24: a look for each role, drawn over each origin, so the 25 pairs (and the beast stocks) each get their own face
def r_warden(d):                                         # shoulder plates and a strap
    for x0 in (4, 21):
        d.rectangle((x0, 23, x0 + 6, 26), fill=(120, 118, 124))
        d.line((x0, 23, x0 + 6, 23), fill=(160, 158, 164))
    d.line((9, 27, 22, 31), fill=(80, 60, 40))


def r_tinker(d):                                         # goggles pushed up on the brow
    d.rectangle((10, 9, 21, 10), fill=(70, 56, 40))
    for x in (12, 17):
        d.rectangle((x, 8, x + 2, 10), fill=(60, 60, 64))
        d.point((x + 1, 9), fill=AMBER)


def r_psion(d):                                          # a band that glows on the brow
    d.line((10, 9, 21, 9), fill=(60, 110, 60))
    d.point((15, 9), fill=(220, 255, 200))
    d.point((16, 9), fill=GLOW)
    for x, y in ((9, 6), (22, 6), (15, 3)):
        d.point((x, y), fill=GLOW)


def r_speaker(d):                                        # a wide hat and a bright pin
    d.rectangle((7, 6, 24, 7), fill=(60, 40, 30))
    d.rectangle((11, 2, 20, 6), fill=(70, 48, 34))
    d.line((11, 5, 20, 5), fill=(170, 40, 40))
    d.point((19, 25), fill=AMBER)


def r_rover(d):                                          # a bandolier and a feather
    d.line((6, 24, 25, 31), fill=(110, 80, 50))
    for k in range(4):
        d.point((9 + k * 4, 25 + k * 2), fill=(200, 170, 90))
    d.line((22, 6, 25, 1), fill=(220, 210, 190))


ROLES = {'warden': r_warden, 'tinker': r_tinker, 'psion': r_psion, 'speaker': r_speaker, 'rover': r_rover}


def role_portraits():
    made = []
    bases = [('pure', p_pure, AMBER, 1), ('changed', p_changed, GLOW, 2), ('beast', p_hound, RUST, 3), ('beast-hound', p_hound, RUST, 3),
             ('root', p_root, GLOW, 4), ('machine', p_machine, AMBER, 5)]
    for name, draw, glow, seed in bases:
        for role, over in ROLES.items():
            made.append(portrait('%s-%s' % (name, role), lambda d, draw=draw, over=over: (draw(d), over(d)), glow, seed))
    return made


def main():
    made = role_portraits() + [portrait('pure', p_pure, AMBER, 1), portrait('changed', p_changed, GLOW, 2), portrait('beast-hound', p_hound, RUST, 3),
            portrait('beast', p_hound, RUST, 3), portrait('root', p_root, GLOW, 4), portrait('machine', p_machine, AMBER, 5),
            creature('rusthound-whelp', c_whelp, RUST, 6), creature('rusthound', c_whelp, RUST, 7),
            creature('sentry', c_drone, (120, 170, 210), 8), creature('sentry-kessler', c_drone, (120, 170, 210), 9),
            banner_hollow()]
    print('made %d pixel pictures' % len(made))


if __name__ == '__main__':
    main()

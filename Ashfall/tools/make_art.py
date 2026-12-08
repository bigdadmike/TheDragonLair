"""make_art.py - stand-in pictures drawn in code (Doc 1.9.19), so the art hooks have something to show until painted art
arrives. Poster style: a silhouette, rim light and the Glow behind. Needs Pillow (a build tool only; the game reads the PNGs
with Tk). Painted pictures with the same file names replace these; see data/art/PROMPTS.md.

    python tools/make_art.py
"""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, '..', 'data', 'art')
S = 2                                   # drawn at twice the size, then shrunk: soft edges
AMBER, RUST, GLOW, ASH, INK = (230, 173, 79), (201, 96, 47), (120, 200, 90), (58, 48, 39), (18, 14, 11)


def canvas(w, h, glow=GLOW, centre=(0.5, 0.42), seed=1):
    """Dark ash with a soft glow behind the subject, and a little falling ash."""
    W, H = w * S, h * S
    im = Image.new('RGB', (W, H), (30, 24, 19))
    g = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(g)
    cx, cy = centre[0] * W, centre[1] * H
    for i in range(60, 0, -1):
        r = i / 60.0 * min(W, H) * 0.55
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=int(200 * (1 - i / 60.0) ** 1.6))
    g = g.filter(ImageFilter.GaussianBlur(8 * S))
    im = Image.composite(Image.new('RGB', (W, H), glow), im, g.point(lambda v: min(255, int(v * 1.0))))
    d = ImageDraw.Draw(im)
    r = random.Random(seed)
    for _ in range(int(W * H / 2500)):
        x, y = r.uniform(0, W), r.uniform(0, H)
        c = r.randint(90, 160)
        d.ellipse((x, y, x + S * r.uniform(0.6, 1.6), y + S * r.uniform(0.6, 1.6)), fill=(c, c - 10, c - 20))
    return im


def rim(im, mask, colour, width=3):
    """A thin rim of light around a silhouette's edge."""
    edge = mask.filter(ImageFilter.MaxFilter(width * S * 2 + 1))
    ring = Image.eval(Image.composite(edge, Image.new('L', im.size, 0), Image.eval(mask, lambda v: 255 - v)), lambda v: v)
    ring = ring.filter(ImageFilter.GaussianBlur(S * 1.2)).point(lambda v: min(255, v * 2))
    return Image.composite(Image.new('RGB', im.size, colour), im, ring)


def finish(im, path, w, h):
    im = im.resize((w, h), Image.LANCZOS)
    v = Image.new('L', (w, h), 255)                     # a vignette, darker at the corners
    d = ImageDraw.Draw(v)
    for i in range(40):
        a = int(255 * (i / 40.0) ** 2.2)
        d.rectangle((i * w / 90, i * h / 90, w - i * w / 90, h - i * h / 90), outline=a)
    im = Image.composite(im, Image.new('RGB', (w, h), INK), v.filter(ImageFilter.GaussianBlur(w / 30)).point(lambda x: max(x, 120)))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.save(path, optimize=True)
    return path


def bust(d, W, H, head, shoulders=True):
    """Shoulders and a neck; head() draws the head."""
    if shoulders:
        d.pieslice((W * 0.08, H * 0.70, W * 0.92, H * 1.35), 180, 360, fill=255)
        d.rectangle((W * 0.42, H * 0.55, W * 0.58, H * 0.78), fill=255)
    head(d, W, H)


def portrait(name, head, glow, edge, eye=None, seed=1):
    w = h = 256
    im = canvas(w, h, glow, seed=seed)
    W, H = im.size
    m = Image.new('L', (W, H), 0)
    bust(ImageDraw.Draw(m), W, H, head)
    im = Image.composite(Image.new('RGB', (W, H), (34, 27, 21)), im, m)
    im = rim(im, m, edge, 4)
    if eye:
        d = ImageDraw.Draw(im)
        for (x, y, r, col) in eye(W, H):
            gl = Image.new('L', (W, H), 0)
            ImageDraw.Draw(gl).ellipse((x - r * 3, y - r * 3, x + r * 3, y + r * 3), fill=150)
            im = Image.composite(Image.new('RGB', (W, H), col), im, gl.filter(ImageFilter.GaussianBlur(r * 1.5)))
            ImageDraw.Draw(im).ellipse((x - r, y - r, x + r, y + r), fill=(255, 240, 200))
    return finish(im, os.path.join(ART, 'portrait', name + '.png'), w, h)


def head_human(d, W, H):                                  # pure-strain: a hood and a wrapped scarf
    d.ellipse((W * 0.30, H * 0.18, W * 0.70, H * 0.66), fill=255)
    d.polygon([(W * 0.24, H * 0.62), (W * 0.30, H * 0.20), (W * 0.50, H * 0.08), (W * 0.70, H * 0.20), (W * 0.76, H * 0.62)], fill=255)
    d.rectangle((W * 0.30, H * 0.56, W * 0.70, H * 0.70), fill=255)


def head_changed(d, W, H):                                # changed: a lopsided crest of growths
    d.ellipse((W * 0.31, H * 0.20, W * 0.69, H * 0.66), fill=255)
    for x, y, r in ((0.36, 0.18, 0.06), (0.47, 0.12, 0.05), (0.58, 0.15, 0.07), (0.66, 0.24, 0.045)):
        d.ellipse((W * (x - r), H * (y - r), W * (x + r), H * (y + r)), fill=255)


def head_hound(d, W, H):                                  # uplifted hound: long muzzle, tall ears
    d.ellipse((W * 0.32, H * 0.20, W * 0.66, H * 0.58), fill=255)
    d.polygon([(W * 0.60, H * 0.36), (W * 0.86, H * 0.44), (W * 0.84, H * 0.54), (W * 0.58, H * 0.56)], fill=255)
    d.polygon([(W * 0.36, H * 0.26), (W * 0.30, H * 0.02), (W * 0.46, H * 0.20)], fill=255)
    d.polygon([(W * 0.50, H * 0.20), (W * 0.56, H * 0.00), (W * 0.62, H * 0.26)], fill=255)


def head_root(d, W, H):                                   # rootfolk: bark head, branches and leaves
    d.ellipse((W * 0.32, H * 0.22, W * 0.68, H * 0.66), fill=255)
    for a in (-60, -35, -10, 15, 40):
        x0, y0 = W * 0.5, H * 0.28
        x1, y1 = x0 + math.sin(math.radians(a)) * W * 0.26, y0 - math.cos(math.radians(a)) * H * 0.22
        d.line((x0, y0, x1, y1), fill=255, width=int(W * 0.025))
        d.ellipse((x1 - W * 0.04, y1 - H * 0.025, x1 + W * 0.04, y1 + H * 0.025), fill=255)


def head_machine(d, W, H):                                # woken machine: a boxy head, an antenna, a jaw plate
    d.rounded_rectangle((W * 0.30, H * 0.20, W * 0.70, H * 0.62), radius=W * 0.04, fill=255)
    d.rectangle((W * 0.36, H * 0.60, W * 0.64, H * 0.68), fill=255)
    d.line((W * 0.62, H * 0.20, W * 0.68, H * 0.04), fill=255, width=int(W * 0.015))
    d.ellipse((W * 0.66, H * 0.02, W * 0.71, H * 0.07), fill=255)


def creature(name, draw, glow, edge, eyes, seed=3):
    w = h = 256
    im = canvas(w, h, glow, centre=(0.5, 0.55), seed=seed)
    W, H = im.size
    m = Image.new('L', (W, H), 0)
    draw(ImageDraw.Draw(m), W, H)
    im = Image.composite(Image.new('RGB', (W, H), (22, 17, 13)), im, m)
    im = rim(im, m, edge, 2)
    d = ImageDraw.Draw(im)
    for x, y, r in eyes(W, H):
        d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 120, 60))
    return finish(im, os.path.join(ART, 'creature', name + '.png'), w, h)


def whelp(d, W, H):                                       # a rust-hound whelp: low, spiky-backed, all legs
    d.ellipse((W * 0.22, H * 0.48, W * 0.70, H * 0.72), fill=255)
    d.ellipse((W * 0.62, H * 0.40, W * 0.84, H * 0.60), fill=255)
    d.polygon([(W * 0.78, H * 0.48), (W * 0.95, H * 0.54), (W * 0.80, H * 0.58)], fill=255)
    d.polygon([(W * 0.66, H * 0.44), (W * 0.66, H * 0.28), (W * 0.74, H * 0.42)], fill=255)
    for x in (0.28, 0.38, 0.55, 0.64):
        d.polygon([(W * x, H * 0.66), (W * (x + 0.05), H * 0.66), (W * (x + 0.03), H * 0.90), (W * (x - 0.01), H * 0.90)], fill=255)
    for i in range(7):
        x = 0.26 + i * 0.06
        d.polygon([(W * x, H * 0.52), (W * (x + 0.03), H * (0.34 + (i % 2) * 0.05)), (W * (x + 0.06), H * 0.52)], fill=255)
    d.polygon([(W * 0.24, H * 0.56), (W * 0.06, H * 0.44), (W * 0.22, H * 0.62)], fill=255)


def drone(d, W, H):                                       # a sentry drone: a hull, fins and a hanging gun
    d.ellipse((W * 0.28, H * 0.34, W * 0.72, H * 0.66), fill=255)
    d.polygon([(W * 0.30, H * 0.48), (W * 0.06, H * 0.40), (W * 0.10, H * 0.52)], fill=255)
    d.polygon([(W * 0.70, H * 0.48), (W * 0.94, H * 0.40), (W * 0.90, H * 0.52)], fill=255)
    d.rectangle((W * 0.47, H * 0.62, W * 0.53, H * 0.82), fill=255)
    d.rectangle((W * 0.44, H * 0.80, W * 0.56, H * 0.86), fill=255)
    d.line((W * 0.5, H * 0.34, W * 0.5, H * 0.18), fill=255, width=int(W * 0.012))


def banner_hollow():
    """Cinder Hollow from the road: a walled ruin-town, forge smoke, lit windows, the Glow on the horizon."""
    w, h = 1024, 256
    im = canvas(w, h, GLOW, centre=(0.72, 0.95), seed=7)
    W, H = im.size
    d = ImageDraw.Draw(im)
    for i in range(H):                                     # dusk sky: rust high, ash low
        t = i / H
        d.line((0, i, W, i), fill=(int(70 - 30 * t), int(38 - 12 * t), int(28 - 10 * t)))
    im = Image.blend(im, canvas(w, h, GLOW, centre=(0.72, 1.0), seed=7), 0.55)
    m = Image.new('L', (W, H), 0)
    md = ImageDraw.Draw(m)
    r = random.Random(11)
    x = 0
    windows = []
    while x < W:
        bw, bh = r.uniform(0.03, 0.08) * W, r.uniform(0.25, 0.62) * H
        md.rectangle((x, H - bh, x + bw, H), fill=255)
        if r.random() < 0.35:
            md.polygon([(x, H - bh), (x + bw * 0.6, H - bh - r.uniform(0.05, 0.15) * H), (x + bw, H - bh)], fill=255)
        for _ in range(r.randint(0, 3)):
            windows.append((x + r.uniform(0.15, 0.75) * bw, H - bh + r.uniform(0.1, 0.8) * bh))
        x += bw + r.uniform(0, 0.012) * W
    md.rectangle((0, H * 0.86, W, H), fill=255)                                   # the town wall
    for k in range(0, int(W), int(W / 40)):
        md.rectangle((k, H * 0.82, k + W / 80, H * 0.86), fill=255)
    smoke = Image.new('L', (W, H), 0)                                              # forge smoke
    sd = ImageDraw.Draw(smoke)
    for i in range(30):
        cx, cy = W * 0.33 + i * W * 0.006, H * 0.42 - i * H * 0.016
        rr = W * (0.012 + i * 0.0016)
        sd.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=110)
    im = Image.composite(Image.new('RGB', (W, H), (90, 80, 72)), im, smoke.filter(ImageFilter.GaussianBlur(10 * S)))
    im = Image.composite(Image.new('RGB', (W, H), (18, 14, 11)), im, m)
    im = rim(im, m, RUST, 1)
    d = ImageDraw.Draw(im)
    for x, y in windows:
        d.rectangle((x, y, x + 3 * S, y + 4 * S), fill=AMBER)
    return finish(im, os.path.join(ART, 'scene', 'hollow.png'), w, h)


def main():
    made = [
        portrait('pure', head_human, (150, 120, 80), AMBER),
        portrait('changed', head_changed, GLOW, GLOW, eye=lambda W, H: [(W * 0.43, H * 0.40, W * 0.018, GLOW)], seed=2),
        portrait('beast-hound', head_hound, (160, 110, 60), RUST, eye=lambda W, H: [(W * 0.64, H * 0.38, W * 0.012, AMBER)], seed=3),
        portrait('beast', head_hound, (160, 110, 60), RUST, eye=lambda W, H: [(W * 0.64, H * 0.38, W * 0.012, AMBER)], seed=3),
        portrait('root', head_root, (90, 150, 70), GLOW, seed=4),
        portrait('machine', head_machine, (180, 120, 50), AMBER, eye=lambda W, H: [(W * 0.50, H * 0.40, W * 0.035, AMBER)], seed=5),
        creature('rusthound-whelp', whelp, (170, 80, 40), RUST, lambda W, H: [(W * 0.78, H * 0.47, W * 0.012)]),
        creature('rusthound', whelp, (170, 80, 40), RUST, lambda W, H: [(W * 0.78, H * 0.47, W * 0.012)], seed=4),
        creature('sentry', drone, (90, 140, 170), (140, 200, 230), lambda W, H: [(W * 0.5, H * 0.5, W * 0.03)]),
        creature('sentry-kessler', drone, (90, 140, 170), (140, 200, 230), lambda W, H: [(W * 0.5, H * 0.5, W * 0.03)], seed=5),
        banner_hollow(),
    ]
    print('made %d pictures' % len(made))


if __name__ == '__main__':
    main()

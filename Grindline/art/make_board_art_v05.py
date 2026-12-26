#!/usr/bin/env python3
"""GRINDLINE 0.8.2: one painted ground for the whole board, and the plots the buildings stand on.

    python art/make_board_art_v05.py          (needs numpy, scipy, pillow; run from the game folder)
Michael, 12-22 22:08: "the map needs to be consistent as far as the background". v04 showed half houses between the lots, a pale
green band under the road, houses cut off by it, and a different picture in some weeks. v05 is one lawn everywhere, taken from the same
painting, a little warmer or cooler by district; each loop has a paved garden with the district's name. Trees stand between the plots.
Writes art/board_kawaii/board_mat_v05.jpg, board_mat_v05_snow.jpg and plot_<district>.png.
"""
import json
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
BK = os.path.join(HERE, "board_kawaii")
W, H, K = 3440, 2220, 80
INK = (92, 70, 52)
TINT = {"Southside": (1.03, .995, .93), "Northgate": (.955, 1.0, .985), "Midtown": (.985, .985, 1.0), "Harborline": (1.025, 1.005, .96)}
STONE = {"Southside": ((228, 150, 104), (250, 236, 214)), "Northgate": ((112, 156, 186), (232, 240, 242)),
         "Midtown": ((128, 142, 164), (236, 236, 238)), "Harborline": ((226, 178, 84), (251, 240, 210))}
# the four district names: x, z of the word's middle, and half the width of its paved garden
NAMES = {"Northgate": (-11.9, 4.0, 3.1), "Harborline": (11.9, 4.0, 3.1), "Southside": (-11.9, -5.7, 3.1), "Midtown": (11.9, -5.7, 3.1)}
rng = random.Random(82)


def px(x, z):
    return W / 2 + x * K, H / 2 - z * K


def road_xy():
    u = np.linspace(0, 2 * math.pi, 1600)
    return np.stack([W / 2 - 18 * np.sin(u) * K, H / 2 + 9 * np.sin(2 * u) * K], 1)


def lawn(src):
    """A field of the painting's own grass: soft patches of its three clean lawns laid over each other."""
    crops = [src.crop(b) for b in ((1520, 1810, 1860, 2060), (1560, 40, 1785, 520), (2430, 1062, 2810, 1180), (520, 1020, 940, 1185))]
    flat = []
    for c in crops:                                   # the same average colour, so no patch shows
        a = np.asarray(c.convert("RGB")).astype(float)
        lo = np.stack([ndimage.gaussian_filter(a[..., k], 60) for k in range(3)], 2)
        flat.append(a - lo * .75 + np.array([203, 214, 142]) * .75)
    acc, wt = np.zeros((H, W, 3)), np.zeros((H, W, 1)) + 1e-6
    for _ in range(420):
        f = flat[rng.randrange(len(flat))]
        s = min(220, f.shape[0], f.shape[1])
        y, x = rng.randrange(f.shape[0] - s + 1), rng.randrange(f.shape[1] - s + 1)
        t = f[y:y + s, x:x + s]
        if rng.random() < .5:
            t = t[:, ::-1]
        yy, xx = np.mgrid[0:s, 0:s] / (s - 1) * 2 - 1
        m = np.clip(1.15 - np.sqrt(xx ** 2 + yy ** 2), 0, 1)[..., None] ** 3
        Y, X = rng.randrange(-s // 2, H - s // 2), rng.randrange(-s // 2, W - s // 2)
        y0, x0, y1, x1 = max(0, Y), max(0, X), min(H, Y + s), min(W, X + s)
        acc[y0:y1, x0:x1] += (t * m)[y0 - Y:y1 - Y, x0 - X:x1 - X]
        wt[y0:y1, x0:x1] += m[y0 - Y:y1 - Y, x0 - X:x1 - X]
    base = np.array([205, 215, 146.])
    k = np.clip(wt / .05, 0, 1)
    q = acc / wt * k + base * (1 - k)
    # 0.8.3: dark strokes that came along from the old painting (bits of posts and fences) melt into the grass round them
    soft = np.stack([ndimage.gaussian_filter(q[..., c], 14) for c in range(3)], 2)
    dark = ndimage.gaussian_filter(np.clip((soft.mean(2) - q.mean(2) - 7) / 8, 0, 1), 2.2)
    dark = np.clip(dark * 2.4, 0, 1)[..., None]
    return q * (1 - dark) + soft * dark


def tree(d, x, y, s, pal):
    """A round tree in the painting's manner: brown line, three greens, a short trunk."""
    d.ellipse((x - s * .62, y - s * .10, x + s * .62, y + s * .20), fill=(150, 168, 98, 120))
    d.rounded_rectangle((x - s * .08, y - s * .42, x + s * .08, y + s * .06), 6, fill=(150, 112, 78, 255), outline=INK + (255,), width=6)
    blobs = [(0, -.95, .46), (-.34, -.70, .38), (.34, -.70, .38), (-.16, -.52, .34), (.18, -.52, .34)]
    for bx, by, r in blobs:
        d.ellipse((x + (bx - r) * s - 7, y + (by - r) * s - 7, x + (bx + r) * s + 7, y + (by + r) * s + 7), fill=INK + (255,))
    for bx, by, r in blobs:
        d.ellipse((x + (bx - r) * s, y + (by - r) * s, x + (bx + r) * s, y + (by + r) * s), fill=pal[0] + (255,))
    for bx, by, r in blobs:
        r2 = r * .74
        d.ellipse((x + (bx - r2 - .06) * s, y + (by - r2 - .08) * s, x + (bx + r2 - .10) * s, y + (by + r2 - .12) * s), fill=pal[1] + (255,))
    for bx, by, r in blobs[:3]:
        r3 = r * .36
        d.ellipse((x + (bx - .16 - r3) * s, y + (by - .16 - r3) * s, x + (bx - .16 + r3) * s, y + (by - .16 + r3) * s), fill=pal[2] + (255,))


def gardens(img):
    """In each loop a paved garden with the district's name on a stone ribbon; its painted banner stands at the back edge."""
    S = 2
    for name, (x, z, half) in NAMES.items():
        edge, pave = STONE[name]
        w, h = int(half * 2 * K), int(3.3 * K)
        im = Image.new("RGBA", (w * S, h * S))
        d = ImageDraw.Draw(im)
        rad = 86 * S
        d.rounded_rectangle((0, 0, w * S - 1, h * S - 1), rad, fill=INK + (255,))
        d.rounded_rectangle((5 * S, 5 * S, w * S - 5 * S, h * S - 5 * S), rad - 5 * S, fill=edge + (255,))
        d.rounded_rectangle((17 * S, 17 * S, w * S - 17 * S, h * S - 17 * S), rad - 17 * S, fill=INK + (255,))
        d.rounded_rectangle((20 * S, 20 * S, w * S - 20 * S, h * S - 20 * S), rad - 20 * S, fill=pave + (255,))
        inner = Image.new("L", im.size, 0)
        ImageDraw.Draw(inner).rounded_rectangle((22 * S, 22 * S, w * S - 22 * S, h * S - 22 * S), rad - 22 * S, fill=255)
        st = Image.new("RGBA", im.size, pave + (255,))
        sd = ImageDraw.Draw(st)
        for row, y in enumerate(range(20, h, 34)):                       # paving stones, each a shade of its own
            for x0 in range(-60 + (row % 2) * 36, w, 72):
                v = rng.uniform(.93, 1.02)
                sd.rounded_rectangle((x0 * S + 2 * S, y * S + 2 * S, (x0 + 70) * S, (y + 32) * S), 7 * S, fill=tuple(min(255, int(c * v)) for c in pave) + (255,))
        im.paste(st, (0, 0), inner)
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((70 * S, (h - 132) * S, (w - 70) * S, (h - 34) * S), 30 * S, fill=INK + (255,))
        d.rounded_rectangle((75 * S, (h - 127) * S, (w - 75) * S, (h - 39) * S), 26 * S, fill=(255, 250, 236, 255))
        d.rounded_rectangle((82 * S, (h - 120) * S, (w - 82) * S, (h - 46) * S), 21 * S, outline=edge + (255,), width=4 * S)
        f = ImageFont.truetype(os.path.join(HERE, "..", "fonts", "Nunito-ExtraBold.ttf"), 62 * S)
        d.text((w * S / 2, (h - 83) * S), name, font=f, fill=(66, 44, 32, 255), anchor="mm")
        for fx in (52, w - 52):                                          # a flower tub at each end of the name
            for k in range(16):
                a, e = fx + rng.randint(-24, 24), h - 150 + rng.randint(-18, 18)
                d.ellipse(((a - 13) * S, (e - 11) * S, (a + 13) * S, (e + 11) * S), fill=(120, 158, 88, 255))
            for k in range(9):
                a, e = fx + rng.randint(-24, 24), h - 152 + rng.randint(-18, 16)
                d.ellipse(((a - 8) * S, (e - 8) * S, (a + 8) * S, (e + 8) * S), fill=rng.choice([(252, 214, 222), (255, 246, 226), (250, 214, 116), edge]) + (255,), outline=INK + (170,), width=S)
        im = im.resize((w, h), Image.LANCZOS)
        cx, cy = px(x, z)
        img.alpha_composite(im, (int(cx - w / 2), int(cy + .9 * K - h)))
    return img


def main():
    src = Image.open(os.path.join(BK, "board_mat_v04.jpg")).convert("RGB")
    lots = json.load(open(os.path.join(HERE, "..", "grindline_lots.json"), encoding="utf-8"))["lots"]
    g = lawn(src)
    # district warmth, blended softly from the middle
    yy, xx = np.mgrid[0:H, 0:W]
    east, north = 1 / (1 + np.exp(-(xx - W / 2) / 160)), 1 / (1 + np.exp((yy - H / 2) / 130))
    t = sum(np.array(TINT[n]) * w[..., None] for n, w in (("Harborline", east * north), ("Northgate", (1 - east) * north),
                                                          ("Midtown", east * (1 - north)), ("Southside", (1 - east) * (1 - north))))
    g = np.clip(g * t, 0, 255)
    r = [tuple(p) for p in road_xy()]
    img = Image.fromarray(np.clip(g, 0, 255).astype("uint8")).convert("RGBA")
    # paths: a sand walk round the road, and stepping stones from every plot
    thin = Image.new("L", (W, H), 0)
    ImageDraw.Draw(thin).line(r + r[:3], fill=255, width=3)
    dist = ndimage.distance_transform_edt(~(np.asarray(thin) > 0)) / K
    a = np.asarray(img.convert("RGB")).astype(float)
    grain = 1 + (np.random.RandomState(5).randn(H, W) * .018)[..., None]
    for half, col in ((1.32, (176, 150, 108)), (1.285, (240, 226, 192)), (1.12, (228, 211, 172)), (1.10, (240, 226, 192))):
        k = np.clip((half - dist) * K / 1.5, 0, 1)[..., None]
        a = a * (1 - k) + np.array(col, float) * grain * k
    img = Image.fromarray(np.clip(a, 0, 255).astype("uint8")).convert("RGBA")
    img = gardens(img)
    # trees and flowers in the open lawn, never on a plot, a name, the walk or a painted place
    b = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(b)
    for x, z, half in NAMES.values():                                    # the name, its paved garden and the banner behind it
        x, y = px(x, z)
        d.rectangle((x - half * K, y - 2.6 * K, x + half * K, y + .9 * K), fill=255)
    d.line(r + r[:3], fill=255, width=int(3.1 * K), joint="curve")
    d.ellipse((W / 2 - 190, H / 2 - 60, W / 2 + 190, H / 2 + 420), fill=255)
    for k, L in lots.items():
        x, y = px(L["xyz"][0], L["xyz"][2])
        lx, ly = px(*L["label_xz"])
        d.rectangle((x - 125, y - 260, x + 125, y + 120), fill=255)
        d.rectangle((lx - L["label_half"][0] * K - 30, ly - 60, lx + L["label_half"][0] * K + 30, ly + 130), fill=255)
    # the winter pieces (holiday_layout.json) keep a clear spot of lawn; "python make_board_art_v05.py holiday" looks for one near each wish
    hol = json.load(open(os.path.join(HERE, "..", "holiday_layout.json"), encoding="utf-8"))
    if "holiday" in sys.argv:
        free = ndimage.distance_transform_edt(np.pad(~(np.asarray(b) > 0), 1))[1:-1, 1:-1] / K
        took = []
        for it in hol["standees"]:
            if it.get("fixed"):
                took.append((it["x"], it["z"]))
                continue
            wx, wz = it.get("wish", (it["x"], it["z"]))
            need = .42 * it["height"] + .12
            gx, gz = (xx - W / 2) / K, (H / 2 - yy) / K
            good = (free > need) & (np.abs(gx) < 20.4) & (gz > -13.0) & (gz < 11.9)
            for a, c in took:
                good &= (gx - a) ** 2 + (gz - c) ** 2 > 2.6 ** 2
            cost = np.where(good, (gx - wx) ** 2 + (gz - wz) ** 2, 1e9)
            j, i = np.unravel_index(int(cost.argmin()), cost.shape)
            it["x"], it["z"] = round(float(gx[j, i]), 2), round(float(gz[j, i]), 2)
            took.append((it["x"], it["z"]))
            print(it["id"], it["x"], it["z"], "wish", wx, wz)
        json.dump(hol, open(os.path.join(HERE, "..", "holiday_layout.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    for it in hol["standees"]:
        x, y = px(it["x"], it["z"])
        d.rectangle((x - it["height"] * .5 * K, y - it["height"] * 1.1 * K, x + it["height"] * .5 * K, y + 14), fill=255)
    busy = np.asarray(b) > 0
    far = ndimage.distance_transform_edt(~busy)
    pals = [((112, 146, 84), (142, 176, 100), (178, 204, 128)), ((98, 138, 92), (128, 168, 112), (166, 198, 138)), ((132, 152, 78), (164, 182, 96), (198, 208, 128))]
    spots, deco = [], Image.new("RGBA", (W * 2, H * 2))              # drawn at twice the size, so the lines come out smooth
    d = ImageDraw.Draw(deco)
    for _ in range(9000):
        x, y = rng.randrange(20, W - 20), rng.randrange(70, H - 12)
        s = rng.uniform(44, 70)
        if far[y, x] > s * .62 and far[max(0, int(y - s)), x] > 12 and all((x - a) ** 2 + ((y - c) * 1.2) ** 2 > (s + e) ** 2 * .55 for a, c, e in spots):
            spots.append((x, y, s))
        if len(spots) >= 120:
            break
    ground = img.copy()
    for x, y, s in sorted(spots, key=lambda q: q[1]):
        tree(d, x * 2, y * 2, s * 2, pals[rng.randrange(3)])
    for _ in range(700):
        x, y = rng.randrange(W), rng.randrange(H)
        if far[y, x] > 8 and all((x - a) ** 2 + (y - c) ** 2 > 3600 for a, c, e in spots):
            c = rng.choice([(255, 250, 240), (246, 196, 204), (250, 222, 128), (214, 200, 236)])
            for k in range(rng.randint(2, 4)):
                a, e = x + rng.randint(-14, 14), y + rng.randint(-9, 9)
                d.ellipse((a * 2 - 9, e * 2 - 9, a * 2 + 9, e * 2 + 9), fill=c + (255,), outline=INK + (150,), width=2)
    img.alpha_composite(deco.resize((W, H), Image.LANCZOS))
    img = img.convert("RGB")
    img.save(os.path.join(BK, "board_mat_v05.jpg"), quality=90)
    # 0.8.3, Seasons & Festivals: the same places in spring blossom and in autumn color (dice of their own, so the boards above stay as they are)
    looks = {"spring": (((1.0, 1.02, .97), [((222, 138, 158), (242, 174, 190), (253, 212, 220)), ((112, 150, 88), (146, 182, 106), (182, 208, 134)), ((236, 196, 200), (248, 222, 224), (255, 242, 240))]),
                        [(253, 214, 224), (255, 240, 244), (246, 190, 206)]),
             "autumn": (((1.07, .985, .86), [((190, 96, 48), (220, 130, 66), (242, 168, 96)), ((196, 142, 46), (226, 176, 72), (246, 206, 116)), ((160, 78, 58), (190, 104, 76), (216, 140, 104)), ((140, 138, 70), (170, 166, 88), (200, 194, 116))]),
                        [(214, 116, 58), (232, 170, 74), (178, 88, 60)])}
    for name, ((tint, pal), bits) in looks.items():
        r2 = random.Random("grindline " + name)
        q = np.asarray(ground.convert("RGB")).astype(float)
        lawn_ = np.clip((np.minimum(q[..., 0], q[..., 1]) - q[..., 2] - 18) / 34, 0, 1) * np.clip((q[..., 1] - q[..., 0] + 14) / 20, 0, 1)
        lawn_ = ndimage.gaussian_filter(lawn_, 1.2)[..., None]
        q = np.clip(q * (1 - lawn_) + np.clip(q * np.array(tint), 0, 255) * lawn_, 0, 255)
        out = Image.fromarray(q.astype("uint8")).convert("RGBA")
        deco2 = Image.new("RGBA", (W * 2, H * 2))
        d = ImageDraw.Draw(deco2)
        for x, y, s in spots:                                              # fallen petals or leaves round each tree
            for k in range(9):
                a, e = x + r2.gauss(0, s * .62), y + r2.uniform(-s * .05, s * .42)
                d.ellipse((a * 2 - 9, e * 2 - 6, a * 2 + 9, e * 2 + 6), fill=r2.choice(bits) + (255,), outline=INK + (110,), width=2)
        for x, y, s in sorted(spots, key=lambda t: t[1]):
            tree(d, x * 2, y * 2, s * 2, pal[r2.randrange(len(pal))])
        for _ in range(420):
            x, y = r2.randrange(W), r2.randrange(H)
            if far[y, x] > 8 and all((x - a) ** 2 + (y - c) ** 2 > 3600 for a, c, e in spots):
                for k in range(r2.randint(1, 3)):
                    a, e = x + r2.randint(-16, 16), y + r2.randint(-9, 9)
                    d.ellipse((a * 2 - 9, e * 2 - 6, a * 2 + 9, e * 2 + 6), fill=r2.choice(bits) + (255,), outline=INK + (110,), width=2)
        out.alpha_composite(deco2.resize((W, H), Image.LANCZOS))
        out.convert("RGB").save(os.path.join(BK, f"board_mat_v05_{name}.jpg"), quality=88)
    # winter: snow on whatever is grass or sand, the same drawing underneath
    a = np.asarray(img).astype(float)
    green = np.clip((np.minimum(a[..., 0], a[..., 1]) - a[..., 2] - 18) / 34, 0, 1) * np.clip((a.mean(2) - 95) / 60, 0, 1)
    green = ndimage.gaussian_filter(green, 1.2)[..., None] * .86
    snow = np.array([246, 249, 254.]) - (210 - a.mean(2, keepdims=True)).clip(0, 90) * .42
    Image.fromarray(np.clip(a * (1 - green) + snow * green, 0, 255).astype("uint8")).save(os.path.join(BK, "board_mat_v05_snow.jpg"), quality=88)
    # the plots: a stone edge in the district's colour, a lawn, a paved front
    tile = Image.fromarray(np.clip(g[900:900 + 480, 1500:1500 + 600], 0, 255).astype("uint8"))
    for name, (edge, pave) in STONE.items():
        S = 2
        im = Image.new("RGBA", (640 * S, 520 * S))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((6 * S, 14 * S, 634 * S, 516 * S), 60 * S, fill=(80, 62, 48, 70))
        d.rounded_rectangle((6 * S, 4 * S, 634 * S, 506 * S), 60 * S, fill=INK + (255,))
        d.rounded_rectangle((13 * S, 11 * S, 627 * S, 499 * S), 54 * S, fill=edge + (255,))
        d.rounded_rectangle((30 * S, 28 * S, 610 * S, 482 * S), 42 * S, fill=INK + (255,))
        d.rounded_rectangle((35 * S, 33 * S, 605 * S, 477 * S), 38 * S, fill=pave + (255,))
        mask = Image.new("L", im.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle((60 * S, 58 * S, 580 * S, 350 * S), 30 * S, fill=255)
        im.paste(tile.resize(im.size, Image.LANCZOS), (0, 0), mask)
        d.rounded_rectangle((60 * S, 58 * S, 580 * S, 350 * S), 30 * S, outline=tuple(int(v * .82) for v in pave) + (255,), width=5 * S)
        jo = tuple(int(v * .88) for v in pave) + (255,)
        for x in range(110, 600, 82):                                    # joints of the paved front
            d.line((x * S, 362 * S, x * S, 474 * S), fill=jo, width=3 * S)
        d.line((40 * S, 418 * S, 600 * S, 418 * S), fill=jo, width=3 * S)
        for x, y in ((88, 88), (552, 88), (88, 322), (552, 322)):          # a flower bed in each corner of the lawn
            for k in range(7):
                a, e = x + rng.randint(-20, 20), y + rng.randint(-16, 16)
                d.ellipse(((a - 11) * S, (e - 9) * S, (a + 11) * S, (e + 9) * S), fill=(120, 158, 88, 255))
            for k in range(5):
                a, e = x + rng.randint(-20, 20), y + rng.randint(-16, 14)
                c = rng.choice([(252, 214, 222), (255, 246, 226), (250, 214, 116), edge])
                d.ellipse(((a - 7) * S, (e - 7) * S, (a + 7) * S, (e + 7) * S), fill=c + (255,), outline=INK + (170,), width=S)
        im.resize((640, 520), Image.LANCZOS).save(os.path.join(BK, f"plot_{name.lower()}.png"), optimize=True)


if __name__ == "__main__":
    main()

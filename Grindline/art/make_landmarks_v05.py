#!/usr/bin/env python3
"""GRINDLINE 0.8.2: the standing buildings of the board, cut out of Crystal's painted squares (stand-ins until painted buildings exist).

    python art/make_landmarks_v05.py SQUARES_DIR OUT_DIR
Each square 00-27 has its subject on a plain cream field. The cream is flooded away from the edge, stray sparkles are dropped,
and what is left gets the same white die-cut rim as the standees. 28-39 are whole scenes, so they stand as small framed pictures.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter
from scipy import ndimage

BOTTOM = {0: .87, 1: .84, 2: .83, 5: .74, 7: .795, 8: .765, 9: .80, 10: .82, 3: .80, 4: .87, 6: .87, 18: .87, 19: .87, 14: .815, 21: .87}


def cut(im, n):
    im = im.convert("RGB").resize((640, 640), Image.LANCZOS)
    a = np.asarray(im).astype(int)
    x0, x1, y0, y1 = 76, 564, 70, int(640 * BOTTOM.get(n, .86))
    q = (a[y0:y1, x0:x1] // 6).reshape(-1, 3)
    v, c = np.unique(q[q.sum(1) > 110], axis=0, return_counts=True)
    field = v[c.argmax()] * 6 + 3                      # the colour most of the field has
    near = (np.abs(a - field).max(axis=2) < 26)
    near[:, :x0] = near[:, x1:] = near[:y0] = near[y1:] = False
    badge = np.zeros((640, 640), bool)
    badge[:200, :226] = True
    # the cream that touches the edge of the picture is the field; cream inside a subject stays
    lab, k = ndimage.label(near)
    edge = set(np.unique(lab[y0:y1, x0:x0 + 8])) | set(np.unique(lab[y0:y1, x1 - 8:x1])) | set(np.unique(lab[y0:y0 + 8, 230:x1])) | set(np.unique(lab[y1 - 6:y1, x0:x1]))
    edge.discard(0)
    fg = ~np.isin(lab, list(edge))
    fg[:, :x0] = fg[:, x1:] = fg[:y0] = fg[y1:] = False
    fg &= ~badge
    fg = ndimage.binary_opening(fg, iterations=2)
    lab, k = ndimage.label(ndimage.binary_dilation(fg, iterations=5))
    size = ndimage.sum(fg, lab, range(1, k + 1))
    keep = [i + 1 for i, s in enumerate(size) if s > max(size) * .10]
    fg &= np.isin(lab, keep)
    fg = ndimage.binary_fill_holes(ndimage.binary_closing(fg, iterations=2))
    m = Image.fromarray((fg * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(1.0))
    out = im.convert("RGBA")
    out.putalpha(m)
    return out.crop(m.getbbox())


def rim(im, w=9):
    """White die-cut edge with a thin brown line, as on the standees."""
    p = w + 6
    big = Image.new("RGBA", (im.width + 2 * p, im.height + 2 * p))
    big.alpha_composite(im, (p, p))
    al = np.asarray(big.getchannel("A")) > 90
    d = ndimage.distance_transform_edt(~al)
    line = Image.fromarray((np.clip(w + 3 - d, 0, 1) * 255).astype("uint8"))
    white = Image.fromarray((np.clip(w + .5 - d, 0, 1) * 255).astype("uint8"))
    out = Image.new("RGBA", big.size)
    out.paste((104, 78, 58, 255), (0, 0), line)
    out.paste((255, 252, 244, 255), (0, 0), white)
    out.alpha_composite(big)
    return out


def framed(im):
    im = im.convert("RGB").resize((640, 640), Image.LANCZOS).crop((46, 46, 594, 594)).resize((420, 420), Image.LANCZOS).convert("RGBA")
    m = Image.new("L", (840, 840), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, 839, 839), 90, fill=255)
    im.putalpha(m.resize((420, 420), Image.LANCZOS))
    return rim(im, 11)


# painted shop fronts that already exist in art/074 stand on their own squares; Midtown's crossroads uses the same signpost as Southside's
SHOPS = {4: "store_pawn_refurb", 6: "store_corner_bodega", 23: "store_auto_tech", 27: "store_boardwalk"}
SAME = {15: 1}


# the clock tower of the painted town behind the board, corner by corner, three times its size there
STATION = [(364, 38), (370, 82), (468, 250), (467, 288), (489, 392), (485, 514), (706, 622), (788, 664), (777, 690), (776, 772), (652, 832), (600, 884),
           (605, 966), (396, 880), (384, 878), (362, 866), (325, 890), (222, 838), (30, 696), (34, 590), (70, 568), (66, 456), (142, 357), (248, 388),
           (246, 408), (258, 384), (268, 290), (261, 250), (282, 240), (360, 80)]


def station():
    im = Image.open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "board_kawaii", "town", "town_base.jpg")).convert("RGB")
    im = im.crop((590, 190, 870, 560)).resize((840, 1110), Image.LANCZOS).filter(ImageFilter.UnsharpMask(3, 90, 2)).convert("RGBA")
    m = Image.new("L", im.size, 0)
    ImageDraw.Draw(m).polygon(STATION, fill=255)
    im.putalpha(m.filter(ImageFilter.GaussianBlur(1.6)))
    return rim(im.crop(m.getbbox()), 12)


if __name__ == "__main__":
    src, dst = sys.argv[1:3]
    os.makedirs(dst, exist_ok=True)
    station().save(os.path.join(dst, "station.png"), optimize=True)
    for n in range(40):
        p = os.path.join(src, f"square_{n:02d}.png")
        if not os.path.isfile(p):
            continue
        im = Image.open(p)
        shop = os.path.join(os.path.dirname(os.path.abspath(__file__)), "074", SHOPS.get(n, "-") + ".png")
        if os.path.isfile(shop):
            o = Image.open(shop).convert("RGBA")
            o = rim(o.crop(o.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox()))
        elif n in SAME:
            o = rim(cut(Image.open(os.path.join(src, f"square_{SAME[n]:02d}.png")), SAME[n]))
        else:
            o = rim(cut(im, n)) if n < 28 else framed(im)
        o.thumbnail((400, 400), Image.LANCZOS)
        o.quantize(255, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).save(os.path.join(dst, f"stop_{n:02d}.png"), optimize=True)

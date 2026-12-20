#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
paint_town.py -- paints CROSSTOWN, the soft pastel kawaii town map that lies under the
GRINDLINE 3D game table.

Outputs (written next to this script):
  town_base.png        4096 x 2944 RGB   the painted town (top = north = far side of table)
  town_scene_fair.png  4096 x 2944 RGBA  festive overlay for fair weeks (balloons, crowds, carts)
  town_scenes.json     which overlay shows on which weeks
  preview.jpg          1600 px wide review image (base + fair + table box in dark brown)

Deterministic: fixed seed.  Run:  python3 paint_town.py
Env TOWN_SS=1 renders without supersampling (fast draft); default 2 (draw at 2x, downscale).
"""
import json
import math
import os
import random
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

Image.MAX_IMAGE_PIXELS = None
RS = Image.Resampling
OUT = os.path.dirname(os.path.abspath(__file__))

W, H = 4096, 2944
S = int(os.environ.get("TOWN_SS", "2"))
SW, SH = W * S, H * S
SEED = 1220
G = 4  # occupancy grid cell size (1x px)

TABLE = (1325, 995, 2771, 1949)
TM = (TABLE[0] - 60, TABLE[1] - 60, TABLE[2] + 60, TABLE[3] + 60)  # keep-clear ring

# ----------------------------------------------------------------- palette
OL = (70, 50, 60)
OLW = 3.5
ROAD_OL = (110, 92, 104)
SIDEWALK = (240, 230, 218)
CURB = (164, 154, 176)
ASPH = (186, 180, 202)
DASH = (252, 242, 204)
SAND = (248, 228, 182)
SAND_DK = (232, 206, 156)
BANK = (232, 222, 196)
WATER = (146, 204, 232)
WATER_EDGE = (104, 160, 196)
WATER_LIGHT = (196, 232, 246)
WATER_DARK = (96, 150, 190)
FOAM = (250, 254, 255)
WOOD = (222, 184, 140)
WOOD_DK = (190, 150, 110)
TRUNK = (164, 120, 98)
PAVE = (240, 230, 216)
PAVE_LINE = (226, 212, 198)
TABLE_FILL = (214, 200, 182)
SHADOW_COL = (82, 72, 126)
CREAM = (255, 248, 226)
WIN = (255, 244, 206)
WIN_B = (204, 228, 248)
BLUSH = (250, 168, 182)
PINK = (250, 182, 200)
MINT = (170, 226, 204)
BUTTER = (255, 228, 140)
LILAC = (200, 180, 232)
PEACH = (255, 196, 160)
SKY = (160, 208, 246)
RED = (236, 100, 108)

TREE_GREENS = [(150, 208, 150), (132, 198, 150), (170, 216, 142), (122, 190, 146),
               (184, 222, 150), (140, 204, 170)]
HILL_COLS = [(172, 218, 162), (160, 210, 158), (184, 224, 168), (166, 214, 170)]


def shade(c, f):
    return tuple(max(0, min(255, int(round(v * f)))) for v in c[:3]) + tuple(c[3:])


def mix(a, b, t):
    return tuple(int(round(a[i] * (1 - t) + b[i] * t)) for i in range(3))


def lighten(c, t=0.35):
    return mix(c, (255, 255, 255), t)


# ----------------------------------------------------------------- pen (1x coords, drawn at S)
class Pen:
    def __init__(self, img):
        self.img = img
        self.d = ImageDraw.Draw(img)

    @staticmethod
    def _w(w):
        return max(1, int(round(w * S)))

    def _kw(self, fill, ol, w):
        kw = {"fill": fill}
        if ol is not None and w and w > 0:
            kw.update(outline=ol, width=self._w(w))
        return kw

    def rect(self, x0, y0, x1, y1, fill=None, ol=OL, w=OLW, r=0):
        if x1 < x0:
            x0, x1 = x1, x0
        if y1 < y0:
            y0, y1 = y1, y0
        if x1 - x0 < 0.6 or y1 - y0 < 0.6:
            return
        r = min(r, (x1 - x0) / 2 - 0.01, (y1 - y0) / 2 - 0.01)
        box = [x0 * S, y0 * S, x1 * S, y1 * S]
        kw = self._kw(fill, ol, w)
        if r * S >= 1:
            self.d.rounded_rectangle(box, radius=int(r * S), **kw)
        else:
            self.d.rectangle(box, **kw)

    def ell(self, cx, cy, rx, ry, fill=None, ol=OL, w=OLW):
        if rx <= 0.3 or ry <= 0.3:
            return
        self.d.ellipse([(cx - rx) * S, (cy - ry) * S, (cx + rx) * S, (cy + ry) * S],
                       **self._kw(fill, ol, w))

    def dot(self, cx, cy, r, fill):
        self.ell(cx, cy, r, r, fill=fill, ol=None)

    def poly(self, pts, fill=None, ol=OL, w=OLW):
        self.d.polygon([(x * S, y * S) for x, y in pts], **self._kw(fill, ol, w))

    def line(self, pts, fill=OL, w=OLW, curve=True):
        self.d.line([(x * S, y * S) for x, y in pts], fill=fill, width=self._w(w),
                    joint="curve" if curve else None)

    def arc(self, cx, cy, rx, ry, a0, a1, fill=OL, w=OLW):
        if rx <= 0.3 or ry <= 0.3:
            return
        self.d.arc([(cx - rx) * S, (cy - ry) * S, (cx + rx) * S, (cy + ry) * S], a0, a1,
                   fill=fill, width=self._w(w))

    def pie(self, cx, cy, rx, ry, a0, a1, fill=None, ol=OL, w=OLW):
        self.d.pieslice([(cx - rx) * S, (cy - ry) * S, (cx + rx) * S, (cy + ry) * S], a0, a1,
                        **self._kw(fill, ol, w))

    def chord(self, cx, cy, rx, ry, a0, a1, fill=None, ol=OL, w=OLW):
        self.d.chord([(cx - rx) * S, (cy - ry) * S, (cx + rx) * S, (cy + ry) * S], a0, a1,
                     **self._kw(fill, ol, w))


def thr(m, t):
    return m.point(lambda v: 255 if v > t else 0)


def fill_mask(img, color, mask):
    img.paste(color, (0, 0, img.size[0], img.size[1]), mask)


# ----------------------------------------------------------------- occupancy grids
GW, GH = W // G, H // G
R_hard = np.zeros((GH, GW), bool)   # water, beach, keep-clear ring, special zones
R_road = np.zeros((GH, GW), bool)
R_asph = np.zeros((GH, GW), bool)
R_build = np.zeros((GH, GW), bool)
R_tree = np.zeros((GH, GW), bool)
R_water = np.zeros((GH, GW), bool)
R_sea = np.zeros((GH, GW), bool)


def gsl(x0, y0, x1, y1):
    gy0 = int(max(0, min(GH, math.floor(y0 / G))))
    gy1 = int(max(0, min(GH, math.ceil(y1 / G))))
    gx0 = int(max(0, min(GW, math.floor(x0 / G))))
    gx1 = int(max(0, min(GW, math.ceil(x1 / G))))
    return slice(gy0, gy1), slice(gx0, gx1)


def mark(arr, x0, y0, x1, y1):
    sy, sx = gsl(x0, y0, x1, y1)
    arr[sy, sx] = True


def busy(arr, x0, y0, x1, y1):
    sy, sx = gsl(x0, y0, x1, y1)
    a = arr[sy, sx]
    return a.size > 0 and bool(a.any())


def at(arr, x, y):
    gx, gy = int(x // G), int(y // G)
    if 0 <= gx < GW and 0 <= gy < GH:
        return bool(arr[gy, gx])
    return True


def mask_to_grid(mask, t=40):
    return np.array(mask.resize((GW, GH), RS.BOX)) > t


# ----------------------------------------------------------------- sprites / shadows
SPRITES = []


def add_sprite(base_y, fn):
    SPRITES.append((base_y, len(SPRITES), fn))


SHADOW = None   # L image
SHP = None      # Pen on SHADOW


def shadow_ell(cx, cy, rx, ry):
    SHP.ell(cx, cy, rx, ry, fill=255, ol=None)


def shadow_poly(pts):
    SHP.poly(pts, fill=255, ol=None)


# ----------------------------------------------------------------- geometry helpers
def catmull(points, n=16):
    P = [points[0]] + list(points) + [points[-1]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            t = k / n
            t2, t3 = t * t, t * t * t
            out.append(tuple(
                0.5 * (2 * p1[j] + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2
                       + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in range(2)))
    out.append(tuple(points[-1]))
    return out


def resample(path, step):
    out = [path[0]]
    acc = 0.0
    for i in range(1, len(path)):
        x0, y0 = path[i - 1]
        x1, y1 = path[i]
        seg = math.hypot(x1 - x0, y1 - y0)
        if seg == 0:
            continue
        pos = step - acc
        while pos <= seg:
            t = pos / seg
            out.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t))
            pos += step
        acc = seg - (pos - step)
    return out


def normals(path):
    ns = []
    for i in range(len(path)):
        a = path[max(0, i - 1)]
        b = path[min(len(path) - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy) or 1
        ns.append((-dy / L, dx / L))  # right-hand normal (screen coords)
    return ns


# ================================================================= LAYOUT
COAST = [(3050, -80), (3150, 300), (3350, 650), (3550, 1000), (3700, 1350), (3800, 1600),
         (3950, 1900), (4180, 2090)]
RIVER = [(380, -70), (520, 280), (760, 520), (980, 780), (1100, 1080), (1150, 1380), (1185, 1700),
         (1250, 2100), (1450, 2240), (1700, 2290), (2050, 2295), (2450, 2265), (2800, 2200),
         (3050, 2110), (3300, 1960), (3550, 1760), (3780, 1610), (3990, 1520)]

# streets: (x0, y0, x1, y1, kind)  kind 'a' avenue / 's' street
STREETS = [
    # Northgate
    (0 - 40, 600, 740, 600, "s"), (1000, 600, 1740, 600, "s"),
    (-40, 1200, 1040, 1200, "s"),
    (-40, 1470, 1265, 1470, "a"),                       # West Avenue -> table
    (200, 600, 200, 2984, "s"), (600, 1200, 600, 2984, "s"),
    (1480, 600, 1480, 935, "s"),
    # Southside
    (950, 1470, 950, 2984, "s"),
    (-40, 1780, 1110, 1780, "s"), (-40, 2100, 1160, 2100, "s"),
    (-40, 2420, 4136, 2420, "s"),
    (-40, 2720, 3050, 2720, "s"), (3500, 2720, 4136, 2720, "s"),
    (1450, 2330, 1450, 2984, "s"), (1750, 2330, 1750, 2984, "s"),
    (2050, 2009, 2050, 2984, "a"),                       # South Avenue -> table
    (2050, 890, 2050, 935, "a"),                         # North Avenue stub (fair ring -> table)
    # Harborline
    (2380, 300, 3300, 300, "s"), (2380, 600, 3420, 600, "s"),
    (2620, -40, 2620, 935, "s"),
    (3050, 450, 3050, 2984, "s"),
    (2831, 1150, 3700, 1150, "s"),
    (2831, 1470, 3800, 1470, "a"),                       # East Avenue -> table / boardwalk
    # Midtown
    (2831, 1760, 3380, 1760, "s"),
    (2400, 2330, 2400, 2984, "s"), (2750, 2290, 2750, 2984, "s"),
    (3500, 1880, 3500, 2984, "s"), (3850, 1960, 3850, 2984, "s"),
]
RING = (1740, 280, 2380, 900)   # fairground ring road (centre line), radius 90
FAIR = (1768, 308, 2352, 872)

STYLES = {
    "north": dict(w=(58, 104), d=(44, 66), h=(40, 66), gap=(8, 20),
                  bodies=[(244, 244, 250), (230, 238, 246), (248, 242, 232), (234, 242, 238)],
                  roofs=[(118, 142, 188), (134, 160, 204), (106, 130, 174), (150, 172, 210)],
                  kinds=["gable", "gable", "hip", "flat"]),
    "harbor": dict(w=(52, 92), d=(40, 58), h=(32, 54), gap=(8, 22),
                   bodies=[(255, 252, 240), (236, 248, 248), (252, 242, 228), (242, 250, 240)],
                   roofs=[(252, 214, 110), (248, 230, 160), (255, 200, 118), (250, 238, 182)],
                   kinds=["gable", "gable", "hip", "flat"]),
    "south": dict(w=(42, 62), d=(42, 56), h=(52, 74), gap=(2, 7),
                  bodies=[(255, 238, 224), (252, 230, 234), (255, 246, 228), (248, 234, 216)],
                  roofs=[(244, 168, 128), (216, 124, 98), (238, 150, 112), (228, 138, 112)],
                  kinds=["gable"]),
    "mid": dict(w=(64, 116), d=(54, 86), h=(90, 210), gap=(8, 18),
                bodies=[(228, 230, 240), (234, 228, 242), (222, 232, 240), (240, 238, 246)],
                roofs=[(172, 172, 190), (188, 168, 214), (160, 162, 198), (202, 188, 222)],
                kinds=["flat", "tower", "round", "tower", "flat"]),
}

BLOCKS = []


def add_blocks(style, xs, ys):
    for (x0, x1) in xs:
        for (y0, y1) in ys:
            BLOCKS.append((style, (x0, y0, x1, y1)))


# Northgate
BLOCKS += [("north", (4, 628, 172, 1172)), ("north", (4, 1228, 172, 1429)),
           ("north", (228, 1228, 572, 1429)), ("north", (628, 1228, 1120, 1429)),
           ("north", (1508, 628, 1712, 925)), ("north", (1040, 628, 1452, 925))]
# Harborline
BLOCKS += [("harbor", r) for r in [(2408, 4, 2592, 272), (2648, 4, 3200, 272),
                                    (2408, 328, 2592, 572), (2648, 328, 3400, 572),
                                    (2408, 628, 2592, 925), (2648, 628, 3022, 1122),
                                    (3078, 628, 3600, 1122), (2859, 1178, 3022, 1429),
                                    (3078, 1178, 3700, 1429)]]
# Midtown
BLOCKS += [("mid", r) for r in [(2859, 1511, 3022, 1732), (3078, 1511, 3700, 1732),
                                 (2859, 1788, 3022, 2100), (3078, 1788, 3480, 2100),
                                 (2078, 2300, 2372, 2392), (2428, 2300, 2722, 2392),
                                 (2778, 2250, 3022, 2392), (3078, 2000, 3472, 2392),
                                 (3528, 1900, 3822, 2392), (3878, 1980, 4092, 2392),
                                 (2078, 2448, 2372, 2692), (2428, 2448, 2722, 2692),
                                 (2778, 2448, 3022, 2692), (3878, 2448, 4092, 2692),
                                 (2078, 2748, 2372, 2940), (2428, 2748, 2722, 2940),
                                 (2778, 2748, 3022, 2940), (3528, 2748, 3822, 2940),
                                 (3878, 2748, 4092, 2940)]]
# Southside
add_blocks("south", [(4, 172), (228, 572), (628, 922), (978, 1180)],
           [(1511, 1752), (1808, 2072), (2128, 2392), (2448, 2692), (2748, 2940)])
BLOCKS = [b for b in BLOCKS if b[1] != (228, 1808, 572, 2072)]      # pond park
BLOCKS = [b for b in BLOCKS if b[1] not in ((978, 2128, 1180, 2392), (978, 2448, 1180, 2692),
                                             (978, 2748, 1180, 2940))]
add_blocks("south", [(978, 1422), (1478, 1722), (1778, 2009)], [(2448, 2692), (2748, 2940)])
BLOCKS = [b for b in BLOCKS if b[1] != (1478, 2448, 1722, 2692)]   # playground
BLOCKS += [("south", (978, 2128, 1422, 2392)), ("south", (1478, 2300, 1722, 2392)),
           ("south", (1778, 2330, 2009, 2392))]

SPECIAL = {
    "campus": (228, 628, 1000, 1172),
    "nparkk": (1000, 280, 1712, 572),
    "pond": (228, 1808, 572, 2072),
    "fair": FAIR,
    "plaza": (3078, 2448, 3472, 2940),
    "exchange": (3528, 2448, 3822, 2692),
    "play": (1478, 2448, 1722, 2692),
}


def district(x, y):
    if y < 1470:
        if x < 1740:
            return "north"
        if x < 2380 and y < 900:
            return "fair"
        return "harbor"
    return "south" if x < 2050 else "mid"


# ================================================================= GROUND
def ground_texture(nrs):
    def octave(sw, sh):
        a = nrs.random((sh, sw)).astype(np.float32)
        im = Image.fromarray((a * 255).astype(np.uint8)).resize((W // 2, H // 2), RS.BICUBIC)
        return np.asarray(im, np.float32) / 255.0

    n = octave(10, 8) * 0.55 + octave(36, 26) * 0.3 + octave(120, 86) * 0.15
    n = (n - n.min()) / (n.max() - n.min() + 1e-6)
    a = np.array((170, 216, 168), np.float32)
    b = np.array((204, 234, 186), np.float32)
    col = a[None, None, :] * (1 - n[..., None]) + b[None, None, :] * n[..., None]
    # warm tint south-west, cooler north-east
    yy, xx = np.mgrid[0:H // 2, 0:W // 2].astype(np.float32)
    warm = np.clip((yy / (H / 2)) * 0.6 - (xx / (W / 2)) * 0.3, 0, 1)[..., None]
    col = col * (1 - 0.12 * warm) + np.array((226, 228, 176), np.float32) * 0.12 * warm
    img = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8), "RGB")
    return img.resize((SW, SH), RS.BILINEAR)


HILLS = [  # cx, cy, rx, ry, colour index
    (150, 110, 430, 250, 0), (640, 40, 470, 240, 1), (1090, 120, 430, 230, 2),
    (1520, 40, 430, 220, 0), (1980, 20, 470, 190, 3), (2420, 10, 380, 170, 1),
    (2830, -20, 320, 150, 2),
    (330, 330, 360, 190, 2), (870, 330, 330, 180, 3), (1360, 300, 330, 170, 1),
    (1700, 230, 260, 120, 2), (60, 470, 220, 110, 1),
]


def draw_hills(p):
    for cx, cy, rx, ry, ci in sorted(HILLS, key=lambda h: h[1] + h[3]):
        base = HILL_COLS[ci]
        p.ell(cx, cy, rx, ry, fill=shade(base, 0.86), w=OLW)
        p.ell(cx - rx * 0.03, cy - ry * 0.09, rx * 0.95, ry * 0.88, fill=base, ol=None)
        p.ell(cx - rx * 0.22, cy - ry * 0.32, rx * 0.5, ry * 0.34, fill=shade(base, 1.06), ol=None)
        # contour hint
        p.arc(cx, cy + ry * 0.05, rx * 0.8, ry * 0.7, 25, 155, fill=shade(base, 0.92), w=2.5)


def draw_tufts(p, rr):
    for _ in range(9000):
        x, y = rr.uniform(0, W), rr.uniform(0, H)
        c = (138, 190, 140) if rr.random() < 0.6 else (156, 202, 146)
        s = rr.uniform(3, 6)
        p.line([(x - s, y - s), (x, y), (x + s, y - s * 1.2)], fill=c, w=1.8)
    flowers = [(255, 255, 255), (255, 214, 226), (255, 238, 150), (220, 200, 250)]
    for _ in range(4000):
        x, y = rr.uniform(0, W), rr.uniform(0, H)
        p.dot(x, y, rr.uniform(1.6, 2.6), rr.choice(flowers))


# ================================================================= ROADS
def draw_roads(canvas):
    raw_sw = Image.new("L", (SW, SH), 0)
    raw_as = Image.new("L", (SW, SH), 0)
    ps, pa = Pen(raw_sw), Pen(raw_as)
    for x0, y0, x1, y1, k in STREETS:
        tw, aw = (76, 48) if k == "a" else (50, 30)
        ps.line([(x0, y0), (x1, y1)], fill=255, w=tw, curve=False)
        pa.line([(x0, y0), (x1, y1)], fill=255, w=aw, curve=False)
        for (x, y) in ((x0, y0), (x1, y1)):
            ps.dot(x, y, tw / 2, 255)
            pa.dot(x, y, aw / 2, 255)
    x0, y0, x1, y1 = RING
    for pen, ww in ((ps, 50), (pa, 30)):
        pen.d.rounded_rectangle([(x0 - ww / 2) * S, (y0 - ww / 2) * S, (x1 + ww / 2) * S, (y1 + ww / 2) * S],
                                radius=int((90 + ww / 2) * S), outline=255, width=int(ww * S))
    b_sw = raw_sw.filter(ImageFilter.GaussianBlur(11 * S))
    b_as = raw_as.filter(ImageFilter.GaussianBlur(9 * S))
    out = thr(b_sw, 100)
    sw = thr(b_sw, 128)
    curb = thr(b_as, 108)
    asph = thr(b_as, 128)
    fill_mask(canvas, ROAD_OL, out)
    fill_mask(canvas, SIDEWALK, sw)
    fill_mask(canvas, CURB, curb)
    fill_mask(canvas, ASPH, asph)
    R_road[:] |= mask_to_grid(out, 60)
    R_asph[:] |= mask_to_grid(asph, 100)


def crossings():
    pts = []
    for a in STREETS:
        for b in STREETS:
            if a is b:
                continue
            if a[1] == a[3] and b[0] == b[2]:  # a horizontal, b vertical
                y, x = a[1], b[0]
                if min(a[0], a[2]) - 5 <= x <= max(a[0], a[2]) + 5 and min(b[1], b[3]) - 5 <= y <= max(b[1], b[3]) + 5:
                    pts.append((x, y))
    return pts


def draw_road_marks(p):
    cr = crossings()

    def near_cross(x, y, d):
        return any(abs(x - cx) < d and abs(y - cy) < d for cx, cy in cr)

    for x0, y0, x1, y1, k in STREETS:
        L = math.hypot(x1 - x0, y1 - y0)
        n = int(L // 40)
        for i in range(n):
            t0, t1 = i / n, (i + 0.45) / n
            ax, ay = x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0
            bx, by = x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1
            mx, my = (ax + bx) / 2, (ay + by) / 2
            if near_cross(mx, my, 48 if k == "a" else 34) or at(R_hard, mx, my) or not at(R_asph, mx, my):
                continue
            p.line([(ax, ay), (bx, by)], fill=DASH, w=3 if k == "a" else 2.2, curve=False)
    # zebra crossings at avenue crossings
    for x0, y0, x1, y1, k in STREETS:
        if k != "a":
            continue
        horiz = y0 == y1
        for cx, cy in cr:
            on = (horiz and abs(cy - y0) < 2 and min(x0, x1) <= cx <= max(x0, x1)) or \
                 (not horiz and abs(cx - x0) < 2 and min(y0, y1) <= cy <= max(y0, y1))
            if not on or at(R_hard, cx, cy):
                continue
            for side in (-1, 1):
                if horiz:
                    zx = cx + side * 42
                    for j in range(-3, 4):
                        p.rect(zx - 5, cy + j * 6.2 - 2.2, zx + 5, cy + j * 6.2 + 2.2, fill=(250, 250, 246), ol=None)
                else:
                    zy = cy + side * 42
                    for j in range(-3, 4):
                        p.rect(cx + j * 6.2 - 2.2, zy - 5, cx + j * 6.2 + 2.2, zy + 5, fill=(250, 250, 246), ol=None)


# ================================================================= WATER
def coast_path():
    return catmull(COAST, 24)


def coast_x(y, path):
    for i in range(1, len(path)):
        (x0, y0), (x1, y1) = path[i - 1], path[i]
        if y0 <= y <= y1 and y1 != y0:
            return x0 + (x1 - x0) * (y - y0) / (y1 - y0)
    return path[-1][0]


def draw_beach(p, coast):
    p.line(coast, fill=OL, w=2 * (90 + OLW))
    p.line(coast, fill=SAND, w=2 * 90)


def river_samples():
    path = resample(catmull(RIVER, 20), 3)
    n = len(path)
    out = []
    for i, (x, y) in enumerate(path):
        t = i / (n - 1)
        r = 36 + 16 * t + (30 * ((t - 0.85) / 0.15) ** 2 if t > 0.85 else 0)
        out.append((x, y, r))
    return out


def draw_river(canvas, p, samples, rr):
    rmask = Image.new("L", (SW, SH), 0)
    pm = Pen(rmask)
    for x, y, r in samples:
        p.dot(x, y, r + 13 + OLW, OL)
    for x, y, r in samples:
        p.dot(x, y, r + 13, BANK)
        pm.dot(x, y, r + 14, 255)
    for x, y, r in samples:
        p.dot(x, y, r + 2.5, WATER_EDGE)
    for x, y, r in samples:
        p.dot(x, y, r, WATER)
    # soft lighter current down the middle
    cm = Image.new("L", (SW, SH), 0)
    pc = Pen(cm)
    for x, y, r in samples:
        pc.dot(x - 4, y - 4, r * 0.42, 150)
    cm = cm.filter(ImageFilter.GaussianBlur(9 * S))
    fill_mask(canvas, WATER_LIGHT, cm)
    # bank pebbles
    for i in range(0, len(samples), 7):
        x, y, r = samples[i]
        a = rr.uniform(0, 2 * math.pi)
        p.dot(x + math.cos(a) * (r + 7), y + math.sin(a) * (r + 7), rr.uniform(1.8, 3.2), shade(BANK, 0.86))
    # ripples
    for i in range(10, len(samples) - 5, 24):
        x, y, r = samples[i]
        ox, oy = rr.uniform(-r * 0.5, r * 0.5), rr.uniform(-r * 0.4, r * 0.4)
        p.arc(x + ox, y + oy, 9, 4, 200, 340, fill=(236, 248, 255), w=2.2)
    return rmask


def draw_sea(canvas, p, coast, rr, nrs):
    poly = coast + [(4400, coast[-1][1]), (4400, -200)]
    sm1 = Image.new("L", (W, H), 0)
    ImageDraw.Draw(sm1).polygon(poly, fill=255)
    land = Image.eval(sm1, lambda v: 255 - v)
    b = np.asarray(land.filter(ImageFilter.GaussianBlur(90)), np.float32) / 255.0
    t = np.clip(b * 2.4, 0, 1) ** 1.3
    deep = np.array((118, 178, 226), np.float32)
    shallow = np.array((172, 226, 234), np.float32)
    col = deep * (1 - t[..., None]) + shallow * t[..., None]
    nz = nrs.random((30, 40)).astype(np.float32)
    nz = np.asarray(Image.fromarray((nz * 255).astype(np.uint8)).resize((W, H), RS.BICUBIC), np.float32) / 255
    col += (nz[..., None] - 0.5) * 10
    water = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8), "RGB").resize((SW, SH), RS.BILINEAR)
    smask = Image.new("L", (SW, SH), 0)
    Pen(smask).poly(poly, fill=255, ol=None)
    canvas.paste(water, (0, 0), smask)
    R_sea[:] |= mask_to_grid(smask, 128)
    return smask, t


def draw_foam(canvas, p, coast, river_mask):
    fm = Image.new("L", (SW, SH), 0)
    pf = Pen(fm)
    pf.line(coast, fill=255, w=13)
    ns = normals(coast)
    off = [(x - nx * 30, y - ny * 30) for (x, y), (nx, ny) in zip(coast, ns)]
    for i in range(0, len(off) - 3, 6):
        pf.line(off[i:i + 4], fill=170, w=5)
    rm = river_mask.filter(ImageFilter.MaxFilter(5)) if S == 1 else river_mask
    from PIL import ImageChops
    fm = ImageChops.subtract(fm, rm)
    fill_mask(canvas, FOAM, fm)


def draw_waves(p, rr, tmap):
    n = 0
    tries = 0
    while n < 170 and tries < 5000:
        tries += 1
        x, y = rr.uniform(2900, W - 20), rr.uniform(10, 2100)
        if not at(R_sea, x, y) or busy(~R_sea, x - 40, y - 30, x + 40, y + 30):
            continue
        if tmap[int(min(H - 1, y)), int(min(W - 1, x))] > 0.5:
            continue
        s = rr.uniform(7, 12)
        c = (226, 244, 252)
        p.arc(x - s, y, s, s * 0.55, 200, 340, fill=c, w=2.6)
        p.arc(x + s, y, s, s * 0.55, 200, 340, fill=c, w=2.6)
        n += 1


# ================================================================= BUILDINGS
def windows(p, x, top, w, h, sw, bottom, rr, door=False, color=None):
    usable_w = w - sw - 8
    floors = max(1, int((h - 12) // 24))
    fh = (h - 10) / floors
    cols = max(1, int(usable_w // 19))
    cw = usable_w / cols
    ww = min(11, cw * 0.55)
    wh = min(12, fh * 0.48)
    for f in range(floors):
        cy = top + 7 + fh * (f + 0.45)
        for c in range(cols):
            cx = x + 4 + cw * (c + 0.5)
            if door and f == floors - 1 and c == cols // 2:
                dw = min(12, cw * 0.7)
                p.rect(cx - dw / 2, bottom - min(18, fh * 0.8), cx + dw / 2, bottom + 0.5,
                       fill=rr.choice([(196, 140, 120), (150, 170, 210), (226, 150, 160), (140, 190, 170)]),
                       w=1.8, r=3)
                continue
            col = color or (WIN if rr.random() < 0.78 else WIN_B)
            p.rect(cx - ww / 2, cy - wh / 2, cx + ww / 2, cy + wh / 2, fill=col, ol=shade(OL, 1.3), w=1.5, r=2.5)


def building_shadow(x, y, w, d, h):
    sx, sy = h * 0.42 + 6, h * 0.1 + 4
    shadow_poly([(x + 3, y + 2), (x + w, y + 2), (x + w + sx, y + sy), (x + w + sx, y + d + sy),
                 (x + sx, y + d + sy), (x + 3, y + d + 2)])


def make_building(x, y, w, d, h, body, roof, kind, seed, door=True, awning=None):
    building_shadow(x, y, w, d, h)
    rr = random.Random(seed)

    def fn(p):
        side = shade(body, 0.82)
        top = y + d - h
        sw = max(4, min(14, w * 0.16))
        p.rect(x, top, x + w, y + d, fill=body, ol=None, r=4)
        p.rect(x + w - sw, top, x + w, y + d, fill=side, ol=None, r=0)
        p.rect(x + 2, y + d - 4, x + w - 2, y + d, fill=shade(body, 0.9), ol=None)
        windows(p, x, top, w, h, sw, y + d, rr, door=door)
        if awning:
            ay = y + d - min(26, h * 0.42)
            n = max(3, int(w // 9))
            sw2 = (w + 6) / n
            for i in range(n):
                p.rect(x - 3 + i * sw2, ay - 9, x - 3 + (i + 1) * sw2, ay, fill=awning if i % 2 == 0 else CREAM, ol=None)
                p.pie(x - 3 + (i + 0.5) * sw2, ay, sw2 / 2, 4, 0, 180, fill=awning if i % 2 == 0 else CREAM, ol=None)
            p.rect(x - 3, ay - 9, x + w + 3, ay, fill=None, w=2)
        p.rect(x, top, x + w, y + d, fill=None, ol=OL, w=OLW, r=4)
        if kind == "flat":
            p.rect(x - 2, y - h, x + w + 2, top + 3, fill=roof, r=6)
            p.rect(x + 5, y - h + 5, x + w - 5, top - 3, fill=shade(roof, 1.08), ol=None, r=4)
            if w > 60 and rr.random() < 0.7:
                bx = x + rr.uniform(10, w - 30)
                p.rect(bx, y - h + 9, bx + 16, y - h + 9 + min(14, d * 0.3), fill=shade(roof, 0.9), w=2, r=3)
        elif kind == "gable":
            north = mix(roof, (150, 92, 118), 0.3)
            y0r, y1r = y - h - 3, top + 4
            mid = y0r + (y1r - y0r) * 0.42
            p.rect(x - 4, y0r, x + w + 4, y1r, fill=north, r=7)
            if rr.random() < 0.6:
                cx = x + w * rr.uniform(0.2, 0.7)
                p.rect(cx, y0r - 10, cx + 9, mid + 2, fill=shade(body, 0.86), w=2.2, r=2)
            p.rect(x - 4, mid, x + w + 4, y1r, fill=roof, r=7)
            p.line([(x + 3, mid + 3.5), (x + w - 3, mid + 3.5)], fill=shade(roof, 1.14), w=2.5)
        else:  # hip / round
            p.rect(x - 4, y - h - 3, x + w + 4, top + 4, fill=roof, r=min(w, d) * 0.28)
            p.ell(x + w * 0.38, y - h + d * 0.3, w * 0.22, d * 0.16, fill=shade(roof, 1.12), ol=None)

    add_sprite(y + d, fn)
    mark(R_build, x - 3, y - h, x + w + 3, y + d + 3)


def make_tower(x, y, w, d, h, body, roof, seed):
    cx, rx, ry = x + w / 2, w / 2, d / 2
    gy = y + d / 2
    ty = gy - h
    shadow_ell(cx + h * 0.22 + 6, gy + 6, rx + h * 0.22, ry + 4)
    shadow_poly([(cx, gy - ry), (cx + h * 0.42 + rx, gy - ry + h * 0.08), (cx + h * 0.42 + rx, gy + ry + h * 0.08), (cx, gy + ry)])
    rr = random.Random(seed)
    band = rr.choice([WIN, WIN_B, (230, 236, 252)])

    def fn(p):
        # shaded cylinder body as a sprite
        bw, bh = int(math.ceil(w * S)), int(math.ceil((h + d) * S))
        u = (np.arange(bw, dtype=np.float32) + 0.5) / bw
        f = 1.07 - 0.32 * u ** 1.6 - 0.06 * (1 - u) ** 6
        rowc = np.clip(np.array(body, np.float32)[None, :] * f[:, None], 0, 255).astype(np.uint8)
        arr = np.repeat(rowc[None, :, :], bh, axis=0)
        spr = Image.fromarray(arr, "RGB")
        m = Image.new("L", (bw, bh), 0)
        md = ImageDraw.Draw(m)
        md.rectangle([0, ry * S, bw, (ry + h) * S], fill=255)
        md.ellipse([0, h * S, bw - 1, (h + d) * S - 1], fill=255)
        p.img.paste(spr, (int(x * S), int((ty - ry) * S)), m)
        floors = max(2, int(h // 24))
        for k in range(1, floors):
            yy = ty + k * h / floors + 4
            p.arc(cx, yy, rx - 4, ry - 2, 18, 162, fill=band, w=5)
            p.arc(cx, yy + 3.5, rx - 4, ry - 2, 25, 155, fill=shade(band, 0.85), w=1.5)
        p.line([(x, ty), (x, gy)], fill=OL, w=OLW, curve=False)
        p.line([(x + w, ty), (x + w, gy)], fill=OL, w=OLW, curve=False)
        p.arc(cx, gy, rx, ry, 0, 180, fill=OL, w=OLW)
        p.ell(cx, ty, rx + 1.5, ry + 1.5, fill=roof)
        p.ell(cx, ty + 1, rx * 0.72, ry * 0.66, fill=shade(roof, 1.08), ol=None)
        if rr.random() < 0.6:
            p.line([(cx, ty - 4), (cx, ty - 30)], fill=OL, w=2.5)
            p.dot(cx, ty - 31, 3.4, RED)

    add_sprite(gy + ry, fn)
    mark(R_build, x - 3, ty - ry, x + w + 3, gy + ry + 3)


def can_place(x, fy, w, d, h):
    if x < -6 or x + w > W + 6 or fy - h < -30:
        return False
    if busy(R_road, x, fy, x + w, fy + d):
        return False
    if busy(R_hard, x - 4, fy - h, x + w + 4, fy + d + 4):
        return False
    if busy(R_build, x - 2, fy - h, x + w + 2, fy + d):
        return False
    return True


GROUND_OPS = []


def fill_block(style, rect, rr):
    if style == "mid":
        return fill_block_dense(rect, rr)
    bx0, by0, bx1, by1 = rect
    st = STYLES[style]
    D = by1 - by0
    rows = ["S"]
    if D > st["d"][1] * 2 + 70:
        rows = ["N", "S"]
    for row in rows:
        x = bx0 + rr.uniform(2, 10)
        while x < bx1 - st["w"][0] * 0.8:
            w = min(rr.uniform(*st["w"]), bx1 - x - 3)
            if w < st["w"][0] * 0.75:
                break
            d = rr.uniform(*st["d"])
            h = rr.uniform(*st["h"])
            kind = rr.choice(st["kinds"])
            placed = False
            for _ in range(5):
                fy = (by1 - d - rr.uniform(1, 5)) if row == "S" else (by0 + h * 0.55)
                if can_place(x, fy, w, d, h):
                    placed = True
                    break
                h *= 0.8
                if h < st["h"][0] * 0.55:
                    break
            if placed:
                body = rr.choice(st["bodies"])
                roof = rr.choice(st["roofs"])
                make_building(x, fy, w, d, h, body, roof, kind, rr.random())
                if style == "south" and row == "S":
                    gd = rr.uniform(34, 60)
                    gr = (x + 1, fy - h - gd - 4, x + w - 1, fy - h - 6)
                    if not busy(R_build, *gr) and not busy(R_hard, *gr) and not busy(R_road, *gr):
                        GROUND_OPS.append(("garden", gr, rr.random()))
                        if rr.random() < 0.33 and w > 40:
                            laundry(gr[0] + 5, gr[2] - 5, gr[1] + gd * 0.55, rr.random())
                        mark(R_build, *gr)
                x += w + rr.uniform(*st["gap"])
            else:
                x += 14


def fill_block_dense(rect, rr):
    """Midtown: pack the block row by row (south first) with towers and mid-rises."""
    bx0, by0, bx1, by1 = rect
    st = STYLES["mid"]
    foot = []
    yb = by1 - 2
    while yb > by0 + 40:
        x = bx0 + rr.uniform(0, 8)
        while x < bx1 - 50:
            kind = rr.choice(st["kinds"])
            w = min(rr.uniform(*st["w"]), bx1 - x - 2)
            if kind == "tower":
                w = min(w, rr.uniform(60, 96))
            if w < 46:
                break
            d = w * 0.55 if kind == "tower" else rr.uniform(*st["d"])
            h = rr.uniform(*st["h"]) * (1.15 if kind == "tower" else 1)
            fy = yb - d
            ok = False
            for _ in range(6):
                if fy - h * 0.25 < by0 - 30:
                    pass
                if can_place(x, fy, w, d, h):
                    ok = True
                    break
                h *= 0.8
                if h < 60:
                    break
            if ok:
                body, roof = rr.choice(st["bodies"]), rr.choice(st["roofs"])
                if kind == "tower":
                    make_tower(x, fy, w, d, h, body, roof, rr.random())
                else:
                    make_building(x, fy, w, d, h, body, roof, "flat" if kind == "flat" else "hip", rr.random())
                foot.append((x, fy, x + w, fy + d))
                x += w + rr.uniform(*st["gap"])
            else:
                x += 16
        yb -= 36
    for f in foot:
        GROUND_OPS.append(("pave", (max(bx0, f[0] - 16), max(by0, f[1] - 14), min(bx1, f[2] + 16), min(by1, f[3] + 14))))


def laundry(x0, x1, y, seed):
    rr = random.Random(seed)
    cols = [PINK, SKY, BUTTER, MINT, LILAC, PEACH, (255, 255, 255)]

    def fn(p):
        for px in (x0, x1):
            p.line([(px, y), (px, y - 24)], fill=(150, 120, 110), w=2.4)
        p.line([(x0, y - 22), ((x0 + x1) / 2, y - 18), (x1, y - 22)], fill=(120, 110, 120), w=1.3)
        n = max(2, int((x1 - x0) // 10))
        for i in range(n):
            cx = x0 + (x1 - x0) * (i + 0.6) / (n + 0.2)
            sag = 4 * math.sin(math.pi * (cx - x0) / max(1, x1 - x0))
            c = rr.choice(cols)
            if rr.random() < 0.5:
                p.rect(cx - 3.5, y - 22 + sag, cx + 3.5, y - 13 + sag, fill=c, w=1.3, r=1.5)
            else:
                p.poly([(cx - 4, y - 22 + sag), (cx + 4, y - 22 + sag), (cx, y - 14 + sag)], fill=c, w=1.3)

    add_sprite(y, fn)


# ================================================================= TREES & FACES
def kawaii_face(p, cx, cy, s, blush=True):
    e = max(1.6, s * 0.075)
    p.ell(cx - s * 0.27, cy, e, e * 1.15, fill=OL, ol=None)
    p.ell(cx + s * 0.27, cy, e, e * 1.15, fill=OL, ol=None)
    p.dot(cx - s * 0.27 - e * 0.3, cy - e * 0.4, e * 0.35, (255, 255, 255))
    p.dot(cx + s * 0.27 - e * 0.3, cy - e * 0.4, e * 0.35, (255, 255, 255))
    p.arc(cx, cy + s * 0.1, s * 0.12, s * 0.1, 15, 165, fill=OL, w=max(1.3, s * 0.045))
    if blush:
        p.ell(cx - s * 0.46, cy + s * 0.17, s * 0.11, s * 0.065, fill=BLUSH, ol=None)
        p.ell(cx + s * 0.46, cy + s * 0.17, s * 0.11, s * 0.065, fill=BLUSH, ol=None)


def tree_round(x, y, r, rr, col=None, face=False):
    col = col or rr.choice(TREE_GREENS)
    shadow_ell(x + r * 0.7, y + 1, r * 1.15, r * 0.45)
    if rr.random() < 0.5:
        lumps = [(0, -1.45, 1.0)]
    else:
        lumps = [(-0.42, -1.25, 0.72), (0.42, -1.25, 0.72), (0, -1.72, 0.76)]

    def fn(p):
        p.rect(x - r * 0.17, y - r * 0.95, x + r * 0.17, y + 1, fill=TRUNK, w=2.2, r=r * 0.1)
        for dx, dy, s in lumps:
            p.ell(x + dx * r, y + dy * r, s * r + OLW * 0.85, s * r * 0.95 + OLW * 0.85, fill=OL, ol=None)
        for dx, dy, s in lumps:
            p.ell(x + dx * r, y + dy * r, s * r, s * r * 0.95, fill=shade(col, 0.85), ol=None)
        for dx, dy, s in lumps:
            p.ell(x + dx * r - 0.1 * s * r, y + dy * r - 0.12 * s * r, s * r * 0.86, s * r * 0.8, fill=col, ol=None)
        for dx, dy, s in lumps:
            p.ell(x + dx * r - 0.36 * s * r, y + dy * r - 0.36 * s * r, s * r * 0.26, s * r * 0.2,
                  fill=lighten(col, 0.4), ol=None)
        if face:
            kawaii_face(p, x, y - 1.38 * r, r * 0.95)

    add_sprite(y, fn)
    mark(R_tree, x - r * 0.8, y - r * 0.9, x + r * 0.8, y + 2)


def tree_pine(x, y, r, rr):
    col = rr.choice([(112, 178, 148), (100, 168, 142), (126, 188, 152), (118, 184, 160)])
    shadow_ell(x + r * 0.8, y + 1, r * 1.1, r * 0.4)

    def fn(p):
        p.rect(x - r * 0.15, y - r * 0.7, x + r * 0.15, y + 1, fill=TRUNK, w=2.2, r=1)
        for i in range(3):
            ty = y - r * 0.55 - i * r * 0.7
            hw = r * (1.0 - i * 0.24)
            apex = ty - r * 1.05
            p.poly([(x - hw, ty), (x + hw, ty), (x, apex)], fill=col, ol=None)
            p.poly([(x, apex), (x + hw, ty), (x + hw * 0.1, ty)], fill=shade(col, 0.84), ol=None)
            p.poly([(x - hw, ty), (x + hw, ty), (x, apex)], fill=None, w=OLW * 0.85)
        p.dot(x - r * 0.25, y - r * 2.2, r * 0.12, lighten(col, 0.45))

    add_sprite(y, fn)
    mark(R_tree, x - r * 0.8, y - r * 0.9, x + r * 0.8, y + 2)


def tree_ok(x, y, r):
    if busy(R_road, x - r * 0.4, y - 4, x + r * 0.4, y + 3):
        return False
    if busy(R_hard, x - r * 0.9, y - 2.3 * r, x + r * 0.9, y + 4):
        return False
    if busy(R_build, x - r * 0.9, y - 2.3 * r, x + r * 0.9, y + 3):
        return False
    if busy(R_tree, x - r * 0.75, y - r * 0.5, x + r * 0.75, y + 2):
        return False
    return True


def in_rect(x, y, r):
    return r[0] <= x <= r[2] and r[1] <= y <= r[3]


def hill_zone(x, y):
    for cx, cy, rx, ry, _ in HILLS:
        if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 < 0.95:
            return True
    return False


def scatter_trees(rr):
    step = 30
    faces = 0
    for gy in range(0, H, step):
        for gx in range(0, W, step):
            x, y = gx + rr.uniform(0, step), gy + rr.uniform(0, step)
            if in_rect(x, y, TM):
                continue
            hz = hill_zone(x, y)
            dist = district(x, y)
            park = in_rect(x, y, SPECIAL["nparkk"]) or in_rect(x, y, SPECIAL["pond"]) or \
                in_rect(x, y, SPECIAL["campus"])
            riverside = (1180 < x < 2900 and 2000 < y < 2300) or (1180 < x < 1270 and 900 < y < 2050)
            if park:
                dens = 0.8
            elif hz:
                dens = 0.32
            elif riverside:
                dens = 0.6
            else:
                dens = {"north": 0.4, "harbor": 0.3, "south": 0.3, "mid": 0.35, "fair": 0.0}[dist]
            if rr.random() > dens:
                continue
            big = park or hz
            r = rr.uniform(14, 22) if big else rr.uniform(11, 17)
            if not tree_ok(x, y, r):
                continue
            pine = (hz or in_rect(x, y, SPECIAL["nparkk"]) or dist == "north") and rr.random() < 0.45
            if pine:
                tree_pine(x, y, r, rr)
            else:
                face = big and r > 18 and faces < 14 and rr.random() < 0.06
                faces += face
                tree_round(x, y, r * (1.25 if face else 1), rr, face=face)


def avenue_trees(rr):
    cr = crossings()
    for x0, y0, x1, y1, k in STREETS + [(1740, 280, 2380, 280, "r"), (1740, 900, 2380, 900, "r"),
                                         (1740, 280, 1740, 900, "r"), (2380, 280, 2380, 900, "r")]:
        if k == "s":
            continue
        off = 37 + 4 if k == "a" else 25 + 4
        horiz = y0 == y1
        L = abs(x1 - x0) + abs(y1 - y0)
        n = int(L // 64)
        for i in range(n + 1):
            t = i / max(1, n)
            px, py = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
            for side in (-1, 1):
                if k == "r" and side == -1 and False:
                    continue
                tx = px + (0 if horiz else side * off)
                ty = py + (side * off if horiz else 0)
                if any(abs(tx - cx) < 56 and abs(ty - cy) < 56 for cx, cy in cr):
                    continue
                if in_rect(tx, ty, (TM[0] - 30, TM[1] - 30, TM[2] + 30, TM[3] + 30)):
                    continue
                if at(R_asph, tx, ty) or busy(R_hard, tx - 8, ty - 30, tx + 8, ty + 2) or at(R_water, tx, ty):
                    continue
                if k == "r" and in_rect(tx, ty, FAIR):
                    continue
                if busy(R_tree, tx - 6, ty - 6, tx + 6, ty + 2):
                    continue
                tree_round(tx, ty, rr.uniform(11, 14), rr)


# ================================================================= SPECIAL PLACES
def ground_ops(p, rr):
    paves = [op[1] for op in GROUND_OPS if op[0] == "pave"]
    for x0, y0, x1, y1 in paves:
        p.rect(x0 - 2.5, y0 - 2.5, x1 + 2.5, y1 + 2.5, fill=(170, 160, 186), ol=None, r=12)
    for x0, y0, x1, y1 in paves:
        p.rect(x0, y0, x1, y1, fill=(234, 230, 240), ol=None, r=10)
    for x0, y0, x1, y1 in paves:
        for gx in range(int(math.ceil(x0 / 24)) * 24, int(x1), 24):
            p.line([(gx, y0 + 3), (gx, y1 - 3)], fill=(224, 220, 234), w=1.4, curve=False)
        for gy in range(int(math.ceil(y0 / 24)) * 24, int(y1), 24):
            p.line([(x0 + 3, gy), (x1 - 3, gy)], fill=(224, 220, 234), w=1.4, curve=False)
    for op in GROUND_OPS:
        if op[0] == "pave":
            continue
        if op[0] == "garden":
            x0, y0, x1, y1 = op[1]
            g = random.Random(op[2])
            p.rect(x0, y0, x1, y1, fill=g.choice([(176, 222, 160), (190, 228, 166), (168, 214, 170)]),
                   ol=(255, 252, 240), w=2.2, r=5)
            # veggie rows / flowers
            if g.random() < 0.5:
                for yy in np.arange(y0 + 7, y1 - 4, 8):
                    p.line([(x0 + 5, yy), (x1 - 5, yy)], fill=(186, 150, 120), w=2.4)
                    for xx in np.arange(x0 + 8, x1 - 6, 7):
                        p.dot(xx, yy - 1.5, 2.0, (120, 186, 120))
            else:
                for _ in range(int((x1 - x0) * (y1 - y0) / 90)):
                    p.dot(g.uniform(x0 + 4, x1 - 4), g.uniform(y0 + 4, y1 - 4), g.uniform(1.6, 2.6),
                          g.choice([(255, 196, 212), (255, 236, 150), (255, 255, 255), (214, 190, 246)]))


def draw_campus(p, rr):
    x0, y0, x1, y1 = 380, 760, 820, 1040
    p.rect(x0, y0, x1, y1, fill=(194, 234, 176), ol=(150, 196, 140), w=2.5, r=24)
    # stripes of mown lawn
    for i, xx in enumerate(range(x0 + 20, x1 - 10, 40)):
        if i % 2 == 0:
            p.rect(xx, y0 + 6, xx + 20, y1 - 6, fill=(202, 238, 184), ol=None)
    p.line([(x0 + 14, y0 + 14), (x1 - 14, y1 - 14)], fill=(244, 232, 206), w=12)
    p.line([(x1 - 14, y0 + 14), (x0 + 14, y1 - 14)], fill=(244, 232, 206), w=12)
    p.line([((x0 + x1) / 2, y0 + 6), ((x0 + x1) / 2, y1 + 50)], fill=(244, 232, 206), w=12)
    p.ell((x0 + x1) / 2, (y0 + y1) / 2, 46, 30, fill=(244, 232, 206), w=2.5)
    # fountain
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    p.ell(cx, cy, 28, 17, fill=(214, 206, 230), w=2.5)
    p.ell(cx, cy - 1, 21, 12, fill=WATER, ol=None)
    mark(R_hard, x0 + 30, y0 + 20, x1 - 30, y1 - 20)
    return (cx, cy)


def fountain_sprite(cx, cy):
    def fn(p):
        p.rect(cx - 4, cy - 22, cx + 4, cy, fill=(226, 220, 240), w=2)
        p.ell(cx, cy - 22, 12, 6, fill=(226, 220, 240), w=2)
        for a in (-1, 0, 1):
            p.arc(cx + a * 8, cy - 26, 8, 10, 180 + 40 * a, 300 + 40 * a, fill=(210, 240, 255), w=2.5)
        p.dot(cx, cy - 36, 3, (220, 244, 255))
    add_sprite(cy, fn)


def campus_buildings(rr):
    slate = [(118, 142, 188), (106, 130, 174), (134, 160, 204)]
    brick = [(246, 226, 214), (240, 232, 224), (236, 238, 246)]
    make_building(390, 690, 420, 50, 70, brick[0], slate[1], "gable", 11, door=True)
    make_building(250, 720, 104, 120, 62, brick[1], slate[0], "gable", 12)
    make_building(250, 930, 104, 110, 58, brick[2], slate[2], "gable", 15)
    make_building(410, 1100, 170, 58, 60, brick[2], slate[2], "gable", 13)
    make_building(620, 1100, 170, 58, 60, brick[0], slate[0], "gable", 14)
    clock_tower(850, 860, rr)


def clock_tower(x, y, rr):
    w, d, h = 46, 42, 160
    building_shadow(x, y, w, d, h)

    def fn(p):
        top = y + d - h
        body = (244, 240, 234)
        p.rect(x, top, x + w, y + d, fill=body, r=4)
        p.rect(x + w - 7, top + 3, x + w - 2, y + d - 2, fill=shade(body, 0.85), ol=None)
        for k in range(3):
            p.rect(x + 15, top + 60 + k * 30, x + 27, top + 74 + k * 30, fill=WIN, w=1.5, r=3)
        cx, cy = x + w / 2, top + 26
        p.ell(cx, cy, 15, 15, fill=(255, 252, 240), w=2.6)
        p.line([(cx, cy), (cx, cy - 10)], w=2.2)
        p.line([(cx, cy), (cx + 7, cy + 2)], w=2.2)
        p.poly([(x - 6, top + 2), (x + w + 6, top + 2), (x + w / 2, top - 56)], fill=(106, 130, 174))
        p.poly([(x + w / 2, top - 56), (x + w + 6, top + 2), (x + w / 2 + 4, top + 2)], fill=(92, 114, 160), ol=None)
        p.poly([(x - 6, top + 2), (x + w + 6, top + 2), (x + w / 2, top - 56)], fill=None, w=OLW)
        p.line([(x + w / 2, top - 56), (x + w / 2, top - 74)], w=2.5)
        p.poly([(x + w / 2, top - 74), (x + w / 2 + 16, top - 69), (x + w / 2, top - 64)], fill=PINK, w=1.8)

    add_sprite(y + d, fn)
    mark(R_build, x - 6, y - h - 70, x + w + 6, y + d + 3)


def draw_clinic(rr):
    x, y, w, d, h = 1130, 770, 270, 110, 78
    building_shadow(x, y, w, d, h)

    def fn(p):
        top = y + d - h
        body = (252, 252, 252)
        p.rect(x, top, x + w, y + d, fill=body, ol=None, r=5)
        p.rect(x + w - 14, top, x + w, y + d, fill=(226, 232, 238), ol=None)
        p.rect(x, top + 12, x + w, top + 22, fill=MINT, ol=None)
        rr2 = random.Random(5)
        windows(p, x, top + 22, w, h - 22, 14, y + d, rr2, door=False, color=WIN_B)
        # entrance with canopy
        cx = x + w / 2
        p.rect(cx - 22, y + d - 30, cx + 22, y + d + 1, fill=(196, 232, 240), w=2.2, r=4)
        p.line([(cx, y + d - 30), (cx, y + d)], w=1.6)
        p.rect(cx - 34, y + d - 40, cx + 34, y + d - 28, fill=MINT, w=2.4, r=5)
        p.rect(x, top, x + w, y + d, fill=None, r=5)
        p.rect(x - 3, y - h, x + w + 3, top + 3, fill=(238, 242, 246), r=8)
        p.rect(x + 6, y - h + 6, x + w - 6, top - 3, fill=(246, 248, 250), ol=None, r=6)
        # red cross on roof
        rcx, rcy = x + w / 2, y - h + d / 2
        p.rect(rcx - 34, rcy - 11, rcx + 34, rcy + 11, fill=RED, w=2.6, r=5)
        p.rect(rcx - 11, rcy - 34 * 0.8, rcx + 11, rcy + 34 * 0.8, fill=RED, w=2.6, r=5)
        p.rect(rcx - 32, rcy - 9, rcx + 32, rcy + 9, fill=RED, ol=None, r=4)
        p.rect(rcx - 7, rcy - 22, rcx - 1, rcy - 12, fill=(250, 150, 156), ol=None, r=2)
        # little helipad ring
        p.ell(x + 40, y - h + d / 2, 18, 12, fill=None, ol=(200, 206, 216), w=2.5)

    add_sprite(y + d, fn)
    mark(R_build, x - 4, y - h, x + w + 4, y + d + 4)
    # ambulance
    car(x + w + 30, y + d + 12, (255, 255, 255), horiz=True, stripe=RED)


def draw_pond(p, rr):
    x0, y0, x1, y1 = SPECIAL["pond"]
    p.rect(x0, y0, x1, y1, fill=(190, 232, 176), ol=None, r=26)
    cx, cy = (x0 + x1) / 2 + 10, (y0 + y1) / 2 + 6
    # path loop
    p.ell(cx, cy, 150, 104, fill=None, ol=(244, 232, 206), w=11)
    p.ell(cx, cy, 116, 70, fill=(222, 214, 190), w=OLW)
    p.ell(cx, cy, 108, 63, fill=WATER_EDGE, ol=None)
    p.ell(cx, cy, 104, 60, fill=WATER, ol=None)
    p.ell(cx - 24, cy - 18, 54, 22, fill=WATER_LIGHT, ol=None)
    for lx, ly in ((cx - 70, cy + 22), (cx + 60, cy - 28), (cx + 40, cy + 34)):
        p.pie(lx, ly, 11, 7, 30, 330, fill=(150, 206, 140), w=1.8)
    p.dot(cx + 60, cy - 30, 3, (255, 200, 220))
    mark(R_hard, cx - 120, cy - 74, cx + 120, cy + 74)
    for dx, dy, c in ((-30, 10, (255, 255, 255)), (-8, 20, (255, 238, 150)), (10, 16, (255, 238, 150)),
                      (52, 4, (255, 255, 255))):
        duck(cx + dx, cy + dy, c)
    # benches
    for bx, by in ((cx - 140, cy - 60), (cx + 120, cy + 70)):
        bench(bx, by)


def duck(x, y, c):
    def fn(p):
        p.arc(x - 6, y + 4, 10, 3, 200, 340, fill=(220, 244, 255), w=1.6)
        p.ell(x, y, 8, 5.5, fill=c, w=1.8)
        p.ell(x + 6, y - 5, 4.2, 4.2, fill=c, w=1.8)
        p.poly([(x + 9.5, y - 5.5), (x + 14, y - 4), (x + 9.5, y - 3)], fill=(255, 170, 80), w=1.2)
        p.dot(x + 7, y - 6, 1.1, OL)
    add_sprite(y + 5, fn)


def bench(x, y):
    shadow_ell(x + 6, y + 3, 14, 4)

    def fn(p):
        p.rect(x - 12, y - 10, x + 12, y - 4, fill=WOOD, w=1.8, r=2)
        p.rect(x - 12, y - 4, x + 12, y, fill=WOOD_DK, w=1.8, r=2)
    add_sprite(y, fn)


def draw_playground(p, rr):
    x0, y0, x1, y1 = SPECIAL["play"]
    p.rect(x0, y0, x1, y1, fill=(196, 234, 178), ol=None, r=20)
    # rubber play pad
    p.rect(x0 + 14, y0 + 16, x0 + 128, y0 + 120, fill=(255, 210, 196), ol=(226, 170, 160), w=2.5, r=16)
    # sandbox
    p.rect(x0 + 150, y0 + 24, x1 - 16, y0 + 104, fill=SAND, ol=WOOD_DK, w=4, r=10)
    for _ in range(40):
        p.dot(rr.uniform(x0 + 160, x1 - 26), rr.uniform(y0 + 34, y0 + 96), 1.6, SAND_DK)
    # little court
    cx0, cy0, cx1, cy1 = x0 + 20, y0 + 140, x1 - 20, y1 - 18
    p.rect(cx0, cy0, cx1, cy1, fill=(170, 206, 232), ol=(255, 255, 255), w=3, r=6)
    p.line([((cx0 + cx1) / 2, cy0 + 3), ((cx0 + cx1) / 2, cy1 - 3)], fill=(255, 255, 255), w=2.5)
    p.ell((cx0 + cx1) / 2, (cy0 + cy1) / 2, 18, 12, fill=None, ol=(255, 255, 255), w=2.5)
    mark(R_hard, x0 + 10, y0 + 10, x1 - 10, y1 - 10)
    # slide
    sx, sy = x0 + 50, y0 + 96
    shadow_ell(sx + 30, sy + 4, 34, 8)

    def slide(q):
        q.rect(sx - 16, sy - 50, sx + 4, sy, fill=SKY, r=3)
        for k in range(4):
            q.line([(sx - 14, sy - 10 - k * 11), (sx + 2, sy - 10 - k * 11)], fill=(255, 255, 255), w=2)
        q.poly([(sx + 4, sy - 50), (sx + 14, sy - 50), (sx + 62, sy - 4), (sx + 50, sy)], fill=PINK)
        q.rect(sx - 20, sy - 60, sx + 8, sy - 48, fill=BUTTER, r=4)
    add_sprite(sy, slide)
    # swings
    wx, wy = x0 + 104, y0 + 70

    def swings(q):
        q.line([(wx - 30, wy), (wx - 22, wy - 44), (wx + 22, wy - 44), (wx + 30, wy)], fill=(250, 150, 150), w=4)
        for s in (-10, 10):
            q.line([(wx + s, wy - 44), (wx + s, wy - 12)], fill=OL, w=1.3)
            q.rect(wx + s - 6, wy - 13, wx + s + 6, wy - 9, fill=MINT, w=1.5, r=2)
    add_sprite(wy, swings)
    for _ in range(0):
        pass


def draw_north_park(p, rr):
    x0, y0, x1, y1 = SPECIAL["nparkk"]
    pts = [(1010, 560), (1150, 470), (1330, 520), (1480, 420), (1640, 470), (1700, 380)]
    p.line(catmull(pts, 12), fill=(150, 196, 140), w=16)
    p.line(catmull(pts, 12), fill=(244, 232, 206), w=11)
    # gazebo
    gx, gy = 1330, 430
    shadow_ell(gx + 20, gy + 4, 36, 12)

    def fn(p2):
        p2.ell(gx, gy, 34, 13, fill=(238, 226, 210), w=2.4)
        for dx in (-24, -8, 8, 24):
            p2.line([(gx + dx, gy - 2), (gx + dx, gy - 34)], fill=(255, 252, 244), w=4)
            p2.line([(gx + dx, gy - 2), (gx + dx, gy - 34)], fill=OL, w=1.2)
        p2.poly([(gx - 40, gy - 32), (gx + 40, gy - 32), (gx, gy - 66)], fill=PINK)
        p2.poly([(gx, gy - 66), (gx + 40, gy - 32), (gx + 4, gy - 32)], fill=shade(PINK, 0.86), ol=None)
        p2.poly([(gx - 40, gy - 32), (gx + 40, gy - 32), (gx, gy - 66)], fill=None)
        p2.dot(gx, gy - 69, 4, BUTTER)
    add_sprite(gy + 10, fn)
    mark(R_build, gx - 44, gy - 70, gx + 44, gy + 14)
    for bx, by in ((1180, 486), (1560, 452)):
        bench(bx, by)
        mark(R_build, bx - 14, by - 14, bx + 14, by + 4)


def car(x, y, col, horiz=True, stripe=None):
    shadow_ell(x + 6, y + 3, 15 if horiz else 10, 5)

    def fn(p):
        if horiz:
            p.rect(x - 14, y - 13, x + 14, y, fill=col, w=2.2, r=5)
            p.rect(x - 8, y - 20, x + 8, y - 9, fill=lighten(col, 0.2), w=2.0, r=4)
            p.rect(x - 6, y - 18, x + 6, y - 12, fill=WIN_B, ol=None, r=2)
            if stripe:
                p.rect(x - 13, y - 8, x + 13, y - 5, fill=stripe, ol=None)
            p.dot(x - 8, y, 3.2, OL)
            p.dot(x + 8, y, 3.2, OL)
            p.dot(x + 12, y - 9, 1.8, BUTTER)
        else:
            p.rect(x - 9, y - 26, x + 9, y, fill=col, w=2.2, r=5)
            p.rect(x - 7, y - 20, x + 7, y - 8, fill=lighten(col, 0.2), w=1.8, r=3)
            p.rect(x - 5, y - 10, x + 5, y - 7, fill=WIN_B, ol=None, r=1)
            p.dot(x - 5, y - 1, 1.6, BUTTER)
            p.dot(x + 5, y - 1, 1.6, BUTTER)
    add_sprite(y, fn)


def cars(rr):
    cols = [PINK, SKY, BUTTER, MINT, LILAC, PEACH, (255, 255, 255), (250, 150, 150)]
    cr = crossings()
    n = 0
    tries = 0
    while n < 70 and tries < 3000:
        tries += 1
        x0, y0, x1, y1, k = rr.choice(STREETS)
        t = rr.uniform(0.05, 0.95)
        px, py = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        horiz = y0 == y1
        lane = rr.choice((-1, 1)) * (11 if k == "a" else 7)
        if horiz:
            py += lane + 6
        else:
            px += lane
            py += 12
        if any(abs(px - cx) < 50 and abs(py - cy) < 50 for cx, cy in cr):
            continue
        if not (0 < px < W and 0 < py < H) or busy(R_hard, px - 16, py - 20, px + 16, py + 2) or \
                busy(R_tree, px - 18, py - 8, px + 18, py + 2) or busy(R_build, px - 16, py - 6, px + 16, py + 2):
            continue
        car(px, py, rr.choice(cols), horiz=horiz)
        mark(R_tree, px - 20, py - 14, px + 20, py + 4)
        n += 1


# ================================================================= MIDTOWN LANDMARKS
def draw_plaza(p, rr):
    x0, y0, x1, y1 = SPECIAL["plaza"]
    p.rect(x0, y0, x1, y1 + 20, fill=(240, 232, 222), ol=(176, 160, 170), w=2.5, r=14)
    cx, cy = (x0 + x1) / 2, 2770
    for i, rad in enumerate(range(170, 20, -30)):
        p.ell(cx, cy, rad * 1.1, rad * 0.62, fill=(236, 222, 228) if i % 2 == 0 else (244, 236, 232), ol=None)
    for gx in range(int(x0) + 30, int(x1), 30):
        p.line([(gx, 2620), (gx, y1 + 18)], fill=(230, 220, 214), w=1.2, curve=False)
    p.ell(cx, cy, 52, 32, fill=(214, 206, 232), w=OLW)
    p.ell(cx, cy - 2, 42, 24, fill=WATER, ol=None)
    p.ell(cx - 8, cy - 8, 18, 8, fill=WATER_LIGHT, ol=None)
    fountain_sprite(cx, cy + 2)
    mark(R_hard, x0, y0, x1, y1 + 20)
    for px_, py_ in ((x0 + 40, 2660), (x1 - 40, 2660), (x0 + 40, 2900), (x1 - 40, 2900)):
        planter_tree(px_, py_, rr)
    for bx, by in ((cx - 110, 2840), (cx + 110, 2840)):
        bench(bx, by)


def planter_tree(x, y, rr):
    def fn(p):
        p.rect(x - 15, y - 10, x + 15, y + 2, fill=(226, 200, 214), w=2, r=4)
    add_sprite(y + 0.5, fn)
    tree_round(x, y - 8, 14, rr)


def city_hall(rr):
    x, y, w, d, h = 3150, 2470, 250, 96, 96
    building_shadow(x, y, w, d, h + 60)

    def fn(p):
        top = y + d - h
        body = (250, 244, 236)
        p.rect(x, top, x + w, y + d, fill=body, ol=None, r=4)
        p.rect(x + w - 14, top, x + w, y + d, fill=shade(body, 0.85), ol=None)
        n = 8
        for i in range(n):
            cx = x + 14 + (w - 28) * (i + 0.5) / n
            p.rect(cx - 6, top + 22, cx + 6, y + d - 10, fill=(255, 254, 250), w=1.8, r=2)
        p.rect(x + w / 2 - 14, y + d - 34, x + w / 2 + 14, y + d - 8, fill=(170, 150, 200), w=2, r=8)
        for k in range(3):
            p.rect(x - 4 - k * 4, y + d - 10 + k * 4, x + w + 4 + k * 4, y + d - 6 + k * 4,
                   fill=(236, 228, 222), w=1.6, r=2)
        p.rect(x, top, x + w, y + d, fill=None, r=4)
        p.rect(x - 4, y - h, x + w + 4, top + 4, fill=(196, 182, 222), r=7)
        p.poly([(x + 20, top + 4), (x + w - 20, top + 4), (x + w / 2, top - 30)], fill=(232, 222, 240))
        # drum + dome
        dcx, dcy = x + w / 2, y - h + d * 0.55
        p.rect(dcx - 50, dcy - 50, dcx + 50, dcy + 6, fill=(250, 246, 240), r=4)
        for i in range(7):
            cx = dcx - 42 + i * 14
            p.rect(cx - 3, dcy - 42, cx + 3, dcy - 4, fill=(228, 220, 240), ol=None, r=2)
        p.pie(dcx, dcy - 50, 56, 66, 180, 360, fill=(156, 212, 206))
        p.chord(dcx - 16, dcy - 76, 22, 26, 200, 300, fill=(198, 236, 228), ol=None)
        p.arc(dcx, dcy - 50, 30, 64, 180, 360, fill=shade((156, 212, 206), 0.85), w=2)
        p.line([(dcx - 56, dcy - 50), (dcx + 56, dcy - 50)], w=OLW)
        p.rect(dcx - 7, dcy - 132, dcx + 7, dcy - 112, fill=(250, 246, 240), w=2.2, r=2)
        p.line([(dcx, dcy - 132), (dcx, dcy - 160)], w=2.4)
        p.poly([(dcx, dcy - 160), (dcx + 22, dcy - 153), (dcx, dcy - 146)], fill=PINK, w=1.8)
        kawaii_face(p, dcx, dcy - 82, 40)

    add_sprite(y + d, fn)
    mark(R_build, x - 10, y - h - 170, x + w + 10, y + d + 10)


def exchange(rr):
    x, y, w, d, h = 3555, 2520, 240, 110, 104
    building_shadow(x, y, w, d, h)

    def fn(p):
        top = y + d - h
        body = (244, 236, 226)
        p.rect(x, top, x + w, y + d, fill=shade(body, 0.92), ol=None, r=3)
        n = 7
        for i in range(n):
            cx = x + 16 + (w - 32) * (i + 0.5) / n
            p.rect(cx - 8, top + 26, cx + 8, y + d - 12, fill=(255, 252, 246), w=2, r=2)
            p.rect(cx - 11, top + 22, cx + 11, top + 28, fill=(250, 246, 238), w=1.6, r=1)
            p.line([(cx + 3, top + 30), (cx + 3, y + d - 14)], fill=(232, 224, 214), w=2)
        for k in range(3):
            p.rect(x - 4 - k * 5, y + d - 12 + k * 4, x + w + 4 + k * 5, y + d - 8 + k * 4,
                   fill=(238, 230, 222), w=1.6, r=2)
        p.rect(x, top, x + w, y + d, fill=None, r=3)
        p.rect(x - 3, y - h, x + w + 3, top + 4, fill=(176, 170, 196), r=6)
        p.rect(x + 8, y - h + 6, x + w - 8, top - 4, fill=(190, 184, 210), ol=None, r=4)
        p.poly([(x - 8, top + 22), (x + w + 8, top + 22), (x + w / 2, top - 26)], fill=(250, 246, 238))
        p.poly([(x + 18, top + 16), (x + w - 18, top + 16), (x + w / 2, top - 14)], fill=(236, 226, 214), w=1.6)
        p.ell(x + w / 2, top + 4, 9, 7, fill=BUTTER, w=1.8)

    add_sprite(y + d, fn)
    mark(R_build, x - 12, y - h - 30, x + w + 12, y + d + 12)


# ================================================================= HARBOR EXTRAS
def harbor_extras(p, canvas, coast, rr):
    ns = normals(coast)  # right-hand normal points to land
    # boardwalk
    bw = [(x + nx * 104, y + ny * 104) for (x, y), (nx, ny) in zip(coast, ns)]
    bw = [pt for pt in bw if -40 < pt[1] < 1880]
    p.line(bw, fill=OL, w=34 + 2 * OLW)
    p.line(bw, fill=WOOD, w=34)
    rs = resample(bw, 9)
    rn = normals(rs)
    for (x, y), (nx, ny) in zip(rs, rn):
        p.line([(x - nx * 15, y - ny * 15), (x + nx * 15, y + ny * 15)], fill=WOOD_DK, w=1.4, curve=False)
    for pt in rs:
        mark(R_hard, pt[0] - 20, pt[1] - 20, pt[0] + 20, pt[1] + 20)
    # sand speckle
    for _ in range(2500):
        i = rr.randrange(len(coast))
        (x, y), (nx, ny) = coast[i], ns[i]
        dd = rr.uniform(14, 84)
        sx_, sy_ = x + nx * dd + rr.uniform(-6, 6), y + ny * dd
        if not busy(R_water, sx_ - 8, sy_ - 8, sx_ + 8, sy_ + 8):
            p.dot(sx_, sy_, rr.uniform(1.2, 2.2), SAND_DK)
    # piers
    piers = []
    for frac in (0.22, 0.42, 0.60):
        i = int(len(coast) * frac)
        (x, y), (nx, ny) = coast[i], ns[i]
        sx, sy = x + nx * 90, y + ny * 90
        ex, ey = x - nx * 250, y - ny * 250
        tx, ty = -ny, nx
        hw = 15
        quad = [(sx + tx * hw, sy + ty * hw), (ex + tx * hw, ey + ty * hw), (ex - tx * hw, ey - ty * hw),
                (sx - tx * hw, sy - ty * hw)]
        for k in range(0, 13):
            t = k / 12
            px, py = sx + (ex - sx) * t, sy + (ey - sy) * t
            if at(R_sea, px, py):
                for s in (-1, 1):
                    p.dot(px + tx * (hw + 3) * s + 2, py + ty * (hw + 3) * s + 5, 3.4, WOOD_DK)
        p.poly(quad, fill=WOOD)
        for k in range(1, 40):
            t = k / 40
            px, py = sx + (ex - sx) * t, sy + (ey - sy) * t
            p.line([(px + tx * hw, py + ty * hw), (px - tx * hw, py - ty * hw)], fill=WOOD_DK, w=1.2, curve=False)
        p.poly(quad, fill=None)
        piers.append((ex, ey, nx, ny))
    # hut at end of middle pier
    ex, ey, nx, ny = piers[1]
    make_building(ex - 22, ey - 22, 44, 30, 34, (236, 248, 248), (255, 198, 118), "gable", 77)
    # ferry dock route (dashed)
    ex, ey, nx, ny = piers[2]
    route = [(ex - nx * 30, ey - ny * 30), (3980, 1180), (4160, 1120)]
    pts = resample(route, 14)
    for i in range(0, len(pts) - 1, 2):
        p.line([pts[i], pts[i + 1]], fill=(236, 248, 255), w=3, curve=False)
    # beach umbrellas & towels
    for frac in np.linspace(0.06, 0.74, 28):
        i = int(len(coast) * frac) + rr.randrange(-3, 4)
        (x, y), (nx, ny) = coast[i], ns[i]
        dd = rr.uniform(36, 66)
        ux, uy = x + nx * dd, y + ny * dd
        if busy(R_build, ux - 12, uy - 20, ux + 12, uy + 4) or busy(R_water, ux - 24, uy - 24, ux + 24, uy + 14):
            continue
        if rr.random() < 0.6:
            umbrella(ux, uy, rr.choice([PINK, SKY, BUTTER, MINT, (250, 150, 150)]))
        else:
            towel(ux, uy, rr.choice([PINK, SKY, BUTTER, LILAC]))
    return piers


def umbrella(x, y, col):
    shadow_ell(x + 12, y + 2, 16, 6)

    def fn(p):
        p.line([(x, y), (x, y - 26)], w=2.2)
        p.pie(x, y - 24, 19, 12, 180, 360, fill=col)
        for a in (-1, 1):
            p.pie(x + a * 9, y - 24, 7, 10, 180, 360, fill=CREAM, ol=None)
        p.arc(x, y - 24, 19, 12, 180, 360, w=2.2)
        p.line([(x - 19, y - 24), (x + 19, y - 24)], w=2)
        p.dot(x, y - 36, 2.4, col)
    add_sprite(y, fn)


def towel(x, y, col):
    def fn(p):
        p.rect(x - 9, y - 6, x + 9, y + 6, fill=col, w=1.6, r=2)
        p.line([(x - 9, y), (x + 9, y)], fill=CREAM, w=2, curve=False)
    add_sprite(y - 8, fn)


def sailboat(x, y, col, sail=CREAM, face=False):
    shadow_ell(x + 14, y + 4, 26, 7)

    def fn(p):
        p.arc(x - 30, y + 4, 26, 7, 160, 200, fill=(236, 248, 255), w=2.5)
        p.arc(x - 44, y + 4, 22, 6, 160, 200, fill=(236, 248, 255), w=2)
        p.poly([(x - 26, y - 10), (x + 26, y - 10), (x + 18, y + 2), (x - 18, y + 2)], fill=col)
        p.line([(x - 2, y - 10), (x - 2, y - 66)], w=2.4)
        p.poly([(x, y - 64), (x + 26, y - 16), (x, y - 16)], fill=sail)
        p.poly([(x - 4, y - 56), (x - 4, y - 16), (x - 24, y - 16)], fill=lighten(sail, 0.0) if sail != CREAM else PINK)
        p.poly([(x - 2, y - 66), (x + 12, y - 62), (x - 2, y - 58)], fill=RED, w=1.4)
        if face:
            kawaii_face(p, x, y - 5, 18, blush=True)
    add_sprite(y + 2, fn)


def buoy(x, y):
    def fn(p):
        p.arc(x, y + 4, 14, 4, 0, 180, fill=(236, 248, 255), w=2)
        p.chord(x, y, 9, 9, 180, 360, fill=RED, w=2)
        p.rect(x - 9, y - 2, x + 9, y + 3, fill=(255, 255, 255), w=1.8, r=2)
        p.line([(x, y - 9), (x, y - 18)], w=1.8)
        p.dot(x, y - 19, 2.6, BUTTER)
    add_sprite(y + 4, fn)


def ferry(x, y):
    shadow_ell(x + 20, y + 6, 78, 12)

    def fn(p):
        for k in range(4):
            p.arc(x - 90 - k * 22, y + 4 + k * 2, 30, 8, 150, 210, fill=(236, 248, 255), w=3)
        p.poly([(x - 72, y - 22), (x + 72, y - 22), (x + 58, y + 4), (x - 60, y + 4)], fill=(255, 255, 255))
        p.rect(x - 62, y - 12, x + 64, y - 6, fill=SKY, ol=None)
        p.rect(x - 44, y - 50, x + 40, y - 20, fill=(250, 250, 252), r=8)
        for i in range(6):
            p.rect(x - 38 + i * 13, y - 43, x - 30 + i * 13, y - 33, fill=WIN_B, w=1.4, r=3)
        p.rect(x + 12, y - 74, x + 30, y - 48, fill=BUTTER, r=4)
        p.rect(x + 12, y - 70, x + 30, y - 64, fill=RED, ol=None)
        p.rect(x + 12, y - 74, x + 30, y - 48, fill=None, r=4)
        p.ell(x + 26, y - 88, 9, 7, fill=(255, 255, 255), ol=(220, 220, 230), w=1.5)
        p.ell(x + 36, y - 100, 7, 5, fill=(255, 255, 255), ol=(220, 220, 230), w=1.5)
        kawaii_face(p, x - 8, y - 12, 26)
    add_sprite(y + 4, fn)


def lighthouse(x, y):
    shadow_ell(x + 60, y + 10, 60, 14)

    def fn(p):
        p.ell(x, y, 78, 34, fill=SAND, w=OLW)
        p.ell(x - 20, y - 4, 34, 14, fill=(250, 236, 196), ol=None)
        for rx_, ry_, rr_ in ((x - 50, y + 6, 14), (x + 46, y + 8, 12), (x + 58, y - 4, 9)):
            p.ell(rx_, ry_, rr_, rr_ * 0.7, fill=(200, 196, 214), w=2.2)
        p.poly([(x - 18, y), (x + 18, y), (x + 12, y - 110), (x - 12, y - 110)], fill=(255, 255, 255))
        for k in range(3):
            yy = y - 18 - k * 32
            t0 = (yy + 14 - y) / -110
            t1 = (yy - y) / -110
            w0 = 18 - 6 * t0
            w1 = 18 - 6 * t1
            p.poly([(x - w0, yy + 14 - 14), (x + w0, yy), (x + w1, yy - 14), (x - w1, yy - 14)], fill=RED, ol=None)
        p.poly([(x - 18, y), (x + 18, y), (x + 12, y - 110), (x - 12, y - 110)], fill=None)
        p.rect(x - 16, y - 136, x + 16, y - 108, fill=BUTTER, r=6)
        p.pie(x, y - 136, 18, 16, 180, 360, fill=RED)
        p.dot(x, y - 156, 3.5, RED)
        kawaii_face(p, x, y - 124, 24, blush=True)
    add_sprite(y + 20, fn)


# ================================================================= FAIRGROUND (base)
def draw_fairground(p, rr):
    x0, y0, x1, y1 = FAIR
    p.rect(x0, y0, x1, y1, fill=(250, 238, 212), ol=(214, 190, 150), w=3, r=60)
    # grass islands
    for gx, gy, rx, ry in ((1830, 690, 44, 28), (2130, 360, 40, 20)):
        p.ell(gx, gy, rx, ry, fill=(190, 230, 172), ol=(160, 206, 150), w=2)
    # checker dance floor
    for i in range(6):
        for j in range(4):
            c = PINK if (i + j) % 2 == 0 else CREAM
            p.rect(2110 + i * 18, 760 + j * 18, 2128 + i * 18, 778 + j * 18, fill=c, ol=None)
    p.rect(2110, 760, 2218, 832, fill=None, w=2.5, r=4)
    # sandy paths
    p.line([(2050, 880), (2050, 720), (1960, 640), (1890, 520), (1900, 400)], fill=(238, 220, 186), w=10)
    p.line([(2050, 720), (2200, 700)], fill=(238, 220, 186), w=10)
    mark(R_hard, x0 - 4, y0 - 4, x1 + 4, y1 + 4)


def ferris_wheel(cx, cy, R, base_y):
    shadow_poly([(cx - 70, base_y), (cx + 70, base_y), (cx + 70 + 180, base_y + 40), (cx - 70 + 180, base_y + 40)])
    shadow_ell(cx + 110, base_y + 30, R * 0.9, 26)
    cols = [PINK, SKY, BUTTER, MINT, LILAC, PEACH, (250, 150, 150), (190, 230, 250)]

    def fn(p):
        p.ell(cx, base_y, 82, 16, fill=(230, 214, 236), w=OLW)
        # back legs
        for s in (-1, 1):
            p.line([(cx + s * 62, base_y - 2), (cx, cy)], fill=OL, w=9)
            p.line([(cx + s * 62, base_y - 2), (cx, cy)], fill=(250, 246, 252), w=5)
        n = 10
        for i in range(n):
            a = 2 * math.pi * i / n
            p.line([(cx, cy), (cx + R * math.cos(a), cy + R * math.sin(a))], fill=(244, 196, 214), w=3)
        p.ell(cx, cy, R, R, fill=None, ol=OL, w=10)
        p.ell(cx, cy, R, R, fill=None, ol=(250, 180, 204), w=6)
        p.ell(cx, cy, R * 0.72, R * 0.72, fill=None, ol=(255, 226, 236), w=3)
        for i in range(n):
            a = 2 * math.pi * i / n + 0.15
            gx, gy = cx + R * math.cos(a), cy + R * math.sin(a)
            p.line([(gx, gy), (gx, gy + 8)], w=2)
            c = cols[i % len(cols)]
            p.rect(gx - 13, gy + 6, gx + 13, gy + 26, fill=c, w=2.4, r=7)
            p.rect(gx - 9, gy + 10, gx + 9, gy + 16, fill=WIN_B, ol=None, r=2)
        p.ell(cx, cy, 24, 24, fill=BUTTER, w=OLW)
        kawaii_face(p, cx, cy, 34)
        for i in range(n):
            a = 2 * math.pi * i / n
            p.dot(cx + R * math.cos(a), cy + R * math.sin(a), 3.2, (255, 250, 220))

    add_sprite(base_y + 12, fn)


def carousel(cx, base, r):
    shadow_ell(cx + 30, base + 6, r + 20, 18)
    cols = [PINK, SKY, BUTTER, MINT, LILAC]

    def fn(p):
        p.ell(cx, base, r, r * 0.36, fill=(244, 226, 236), w=OLW)
        p.ell(cx, base - 4, r * 0.9, r * 0.3, fill=(252, 240, 246), ol=None)
        for i in range(7):
            a = math.pi * (0.1 + 0.8 * i / 6)
            px, py = cx - r * 0.8 * math.cos(a), base - 4 + r * 0.24 * math.sin(a)
            p.line([(px, py), (px, base - 70)], fill=(250, 220, 120), w=3)
            p.ell(px, py - 22, 9, 6, fill=cols[i % 5], w=1.8)
            p.dot(px + 7, py - 27, 4, cols[i % 5])
        top = base - 72
        p.ell(cx, top, r + 6, 14, fill=(250, 240, 246), w=OLW)
        n = 10
        for i in range(n):
            a0 = -r - 6 + (2 * r + 12) * i / n
            a1 = -r - 6 + (2 * r + 12) * (i + 1) / n
            p.poly([(cx + a0, top), (cx + a1, top), (cx, top - 58)], fill=RED if i % 2 == 0 else CREAM, ol=None)
        p.poly([(cx - r - 6, top), (cx + r + 6, top), (cx, top - 58)], fill=None)
        for i in range(n):
            sx = cx - r - 6 + (2 * r + 12) * (i + 0.5) / n
            p.pie(sx, top, (r + 6) / n, 7, 0, 180, fill=RED if i % 2 == 0 else CREAM, w=1.6)
        p.line([(cx, top - 58), (cx, top - 78)], w=2.4)
        p.poly([(cx, top - 78), (cx + 18, top - 72), (cx, top - 66)], fill=SKY, w=1.6)

    add_sprite(base + r * 0.36, fn)


def tent(cx, base, r, col):
    shadow_ell(cx + r * 0.7, base + 4, r * 1.2, r * 0.36)

    def fn(p):
        h = r * 1.4
        p.rect(cx - r, base - h * 0.42, cx + r, base, fill=CREAM, r=4)
        n = max(4, int(r // 8))
        for i in range(n):
            if i % 2 == 0:
                p.rect(cx - r + 2 * r * i / n, base - h * 0.42 + 2, cx - r + 2 * r * (i + 1) / n, base - 2, fill=col, ol=None)
        p.rect(cx - 9, base - h * 0.34, cx + 9, base, fill=shade(col, 0.6), w=1.8, r=6)
        p.rect(cx - r, base - h * 0.42, cx + r, base, fill=None, r=4)
        top = base - h * 0.42
        m = n + 2
        for i in range(m):
            a0 = -r - 4 + (2 * r + 8) * i / m
            a1 = -r - 4 + (2 * r + 8) * (i + 1) / m
            p.poly([(cx + a0, top), (cx + a1, top), (cx, top - h * 0.7)], fill=col if i % 2 == 0 else CREAM, ol=None)
        p.poly([(cx - r - 4, top), (cx + r + 4, top), (cx, top - h * 0.7)], fill=None)
        for i in range(m):
            sx = cx - r - 4 + (2 * r + 8) * (i + 0.5) / m
            p.pie(sx, top, (r + 4) / m, 5, 0, 180, fill=col if i % 2 == 0 else CREAM, w=1.4)
        p.line([(cx, top - h * 0.7), (cx, top - h * 0.7 - 16)], w=2)
        p.poly([(cx, top - h * 0.7 - 16), (cx + 13, top - h * 0.7 - 12), (cx, top - h * 0.7 - 8)], fill=BUTTER, w=1.4)

    add_sprite(base, fn)


def bunting(pts, sag=14, flag=9, seed=0, pen_target=None):
    """Return a draw fn for a bunting string through pts."""
    rr = random.Random(seed)
    cols = [PINK, SKY, BUTTER, MINT, LILAC, PEACH, (250, 150, 150)]
    segs = []
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        n = max(3, int(L // (flag * 1.7)))
        line = []
        for i in range(n + 1):
            t = i / n
            line.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t + sag * math.sin(math.pi * t)))
        segs.append(line)
    off = rr.randrange(7)

    def fn(p):
        for line in segs:
            p.line(line, fill=(120, 100, 110), w=1.4)
            for i, (x, y) in enumerate(line[:-1]):
                nx_, ny_ = line[i + 1]
                mx = (x + nx_) / 2
                c = cols[(i + off) % len(cols)]
                p.poly([(x + 1, y), (nx_ - 1, ny_), (mx, (y + ny_) / 2 + flag)], fill=c, ol=OL, w=1.2)
    return fn


def fair_base(rr):
    ferris_wheel(2215, 535, 132, 712)
    carousel(1890, 600, 62)
    tent(1995, 840, 62, RED)
    tent(1838, 822, 34, SKY)
    tent(2300, 836, 34, (180, 150, 230))
    tent(1840, 410, 32, (120, 200, 170))
    tent(2015, 430, 38, (250, 150, 180))
    tent(2330, 400, 28, (255, 190, 90))
    # gate arch over the north avenue entrance
    gx, gy = 2050, 906

    def gate(p):
        for s in (-1, 1):
            p.rect(gx + s * 44 - 6, gy - 66, gx + s * 44 + 6, gy, fill=(255, 252, 244), w=2.4, r=3)
            p.dot(gx + s * 44, gy - 70, 7, BUTTER)
        p.arc(gx, gy - 64, 46, 34, 180, 360, fill=OL, w=12)
        p.arc(gx, gy - 64, 46, 34, 180, 360, fill=PINK, w=8)
        p.ell(gx, gy - 100, 16, 13, fill=(255, 238, 150), w=2.4)
        kawaii_face(p, gx, gy - 100, 22, blush=True)
    add_sprite(gy + 1, gate)
    # bunting across the fair
    add_sprite(880, bunting([(1790, 340), (2050, 320), (2330, 340)], sag=16, seed=1))
    add_sprite(881, bunting([(1785, 860), (1790, 340)], sag=10, seed=2))
    add_sprite(882, bunting([(1900, 520), (2215, 400)], sag=20, seed=3))
    add_sprite(883, bunting([(2006, 846 - 70), (2050, 845 - 70), (2094, 846 - 70)], sag=6, seed=4))
    # poles
    for px, py in ((1790, 340), (2050, 320), (2330, 340), (1785, 860)):
        def pole(p, px=px, py=py):
            p.line([(px, py + 40), (px, py)], fill=(255, 252, 244), w=4)
            p.line([(px, py + 40), (px, py)], fill=OL, w=1.2)
            p.dot(px, py, 4.5, RED)
        add_sprite(py + 40, pole)
    for cx_, cy_ in ((1950, 690), (2270, 780), (1800, 540), (2340, 600)):
        stall(cx_, cy_, rr.choice([PINK, SKY, MINT, BUTTER]))
    teacups(2020, 590)
    for bx, by in ((1900, 700), (2240, 860), (1930, 360)):
        bench(bx, by)


def teacups(cx, cy):
    shadow_ell(cx + 16, cy + 6, 50, 16)
    cols = [PINK, SKY, BUTTER, MINT, LILAC]

    def fn(p):
        p.ell(cx, cy, 46, 20, fill=(236, 226, 246))
        p.ell(cx, cy - 2, 38, 15, fill=(248, 240, 252), ol=None)
        for i, a in enumerate((200, 270, 340, 50, 130)):
            r = math.radians(a)
            x, y = cx + 26 * math.cos(r), cy - 4 + 9 * math.sin(r)
            p.chord(x, y - 4, 10, 10, 0, 180, fill=cols[i], w=2)
            p.ell(x, y - 4, 10, 4, fill=lighten(cols[i], 0.4), w=1.6)
            p.arc(x + 10, y - 1, 4, 4, 270, 90, w=1.6)
        p.line([(cx, cy - 4), (cx, cy - 30)], w=2.4)
        p.dot(cx, cy - 32, 5, PINK)
    add_sprite(cy + 20, fn)


def stall(x, y, col):
    shadow_ell(x + 18, y + 4, 26, 8)

    def fn(p):
        p.rect(x - 20, y - 22, x + 20, y, fill=CREAM, r=3)
        p.rect(x - 20, y - 12, x + 20, y - 8, fill=col, ol=None)
        p.rect(x - 20, y - 22, x + 20, y, fill=None, r=3)
        for s in (-1, 1):
            p.line([(x + s * 18, y - 22), (x + s * 18, y - 40)], w=2)
        for i in range(5):
            p.rect(x - 24 + i * 9.6, y - 48, x - 24 + (i + 1) * 9.6, y - 38, fill=col if i % 2 == 0 else CREAM, ol=None)
            p.pie(x - 24 + (i + 0.5) * 9.6, y - 38, 4.8, 4, 0, 180, fill=col if i % 2 == 0 else CREAM, ol=None)
        p.rect(x - 24, y - 48, x + 24, y - 38, fill=None, w=2, r=2)
    add_sprite(y, fn)


# ================================================================= CLOUDS
def cloud(p, cx, cy, s, face=True):
    lumps = [(-0.55, 0.05, 0.42), (-0.15, -0.22, 0.52), (0.3, -0.12, 0.46), (0.62, 0.08, 0.34), (0.05, 0.12, 0.5)]
    for dx, dy, r in lumps:
        p.ell(cx + dx * s, cy + dy * s, r * s + OLW, r * s * 0.82 + OLW, fill=OL, ol=None)
    p.rect(cx - 0.9 * s - OLW, cy - 0.05 * s, cx + 0.92 * s + OLW, cy + 0.36 * s + OLW, fill=OL, ol=None, r=0.2 * s)
    for dx, dy, r in lumps:
        p.ell(cx + dx * s, cy + dy * s, r * s, r * s * 0.82, fill=(238, 240, 252), ol=None)
    p.rect(cx - 0.9 * s, cy - 0.05 * s, cx + 0.92 * s, cy + 0.36 * s, fill=(238, 240, 252), ol=None, r=0.18 * s)
    for dx, dy, r in lumps:
        p.ell(cx + dx * s - 0.05 * s, cy + dy * s - 0.08 * s, r * s * 0.85, r * s * 0.62, fill=(255, 255, 255), ol=None)
    if face:
        kawaii_face(p, cx, cy + 0.08 * s, s * 0.5)


CLOUDS = [(560, 170, 120, True), (3720, 230, 110, True), (2560, 90, 70, False), (3420, 2905, 66, True),
          (140, 2690, 70, False)]


# ================================================================= FAIR OVERLAY (RGBA)
def fair_overlay(rr):
    ov = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    p = Pen(ov)
    ops = []
    # festive bunting around the ring road and down the north avenue
    rx0, ry0, rx1, ry1 = RING
    ring_pts = [(rx0 + 40, ry0 - 34), (rx1 - 40, ry0 - 34)]
    ops.append((ry0 - 34, bunting(ring_pts, sag=12, seed=11)))
    ops.append((ry1 + 30, bunting([(rx0 + 30, ry1 + 34), (2010, ry1 + 34)], sag=10, seed=12)))
    ops.append((ry1 + 31, bunting([(2090, ry1 + 34), (rx1 - 30, ry1 + 34)], sag=10, seed=13)))
    ops.append((620, bunting([(rx0 - 34, ry0 + 60), (rx0 - 34, ry1 - 60)], sag=10, seed=14)))
    ops.append((621, bunting([(rx1 + 34, ry0 + 60), (rx1 + 34, ry1 - 60)], sag=10, seed=15)))
    ops.append((560, bunting([(1800, 470), (1990, 560), (2130, 520), (2330, 600)], sag=14, seed=16)))
    ops.append((760, bunting([(1800, 740), (1960, 700), (2100, 740), (2330, 700)], sag=12, seed=17)))

    # food carts along the ring
    cart_spots = [(1790, 250), (1960, 248), (2190, 250), (2350, 252), (1700, 470), (1702, 700),
                  (2418, 480), (2418, 720), (1860, 928), (2240, 928)]
    for x, y in cart_spots:
        col = rr.choice([PINK, SKY, MINT, BUTTER, LILAC, PEACH])

        def cart_fn(p, x=x, y=y, col=col):
            p.ell(x + 10, y + 3, 26, 7, fill=(60, 40, 80, 60), ol=None)
            p.rect(x - 20, y - 22, x + 20, y - 2, fill=col, r=5)
            p.rect(x - 20, y - 14, x + 20, y - 10, fill=CREAM, ol=None)
            p.rect(x - 20, y - 22, x + 20, y - 2, fill=None, r=5)
            p.dot(x - 12, y, 5, OL)
            p.dot(x + 12, y, 5, OL)
            p.dot(x - 12, y, 2.4, (255, 250, 240))
            p.dot(x + 12, y, 2.4, (255, 250, 240))
            p.line([(x, y - 22), (x, y - 46)], w=2)
            for i in range(6):
                a0, a1 = 180 + i * 30, 180 + (i + 1) * 30
                p.pie(x, y - 44, 28, 14, a0, a1, fill=(250, 120, 130) if i % 2 == 0 else CREAM, ol=None)
            p.arc(x, y - 44, 28, 14, 180, 360, w=2.2)
            p.line([(x - 28, y - 44), (x + 28, y - 44)], w=2)
            p.dot(x, y - 59, 3, BUTTER)
            kawaii_face(p, x, y - 14, 16, blush=True)
        ops.append((y, cart_fn))

    # crowds of tiny round people
    skins = [(255, 226, 204), (240, 200, 170), (210, 160, 126), (170, 120, 90), (255, 214, 190)]
    shirts = [PINK, SKY, BUTTER, MINT, LILAC, PEACH, (250, 150, 150), (255, 255, 255), (150, 190, 240)]
    hair = [(90, 60, 50), (60, 44, 44), (200, 150, 90), (240, 210, 140), (150, 90, 70), (230, 140, 160)]
    blocked = [(2215, 560, 150, 170), (1890, 560, 75, 70), (1995, 800, 70, 60), (1838, 800, 40, 40),
               (2300, 812, 40, 40), (1840, 390, 38, 40), (2015, 410, 44, 44), (2330, 385, 34, 34),
               (1950, 678, 30, 24), (2270, 768, 30, 24), (1800, 528, 30, 24), (2340, 588, 30, 24),
               (2020, 586, 52, 30), (2164, 796, 60, 42), (1900, 696, 16, 10), (2240, 856, 16, 10),
               (1930, 356, 16, 10)]

    def free(x, y):
        return all(((x - bx) / bw) ** 2 + ((y - by) / bh) ** 2 > 1 for bx, by, bw, bh in blocked)

    spots = []
    for _ in range(260):
        x, y = rr.uniform(FAIR[0] + 24, FAIR[2] - 24), rr.uniform(FAIR[1] + 30, FAIR[3] - 14)
        if free(x, y):
            spots.append((x, y))
    # ring sidewalks + north avenue + along the paved square's top edge (outside keep-clear)
    for _ in range(140):
        side = rr.random()
        if side < 0.3:
            x, y = rr.uniform(rx0, rx1), ry0 + rr.choice((-1, 1)) * rr.uniform(16, 24)
        elif side < 0.55:
            x, y = rr.uniform(rx0 + 20, rx1 - 20), ry1 + rr.choice((-1, 1)) * rr.uniform(16, 24)
        elif side < 0.78:
            x, y = rx0 + rr.choice((-1, 1)) * rr.uniform(16, 24), rr.uniform(ry0 + 40, ry1 - 40)
        else:
            x, y = rx1 + rr.choice((-1, 1)) * rr.uniform(16, 24), rr.uniform(ry0 + 40, ry1 - 40)
        if y < TM[1] - 6:
            spots.append((x, y))
    balloon_cols = [(255, 120, 150), (120, 190, 255), (255, 214, 90), (140, 220, 170), (200, 150, 250),
                    (255, 160, 110)]
    for x, y in spots:
        sk, sh, hr = rr.choice(skins), rr.choice(shirts), rr.choice(hair)
        has_b = rr.random() < 0.16
        bc = rr.choice(balloon_cols)

        def person(p, x=x, y=y, sk=sk, sh=sh, hr=hr, has_b=has_b, bc=bc):
            p.ell(x + 3, y + 1, 6, 2.2, fill=(60, 40, 80, 70), ol=None)
            p.rect(x - 4.5, y - 10, x + 4.5, y, fill=sh, w=1.6, r=4)
            p.ell(x, y - 14, 5, 5, fill=sk, w=1.6)
            p.chord(x, y - 15, 5, 5, 180, 360, fill=hr, ol=None)
            if has_b:
                p.line([(x + 4, y - 8), (x + 9, y - 26), (x + 8, y - 40)], fill=(110, 100, 120), w=1)
                p.ell(x + 8, y - 48, 7, 8.5, fill=bc, w=1.6)
                p.dot(x + 5.6, y - 51, 2, (255, 255, 255))
        ops.append((y, person))

    # floating balloon bunches
    for bx, by in ((1820, 300), (2290, 290), (2000, 380), (1760, 640), (2400, 860), (2150, 880),
                   (1700, 300), (2440, 330)):
        n = rr.randrange(3, 6)
        bl = [(bx + rr.uniform(-16, 16), by - 40 + rr.uniform(-14, 10), rr.choice(balloon_cols)) for _ in range(n)]

        def bunch(p, bx=bx, by=by, bl=bl):
            for x, y, c in bl:
                p.line([(bx, by), ((bx + x) / 2 + 3, (by + y) / 2), (x, y + 10)], fill=(110, 100, 120), w=1.1)
            for x, y, c in sorted(bl, key=lambda t: t[1]):
                p.ell(x, y, 10, 12, fill=c, w=1.8)
                p.poly([(x - 2, y + 12), (x + 2, y + 12), (x, y + 15)], fill=c, w=1)
                p.ell(x - 3.5, y - 4.5, 2.6, 3.4, fill=(255, 255, 255), ol=None)
            p.dot(bx, by, 2.2, OL)
        ops.append((by + 1, bunch))
    # a few drifting balloons up high over the hills / sea of houses
    for _ in range(9):
        x, y, c = rr.uniform(1500, 2700), rr.uniform(60, 240), rr.choice(balloon_cols)

        def drift(p, x=x, y=y, c=c):
            p.line([(x, y + 12), (x - 3, y + 26), (x + 2, y + 40)], fill=(110, 100, 120), w=1.1)
            p.ell(x, y, 11, 13, fill=c, w=1.8)
            p.ell(x - 4, y - 5, 2.8, 3.6, fill=(255, 255, 255), ol=None)
        ops.append((y + 40, drift))
    # confetti
    conf = [PINK, SKY, BUTTER, MINT, LILAC]
    for _ in range(500):
        x, y = rr.uniform(FAIR[0] - 40, FAIR[2] + 40), rr.uniform(FAIR[1] - 40, FAIR[3] + 30)
        if in_rect(x, y, TM):
            continue
        c = rr.choice(conf)
        ops.append((y, lambda p, x=x, y=y, c=c: p.rect(x - 1.8, y - 1.2, x + 1.8, y + 1.2, fill=c, ol=None)))

    for _, fn in sorted(ops, key=lambda t: t[0]):
        fn(p)
    return ov


# ================================================================= MAIN
def main():
    t0 = time.time()
    rr = random.Random(SEED)
    nrs = np.random.default_rng(SEED)
    global SHADOW, SHP, PEN

    canvas = ground_texture(nrs)
    p = Pen(canvas)
    PEN = p
    SHADOW = Image.new("L", (SW, SH), 0)
    SHP = Pen(SHADOW)

    draw_hills(p)
    draw_tufts(p, rr)
    print("ground", round(time.time() - t0, 1))

    # keep-clear ring around the table
    mark(R_hard, *TM)
    for k, r in SPECIAL.items():
        if k not in ("campus",):
            mark(R_hard, *r)
    draw_roads(canvas)
    print("roads", round(time.time() - t0, 1))

    coast = coast_path()
    draw_beach(p, coast)
    samples = river_samples()
    rmask = draw_river(canvas, p, samples, rr)
    smask, tmap = draw_sea(canvas, p, coast, rr, nrs)
    draw_foam(canvas, p, coast, rmask)
    draw_waves(p, rr, tmap)
    # beach band into the grid
    bm = Image.new("L", (SW, SH), 0)
    Pen(bm).line(coast, fill=255, w=2 * 92)
    R_water[:] |= mask_to_grid(rmask, 20)
    R_hard[:] |= mask_to_grid(bm, 20) | R_water | R_sea
    print("water", round(time.time() - t0, 1))

    bridges(p, rmask)
    draw_road_marks(p)
    # paved square around the table
    p.rect(TM[0], TM[1], TM[2], TM[3], fill=PAVE, ol=ROAD_OL, w=3, r=34)
    for gx in range(TM[0] + 32, TM[2], 32):
        p.line([(gx, TM[1] + 4), (gx, TM[3] - 4)], fill=PAVE_LINE, w=1.4, curve=False)
    for gy in range(TM[1] + 32, TM[3], 32):
        p.line([(TM[0] + 4, gy), (TM[2] - 4, gy)], fill=PAVE_LINE, w=1.4, curve=False)

    # places
    harbor_extras(p, canvas, coast, rr)
    draw_campus(p, rr)
    fountain_sprite(600, 902)
    campus_buildings(rr)
    draw_clinic(rr)
    draw_pond(p, rr)
    draw_playground(p, rr)
    draw_north_park(p, rr)
    draw_plaza(p, rr)
    city_hall(rr)
    exchange(rr)
    draw_fairground(p, rr)
    fair_base(rr)
    corner_shop()
    lighthouse(3850, 470)
    sailboat(3420, 190, (250, 150, 150), face=True)
    sailboat(3760, 700, SKY)
    sailboat(4000, 520, BUTTER, sail=(255, 255, 255))
    sailboat(3930, 1380, (180, 150, 230))
    sailboat(3560, 80, MINT)
    ferry(3930, 1040)
    sailboat(3640, 980, PEACH)
    sailboat(4040, 1680, MINT, sail=(255, 255, 255))
    for bx, by in ((3500, 560), (3700, 1250), (3980, 260)):
        buoy(bx, by)

    for style, rect in BLOCKS:
        fill_block(style, rect, rr)
    print("blocks", len(SPRITES), round(time.time() - t0, 1))
    ground_ops(p, rr)
    avenue_trees(rr)
    cars(rr)
    scatter_trees(rr)
    print("trees", len(SPRITES), round(time.time() - t0, 1))

    # cloud shadows
    for cx, cy, s, _ in CLOUDS:
        SHP.ell(cx + 70, cy + 140, s * 0.95, s * 0.35, fill=200, ol=None)

    sm = SHADOW.filter(ImageFilter.GaussianBlur(4 * S)).point(lambda v: int(v * 0.30))
    fill_mask(canvas, SHADOW_COL, sm)
    print("shadows", round(time.time() - t0, 1))

    for _, _, fn in sorted(SPRITES, key=lambda t: (t[0], t[1])):
        fn(p)
    print("sprites", round(time.time() - t0, 1))
    for cx, cy, s, face in CLOUDS:
        cloud(p, cx, cy, s, face)

    # table box (hidden under the table)
    p.rect(TABLE[0], TABLE[1], TABLE[2], TABLE[3], fill=TABLE_FILL, ol=None)

    img = canvas.resize((W, H), RS.LANCZOS) if S != 1 else canvas
    if os.environ.get("TOWN_CACHE"):
        img.save(os.environ["TOWN_CACHE"])
    base_path = os.path.join(OUT, "town_base.png")
    pre = img
    for grain, speckle in ((1.0, 0.002), (1.0, 0.0), (0.6, 0.0), (0.0, 0.0)):
        img = finish(pre, nrs, grain, speckle)
        img.save(base_path, optimize=True)
        if os.path.getsize(base_path) < 7_900_000:
            break
        print("  too big, retrying with less grain", os.path.getsize(base_path))
    print("saved base", os.path.getsize(base_path), round(time.time() - t0, 1))

    ov = fair_overlay(random.Random(SEED + 7))
    if S != 1:
        ov = ov.convert("RGBa").resize((W, H), RS.LANCZOS).convert("RGBA")
    ov_path = os.path.join(OUT, "town_scene_fair.png")
    ov.save(ov_path, optimize=True)
    with open(os.path.join(OUT, "town_scenes.json"), "w") as f:
        json.dump({"scenes": [{"file": "town_scene_fair.png", "weeks": [6, 12, 18, 24]}]}, f, indent=2)

    prev = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")
    ImageDraw.Draw(prev).rectangle(TABLE, fill=(92, 58, 38))
    prev = prev.resize((1600, int(round(H * 1600 / W))), RS.LANCZOS)
    prev.save(os.path.join(OUT, "preview.jpg"), quality=88)
    print("done", round(time.time() - t0, 1))


def corner_shop():
    make_building(636, 2330, 86, 56, 60, (255, 246, 232), (226, 136, 112), "flat", 909, door=True,
                  awning=(236, 110, 120))

    def crates(p):
        for i, c in enumerate(((250, 150, 150), (255, 214, 110), (150, 210, 140))):
            x = 646 + i * 13
            p.rect(x, 2380, x + 11, 2390, fill=WOOD, w=1.4, r=2)
            for k in range(3):
                p.dot(x + 2.5 + k * 3, 2380, 2.2, c)
    add_sprite(2391, crates)


def bridges(p, rmask):
    """Three bridges where avenues/streets cross the river."""
    ra = np.array(rmask.resize((W, H), RS.BOX)) > 60

    def span_x(y):
        row = np.where(ra[int(y)])[0]
        row = row[(row > 900) & (row < 1400)]
        return row.min(), row.max()

    def span_y(x, lo, hi):
        col = np.where(ra[:, int(x)])[0]
        col = col[(col > lo) & (col < hi)]
        return col.min(), col.max()

    # West Avenue arch bridge (horizontal)
    xa, xb = span_x(1470)
    bridge_h(xa - 14, xb + 14, 1470, 76, 48)
    ya, yb = span_y(2050, 2100, 2500)
    bridge_v(2050, ya - 14, yb + 14, 76, 48)
    ya, yb = span_y(3050, 1900, 2300)
    bridge_v(3050, ya - 14, yb + 14, 50, 30)


def bridge_h(x0, x1, yc, tw, aw):
    p = PEN
    face_y = yc + tw / 2
    p.rect(x0 + 8, face_y, x1 - 8, face_y + 30, fill=WATER_DARK, ol=None, r=6)
    p.rect(x0, face_y - 6, x1, face_y + 20, fill=(236, 224, 230), r=4)
    n = 2
    for i in range(n):
        cx = x0 + (x1 - x0) * (i + 0.5) / n
        p.pie(cx, face_y + 21, (x1 - x0) / n * 0.34, 15, 180, 360, fill=WATER_DARK)
    p.rect(x0, yc - tw / 2, x1, yc + tw / 2, fill=SIDEWALK, r=8)
    p.rect(x0 + 2, yc - aw / 2, x1 - 2, yc + aw / 2, fill=ASPH, ol=CURB, w=1.5)
    for ry in (yc - tw / 2 + 4, yc + tw / 2 - 4):
        p.line([(x0 + 4, ry), (x1 - 4, ry)], fill=OL, w=8)
        p.line([(x0 + 4, ry), (x1 - 4, ry)], fill=(255, 236, 242), w=4.5)
        for px in np.arange(x0 + 10, x1 - 6, 16):
            p.dot(px, ry, 3.2, PINK)
    for px in (x0, x1):
        for py in (yc - tw / 2, yc + tw / 2):
            p.rect(px - 7, py - 7, px + 7, py + 7, fill=(250, 214, 226), w=2.4, r=3)
            p.dot(px, py - 2, 3.4, BUTTER)
    mark(R_hard, x0 - 6, yc - tw / 2 - 8, x1 + 6, yc + tw / 2 + 30)


def bridge_v(xc, y0, y1, tw, aw):
    p = PEN
    p.rect(xc + tw / 2 - 2, y0 + 6, xc + tw / 2 + 16, y1 - 6, fill=WATER_DARK, ol=None, r=6)
    p.rect(xc - tw / 2, y1 - 4, xc + tw / 2, y1 + 18, fill=(236, 224, 230), r=4)
    p.rect(xc - tw / 2, y0, xc + tw / 2, y1, fill=SIDEWALK, r=8)
    p.rect(xc - aw / 2, y0 + 2, xc + aw / 2, y1 - 2, fill=ASPH, ol=CURB, w=1.5)
    for rx in (xc - tw / 2 + 4, xc + tw / 2 - 4):
        p.line([(rx, y0 + 4), (rx, y1 - 4)], fill=OL, w=8)
        p.line([(rx, y0 + 4), (rx, y1 - 4)], fill=(255, 236, 242), w=4.5)
        for py in np.arange(y0 + 10, y1 - 6, 16):
            p.dot(rx, py, 3.2, PINK)
    for px in (xc - tw / 2, xc + tw / 2):
        for py in (y0, y1):
            p.rect(px - 7, py - 7, px + 7, py + 7, fill=(250, 214, 226), w=2.4, r=3)
            p.dot(px, py - 2, 3.4, BUTTER)
    mark(R_hard, xc - tw / 2 - 8, y0 - 6, xc + tw / 2 + 18, y1 + 20)


def finish(img, nrs, grain=1.0, speckle=0.002):
    """Paper grain (laid lines + sparse fibre flecks) and a soft vignette.
    Laid lines vary per row only, so PNG row filters keep the file small."""
    arr = np.asarray(img, np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dx = (xx - W / 2) / (W / 2)
    dy = (yy - H / 2) / (H / 2)
    d = np.sqrt(dx * dx * 0.85 + dy * dy)
    v = np.clip((d - 0.62) / (1.25 - 0.62), 0, 1)
    v = v * v * (3 - 2 * v)
    fac = 1 - 0.26 * v
    tint = np.array((96, 70, 120), np.float32)
    arr = np.round(arr * fac[..., None] + tint * (0.06 * v)[..., None])
    g = np.random.default_rng(SEED + 3)
    row = np.round((g.normal(0, 1.2, H) + 1.3 * np.sin(np.arange(H) * 2 * np.pi / 5)) * grain)
    arr += row[:, None, None]
    if speckle > 0:
        sp = (g.random((H, W)) < speckle) * g.choice([-6.0, 5.0], (H, W))
        arr += sp[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


GRAIN = float(os.environ.get("TOWN_GRAIN", "2.2"))
PEN = None

if __name__ == "__main__":
    main()

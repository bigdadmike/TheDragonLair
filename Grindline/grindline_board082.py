#!/usr/bin/env python3
"""GRINDLINE 0.8.2: the board you look at. One painted ground, one smooth road, plots with standing painted buildings.

Michael, 12-22 22:08: "Buildings and plots all need a redesign", "the map needs to be consistent as far as the background",
"Road still needs some work, I dont want the Squares Cliping". What changed against 0.8.1:
  ground   board_mat_v05.jpg all year (and its snow twin in the snow weeks); town scenes lie on it, the ground stays the same
  road     one ribbon with its kerb and dashes painted on, level all the way, so no square, kerb or wall cuts into another
  squares  a little larger, with a thick edge, lying clear above the road
  plots    a stone-edged plot in the district's colour with the building's name on a plate in front
  buildings  the painted buildings, cut out like the standees and turned to you (art/make_landmarks_v05.py)
Looks only: no rule, die or saved choice depends on anything here. Without the pictures the older board is built as before.
"""
import math
import os
import sys

from ursina import Entity, Mesh, Text, Texture, Vec3, color

HERE = os.path.dirname(os.path.abspath(__file__))
BK = os.path.join(HERE, "art", "board_kawaii")
ROAD_HALF, ROAD_Y, TILE, TILE_Y = 0.93, 0.045, 1.52, 0.129
KERB = {"Southside": (222, 128, 74), "Northgate": (92, 142, 176), "Midtown": (126, 138, 160), "Harborline": (224, 172, 74)}
INK = (74, 56, 44)
_ST = {"g": None, "tex": {}, "stands": {}, "flat": []}


def ready():
    return "--old-board" not in sys.argv and all(os.path.isfile(os.path.join(BK, f)) for f in ("board_mat_v05.jpg", "plot_southside.png")) \
        and os.path.isdir(os.path.join(BK, "landmarks"))


NEAR = (0, 1, 2, 3, 14, 15, 16, 17)      # plots between the camera and their square: a step further off, and a lower building


def level(spaces):
    """The squares and plots lie flat: the old hills are what cut the squares."""
    for sp in spaces:
        sp["y"] = ROAD_Y
        if sp.get("building_xyz"):
            bx, _, bz = sp["building_xyz"]
            sp["building_xyz"] = [bx, 0.02, bz - (0.55 if int(sp.get("idx", -1)) in NEAR else 0.0)]


def _tex(im):
    t = Texture(im)
    try:
        t.filtering = "mipmap"
    except Exception:
        t.filtering = "bilinear"
    return t


def picture(path):
    if path not in _ST["tex"]:
        t = None
        try:
            from PIL import Image
            im = Image.open(path).convert("RGBA")
            t = (_tex(im), im.width / float(im.height))
        except Exception as exc:
            print("[board082]", os.path.basename(path), repr(exc))
        _ST["tex"][path] = t
    return _ST["tex"][path]


def _drawn(key, make):
    if key not in _ST["tex"]:
        im = make()
        _ST["tex"][key] = (_tex(im), im.width / float(im.height))
    return _ST["tex"][key]


def disc_tex():
    def make():
        from PIL import Image, ImageDraw
        im = Image.new("RGBA", (512, 512), (255, 255, 255, 0))
        ImageDraw.Draw(im).ellipse((4, 4, 507, 507), fill=(255, 255, 255, 255))
        return im.resize((128, 128), Image.LANCZOS)
    return _drawn("disc", make)[0]


def flag_tex():
    """An owner's flag: a pole and a swallow-tailed pennant, white so that the owner's color can be laid over it."""
    def make():
        from PIL import Image, ImageDraw
        im = Image.new("RGBA", (440, 720), (255, 255, 255, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((36, 30, 78, 716), 20, fill=INK + (255,))
        d.ellipse((24, 0, 90, 66), fill=INK + (255,))
        d.polygon([(66, 66), (436, 88), (352, 196), (436, 306), (66, 330)], fill=INK + (255,))
        d.polygon([(84, 88), (396, 106), (328, 196), (396, 288), (84, 308)], fill=(255, 255, 255, 255))
        d.line([(84, 270), (376, 254)], fill=(214, 206, 196, 255), width=14)
        return im.resize((220, 360), Image.LANCZOS)
    return _drawn("flag", make)


def _shadow_tex():
    def make():
        from PIL import Image, ImageDraw, ImageFilter
        im = Image.new("L", (128, 128), 0)
        ImageDraw.Draw(im).ellipse((16, 16, 112, 112), fill=130)
        out = Image.new("RGBA", (128, 128), (52, 44, 30, 0))
        out.putalpha(im.filter(ImageFilter.GaussianBlur(9)))
        return out
    return _drawn("shadow", make)[0]


def _slab_tex(rgb):
    """The square's own edge: a rounded slab a shade darker than its district."""
    def make():
        from PIL import Image, ImageDraw
        im = Image.new("RGBA", (512, 512), tuple(rgb) + (0,))
        ImageDraw.Draw(im).rounded_rectangle((4, 4, 507, 507), 74, fill=tuple(rgb) + (255,))
        return im.resize((256, 256), Image.LANCZOS)
    return _drawn(("slab", rgb), make)[0]


def _flat(parent, tex, x, z, w, d, y, order, **kw):
    """A picture lying on the table. order keeps things that lie on each other from flickering."""
    e = Entity(parent=parent, model="quad", texture=tex, rotation_x=90, position=(x, y, z), scale=(w, d), unlit=True, **kw)
    e.setDepthOffset(order)
    return e


# --------------------------------------------------------------------------------------------------
# Road
# --------------------------------------------------------------------------------------------------
def _road_pil(rgb):
    from PIL import Image, ImageDraw, ImageFilter
    import random
    S, w, h = 2, 384, 512
    im = Image.new("RGBA", (w * S, h * S), INK + (255,))
    d = ImageDraw.Draw(im)
    d.rectangle((5 * S, 0, (w - 5) * S, h * S), fill=tuple(rgb) + (255,))
    d.rectangle((24 * S, 0, (w - 24) * S, h * S), fill=tuple(min(255, int(v * 1.14) + 10) for v in rgb) + (255,))
    d.rectangle((29 * S, 0, (w - 29) * S, h * S), fill=INK + (255,))
    d.rectangle((34 * S, 0, (w - 34) * S, h * S), fill=(84, 92, 108, 255))
    rng = random.Random(3)
    sp = Image.new("RGBA", im.size)
    ds = ImageDraw.Draw(sp)
    for _ in range(700):
        x, y, r = rng.randrange(40 * S, (w - 40) * S), rng.randrange(0, h * S), rng.randrange(2, 6)
        ds.ellipse((x - r, y - r, x + r, y + r), fill=rng.choice([(104, 112, 128, 120), (70, 78, 94, 120)]))
    im.alpha_composite(sp.filter(ImageFilter.GaussianBlur(1.5)))
    d = ImageDraw.Draw(im)
    for y in (64, 320):
        d.rounded_rectangle(((w / 2 - 9) * S, y * S, (w / 2 + 9) * S, (y + 128) * S), 8 * S, fill=(250, 226, 150, 255))
    return im.resize((w, h), Image.LANCZOS)


def build_road(town, point, tangent):
    parts = (("Southside", 0.0, 0.5), ("Northgate", 0.5, 1.0), ("Midtown", 1.0, 1.5), ("Harborline", 1.5, 2.0))
    run = 0.0
    for dist, a, b in parts:
        verts, uvs, tris, n = [], [], [], 150
        last = None
        for i in range(n + 1):
            u = (a + (b - a) * i / n) * math.pi
            x, _, z = point(u)
            tx, tz = tangent(u)
            if last is not None:
                run += math.hypot(x - last[0], z - last[1])
            last = (x, z)
            for side, uu in ((-1, 0.0), (1, 1.0)):
                verts.append(Vec3(x - tz * ROAD_HALF * side, 0, z + tx * ROAD_HALF * side))
                uvs.append((uu, run / 2.6))
            if i:
                k = 2 * i
                tris += [k - 2, k - 1, k + 1, k - 2, k + 1, k]
        t = _drawn(("road", dist), lambda d=dist: _road_pil(KERB[d]))[0]
        try:
            from panda3d.core import SamplerState
            t._texture.setWrapV(SamplerState.WM_repeat)
            t._texture.setAnisotropicDegree(8)
        except Exception as exc:
            print("[board082] road:", repr(exc))
        e = Entity(parent=town, model=Mesh(vertices=verts, triangles=tris, uvs=uvs), texture=t, position=(0, ROAD_Y, 0),
                   color=color.white, unlit=True, double_sided=True)
        e.setDepthOffset(2)
        _ST["flat"].append(e)
    # where the two streets cross: one paved circle, so neither kerb runs over the other
    def make():
        from PIL import Image, ImageDraw
        im = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for r, c in ((508, INK), (500, (240, 226, 192)), (468, INK), (460, (206, 178, 138))):
            d.ellipse((512 - r, 512 - r, 512 + r, 512 + r), fill=c + (255,))
        for k, r in enumerate(range(460, 90, -62)):
            d.ellipse((512 - r, 512 - r, 512 + r, 512 + r), fill=((206, 178, 138), (222, 198, 160))[k % 2] + (255,), outline=(168, 138, 100, 255), width=5)
            m = max(8, int(r / 11))
            for j in range(m):
                t = 2 * math.pi * (j + .5 * (k % 2)) / m
                d.line((512 + math.cos(t) * (r - 62), 512 + math.sin(t) * (r - 62), 512 + math.cos(t) * r, 512 + math.sin(t) * r), fill=(168, 138, 100, 255), width=5)
        pts = []
        for j in range(16):
            t, r = math.pi * j / 8, (84, 34)[j % 2]
            pts.append((512 + math.cos(t) * r, 512 + math.sin(t) * r))
        d.ellipse((404, 404, 620, 620), fill=(240, 226, 192, 255), outline=INK + (255,), width=6)
        d.polygon(pts, fill=(214, 142, 74, 255), outline=INK + (255,))
        return im.resize((512, 512), Image.LANCZOS)
    _ST["flat"].append(_flat(town, _drawn("cross", make)[0], 0, 0, 3.3, 3.3, ROAD_Y + 0.004, 3))


# --------------------------------------------------------------------------------------------------
# Squares, plots, names, buildings
# --------------------------------------------------------------------------------------------------
def _name_pil(words, rgb):
    from PIL import Image, ImageDraw
    f = _ST["g"]["_load_ui_font"](58, bold=True)
    w = int(f.getlength(words)) + 76
    im = Image.new("RGBA", (w, 104), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((2, 2, w - 3, 101), 48, fill=INK + (255,))
    d.rounded_rectangle((8, 8, w - 9, 95), 42, fill=tuple(rgb) + (255,))
    d.rounded_rectangle((14, 14, w - 15, 89), 37, fill=(255, 252, 244, 255))
    d.text((w / 2, 50), words, font=f, fill=(46, 34, 28, 255), anchor="mm")
    return im


def stand(parent, path, x, z, h_max, w_max, y=0.05, order=6):
    """A painted building that stands on its foot and always faces the camera. Returns (root, quad)."""
    root = Entity(parent=parent, position=(x, y, z))
    _flat(root, _shadow_tex(), 0, 0.10, w_max * 1.05, 0.50, 0.005, 5, color=color.white)
    turn = Entity(parent=root, billboard=True)
    q = Entity(parent=turn, model="quad", color=color.white, unlit=True, double_sided=True)
    dress(q, path, h_max, w_max)
    q.setDepthOffset(order)
    return root, q


def dress(q, path, h_max, w_max):
    p = picture(path) if path else None
    if p is None:
        return False
    q.texture = p[0]
    h = min(h_max, w_max / p[1])
    q.scale = (h * p[1], h)
    q.y = h * 0.5
    q.color = color.white
    return True


def landmark(idx, dist):
    p = os.path.join(BK, "landmarks", f"stop_{int(idx):02d}.png")
    return p if os.path.isfile(p) else os.path.join(BK, "property", f"bld_{dist.lower()}_1.png")


def build_station():
    """The clock tower in the middle, from the painted town (a stand-in for Crystal's own)."""
    g = _ST["g"]
    p = os.path.join(BK, "landmarks", "station.png")
    if not os.path.isfile(p):
        return False
    town = g["town_root"]
    root, q = stand(town, p, 0, -3.3, 3.2, 2.45)
    g["SIGHTLINE_LOTS"].append((root, 0.0, -2.85))
    nm = _drawn(("name", "Crosstown Station", ""), lambda: _name_pil("Crosstown Station", (214, 142, 74)))
    _flat(town, nm[0], 0, -4.95, 0.62 * nm[1], 0.62, 0.03, 4, color=color.white)
    return True


PROPERTY_LOTS = (28, 30, 31, 33, 34, 36, 37, 39)           # grindline_ui075 stands what is built there


def build_stop(sp):
    g = _ST["g"]
    town, idx, dist = g["town_root"], int(sp["idx"]), sp.get("district") or "Southside"
    x, z = sp["x"], sp["z"]
    rgb = KERB.get(dist, KERB["Southside"])
    dark = tuple(int(v * .55) for v in rgb)
    tex = g["SQUARE_TILE_TEX"].get(idx) or g["STOP_TILE_TEX"].get(idx)
    for k in range(3):                                      # the slab under the picture: its side is what you see from the street
        _flat(town, _slab_tex(dark), x, z, TILE + 0.035, TILE + 0.035, ROAD_Y + 0.02 + k * 0.026, 4)
    _flat(town, tex, x, z, TILE, TILE, TILE_Y, 5, color=color.white)
    bx, _, bz = sp["building_xyz"]
    L = ((g.get("LOTS074") or {}).get("lots") or {}).get(str(idx)) or {}
    sc = max(0.80, float(L.get("scale", 0.85)))
    plot = picture(os.path.join(BK, f"plot_{dist.lower()}.png"))
    if plot:
        _flat(town, plot[0], bx, bz, 1.92 * sc, 1.56 * sc, 0.02, 2, color=color.white)
    words = str(L.get("label") or sp.get("short") or sp.get("name") or "")[:16]
    if words:
        nm = _drawn(("name", words, dist), lambda: _name_pil(words, rgb))
        h = min(0.50 * sc + 0.02, 2.30 * sc / nm[1])                    # on the paved front of its own plot, so no neighbour covers it
        _flat(town, nm[0], bx, bz - 0.62 * sc, h * nm[1], h, 0.03, 4, color=color.white)
    if idx not in PROPERTY_LOTS:
        root, q = stand(town, landmark(idx, dist), bx, bz - 0.30 * sc, 1.90 * sc, (1.42 if idx in NEAR else 1.80) * sc)
        g["SIGHTLINE_LOTS"].append((root, bx, bz))
        _ST["stands"][idx] = q
    if sp.get("deed"):                                       # who holds the deed: a flag at the plot's corner
        ft, fa = flag_tex()
        fl = Entity(parent=town, model="quad", texture=ft, position=(bx - 0.84 * sc, 0.45, bz - 0.55 * sc), scale=(0.84 * fa, 0.84), color=color.white,
                    enabled=False, unlit=True, double_sided=True, billboard=True)
        fl.setDepthOffset(7)
        g["deed_flags"][sp["deed"]] = fl


def install(g):
    _ST["g"] = g


def round_quads(*ents):
    for e in ents:
        e.texture = disc_tex()


def round_standee(st):
    """The player's foot, ring and far-view pin are discs, not squares."""
    t = disc_tex()
    for e in [st.halo, st.white_rim, st.base_disc, st.mini_pin_rim, st.mini_pin] + list(st.pips):
        e.texture = t
    for e, o in ((st.halo, 6), (st.white_rim, 7), (st.base_disc, 8)):
        e.setDepthOffset(o)
    for e in st.pips:
        e.setDepthOffset(9)

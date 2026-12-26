#!/usr/bin/env python3
"""GRINDLINE 0.7.17 painted art layer, installed by grindline3d.py after grindline_ui0716.py.

Every painted picture that was on the PC and never drawn gets its place here. Looks only: no rule, no question and
no option order changes, so it needs no R17 guard, and every picture is optional: a missing file leaves the window
as it was in 0.7.16.

  Board     the four district banners stand behind the district names; the scenes (fair, market, park, boats,
            parade, snow) lie on the painted ground in their weeks (town_scenes.json), clear of lots and names.
            The roster folds to names in the whole-board view so NORTHGATE can be read.
  Herald    the painted page (herald_page_bg) laid out for our columns, and the painted photo frame.
  Windows   shops, season lengths, expansions and homes as picture cards; clerks where a window has room; the
            landing frame; the dice coin; locked and bargain stamps; property icons.
  HUD       status badges on the standee and in the roster, the overtime ring on the hours icon.
  Home      your home's picture holds the furnishings you own (furniture_for).

Pictures load on first use, are trimmed and shrunk once to what the screen needs, and are kept.
"""
from __future__ import annotations

import json
import os
import textwrap
import time as _t

from ursina import Button, Entity, Func, Text, Texture, camera, color

HERE = os.path.dirname(os.path.abspath(__file__))
_G = {}
_ST = {"tex": {}, "pil": {}, "week": None, "scenes": {}, "banners": [], "boats": [], "badges": {}, "ring": None,
       "mini": None, "last": 0.0, "toast": None, "toast_for": None, "checks": {"loaded": [], "missing": []}}
INK = (48, 32, 20)
RED = (156, 34, 40)
BROWN = (122, 72, 8)

# name -> (path under art/, longest side in pixels after trimming). tools/test_0717_art.py checks every line.
ART = {
    "banner_northgate": ("074/district_banner_northgate.png", 1024), "banner_southside": ("074/district_banner_southside.png", 1024),
    "banner_midtown": ("074/district_banner_midtown.png", 1024), "banner_harborline": ("074/district_banner_harborline.png", 1024),
    "landing": ("074/landing_popup_frame.png", 1024),
    "portrait_tanner": ("074/portrait_tanner.png", 160), "portrait_sloane": ("074/portrait_sloane.png", 160),
    "portrait_devon": ("074/portrait_devon.png", 160),
    "season_classic_24": ("074/season_classic_24.png", 512), "season_standard_36": ("074/season_standard_36.png", 512),
    "season_extended_48": ("074/season_extended_48.png", 512), "season_endless": ("074/season_endless.png", 512),
    "expansion_nightmarket": ("074/expansion_nightmarket.png", 512),
    "store_corner_bodega": ("074/store_corner_bodega.png", 420), "store_pawn_refurb": ("074/store_pawn_refurb.png", 420),
    "store_auto_tech": ("074/store_auto_tech.png", 420), "store_boardwalk": ("074/store_boardwalk.png", 420),
    "store_gear_big_buys": ("074/store_gear_big_buys.png", 420),
    "scene_fair": ("board_kawaii/town/town_scene_fair.png", 960), "scene_market": ("board_kawaii/town/town_scene_market.png", 960),
    "scene_park": ("board_kawaii/town/town_scene_park.png", 960), "scene_boats": ("board_kawaii/town/town_scene_boats.png", 960),
    "scene_parade": ("board_kawaii/town/town_scene_parade.png", 960), "scene_snow": ("board_kawaii/town/town_scene_snow.png", 960),
    "icon_rent": ("board_kawaii/property/icon_rent.png", 128), "icon_repair": ("board_kawaii/property/icon_repair.png", 128),
    "icon_tax": ("board_kawaii/property/icon_tax.png", 128), "icon_market_up": ("board_kawaii/property/icon_market_up.png", 128),
    "icon_market_down": ("board_kawaii/property/icon_market_down.png", 128),
    "herald_page": ("herald/herald_page_bg.png", 1120), "herald_frame": ("herald/herald_photo_frame.png", 640),
    "herald_stocks": ("herald/herald_icon_stocks.png", 256), "herald_town": ("herald/herald_icon_town.png", 256),
    "herald_weather": ("herald/herald_icon_weather.png", 256),
    "clerk_shop": ("homes/clerk_shop.png", 320), "clerk_bank": ("homes/clerk_bank_insurance.png", 320),
    "clerk_herald": ("homes/clerk_herald.png", 320), "clerk_career": ("homes/clerk_career.png", 320),
    "clerk_barnaby": ("homes/clerk_barnaby.png", 320),
    "home_studio": ("homes/apt_tier1_studio.png", 768), "home_flat": ("homes/apt_tier2_flat.png", 768),
    "home_penthouse": ("homes/apt_tier3_penthouse.png", 768),
    "prop_couch": ("homes/prop_cozy_couch.png", 320), "prop_chair": ("homes/prop_ergo_chair.png", 320),
    "prop_espresso": ("homes/prop_espresso_bar.png", 320), "prop_diploma": ("homes/prop_framed_diploma.png", 320),
    "prop_plants": ("homes/prop_houseplants.png", 320), "prop_tablet": ("homes/prop_smart_tablet.png", 320),
    "prop_trophy": ("homes/prop_trophy_shelf.png", 320), "prop_tv": ("homes/prop_tv_console.png", 320),
    "badge_burnout": ("ui_redesign_v2/badge_status_burnout.png", 160), "badge_hangry": ("ui_redesign_v2/badge_status_hangry.png", 160),
    "badge_audit": ("ui_redesign_v2/badge_status_audit_hold.png", 160), "badge_protected": ("ui_redesign_v2/badge_status_protected.png", 160),
    "roll_dice": ("ui_redesign_v2/btn_roll_dice.png", 360), "ot_ring": ("ui_redesign_v2/clock_overtime_warning_ring.png", 128),
    "stamp_locked": ("ui_redesign_v2/stamp_locked.png", 160), "stamp_bargain": ("ui_redesign_v2/stamp_bargain_refurb.png", 160),
    "grudge": ("ui_076/icon_grudge.png", 128), "move_house": ("ui_076/icon_move_house.png", 420),
    "family_table": ("ui_076/mode_family_table.png", 512), "ribbon": ("ui_076/race_finish_ribbon.png", 512),
    "win_corner_office": ("ui_076/win_corner_office.png", 96), "win_early_retirement": ("ui_076/win_early_retirement.png", 96),
    "win_four_meter": ("ui_076/win_four_meter.png", 96), "win_market_singularity": ("ui_076/win_market_singularity.png", 96),
    "win_polymath": ("ui_076/win_polymath.png", 96),
    "pip_you": ("ui_076/pip_gold.png", 96), "pip_tanner": ("ui_076/pip_rose.png", 96),
    "pip_sloane": ("ui_076/pip_violet.png", 96), "pip_devon": ("ui_076/pip_emerald.png", 96),
    "card_back": ("ui_redesign_v2/card_back_crosstown.png", 320),
}
NO_TRIM = {"herald_page", "home_studio", "home_flat", "home_penthouse", "scene_boats", "scene_snow", "scene_parade"}


def _g(k, d=None):
    return _G.get(k, d)


def _rgb(c, a=255):
    return color.rgba32(c[0], c[1], c[2], a)


def art_path(name):
    rel = os.path.join(*ART[name][0].split("/"))
    for base in (os.path.join(HERE, "art"), os.path.join(HERE, "Grindline", "art")):
        p = os.path.join(base, rel)
        if os.path.isfile(p):
            return p
    return None


def pil(name):
    """The picture, trimmed to its painted part and shrunk to the size the screen needs. None when it is missing."""
    if name in _ST["pil"]:
        return _ST["pil"][name]
    im = None
    p = art_path(name)
    if p:
        try:
            from PIL import Image
            im = Image.open(p).convert("RGBA")
            if name not in NO_TRIM:
                if im.getpixel((1, 1))[3] == 255 and min(im.getpixel((1, 1))[:3]) > 244:     # saved on white: clear it
                    from PIL import ImageDraw
                    im.thumbnail((512, 512), Image.LANCZOS)
                    for xy in ((0, 0), (im.width - 1, 0), (0, im.height - 1), (im.width - 1, im.height - 1)):
                        ImageDraw.floodfill(im, xy, (255, 255, 255, 0), thresh=24)
                bb = im.getchannel("A").point(lambda v: 255 if v > 24 else 0).getbbox()
                if bb:
                    im = im.crop(bb)
            side = ART[name][1]
            if max(im.size) > side:
                im.thumbnail((side, side), Image.LANCZOS)
            if name not in NO_TRIM:                            # a clear rim, so no edge line shows at small sizes
                rim = Image.new("RGBA", (im.width + 6, im.height + 6), (0, 0, 0, 0))
                rim.paste(im, (3, 3))
                im = rim
        except Exception as exc:
            print(f"[grindline_art0717] {name}: {exc}")
            im = None
    _ST["pil"][name] = im
    _ST["checks"]["loaded" if im is not None else "missing"].append(name)
    return im


def _to_tex(im):
    tx = Texture(im)
    try:
        tx.filtering = "mipmap"
    except Exception:
        pass
    return tx


def tex(name):
    """(texture, width over height) or None. One texture per picture, for good."""
    if name not in _ST["tex"]:
        im = pil(name)
        _ST["tex"][name] = None if im is None else (_to_tex(im), im.width / float(max(1, im.height)))
    return _ST["tex"][name]


def _made(key, make):
    if key not in _ST["tex"]:
        im = None
        try:
            im = make()
        except Exception as exc:
            print(f"[grindline_art0717] {key}: {exc}")
        _ST["tex"][key] = None if im is None else (_to_tex(im), im.width / float(max(1, im.height)))
    return _ST["tex"][key]


def _quad(parent, tx, h, x, y, z, **kw):
    return Entity(parent=parent, model="quad", texture=tx[0], scale=(h * tx[1], h), position=(x, y, z),
                  color=color.white, unlit=True, **kw)


# --------------------------------------------------------------------------------------------------
# The board
# --------------------------------------------------------------------------------------------------
MAT_W, MAT_D = 43.0, 27.75
# The painting has four empty lawns: (x, z, width, depth). Each scene lies on two of them, so more squares see it;
# scenes that share a lawn never share a week (tools/test_0717_art.py checks a full year).
WEST, EAST, NORTH, SOUTH = (-14.3, -0.05, 4.9, 3.6), (14.1, 0.05, 5.1, 3.7), (-2.1, 9.7, 5.0, 3.75), (-1.0, -9.3, 4.0, 3.0)
SCENE_SPOT = {"town_scene_park.png": ("scene_park", WEST, NORTH), "town_scene_fair.png": ("scene_fair", EAST, WEST),
              "town_scene_market.png": ("scene_market", SOUTH, NORTH), "town_scene_parade.png": ("scene_parade", NORTH, SOUTH),
              "town_scene_boats.png": ("scene_boats",), "town_scene_snow.png": ("scene_snow",)}
# the boats picture is cut into its boats: (left, top, right, bottom as fractions, x, z, width on the board)
BOATS = [(0.055, 0.21, 0.225, 0.47, 9.6, 5.9, 1.7), (0.245, 0.05, 0.395, 0.31, 20.0, 10.3, 1.4),
         (0.185, 0.52, 0.515, 0.87, 19.3, 12.5, 2.7), (0.575, 0.22, 0.755, 0.49, 14.4, 11.3, 1.6),
         (0.795, 0.49, 0.99, 0.70, 14.8, 5.7, 1.6), (0.625, 0.70, 0.78, 1.0, 16.9, 12.9, 1.4)]
# district: (x, z, width) of its standing banner: inside the loop, where the street camera looks from the road
BANNER_SPOT = {"Northgate": (-13.4, 6.2, 4.2), "Harborline": (13.2, 6.0, 4.0),
               "Southside": (-12.6, -5.6, 4.4), "Midtown": (9.9, -6.0, 4.2)}


def painted_board():
    return str(_g("BOARD_MAT_NAME") or "").startswith(("board_mat_v04", "board_mat_v05"))


def _build_banners():
    town = _g("town_root")
    if town is None or not painted_board():
        return
    spots = BANNER_SPOT
    if str(_g("BOARD_MAT_NAME") or "").startswith("board_mat_v05"):       # 0.8.2: at the back of the garden with the district's name
        spots = {"Northgate": (-11.9, 4.75, 5.4), "Harborline": (11.9, 4.75, 5.4), "Southside": (-11.9, -4.95, 5.4), "Midtown": (11.9, -4.95, 5.4)}
    for dist, (x, z, w) in spots.items():
        tx = tex("banner_" + dist.lower())
        if tx is None:
            continue
        h = w / tx[1]
        for sx in (-0.40, 0.40):                               # two short posts
            Entity(parent=town, model="cube", position=(x + sx * w, 0.32, z + 0.04), scale=(0.10, 0.66, 0.10),
                   color=color.rgb32(138, 92, 58), unlit=True)
        e = Entity(parent=town, model="quad", texture=tx[0], scale=(w, h), position=(x, 0.14 + h * 0.5, z),
                   rotation_x=28, color=color.white, unlit=True, double_sided=True)
        _ST["banners"].append(e)
    _ST["checks"]["banners"] = len(_ST["banners"])


def _soft_edges(im, frac=0.10):
    """Fade a picture that is cut at its edges, so it does not lie on the lawn like a sheet of paper."""
    from PIL import Image, ImageChops
    w, h = im.size
    ramp = Image.new("L", (w, 1), 255)
    n = max(2, int(w * frac))
    for i in range(n):
        v = int(255 * i / n)
        ramp.putpixel((i, 0), v)
        ramp.putpixel((w - 1 - i, 0), v)
    vr = Image.new("L", (1, h), 255)
    n = max(2, int(h * frac))
    for i in range(n):
        v = int(255 * i / n)
        vr.putpixel((0, i), v)
        vr.putpixel((0, h - 1 - i), v)
    m = ImageChops.multiply(ramp.resize((w, h)), vr.resize((w, h)))
    out = im.copy()
    out.putalpha(ImageChops.multiply(im.getchannel("A"), m))
    return out


def snow_mask_boxes():
    """Boxes (x0, z0, x1, z1) the snow keeps clear of: every lot, every painted name, the four district names."""
    out = []
    for sp in ((_g("LOTS074") or {}).get("lots") or {}).values():
        x, _y, z = sp["xyz"]
        s = 1.40 * float(sp.get("scale", 1.0))
        out.append((x - s, z - s, x + s, z + s))
        if sp.get("label_xz"):
            lx, lz = sp["label_xz"]
            hx, hz = sp.get("label_half") or (1.2, 0.3)
            out.append((lx - hx - 0.28, lz - hz - 0.24, lx + hx + 0.28, lz + hz + 0.24))
    names = ((-12.6, 2.95, 3.1), (12.6, 2.95, 3.1), (-12.6, -3.45, 2.8), (14.0, -3.25, 2.5), (0.0, -5.35, 2.5))
    if str(_g("BOARD_MAT_NAME") or "").startswith("board_mat_v05"):
        names = ((-11.9, 4.0, 2.6), (11.9, 4.0, 2.6), (-11.9, -5.7, 2.6), (11.9, -5.7, 2.6), (0.0, -5.35, 2.5))
    for cx, cz, hw in names:
        out.append((cx - hw, cz - 0.55, cx + hw, cz + 0.55))
    return out


def _snow_pil():
    from PIL import Image, ImageDraw, ImageFilter, ImageChops
    im = pil("scene_snow")
    if im is None:
        return None
    W, H = 1720, 1110
    im = im.resize((W, H), Image.BILINEAR)
    m = Image.new("L", (W, H), 255)
    d = ImageDraw.Draw(m)
    for x0, z0, x1, z1 in snow_mask_boxes():
        d.rounded_rectangle(((x0 / MAT_W + 0.5) * W, (0.5 - z1 / MAT_D) * H, (x1 / MAT_W + 0.5) * W, (0.5 - z0 / MAT_D) * H),
                            radius=16, fill=0)
    m = m.filter(ImageFilter.GaussianBlur(4))
    im.putalpha(ImageChops.multiply(im.getchannel("A"), m))
    return im


def _make_scene(fn):
    """The entities of one scene, made the first week it shows."""
    town = _g("town_root")
    spot = SCENE_SPOT.get(fn)
    if town is None or not spot:
        return []
    ents = []
    if spot[0] == "scene_boats" and str(_g("BOARD_MAT_NAME") or "").startswith("board_mat_v05"):
        return []                                                  # 0.8.2: no bay on the new ground, so no boats on the grass
    if spot[0] == "scene_boats":
        im = pil("scene_boats")
        if im is None:
            return []
        for i, (l, t, r, b, x, z, w) in enumerate(BOATS):
            cut = im.crop((int(l * im.width), int(t * im.height), int(r * im.width), int(b * im.height)))
            tx = _made(f"boat{i}", lambda c=cut: _soft_edges(c, 0.08))
            if tx is None:
                continue
            e = Entity(parent=town, model="quad", texture=tx[0], scale=(w, w / tx[1]), position=(x, 0.012 + i * 0.002, z),
                       rotation_x=90, color=color.white, unlit=True)
            _ST["boats"].append((e, x, z, i))
            ents.append(e)
    elif spot[0] == "scene_snow":
        tx = _made("snow", _snow_pil)
        if tx is not None:
            ents.append(Entity(parent=town, model="quad", texture=tx[0], scale=(MAT_W, MAT_D), position=(0, 0.008, 0),
                               rotation_x=90, color=color.white, unlit=True))
    else:
        nm = spot[0]
        tx = _made("flat_" + nm, lambda: _soft_edges(pil(nm), 0.10) if nm == "scene_parade" else pil(nm)) if pil(nm) else None
        for x, z, w, dpt in (spot[1:] if tx is not None else ()):
            ents.append(Entity(parent=town, model="quad", texture=tx[0], scale=(w, dpt), position=(x, 0.016, z),
                               rotation_x=90, color=color.white, unlit=True))
    return ents


def _scene_list():
    if "list" not in _ST["scenes"]:
        try:
            with open(os.path.join(HERE, "art", "board_kawaii", "town", "town_scenes.json"), encoding="utf-8") as f:
                _ST["scenes"]["list"] = json.load(f).get("scenes") or []
        except Exception:
            _ST["scenes"]["list"] = []
        _ST["scenes"]["ents"] = {}
    return _ST["scenes"]["list"]


def show_scenes(week, only=None):
    """Turn the week's scenes on and the others off. only: names to force on (pictures and tests)."""
    import grindline_ui073 as u3
    on_now = []
    for sc in _scene_list():
        fn = str(sc.get("file", ""))
        on = (fn in only) if only is not None else u3._scene_on(sc, week)
        ents = _ST["scenes"]["ents"].get(fn)
        if on and ents is None:
            ents = _ST["scenes"]["ents"][fn] = _make_scene(fn)
        for e in ents or []:
            e.enabled = on
        if on:
            on_now.append(fn)
    _ST["checks"]["scenes_on"] = on_now
    return on_now


MAT_ORDER = ("snow", "parade", "fair", "park", "market", "boats")      # when two fall together the rarer wins (Dexter)


def mat_file(name):
    v5 = str(_g("BOARD_MAT_NAME") or "").startswith("board_mat_v05")       # 0.8.2 (Michael): the same ground all year; only snow changes it
    fp = os.path.join(HERE, "art", "board_kawaii", f"board_mat_v0{5 if v5 else 4}_{name}.jpg")
    return fp if os.path.isfile(fp) else None


def pick_mat(week):
    """The painted board of the week (Dexter's six, the same ground and lots with a town scene round them), or ""."""
    import grindline_ui073 as u3
    gp = _g("gp")
    sea = gp.seasons_on() if gp is not None and hasattr(gp, "seasons_on") else None
    if sea is not None and str(_g("BOARD_MAT_NAME") or "").startswith("board_mat_v05"):     # 0.8.3: a ground for each season
        n = {"season_winter": "snow", "season_autumn": "autumn", "season_spring": "spring"}.get(sea.key(week or 1), "")
        return n if n and mat_file(n) else ""
    on = {str(sc.get("file", "")).replace("town_scene_", "").replace(".png", "") for sc in _scene_list() if u3._scene_on(sc, week)}
    return next((n for n in MAT_ORDER if n in on and mat_file(n)), "")


def _want_mat(name):
    """Read the picture beside the game (it is large), then hang it from the main thread."""
    ent = _g("board_mat_ent")
    if ent is None:
        return
    st = _ST.setdefault("mat", {"plain": ent.texture, "now": "", "want": "", "im": None})
    if name == st["want"]:
        return
    st["want"], st["im"] = name, None
    if not name:
        return

    def _read(n=name):
        try:
            from PIL import Image
            im = Image.open(mat_file(n)).convert("RGBA")
            im.load()
            if st["want"] == n:
                st["im"] = (n, im)
        except Exception as exc:
            print("[art0717] board of the week:", repr(exc))
    import threading
    threading.Thread(target=_read, daemon=True).start()


def _finish_mat():
    st = _ST.get("mat")
    if not st or st["now"] == st["want"]:
        return
    ent = _g("board_mat_ent")
    if not st["want"]:
        ent.texture, st["now"] = st["plain"], ""
    elif st["im"] is not None and st["im"][0] == st["want"]:
        from ursina import Texture
        tx = Texture(st["im"][1])
        try:
            tx.filtering = "mipmap"
        except Exception:
            tx.filtering = "bilinear"
        ent.texture, st["now"], st["im"] = tx, st["want"], None
    _ST["checks"]["board_of_the_week"] = st["now"] or "plain"


def _step_board():
    wk = (_g("LATEST_STATE") or {}).get("week")
    sea = _g("gp").seasons_on() if hasattr(_g("gp"), "seasons_on") else None       # 0.8.3: the ground turns with the season, also when a season of play begins or is opened
    now_ = (wk, sea.key(wk or 1) if sea is not None else "")
    if now_ != _ST["week"]:
        _ST["week"] = now_
        if painted_board():
            pick = pick_mat(wk)
            show_scenes(wk, only=[] if pick else None)          # the whole board carries the scene, so no loose pictures on it
            _want_mat(pick)
    _finish_mat()
    import math
    now = _t.time()
    for e, x, z, i in _ST["boats"]:
        if e.enabled:
            e.x = x + math.sin(now * 0.45 + i * 1.7) * 0.10
            e.z = z + math.sin(now * 0.8 + i) * 0.04
    mini = bool((_g("CAM") or {}).get("mini"))
    if mini != _ST["mini"]:
        _ST["mini"] = mini
        u4 = _g("_UI074")
        ro = (getattr(u4, "_ST", None) or {}).get("roster") or {}
        if u4 is not None and ro.get("root") is not None:
            if mini and not ro.get("folded"):
                _ST["refold"] = True
                u4._toggle_roster(False)
            elif not mini and _ST.pop("refold", False) and ro.get("folded"):
                u4._toggle_roster(True)


def _wrap_district_sign():
    """The welcome sign that slides in when you walk into a district: the painted banner over the name."""
    u4 = _g("_UI074")
    d = (getattr(u4, "_ST", None) or {}).get("district") or {}
    root = d.get("root")
    if root is None or tex("banner_midtown") is None:
        return
    w, h = 0.52, 0.130
    for e in list(root.children):
        e.y -= 0.105
    ban = Entity(parent=root, model="quad", scale=(w, h), position=(d["x"], 0.258, -0.02), color=color.white, unlit=True)
    _ST["sign_banner"] = ban
    orig = u4._show_district

    def _show(name):
        tx = tex("banner_" + str(name).lower())
        ban.enabled = tx is not None
        if tx is not None:
            ban.texture = tx[0]
        orig(name)
        d["title"].color = _rgb(INK)
    u4._show_district = _show


# --------------------------------------------------------------------------------------------------
# HUD: status badges, overtime ring, portraits, property toasts
# --------------------------------------------------------------------------------------------------
def seat_status(q):
    """The badges a seat shows, worst first: audit, burnout, hangry, grudge, protected."""
    out = []
    hand = [c.get("id") for c in (getattr(q, "hand", None) or []) if isinstance(c, dict) and c.get("type") == "clutter"]
    if getattr(q, "audit_locked", False):
        out.append("badge_audit")
    if "burnout" in hand:
        out.append("badge_burnout")
    if "hangry" in hand:
        out.append("badge_hangry")
    gp = _g("gp")
    gr = getattr(getattr(gp, "G076", None), "grudges", None)
    try:
        if gr is not None and not getattr(q, "human", False) and gr.badge(q):
            out.append("grudge")
    except Exception:
        pass
    try:
        s62 = _g("SYS62") or getattr(gp, "SYS062", None) or getattr(gp, "SYS", None)
        if s62 is not None and s62.S(q).get("policies"):
            out.append("badge_protected")
    except Exception:
        pass
    return out


def _step_badges():
    u4 = _g("_UI074")
    ro = (getattr(u4, "_ST", None) or {}).get("roster") or {}
    root = ro.get("root")
    if root is None:
        return
    seats = {u4._seat_key(q): q for q in u4._players()}
    for row in ro.get("rows") or []:
        who = row["who"]
        q = seats.get(who)
        show = [n for n in (seat_status(q) if q is not None else []) if tex(n) is not None][:4]
        cell = _ST["badges"].setdefault(who, {"ents": [], "sig": None})
        folded = bool(ro.get("folded"))
        sig = (tuple(show), folded, round(float(row["bg"].y), 4), round(float(row["bg"].x), 4), bool(row["bg"].enabled))
        if sig == cell["sig"]:
            continue
        cell["sig"] = sig
        if not row["bg"].enabled or folded:
            show = []
        while len(cell["ents"]) < len(show):
            cell["ents"].append(Entity(parent=root, model="quad", scale=(0.026, 0.026), color=color.white, unlit=True))
        right = row["bg"].x + row["bg"].scale_x * 0.5 - 0.034
        for i, e in enumerate(cell["ents"]):
            e.enabled = i < len(show)
            if e.enabled:
                e.texture = tex(show[i])[0]
                e.position = (right - i * 0.028, row["name"].y, -0.015)
        if show:
            _ST["checks"].setdefault("badges_shown", {})[who] = show


def _step_ring():
    ic, ot = _g("hrs_icon"), _g("hrs_ot")
    if ic is None or ot is None:
        return
    gh, dv = _g("hrs_ghost"), _g("hrs_divider")
    over = float(ot.scale_x) > 0.0016
    if not over and gh is not None and dv is not None and gh.enabled:
        over = float(gh.x) + float(gh.scale_x) > float(dv.x) + 0.001
    if _ST["ring"] is None:
        if not over or tex("ot_ring") is None:
            return
        _ST["ring"] = Entity(parent=ic.parent, model="quad", texture=tex("ot_ring")[0], scale=(0.040, 0.040),
                             color=color.white, unlit=True)
    r = _ST["ring"]
    if r.enabled != over:
        r.enabled = over
    if over:
        r.position = (ic.x, ic.y, ic.z - 0.004)
        _ST["checks"]["ot_ring"] = True


def _badge_textures():
    """The badge over a standee was looked for under an old name; the painted ones go in when they are here."""
    bt = _g("BADGE_TEX")
    if bt is None:
        return
    for k in ("burnout", "hangry", "audit"):
        tx = tex("badge_" + k)
        if tx is not None:
            bt[k] = tx[0]
    for st in (_g("standees") or {}).values():
        if hasattr(st, "badge"):
            st.badge.scale = (0.34, 0.34)
            st.badge.origin = (0, -0.18)                       # clear of the name tag


def _portraits():
    u10 = _g("_UI0710")
    por = (getattr(u10, "_ST", None) or {}).get("portrait")
    if por is None:
        return
    for who in ("Tanner Vance", "Sloane Mercer", "Devon Cho"):
        tx = tex("portrait_" + who.split()[0].lower())
        if tx is not None:
            por[who] = tx[0]


def _card_back():
    """The draw pile beside the hand: it was hidden because its picture was looked for under an old name."""
    pile = _g("deck_back_pile")
    if pile is None or _g("CARD_BACK_TEX") is not None:
        return
    tx = tex("card_back")
    if tx is not None:
        _G["CARD_BACK_TEX"] = tx[0]
        pile.texture = tx[0]
        pile.scale = (0.080 * tx[1], 0.080)


TOAST_ICON = {"rent": "icon_rent", "bonus": "icon_rent", "repair": "icon_repair", "maintain": "icon_repair",
              "bill": "icon_tax", "forced_sale": "icon_market_down"}


def toast_icon(text, events):
    """The icon for a property message, or None. events: this week's records, all seats."""
    for ev in events:
        if ev.get("type") != "property" or not ev.get("caption"):
            continue
        cap = str(ev["caption"]).replace("!", ".")
        if text[:60] and cap[:60] == text[:60]:
            k = ev.get("kind")
            if k == "town":
                m = float(ev.get("market") or 1.0)
                return "icon_market_up" if m > 1.0 else ("icon_market_down" if m < 1.0 else None)
            return TOAST_ICON.get(k)
    return None


def _step_toast():
    root, txt = _g("toast_root"), _g("toast_txt")
    if root is None or txt is None or not root.enabled:
        return
    s = str(txt.text)
    if s == _ST["toast_for"]:
        return
    _ST["toast_for"] = s
    gp = _g("gp")
    evs = [e for l in ((getattr(gp, "PLAY", {}) or {}).get("week_events") or {}).values() for e in list(l)]
    nm = toast_icon(s, evs)
    tx = tex(nm) if nm else None
    if _ST["toast"] is None:
        if tx is None:
            return
        _ST["toast"] = Entity(parent=root, model="quad", color=color.white, unlit=True)
    e = _ST["toast"]
    e.enabled = tx is not None
    if tx is not None:
        e.texture = tx[0]
        w = _tw(s, float(txt.scale_x))
        e.scale = (0.044 * tx[1], 0.044)
        e.position = (txt.x - w * 0.5 - 0.034, txt.y, -0.02)
        _ST["checks"]["toast_icon"] = nm


# --------------------------------------------------------------------------------------------------
# The Herald
# --------------------------------------------------------------------------------------------------
def _nine(im, box, out, m):
    """Crop box from im and grow it to size out: the corners of m pixels stay as painted, the edges repeat."""
    from PIL import Image
    c = im.crop(box)
    w, h = c.size
    W, H = out
    res = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    xs, ys = (0, m, w - m, w), (0, m, h - m, h)
    XS, YS = (0, m, W - m, W), (0, m, H - m, H)
    for i in range(3):
        for j in range(3):
            if i == 1 and j == 1:
                continue                                       # the middle stays clear: the page's own paper shows
            p = c.crop((xs[i], ys[j], xs[i + 1], ys[j + 1]))
            for x in range(XS[i], XS[i + 1], p.width):
                for y in range(YS[j], YS[j + 1], p.height):
                    res.paste(p.crop((0, 0, min(p.width, XS[i + 1] - x), min(p.height, YS[j + 1] - y))), (x, y))
    return res


def herald_page_pil():
    """The painted page, with its boxes moved to where our words go: the picture box and the thin column rules are
    lifted off, the In Brief box grows over the right column, the coupon box runs along the foot."""
    from PIL import Image, ImageDraw
    src = pil("herald_page")
    if src is None:
        return None
    im = src.convert("RGBA").resize((1120, 630), Image.LANCZOS)
    page = im.copy()
    clean = im.crop((300, 160, 548, 600))                        # bare paper between the picture box and the first rule
    for x in range(26, 1096, 248):
        page.paste(clean.crop((0, 0, min(248, 1096 - x), 440)), (x, 160))
    ribbon = im.crop((954, 162, 1062, 191))
    bare = im.copy()
    edge = im.crop((938, 160, 952, 195))
    for x in range(950, 1068, 14):
        bare.paste(edge.crop((0, 0, min(14, 1068 - x), 35)), (x, 160))
    page.alpha_composite(_nine(bare, (928, 172, 1090, 352), (352, 330), 16), (738, 172))
    page.paste(ribbon, (738 + 176 - 54, 162))
    page.alpha_composite(_nine(im, (928, 518, 1090, 599), (1058, 76), 10), (32, 518))
    ImageDraw.Draw(page).line([(722, 176), (722, 500)], fill=(150, 130, 112, 255), width=1)
    return page


def _photo_tex(cat):
    from PIL import Image
    key = {"market": "herald_stocks", "weather_city": "herald_weather"}.get(str(cat or ""), "herald_town")
    if pil(key) is None or pil("herald_frame") is None:
        return None

    def make():
        fr = pil("herald_frame")
        out = Image.new("RGBA", fr.size, (0, 0, 0, 0))
        w, h = fr.size
        out.paste((222, 238, 246, 255), (int(w * 0.05), int(h * 0.09), int(w * 0.95), int(h * 0.91)))
        ic = pil(key).copy()
        ic.thumbnail((int(w * 0.8), int(h * 0.70)))
        out.alpha_composite(ic, ((w - ic.width) // 2, (h - ic.height) // 2))
        out.alpha_composite(fr)
        return out
    return _made("photo_" + key, make)


def _wrap_herald():
    if pil("herald_page") is None:
        return
    u10 = _g("_UI0710")
    old_page = u10._newspaper_pil

    def _page():
        if "page0717" not in _ST["pil"]:
            try:
                _ST["pil"]["page0717"] = herald_page_pil()
            except Exception as exc:
                print(f"[grindline_art0717] herald page: {exc}")
                _ST["pil"]["page0717"] = None
        return _ST["pil"]["page0717"] or old_page()
    u10._newspaper_pil = _page
    orig = _G["open_herald_paper_ui"]

    def open_herald_paper_ui(week, entries, *a, **k):
        res = orig(week, entries, *a, **k)
        root = _g("herald_paper_root")
        if root is None or not root.enabled or _page() is None:
            return res
        try:
            _lay_out_herald(week, entries)
        except Exception as exc:
            print(f"[grindline_art0717] herald layout: {exc}")
        return res
    open_herald_paper_ui._ui0710 = True
    _G["open_herald_paper_ui"] = open_herald_paper_ui


def _lay_out_herald(week, entries):
    u10 = _g("_UI0710")
    st = u10._ST
    dx = u10.HERALD_DX
    ink = _rgb(INK)
    entries = entries or (_g("LATEST_STATE") or {}).get("herald_entries") or []
    lead = entries[0] if entries else {}
    _g("herald_mast_txt").text = ""                             # painted on the page
    st["herald_brief_head"].enabled = False

    def put(name, x, y, sc, s=None, width=None, lines=None):
        e = _g(name) if isinstance(name, str) else name
        if s is not None:
            e.text = chr(10).join(_wrap_w(s, width, sc)[:lines or 99])
        e.position, e.scale, e.color = (x, y, -0.02), sc, ink
        return e
    left = dx - 0.520
    ed = put("herald_edition_txt", dx, 0.200, 0.62)
    ed.origin = (0, 0)
    cat = _g("herald_cat_txt")
    cat.position, cat.scale, cat.color = (left, 0.160, -0.02), 0.62, _rgb(BROWN)
    h_ls, h_sc = _fit_lines(lead.get("headline", ""), 0.66, 2, 1.06, 0.80)
    put("herald_head_txt", left, 0.130, h_sc, chr(10).join(h_ls), 9.0)
    _g("herald_head_txt").text = chr(10).join(h_ls)
    ph = st["herald_photo"]
    tx = _photo_tex(lead.get("category"))
    if tx is not None:
        ph.texture = tx[0]
        ph.scale = (0.284, 0.284 / tx[1])
    else:
        ph.scale = (0.20, 0.135)
    ph.position = (left + 0.142, -0.032, -0.01)
    tx0 = left + 0.300
    put("herald_dek_txt", tx0, 0.044, 0.74, lead.get("dek", ""), 0.36, 4)
    n = _g("herald_dek_txt").text.count(chr(10)) + 1
    eff = _g("herald_eff_txt")
    s = " ".join(str(eff.raw_text if hasattr(eff, "raw_text") else eff.text).split())
    # 0.8.0: what changed has the wide box to itself; what helps, or what helped, sits under the story
    w_ls, w_sc = _fit_lines(s, 0.98, 2, 0.80, 0.60)
    put(eff, left + 0.022, -0.200 if len(w_ls) > 1 else -0.212, w_sc, chr(10).join(w_ls), 9.0)
    eff.text = chr(10).join(w_ls)
    sh = _g("herald_shield_txt")
    put(sh, tx0, 0.044 - n * 0.0262 - 0.024, 0.66, " ".join(str(sh.text).split()), 0.36, 5)
    br = st["herald_brief_txt"]
    paras = [" ".join(x.split()) for x in str(br.text).split(chr(10) * 2)]
    out = []
    for p in paras:
        w = _wrap_w(p, 0.300, 0.66)
        if sum(len(o) + 1 for o in out) + len(w) > 11:
            break
        out.append(w)
    br.text = (chr(10) * 2).join(chr(10).join(w) for w in out)
    br.position, br.scale, br.color = (dx + 0.201, 0.120, -0.02), 0.66, ink
    _ST["checks"]["herald_painted"] = True


# --------------------------------------------------------------------------------------------------
# Words that fit
# --------------------------------------------------------------------------------------------------
def _tw(s, scale, bold=False):
    f = _g("text_width_0716")
    if callable(f):
        try:
            return float(f(s, scale, bold))
        except Exception:
            pass
    return len(str(s)) * 0.0122 * scale * (1.12 if bold else 1.0)


def _wrap_w(s, width, scale, bold=False):
    """Wrap by measured width, never by a letter count."""
    lines, cur = [], ""
    for w in str(s or "").split():
        t = (cur + " " + w).strip()
        if cur and _tw(t, scale, bold) > width:
            lines.append(cur)
            cur = w
        else:
            cur = t
    if cur:
        lines.append(cur)
    return lines


def _fit_lines(s, width, n, scale, floor=0.60, bold=False):
    """Lines and scale so the words fill at most n lines. The words are never cut."""
    sc = scale
    while True:
        ls = _wrap_w(s, width, sc, bold)
        if len(ls) <= n or sc <= floor:
            return ls, sc
        sc -= 0.02


def _fill_block(paras, width, height, scale, floor=0.60):
    """The largest size at which every paragraph fits the height; the last paragraph (flavor) goes first if none does."""
    paras = [p for p in paras if p]
    while paras:
        sc = scale
        while sc >= floor - 1e-6:
            ls = [ln for p in paras for ln in _wrap_w(p, width, sc)]
            if len(ls) * 0.0345 * sc <= height:
                return ls, sc
            sc -= 0.02
        if len(paras) == 1:
            return [ln for ln in _wrap_w(paras[0], width, floor)], floor
        paras = paras[:-1]
    return [], floor


# --------------------------------------------------------------------------------------------------
# Picture cards: shops, season length, expansions, homes
# --------------------------------------------------------------------------------------------------
PICTURE_MENUS = {"desk_shop", "title_mode", "title_expansions", "desk_home"}
STORE_ART = {"Corner Bodega": "store_corner_bodega", "Pawn & Refurb": "store_pawn_refurb", "Auto & Tech": "store_auto_tech",
             "The Boardwalk": "store_boardwalk", "g": "store_gear_big_buys", "h": "move_house"}
HOME_ROOM = {"walkup": "home_studio", "studio": "home_flat", "condo": "home_flat", "loft": "home_penthouse"}
# where each furnishing stands in each room: (centre x, foot y, height) as fractions of the picture, back to front
ROOM_SPOTS = {
    "home_studio": {"diploma": (0.375, 0.42, 0.15), "trophy": (0.735, 0.44, 0.13), "tv": (0.545, 0.60, 0.21), "plants": (0.245, 0.62, 0.17),
                    "espresso": (0.425, 0.63, 0.22), "chair": (0.70, 0.78, 0.26), "couch": (0.47, 0.83, 0.21), "tablet": (0.585, 0.86, 0.14)},
    "home_flat": {"diploma": (0.224, 0.53, 0.17), "trophy": (0.865, 0.54, 0.14), "plants": (0.255, 0.86, 0.25), "tablet": (0.385, 0.735, 0.14),
                  "tv": (0.40, 0.885, 0.26), "espresso": (0.795, 0.87, 0.32), "couch": (0.58, 0.95, 0.27), "chair": (0.90, 0.95, 0.34)},
    "home_penthouse": {"diploma": (0.225, 0.52, 0.16), "trophy": (0.80, 0.80, 0.13), "plants": (0.235, 0.88, 0.25), "tablet": (0.655, 0.80, 0.13),
                       "tv": (0.40, 0.87, 0.27), "espresso": (0.775, 0.885, 0.32), "couch": (0.58, 0.945, 0.27), "chair": (0.885, 0.93, 0.34)},
}
FURNITURE_NAME = {"espresso": "espresso bar", "tv": "TV", "chair": "desk chair", "tablet": "tablet", "plants": "plants",
                  "diploma": "diploma", "trophy": "trophy shelf", "couch": "couch"}


def furniture_for(p, data=None):
    """What stands in your home, from what you own. Looks only.
    espresso bar: Espresso Rig. TV: Smart Home Hub. desk chair: Dual-Monitor Rig. tablet: Smart Planner or
    Refurbished Laptop. plants: Hobby Starter Kit. diploma: a finished credential track. trophy shelf: tier 4 or
    more. couch: any home above the Walk-Up."""
    gear = set(getattr(p, "gear", {}) or {})
    cards = set()
    for pile in ("hand", "deck", "draw", "draw_pile", "discard", "discard_pile", "in_play"):
        for c in getattr(p, pile, None) or []:
            if isinstance(c, dict):
                cards.add(str(c.get("id") or ""))
                cards.add(str(c.get("item_id") or ""))
    up = getattr(p, "upgrades", None)
    if isinstance(up, (dict, set, list, tuple)):
        cards |= {str(x.get("id") if isinstance(x, dict) else x) for x in up}
    out = []
    if int(getattr(p, "housing_idx", 0) or 0) > 0:
        out.append("couch")
    if "espresso" in gear:
        out.append("espresso")
    if "smarthome" in gear:
        out.append("tv")
    if "monitors" in gear:
        out.append("chair")
    if cards & {"smart_planner", "refurb_laptop"}:
        out.append("tablet")
    if "side_quest_kit" in cards:
        out.append("plants")
    if getattr(p, "completed_tracks", None):
        out.append("diploma")
    if int(getattr(p, "tier", 1) or 1) >= 4:
        out.append("trophy")
    return out


def home_pil(room, items):
    base = pil(room)
    if base is None:
        return None
    im = base.copy()
    if room == "home_studio":                                  # this one floats on wide cream margins
        im = im.crop((int(im.width * 0.06), 0, int(im.width * 0.94), im.height))
    spots = ROOM_SPOTS[room]
    for it in [k for k in spots if k in items]:
        pr = pil("prop_" + it)
        if pr is None:
            continue
        cx, foot, h = spots[it]
        ph = max(8, int(h * im.height))
        q = pr.resize((max(8, int(pr.width * ph / pr.height)), ph))
        im.alpha_composite(q, (max(0, min(im.width - q.width, int(cx * im.width - q.width / 2))),
                               max(0, min(im.height - q.height, int(foot * im.height - q.height)))))
    return im


def home_tex(home_id, items):
    room = HOME_ROOM.get(home_id, "home_studio")
    if pil(room) is None:
        return None
    return _made(f"{room}:{','.join(sorted(items))}", lambda: home_pil(room, items))


def option_picture(menu, o):
    """The picture for one option of a picture-card window, or None."""
    mid, k = str(menu.get("id") or ""), str(o.get("key", ""))
    if mid == "desk_shop":
        nm = STORE_ART.get(str(o.get("shop") or "")) or STORE_ART.get(k)
        return tex(nm) if nm else None
    if mid == "title_mode":
        return tex("season_" + k) if ("season_" + k) in ART else None
    if mid == "title_expansions":
        s = (k + " " + str(o.get("label") or "")).lower()
        if "family" in s:
            return tex("family_table")
        if "night" in s:
            return tex("expansion_nightmarket")
        return None
    if mid == "desk_home":
        gp = _g("gp")
        me = (getattr(gp, "PLAY", {}) or {}).get("me")
        homes = ((getattr(gp, "PLAY", {}) or {}).get("data") or _g("DATA") or {}).get("housing") or []
        if k == "bl":
            return home_tex("loft", [])
        if k.startswith("m") and k[1:].isdigit() and int(k[1:]) < len(homes):
            i = int(k[1:])
            here = me is not None and i == int(getattr(me, "housing_idx", 0) or 0)
            return home_tex(homes[i]["id"], furniture_for(me) if here else [])
    return None


def open_picture_window(menu):
    """One window for the four menus above. Same options, keys and Enter as grindline_ui074._open_card_window."""
    g = _G
    u4 = g["_UI074"]
    mid = str(menu.get("id") or "")
    cards, bottom, leave = u4._card_groups(menu)
    n = len(cards)
    if n == 0 or n > 9 or any(c["group"] for c in cards):
        return False
    pics = [option_picture(menu, c["subs"][0]) for c in cards]
    if sum(p is not None for p in pics) * 2 < n:
        return False                                           # most pictures missing: keep the old window
    nb = g["_no_bang"]
    g["clear_modal_ui"]()
    LS = g["LATEST_STATE"]
    LS["waiting_modal"], LS["heart_text_active"], LS["num_input_buf"] = True, False, ""
    g["modal_title"].text = g["modal_body"].text = ""
    ink, red, brown = _rgb(INK), _rgb(RED), _rgb(BROWN)
    box, txt = g["_add_modal_box"], g["_add_modal_txt"]
    W, H = 1.56, 0.88
    box(W, H, 0.0, 0.0, z=0.018, fill=color.white, tex=(g.get("UI_KIT_TEX") or {}).get("panel_large"))
    left = -0.655
    clerk = {"desk_shop": "clerk_shop"}.get(mid)
    if clerk and tex(clerk) is not None:
        g["modal_btns"].append(_quad(g["modal_root"], tex(clerk), 0.118, left + 0.055, 0.331, -0.01))
        left += 0.135
    txt(nb(menu.get("title") or ""), left, 0.352, scale=0.84, origin=(-0.5, 0), col=ink, bold=True, colorize=False)
    me = g["gp"].PLAY.get("me") if g.get("gp") else None
    sub = nb(menu.get("subtitle") or "")
    if me is not None and not mid.startswith("title_"):
        sub = sub.split(" Cash:")[0].rstrip()
        txt(f"Cash {g['_fmt_money'](me.cash)}", 0.655, 0.352, scale=0.74, origin=(0.5, 0), col=brown, bold=True, colorize=False)
    ls, sc = _fit_lines(sub, 0.655 - left, 1, 0.64)
    txt(chr(10).join(ls[:2]), left, 0.312, scale=sc, origin=(-0.5, 0.5 if len(ls) > 1 else 0), col=ink)
    gx, gw = 0.0, 1.36
    if mid == "desk_home" and me is not None:
        # your own home stands large on the left, with what you own in it; the homes you can move to are the cards
        k_here = f"m{int(getattr(me, 'housing_idx', 0) or 0)}"
        here = next((i for i, c in enumerate(cards) if str(c["subs"][0].get("key", "")) == k_here), None)
        if here is not None and pics[here] is not None and n > 1:
            o = cards.pop(here)["subs"][0]
            pic = pics.pop(here)
            n -= 1
            pw = 0.55
            px, ptop = -0.68 + pw * 0.5, 0.268
            box(pw + 0.008, 0.576, px, ptop - 0.284, z=0.006, fill=_rgb((112, 84, 60)))
            box(pw, 0.568, px, ptop - 0.284, z=0.004, fill=color.rgb32(255, 247, 226))
            hh = (pw - 0.024) / pic[1]
            g["modal_btns"].append(Entity(parent=g["modal_root"], model="quad", texture=pic[0], scale=(pw - 0.024, hh),
                                          position=(px, ptop - 0.014 - hh * 0.5, -0.005), color=color.white, unlit=True))
            lx, y = -0.68 + 0.018, ptop - 0.014 - hh - 0.030
            ls, sc = _fit_lines("You live here: " + nb(str(o.get("label", ""))), pw - 0.036, 1, 0.78, 0.60, bold=True)
            txt(chr(10).join(ls), lx, y, scale=sc, origin=(-0.5, 0), col=ink, bold=True, colorize=False)
            txt(str(o.get("cost") or ""), lx, y - 0.034, scale=0.70, origin=(-0.5, 0), col=brown, bold=True, colorize=False)
            own = [FURNITURE_NAME[k] for k in furniture_for(me)]
            say = nb(str(o.get("effect") or "")) + ". " + (("In your home: " + ", ".join(own) + ".") if own else
                                                          "Buy an Espresso Rig, monitors or a Smart Home Hub, and they show up in this room.")
            ls, sc = _fill_block([say], pw - 0.036, y - 0.056 - (ptop - 0.556), 0.70)
            txt(chr(10).join(ls), lx, y - 0.056, scale=sc, origin=(-0.5, 0.5), col=ink)
            gx, gw = 0.285, 0.79
    cols = 2 if n <= 4 else 3
    rows = -(-n // cols)
    gap, top, bot = 0.020, 0.268, -0.300
    cw = (gw - gap * (cols - 1)) / cols
    ch = min(0.300, (top - bot - gap * (rows - 1)) / rows)
    y_top = (top + bot) * 0.5 + (rows * ch + (rows - 1) * gap) * 0.5
    tok_map, first = {}, None
    for i, card in enumerate(cards):
        r, c = divmod(i, cols)
        in_row = min(cols, n - r * cols)
        cx = gx + (c - (in_row - 1) * 0.5) * (cw + gap)
        cy = y_top - ch * 0.5 - r * (ch + gap)
        o = card["subs"][0]
        tok, dis = str(o.get("key", "")), bool(o.get("disabled"))
        box(cw + 0.008, ch + 0.008, cx, cy, z=0.006, fill=_rgb((112, 84, 60)))
        fill = color.rgb32(236, 232, 226) if dis else color.rgb32(255, 251, 240)
        b = Button(text="", parent=g["modal_root"], model="quad", scale=(cw, ch), position=(cx, cy, 0.004), color=fill,
                   highlight_color=fill if dis else color.rgb32(255, 240, 200))
        if dis:
            b.on_click = Func(g["show_action_toast"], nb(o.get("disabled_reason") or "Not available right now"), 2.2)
        else:
            b.on_click = Func(g["answer_modal"], tok)
            tok_map[tok.lower()] = tok
            first = first or tok
        g["modal_btns"].append(b)
        acc = u4.CARD_ACCENT.get(o.get("category") or "", (150, 170, 200))
        box(cw, 0.010, cx, cy + ch * 0.5 - 0.005, z=0.002, fill=color.rgb32(*(acc if not dis else (190, 186, 180))))
        x0, y0 = cx - cw * 0.5 + 0.016, cy + ch * 0.5 - 0.022
        pic = pics[i]
        wide = cw > 0.60                                       # two across: all the words stand beside a larger picture
        ph = ch - 0.044 if wide else min(0.150, ch * (0.54 if cw > 0.42 else 0.42))
        pw = 0.0
        if pic is not None:
            pw = min(ph * pic[1], cw * 0.48)
            hh = pw / pic[1]
            g["modal_btns"].append(Entity(parent=g["modal_root"], model="quad", texture=pic[0], scale=(pw, hh),
                                          position=(x0 + pw * 0.5, y0 - ph * 0.5, -0.005), color=color.white, unlit=True))
            if dis and tex("stamp_locked") is not None and "already" not in str(o.get("disabled_reason") or "").lower() \
                    and "own" not in str(o.get("disabled_reason") or "").lower():
                g["modal_btns"].append(_quad(g["modal_root"], tex("stamp_locked"), 0.062, x0 + pw - 0.022, y0 - ph + 0.028, -0.012))
        tx = x0 + pw + (0.014 if pic is not None else 0.0)
        tw = cx + cw * 0.5 - 0.012 - tx
        t_ls, t_sc = _fit_lines(nb(str(o.get("label", ""))), tw, 2, 0.80, 0.62, bold=True)
        y = y0 - 0.002
        txt(chr(10).join(t_ls), tx, y, scale=t_sc, origin=(-0.5, 0.5), col=ink, bold=True, colorize=False)
        y -= 0.034 * t_sc * len(t_ls) + 0.014
        cost = str(o.get("cost") or "")
        if cost and cost != "None":
            c_ls, c_sc = _fit_lines(cost, tw, 2, 0.70, 0.62, bold=True)
            txt(chr(10).join(c_ls), tx, y, scale=c_sc, origin=(-0.5, 0.5), col=brown, bold=True, colorize=False)
            y -= 0.034 * c_sc * len(c_ls) + 0.010
        body = nb(str(o.get("effect") or ""))
        det = nb(str(o.get("detail") or ""))
        if det and det != body:
            body = (body + " " + det).strip()
        reason = nb(str(o.get("disabled_reason") or "")) if dis else ""
        by = y if wide else y0 - ph - 0.012
        bx0, bwid = (tx, tw) if wide else (x0, cw - 0.030)
        floor_y = cy - ch * 0.5 + (0.038 if reason else 0.012)
        flav = nb(str(o.get("flavor") or ""))
        b_ls, b_sc = _fill_block([body, flav], bwid, by - floor_y, 0.76 if wide else 0.70)
        txt(chr(10).join(b_ls), bx0, by, scale=b_sc, origin=(-0.5, 0.5), col=ink)
        if reason:
            txt(_fit_lines(reason, cw - 0.03, 1, 0.64)[0][0], x0, cy - ch * 0.5 + 0.022, scale=0.62, origin=(-0.5, 0), col=red,
                bold=True, colorize=False)
    bots = list(bottom) + ([leave] if leave else [])
    if bots:
        bw = min(0.42, (1.34 - 0.02 * (len(bots) - 1)) / len(bots))
        for j, o in enumerate(bots):
            bx = (j - (len(bots) - 1) * 0.5) * (bw + 0.02)
            tok = str(o.get("key", ""))
            lab = o.get("button_label") or o.get("label") or "Close"
            if o is not leave and o.get("effect") and not o.get("primary"):
                lab = f"{o.get('label', '')} · {o.get('effect')}"
            g["_add_modal_btn"](lab, tok, bx, -0.352, bw, 0.058, disabled=bool(o.get("disabled")),
                                reason=o.get("disabled_reason") or "", primary=bool(o.get("primary")))
            if tok and not o.get("disabled"):
                tok_map[tok.lower()] = tok
    prim = next((str(o.get("key")) for o in bottom if o.get("primary") and not o.get("disabled")), None)
    if prim is not None:
        enter_val = prim
    elif mid == "title_mode":
        enter_val = next((str(o["key"]) for c in cards for o in c["subs"] if o.get("primary")), first)
    else:
        enter_val = "" if leave else None
    if leave:
        tok_map[""] = ""
    LS["modal_tokens"] = list(tok_map.keys())
    LS["modal_meta"] = {"id": mid, "tok_map": tok_map, "enter_val": enter_val, "input_mode": "buttons", "cards": n}
    g["modal_root"].enabled = True
    _ST["checks"].setdefault("picture_windows", []).append(mid)
    return True


# --------------------------------------------------------------------------------------------------
# After a window opens: the clerk, the landing frame, the dice coin, the property icons
# --------------------------------------------------------------------------------------------------
CLERK = {"desk_insurance": "clerk_bank", "desk_stocks": "clerk_bank", "desk_qty": "clerk_bank", "desk_gear": "clerk_shop",
         "shop_visit": "clerk_shop", "shop_haggle_pick": "clerk_shop", "shop_warranty": "clerk_shop",
         "news_counter_shop": "clerk_herald", "nm_barnaby": "clerk_barnaby", "deck_barnaby": "clerk_barnaby",
         "deck_barnaby_rare": "clerk_barnaby", "deck_barnaby_card": "clerk_barnaby", "career_offer": "clerk_career",
         "desk_career": "clerk_career", "role_draft": "clerk_career", "role_retire": "clerk_career",
         "interview_roll": "clerk_career", "deck_change_path": "clerk_career"}


def _rects(skip=None):
    root = _g("modal_root")
    out = []
    for e in _g("modal_btns") or []:
        if e is skip or not getattr(e, "enabled", True):
            continue
        try:
            b = e.getTightBounds(root)
            if b:
                out.append((b[0][0], b[0][1], b[1][0], b[1][1], float(e.z), e))
        except Exception:
            pass
    return out


def free_spot(rects, shell, w, h, spots, pad=0.008):
    """The first of spots (centre x, centre y) where a w by h picture touches nothing and stays in the shell."""
    x0, y0, x1, y1 = shell
    for x, y in spots:
        a = (x - w * 0.5 - pad, y - h * 0.5 - pad, x + w * 0.5 + pad, y + h * 0.5 + pad)
        if a[0] < x0 or a[1] < y0 or a[2] > x1 or a[3] > y1:
            continue
        if all(a[2] <= r[0] or a[0] >= r[2] or a[3] <= r[1] or a[1] >= r[3] for r in rects):
            return x, y
    return None


def _place_free(tx, heights):
    """Put a picture in a clear part of the open window, as large as fits. No clear part, no picture."""
    rs = _rects()
    if not rs:
        return None
    big = max(rs, key=lambda r: (r[2] - r[0]) * (r[3] - r[1]) if (r[2] - r[0]) < 1.7 else 0)
    mx, my = 0.040, 0.036
    shell = (big[0] + mx, big[1] + my, big[2] - mx, big[3] - my)
    rest = [r[:4] for r in rs if r is not big and (r[2] - r[0]) < 1.7]
    for h in heights:
        w = h * tx[1]
        xs = [shell[0] + w * 0.5 + 0.012, shell[2] - w * 0.5 - 0.012]
        ys, y = [], shell[1] + h * 0.5 + 0.010
        while y <= shell[3] - h * 0.5:
            ys.append(y)
            y += 0.02
        pos = free_spot(rest, shell, w, h, [(x, yy) for yy in ys for x in xs])
        if pos:
            e = _quad(_g("modal_root"), tx, h, pos[0], pos[1], -0.006)
            _g("modal_btns").append(e)
            return e
    return None


def _landing_pil():
    from PIL import Image
    im = pil("landing")
    if im is None:
        return None
    w, h = im.size
    W = int(h * 1.52)
    out = Image.new("RGBA", (W, h), (0, 0, 0, 0))
    out.paste((253, 247, 234, 255), (int(h * 0.12), int(h * 0.12), W - int(h * 0.12), int(h * 0.88)))
    c0, b0, b1, c1 = int(w * 0.24), int(w * 0.36), int(w * 0.64), int(w * 0.76)       # corner, bow, corner
    bw = b1 - b0
    x0 = (W - bw) // 2
    pieces = [((0, 0, c0, h), (0, c0)), ((c0, 0, b0, h), (c0, x0)), ((b0, 0, b1, h), (x0, x0 + bw)),
              ((b1, 0, c1, h), (x0 + bw, W - (w - c1))), ((c1, 0, w, h), (W - (w - c1), W))]
    for bx, (a, b) in pieces:
        out.alpha_composite(im.crop(bx).resize((b - a, h), Image.LANCZOS), (a, 0))
    return out


def _dress(menu):
    mid = str((menu or {}).get("id") or "")
    btns = _g("modal_btns")
    root = _g("modal_root")
    if not btns or root is None or not root.enabled:
        return
    if mid == "square_land":
        tx = _made("landing_frame", _landing_pil) if pil("landing") is not None else None
        if tx is not None:
            shell = max(btns, key=lambda e: float(e.scale_x) * float(e.scale_y) if type(e) is Entity else 0)
            shell.texture = tx[0]
            shell.scale = (0.93 * tx[1], 0.93)
            shell.position = (0, 0.01, shell.z)
            _ST["checks"]["landing_frame"] = True
    elif mid == "commute_roll" and tex("roll_dice") is not None:
        coin = tex("roll_dice")
        if menu.get("mode") == "own":
            for sx in (-0.40, 0.40):
                btns.append(_quad(root, coin, 0.062, sx, 0.188, -0.012))
        else:
            die = next((e for e in btns if abs(float(e.scale_x) - 0.185) < 1e-4 and abs(float(e.scale_y) - 0.185) < 1e-4), None)
            if die is not None:
                b = Button(text="", parent=root, model="quad", texture=coin[0], scale=(0.225, 0.225), position=(0, 0.098, -0.012),
                           color=color.white, highlight_color=color.rgb32(255, 246, 214))
                b._bubble_skip = True
                b.on_click = Func(_G["answer_modal"], "")
                btns.append(b)
                die.enabled = False
        _ST["checks"]["roll_coin"] = True
    elif mid in ("property_lot", "property_list"):
        _dress_property(menu)
    nm = CLERK.get(mid)
    if nm and tex(nm) is not None:
        e = _place_free(tex(nm), (0.20, 0.17, 0.145, 0.12, 0.10))
        _ST["checks"].setdefault("clerks", {})[mid] = round(float(e.scale_y), 3) if e is not None else None


def levels_table(rows, money, y):
    """Called by grindline_ui075 for a lot: a real table with the rent and upkeep icons, the level you have marked."""
    root, btns = _g("modal_root"), _g("modal_btns")
    txt, box = _g("_add_modal_txt"), _g("_add_modal_box")
    ink = _rgb(INK)
    xs = (0.225, 0.375, 0.520)
    for x, word, nm in zip(xs, ("Rent", "Tenants", "Upkeep"), ("icon_rent", None, "icon_repair")):
        txt(word, x, y + 0.040, scale=0.62, origin=(0.5, 0), col=ink, bold=True, colorize=False)
        if nm and tex(nm) is not None:
            btns.append(_quad(root, tex(nm), 0.034, x - _tw(word, 0.62, True) - 0.022, y + 0.041, -0.022))
    for r in rows[:3]:
        cur = bool(r.get("current"))
        if cur:
            box(0.655, 0.034, 0.215, y, z=0.004, fill=color.rgb32(255, 226, 150))
        nm = str(r["name"]) + (" (now)" if cur else "")
        ls, sc = _fit_lines(nm, 0.235, 1, 0.64, 0.56, bold=cur)
        txt(" ".join(ls), -0.10, y, scale=sc, origin=(-0.5, 0), col=ink, bold=cur, colorize=False)
        for x, v in zip(xs, (r["rent"], r.get("income", 0), r["upkeep"])):
            txt(money(v), x, y, scale=0.64, origin=(0.5, 0), col=ink, bold=cur, colorize=False)
        y -= 0.038
    _ST["checks"]["levels_table"] = True


def _dress_property(menu):
    root, btns = _g("modal_root"), _g("modal_btns")
    if menu.get("sunday_bill_after") is not None and tex("icon_tax") is not None:
        btns.append(_quad(root, tex("icon_tax"), 0.040, -0.549, -0.068, -0.022))
    try:
        m = float(getattr(getattr(_g("gp"), "PROPERTY", None), "market", 1.0) or 1.0)
    except Exception:
        m = 1.0
    if abs(m - 1.0) > 0.004:
        tx = tex("icon_market_up" if m > 1 else "icon_market_down")
        if tx is not None:
            btns.append(_quad(root, tx, 0.075, -0.195, 0.022, -0.022))
    _ST["checks"]["property_icons"] = True


def _wrap_menus():
    orig = _G["open_structured_menu_ui"]

    def _menu(menu, say_lines=None, prompt=""):
        mid = str((menu or {}).get("id") or "")
        if mid in PICTURE_MENUS:
            try:
                if open_picture_window(_g("_UI074")._never_trapped(menu)):
                    return None
            except Exception as exc:
                import traceback
                traceback.print_exc()
                print(f"[grindline_art0717] picture window fell back: {exc}")
        res = orig(menu, say_lines, prompt)
        try:
            _dress(menu)
        except Exception as exc:
            print(f"[grindline_art0717] {mid}: {exc}")
        return res
    _G["open_structured_menu_ui"] = _menu


def stamp_card(buy_o, bar_o, x, pic_y, cw, sz):
    """Called by grindline_ui0713_shopcards for each shop card: the painted lock or bargain stamp on its picture."""
    root, btns = _g("modal_root"), _g("modal_btns")
    if buy_o.get("disabled"):
        why = str(buy_o.get("disabled_reason") or "").lower()
        if "already" not in why and "yours" not in why and tex("stamp_locked") is not None:
            btns.append(_quad(root, tex("stamp_locked"), 0.066 * sz, x + cw * 0.19, pic_y - 0.050 * sz, -0.012))
            _ST["checks"]["stamp_locked"] = True
    lab = str(buy_o.get("button_label") or "").lower()
    if (bar_o is not None or " bargain" in lab) and tex("stamp_bargain") is not None:
        btns.append(_quad(root, tex("stamp_bargain"), 0.070 * sz, x - cw * 0.20, pic_y + 0.062 * sz, -0.012))
        _ST["checks"]["stamp_bargain"] = True


# --------------------------------------------------------------------------------------------------
# Standings: ribbon, win pictures, portraits
# --------------------------------------------------------------------------------------------------
def _wrap_strip():
    u6 = _g("_UI076")
    if u6 is None or not hasattr(u6, "_draw_strip"):
        return
    orig = u6._draw_strip

    def _strip(root, rows, n_table_rows):
        orig(root, rows, n_table_rows)
        try:
            top = 0.205 - 0.059 - (n_table_rows - 0.5) * 0.064 - 0.012
            rb = tex("ribbon")
            if rb is not None:
                _quad(root, rb, 0.34 / rb[1], 0.10, top - 0.012, -0.02)
            if not u6._ST["show_all"]:
                for i, r in enumerate(rows[:4]):
                    tx = tex("win_" + str(r.get("best"))) if ("win_" + str(r.get("best"))) in ART else None
                    if tx is not None:
                        _quad(root, tx, 0.027, -0.322, top - 0.040 - i * u6.LINE_H, -0.02)
            pips = all(tex("pip_" + k) is not None for k in ("you", "tanner", "sloane", "devon"))
            for i, r in enumerate(rows[:4] if pips else []):    # each seat's own counter in front of its name
                tx = tex("pip_you") if r.get("is_you") else (
                    tex("pip_" + str(r["seat"]).split()[0].lower()) if "pip_" + str(r["seat"]).split()[0].lower() in ART else None)
                y = top - 0.040 - i * u6.LINE_H
                if tx is not None:
                    _quad(root, tx, 0.022, -0.512, y, -0.02)
                    for t in root.children:
                        if isinstance(t, Text) and abs(float(t.y) - y) < 1e-4 and float(t.x) < -0.52:
                            t.x = float(t.x) + 0.030
            if tex("grudge") is not None:
                for i, r in enumerate(rows[:4]):
                    if r.get("grudge"):
                        _quad(root, tex("grudge"), 0.022, 0.54 - 0.015 - _tw(f"grudge: {r['grudge']}", 0.50) - 0.014,
                              top - 0.040 - i * u6.LINE_H, -0.02)
            por = (getattr(_g("_UI0710"), "_ST", None) or {}).get("portrait") or {}
            for t in list(root.children):
                if not isinstance(t, Text):
                    continue
                for who, tx in por.items():
                    if who != "You" and who.split()[0] == str(t.text).strip() and t.y > top:
                        Entity(parent=root, model="quad", texture=tx, scale=(0.050, 0.050), position=(t.x - 0.036, t.y, -0.02),
                               color=color.white, unlit=True)
            _ST["checks"]["strip_art"] = True
        except Exception as exc:
            print(f"[grindline_art0717] race strip: {exc}")
    u6._draw_strip = _strip


# --------------------------------------------------------------------------------------------------
class _Driver(Entity):
    def update(self):
        try:
            _step_board()
            _step_ring()
            _step_toast()
            now = _t.time()
            if now - _ST["last"] > 0.4:
                _ST["last"] = now
                _portraits()
                _step_badges()
        except Exception as exc:
            if not _ST.get("err"):
                _ST["err"] = True
                print(f"[grindline_art0717] update: {exc}")


def install(g):
    """Called once by grindline3d.py with its globals(), last of the interface layers."""
    global _G
    _G = g
    t0 = _t.time()
    for nm, fn in (("banners", _build_banners), ("district sign", _wrap_district_sign), ("badges", _badge_textures),
                   ("portraits", _portraits), ("card back", _card_back), ("herald", _wrap_herald), ("standings", _wrap_strip), ("windows", _wrap_menus)):
        try:
            fn()
        except Exception as exc:
            print(f"[grindline_art0717] {nm}: {exc}")
    g["ART0717_STAMP"] = stamp_card
    g["ART0717_LEVELS"] = levels_table
    g["ART0717_STATE"] = _ST
    g["ART0717_DRIVER"] = _Driver()
    _ST["checks"]["install_s"] = round(_t.time() - t0, 3)
    return True

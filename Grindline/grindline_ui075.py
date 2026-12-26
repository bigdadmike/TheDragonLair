#!/usr/bin/env python3
"""GRINDLINE 0.7.5 property layer, installed by grindline3d.py after grindline_ui073.py and before app.run().

  Lots       Every lot in grindline_property.json stands beside the road: on its road gap (fronting layout) or along a
             crossover road (crossing layout). An open lot shows a "for sale" sign; a lot you can't buy yet shows the
             padlock sign; an owned lot shows a flag in the owner's colour and a building that grows with each upgrade.
             Prism's art (art/board_kawaii/property/) is used when present; coloured blocks stand in otherwise.
  Windows    The lot window (buy / build / sell, a table of the three levels with rent, tenants and upkeep, and what
             your Sunday bill becomes) and the Your Properties window, in the same look as the 0.7.3 square window.
  Property   A Property [P] button beside the City Desk opens Your Properties during your turn (0 hours). Until your
             first lap is done it reads "opens after your first lap".
  News       Rent paid or earned, repairs, the Sunday property bill, town events and forced sales show as toasts.

Everything is looked up in the game's globals dict at call time, like grindline_ui073.py.
"""
from __future__ import annotations

import math
import os
import textwrap
import time as _pytime

from ursina import Button, Entity, Func, Text, Texture, camera, color

_G = {}
_ST = {
    "lots": {},            # lot id -> {"root", "plinth", "sign", "flag", "bld", "state"}
    "btn": None,
    "last_refresh": 0.0,
    "seen": set(),
    "tex": {},
    "checks": {},
}
PROPERTY_PICK = (0.0, -1, "desk", {"desk": "property", "name": "Property", "type": "desk"}, 0, 0)
LEVEL_H = (0.10, 0.55, 0.85)
DISTRICT_RGB = {"Southside": (255, 214, 186), "Northgate": (196, 214, 236), "Midtown": (214, 218, 228),
                "Harborline": (255, 232, 168)}


def _g(name, default=None):
    return _G.get(name, default)


def _gp():
    return _g("gp")


def _pr():
    gp = _gp()
    return getattr(gp, "PROPERTY", None) if gp is not None else None


def _me():
    gp = _gp()
    return gp.PLAY.get("me") if gp is not None else None


def _toast(msg, hold=2.6):
    fn = _g("show_action_toast")
    if callable(fn):
        try:
            fn(msg, hold)
        except Exception:
            pass


def _art(name):
    """art/board_kawaii/property/<name>.png (or .jpg), cached; None when Prism's file is not there yet."""
    if name in _ST["tex"]:
        return _ST["tex"][name]
    tex = None
    ff = _g("find_file")
    for ext in (".png", ".jpg"):
        p = None
        if callable(ff):
            try:
                p = ff(os.path.join("art", "board_kawaii", "property", name + ext))
            except Exception:
                p = None
        if p and os.path.exists(p):
            try:
                from PIL import Image
                tex = Texture(Image.open(p).convert("RGBA"))
            except Exception:
                tex = None
            break
    _ST["tex"][name] = tex
    return tex


# --------------------------------------------------------------------------------------------------
# Lots on the board
# --------------------------------------------------------------------------------------------------
def lot_u(lot, size=28):
    """Curve parameter of a lot: its gap's midpoint (fronting) or 'along' the gap (crossing)."""
    sp = _g("SPACE_BY_IDX") or {}
    a, b = [int(x) % size for x in (lot.get("between") or [0, 1])]
    ua = float((sp.get(a) or {}).get("u_rad", 0.0))
    ub = float((sp.get(b) or {}).get("u_rad", 0.0))
    if ub <= ua:
        ub += 2.0 * math.pi
    t = float(lot.get("along", 0.5))
    return ua + (ub - ua) * t


def lot_xyz(lot, placement=None):
    if lot.get("square") is not None:
        # square layout: the lot is a square; its building stands on the square's own building spot
        sp = (_g("SPACE_BY_IDX") or {}).get(int(lot["square"])) or {}
        b = sp.get("building_xyz")
        if b:
            return float(b[0]), float(b[1]), float(b[2])
        if "x" in sp:
            return float(sp["x"]), float(sp.get("y", 0.05)), float(sp["z"]) + 1.6
    pt, tan = _g("lazy8_point"), _g("lazy8_tangent")
    u = lot_u(lot)
    x, y, z = pt(u)
    tx, tz = tan(u)
    nx, nz = -tz, tx
    pl = placement or {}
    side = lot.get("side", pl.get("side", 1))
    if side in ("outer", "inner"):
        # outer = away from the board centre
        side = 1 if (x * nx + z * nz) >= 0 else -1
        if lot.get("side", pl.get("side")) == "inner":
            side = -side
    off = float(lot.get("offset", pl.get("offset", 1.45)))
    return x + nx * off * float(side), y, z + nz * off * float(side)


def _build_lots():
    pr = _pr()
    if pr is None:
        return
    for ent in list(_ST["lots"].values()):
        try:
            ent["root"].enabled = False
        except Exception:
            pass
    _ST["lots"].clear()
    parent = _g("town_root")
    placement = (pr.rules or {}).get("placement") or {}
    dcol = _g("DCOL") or {}
    for lot in pr.lots:
        try:
            x, y, z = lot_xyz(lot, placement)
        except Exception:
            continue
        root = Entity(parent=parent, position=(x, y + 0.05, z))
        pri = (dcol.get(lot.get("district")) or (color.gray,))[0]
        plinth = Entity(parent=root, model="cube", scale=(0.92, 0.06, 0.92), position=(0, 0.03, 0), color=pri,
                        unlit=True)
        lawn = Entity(parent=root, model="cube", scale=(0.84, 0.065, 0.84), position=(0, 0.035, 0),
                      color=color.rgb32(*DISTRICT_RGB.get(lot.get("district"), (230, 230, 230))), unlit=True)
        sign = Entity(parent=root, model="quad", scale=(0.46, 0.46), position=(0.24, 0.32, 0), billboard=True,
                      double_sided=True, color=color.white, unlit=True)
        flag = Entity(parent=root, model="quad", scale=(0.30, 0.30), position=(-0.30, 0.62, 0), billboard=True,
                      double_sided=True, color=color.white, unlit=True, enabled=False)
        pole = Entity(parent=root, model="cube", scale=(0.03, 0.60, 0.03), position=(-0.38, 0.33, 0),
                      color=color.rgb32(90, 100, 115), unlit=True, enabled=False)
        bld = Entity(parent=root, model="quad", scale=(0.80, 0.80), position=(0, 0.44, 0), billboard=True,
                     double_sided=True, color=color.white, unlit=True, enabled=False)
        block = Entity(parent=root, model="cube", scale=(0.50, 0.10, 0.50), position=(0, 0.10, 0), color=pri,
                       unlit=True, enabled=False)
        roof = Entity(parent=root, model="cube", scale=(0.56, 0.10, 0.56), position=(0, 0.20, 0),
                      color=color.rgb32(250, 243, 228), unlit=True, enabled=False)
        _ST["lots"][lot["id"]] = {"root": root, "plinth": plinth, "lawn": lawn, "sign": sign, "flag": flag,
                                  "pole": pole, "bld": bld, "block": block, "roof": roof, "state": None,
                                  "district": lot.get("district")}
        if _g("BOARD082"):                                  # 0.8.2: the plot is painted; the painted building stands on it
            for e in (plinth, lawn, block, roof, pole):
                e.color = color.clear
                e.scale = 0
            bd = _g("_BD82")
            _, q = bd.stand(root, "", 0, -0.18, 1.55, 1.60, y=-0.02)
            sign.scale, sign.position = 0.46, (0.60, 0.26, -0.16)
            sign.setDepthOffset(8)
            flag.scale, flag.position = (0.78 * bd.flag_tex()[1], 0.78), (-0.62, 0.37, -0.30)
            flag.setDepthOffset(8)
            _ST["lots"][lot["id"]]["stand"] = q
    _ST["checks"]["lots_built"] = len(_ST["lots"])


def _sign_tex(locked):
    t = _art("sign_locked" if locked else "sign_for_sale")
    if t is not None:
        return t, color.white
    k = ("drawn_sign", bool(locked))                 # 0.7.17: a drawn board where the painting is missing (it was a bare grey square)
    if k not in _ST:
        try:
            _ST[k] = _drawn_sign(locked)
        except Exception:
            _ST[k] = None
    if _ST[k] is not None:
        return _ST[k], color.white
    return None, (color.rgb32(148, 163, 184) if locked else color.rgb32(52, 211, 153))


def _drawn_sign(locked):
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    ink = (58, 40, 30, 255)
    d.rectangle((118, 150, 138, 250), fill=(150, 108, 70, 255), outline=ink, width=5)
    d.rounded_rectangle((14, 40, 242, 164), radius=20, fill=(255, 250, 236, 255), outline=ink, width=8)
    d.rounded_rectangle((26, 52, 230, 84), radius=10, fill=(176, 164, 150, 255) if locked else (74, 176, 110, 255))
    d.text((128, 122), "LATER" if locked else "FOR SALE", font=_g("_load_ui_font")(46 if locked else 42, bold=True), fill=ink, anchor="mm")
    t = Texture(im)
    try:
        t.filtering = "mipmap"
    except Exception:
        pass
    return t


def _refresh_lots():
    pr = _pr()
    if pr is None or not _ST["lots"]:
        return
    me = _me()
    rcol = _g("RIVAL_COL") or {}
    unlocked = bool(me is not None and pr.is_unlocked(me))
    for lid, e in _ST["lots"].items():
        owner = pr.owner.get(lid)
        lv = int(pr.level.get(lid, 0))
        st = (getattr(owner, "name", None), lv, unlocked)
        if st == e["state"]:
            continue
        e["state"] = st
        if e.get("stand") is not None:
            d82 = str(e["district"] or "southside").lower()
            _g("_BD82").dress(e["stand"], os.path.join(_g("_BD82").BK, "property", f"bld_{d82}_{min(lv, 2) if owner is not None else 0}.png"), 1.62, 1.66)
        if owner is None:
            tex, col = _sign_tex(not unlocked)
            e["sign"].enabled = True
            e["sign"].texture = tex
            e["sign"].color = col
            for k in ("flag", "pole", "bld", "block", "roof"):
                e[k].enabled = False
            continue
        e["sign"].enabled = False
        oc = rcol.get(getattr(owner, "name", ""), color.azure)
        ft = _g("_BD82").flag_tex()[0] if _g("BOARD082") else _art("flag_owner")     # 0.8.2: a pennant on a pole, not a bare square
        e["flag"].texture = ft
        e["flag"].color = oc
        e["flag"].enabled = True
        e["pole"].enabled = True
        bt = _art(f"bld_{str(e['district'] or '').lower()}_{lv}")
        if e.get("stand") is not None:
            pass
        elif bt is not None:
            e["bld"].texture = bt
            e["bld"].enabled = True
            e["block"].enabled = e["roof"].enabled = False
        else:
            e["bld"].enabled = False
            h = LEVEL_H[min(lv, 2)]
            e["block"].scale = (0.50, h, 0.50)
            e["block"].y = 0.065 + h * 0.5
            e["block"].color = oc
            e["block"].enabled = True
            e["roof"].y = 0.065 + h + 0.05
            e["roof"].enabled = lv > 0
    _ST["checks"]["lots_refreshed"] = _ST["checks"].get("lots_refreshed", 0) + 1


# --------------------------------------------------------------------------------------------------
# Property button
# --------------------------------------------------------------------------------------------------
def _btn_layout():
    ui_l = float(_g("UI_LEFT", -0.88))
    ui_r = float(_g("UI_RIGHT", 0.88))
    left = ui_l + 1.01
    right = ui_r - float(_g("RIGHT_WING_W", 0.244)) - 0.03
    if right - left >= 0.45:
        w = min(0.17, (right - left - 0.02) / 3.0)
        y = -0.278
        x0 = right - w * 0.5 - 2 * (w + 0.01)
        return x0 - (w + 0.01), y, w
    w = 0.16
    return ui_l + 0.02 + w * 0.5 + 3 * (w + 0.01), -0.228, w


def _build_button():
    kit = _g("UI_KIT_TEX") or {}
    root = Entity(parent=camera.ui, z=-0.03)
    x, y, w = _btn_layout()
    rim = Entity(parent=root, model="quad", scale=(w + 0.008, 0.052), position=(x, y, 0.01),
                 color=_g("INK_DARK", color.black), unlit=True)
    b = Button(text="", parent=root, model="quad", texture=kit.get("v3_btn_cream") or kit.get("panel_small"),
               scale=(w, 0.044), position=(x, y, 0), color=color.white, highlight_color=_g("BRASS_HI", color.yellow))
    t = Text("Property [P]", parent=root, position=(x, y + 0.008, -0.01), origin=(0, 0), scale=0.62,
             color=_g("INK_DARK", color.black))
    sub = Text("", parent=root, position=(x, y - 0.011, -0.01), origin=(0, 0), scale=0.48,
               color=_g("MUTED_INK", color.gray))
    b.on_click = Func(open_property)
    _ST["btn"] = {"root": root, "btn": b, "rim": rim, "txt": t, "sub": sub}


def _refresh_button():
    w = _ST["btn"]
    if not w:
        return
    pr = _pr()
    me = _me()
    LS = _g("LATEST_STATE") or {}
    mr = _g("modal_root")
    w["root"].enabled = pr is not None and me is not None and not bool(mr is not None and mr.enabled)
    if not w["root"].enabled:
        return
    live = bool(LS.get("waiting_pick"))
    o = pr.options(me)
    if not o.get("unlocked"):
        w["sub"].text = "opens after your first lap"
    else:
        w["sub"].text = (f"{o['owned']} owned · free" if live else f"{o['owned']} owned")
    w["btn"].color = color.white if live else color.rgb32(214, 218, 228)


def open_property():
    gp = _gp()
    LS = _g("LATEST_STATE") or {}
    if _pr() is None:
        _toast("Property is off in this rules edition.")
        return False
    if not LS.get("waiting_pick"):
        _toast("Your properties open on your turn, while your hand is out.")
        return False
    try:
        _G["play_sfx"]("ui_click")
    except Exception:
        pass
    if _g("big_card_root") is not None and _g("big_card_root").enabled and callable(_g("set_highlighted_card")):
        _g("set_highlighted_card")(None)
    LS["pending_play_snap"] = None
    LS["waiting_pick"] = False
    if callable(_g("clear_hand_ui")):
        _g("clear_hand_ui")()
    _g("ANS_Q").put(PROPERTY_PICK)
    _ST["checks"]["property_opened"] = _ST["checks"].get("property_opened", 0) + 1
    return True


# --------------------------------------------------------------------------------------------------
# Windows
# --------------------------------------------------------------------------------------------------
def _money(v):
    fm = _g("_fmt_money")
    if callable(fm):
        try:
            return fm(v)
        except Exception:
            pass
    return f"${int(v):,}"


def _open_lot_window(menu):
    g = _G
    g["clear_modal_ui"]()
    LS = g["LATEST_STATE"]
    LS["waiting_modal"] = True
    box, txt, btn = g["_add_modal_box"], g["_add_modal_txt"], g["_add_modal_btn"]
    nb = g.get("_no_bang") or (lambda s: s)
    me = _me()
    fill = DISTRICT_RGB.get(menu.get("district") or "", (255, 253, 246))
    box(1.20, 0.78, 0.0, 0.0, z=0.018, fill=color.white, tex=(g.get("UI_KIT_TEX") or {}).get("panel_large"))
    box(1.12, 0.060, 0.0, 0.31, z=0.008, fill=color.rgb32(36, 26, 24))
    kind = menu.get("title_kind") or "Property"
    txt(f"{kind}:  {nb(menu.get('title') or '')}", -0.54, 0.31, scale=0.80, origin=(-0.5, 0), col=g["CREAM_HI"],
        bold=True, colorize=False)
    if me is not None:
        txt(f"Cash {_money(me.cash)}", 0.54, 0.31, scale=0.66, origin=(0.5, 0), col=g["BRASS_HI"], bold=True,
            colorize=False)
    # picture: Prism's postcard, else the building for the current level, else a district panel
    dist = str(menu.get("district") or "").lower()
    pic = _art(f"prop_card_{dist or 'northgate'}") or _art(f"bld_{dist}_{int(menu.get('level', 0) or 0)}")
    box(0.40, 0.30, -0.34, 0.12, z=0.012, fill=color.rgb32(*fill))
    if pic is not None:
        ent = Entity(parent=g["modal_root"], model="quad", texture=pic, scale=(0.38, 0.28),
                     position=(-0.34, 0.12, -0.01), color=color.white, unlit=True)
        g["modal_btns"].append(ent)
    sub = nb(str(menu.get("subtitle") or ""))
    if sub:
        txt("\n".join(textwrap.wrap(sub, width=62)[:4 if menu.get("levels") else 7]), -0.10, 0.25, scale=0.62, origin=(-0.5, 0.5),
            col=g["INK_DARK"], colorize=True)
    # level table (single lot) or the lots on this road (crossing)
    y = 0.08
    rows = menu.get("levels") or []
    if rows and callable(g.get("ART0717_LEVELS")):          # 0.7.17: columns that line up, with the painted icons
        g["ART0717_LEVELS"](rows, _money, y)
    elif rows:
        # 0.7.16 r2: real columns. The table was lined up with spaces, which only works in a typewriter font, and
        # building names were cut at 16 letters.
        _cx = (0.27, 0.38, 0.49)
        txt("Building", -0.10, y + 0.035, scale=0.54, origin=(-0.5, 0), col=g["MUTED_INK"], colorize=False)
        for _x, _h in zip(_cx, ("Rent", "Tenants", "Upkeep")):
            txt(_h, _x, y + 0.035, scale=0.54, origin=(0.5, 0), col=g["MUTED_INK"], colorize=False)
        for r in rows[:3]:
            _b = bool(r.get("current"))
            txt(str(r["name"]) + (" (now)" if _b else ""), -0.10, y, scale=0.60, origin=(-0.5, 0), col=g["INK_DARK"], bold=_b, colorize=False)
            for _x, _v in zip(_cx, (r["rent"], r.get("income", 0), r["upkeep"])):
                txt(_money(_v), _x, y, scale=0.60, origin=(0.5, 0), col=g["INK_DARK"], bold=_b, colorize=False)
            y -= 0.034
    for r in (menu.get("rows") or [])[:4]:
        who = "yours" if r.get("owner_is_you") else _money(r.get("price", r.get("value", 0)))
        txt(str(r["name"]), -0.10, y, scale=0.60, origin=(-0.5, 0), col=g["INK_DARK"], colorize=False)
        txt(who, 0.49, y, scale=0.60, origin=(0.5, 0), col=g["INK_DARK"], colorize=False)
        y -= 0.032
    bill = menu.get("sunday_bill_after")
    if bill is not None:
        txt(f"Sunday property bill would be about {_money(bill)} a week.", -0.58, -0.07, scale=0.56,
            origin=(-0.5, 0), col=g["MUTED_INK"], colorize=False)
    opts = list(menu.get("options") or [])
    pick = [o for o in opts if str(o.get("key", "")) != ""]
    leave = [o for o in opts if str(o.get("key", "")) == ""]
    tok_map = {}
    by = -0.12
    xs, bw, bh, step = ((-0.29, 0.29), 0.56, 0.058, 0.068) if len(pick) <= 6 else ((-0.386, 0.0, 0.386), 0.372, 0.042, 0.048)
    for k, o in enumerate(pick[:12]):           # three lots x (build, add-ons, maintain, sell)
        tok = str(o.get("key"))
        col_x = xs[k % len(xs)]
        row_y = by - (k // len(xs)) * step
        lbl = o.get("button_label") or o.get("label") or tok
        btn(f"[{k + 1}] {lbl}", tok, col_x, row_y, bw, bh, disabled=bool(o.get("disabled")),
            reason=o.get("disabled_reason") or "", primary=(k == 0 and not o.get("disabled")))
        if not o.get("disabled"):
            tok_map[str(k + 1)] = tok
            tok_map[tok.lower()] = tok
    lo = leave[0] if leave else {"label": "Continue"}
    btn(f"{lo.get('button_label') or lo.get('label') or 'Continue'} [Enter]", "", 0.0, -0.315, 0.46, 0.058,
        primary=not pick)
    LS["modal_tokens"] = list(tok_map.keys())
    LS["modal_meta"] = {"id": menu.get("id"), "tok_map": tok_map, "enter_val": "", "input_mode": "buttons"}
    g["modal_root"].enabled = True
    _ST["checks"].setdefault("windows", []).append(menu.get("id"))
    try:
        g["play_sfx"]("ui_click")
    except Exception:
        pass


def _wrap_menus():
    orig = _G["open_structured_menu_ui"]

    def _menu(menu, say_lines=None, prompt=""):
        mid = str((menu or {}).get("id") or "")
        if mid in ("property_lot", "property_list"):
            try:
                return _open_lot_window(menu)
            except Exception as exc:
                print(f"[grindline_ui075] property window fell back: {exc}")
        return orig(menu, say_lines, prompt)
    _G["open_structured_menu_ui"] = _menu


# --------------------------------------------------------------------------------------------------
# Toasts
# --------------------------------------------------------------------------------------------------
TOAST_KINDS = ("rent", "repair", "bill", "town", "forced_sale", "unlock", "bonus", "locked", "buy", "upgrade")


def _step_news():
    gp = _gp()
    me = _me()
    if gp is None or me is None:
        return
    we = gp.PLAY.get("week_events") or {}
    wk = gp.PLAY.get("week")
    mine = getattr(me, "name", None)
    for seat, evs in list(we.items()):
        for n, ev in enumerate(list(evs)):
            if ev.get("type") != "property" or ev.get("kind") not in TOAST_KINDS:
                continue
            key = (wk, seat, n)
            if key in _ST["seen"]:
                continue
            _ST["seen"].add(key)
            human_seat = seat == mine
            if ev.get("kind") in ("buy", "upgrade") and human_seat:
                continue                          # the window already said it
            if ev.get("kind") == "locked" and not human_seat:
                continue
            if human_seat or ev.get("kind") in ("town", "buy", "upgrade") or ev.get("owner") == mine:
                _toast(ev.get("caption") or "Property", 3.0)
                _ST["checks"]["toasts"] = _ST["checks"].get("toasts", 0) + 1


class _UI075Driver(Entity):
    def update(self):
        try:
            if _pr() is not None and not _ST["lots"]:
                _build_lots()
            if _pr() is None and _ST["lots"]:
                for e in _ST["lots"].values():
                    e["root"].enabled = False
                _ST["lots"].clear()
            now = _pytime.time()
            if now - _ST["last_refresh"] >= 0.4:
                _ST["last_refresh"] = now
                _refresh_lots()
                _refresh_button()
            _step_news()
        except Exception as exc:
            if not _ST.get("err_printed"):
                _ST["err_printed"] = True
                print(f"[grindline_ui075] update: {exc}")

    def input(self, key):
        LS = _g("LATEST_STATE") or {}
        if LS.get("heart_text_active") or (_g("modal_root") is not None and _g("modal_root").enabled):
            return
        if key == "p" and LS.get("waiting_pick"):
            open_property()


def install(g):
    """Called once by grindline3d.py with its globals() after grindline_ui073.install()."""
    global _G
    _G = g
    _build_button()
    _wrap_menus()
    g["UI075_STATE"] = _ST
    g["open_property"] = open_property
    g["UI075_DRIVER"] = _UI075Driver()
    return True

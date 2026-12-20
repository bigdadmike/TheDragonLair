#!/usr/bin/env python3
"""GRINDLINE 0.7.3 interface layer, installed by grindline3d.py after grindline_ui072.py and before app.run().

  City Desk   Three labelled buttons beside the hand: Shop [B], Insurance [I], Stocks [X]. Each opens its window
              (grindline_desk.py) during your turn; hours and notes come live from the engine. Standing on a store,
              the Exchange (#16) or FinePrint Mutual (#18) lights the matching button and says it's free.
  Squares     Landing on a square shows its own window: the square's painted tile, a line of flavour, the result,
              and any choice as buttons (grindline_squares.py). The "Bump them back 1d6?" choice uses the same look.
              Bumps show a toast and your piece (or the rival's) hops back.
  Cards       0.7.9 (Michael, Dec 20): hover shows the card's normal side (the text card with its effect and
              flavor), never the art. A click opens the normal card window with Play Card; a double click plays the
              card straight from the rack. In the Play window, clicking a full-art card flips it to the art.
  Town        A painted kawaii town (art/board_kawaii/town/town_base.*) lies under the whole table, with scene
              overlays from town_scenes.json on their weeks, and a soft sky instead of black.

Everything is looked up in the game's globals dict at call time, like grindline_ui072.py.
"""
from __future__ import annotations

import json
import os
import textwrap
import time as _pytime

from ursina import Button, Entity, Func, Text, Texture, camera, color

HERE = os.path.dirname(os.path.abspath(__file__))
DOUBLE_CLICK_S = 0.30
DESK_KEYS = {"b": "shop", "i": "insurance", "x": "stocks", "l": "night"}
DESK_HOTKEY = {v: k.upper() for k, v in DESK_KEYS.items()}

_G = {}
_ST = {
    "desk": {"btns": {}, "root": None, "note": None, "last_refresh": 0.0, "opts": []},
    "hover": {"idx": None, "front": None, "back": None, "glow": None, "label": None},
    "click": {"slot": None, "t": 0.0, "pending": None},
    "flip": {"on": False, "front": None, "back": None, "hint": None},
    "text_tex": {},
    "town": {"base": None, "overlays": [], "scenes": [], "week": None},
    "seen_bumps": set(),
    "checks": {},
}


# --------------------------------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------------------------------
def _g(name, default=None):
    return _G.get(name, default)


def _toast(msg, hold=2.6):
    fn = _g("show_action_toast")
    if callable(fn):
        try:
            fn(msg, hold)
        except Exception:
            pass


def _me():
    gp = _g("gp")
    return gp.PLAY.get("me") if gp is not None else None


def _tex_from_pil(im):
    tx = Texture(im)
    try:
        tx.filtering = "mipmap"
    except Exception:
        pass
    return tx


def _find(*rels):
    ff = _g("find_file")
    if callable(ff):
        try:
            return ff(*rels)
        except Exception:
            pass
    for r in rels:
        p = os.path.join(HERE, r)
        if os.path.exists(p):
            return p
    return None


# --------------------------------------------------------------------------------------------------
# Town backdrop
# --------------------------------------------------------------------------------------------------
TOWN_W, TOWN_D = 128.0, 92.0          # world units; 4096 x 2944 px art = 32 px per unit, centred on the board
TOWN_Y = -0.47                        # just under the walnut plinth (its base is at -0.46)


def _load_town():
    try:
        from PIL import Image
    except ImportError:
        return
    # 0.7.6: Prism's painting for the 40-square board is town_base_075 (shipped as town_base.jpg); the older
    # town_base.png that fetch_art may also copy is her first pass, so it comes last.
    base_p = _find(os.path.join("art", "board_kawaii", "town", "town_base_075.png"),
                   os.path.join("art", "board_kawaii", "town", "town_base.jpg"),
                   os.path.join("art", "board_kawaii", "town", "town_base.png"),
                   os.path.join("Drops", "Art", "GRINDLINE", "town", "town_base.png"))
    try:
        _G["window"].color = color.rgb32(196, 226, 242)     # soft sky instead of black
    except Exception:
        pass
    if not base_p:
        return
    try:
        im = Image.open(base_p).convert("RGB")
        ent = Entity(model="quad", texture=_tex_from_pil(im), position=(0, TOWN_Y, 0), rotation_x=90,
                     scale=(TOWN_W, TOWN_D), color=color.rgb32(236, 236, 236), unlit=True)
        _ST["town"]["base"] = ent
        _ST["checks"]["town_base"] = os.path.basename(base_p)
    except Exception as exc:
        print(f"[grindline_ui073] town backdrop not loaded: {exc}")
        return
    sc_p = _find(os.path.join("art", "board_kawaii", "town", "town_scenes.json"))
    if sc_p:
        try:
            with open(sc_p, encoding="utf-8") as f:
                scenes = json.load(f).get("scenes") or []
        except (OSError, ValueError):
            scenes = []
        for i, sc in enumerate(scenes):
            fp = _find(os.path.join("art", "board_kawaii", "town", str(sc.get("file", ""))))
            if not fp:
                continue
            try:
                tex = _tex_from_pil(Image.open(fp).convert("RGBA"))
                rect = sc.get("rect")
                if rect and len(rect) == 4:
                    # 0.7.6: Prism's scenes are vignettes, placed on the painting by a box in fractions of the
                    # picture (left, top, right, bottom). Child of the base, so they follow its orientation.
                    u0, v0, u1, v1 = (float(v) for v in rect)
                    ov = Entity(parent=ent, model="quad", texture=tex, unlit=True, enabled=False,
                                position=((u0 + u1) * 0.5 - 0.5, 0.5 - (v0 + v1) * 0.5, -0.02 - i * 0.004),
                                scale=(u1 - u0, v1 - v0, 1), color=color.rgb32(236, 236, 236))
                else:
                    ov = Entity(model="quad", texture=tex,
                                position=(0, TOWN_Y + 0.004 + i * 0.001, 0), rotation_x=90, scale=(TOWN_W, TOWN_D),
                                color=color.rgb32(236, 236, 236), unlit=True, enabled=False)
                _ST["town"]["overlays"].append((sc, ov))
                _ST["checks"].setdefault("town_scenes", []).append(str(sc.get("file", "")))
            except Exception:
                pass


def _scene_on(sc, week):
    if sc.get("every_week"):
        return True
    wk = int(week or 0)
    cyc = int(sc.get("cycle") or 0)        # 0.7.6: weeks repeat on a cycle, so 36, 48 and Endless seasons get scenes
    if cyc > 0 and wk > 0:
        return ((wk - 1) % cyc) + 1 in set(int(w) for w in (sc.get("on") or []))
    return wk in set(int(w) for w in (sc.get("weeks") or []))


def _step_town():
    wk = (_g("LATEST_STATE") or {}).get("week")
    if wk == _ST["town"]["week"]:
        return
    _ST["town"]["week"] = wk
    for sc, ov in _ST["town"]["overlays"]:
        ov.enabled = _scene_on(sc, wk)


# --------------------------------------------------------------------------------------------------
# City Desk buttons
# --------------------------------------------------------------------------------------------------
DESK_ICON = {"shop": "Shop", "insurance": "Insurance", "stocks": "Stocks", "night": "Night Mkt"}
DESK_KINDS = ("shop", "insurance", "stocks", "night")
HERE_SQUARE = {16: "stocks", 18: "insurance"}


def _desk_layout(n=3):
    ui_l = float(_g("UI_LEFT", -0.88))
    ui_r = float(_g("UI_RIGHT", 0.88))
    left = ui_l + 1.01
    right = ui_r - float(_g("RIGHT_WING_W", 0.244)) - 0.03
    if right - left >= 0.40:                      # 0.7.4: 16:9 fits the row beside the hint pill (was 0.45)
        w = min(0.17, (right - left - 0.01 * (n - 1)) / float(n))
        y = -0.278
        xs = [right - w * 0.5 - (n - 1 - k) * (w + 0.01) for k in range(n)]
    else:                                         # narrow window: a row above the hint pill on the left
        w = 0.16 if n <= 3 else 0.13
        y = -0.228
        xs = [ui_l + 0.02 + w * 0.5 + k * (w + 0.01) for k in range(n)]
    return xs, y, w


def _place_desk(kinds):
    """0.7.4: lay the visible desk buttons out evenly (3, or 4 with the Night Market expansion)."""
    xs, y, w = _desk_layout(len(kinds))
    for kind, wd in _ST["desk"]["btns"].items():
        on = kind in kinds
        for k in ("btn", "rim", "txt", "sub"):
            wd[k].enabled = on
        if not on:
            continue
        x = xs[kinds.index(kind)]
        wd["rim"].position = (x, y, 0.01)
        wd["rim"].scale = (w + 0.008, 0.052)
        wd["btn"].position = (x, y, 0)
        wd["btn"].scale = (w, 0.044)
        wd["txt"].position = (x, y + 0.008, -0.01)
        wd["sub"].position = (x, y - 0.011, -0.01)
        wd["x"] = x
    if _ST["desk"].get("note") is not None:
        _ST["desk"]["note"].position = (xs[0] - w * 0.5, y + 0.040, -0.01)
    _ST["desk"]["kinds"] = tuple(kinds)


def _build_desk():
    kit = _g("UI_KIT_TEX") or {}
    root = Entity(parent=camera.ui, z=-0.03)
    xs, y, w = _desk_layout(4)
    for x, kind in zip(xs, DESK_KINDS):
        rim = Entity(parent=root, model="quad", scale=(w + 0.008, 0.052), position=(x, y, 0.01),
                     color=_g("INK_DARK", color.black), unlit=True)
        b = Button(text="", parent=root, model="quad", texture=kit.get("v3_btn_cream") or kit.get("panel_small"),
                   scale=(w, 0.044), position=(x, y, 0), color=color.white,
                   highlight_color=_g("BRASS_HI", color.yellow))
        t = Text(f"{DESK_ICON[kind]} [{DESK_HOTKEY[kind]}]", parent=root, position=(x, y + 0.008, -0.01),
                 origin=(0, 0), scale=0.62 if kind != "night" else 0.56, color=_g("INK_DARK", color.black))
        sub = Text("", parent=root, position=(x, y - 0.011, -0.01), origin=(0, 0), scale=0.48,
                   color=_g("MUTED_INK", color.gray))
        b.on_click = Func(open_desk, kind)
        _ST["desk"]["btns"][kind] = {"btn": b, "rim": rim, "txt": t, "sub": sub, "x": x}
    _ST["desk"]["note"] = Text("", parent=root, position=(xs[0] - w * 0.5, y + 0.040, -0.01), origin=(-0.5, 0),
                               scale=0.54, color=_g("CREAM_HI", color.white))
    _ST["desk"]["root"] = root
    _place_desk(["shop", "insurance", "stocks"])


def _desk_ctx():
    LS = _g("LATEST_STATE") or {}
    hrs = int(LS.get("hours", 40) or 40)
    spent = int(LS.get("hours_spent", 0) or 0)
    mx = int(LS.get("max_spendable", hrs) or hrs)
    gp = _g("gp")
    return {"week": gp.PLAY.get("week") if gp else None, "prices": dict(LS.get("prices") or {}), "rem": mx - spent}


def _refresh_desk(force=False):
    now = _pytime.time()
    if not force and now - _ST["desk"]["last_refresh"] < 0.4:
        return
    _ST["desk"]["last_refresh"] = now
    gp = _g("gp")
    desk = getattr(gp, "DESK", None) if gp else None
    LS = _g("LATEST_STATE") or {}
    me = _me()
    root = _ST["desk"]["root"]
    if root is None:
        return
    root.enabled = desk is not None and me is not None and not bool(_g("modal_root") and _g("modal_root").enabled)
    if not root.enabled:
        return
    live = bool(LS.get("waiting_pick"))
    try:
        opts = {o["key"]: o for o in desk.options(me, _desk_ctx())}
    except Exception:
        opts = {}
    _ST["desk"]["opts"] = opts
    _want = [k for k in DESK_KINDS if k in opts or k in ("shop", "insurance", "stocks")]
    if tuple(_want) != tuple(_ST["desk"].get("kinds") or ()):
        _place_desk(_want)
    here_kind = None
    shop_here = desk.shop_here(me) if hasattr(desk, "shop_here") else None
    pos = int(getattr(me, "pos", -1))
    if shop_here or pos == 23:
        here_kind = "shop"
    elif pos == 4 and "night" in opts:
        here_kind = "night"
    elif pos in HERE_SQUARE:
        here_kind = HERE_SQUARE[pos]
    for kind, w in _ST["desk"]["btns"].items():
        if kind not in _want:
            continue
        o = opts.get(kind) or {}
        h = int(o.get("hours", 0) or 0)
        w["sub"].text = (o.get("reason") or (f"{h}h" if h else "free")) if live else "on your turn"
        usable = live and o and not o.get("disabled")
        w["btn"].color = color.white if usable else color.rgb32(214, 218, 228)
        w["rim"].color = _g("BRASS_HI", color.yellow) if (here_kind == kind and live) else _g("INK_DARK", color.black)
    note = ""
    if live and here_kind:
        o = opts.get(here_kind) or {}
        nm = shop_here or {16: "CTSE Exchange", 18: "FinePrint Mutual", 23: "Auto & Tech", 4: "Pawn & Refurb"}.get(pos, "")
        what = {"shop": "shopping", "insurance": "insurance", "stocks": "trading", "night": "the Night Market"}[here_kind]
        note = f"You're at {nm}: {what} is free here."
    _ST["desk"]["note"].text = note


def open_desk(kind):
    """Button / hotkey handler: hand the engine a desk pick while the hand is open."""
    gp = _g("gp")
    LS = _g("LATEST_STATE") or {}
    if getattr(gp, "DESK", None) is None:
        _toast("The City Desk is off in this rules edition.")
        return False
    if not LS.get("waiting_pick"):
        _toast(f"{DESK_ICON.get(kind, kind)} opens on your turn, while your hand is out.")
        return False
    _refresh_desk(force=True)
    o = (_ST["desk"]["opts"] or {}).get(kind) or {}
    if o.get("disabled"):
        _toast(f"{DESK_ICON.get(kind, kind)}: {o.get('reason') or 'not available now'}.")
        return False
    import grindline_desk as _gdk
    try:
        _G["play_sfx"]("ui_click")
    except Exception:
        pass
    _hover_off()
    if _g("big_card_root") is not None and _g("big_card_root").enabled:
        _g("set_highlighted_card")(None)
    LS["pending_play_snap"] = None
    LS["waiting_pick"] = False
    _g("clear_hand_ui")()
    _g("ANS_Q").put(_gdk.desk_pick(kind))
    _ST["checks"].setdefault("desk_opened", []).append(kind)
    return True


# --------------------------------------------------------------------------------------------------
# Card hover / click / double click / flip
# --------------------------------------------------------------------------------------------------
def _is_full_art(e):
    card = e.get("card") or {}
    cid = str(card.get("id", "")).lower()
    return bool(cid) and cid in (_g("KAWAII_FULL_CARD_TEX") or {})


def _text_side_tex(e):
    card = e.get("card") or {}
    key = (str(card.get("id", "")) or e.get("name", ""), e.get("act"), int(e.get("ch") or 0))
    if key in _ST["text_tex"]:
        return _ST["text_tex"][key]
    painter = _g("paint_procedural_kawaii_card_pil")
    if not callable(painter):
        return None
    try:
        flav = ""
        info = _g("_card_info_061")
        if callable(info):
            flav = (info(card.get("id", ""), card.get("name", "")) or {}).get("flavor", "")
        im = painter(card, act=e.get("act") or "shift", ch=int(e.get("ch") or 0), eff_str=str(e.get("eff") or ""),
                     rules_txt=str(e.get("rules") or ""), cc=int(e.get("cc") or 0), flavor_txt=flav)
        tx = _tex_from_pil(im)
    except Exception:
        tx = None
    _ST["text_tex"][key] = tx
    return tx


def _build_hover():
    kit = _g("UI_KIT_TEX") or {}
    hv = _ST["hover"]
    hv["glow"] = Entity(parent=camera.ui, model="quad", texture=kit.get("big_card_glow"), color=color.white,
                        scale=(0.33, 0.45), position=(0, -0.10, -0.084), enabled=False)
    hv["front"] = Entity(parent=camera.ui, model="quad", color=color.white, scale=(0.30, 0.42),
                         position=(0, -0.10, -0.09), enabled=False)
    hv["back"] = Entity(parent=camera.ui, model="quad", color=color.white, scale=(0.30, 0.42),
                        position=(0, -0.10, -0.09), enabled=False)
    hv["label"] = Text("", parent=camera.ui, position=(0, -0.325, -0.095), origin=(0, 0), scale=0.56,
                       color=_g("CREAM_HI", color.white), enabled=False)


def _gone(ent):
    """True when a UI entity has been destroyed (its NodePath is empty) or is missing (GEM-200)."""
    if ent is None:
        return True
    chk = getattr(ent, "is_empty", None)
    if not callable(chk):
        return False
    try:
        return bool(chk())
    except Exception:
        return True


def _hover_on(i):
    entries = _g("tray_entries") or []
    if not (0 <= i < len(entries)):
        return
    if _g("big_card_root") is not None and _g("big_card_root").enabled:
        return                                   # the Play window is open: no preview on top of it
    e = entries[i]
    if _gone(e.get("btn")) or _gone(e.get("rim")):
        return
    hv = _ST["hover"]
    hv["idx"] = i
    full = _is_full_art(e)
    ui_l = float(_g("UI_LEFT", -0.88))
    ui_r = float(_g("UI_RIGHT", 0.88))
    width = 0.30
    cx = max(ui_l + width * 0.5 + 0.01, min(ui_r - width * 0.5 - 0.26, float(e["btn"].x)))
    y = -0.07
    dim = color.white if e.get("playable") else color.rgb32(205, 208, 218)
    # 0.7.9 (Michael): hover shows the normal card, the text side, so the art in the rack stays clean
    side = _text_side_tex(e) if full else None
    hv["front"].position = (cx, y, -0.09)
    hv["back"].enabled = False
    hv["label"].text = ""                        # the dock line under the rack says how to open and play
    _ST["checks"]["hover_side"] = "text" if (full and side is not None) else ("normal" if not full else "art")
    hv["front"].texture = side if side is not None else e.get("tex")
    hv["front"].color = dim
    hv["front"].enabled = True
    hv["glow"].position = (hv["front"].x, y, -0.084)
    hv["glow"].enabled = bool(e.get("playable"))
    hv["label"].position = (cx, y - 0.225, -0.095)
    hv["label"].enabled = bool(hv["label"].text)
    if _g("HIGHLIGHT_IDX") != i:
        e["btn"].y = e["rim"].y = float(e["base_y"]) + 0.012
    try:
        _G["play_sfx"]("card_hover", min_interval=0.06)
    except Exception:
        pass


def _hover_off(i=None):
    hv = _ST["hover"]
    entries = _g("tray_entries") or []
    idx = hv.get("idx") if i is None else i
    if idx is not None and 0 <= idx < len(entries) and _g("HIGHLIGHT_IDX") != idx:
        e = entries[idx]
        if not (_gone(e.get("btn")) or _gone(e.get("rim"))):
            e["btn"].y = e["rim"].y = float(e["base_y"])
    if i is None or hv.get("idx") == i:
        hv["idx"] = None
        for k in ("front", "back", "glow", "label"):
            if hv.get(k) is not None:
                hv[k].enabled = False


def _click(i):
    """0.7.9 (Michael, Dec 20; replaces 0.7.6's Play-Card-only rule): a click opens the normal card window with
    Play Card once the double-click time has passed; a second click on the same card inside that time plays it
    straight from the rack."""
    c = _ST["click"]
    _hover_off(None)
    now = _pytime.time()
    if c.get("pending") == i and (now - float(c.get("t") or 0.0)) <= DOUBLE_CLICK_S:
        c.update({"slot": None, "pending": None, "t": 0.0})
        _double(i)
        return
    c.update({"slot": i, "pending": i, "t": now})


def _double(i):
    entries = _g("tray_entries") or []
    if not (0 <= i < len(entries)):
        return
    if not (_g("LATEST_STATE") or {}).get("waiting_pick"):
        _toast("Wait for your turn to play a card", 1.8)
        return
    e = entries[i]
    if _g("big_card_root") is not None and _g("big_card_root").enabled:
        _g("set_highlighted_card")(None)
    _ST["checks"]["double_click_played"] = e.get("name")
    if e.get("playable"):
        _g("choose_candidate")(e["cand"])
    else:
        _toast(f"Can't play {e.get('name')}: {e.get('reason') or 'not now'}", 2.2)


def _step_click():
    c = _ST["click"]
    if c["pending"] is None:
        return
    if (_pytime.time() - c["t"]) > DOUBLE_CLICK_S:
        i = c["pending"]
        c["pending"] = None
        entries = _g("tray_entries") or []
        if (_g("LATEST_STATE") or {}).get("waiting_pick") and 0 <= i < len(entries):
            _hover_off(None)
            _g("set_highlighted_card")(i)
            _ST["checks"]["click_opens_play_window"] = entries[i].get("name")


def _tray_hover(slot):
    """0.7.9: the frame loop's rack check calls this with the card under the pointer (or None). It used to open
    the Play window on hover, which hid the preview; now it only drives the hover preview."""
    hv = _ST["hover"]
    if slot == hv.get("idx"):
        return
    if slot is None:
        _hover_off(None)
    else:
        _hover_on(slot)


def card_text_side_tex(card, act="shift", ch=0, eff="", rules=""):
    """The normal (text) side of any card, for windows outside the rack (the Payday Pack)."""
    return _text_side_tex({"card": card, "name": card.get("name", ""), "act": act, "ch": ch, "eff": eff,
                           "rules": rules or card.get("text", ""), "cc": 0})


def _wrap_hand():
    orig = _G["build_hand_ui"]

    def _bh(*a, **k):
        res = orig(*a, **k)
        _hover_off(None)
        _ST["click"].update({"slot": None, "pending": None, "t": 0.0})
        for e in _g("tray_entries") or []:
            i = e["slot"]
            e["btn"].on_mouse_enter = Func(_hover_on, i)
            e["btn"].on_mouse_exit = Func(_hover_off, i)
            e["btn"].on_click = Func(_click, i)
        _refresh_desk(force=True)
        return res
    _G["build_hand_ui"] = _bh

    orig_clear = _G["clear_hand_ui"]

    def _ch(*a, **k):
        _hover_off(None)
        _ST["click"]["pending"] = None
        return orig_clear(*a, **k)
    _G["clear_hand_ui"] = _ch


def _wrap_flip():
    orig = _G["set_highlighted_card"]
    fl = _ST["flip"]
    root = _g("big_card_root")
    if root is not None:
        fl["hint"] = Text("", parent=root, position=(-0.235, 0.27, -0.02), origin=(0, 0), scale=0.56,
                          color=_g("CREAM_HI", color.white))

    def _flip():
        art = _g("big_card_art")
        if art is None or fl["back"] is None:
            return
        fl["on"] = not fl["on"]
        art.texture = fl["back"] if fl["on"] else fl["front"]
        if fl["hint"] is not None:
            fl["hint"].text = "Click the card to read it" if fl["on"] else "Click the card to see the art"
        _ST["checks"]["flipped"] = fl["on"]

    def _set(slot_i, *a, **k):
        res = orig(slot_i, *a, **k)
        fl.update({"on": False, "front": None, "back": None})
        art = _g("big_card_art")
        entries = _g("tray_entries") or []
        if slot_i is not None and 0 <= slot_i < len(entries) and art is not None:
            e = entries[slot_i]
            _hover_off(None)
            if _is_full_art(e):
                # 0.7.9: the window opens on the normal card (text side); a click on it shows the art
                side = _text_side_tex(e)
                fl["front"] = side if side is not None else e.get("tex")
                fl["back"] = e.get("tex") if side is not None else None
                art.texture = fl["front"]
                art.on_click = Func(_flip)
                if fl["hint"] is not None:
                    fl["hint"].text = "Click the card to see the art" if side is not None else ""
            else:
                if fl["hint"] is not None:
                    fl["hint"].text = ""
        return res
    _G["set_highlighted_card"] = _set
    _G["flip_big_card"] = _flip


# --------------------------------------------------------------------------------------------------
# Landing and bump windows
# --------------------------------------------------------------------------------------------------
DISTRICT_FILL = {"Southside": (255, 237, 222), "Northgate": (226, 236, 248), "Midtown": (236, 236, 244),
                 "Harborline": (255, 246, 214)}


def _open_square_window(menu):
    g = _G
    g["clear_modal_ui"]()
    LS = g["LATEST_STATE"]
    LS["waiting_modal"] = True
    opts = list(menu.get("options") or [])
    idx = int(menu.get("square_idx", -1) or 0)
    me = _me()
    box, txt, btn = g["_add_modal_box"], g["_add_modal_txt"], g["_add_modal_btn"]
    fill = DISTRICT_FILL.get(menu.get("district") or "", (255, 253, 246))
    box(1.16, 0.66, 0.0, 0.01, z=0.018, fill=color.white, tex=(g.get("UI_KIT_TEX") or {}).get("panel_large"))
    box(1.08, 0.060, 0.0, 0.29, z=0.008, fill=color.rgb32(36, 26, 24))
    box(0.40, 0.40, -0.33, 0.02, z=0.012, fill=color.rgb32(*fill))
    title = g["_no_bang"](menu.get("title") or "Crosstown")
    sq_word = f"#{idx:02d}  " if idx >= 0 else ""
    txt(sq_word + title, -0.52, 0.29, scale=0.80, origin=(-0.5, 0), col=g["CREAM_HI"], bold=True, colorize=False)
    if me is not None:
        txt(f"Cash {g['_fmt_money'](me.cash)}", 0.52, 0.29, scale=0.66, origin=(0.5, 0), col=g["BRASS_HI"], bold=True,
            colorize=False)
    tex = (g.get("SQUARE_TILE_TEX") or {}).get(idx)
    art = Entity(parent=g["modal_root"], model="quad", texture=tex, scale=(0.34, 0.34), position=(-0.33, 0.02, -0.01),
                 color=color.white, unlit=True)
    g["modal_btns"].append(art)
    flav = g["_no_bang"](str(menu.get("flavor") or ""))
    res_lines = [g["_no_bang"](str(x)) for x in (menu.get("result_lines") or []) if x]
    y = 0.20
    if flav:
        wrapped = "\n".join(textwrap.wrap(f"\"{flav}\"", width=40)[:3])
        txt(wrapped, -0.10, y, scale=0.64, origin=(-0.5, 0.5), col=g["MUTED_INK"], italic=True, colorize=False)
        y -= 0.035 * (wrapped.count("\n") + 1) + 0.03
    for ln in res_lines[:3]:
        wrapped = "\n".join(textwrap.wrap(ln, width=40)[:3])
        txt(wrapped, -0.10, y, scale=0.70, origin=(-0.5, 0.5), col=g["INK_DARK"], bold=True, colorize=True)
        y -= 0.035 * (wrapped.count("\n") + 1) + 0.02
    pick = [o for o in opts if str(o.get("key", "")) != ""]
    leave = [o for o in opts if str(o.get("key", "")) == ""]
    tok_map = {}
    by = min(y - 0.02, 0.02) if pick else -0.10
    for k, o in enumerate(pick[:4]):
        tok = str(o.get("key"))
        lbl = o.get("button_label") or o.get("label") or tok
        btn(f"[{tok.upper()}] {lbl}", tok, 0.20, by - k * 0.072, 0.62, 0.062, disabled=bool(o.get("disabled")),
            reason=o.get("disabled_reason") or "", primary=(k == 0 and not o.get("disabled")))
        if not o.get("disabled"):
            tok_map[tok.lower()] = tok
    lo = leave[0] if leave else {"label": "Continue"}
    btn(f"{lo.get('button_label') or lo.get('label') or 'Continue'} [Enter]", "", 0.20, -0.255, 0.46, 0.060,
        primary=not pick)
    LS["modal_tokens"] = list(tok_map.keys())
    LS["modal_meta"] = {"id": menu.get("id"), "tok_map": tok_map, "enter_val": "", "input_mode": "buttons"}
    g["modal_root"].enabled = True
    _ST["checks"].setdefault("square_windows", []).append(idx)
    try:
        g["play_sfx"]("ui_click")
    except Exception:
        pass


def _open_bump_window(menu):
    g = _G
    g["clear_modal_ui"]()
    LS = g["LATEST_STATE"]
    LS["waiting_modal"] = True
    box, txt, btn = g["_add_modal_box"], g["_add_modal_txt"], g["_add_modal_btn"]
    box(0.90, 0.40, 0.0, 0.02, z=0.018, fill=color.white, tex=(g.get("UI_KIT_TEX") or {}).get("panel_large"))
    box(0.84, 0.060, 0.0, 0.17, z=0.008, fill=color.rgb32(36, 26, 24))
    txt(g["_no_bang"](menu.get("title") or "Someone is on your square"), -0.40, 0.17, scale=0.78, origin=(-0.5, 0),
        col=g["CREAM_HI"], bold=True, colorize=False)
    txt("\n".join(textwrap.wrap(g["_no_bang"](menu.get("subtitle") or ""), width=56)[:2]), -0.40, 0.09, scale=0.66,
        origin=(-0.5, 0.5), col=g["INK_DARK"], colorize=False)
    opts = list(menu.get("options") or [])
    tok_map = {}
    bx = -0.20
    for o in opts:
        tok = str(o.get("key", ""))
        lbl = (o.get("button_label") or o.get("label") or "") + (" [B]" if tok == "b" else " [Enter]")
        btn(lbl, tok, bx, -0.08, 0.38, 0.066, primary=(tok == "b"))
        if tok:
            tok_map[tok] = tok
        bx += 0.40
    LS["modal_tokens"] = list(tok_map.keys())
    LS["modal_meta"] = {"id": "square_bump", "tok_map": tok_map, "enter_val": "", "input_mode": "buttons"}
    g["modal_root"].enabled = True
    _ST["checks"]["bump_window"] = True


def _wrap_menus():
    orig = _G["open_structured_menu_ui"]

    def _menu(menu, say_lines=None, prompt=""):
        mid = str((menu or {}).get("id") or "")
        if mid == "square_land":
            try:
                return _open_square_window(menu)
            except Exception as exc:
                print(f"[grindline_ui073] square window fell back: {exc}")
        if mid == "square_bump":
            try:
                return _open_bump_window(menu)
            except Exception as exc:
                print(f"[grindline_ui073] bump window fell back: {exc}")
        return orig(menu, say_lines, prompt)
    _G["open_structured_menu_ui"] = _menu


def _step_bumps():
    gp = _g("gp")
    if gp is None:
        return
    we = gp.PLAY.get("week_events") or {}
    wk = gp.PLAY.get("week")
    st = _g("standees") or {}
    for seat, evs in list(we.items()):
        for n, ev in enumerate(list(evs)):
            if ev.get("type") != "move" or ev.get("kind") != "bump":
                continue
            key = (wk, seat, n)
            if key in _ST["seen_bumps"]:
                continue
            _ST["seen_bumps"].add(key)
            me = _me()
            mover_human = me is not None and ev.get("by") == getattr(me, "name", None)
            target_human = me is not None and seat == getattr(me, "name", None)
            if mover_human or target_human:
                _toast(ev.get("caption") or "Bump", 3.0)
            if seat in st and not target_human:
                try:
                    st[seat].hop_to_square(int(ev.get("to_sq", 0)), from_sq=int(ev.get("from_sq", 0)))  # 0.7.5 board: ids, not % 28
                except Exception:
                    pass
            _ST["checks"]["bumps_seen"] = _ST["checks"].get("bumps_seen", 0) + 1


def _patch_walk_title():
    """Your piece walking backwards after a bump says so on the banner."""
    t = _g("roll_title_txt")
    if t is None:
        return
    _ST["walk_title"] = t


class _UI073Driver(Entity):
    def update(self):
        try:
            _step_click()
            _refresh_desk()
            _step_town()
            _step_bumps()
            t = _ST.get("walk_title")
            aw = _g("ANIM_WALK_STATE") or {}
            if t is not None and aw.get("active") and aw.get("who") == "You":
                me = _me()
                gp = _g("gp")
                evs = (gp.PLAY.get("week_events") or {}).get(getattr(me, "name", ""), []) if (gp and me) else []
                if evs and evs[-1].get("kind") == "bump" and t.text == "WALKING CROSSTOWN":
                    t.text = "BUMPED BACK"
        except Exception as exc:
            if not _ST.get("err_printed"):
                _ST["err_printed"] = True
                print(f"[grindline_ui073] update: {exc}")

    def input(self, key):
        LS = _g("LATEST_STATE") or {}
        if LS.get("heart_text_active") or (_g("modal_root") is not None and _g("modal_root").enabled):
            return
        if key in DESK_KEYS and LS.get("waiting_pick"):
            open_desk(DESK_KEYS[key])


def install(g):
    """Called once by grindline3d.py with its globals() after grindline_ui072.install()."""
    global _G
    _G = g
    _load_town()
    _build_desk()
    _build_hover()
    _wrap_hand()
    _wrap_flip()
    _G["TRAY_HOVER_HOOK"] = _tray_hover
    _G["card_text_side_tex"] = card_text_side_tex
    _wrap_menus()
    _patch_walk_title()
    g["UI073_STATE"] = _ST
    g["open_desk"] = open_desk
    g["UI073_DRIVER"] = _UI073Driver()
    return True

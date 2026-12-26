#!/usr/bin/env python3
"""GRINDLINE 0.7.4 interface layer, installed by grindline3d.py after grindline_ui073.py and before app.run().

  Roster      The "What rivals did" card that sat over the top-right of the board is gone. A tidy roster on the left
              lists every player: colour, portrait, name, tier and job, cash and Joy, plus last week's line for each
              rival. Click a row for that player's stat sheet. R (or the Rivals button) folds it to names only.
  Name tags   Players who share a square stack their name tags in a neat staircase instead of on top of each other.
  Ticker      The scrolling band no longer runs out to the left of the CROSSTOWN chip.
  Board map   The small board map hides in the miniature (whole board) view, where it only repeated the table.
  Districts   Walking into a new district shows its welcome sign with a short line about the place and plays a
              little chime (grindline_districts.json; original jingle synthesised in grindline_audio.py).
  Windows     Shop, Gear, Insurance, Stocks, Night Market, Barnaby and the new-game screens draw their choices as a
              row of big, evenly spaced cards (name, cost, what it does) in one framed window, Talisman style.
  Life        A few birds circle over the town; the trees painted on the mat get small 3D tree tops that sway.

Everything is looked up in the game's globals dict at call time, like the 0.7.2 and 0.7.3 layers.
"""
from __future__ import annotations

import json
import math
import os
import re
import time as _pytime

from ursina import Button, Entity, Func, Text, Texture, camera, color

HERE = os.path.dirname(os.path.abspath(__file__))
_G = {}
_ST = {
    "roster": {"root": None, "rows": [], "folded": False, "last": 0.0, "key": None},
    "district": {"last": None, "root": None, "t0": 0.0, "hold": 2.4, "seen": set()},
    "birds": [],
    "trees": [],
    "mask": None,
    "checks": {},
}
ROW_ORDER = ("You", "Tanner Vance", "Sloane Mercer", "Devon Cho")


def _g(name, default=None):
    return _G.get(name, default)


def _gp():
    return _g("gp")


def _players():
    LS = _g("LATEST_STATE") or {}
    pl = list(LS.get("players") or _g("SEASON_PLAYERS") or [])
    return pl


def _seat_key(q):
    return "You" if getattr(q, "human", False) else getattr(q, "name", "?")


# --------------------------------------------------------------------------------------------------
# Roster (left column)
# --------------------------------------------------------------------------------------------------
R_W = 0.330                # 0.7.16: wider, so the larger roster lines are not shrunk to fit (was 0.300)
R_ROW_H = 0.074
R_FOLD_H = 0.040


def _roster_top():
    return 0.322


def _build_roster():
    ui_l = float(_g("UI_LEFT", -0.86))
    ink = _g("INK_DARK", color.black)
    root = Entity(parent=camera.ui, z=0.04)
    hdr_bg = Entity(parent=root, model="quad", scale=(R_W, 0.030), position=(ui_l + R_W * 0.5, _roster_top(), 0.01),
                    color=color.rgba32(36, 26, 24, 228), unlit=True)
    hdr = Text("PLAYERS", parent=root, position=(ui_l + 0.012, _roster_top() + 0.001, -0.01), origin=(-0.5, 0),
               scale=0.56, color=_g("BRASS_HI", color.yellow))
    hint = Text("", parent=root,
                position=(ui_l + R_W - 0.112, _roster_top() + 0.001, -0.01), origin=(0.5, 0), scale=0.54,
                color=color.rgb32(214, 200, 176))
    save_btn = Button(text="", parent=root, model="quad", scale=(0.094, 0.026),
                      position=(ui_l + R_W - 0.052, _roster_top(), -0.005),
                      color=_g("BRASS_HI", color.yellow), highlight_color=color.rgb32(255, 236, 160))
    save_txt = Text("Save  F5", parent=root, origin=(0, 0), scale=0.54, color=_g("INK_DARK", color.black),
                    position=(ui_l + R_W - 0.052, _roster_top() + 0.001, -0.012))
    save_btn.on_click = Func(_do_save)
    _ST["roster"]["save_btn"] = save_btn
    _ST["roster"]["save_txt"] = save_txt
    rows = []
    for i, who in enumerate(ROW_ORDER):
        rows.append(_build_row(root, i, who, ui_l, ink))
    _ST["roster"].update({"root": root, "rows": rows, "hdr": hdr, "hdr_bg": hdr_bg, "hint": hint})
    _layout_roster()


def _roster_tip(row, who):
    """0.8.2: the note on a player's row: the lines on it, in full."""
    import grindline_tips082 as tips
    me = str(row.get("name").text or who)
    if str(row.get("who") or who) == "You":
        return me, "This is you. Click for your whole page: job, money, cards, home and skills."
    return tips.for_tag("roster", who=me)


def _build_row(root, i, who, ui_l, ink):
    rc = (_g("RIVAL_COL") or {}).get(who, _g("BRASS_HI", color.yellow))
    kit = _g("UI_KIT_TEX") or {}
    row = {"who": who}
    row["bg"] = Button(text="", parent=root, model="quad", texture=kit.get("panel_small"),
                       scale=(R_W, R_ROW_H - 0.006), position=(ui_l + R_W * 0.5, 0, 0.01), color=color.white,
                       highlight_color=color.rgb32(255, 244, 214))
    row["bg"]._bubble_skip = True
    row["bar"] = Entity(parent=root, model="quad", scale=(0.008, R_ROW_H - 0.020), color=rc, unlit=True,
                        position=(ui_l + 0.012, 0, -0.005))
    row["pic_bg"] = Entity(parent=root, model="quad", scale=(0.052, 0.052), color=color.rgb32(255, 250, 240), unlit=True,
                           position=(ui_l + 0.046, 0, -0.005))
    row["pic"] = Entity(parent=root, model="quad", scale=(0.046, 0.050), color=color.white, unlit=True,
                        position=(ui_l + 0.046, 0, -0.008))
    row["name"] = Text(who.split()[0], parent=root, origin=(-0.5, 0), scale=0.62, color=ink,
                       position=(ui_l + 0.080, 0, -0.01))
    row["stats"] = Text("", parent=root, origin=(-0.5, 0), scale=0.56, color=_g("INK_DARK", color.black),
                        position=(ui_l + 0.080, 0, -0.01))
    row["note"] = Text("", parent=root, origin=(-0.5, 0), scale=0.52, color=color.rgb32(96, 74, 62),
                       position=(ui_l + 0.080, 0, -0.01))
    osh = _g("open_stat_sheet")
    if callable(osh):
        row["bg"].on_click = lambda w=who: _g("open_stat_sheet")(w)     # looked up at click time (0.7.6 wraps it)
        row["bg"].tip082 = lambda r=row, w=who: _roster_tip(r, w)
    return row


def _layout_roster():
    st = _ST["roster"]
    folded = st["folded"]
    y = _roster_top() - 0.015 - (0.026 if folded else 0.040)
    h = R_FOLD_H if folded else R_ROW_H
    ui_l = float(_g("UI_LEFT", -0.86))
    for row in st["rows"]:
        row["bg"].x, row["bar"].x = ui_l + R_W * 0.5, ui_l + 0.012       # follow the window's left edge
        row["pic_bg"].x = row["pic"].x = ui_l + 0.046
        row["bg"].scale_y = h - 0.006
        row["bg"].y = y
        row["bar"].y = y
        row["bar"].scale_y = h - 0.018
        for k in ("pic_bg", "pic"):
            row[k].y = y
            row[k].enabled = not folded and row["who"] != "(nobody)"
        if folded:
            row["name"].y = y
            row["name"].x = row["bar"].x + 0.016
            row["stats"].enabled = True
            row["stats"].y = y
            row["stats"].x = row["bar"].x + 0.105
            row["note"].enabled = False
        else:
            row["name"].x = row["pic"].x + 0.034
            row["stats"].x = row["note"].x = row["name"].x
            row["name"].y = y + 0.020
            row["stats"].y = y + 0.000
            row["note"].y = y - 0.020
            row["stats"].enabled = True
            row["note"].enabled = True
        y -= h


def _fit(txt_ent, max_w, base):
    """Shrink a Text until it fits max_w (screen units); never cut it."""
    txt_ent.scale = base
    try:
        # Ursina's Text.width is unreliable before the first frame; estimate from the glyph count instead
        lines = str(getattr(txt_ent, "raw_text", None) or txt_ent.text).split(chr(10))
        n = max(len(ln) for ln in lines) if lines else 0
        w = n * 0.0108 * base
        tw = _g("text_width_0716")             # r2: measured with the real font; the estimate let notes run off the row
        if callable(tw):
            w = max(float(tw(ln, base, False)) for ln in lines)
        if w > max_w and w > 0:
            txt_ent.scale = max(base * 0.72, base * max_w / w)
    except Exception:
        pass


def _refresh_roster(force=False):
    st = _ST["roster"]
    root = st["root"]
    if root is None:
        return
    modal = _g("modal_root")
    root.enabled = not (modal is not None and modal.enabled and _g("LATEST_STATE", {}).get("waiting_modal")
                        and (_g("LATEST_STATE", {}).get("modal_meta") or {}).get("id") in ("title_screen", "field_guide"))
    old = _g("rivals_summary_root")
    if old is not None and old.enabled:
        old.enabled = False
    now = _pytime.time()
    if not force and now - st["last"] < 0.5:
        return
    st["last"] = now
    gp = _gp()
    players = _players()
    by_seat = {_seat_key(q): q for q in players}
    LS = _g("LATEST_STATE") or {}
    notes = {}
    for who_nm, line in (LS.get("rival_summary") or []):
        s = str(line)
        if ":" in s[:16]:
            s = s.split(":", 1)[1].strip()
        notes[who_nm] = s
    data = (gp.PLAY.get("data") if gp else None) or LS.get("data")
    standees = _g("standees") or {}
    for row in st["rows"]:
        q = by_seat.get(row["who"])
        if q is None and row["who"] != "You":
            # a hot-seat game: rows follow the seats in play
            pass
        if q is None:
            for k in ("bg", "bar", "pic_bg", "pic", "name", "stats", "note"):
                row[k].enabled = False
            continue
        for k in ("bg", "bar", "name", "stats"):
            row[k].enabled = True
        disp = LS.get("player_display_name") if row["who"] == "You" else None
        nm = (disp or getattr(q, "name", row["who"])).split()[0]
        row["name"].text = nm
        tier = int(getattr(q, "tier", 1) or 1)
        try:
            job = q.role_title
        except Exception:
            job = ""
        cash = int(round(float(getattr(q, "cash", 0) or 0)))
        joy = None
        try:
            if data is not None:
                m = q.meters(data, gp.PLAY.get("prices") or {}, gp.PLAY.get("deeds_by_id") or {})
                joy = int(m.get("joy", 0)) if isinstance(m, dict) else None
        except Exception:
            joy = None
        if st["folded"]:
            row["stats"].text = f"tier {tier}  ·  " + (f"-${-cash:,}" if cash < 0 else f"${cash:,}")
            _fit(row["stats"], R_W - 0.115, 0.56)
        else:
            bits = [str(job).strip() or f"tier {tier}", f"-${-cash:,}" if cash < 0 else f"${cash:,}"]
            if joy is not None:
                bits.append(f"Joy {joy}")
            row["stats"].text = "  ·  ".join(bits)
            _fit(row["stats"], R_W - 0.092, 0.56)
            row["note"].text = notes.get(getattr(q, "name", ""), "") if row["who"] != "You" else (
                f"at {(_g('SPACE_BY_IDX') or {}).get(int(getattr(q, 'pos', 0)), {}).get('short', '')}")
            _nt, _tw16 = str(row["note"].text), _g("text_width_0716")
            if callable(_tw16):                # two pieces of news that cannot fit a readable line: keep the newer
                while ", " in _nt and float(_tw16(_nt, 0.52 * 0.86, False)) > R_W - 0.092:
                    _nt = _nt.split(", ", 1)[1]
                if _nt != str(row["note"].text):
                    row["note"].text = _nt
            _fit(row["note"], R_W - 0.092, 0.52)
            row["note"].enabled = True
        stn = standees.get(row["who"])
        if stn is not None and not st["folded"]:
            try:
                row["pic"].texture = stn.figure.texture
                row["pic"].enabled = row["pic_bg"].enabled = True
            except Exception:
                pass
    st["checks_rows"] = sum(1 for r in st["rows"] if r["bg"].enabled)
    _ST["checks"]["roster_rows"] = st["checks_rows"]


def _toggle_roster(open_flag=None, user_action=False):
    st = _ST["roster"]
    st["folded"] = (not st["folded"]) if open_flag is None else (not bool(open_flag))
    if user_action:
        _G["RIVALS_USER_PINNED"] = not st["folded"]                       # remember the player's own choice
    _layout_roster()
    _refresh_roster(force=True)


# --------------------------------------------------------------------------------------------------
# Name tags, ticker mask, board map
# --------------------------------------------------------------------------------------------------
def _stagger_tags():
    st = _g("standees") or {}
    cam = _g("CAM") or {}
    mini = bool(cam.get("mini"))
    groups = {}
    for who, s in st.items():
        try:
            if not s.enabled:
                continue
            groups.setdefault(int(s.pos_idx), []).append(s)
        except Exception:
            continue
    base, step = (3.92, 0.88) if mini else (1.28, 0.52)          # 0.7.18 (NetRunner): the tags still covered each other
    for grp in groups.values():
        grp.sort(key=lambda s: getattr(s, "slot_i", 0))
        for k, s in enumerate(grp):
            want = base + (k * step if len(grp) > 1 else 0.0)
            try:
                if abs(s.name_pill.y - want) > 1e-3:
                    s.name_pill.y = want
                    if hasattr(s, "badge"):
                        s.badge.y = want + (0.70 if mini else 0.28)
            except Exception:
                pass


def _build_mask():
    U072 = _g("UI072_STATE") or {}
    band = (U072.get("band") or {})
    b = band.get("band")
    chip = band.get("chip_shadow")
    if b is None or chip is None:
        return
    asp = float(getattr(camera, "aspect_ratio", 16 / 9))
    left_edge = -asp * 0.5 - 0.02
    right = chip.x - chip.scale_x * 0.5 + 0.001
    w = max(0.0, right - left_edge)
    m = Entity(parent=camera.ui, model="quad", color=b.color, scale=(w, chip.scale_y + 0.002),
               position=(left_edge + w * 0.5, chip.y, -0.016), unlit=True)
    _ST["mask"] = m
    _ST["checks"]["ticker_mask"] = True


def _step_minimap():
    cam = _g("CAM") or {}
    mini = bool(cam.get("mini")) or float(cam.get("dist", 0)) > 40.0
    for nm in ("mm_root", "mm_title", "mm_title_bg"):
        e = _g(nm)
        if e is not None and e.enabled == mini:
            e.enabled = not mini


# --------------------------------------------------------------------------------------------------
# District welcome sign
# --------------------------------------------------------------------------------------------------
def _load_districts():
    p = os.path.join(HERE, "grindline_districts.json")
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f).get("districts", {})
    except Exception:
        return {}


def _build_district_sign():
    ui_l = float(_g("UI_LEFT", -0.86))
    root = Entity(parent=camera.ui, z=-0.08, enabled=False)
    kit = _g("UI_KIT_TEX") or {}
    w, h = 0.50, 0.112
    x = ui_l + R_W + 0.035 + w * 0.5
    y = 0.272
    shadow = Entity(parent=root, model="quad", scale=(w + 0.012, h + 0.012), position=(x + 0.006, y - 0.006, 0.02),
                    color=color.rgba32(36, 26, 24, 120), unlit=True)
    panel = Entity(parent=root, model="quad", texture=kit.get("panel_small"), scale=(w, h), position=(x, y, 0.01),
                   color=color.white, unlit=True)
    bar = Entity(parent=root, model="quad", scale=(w - 0.030, 0.012), position=(x, y + h * 0.5 - 0.020, 0.0),
                 color=_g("BRASS_HI", color.yellow), unlit=True)
    title = Text("", parent=root, origin=(0, 0), position=(x, y + 0.010, -0.01), scale=1.25, color=_g("INK_DARK", color.black))
    sub = Text("", parent=root, origin=(0, 0), position=(x, y - 0.030, -0.01), scale=0.56, color=_g("MUTED_INK", color.gray))
    _ST["district"].update({"root": root, "panel": panel, "bar": bar, "title": title, "sub": sub, "x": x, "y": y,
                            "data": _load_districts()})


def _show_district(name):
    d = _ST["district"]
    info = (d.get("data") or {}).get(name, {})
    d["title"].text = info.get("sign", name.upper())
    d["sub"].text = info.get("line", "")
    _fit(d["sub"], 0.47, 0.56)
    dc = (_g("DCOL") or {}).get(name)
    if dc:
        d["bar"].color = dc[0]
        d["title"].color = dc[2] if len(dc) > 2 else _g("INK_DARK", color.black)
    d["root"].enabled = True
    d["t0"] = _pytime.time()
    d["root"].y = 0.20
    ps = _g("play_sfx")
    if callable(ps):
        try:
            ps("district_jingle", min_interval=1.0)
        except Exception:
            pass
    _ST["checks"]["district_signs"] = _ST["checks"].get("district_signs", 0) + 1
    _ST["checks"]["last_district_sign"] = name


def _step_district():
    d = _ST["district"]
    if d["root"] is None:
        return
    st = (_g("standees") or {}).get("You")
    sp_by = _g("SPACE_BY_IDX") or {}
    LS = _g("LATEST_STATE") or {}
    if LS.get("waiting_modal") and d["root"].enabled:       # 0.7.6: the sign never sits over an open window
        d["root"].enabled = False
    if st is not None and int(LS.get("week") or 0) >= 1:
        try:
            dist = sp_by[int(st.pos_idx)]["district"]
        except Exception:
            dist = None
        busy = getattr(_g("roll_banner_root"), "enabled", False)
        if dist and dist != d["last"] and not busy:        # 0.7.18: the sign waits for a message in the same place
            if d["last"] is not None:
                _show_district(dist)
            d["last"] = dist
    if d["root"].enabled:
        t = _pytime.time() - d["t0"]
        if t < 0.25:
            d["root"].y = 0.20 * (1.0 - t / 0.25) ** 2
        elif t < 0.25 + d["hold"]:
            d["root"].y = 0.0
        elif t < 0.55 + d["hold"]:
            d["root"].y = 0.20 * ((t - 0.25 - d["hold"]) / 0.30) ** 2
        else:
            d["root"].enabled = False


# --------------------------------------------------------------------------------------------------
# Ambient life
# --------------------------------------------------------------------------------------------------
def _build_life():
    town = _g("town_root")
    if town is None:
        return
    lots = _g("LOTS074") or {}
    for k in range(0 if _g("BOARD082") else 4):                    # 0.8.2: up close these birds were white blocks over the squares
        body = Entity(parent=town, model="sphere", scale=(0.16, 0.12, 0.22),
                      color=color.rgb32(255, 255, 255) if k % 2 == 0 else color.rgb32(255, 236, 160), unlit=True)
        wl = Entity(parent=body, model="quad", scale=(1.9, 0.5, 1), position=(-0.9, 0.1, 0), color=body.color,
                    double_sided=True, unlit=True)
        wr = Entity(parent=body, model="quad", scale=(1.9, 0.5, 1), position=(0.9, 0.1, 0), color=body.color,
                    double_sided=True, unlit=True)
        _ST["birds"].append({"e": body, "wl": wl, "wr": wr, "cx": (-9.0, 9.0, -2.0, 4.0)[k], "cz": (2.0, -1.5, 7.5, -8.0)[k],
                             "r": (4.5, 5.2, 3.6, 4.0)[k], "y": (4.2, 4.8, 5.4, 3.8)[k], "sp": (0.22, -0.18, 0.26, -0.2)[k],
                             "ph": k * 1.7})
    # little 3D tree crowns over the painted trees, swaying a touch
    for x, z in (lots.get("trees") or [])[:46]:
        trunk = Entity(parent=town, model="cube", position=(x, 0.16, z + 0.05), scale=(0.07, 0.32, 0.07),
                       color=color.rgb32(185, 129, 84), unlit=True)
        crown = Entity(parent=town, model="sphere", position=(x, 0.46, z + 0.05), scale=(0.40, 0.36, 0.40),
                       color=color.rgb32(123, 211, 137), unlit=True)
        _ST["trees"].append((crown, x, z))
    _ST["checks"]["life"] = {"birds": len(_ST["birds"]), "trees": len(_ST["trees"])}


def _step_life():
    t = _pytime.time()
    for b in _ST["birds"]:
        a = b["ph"] + t * b["sp"]
        e = b["e"]
        e.x = b["cx"] + math.cos(a) * b["r"]
        e.z = b["cz"] + math.sin(a) * b["r"] * 0.7
        e.y = b["y"] + math.sin(t * 1.3 + b["ph"]) * 0.15
        e.rotation_y = -math.degrees(a) + (180 if b["sp"] > 0 else 0)
        flap = math.sin(t * 9.0 + b["ph"]) * 35.0
        b["wl"].rotation_z = flap
        b["wr"].rotation_z = -flap
    for k, (crown, x, z) in enumerate(_ST["trees"]):
        crown.x = x + math.sin(t * 0.9 + k) * 0.018


def _do_save():
    fn = _g("save_game")
    if not callable(fn):
        return
    ok, msg = fn("slot1")
    tf = _g("show_action_toast")
    if callable(tf):
        tf(msg, 4.5)
        (_g("TOAST_STATE") or {})["until"] = _pytime.time() + 4.5      # PC-Ops: gone in a second at the Instant speed
    _ST["checks"]["manual_saves"] = _ST["checks"].get("manual_saves", 0) + (1 if ok else 0)
    _ST["checks"]["last_save_msg"] = msg


def _step_save_notes():
    LS = _g("LATEST_STATE") or {}
    tf = _g("show_action_toast")
    if LS.get("restore_done"):
        LS["restore_done"] = False
        rb = _g("refresh_board_and_hud")
        st = _g("standees") or {}
        try:
            for q in list(LS.get("players") or []):
                key = "You" if getattr(q, "human", False) else q.name
                if key in st:
                    st[key].walk_to_square(int(q.pos), jump=True)
        except Exception:
            pass
        if callable(rb):
            try:
                rb(jump=True)
            except Exception:
                pass
        _ST["restore_toast_pending"] = True
    if _ST.get("restore_toast_pending") and LS.get("restore_result"):
        _ST["restore_toast_pending"] = False
        res = LS.pop("restore_result")
        lbl = LS.get("restore_label") or ""
        _ST["checks"]["restore_result"] = res
        if callable(tf):
            if res == "ok":
                tf(f"Welcome back. {lbl}", 3.2)
            else:
                _note("Your season is back, with a difference", "The game has changed since you saved, so a few numbers may not be the ones you left. The season carries on from here.")
    if LS.get("autosave_msg"):
        msg = LS.pop("autosave_msg")
        _ST["checks"]["autosaves"] = _ST["checks"].get("autosaves", 0) + 1
        sb = _ST["roster"].get("save_txt")
        if sb is not None:
            sb.text = "Saved"
            _ST["save_flash_until"] = _pytime.time() + 2.0
    if _ST.get("save_flash_until") and _pytime.time() > _ST["save_flash_until"]:
        _ST["save_flash_until"] = None
        sb = _ST["roster"].get("save_txt")
        if sb is not None:
            sb.text = "Save  F5"
    if LS.get("save_notice") and callable(tf):
        _note("About your saved season", LS.pop("save_notice"))


def _note(title, words):
    """0.7.17: something about a save is said in a window with one button. As a line at the top of the screen it was gone
    before anyone had read it (Dexter, NetRunner)."""
    fn = _g("note_window_0717")
    if callable(fn):
        fn(title, words)
    elif callable(_g("show_action_toast")):
        _g("show_action_toast")(words, 6.0)


class _UI074Driver(Entity):
    def input(self, key):
        from ursina import held_keys
        if key == "f5" or (key == "s" and held_keys["control"]):
            _do_save()

    def update(self):
        try:
            _step_save_notes()
            _refresh_roster()
            _stagger_tags()
            _step_minimap()
            _step_district()
            _step_life()
        except Exception as exc:
            if not _ST.get("err_printed"):
                _ST["err_printed"] = True
                print(f"[grindline_ui074] update: {exc}")


# --------------------------------------------------------------------------------------------------
# Card windows (Talisman-clean): one framed window, the choices as a row of big evenly spaced cards
# --------------------------------------------------------------------------------------------------
CARD_MENUS = {"desk_shop", "desk_gear", "desk_insurance", "desk_stocks", "desk_nightmarket", "nm_barnaby",
              "title_mode", "title_expansions", "property_addons", "property_signature", "property_visit",
              "lottery_tickets"}
PICK_BTN_0716 = {"role_draft": "Keep this card", "role_retire": "Let This One Go", "title_mode": "Play this length", "desk_shop": "Go in"}
CARD_ACCENT = {"store": (122, 196, 170), "buy": (122, 196, 170), "stall": (240, 170, 92), "deal": (196, 142, 214),
               "expansion": (240, 170, 92), "sell": (231, 132, 120)}
CHAR_W = 0.0118 * 1.18                      # width of one glyph per unit of Text scale (generous, so text never runs over)   # 0.7.10: lines ran past the card edge in the Insurance window


def _wrap(text, width_units, scale, max_lines, bold=False):
    import textwrap as _tw
    cpl = max(8, int(width_units / (CHAR_W * scale * (1.32 if bold else 1.0))))
    lines = _tw.wrap(str(text or ""), width=cpl)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        last = lines[-1]
        lines[-1] = (last[: max(0, cpl - 1)].rstrip(" ,.;·") + "…") if len(last) >= cpl - 1 else last + "…"
    return lines


_ART_CACHE = {}


def _art_tex(rel):
    """0.7.6: (texture, height/width) for an option's "art" path, or None when the picture isn't there."""
    if not rel:
        return None
    if rel in _ART_CACHE:
        return _ART_CACHE[rel]
    out = None
    try:
        from PIL import Image
        pth = rel if os.path.isabs(rel) else os.path.join(HERE, rel)
        if os.path.isfile(pth):
            im = Image.open(pth).convert("RGBA")
            out = (Texture(im), im.size[1] / float(max(1, im.size[0])))
    except Exception:
        out = None
    _ART_CACHE[rel] = out
    return out


def _group_key(mid, o):
    k = str(o.get("key", ""))
    if mid == "desk_stocks" and len(k) >= 2 and k[0] in "bs" and k[1:].isdigit():
        return "t" + k[1:]
    if mid == "desk_insurance" and len(k) >= 2 and k[0] in "sr" and k[1:].isdigit():
        return "p" + k[1:]
    return None


def _card_groups(menu):
    mid = str(menu.get("id") or "")
    cards, bottom, leave = [], [], None
    groups = {}
    for o in menu.get("options") or []:
        k = str(o.get("key", ""))
        if k == "" or o.get("category") == "leave":
            leave = o
            continue
        if o.get("category") == "action" or (o.get("primary") and k == "go"):
            bottom.append(o)
            continue
        gk = _group_key(mid, o)
        if gk:
            if gk not in groups:
                groups[gk] = {"group": True, "subs": []}
                cards.append(groups[gk])
            groups[gk]["subs"].append(o)
        else:
            cards.append({"group": False, "subs": [o]})
    return cards, bottom, leave


def _card_title(mid, card):
    o = card["subs"][0]
    if mid == "desk_stocks":
        return str(o.get("label", "")).replace("Buy ", "").replace("Sell ", "")
    if mid == "desk_insurance":
        return str(o.get("label", "")).replace(" Standard", "").replace(" Cut-Rate", "")
    return str(o.get("label", ""))


def _open_card_window(menu):
    g = _G
    mid = str(menu.get("id") or "")
    cards, bottom, leave = _card_groups(menu)
    n = len(cards)
    if n == 0 or n > 10:
        return False
    g["clear_modal_ui"]()
    LS = g["LATEST_STATE"]
    LS["waiting_modal"] = True
    LS["heart_text_active"] = False
    LS["num_input_buf"] = ""
    g["modal_title"].text = ""
    g["modal_body"].text = ""
    ink = g.get("INK_DARK", color.black)
    muted = g.get("MUTED_INK", color.gray)
    box, txt = g["_add_modal_box"], g["_add_modal_txt"]
    box(1.30, 0.78, 0.0, 0.01, z=0.018, fill=color.white, tex=(g.get("UI_KIT_TEX") or {}).get("panel_large"))
    box(1.22, 0.060, 0.0, 0.348, z=0.008, fill=color.rgb32(36, 26, 24))
    title = g["_no_bang"](menu.get("title") or "")
    txt(title, -0.575, 0.348, scale=0.80, origin=(-0.5, 0), col=g.get("CREAM_HI", color.white), bold=True, colorize=False)
    me_p = g["gp"].PLAY.get("me") if g.get("gp") else None
    if me_p is not None and not mid.startswith("title_"):
        txt(f"Cash {g['_fmt_money'](me_p.cash)}", 0.575, 0.348, scale=0.70, origin=(0.5, 0),
            col=g.get("BRASS_HI", color.yellow), bold=True, colorize=False)
    sub = g["_no_bang"](menu.get("subtitle") or "")
    sub_lines = _wrap(sub, 1.15, 0.60, 2)
    txt(chr(10).join(sub_lines), -0.575, 0.300, scale=0.60, origin=(-0.5, 0.5), col=ink)
    cols = n if n <= 5 else (4 if n <= 8 else 5)
    if mid == "title_expansions" and n in (5, 6):
        cols = 3                              # wider cards, so each expansion's line fits
    rows = (n + cols - 1) // cols
    gap = 0.022
    area_top, area_bot = 0.228, -0.232
    if not bottom and not leave:
        area_bot = -0.340                     # r2: nothing under the cards, so they may use that room (Retire a card)
    cw = min(0.36, (1.16 - gap * (cols - 1)) / cols)
    ch = min(0.40 if mid != "desk_insurance" else 0.30, (area_top - area_bot - gap * (rows - 1)) / rows)   # r2: stocks get the full height
    total_w = cols * cw + (cols - 1) * gap
    tok_map = {}
    first = None
    for i, card in enumerate(cards):
        r, c = divmod(i, cols)
        in_row = min(cols, n - r * cols)
        row_w = in_row * cw + (in_row - 1) * gap
        cx = -row_w * 0.5 + cw * 0.5 + c * (cw + gap)
        cy = area_top - ch * 0.5 - r * (ch + gap)
        subs = card["subs"]
        o0 = subs[0]
        all_dis = all(bool(o.get("disabled")) for o in subs)
        acc = CARD_ACCENT.get(o0.get("category") or "", (150, 170, 200))
        box(cw + 0.010, ch + 0.010, cx, cy, z=0.006, fill=ink)
        top = cy + ch * 0.5
        left = cx - cw * 0.5 + 0.016
        if not card["group"]:
            tok = str(o0.get("key", ""))
            fill = color.rgb32(236, 238, 242) if all_dis else color.rgb32(255, 251, 240)
            b = Button(text="", parent=g["modal_root"], model="quad", scale=(cw, ch), position=(cx, cy, 0.004),
                       color=fill, highlight_color=g.get("BRASS_HI", color.yellow) if not all_dis else fill)
            if all_dis:
                b.on_click = Func(g["show_action_toast"], g["_no_bang"](o0.get("disabled_reason") or "Not available right now"), 2.2)
            else:
                b.on_click = Func(g["answer_modal"], tok)
                tok_map[tok.lower()] = tok
                first = first or tok
            g["modal_btns"].append(b)
        else:
            box(cw, ch, cx, cy, z=0.004, fill=color.rgb32(255, 251, 240))
        box(cw, 0.014, cx, top - 0.007, z=0.002, fill=color.rgb32(*acc) if not all_dis else color.rgb32(190, 196, 206))
        # title, cost, what it does, a line of flavour (sizes fixed so every window reads the same)
        LH = 0.040
        ts = 0.80 if cw >= 0.26 else 0.72
        t_lines = _wrap(_card_title(mid, card), cw - 0.03, ts, 2, bold=True)
        y = top - 0.034
        txt(chr(10).join(t_lines), left, y, scale=ts, origin=(-0.5, 0.5), col=ink, bold=True, colorize=False, z=-0.02)
        y -= LH * ts * len(t_lines) + 0.014
        art = _art_tex(o0.get("art")) if not card["group"] else None      # 0.7.6: a picture on the card (homes)
        if art is not None:
            ah = min(ch * 0.30, (cw - 0.03) * art[1])
            box(ah / art[1], ah, cx, y - ah * 0.5, z=0.002, fill=color.white, tex=art[0])
            y -= ah + 0.012
        # 0.7.16 r2 (hand play as a 12-year-old): a card you choose by clicking it showed no sign of that. Role Draft
        # had one card and one button ("Stay lean"), so the button looked like the only way on. These windows now
        # put a real button on each card.
        pick_lbl = PICK_BTN_0716.get(mid) if (not card["group"] and not all_dis) else None
        bottom_y = cy - ch * 0.5 + (0.070 if (card["group"] or pick_lbl) else (0.034 if all_dis else 0.012))
        if not card["group"]:
            cost = str(o0.get("cost") or "") if not (mid == "title_expansions" and rows > 1) else ""   # [x] says it
            if cost and cost != "None" and not re.match(r"^B\d$", cost):      # r2: "B1" is the deck's own shelf mark
                txt(cost, left, y, scale=0.74, origin=(-0.5, 0.5), col=color.rgb32(122, 72, 8), bold=True,
                    colorize=False, z=-0.02)
                y -= LH * 0.74 + 0.010
            eff = str(o0.get("effect") or "")
            detail = str(o0.get("detail") or "") if not (mid == "title_expansions" and rows > 1) else ""
            sep = chr(10) if mid.startswith("property_") else " "        # 0.7.11: facts on their own lines
            body = eff + ((sep + detail) if detail and detail != eff else "")
        else:
            body = str(o0.get("effect") or "")
            if mid == "desk_stocks":
                # 0.7.16 r2 (Michael: "stock market stuff is not updated"): the price in large print, this week's
                # change in green or red, what you hold and what it is worth, then the company in a line or two.
                own = next((str(o.get("effect") or "") for o in subs if str(o.get("key", "")).startswith("s")), "")
                txt(f"{o0.get('cost', '')} a share", left, y, scale=0.84, origin=(-0.5, 0.5),
                    col=color.rgb32(122, 72, 8), bold=True, colorize=False, z=-0.02)
                y -= LH * 0.84 + 0.008
                chg = str(o0.get("change") or "")
                if chg:
                    cdir = int(o0.get("change_dir") or 0)
                    ccol = color.rgb32(21, 128, 61) if cdir > 0 else (color.rgb32(185, 28, 28) if cdir < 0 else muted)
                    txt(chg, left, y, scale=0.64, origin=(-0.5, 0.5), col=ccol, bold=True, colorize=False, z=-0.02)
                    y -= LH * 0.64 + 0.008
                if own:
                    txt(chr(10).join(_wrap(own, cw - 0.03, 0.62, 2)), left, y, scale=0.62, origin=(-0.5, 0.5), col=ink,
                        colorize=False, z=-0.02)
                    y -= LH * 0.62 * len(_wrap(own, cw - 0.03, 0.62, 2)) + 0.010
        bs = 0.62 if mid != "desk_stocks" else 0.56
        room = max(1, int((y - bottom_y - 0.010) / (LH * bs))) + (3 if mid == "desk_stocks" else 0)   # r2: the lines print closer than LH
        e_lines = []
        for para in body.split(chr(10)):
            e_lines += _wrap(para, cw - 0.03, bs, room - len(e_lines))
            if len(e_lines) >= room:
                break
        txt(chr(10).join(e_lines), left, y, scale=bs, origin=(-0.5, 0.5), col=ink, z=-0.02)
        y -= LH * bs * len(e_lines) + 0.014
        flav = str(o0.get("flavor") or "")
        room2 = int((y - bottom_y - 0.010) / (LH * 0.56))
        if flav and room2 >= 2:
            txt(chr(10).join(_wrap(flav, cw - 0.03, 0.56, room2)), left, y, scale=0.56, origin=(-0.5, 0.5),
                col=muted, italic=True, colorize=False, z=-0.02)
        if not card["group"]:
            if all_dis and o0.get("disabled_reason"):
                txt(_wrap(o0["disabled_reason"], cw - 0.03, 0.58, 1)[0], left, cy - ch * 0.5 + 0.024, scale=0.58,
                    origin=(-0.5, 0), col=color.rgb32(150, 30, 40), colorize=False, z=-0.02)
            elif pick_lbl:
                g["_add_modal_btn"](pick_lbl, str(o0.get("key", "")), cx, cy - ch * 0.5 + 0.036, cw - 0.030, 0.050,
                                    disabled=False, reason="", primary=True)
        else:
            k = len(subs)
            bw = (cw - 0.024 - 0.010 * (k - 1)) / k
            for j, o in enumerate(subs):
                bx = cx - cw * 0.5 + 0.012 + bw * 0.5 + j * (bw + 0.010)
                by = cy - ch * 0.5 + 0.036
                lab = str(o.get("label", ""))
                if mid == "desk_stocks":
                    lab = ("Buy" if lab.startswith("Buy") else "Sell")
                elif mid == "desk_insurance":
                    lab = ("Cut-Rate " if "Cut-Rate" in lab else "Standard ") + str(o.get("cost") or "")
                tok = str(o.get("key", ""))
                dis = bool(o.get("disabled"))
                g["_add_modal_btn"](lab, tok, bx, by, bw, 0.050, disabled=dis, reason="", primary=False)
                if not dis:
                    tok_map[tok.lower()] = tok
                    first = first or tok
    # bottom row: actions (bargain bin, auto-invest, Start the game) and Leave
    bots = list(bottom) + ([leave] if leave else [])
    if bots:
        bw = min(0.42, (1.10 - 0.02 * (len(bots) - 1)) / len(bots))
        for j, o in enumerate(bots):
            bx = -((len(bots) - 1) * (bw + 0.02)) * 0.5 + j * (bw + 0.02)
            tok = str(o.get("key", ""))
            lab = o.get("button_label") or o.get("label") or "Close"
            if o is not leave and o.get("effect") and not o.get("primary"):
                lab = f"{o.get('label', '')} · {o.get('effect')}"
            g["_add_modal_btn"](lab, tok, bx, -0.300, bw, 0.060, disabled=bool(o.get("disabled")),
                                reason=o.get("disabled_reason") or "", primary=bool(o.get("primary")))
            if tok and not o.get("disabled"):
                tok_map[tok.lower()] = tok
    prim = next((str(o.get("key")) for o in bottom if o.get("primary") and not o.get("disabled")), None)
    if prim is not None:
        enter_val = prim                       # Enter starts the game on the expansions screen
    elif mid == "title_mode":
        enter_val = next((str(o["key"]) for c in cards for o in c["subs"] if o.get("primary")), first)
    else:
        enter_val = "" if leave else None
    if leave:
        tok_map[""] = ""                       # Esc means Back / Leave, Enter keeps its own default
    LS["modal_tokens"] = list(tok_map.keys())
    LS["modal_meta"] = {"id": mid, "tok_map": tok_map, "enter_val": enter_val, "input_mode": "buttons", "cards": n}
    g["modal_root"].enabled = True
    _ST["checks"].setdefault("card_windows", []).append(mid)
    return True


def _board_named_title(menu):
    """Landing windows use the square's board name, so #8 reads "Park Gazebo · Family Milestone" and matches the
    label on the board (NetScraper's 0.7.3 check found "Park Gazebo" on the board but "Family Milestone" in the window)."""
    try:
        idx = int(menu.get("square_idx"))
        sp = (_G.get("SPACE_BY_IDX") or {}).get(idx) or (_G.get("LAZY8_SPACES") or [])[idx]   # 0.7.5: ids past 27
        short = str(sp.get("short") or "").strip()
        for a, b in (("Fntn", "Fountain"), ("Twrs", "Towers"), ("Exch.", "Exchange")):
            short = short.replace(a, b)
        title = str(menu.get("title") or "").strip()
        first = (short.split() or [""])[0].lower().strip("/&.")
        if short and first and first not in title.lower():
            menu = dict(menu)
            menu["title"] = f"{short} · {title}" if title else short
    except Exception:
        pass
    return menu


def _never_trapped(menu):
    """0.7.7 (Michael's haggle bug): a window with no button you can press gets a Close, so it can always be left."""
    if not isinstance(menu, dict) or menu.get("input_mode") not in (None, "buttons"):
        return menu
    opts = list(menu.get("options") or [])
    if menu.get("hand_cards") is not None or menu.get("id") in ("human_pick",):
        return menu
    if any(not o.get("disabled") for o in opts):
        return menu
    menu = dict(menu)
    menu["options"] = opts + [{"key": "", "label": "Close", "button_label": "Close", "cost": "", "effect": "",
                               "disabled": False, "disabled_reason": None, "category": "leave"}]
    _ST["checks"]["trap_guard"] = _ST["checks"].get("trap_guard", 0) + 1
    return menu


def _wrap_card_menus():
    orig = _G["open_structured_menu_ui"]

    def _menu(menu, say_lines=None, prompt=""):
        menu = _never_trapped(menu)
        mid = str((menu or {}).get("id") or "")
        if mid == "square_land":
            menu = _board_named_title(menu)
        if mid in CARD_MENUS:
            try:
                if _open_card_window(menu):
                    return None
            except Exception as exc:
                import traceback
                print(f"[grindline_ui074] card window fell back: {exc}")
                traceback.print_exc()
        return orig(menu, say_lines, prompt)
    _G["open_structured_menu_ui"] = _menu


def install(g):
    """Called once by grindline3d.py with its globals() after grindline_ui073.install()."""
    global _G
    _G = g
    _build_roster()
    old = g.get("set_rivals_card_open")
    g["set_rivals_card_open_073"] = old
    g["set_rivals_card_open"] = _toggle_roster        # R and the Rivals button now fold the roster
    try:
        rb = g.get("rivals_btn")
        if rb is not None:
            rb.on_click = Func(_toggle_roster, None, True)
    except Exception:
        pass
    _build_mask()
    _build_district_sign()
    _build_life()
    _wrap_card_menus()
    g["UI074_STATE"] = _ST
    g["UI074_DRIVER"] = _UI074Driver()
    return True

#!/usr/bin/env python3
"""GRINDLINE 0.7.2 interface layer (P0_GEM-156 Section A), installed by grindline3d.py before app.run().

What it changes on screen (no rules or numbers change):
  A1  Running ticker: the big "Hide Ticker" panel is gone; a thin espresso band under the top bar scrolls CTSE prices
      (green/red weekly moves), Herald headlines and city news right to left. Hover pauses it, click opens the Herald.
  A2  Standings: a framed table window (Seat | Tier | Bankroll | Clout | Cred | Joy | Cash, seat stripes, weekly
      up/down arrows, your row highlighted) with Stats buttons for each seat. Trophy button in the top bar.
  A4  Top bar: the row of small word buttons becomes grouped round icon buttons with hover labels
      (News · Standings · Rivals | My Stats · Help | Speed · Sound + volume | Home · Board View).
  A5  Windows and buttons use Prism's runtime art (runtime_modal_wide/compact frames, cream secondary pills,
      close circle, toast pill), drawn crisp at the exact window size.
  A6  Hand: hovering a card only shows a bigger copy of the card (no window); clicking selects it and opens the
      Play Card window.
  A7  Payday Pack and other "keep one" packs show real card faces with a Keep button under each.
  Your piece on the board carries the token chosen in character creation.

Everything is looked up through the game's globals dict `g` at call time, so it follows the game's own state.
"""
from __future__ import annotations

import os
import time as _pytime

from ursina import Button, Entity, Func, Text, Texture, camera, color, destroy

HERE = os.path.dirname(os.path.abspath(__file__))
ESP = (42, 31, 29)
CREAM = (250, 244, 230)
BRASS = (201, 162, 77)

_G = {}
_STATE = {
    "tex": {},
    "icons": [],
    "groups": [],
    "tooltip": None,
    "band": None,
    "standings": None,
    "hover": {"idx": None},
    "old_hidden": [],
    "frame_cache": {},
}


# --------------------------------------------------------------------------------------------------
# Texture helpers
# --------------------------------------------------------------------------------------------------
def _pil_tex(pil_im):
    tx = Texture(pil_im)
    try:
        tx.filtering = "mipmap"
    except Exception:
        pass
    return tx


def _runtime_pil(slot):
    hud = _G.get("_CLEAN_HUD_MOD")
    if hud is None:
        return None
    try:
        return hud.load_or_make_v3_runtime_pil(slot, search_roots=[HERE])
    except Exception:
        return None


def nine_slice(src, out_w, out_h, top_src, bottom_src, side_src, top_out=None):
    """Stretch a framed panel to (out_w, out_h) px keeping corners/borders crisp.
    top_src/bottom_src/side_src: source px of the top band (incl. title bar), bottom border and side borders."""
    from PIL import Image
    sw, sh = src.size
    top_out = int(top_out if top_out is not None else top_src)
    k = top_out / float(max(1, top_src))
    bot_out = max(2, int(round(bottom_src * k)))
    side_out = max(2, int(round(side_src * k)))
    out_w = max(out_w, side_out * 2 + 4)
    out_h = max(out_h, top_out + bot_out + 4)
    dst = Image.new("RGBA", (out_w, out_h), (0, 0, 0, 0))
    xs_src = [0, side_src, sw - side_src, sw]
    ys_src = [0, top_src, sh - bottom_src, sh]
    xs_dst = [0, side_out, out_w - side_out, out_w]
    ys_dst = [0, top_out, out_h - bot_out, out_h]
    for iy in range(3):
        for ix in range(3):
            box = (xs_src[ix], ys_src[iy], xs_src[ix + 1], ys_src[iy + 1])
            tw, th = xs_dst[ix + 1] - xs_dst[ix], ys_dst[iy + 1] - ys_dst[iy]
            if tw <= 0 or th <= 0 or box[2] <= box[0] or box[3] <= box[1]:
                continue
            piece = src.crop(box).resize((tw, th), Image.Resampling.LANCZOS)
            dst.paste(piece, (xs_dst[ix], ys_dst[iy]))
    return dst


def frame_tex(w_units, h_units, title_units=0.0):
    """Prism runtime_modal_wide frame at the window's own size. title_units=0 gives a plain bordered panel."""
    key = (round(w_units, 3), round(h_units, 3), round(title_units, 3))
    if key in _STATE["frame_cache"]:
        return _STATE["frame_cache"][key]
    src = _STATE.get("modal_wide_pil")
    if src is None:
        return None
    from PIL import ImageOps
    px = 900.0
    out_w, out_h = int(w_units * px), int(h_units * px)
    sw, sh = src.size
    if title_units > 0:
        # Source title band ends ~22.5% down the trimmed frame; border is ~7% at the bottom and ~3% at the sides.
        im = nine_slice(src, out_w, out_h, top_src=int(sh * 0.228), bottom_src=int(sh * 0.065),
                        side_src=int(sw * 0.035), top_out=int(title_units * px))
    else:
        # Plain panel: rebuild the top edge from the bottom border flipped, so there is no dark title band.
        from PIL import Image
        bot = src.crop((0, int(sh * 0.86), sw, sh))
        body = src.crop((0, int(sh * 0.40), sw, int(sh * 0.86)))
        top = ImageOps.flip(bot)
        stack = Image.new("RGBA", (sw, top.height + body.height + bot.height))
        stack.paste(top, (0, 0))
        stack.paste(body, (0, top.height))
        stack.paste(bot, (0, top.height + body.height))
        k = min(1.0, (0.05 * px) / max(1, top.height))
        im = nine_slice(stack, out_w, out_h, top_src=top.height, bottom_src=bot.height,
                        side_src=int(sw * 0.035), top_out=int(top.height * k))
    tx = _pil_tex(im)
    _STATE["frame_cache"][key] = tx
    return tx


def _icon_pil(kind, size=128, state="normal", alt=False):
    """Round cream/brass icon button with an espresso glyph."""
    from PIL import ImageDraw, ImageFont
    hud = _G.get("_CLEAN_HUD_MOD")
    if hud is not None:
        im = hud.make_v3_icon_circle_pil(size, state=state)
    else:
        from PIL import Image
        im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        ImageDraw.Draw(im).ellipse([6, 6, size - 6, size - 6], fill=CREAM + (255,), outline=ESP + (255,), width=5)
    d = ImageDraw.Draw(im)
    ink = ESP + (255,)
    s = size / 128.0

    def P(*pts):
        return [(x * s, y * s) for x, y in pts]

    def R(x0, y0, x1, y1):
        return [x0 * s, y0 * s, x1 * s, y1 * s]

    w = max(2, int(5 * s))
    if kind == "herald":
        d.rounded_rectangle(R(38, 40, 90, 88), radius=int(6 * s), outline=ink, width=w)
        d.rectangle(R(46, 49, 82, 57), fill=ink)
        for yy in (64, 72, 80):
            d.line(P((46, yy), (82, yy)), fill=ink, width=max(2, int(3 * s)))
    elif kind == "standings":
        d.pieslice(R(42, 28, 86, 74), 0, 180, fill=ink)
        d.rectangle(R(42, 36, 86, 52), fill=ink)
        d.arc(R(30, 38, 50, 60), 90, 270, fill=ink, width=w)
        d.arc(R(78, 38, 98, 60), 270, 90, fill=ink, width=w)
        d.rectangle(R(60, 72, 68, 86), fill=ink)
        d.rounded_rectangle(R(46, 86, 82, 96), radius=int(3 * s), fill=ink)
    elif kind == "rivals":
        for cx, cy, r in ((50, 50, 11), (78, 50, 11)):
            d.ellipse(R(cx - r, cy - r, cx + r, cy + r), fill=ink)
        d.pieslice(R(30, 64, 70, 104), 180, 360, fill=ink)
        d.pieslice(R(58, 64, 98, 104), 180, 360, fill=ink)
    elif kind == "stats":
        for x0, h in ((38, 22), (56, 38), (74, 52)):
            d.rounded_rectangle(R(x0, 90 - h, x0 + 14, 90), radius=int(3 * s), fill=ink)
        d.line(P((34, 92), (94, 92)), fill=ink, width=max(2, int(3 * s)))
    elif kind == "help":
        try:
            fnt = ImageFont.load_default(size=int(64 * s))
            d.text((64 * s, 66 * s), "?", fill=ink, font=fnt, anchor="mm")
        except Exception:
            d.arc(R(46, 34, 82, 70), 180, 90, fill=ink, width=w)
            d.line(P((64, 70), (64, 80)), fill=ink, width=w)
            d.ellipse(R(60, 86, 68, 94), fill=ink)
    elif kind == "library":
        # 0.7.10.1: a fan of three cards for the Card Library
        for ang, dx in ((-16, -12), (0, 0), (16, 12)):
            from PIL import Image as _Im
            card = _Im.new("RGBA", (int(34 * s), int(48 * s)), (0, 0, 0, 0))
            cd = ImageDraw.Draw(card)
            cd.rounded_rectangle([0, 0, card.width - 1, card.height - 1], radius=int(5 * s),
                                 fill=CREAM + (255,), outline=ink, width=max(2, int(4 * s)))
            card = card.rotate(-ang, expand=True, resample=_Im.BICUBIC)
            im.alpha_composite(card, (int((64 + dx) * s - card.width / 2), int(66 * s - card.height / 2)))
    elif kind == "speed":
        n = 1 if not alt else (2 if alt == "2x" else 3)
        if n == 1:
            d.polygon(P((50, 40), (50, 88), (86, 64)), fill=ink)
        else:
            d.polygon(P((38, 42), (38, 86), (64, 64)), fill=ink)
            d.polygon(P((62, 42), (62, 86), (88, 64)), fill=ink)
            if n == 3:
                d.rectangle(R(88, 42, 94, 86), fill=ink)
    elif kind == "sound":
        d.polygon(P((36, 54), (50, 54), (66, 40), (66, 88), (50, 74), (36, 74)), fill=ink)
        if alt:  # muted
            d.line(P((76, 50), (96, 78)), fill=(190, 24, 93, 255), width=w)
            d.line(P((96, 50), (76, 78)), fill=(190, 24, 93, 255), width=w)
        else:
            d.arc(R(62, 48, 84, 80), 300, 60, fill=ink, width=max(2, int(4 * s)))
            d.arc(R(64, 38, 98, 90), 300, 60, fill=ink, width=max(2, int(4 * s)))
    elif kind == "home":
        d.polygon(P((64, 34), (96, 62), (88, 62), (88, 94), (40, 94), (40, 62), (32, 62)), fill=ink)
        d.rectangle(R(58, 74, 70, 94), fill=CREAM + (255,))
    elif kind == "view":
        for x0, y0 in ((38, 38), (66, 38), (38, 66), (66, 66)):
            d.rounded_rectangle(R(x0, y0, x0 + 24, y0 + 24), radius=int(4 * s), outline=ink, width=max(2, int(4 * s)))
    return im


def _tex_cached(key, make):
    if key not in _STATE["tex"]:
        try:
            _STATE["tex"][key] = _pil_tex(make())
        except Exception:
            _STATE["tex"][key] = None
    return _STATE["tex"][key]


# --------------------------------------------------------------------------------------------------
# Runtime textures into UI_KIT_TEX (A5)
# --------------------------------------------------------------------------------------------------
def _load_runtime_kit():
    kit = _G.get("UI_KIT_TEX")
    if kit is None:
        return
    _STATE["modal_wide_pil"] = _runtime_pil("modal_wide")
    _STATE["modal_compact_pil"] = _runtime_pil("modal_compact")
    for slot, key in (("btn_secondary_cream", "v3_btn_cream"), ("toast_pill", "v3_toast"), ("btn_close_circle", "v3_close")):
        pil = _runtime_pil(slot)
        if pil is not None:
            kit[key] = _pil_tex(pil)


def _retexture_static_windows():
    """Give the existing fixed windows Prism's frame at their own size (setup, end of week, help, stat sheet, ...)."""
    kit = _G.get("UI_KIT_TEX") or {}
    old = {id(kit.get("panel_large")), id(kit.get("panel_small"))}
    for root_name in ("setup_modal_root", "eow_modal_root", "help_modal_root", "stat_sheet_root",
                      "endweek_confirm_root", "pile_modal_root", "big_card_root", "finale_root"):
        root = _G.get(root_name)
        if root is None:
            continue
        for ch in list(getattr(root, "children", []) or []):
            try:
                if id(getattr(ch, "texture", None)) in old and float(ch.scale_x) >= 0.45 and float(ch.scale_y) >= 0.18:
                    ft = frame_tex(float(ch.scale_x), float(ch.scale_y), 0.0)
                    if ft is not None:
                        ch.texture = ft
            except Exception:
                continue


def _wrap_add_modal_box():
    orig = _G["_add_modal_box"]
    kit = _G.get("UI_KIT_TEX") or {}

    def _box(w, h, x=0.0, y=0.01, z=0.016, fill=None, tex=None):
        if tex is not None and tex is kit.get("panel_large") and w >= 0.45 and h >= 0.18:
            ft = frame_tex(float(w), float(h), 0.0)
            if ft is not None:
                tex = ft
        return orig(w, h, x, y, z, fill, tex)
    _G["_add_modal_box"] = _box


def _restyle_toast():
    kit = _G.get("UI_KIT_TEX") or {}
    tx = kit.get("v3_toast")
    bg, txt = _G.get("toast_bg"), _G.get("toast_txt")
    if tx is None or bg is None:
        return
    bg.texture = tx
    orig = _G["show_action_toast"]

    def _toast(msg, hold_sec=3.2):
        orig(msg, hold_sec)
        try:
            txt.color = _G["CREAM_HI"]
        except Exception:
            pass
    _G["show_action_toast"] = _toast


# --------------------------------------------------------------------------------------------------
# A4 grouped icon top bar
# --------------------------------------------------------------------------------------------------
ICON_D = 0.040
ICON_STEP = 0.047
GROUP_PAD = 0.012
GROUP_GAP = 0.016
BAR_Y = 0.469
VOL_W = 0.146


def _speed_mode():
    return str(_G.get("TURN_SPEED_MODE", "1x"))


def _muted():
    au = _G.get("AUDIO")
    return bool(getattr(au, "muted", True)) if au is not None else True


def _click(fn_name, *args):
    def _f():
        try:
            _G["play_sfx"]("ui_click")
        except Exception:
            pass
        fn = _G.get(fn_name)
        if callable(fn):
            fn(*args)
    return _f


def _open_herald_or_note():
    if _G["LATEST_STATE"].get("herald_entries"):
        _G["toggle_herald_inspect"]()
    else:
        _G["show_action_toast"]("No Herald headlines this week yet.", 1.8)


ICON_GROUPS = (
    (("herald", "The Crosstown Herald", _open_herald_or_note),
     ("standings", "Standings", lambda: open_standings()),
     ("rivals", "Rivals", _click("set_rivals_card_open", None, True))),
    (("stats", "My Stats", _click("open_stat_sheet", "You")),
     ("library", "Card Library (C)", _click("open_card_library")),
     ("help", "Help & Rules (F1)", _click("open_help_modal"))),
    (("speed", "Turn Speed", _click("cycle_turn_speed", None)),
     ("sound", "Sound On / Off", _click("toggle_audio_mute", True, True))),
    (("home", "Center on Your Piece", _click("snap_to_active")),
     ("view", "Street / Board View", _click("toggle_miniature", None))),
)


def _build_top_bar():
    for gi, group in enumerate(ICON_GROUPS):
        n = len(group)
        extra = VOL_W + 0.006 if gi == 2 else 0.0
        gw = n * ICON_STEP + GROUP_PAD + extra
        hud = _G.get("_CLEAN_HUD_MOD")
        pill_tex = None
        if hud is not None:
            pill_tex = _tex_cached(("grp", gi), lambda gw=gw: hud.make_v3_pill_button_pil(int(gw * 1000), 52, variant="secondary"))
        bg = Entity(parent=camera.ui, model="quad", texture=pill_tex, color=color.white,
                    scale=(gw, 0.052), position=(0, BAR_Y, 0.012))
        _STATE["groups"].append({"bg": bg, "w": gw, "n": n, "extra": extra})
        for kind, label, fn in group:
            tx = _tex_cached(("ico", kind, "n"), lambda kind=kind: _icon_pil(kind))
            btn = Button(text="", parent=camera.ui, model="quad", texture=tx, color=color.white,
                         highlight_color=color.white, scale=(ICON_D, ICON_D), position=(0, BAR_Y, -0.004))
            btn.on_click = fn
            dot = Entity(parent=camera.ui, model="quad", color=color.rgb32(217, 70, 50),
                         scale=(0.011, 0.011), position=(0, BAR_Y, -0.008), enabled=False)
            _STATE["icons"].append({"kind": kind, "label": label, "btn": btn, "dot": dot, "group": gi})
    tip_bg = Entity(parent=camera.ui, model="quad", color=color.rgba32(*ESP, 235), scale=(0.16, 0.032),
                    position=(0, 0.425, -0.2), enabled=False)
    tip_txt = Text("", parent=camera.ui, origin=(0, 0), scale=0.60, position=(0, 0.425, -0.21), color=color.rgb32(*CREAM))
    _STATE["tooltip"] = (tip_bg, tip_txt)
    layout_top_bar()


def layout_top_bar():
    right = float(_G.get("UI_RIGHT", 0.88)) - 0.012
    total = sum(gr["w"] for gr in _STATE["groups"]) + GROUP_GAP * (len(_STATE["groups"]) - 1)
    x = right - total
    _STATE["bar_left"] = x
    icon_i = 0
    for gi, gr in enumerate(_STATE["groups"]):
        gr["bg"].x = x + gr["w"] * 0.5
        ix = x + GROUP_PAD * 0.5 + ICON_STEP * 0.5
        for _ in range(gr["n"]):
            ic = _STATE["icons"][icon_i]
            ic["btn"].x = ix
            ic["dot"].x = ix + ICON_D * 0.36
            ic["dot"].y = BAR_Y + ICON_D * 0.36
            ix += ICON_STEP
            icon_i += 1
        if gr["extra"]:
            vol_x = ix - ICON_STEP * 0.5 + 0.006 + VOL_W * 0.5
            _G["VOL_BTN_X"] = vol_x
            for nm in ("vol_btn_rim", "vol_btn"):
                ent = _G.get(nm)
                if ent is not None:
                    ent.x = vol_x
                    ent.y = BAR_Y
            try:
                _G["sync_audio_controls"]()
            except Exception:
                pass
        x += gr["w"] + GROUP_GAP
    # The title fit code measures room up to mute_btn_rim; park that (hidden) rim at the icon bar's left edge.
    rim = _G.get("mute_btn_rim")
    if rim is not None:
        rim.scale_x = 0.004
        rim.x = _STATE["bar_left"] - 0.002
    try:
        _G["_fit_hud_title"]()
    except Exception:
        pass


OLD_TOP_WIDGETS = (
    "mute_btn_rim", "mute_btn", "mute_icon", "mute_txt",
    "herald_top_rim", "herald_top_btn", "herald_top_icon", "herald_top_txt",
    "speed_btn_rim", "speed_btn", "speed_txt", "rivals_btn_rim", "rivals_btn", "rivals_txt",
    "stats_btn_rim", "stats_btn", "stats_txt", "help_btn_rim", "help_btn", "help_txt",
    "home_btn_rim", "home_btn", "home_btn_txt", "view_btn_rim", "view_btn", "view_btn_txt",
)
OLD_TICKER_WIDGETS = ("ticker_bg", "ticker_hd", "ticker_hd_txt", "ctse_txt", "ticker_body")


def _hide_old_widgets():
    for nm in OLD_TOP_WIDGETS + OLD_TICKER_WIDGETS:
        ent = _G.get(nm)
        if ent is not None and getattr(ent, "enabled", False):
            ent.enabled = False
    for sw in _G.get("seat_chip_widgets") or []:
        for k in ("rim", "btn", "txt"):
            if sw.get(k) is not None and sw[k].enabled:
                sw[k].enabled = False


def _step_top_bar():
    hovered = None
    ls = _G["LATEST_STATE"]
    for ic in _STATE["icons"]:
        b = ic["btn"]
        if ic["kind"] == "speed":
            mode = _speed_mode()
            alt = False if mode == "1x" else ("2x" if mode == "2x" else "max")
            b.texture = _tex_cached(("ico", "speed", alt), lambda alt=alt: _icon_pil("speed", alt=alt))
        elif ic["kind"] == "sound":
            m = _muted()
            b.texture = _tex_cached(("ico", "sound", m), lambda m=m: _icon_pil("sound", alt=m))
        elif ic["kind"] == "herald":
            ic["dot"].enabled = bool(ls.get("herald_entries"))
        if getattr(b, "hovered", False):
            hovered = ic
        b.scale = (ICON_D * (1.12 if getattr(b, "hovered", False) else 1.0),) * 2
    tip_bg, tip_txt = _STATE["tooltip"]
    if hovered is not None:
        lbl = hovered["label"]
        if hovered["kind"] == "speed":
            lbl = f"Turn Speed: {_speed_mode()}"
        elif hovered["kind"] == "sound":
            lbl = "Sound is off" if _muted() else "Sound is on"
        tip_txt.text = lbl
        w = max(0.11, len(lbl) * 0.0102 + 0.03)
        x = min(float(_G.get("UI_RIGHT", 0.88)) - w * 0.5 - 0.006, hovered["btn"].x)
        tip_bg.scale_x = w
        tip_bg.x = tip_txt.x = x
        tip_bg.enabled = tip_txt.enabled = True
    else:
        tip_bg.enabled = tip_txt.enabled = False


# --------------------------------------------------------------------------------------------------
# A1 running ticker band
# --------------------------------------------------------------------------------------------------
BAND_Y = 0.356
BAND_H = 0.034
BAND_SPEED = {"1x": 0.075, "2x": 0.11, "Instant": 0.14}


def _build_ticker_band():
    ui_l = float(_G.get("UI_LEFT", -0.88))
    ui_r = float(_G.get("UI_RIGHT", 0.88))
    w = (ui_r - ui_l) + 0.2
    edge = Entity(parent=camera.ui, model="quad", color=color.rgb32(*BRASS), scale=(w, BAND_H + 0.006),
                  position=(0, BAND_Y, 0.03))
    band = Button(text="", parent=camera.ui, model="quad", color=color.rgba32(*ESP, 240),
                  highlight_color=color.rgba32(62, 46, 42, 245), scale=(w, BAND_H), position=(0, BAND_Y, 0.02))
    band.on_click = _open_herald_or_note
    txt = Text("", parent=camera.ui, origin=(-0.5, 0), scale=0.64, position=(ui_r, BAND_Y, -0.01),
               color=color.rgb32(*CREAM))
    try:
        txt.text_colors.update({
            "cream": color.rgb32(*CREAM), "gold": color.rgb32(233, 196, 106),
            "gain": color.rgb32(110, 231, 183), "loss": color.rgb32(251, 113, 133),
        })
    except Exception:
        pass
    chip = Entity(parent=camera.ui, model="quad", color=color.rgb32(*BRASS), scale=(0.112, BAND_H - 0.008),
                  position=(ui_l + 0.068, BAND_Y, -0.02))
    chip_shadow = Entity(parent=camera.ui, model="quad", color=color.rgba32(*ESP, 255), scale=(0.132, BAND_H),
                         position=(ui_l + 0.068, BAND_Y, -0.015))
    chip_txt = Text("CROSSTOWN", parent=camera.ui, origin=(0, 0), scale=0.58, position=(ui_l + 0.068, BAND_Y, -0.03),
                    color=color.rgb32(*ESP))
    txt._scrolling_0716 = True            # a moving line: the interface ruler does not measure it against a box
    _STATE["band"] = {"edge": edge, "band": band, "txt": txt, "chip": chip, "chip_shadow": chip_shadow,
                      "chip_txt": chip_txt, "key": None, "plain_len": 0, "week": None,
                      "ref_prices": {}, "last_prices": {}}


def build_ticker_text(ls, ref_prices):
    """Return (rich, plain) ticker text from the live state. ASCII-safe (the UI font has no arrow glyphs)."""
    seg_r, seg_p = [], []
    prices = ls.get("prices") or {}
    if prices:
        parts_r, parts_p = [], []
        for tk, val in prices.items():
            now = float(val)
            ref = float(ref_prices.get(tk, now))
            d = now - ref
            if d > 0.5:
                dr, dp = f"<gain>up ${d:,.0f}<cream>", f"up ${d:,.0f}"
            elif d < -0.5:
                dr, dp = f"<loss>down ${-d:,.0f}<cream>", f"down ${-d:,.0f}"
            else:
                dr, dp = "no change", "no change"
            parts_r.append(f"<gold>{tk}<cream> ${now:,.0f} {dr}")
            parts_p.append(f"{tk} ${now:,.0f} {dp}")
        mood = ""
        try:
            mood = " (" + _G["gp"].market_mood() + ")"
        except Exception:
            mood = ""
        seg_r.append("<gold>STOCKS<cream>" + mood + "   " + "    ".join(parts_r))
        seg_p.append("STOCKS" + mood + "   " + "    ".join(parts_p))
    for en in (ls.get("herald_entries") or [])[:2]:
        hl = str(en.get("headline") or "").strip().rstrip("!")
        if hl:
            tip = str(en.get("tooltip") or "").strip()
            seg_r.append(f"<gold>HERALD<cream>  {hl}" + (f"  ({tip})" if tip else ""))
            seg_p.append(f"HERALD  {hl}" + (f"  ({tip})" if tip else ""))
    for ln in (ls.get("ticker_lines") or [])[-3:]:
        s = str(ln or "").replace("!", ".").strip()
        if s:
            seg_r.append(s)
            seg_p.append(s)
    note = ls.get("cc_rebate_note")
    if note:
        seg_r.append(note)
        seg_p.append(note)
    if not seg_p:
        wk = int(ls.get("week", 1) or 1)
        s = f"Week {wk} in Crosstown  ·  Click the ticker for The Crosstown Herald"
        seg_r.append(s)
        seg_p.append(s)
    sep = "        ·        "
    return sep.join(seg_r), sep.join(seg_p)


def _step_ticker_band(dt):
    st = _STATE["band"]
    if st is None:
        return
    ls = _G["LATEST_STATE"]
    wk = ls.get("week")
    # 0.7.16 r2 (Michael: "stock market stuff is not updated"): the band, the Bankroll meter and the standings read a
    # copy of the prices that was only refreshed when the hand was dealt, so from the Herald to the first card they
    # showed last week's prices marked "even". The copy now follows the exchange's own table every frame.
    try:
        _gp = _G.get("gp")
        _live = (_gp.PLAY.get("prices") if _gp is not None else None)
        if _live and dict(_live) != dict(ls.get("prices") or {}):
            ls["prices"] = dict(_live)
    except Exception:
        pass
    prices = dict(ls.get("prices") or {})
    if wk != st["week"]:
        st["ref_prices"] = dict(st["last_prices"] or prices)
        st["week"] = wk
    if prices:
        st["last_prices"] = prices
    # r2: the engine keeps last week's close; use it, so "up $20" is always against last week and never against a
    # copy this band happened to take a moment too late (which printed "even" beside a price that had just moved).
    try:
        _prev = _gp.PLAY.get("prices_prev") if _gp is not None else None
        if _prev:
            st["ref_prices"] = dict(_prev)
    except Exception:
        pass
    key = (wk, tuple(sorted(prices.items())), tuple(sorted((st["ref_prices"] or {}).items())),
           tuple(e.get("id") for e in (ls.get("herald_entries") or [])),
           tuple(ls.get("ticker_lines") or []), ls.get("cc_rebate_note"))
    txt = st["txt"]
    if key != st["key"]:
        rich, plain = build_ticker_text(ls, st["ref_prices"])
        txt.text = rich
        st["plain_len"] = len(plain)
        st["key"] = key
    ui_l = float(_G.get("UI_LEFT", -0.88))
    ui_r = float(_G.get("UI_RIGHT", 0.88))
    hovering = bool(getattr(st["band"], "hovered", False))
    if not hovering:
        spd = BAND_SPEED.get(_speed_mode(), 0.075)
        txt.x = float(txt.x) - spd * float(dt or 0.0)
    try:
        w_real = float(txt.width)
    except Exception:
        w_real = 0.0
    w_est = max(w_real, st["plain_len"] * 0.0088 * (float(txt.scale_x) / 0.64 if float(txt.scale_x) else 1.0))
    if float(txt.x) + w_est < ui_l:
        txt.x = ui_r + 0.02
    st["chip"].x = st["chip_shadow"].x = st["chip_txt"].x = ui_l + 0.068


# --------------------------------------------------------------------------------------------------
# A2 standings table window
# --------------------------------------------------------------------------------------------------
COLS = (("Seat", -0.455, -0.5), ("Tier", -0.17, 0), ("Bankroll", -0.045, 0), ("Clout", 0.085, 0),
        ("Cred", 0.20, 0), ("Joy", 0.315, 0), ("Cash", 0.475, 0.5))


def destroy_tree(ent):
    """ursina's destroy() leaves an entity's children in scene.entities, so take the children first."""
    for ch in list(getattr(ent, "children", None) or []):
        destroy_tree(ch)
    destroy(ent)


def close_standings():
    root = _STATE.get("standings")
    if root is not None:
        destroy_tree(root)
    _STATE["standings"] = None


def open_standings():
    close_standings()
    try:
        _G["play_sfx"]("ui_click")
    except Exception:
        pass
    g = _G
    ls = g["LATEST_STATE"]
    rows = []
    hud = g.get("_CLEAN_HUD_MOD")
    if hud is not None and ls.get("players") and ls.get("prices") and ls.get("deeds_by_id"):
        try:
            rows = hud.build_standings_rows(ls.get("players"), ls.get("data") or g.get("DATA"), ls.get("prices"),
                                            ls.get("deeds_by_id"), stat_sheet_fn=getattr(g["gp"], "stat_sheet", None))
        except Exception:
            rows = []
    root = Entity(parent=camera.ui, z=-0.13)
    _STATE["standings"] = root
    shade = Button(text="", parent=root, model="quad", color=color.rgba32(12, 10, 8, 150), scale=(4, 2),
                   position=(0, 0, 0.05), highlight_color=color.rgba32(12, 10, 8, 150))
    shade.on_click = close_standings
    W, H = 1.18, 0.66
    frame = Entity(parent=root, model="quad", texture=frame_tex(W, H, 0.082), color=color.white,
                   scale=(W, H), position=(0, 0.01, 0.02))
    if frame.texture is None:
        frame.color = color.rgb32(*CREAM)
    wk = int(ls.get("week", 1) or 1)
    Text(f"WEEK {wk} STANDINGS", parent=root, origin=(0, 0), scale=0.92, position=(0, 0.298, -0.02),
         color=g["CREAM_HI"])
    close_tex = (g.get("UI_KIT_TEX") or {}).get("v3_close")
    cb = Button(text="", parent=root, model="quad", texture=close_tex, color=color.white,
                highlight_color=color.white, scale=(0.05, 0.05), position=(W * 0.5 - 0.05, 0.298, -0.03))
    if close_tex is None:
        cb.text = "X"
    cb.on_click = close_standings

    # table
    tbl_w = W - 0.10
    Entity(parent=root, model="quad", color=color.rgb32(*ESP), scale=(tbl_w, 0.052), position=(0, 0.205, 0.0))
    for name, cx, org in COLS:
        Text(name, parent=root, origin=(org, 0), scale=0.70, position=(cx, 0.205, -0.02), color=g["CREAM_HI"])
    if not rows:
        Text("Standings appear once Week 1 is under way.", parent=root, origin=(0, 0), scale=0.72,
             position=(0, 0.06, -0.02), color=g["MUTED_INK"])
    disp_name = str(ls.get("player_display_name") or "You")
    if len(disp_name) > 15:
        disp_name = disp_name.split()[0][:15]      # a long full name ran into Tier and off its Stats button
    row_h = 0.064
    up_tex = g["make_arrow_tex"](True) if "make_arrow_tex" in g else None
    dn_tex = g["make_arrow_tex"](False) if "make_arrow_tex" in g else None
    for ri, r in enumerate(rows[:6]):
        y = 0.205 - 0.059 - ri * row_h
        fill = (250, 232, 184) if r.get("is_you") else ((253, 250, 242) if ri % 2 == 0 else (245, 238, 224))
        Entity(parent=root, model="quad", color=color.rgb32(*fill), scale=(tbl_w, row_h - 0.004), position=(0, y, 0.0))
        sr = r.get("stripe_rgb") or BRASS
        Entity(parent=root, model="quad", color=color.rgb32(*sr), scale=(0.012, row_h - 0.004),
               position=(-tbl_w * 0.5 + 0.006, y, -0.005))
        seat = (disp_name if r.get("is_you") and disp_name != "You" else r.get("seat", "?"))
        vals = {
            "Seat": seat, "Tier": f"T{r.get('tier', 1)}", "Bankroll": str(r.get("bankroll", 0)),
            "Clout": str(r.get("clout", 0)), "Cred": str(r.get("credentials", 0)), "Joy": str(r.get("joy", 0)),
            "Cash": r.get("cash_str", ""),
        }
        dkeys = {"Bankroll": "bankroll", "Clout": "clout", "Cred": "credentials", "Joy": "joy"}
        for name, cx, org in COLS:
            t = Text(vals[name], parent=root, origin=(org, 0), scale=0.74, position=(cx, y, -0.02), color=g["INK_DARK"])
            if name in dkeys:
                dv = int((r.get("deltas") or {}).get(dkeys[name], 0) or 0)
                if dv and up_tex is not None:
                    Entity(parent=root, model="quad", texture=(up_tex if dv > 0 else dn_tex), color=color.white,
                           scale=(0.016, 0.016), position=(cx + 0.040, y, -0.02))
        if r.get("is_you"):
            Text("you", parent=root, origin=(-0.5, 0), scale=0.56, position=(-0.455 + 0.012 + len(seat) * 0.0118, y, -0.02),
                 color=g["MUTED_INK"])

    # Stats buttons, one per seat
    cream = (g.get("UI_KIT_TEX") or {}).get("v3_btn_cream")
    n = max(1, len(rows[:4]))
    bw = min(0.25, (tbl_w - 0.03 * (n - 1)) / n)
    for i, r in enumerate(rows[:4]):
        bx = -((n - 1) * (bw + 0.03)) * 0.5 + i * (bw + 0.03)
        b = Button(text="", parent=root, model="quad", texture=cream, color=color.white if cream else color.rgb32(*CREAM),
                   highlight_color=color.rgb32(255, 248, 225), scale=(bw, 0.058), position=(bx, -0.235, -0.01))
        lbl = "Stats: " + (disp_name if r.get("is_you") and disp_name != "You" else r.get("seat", "?"))
        Text(lbl, parent=root, origin=(0, 0), scale=0.68, position=(bx, -0.235, -0.03), color=g["INK_DARK"])

        def _go(seat_key=r.get("seat_key", "You")):
            close_standings()
            g["open_stat_sheet"](seat_key)
        b.on_click = _go


# --------------------------------------------------------------------------------------------------
# A6 hand: hover = bigger card only; click = select + Play Card window
# --------------------------------------------------------------------------------------------------
def _build_hover_card():
    kit = _G.get("UI_KIT_TEX") or {}
    glow = Entity(parent=camera.ui, model="quad", texture=kit.get("big_card_glow"), color=color.white,
                  scale=(0.215, 0.29), position=(0, -0.25, -0.085), enabled=False)
    card = Entity(parent=camera.ui, model="quad", color=color.white, scale=(0.19, 0.265),
                  position=(0, -0.25, -0.09), enabled=False)
    _STATE["hover"].update({"glow": glow, "card": card})


def _gone(ent):
    """True when a UI entity has been destroyed (its NodePath is empty) or is missing."""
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
    entries = _G.get("tray_entries") or []
    if not (0 <= i < len(entries)):
        return
    e = entries[i]
    if _gone(e.get("btn")) or _gone(e.get("rim")):
        return
    hv = _STATE["hover"]
    hv["idx"] = i
    ui_l = float(_G.get("UI_LEFT", -0.88))
    ui_r = float(_G.get("UI_RIGHT", 0.88))
    x = max(ui_l + 0.11, min(ui_r - 0.11, float(e["btn"].x)))
    y = float(e["base_y"]) + 0.215
    hv["card"].texture = e.get("tex")
    hv["card"].color = color.white if e.get("playable") else color.rgb32(205, 208, 218)
    hv["card"].position = (x, y, -0.09)
    hv["glow"].position = (x, y, -0.085)
    hv["card"].enabled = True
    hv["glow"].enabled = bool(e.get("playable"))
    if _G.get("HIGHLIGHT_IDX") != i:
        e["btn"].y = e["rim"].y = float(e["base_y"]) + 0.012
    try:
        _G["play_sfx"]("card_hover", min_interval=0.06)
    except Exception:
        pass


def _hover_off(i=None):
    hv = _STATE["hover"]
    entries = _G.get("tray_entries") or []
    idx = hv.get("idx") if i is None else i
    if idx is not None and 0 <= idx < len(entries) and _G.get("HIGHLIGHT_IDX") != idx:
        e = entries[idx]
        if not (_gone(e.get("btn")) or _gone(e.get("rim"))):
            e["btn"].y = e["rim"].y = float(e["base_y"])
    if i is None or hv.get("idx") == i:
        hv["idx"] = None
        if hv.get("card") is not None:
            hv["card"].enabled = False
            hv["glow"].enabled = False


def _select(i):
    _hover_off(None)
    _G["set_highlighted_card"](i)


def _wrap_build_hand_ui():
    orig = _G["build_hand_ui"]

    def _bh(*a, **k):
        res = orig(*a, **k)
        _hover_off(None)
        for e in _G.get("tray_entries") or []:
            i = e["slot"]
            e["btn"].on_mouse_enter = Func(_hover_on, i)
            e["btn"].on_mouse_exit = Func(_hover_off, i)
            e["btn"].on_click = Func(_select, i)
        return res
    _G["build_hand_ui"] = _bh

    orig_clear = _G["clear_hand_ui"]

    def _ch(*a, **k):
        _hover_off(None)
        return orig_clear(*a, **k)
    _G["clear_hand_ui"] = _ch


# --------------------------------------------------------------------------------------------------
# A7 pack windows as card faces
# --------------------------------------------------------------------------------------------------
def _find_deck_card(card_id):
    dk = getattr(_G["gp"], "DECK", None)
    D = getattr(dk, "D", None) or {}
    for k, v in D.items():
        if isinstance(v, list):
            for c in v:
                if isinstance(c, dict) and c.get("id") == card_id:
                    return c
    return None


def open_pack_window(menu, say_lines=None, prompt=""):
    g = _G
    g["clear_modal_ui"]()
    ls = g["LATEST_STATE"]
    ls["waiting_modal"] = True
    ls["heart_text_active"] = False
    ls["shop_bargain_prefix"] = False
    ls["num_input_buf"] = ""
    opts = list(menu.get("options") or [])
    kit = g.get("UI_KIT_TEX") or {}
    g["modal_title"].text = ""
    g["modal_body"].text = ""
    g["_add_modal_box"](1.36, 0.80, 0.0, 0.0, z=0.018, fill=color.white, tex=kit.get("panel_large"))
    g["_add_modal_box"](1.28, 0.062, 0.0, 0.352, z=0.008, fill=color.rgb32(36, 26, 24))
    title = g["_no_bang"](menu.get("title") or "Pick a Card")
    g["_add_modal_txt"](title, -0.60, 0.352, scale=0.80, origin=(-0.5, 0), col=g["CREAM_HI"], bold=True, colorize=False)
    sub = g["_no_bang"](menu.get("subtitle") or "")
    sub = sub.replace("Reveal three, keep one.", f"Reveal {len(opts)}, keep one.")   # 0.7.12: the deck counts its cards now
    g["_add_modal_txt"](sub, 0.0, 0.29, scale=0.68, origin=(0, 0), col=g["INK_DARK"])
    n = max(1, len(opts))
    # 0.7.16 r2 (Michael: "the text is not a good size"): the pack's cards were 230 px wide in a window with room to
    # spare; they are a quarter larger when four or fewer are offered, so the card text reads without hovering.
    cw = min(0.272, (1.22 - 0.03 * (n - 1)) / n)
    chh = cw / 0.716
    cy0 = 0.045 if cw > 0.22 else 0.06
    gap = min(0.07, (1.22 - n * cw) / max(1, n - 1)) if n > 1 else 0.0
    tok_map = {}
    for i, o in enumerate(opts):
        x = -((n - 1) * (cw + gap)) * 0.5 + i * (cw + gap)
        tok = str(o.get("key", ""))
        cid = o.get("card_id", "")
        card = dict(_find_deck_card(cid) or {"id": cid, "name": o.get("label", ""), "text": o.get("effect", "")})
        tex = None
        _full = False
        act = str(card.get("type") or "perk")
        ch = int(card.get("hours", card.get("cost_h", 0)) or 0)   # r2 (Dexter): role cards keep their hours in cost_h
        if not ch:                                   # a role card offered in a pack arrives as name + effect line
            import re as _re16
            _m16 = _re16.match(r"\s*(\d+)\s*h\b", str(card.get("text") or ""))
            if _m16:
                ch = int(_m16.group(1))
        if act == "shift" and not ch:                # r2 (hand play): shift cards in a pack said 0h; show this job's hours
            try:
                _me16 = g["gp"].PLAY.get("me")
                ch = int(g["gp"].DECK.shift_hours(card, int(_me16.path["shift_hours"][_me16.tier - 1])))
            except Exception:
                pass
        try:
            tex, _full = g["get_or_make_kawaii_card_tex"](card, act=act, ch=ch, eff_str="", rules_txt=card.get("text", ""))
        except Exception:
            tex = None
        b = Button(text="", parent=g["modal_root"], model="quad", texture=tex, color=color.white,
                   highlight_color=color.rgb32(255, 252, 236), scale=(cw, chh), position=(x, cy0, -0.01))
        b.on_click = Func(g["answer_modal"], tok)

        def _lift(bb=b, up=True, art=tex, full=_full, cd=card, a=act, h=ch):
            if _gone(bb):                      # GEM-200: the window may have closed under the pointer
                return
            bb.y = (cy0 + 0.012) if up else cy0
            if full:                           # 0.7.9 (Michael): hover shows the normal card, the art comes back after
                side = None
                if up:
                    mk = _G.get("card_text_side_tex")
                    try:
                        side = mk(cd, act=a, ch=h, rules=cd.get("text", "")) if callable(mk) else None
                    except Exception:
                        side = None
                    _STATE.setdefault("checks", {})["pack_hover_text_side"] = side is not None
                bb.texture = side if (up and side is not None) else art
        b.on_mouse_enter = Func(_lift, b, True)
        b.on_mouse_exit = Func(_lift, b, False)
        g["modal_btns"].append(b)
        if tex is None:
            g["_add_modal_txt"](card.get("name", ""), x, 0.12, scale=0.66, origin=(0, 0), col=g["INK_DARK"], bold=True)
        rar = str(card.get("rarity") or "").title()
        _low = cy0 - chh * 0.5
        # r2 (hand play): a painted card showed only its picture until it was hovered, so three choices stood there
        # with no word on what they do. Painted cards carry their effect underneath, two lines.
        _eff16 = str(card.get("text") or o.get("effect") or "").strip() if _full else ""
        _wr = g.get("wrap_to_width_0716")
        if _eff16 and callable(_wr):
            _sc16 = 0.56
            while len(_wr(g["_no_bang"](_eff16), cw + gap * 0.45, _sc16)) * 0.0235 * _sc16 / 0.56 > 0.080 and _sc16 > 0.44:
                _sc16 -= 0.02                       # a longer effect gets smaller print, never a cut sentence
            g["_add_modal_txt"](chr(10).join(_wr(g["_no_bang"](_eff16), cw + gap * 0.45, _sc16)), x, _low - 0.006, scale=_sc16,
                                origin=(0, 0.5), col=g["INK_DARK"])
            g["_add_modal_btn"]("Keep", tok, x, _low - 0.112, 0.17, 0.056, primary=(i == 0))
        else:
            g["_add_modal_txt"]("" if rar == "Path" else rar, x, _low - 0.026, scale=0.60, origin=(0, 0), col=g["MUTED_INK"], colorize=False)
            g["_add_modal_btn"]("Keep", tok, x, _low - 0.112, 0.17, 0.056, primary=(i == 0))
        if tok:
            tok_map[tok.lower()] = tok
    g["_add_modal_txt"]("Hover a card to read it, then press Keep under the one you want.", 0.0,
                        min(-0.272, cy0 - chh * 0.5 - 0.158),
                        scale=0.62, origin=(0, 0), col=g["MUTED_INK"], colorize=False)
    ls["modal_tokens"] = list(tok_map.keys())
    ls["modal_meta"] = {"id": menu.get("id"), "tok_map": tok_map, "enter_val": None, "input_mode": "buttons"}
    g["modal_root"].enabled = True


def open_field_guide(menu):
    """0.7.15: the whole Field Guide on one page (the generic window shows four lines of any subtitle)."""
    import textwrap
    from grindline_welcome072 import FIELD_GUIDE_LINES
    g = _G
    g["clear_modal_ui"]()
    ls = g["LATEST_STATE"]
    ls["waiting_modal"] = True
    ls["heart_text_active"] = False
    g["modal_title"].text = g["modal_body"].text = ""
    g["_add_modal_box"](1.54, 0.86, 0.0, 0.0, z=0.018, fill=color.white, tex=(g.get("UI_KIT_TEX") or {}).get("panel_large"))
    g["_add_modal_txt"](menu.get("title") or "Field Guide", -0.60, 0.315, scale=0.80, col=g["INK_DARK"], bold=True, colorize=False)
    body = "\n\n".join(textwrap.fill(ln, 118) for ln in FIELD_GUIDE_LINES)
    g["_add_modal_txt"](body, -0.60, 0.265, scale=0.74, origin=(-0.5, 0.5), col=g["INK_DARK"], colorize=False)
    g["_add_modal_btn"]("Back to the Title Screen", "back", 0.0, -0.325, 0.46, 0.054, primary=True)
    ls["modal_tokens"] = ["back"]
    ls["modal_meta"] = {"id": "field_guide", "tok_map": {"back": "back", "": "back"}, "enter_val": "back", "input_mode": "buttons"}
    g["modal_root"].enabled = True


def _wrap_structured_menu():
    orig = _G["open_structured_menu_ui"]

    def _menu(menu, say_lines=None, prompt=""):
        mid = str((menu or {}).get("id") or "")
        opts = list((menu or {}).get("options") or [])
        if mid == "deck_pack" and opts and all(o.get("card_id") for o in opts):
            return open_pack_window(menu, say_lines, prompt)
        if mid == "field_guide" and (menu or {}).get("title") == "Field Guide":
            return open_field_guide(menu)
        res = orig(menu, say_lines, prompt)
        if mid in ("cc_step_gear", "cc_step_token"):
            _decorate_cc_art(menu)
        if mid.startswith("cc_step_") or mid in ("welcome_difficulty", "cc_season"):
            _add_detail_line(menu)
        if mid == "title_screen":
            _decorate_title()
        return res
    _G["open_structured_menu_ui"] = _menu


def _add_detail_line(menu):
    """Hovering an option shows its full description at the bottom of the window (labels on buttons are short)."""
    g = _G
    pick = [o for o in (menu.get("options") or []) if str(o.get("key", "")) != ""]
    btns = [b for b in g["modal_btns"] if type(b).__name__ == "Button"]
    btns = btns[:len(pick)]
    if not btns:
        return
    detail = g["_add_modal_txt"]("", 0.0, -0.215, scale=0.64, origin=(0, 0),
                                 col=g["MUTED_INK"], colorize=False)

    def _show(o):
        txt = str(o.get("detail") or o.get("effect") or "")
        if o.get("disabled") and o.get("disabled_reason"):
            txt = (txt + "  ·  " if txt else "") + str(o["disabled_reason"]).capitalize()
        lbl = str(o.get("label") or "")
        import textwrap as _tw
        s_full = f"{lbl}:  {txt}" if txt else lbl
        g["_apply_rich_text"](detail, "\n".join(_tw.wrap(g["_no_bang"](s_full), width=96)[:2]),
                              base_color=g["INK_DARK"], colorize=True)
    for b, o in zip(btns, pick):
        b.on_mouse_enter = Func(_show, o)


def _decorate_title():
    g = _G
    g["_add_modal_txt"]("Crosstown Tabletop Edition", 0.575, 0.348, scale=0.66, origin=(0.5, 0), col=g["BRASS_HI"],
                        colorize=False)


def _cc_art_tex(fname):
    def _mk():
        from PIL import Image
        for rel in (os.path.join("art", "char_creation", fname), os.path.join("char_creation", fname)):
            p = os.path.join(HERE, rel)
            if os.path.isfile(p):
                im = Image.open(p).convert("RGBA")
                im.thumbnail((256, 256))
                return im
        raise FileNotFoundError(fname)
    return _tex_cached(("cc", fname), _mk)


def _decorate_cc_art(menu):
    """Small art chips beside gear / token buttons (8 options -> 2 x 4 grid in the generic menu)."""
    g = _G
    opts = [o for o in (menu.get("options") or []) if str(o.get("key", "")) != ""]
    for idx_o, o in enumerate(opts[:8]):
        fn = o.get("art")
        if not fn:
            continue
        tx = _cc_art_tex(fn)
        if tx is None:
            continue
        col_i, row_i = idx_o % 2, idx_o // 2
        bx = -0.292 + col_i * 0.584 - 0.555 * 0.5 - 0.004
        _pitch = min(0.084, 0.326 / max(1, (min(len(opts), 12) + 1) // 2))   # r2 (Dexter): same rows as the pills
        by = 0.119 - (_pitch - 0.010) * 0.5 - row_i * _pitch
        e = Entity(parent=g["modal_root"], model="quad", texture=tx, color=color.white,
                   scale=(0.056, 0.056), position=(bx, by, -0.03))
        g["modal_btns"].append(e)


# --------------------------------------------------------------------------------------------------
# Token above your piece
# --------------------------------------------------------------------------------------------------
def _step_token():
    tok = _G["LATEST_STATE"].get("cc_token")
    if not tok:
        return
    if _STATE.get("token_for") == tok:
        return
    st = (_G.get("standees") or {}).get("You")
    if st is None:
        return
    import grindline_char_creation as gcc
    fn = gcc.TOKEN_ART_ALIASES.get(tok, f"{tok}.png")
    tx = _cc_art_tex(fn)
    if tx is None:
        _STATE["token_for"] = tok
        return
    if _STATE.get("token_ent") is not None:
        destroy(_STATE["token_ent"])
    _STATE["token_ent"] = Entity(parent=st, model="quad", texture=tx, color=color.white, position=(0, 1.62, 0),
                                 scale=(0.46, 0.46), billboard=True, double_sided=True)
    _STATE["token_for"] = tok


# --------------------------------------------------------------------------------------------------
# per-frame driver + input
# --------------------------------------------------------------------------------------------------
class _UI072Driver(Entity):
    def update(self):
        try:
            dt = float(getattr(_G.get("time"), "dt", 1 / 60.0) or 1 / 60.0)
        except Exception:
            dt = 1 / 60.0
        _hide_old_widgets()
        _step_top_bar()
        _step_ticker_band(dt)
        _step_token()
        hv = _STATE["hover"]
        if hv.get("idx") is not None and _G.get("big_card_root") is not None and _G["big_card_root"].enabled \
                and _G.get("HIGHLIGHT_IDX") == hv.get("idx"):
            _hover_off(None)

    def input(self, key):
        if key == "escape" and _STATE.get("standings") is not None:
            close_standings()
        elif key == "t" and not _G["LATEST_STATE"].get("heart_text_active"):
            if _STATE.get("standings") is None:
                open_standings()
            else:
                close_standings()


def _wrap_relayout():
    orig = _G["relayout_hud"]

    def _rl(*a, **k):
        res = orig(*a, **k)
        layout_top_bar()
        return res
    _G["relayout_hud"] = _rl


def _neutralize_old_ticker():
    def _fit():
        for nm in OLD_TICKER_WIDGETS:
            ent = _G.get(nm)
            if ent is not None:
                ent.enabled = False
    _G["fit_ticker_panel"] = _fit
    _G["TICKER_FOLDED"] = True


def install(g):
    """Called once by grindline3d.py with its globals() before app.run()."""
    global _G
    _G = g  # the game's live globals: later rebinds there are seen here
    _load_runtime_kit()
    _wrap_add_modal_box()
    _restyle_toast()
    _retexture_static_windows()
    _neutralize_old_ticker()
    _hide_old_widgets()
    _build_top_bar()
    _build_ticker_band()
    _build_hover_card()
    _wrap_build_hand_ui()
    _wrap_structured_menu()
    _wrap_relayout()
    g["open_standings"] = open_standings
    g["close_standings"] = close_standings
    g["UI072_STATE"] = _STATE
    g["UI072_DRIVER"] = _UI072Driver()
    return True

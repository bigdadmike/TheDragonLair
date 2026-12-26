#!/usr/bin/env python3
"""GRINDLINE 0.7.15_r2 Framed Tabletop UI Chrome, Market Crash Fix, Full Frame-Containment Pass,
Bottom Card Stat Bar Sync, Extra Player Standees Picker & Dark-Ink Fallback (P0_GEM-302 + P1_GEM-318 + P0_GEM-339).

Fixes in 0.7.15_r2:
  - No white-on-cream when `art/ui_chrome_v4/` is missing: `_safe_modal_txt` always falls back to
    dark espresso ink (`rgb32(48, 32, 20)`) on light/cream modal panels even without frame textures,
    and explicitly sets dark `text_color` on fallback buttons in Market Hub and Character Creation.
  - Zero `on_mouse_enter = None` / `on_mouse_exit = None` anywhere.
"""
from __future__ import annotations

import json
import os
import textwrap
import random

HERE = os.path.dirname(os.path.abspath(__file__))
CHROME_DIR = os.path.join(HERE, "art", "ui_chrome_v4")

OUTER_FRAME_RGB = (44, 66, 94)       # #2C425E Deep Dusk Pastel Blue
HUD_WELL_RGB = (56, 82, 115)         # #385273 Dusty Periwinkle Slate
BRASS_RIM_RGB = (201, 162, 77)       # #C9A24D Brushed Brass
ESPRESSO_INK_RGB = (48, 32, 20)
CREAM_FALLBACK_RGB = (246, 239, 224)

CHROME_FILES = {
    "panel_large": "frame_modal_large.png",
    "panel_small": "frame_modal_small.png",
    "shop_card": "frame_shop_card.png",
    "hud_top_bar": "frame_hud_top_bar.png",
    "roster_panel": "frame_roster_panel.png",
    "meter_bar": "frame_meter_bar.png",
    "card_tray": "frame_card_tray.png",
    "tooltip": "frame_tooltip.png",
    "btn_close_x": "btn_close_x.png",
    "btn_primary_green": "btn_primary_green.png",
    "btn_secondary_cream": "btn_secondary_cream.png",
    "btn_accent_coral": "btn_accent_coral.png",
    "btn_accent_lilac": "btn_accent_lilac.png",
    "btn_disabled_grey": "btn_disabled_grey.png",
    "btn_square_icon": "btn_square_icon.png",
    "tab_active": "tab_active.png",
    "tab_inactive": "tab_inactive.png",
    "divider_ribbon": "divider_ribbon.png",
}

CARD_ART_TIERS = (
    os.path.join("art", "cards_banner_v3"),
    os.path.join("art", "cards_base_v2"),
    os.path.join("art", "holiday"),
    os.path.join("art", "ui_0715"),
    os.path.join("art", "ui_0714"),
    os.path.join("art", "exp_council"),
    os.path.join("art", "exp_seasons"),
    os.path.join("art", "exp_coop"),
    os.path.join("art", "exp_rail"),
    os.path.join("art", "074"),
    os.path.join("art", "exp_nightmarket"),
)

CAREER_MARKET_TUPLE = ("career", "Career [J]", "Promotions, extra shifts & study", (150, 190, 240))
CAREER_COLORS = {
    "corporate": (135, 180, 235),
    "tech": (130, 210, 225),
    "trades": (235, 170, 115),
    "creator": (235, 155, 195),
    "finance": (235, 205, 120),
    "healthcare": (140, 215, 185),
    "hospitality": (240, 165, 140),
    "public": (175, 165, 230),
}

_TEX_CACHE = {}
_LOGGED_FALLBACKS = set()
_CHAR_PAGE_STATE = {"page": 0, "show_all": True}


def chrome_path(key):
    fn = CHROME_FILES.get(key, key)
    p = os.path.join(CHROME_DIR, fn)
    return p if os.path.isfile(p) else None


def resolve_card_art_path(card_id, base_dir=None):
    root = base_dir or HERE
    cid = str(card_id or "").strip()
    if not cid:
        return None, False
    stem = os.path.splitext(os.path.basename(cid))[0]
    cands = [stem + ".png"]
    if stem.startswith("ks_"):
        cands.append("proj_" + stem[3:] + ".png")
        cands.append("proj_" + stem[3:].replace("_", "") + ".png")
    elif stem.startswith("proj_"):
        cands.append("ks_" + stem[5:] + ".png")
    for idx, sub in enumerate(CARD_ART_TIERS):
        for fn in cands:
            p = os.path.join(root, sub, fn)
            if os.path.isfile(p):
                return p, (idx == 0)
    return None, False


def resolve_standee_path(standee_id, base_dir=None):
    root = base_dir or HERE
    sid = str(standee_id or "").strip()
    if not sid:
        return None
    low = sid.lower()
    if "santa" in low:
        candidates = [
            os.path.join(root, "art", "standees", "standee_holiday_santa.png"),
            os.path.join(root, "art", "holiday", "standee_holiday_santa.png"),
            os.path.join(root, "art", "holiday", "holiday_herald_reporter_santa.png"),
            os.path.join(root, "art", "herald", "herald_reporter_holiday.png"),
        ]
    elif "barnaby" in low or "purveyor" in low:
        candidates = [
            os.path.join(root, "art", "standees", "standee_barnaby.png"),
            os.path.join(root, "art", "ref_barnaby.png"),
        ]
    else:
        fn = sid if low.endswith(".png") else f"{sid}.png"
        candidates = [
            os.path.join(root, "art", "standees", fn),
            os.path.join(root, "art", "standees", f"standee_{fn}"),
            os.path.join(root, "art", "holiday", fn),
        ]
    for p in candidates:
        if os.path.isfile(p):
            return p
    expected = candidates[0] if candidates else sid
    if sid not in _LOGGED_FALLBACKS:
        _LOGGED_FALLBACKS.add(sid)
        print(f"[standee] fallback for {sid}: expected {expected}", flush=True)
    return None


def discover_extra_player_standees(base_dir=None, existing_players=None):
    root = base_dir or HERE
    sdir = os.path.join(root, "art", "standees")
    merged = [dict(c) for c in (existing_players or []) if isinstance(c, dict)]
    seen_files = {str(c.get("file", "")).lower() for c in merged if c.get("file")}
    seen_ids = {str(c.get("id", "")).lower() for c in merged if c.get("id")}
    if not os.path.isdir(sdir):
        return merged

    try:                                          # r2: every painted character has a name and a line (Shakespeare)
        with open(os.path.join(root, "grindline_characters.json"), encoding="utf-8") as fh:
            named = json.load(fh).get("painted") or {}
    except (OSError, ValueError):
        named = {}
    for fn in sorted(os.listdir(sdir)):
        low = fn.lower()
        if not (low.startswith("standee_player_") and low.endswith(".png")) or "_archived" in low:
            continue
        if low in seen_files:
            continue
        stem = os.path.splitext(fn)[0]
        tail = stem[len("standee_player_"):]
        parts = tail.split("_")
        career = parts[0].lower() if parts else "crosstown"
        variant = parts[1] if len(parts) > 1 else "1"
        cid = f"char_{tail.lower()}"
        if cid in seen_ids:
            cid = f"char_{stem.lower()}"
        rgb = CAREER_COLORS.get(career, (180, 195, 225))
        label = f"{career.title()} #{variant}" if variant.isdigit() else tail.replace("_", " ").title()
        merged.append({
            "id": cid,
            "file": fn,
            "standee": fn,
            "career": career,
            "label": (named.get(tail.lower()) or {}).get("label") or label,
            "bio": (named.get(tail.lower()) or {}).get("bio") or "",
            "base_rgb": list(rgb),
        })
        seen_files.add(low)
        seen_ids.add(cid)
    return merged


def normalize_market_kinds(raw_kinds):
    out = []
    seen = set()
    for item in (raw_kinds or ()):
        if isinstance(item, str):
            tup = CAREER_MARKET_TUPLE if item == "career" else (item, item.title(), "Open Crosstown desk", (180, 195, 220))
        elif isinstance(item, (tuple, list)) and len(item) >= 4:
            tup = (str(item[0]), str(item[1]), str(item[2]), tuple(item[3]))
        elif isinstance(item, (tuple, list)) and len(item) >= 2:
            tup = (str(item[0]), str(item[1]), "", (180, 195, 220))
        else:
            continue
        if tup[0] not in seen:
            seen.add(tup[0])
            out.append(tup)
    if "career" not in seen:
        out.insert(0, CAREER_MARKET_TUPLE)
    return out


def forward_step_path(src_idx, dst_idx, ring_len=40):
    ring = max(1, int(ring_len))
    s = int(src_idx) % ring
    d = int(dst_idx) % ring
    steps = (d - s) % ring
    return [(s + k) % ring for k in range(1, steps + 1)]


def clamp_tooltip_pos(x, y, w=0.34, h=0.12):
    cx = max(-0.84 + w * 0.5, min(0.84 - w * 0.5, float(x)))
    cy = max(-0.46 + h * 0.5, min(0.46 - h * 0.5, float(y)))
    return cx, cy


def load_chrome_textures():
    if _TEX_CACHE:
        return _TEX_CACHE
    try:
        from PIL import Image
        from ursina import Texture
    except Exception:
        return _TEX_CACHE
    for key in CHROME_FILES:
        p = chrome_path(key)
        if not p:
            continue
        try:
            with Image.open(p) as im:
                tx = Texture(im.convert("RGBA"))
                try:
                    tx.filtering = "mipmap"
                except Exception:
                    pass
                _TEX_CACHE[key] = tx
        except Exception:
            pass
    return _TEX_CACHE


def pick_button_texture(primary=False, disabled=False, accent=None, square=False):
    tex = load_chrome_textures()
    if disabled:
        return tex.get("btn_disabled_grey")
    if square:
        return tex.get("btn_square_icon")
    if accent == "coral":
        return tex.get("btn_accent_coral")
    if accent == "lilac":
        return tex.get("btn_accent_lilac")
    if primary:
        return tex.get("btn_primary_green")
    return tex.get("btn_secondary_cream")


def add_modal_close_x(g, W=1.54, H=0.86, token="", parent=None, on_close=None):
    try:
        from ursina import Button, color
    except Exception:
        return None
    tex = load_chrome_textures().get("btn_close_x")
    x = W * 0.5 - 0.062
    y = H * 0.5 - 0.062
    target_parent = parent if parent is not None else g["modal_root"]
    btn = Button(
        text="" if tex else "X",
        parent=target_parent,
        model="quad",
        texture=tex,
        color=color.white if tex else color.rgb32(215, 78, 72),
        highlight_color=color.rgb32(255, 240, 236),
        scale=(0.064, 0.064),
        position=(x, y, -0.025),
    )

    def _close():
        if callable(on_close):
            on_close()
            return
        cb = g.get("answer_modal") or g.get("submit_modal_token")
        if callable(cb):
            cb(token)

    btn.on_click = _close
    if parent is None and "modal_btns" in g and isinstance(g["modal_btns"], list):
        g["modal_btns"].append(btn)
    return btn


def _is_dark_espresso_strip(fill):
    if fill is None:
        return False
    try:
        r = int(round(getattr(fill, "r", 1.0) * 255))
        g_c = int(round(getattr(fill, "g", 1.0) * 255))
        b = int(round(getattr(fill, "b", 1.0) * 255))
        return abs(r - 36) <= 12 and abs(g_c - 26) <= 12 and abs(b - 24) <= 12
    except Exception:
        return False


def is_light_text_color(col):
    """Detect white, cream, or pale-gold text that would become unreadable on cream panels."""
    if col is None:
        return False
    try:
        # 0.7.16 (GEM-385): by brightness, not by a colour box. Pale gold (245,203,92) slipped through the old test
        # (its blue is under 120) and printed "Cash $350" gold on cream on nearly every window.
        return relative_luminance(col) >= 0.17
    except Exception:
        return False


def relative_luminance(col):
    def _lin(v):
        v = float(v)
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * _lin(getattr(col, "r", 0.0)) + 0.7152 * _lin(getattr(col, "g", 0.0)) + 0.0722 * _lin(getattr(col, "b", 0.0))


AMBER_INK_RGB = (122, 72, 8)          # what gold text becomes on a cream window: still warm, 7 to 1 on cream


def dark_ink_for(col):
    """The dark colour to print instead of a light one: gold and orange turn deep amber, anything else espresso."""
    try:
        r, g_c, b = float(col.r), float(col.g), float(col.b)
        if r > 0.6 and r - b > 0.25 and g_c - b > 0.10:
            return AMBER_INK_RGB
    except Exception:
        pass
    return ESPRESSO_INK_RGB


def _strip_legacy_modal_layers(g):
    mr = g.get("modal_root")
    if mr is None:
        return
    try:
        for ch in list(getattr(mr, "children", [])):
            if 0.015 <= float(getattr(ch, "z", 0)) <= 0.025 and float(getattr(ch, "scale_x", 0)) >= 1.0:
                ch.enabled = False
    except Exception:
        pass


def _wire_barnaby_and_santa(g):
    try:
        from PIL import Image
        from ursina import Texture, color
    except Exception:
        return
    bp = resolve_standee_path("barnaby")
    pf = g.get("purveyor_fig")
    if bp and pf is not None:
        try:
            with Image.open(bp) as im:
                tex = Texture(im.convert("RGBA"))
            pf.texture = tex
            pf.color = color.white
            pf.unlit = True
            pf.shader = None
            g["PURVEYOR_TEX"] = tex
        except Exception:
            pass
    ui10 = g.get("_UI0710")
    if ui10 is not None and hasattr(ui10, "_standee_path"):
        orig_sp = ui10._standee_path
        if not getattr(orig_sp, "_santa0713_3", False):
            def _patched_sp(name, *a, **kw):
                hit = resolve_standee_path(name)
                return hit if hit else orig_sp(name, *a, **kw)
            _patched_sp._santa0713_3 = True
            ui10._standee_path = _patched_sp


def _draw_market_extra_icon_pil(kind, rgb):
    from PIL import Image, ImageDraw
    for fn in (f"market_{kind}.png", f"expansion_{kind}.png"):
        for sub in ("ui_0710", f"exp_{kind}", "074"):
            p = os.path.join(HERE, "art", sub, fn)
            if os.path.isfile(p):
                try:
                    im = Image.open(p).convert("RGBA")
                    im.thumbnail((256, 256), Image.Resampling.LANCZOS)
                    canvas = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
                    canvas.alpha_composite(im, ((256 - im.width) // 2, (256 - im.height) // 2))
                    return canvas
                except Exception:
                    pass
    S = 256
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    r, g2, b = rgb
    ink = (54, 40, 34, 255)
    cream = (255, 252, 244, 255)
    brass = (232, 190, 92, 255)
    d.rounded_rectangle((10, 10, S - 10, S - 10), radius=52, fill=(r, g2, b, 255), outline=(255, 255, 255, 255), width=7)
    d.rounded_rectangle((22, 18, S - 22, 74), radius=28, fill=tuple(int(c + (255 - c) * .28) for c in (r, g2, b)) + (255,))
    d.rounded_rectangle((58, 96, 198, 192), radius=20, fill=cream, outline=ink, width=6)
    d.rounded_rectangle((98, 72, 158, 100), radius=10, fill=brass, outline=ink, width=5)
    d.line((62, 138, 194, 138), fill=ink, width=5)
    d.rounded_rectangle((114, 126, 142, 152), radius=6, fill=brass, outline=ink, width=4)
    return im


def _wire_market_and_standee_picker(g):
    ui03 = g.get("_UI073")
    if ui03 is not None:
        if isinstance(getattr(ui03, "DESK_KEYS", None), dict):
            ui03.DESK_KEYS["j"] = "career"
        if isinstance(getattr(ui03, "DESK_ICON", None), dict):
            ui03.DESK_ICON["career"] = "Career"

    ui10 = g.get("_UI0710")
    if ui10 is None:
        return

    ui10.MARKET_KINDS = normalize_market_kinds(getattr(ui10, "MARKET_KINDS", ()))

    orig_icon_pil = getattr(ui10, "_icon_pil", None)
    if callable(orig_icon_pil) and not getattr(orig_icon_pil, "_chrome0713_3", False):
        def _safe_icon_pil(kind, rgb=(160, 190, 230)):
            if kind == "career":
                return _draw_market_extra_icon_pil(kind, rgb)
            return orig_icon_pil(kind, rgb)
        _safe_icon_pil._chrome0713_3 = True
        ui10._icon_pil = _safe_icon_pil

    def _open_market_framed():
        from ursina import Button, Entity, Func, Text, camera, color, invoke
        ls = g.get("LATEST_STATE") or {}
        if not ls.get("waiting_pick"):
            toast = g.get("show_action_toast")
            if callable(toast):
                toast("The Market opens on your turn, while your hand is out.", 2.2)
            return False
        ui10.close_market()
        ui10.MARKET_KINDS = normalize_market_kinds(getattr(ui10, "MARKET_KINDS", ()))
        kinds = []
        for item in list(ui10.MARKET_KINDS):
            kind, label, blurb, rgb = item[0], item[1], item[2], item[3]
            sub, closed = ui10._market_sub(kind)
            if kind in ("night", "lottery") and closed:
                continue
            kinds.append((kind, label, blurb, rgb, sub, closed))

        W, H = 1.48, 0.78
        root = Entity(parent=camera.ui, z=-0.20)
        ui10._ST["hub"] = root
        scrim = Button(text="", parent=root, model="quad", scale=(4, 2.5),
                       color=color.rgba32(10, 14, 22, 165),
                       highlight_color=color.rgba32(10, 14, 22, 165), position=(0, 0, 0.05))
        scrim.on_click = ui10.close_market

        ctex = load_chrome_textures()
        panel_tex = ctex.get("panel_large") or (g.get("UI_KIT_TEX") or {}).get("panel_large")
        Entity(parent=root, model="quad", texture=panel_tex, scale=(W, H),
               color=color.white if panel_tex else color.rgb32(*CREAM_FALLBACK_RGB),
               position=(0, 0, 0.04), unlit=True)

        ink_col = color.rgb32(48, 32, 20)
        muted_col = g.get("MUTED_INK", color.rgb32(96, 78, 68))
        Text("Crosstown Market & City Desks", parent=root, position=(0, H * (0.323 if ctex.get("panel_large") else 0.405), 0.01),
             origin=(0, 0), scale=0.76, color=ink_col)
        Text("Pick a desk or shop. Press K or Esc to close.", parent=root,
             position=(0, H * (-0.325 if ctex.get("panel_large") else 0.322), 0.01), origin=(0, 0), scale=0.54, color=muted_col)
        add_modal_close_x(g, W=W, H=H * (0.86 if ctex.get("panel_large") else 1.0), parent=root, on_close=ui10.close_market)

        n = max(1, len(kinds))
        # 0.7.16 (GEM-613 item 7, Michael): up to seven desks sit in ONE row, centred in the frame both ways.
        # Before, seven desks made two rows (4 + 3) whose top row touched the frame while both sides stood empty.
        one_row = n <= 8                        # 0.7.17: eight with Weekend Projects
        cols = n if one_row else ((n + 1) // 2)
        rows_n = 1 if one_row else 2
        inner_w = W - 0.30
        gap_x = 0.028 if n <= 7 else 0.023
        tw = min(0.165 if n <= 4 else (0.130 if n <= 7 else 0.115 if one_row else 0.112), (inner_w - (cols - 1) * gap_x) / max(1, cols))

        def _safe_pick(k_id):
            ui10.close_market()
            invoke(ui10._market_pick, k_id, delay=0.01)

        shown = []
        for idx, (kind, label, blurb, rgb, sub, closed) in enumerate(kinds):
            r_i = idx // cols
            c_i = idx % cols
            row_count = min(cols, n - r_i * cols)
            span_x = row_count * tw + max(0, row_count - 1) * gap_x
            x = -span_x * 0.5 + tw * 0.5 + c_i * (tw + gap_x)
            y_icon = (0.050 if n <= 4 else 0.015) if rows_n == 1 else (0.100 if r_i == 0 else -0.112)

            b = Button(
                text="",
                parent=root,
                model="quad",
                texture=ui10._tex(ui10._icon_pil(kind, rgb)),
                scale=(tw, tw),
                position=(x, y_icon, 0.0),
                color=color.white if not closed else color.rgb32(198, 202, 212),
                highlight_color=color.rgb32(255, 250, 232) if not closed else color.rgb32(198, 202, 212),
            )
            b.on_click = Func(_safe_pick, kind)
            # 0.7.17: the words under a picture press the same button (a click on them used to close the Market)
            under = Button(text="", parent=root, model="quad", scale=(tw + gap_x, 0.110), position=(x, y_icon - tw * 0.5 - 0.055, 0.02),
                           color=color.clear, highlight_color=color.clear, pressed_color=color.clear)
            under._bubble_skip = True
            under.on_click = Func(_safe_pick, kind)
            lbl_y = y_icon - tw * 0.5 - 0.026
            wrap_n = max(10, int((tw + gap_x) / (0.0125 * 0.54)))
            Text(str(label), parent=root, position=(x, lbl_y, -0.01),
                 origin=(0, 0), scale=0.62 if rows_n == 1 else 0.54, color=ink_col)
            if rows_n == 1 and n <= 4:
                Text("\n".join(textwrap.wrap(str(blurb), wrap_n + 6)[:2]), parent=root, position=(x, lbl_y - 0.020, -0.01),
                     origin=(0, 0.5), scale=0.50, color=muted_col)
                sub_y = lbl_y - 0.066
            else:
                sub_y = lbl_y - 0.020
            # 0.7.16: the "free" / "1h" notes were pale gold on cream (contrast 3.9); they are dark amber now
            Text("\n".join(textwrap.wrap(str(sub), wrap_n)[:3]), parent=root, position=(x, sub_y, -0.01),
                 origin=(0, 0.5), scale=0.54 if rows_n == 1 else 0.50,
                 color=color.rgb32(122, 72, 8) if not closed else muted_col)
            shown.append(kind)

        btn_tex = ctex.get("btn_secondary_cream") or (g.get("UI_KIT_TEX") or {}).get("v3_btn_cream")
        cb = Button(text="", parent=root, model="quad", texture=btn_tex,
                    scale=(0.24, 0.050), position=(0, -H * 0.395, 0.0),
                    color=color.white if btn_tex else color.rgb32(232, 224, 202),
                    highlight_color=color.rgb32(255, 248, 228))
        cb.on_click = ui10.close_market
        Text("Close", parent=root, position=(0, -H * 0.395, -0.01), origin=(0, 0), scale=0.58, color=ink_col)
        ui10._ST["checks"]["market_hub"] = shown
        return True

    ui10.open_market = _open_market_framed
    g["open_market"] = _open_market_framed
    mb = (getattr(ui10, "_ST", None) or {}).get("market_btn")
    if isinstance(mb, dict) and mb.get("btn") is not None:
        try:
            from ursina import Func
            mb["btn"].on_click = Func(_open_market_framed)
        except Exception:
            pass

    try:
        chars_doc = ui10._chars()
        if isinstance(chars_doc, dict):
            chars_doc["players"] = discover_extra_player_standees(HERE, chars_doc.get("players"))
    except Exception:
        pass

    orig_char_win = getattr(ui10, "open_character_window", None)
    if callable(orig_char_win) and not getattr(orig_char_win, "_gem318", False):
        def _open_character_window_gem318(menu, page=None):
            from ursina import Button, Func, color
            if page is not None:
                _CHAR_PAGE_STATE["page"] = int(page)
            allopts = list(menu.get("options") or [])
            base_opts = [dict(o) for o in allopts if o.get("character_id")]
            back = next((o for o in allopts if not o.get("character_id") and str(o.get("key", "")) == ""), None)

            known_files = {str(o.get("standee", "")).lower() for o in base_opts if o.get("standee")}
            extra_players = discover_extra_player_standees(HERE, ui10._chars().get("players") if isinstance(ui10._chars(), dict) else [])
            next_k = len(base_opts) + 1
            for ep in extra_players:
                fn = str(ep.get("file") or ep.get("standee") or "")
                if fn and fn.lower() not in known_files:
                    base_opts.append({
                        "key": str(next_k),
                        "character_id": ep["id"],
                        "standee": fn,
                        "label": ep.get("label", ep["id"]),
                        "base_rgb": ep.get("base_rgb", [190, 205, 230]),
                    })
                    known_files.add(fn.lower())
                    next_k += 1

            per_page = 5
            total_pages = max(1, (len(base_opts) + per_page - 1) // per_page)
            cur_pg = max(0, min(int(_CHAR_PAGE_STATE.get("page", 0)), total_pages - 1))
            _CHAR_PAGE_STATE["page"] = cur_pg
            shown_opts = base_opts[cur_pg * per_page:(cur_pg + 1) * per_page]

            W, H = 1.48, 0.82
            g["clear_modal_ui"]()
            ls = g["LATEST_STATE"]
            ls["waiting_modal"] = True
            ls["heart_text_active"] = False
            ls["num_input_buf"] = ""
            g["modal_title"].text = ""
            g["modal_body"].text = ""
            ctex = load_chrome_textures()
            ptex = ctex.get("panel_large") or (g.get("UI_KIT_TEX") or {}).get("panel_large")
            g["_add_modal_box"](W, H, 0.0, 0.0, z=0.018,
                                fill=color.white if ptex else color.rgb32(*CREAM_FALLBACK_RGB), tex=ptex)
            t_str = g["_no_bang"](menu.get("title") or "Step 6 of 6 · Who You Are")
            if total_pages > 1:
                t_str += f" ({cur_pg + 1}/{total_pages})"
            ink_col = color.rgb32(*ESPRESSO_INK_RGB)
            g["_add_modal_txt"](t_str, 0.0, H * 0.405, scale=0.74, origin=(0, 0),
                                col=ink_col, bold=True, colorize=False)
            sub = g["_no_bang"](menu.get("subtitle") or "Pick any Crosstown standee to walk the board for you.")
            g["_add_modal_txt"](sub[:96], 0.0, H * 0.325, scale=0.54, origin=(0, 0), col=ink_col)

            n = max(1, len(shown_opts))
            cw, chh = 0.21, 0.32
            gap = min(0.036, (1.24 - n * cw) / max(1, n - 1)) if n > 1 else 0.0
            toks = {}

            def _pick_standee(opt_dict):
                ls["cc_character"] = opt_dict.get("character_id")
                ls["cc_standee_file"] = opt_dict.get("standee")
                cf = ls.get("cc_flow")
                if cf is not None and hasattr(cf, "wiz") and isinstance(getattr(cf.wiz, "state", None), dict):
                    cf.wiz.state["character_id"] = opt_dict.get("character_id")
                    cf.wiz.state["standee_id"] = opt_dict.get("standee")
                orig_keys = [str(o.get("key", "")) for o in allopts if o.get("character_id")]
                ans_tok = str(opt_dict.get("key", "1"))
                if orig_keys and ans_tok not in orig_keys:
                    ans_tok = orig_keys[0]
                g["answer_modal"](ans_tok)
                ls["cc_character"] = opt_dict.get("character_id")
                if cf is not None and hasattr(cf, "wiz") and isinstance(getattr(cf.wiz, "state", None), dict):
                    cf.wiz.state["character_id"] = opt_dict.get("character_id")
                    cf.wiz.state["standee_id"] = opt_dict.get("standee")

            for i, o in enumerate(shown_opts):
                x = -((n - 1) * (cw + gap)) * 0.5 + i * (cw + gap)
                im, _real = ui10._standee_pil(o.get("standee"), o.get("base_rgb"), o.get("label", ""))
                tok = str(o.get("key", str(i + 1)))
                g["_add_modal_box"](cw, chh + 0.02, x, 0.045, z=0.010,
                                    fill=color.rgb32(*[int(v) for v in (o.get("base_rgb") or (240, 232, 220))]))
                h_img = chh * 0.94
                w_img = min(cw - 0.02, h_img * im.width / float(max(1, im.height)))
                b = Button(text="", parent=g["modal_root"], model="quad", texture=ui10._tex(im),
                           color=color.white, highlight_color=color.rgb32(255, 252, 236),
                           scale=(w_img, h_img), position=(x, 0.045, -0.012))
                b.on_click = Func(_pick_standee, dict(o))
                g["modal_btns"].append(b)
                nm_s = str(o.get("label", ""))                     # 0.7.16: the whole name, on two lines if it is long
                nm_fit = g.get("fit_label_0716")
                nm_txt, nm_sc = nm_fit(nm_s, cw, 0.052, 0.52, bold=True, room=cw * 0.98) if callable(nm_fit) else (nm_s[:18], 0.52)
                g["_add_modal_txt"](nm_txt, x, -0.147, scale=nm_sc,
                                    origin=(0, 0), col=ink_col, bold=True, colorize=False)
                pb, _pl = g["_add_modal_btn"]("Pick", tok, x, -0.202, 0.15, 0.048, primary=(i == 0))
                pb.on_click = Func(_pick_standee, dict(o))
                toks[tok.lower()] = tok

            foot_y = -0.315
            if total_pages > 1:
                prev_b, _pl = g["_add_modal_btn"]("Previous", "", -0.12, foot_y, 0.20, 0.046)
                prev_b.on_click = Func(_open_character_window_gem318, menu, (cur_pg - 1) % total_pages)
                next_b, _nl = g["_add_modal_btn"]("More characters", "", 0.12, foot_y, 0.24, 0.046)
                next_b.on_click = Func(_open_character_window_gem318, menu, (cur_pg + 1) % total_pages)

            if back is not None:
                g["_add_modal_btn"]("Back", "", -0.54, foot_y, 0.16, 0.046)
                toks[""] = ""
            ls["modal_tokens"] = list(toks)
            ls["modal_meta"] = {"id": menu.get("id"), "tok_map": toks, "enter_val": "1", "input_mode": "buttons"}
            g["modal_root"].enabled = True
            ui10._ST["checks"]["character_window"] = len(base_opts)

        _open_character_window_gem318._gem318 = True
        ui10.open_character_window = _open_character_window_gem318


def _reframe_hud_and_cards(g):
    try:
        from ursina import color
    except Exception:
        return

    def _apply_hud_safe_geometry():
        ui_l = float(g.get("UI_LEFT", -0.86))
        ui_r = float(g.get("UI_RIGHT", 0.86))
        ui_asp = float(g.get("UI_ASPECT", 1.7778))
        ROW1_Y = 0.447                      # r2: the status line and the icon row, clear of the frame's top edge

        tb = g.get("top_bar")
        if tb is not None:
            tb.scale_x = ui_asp - 0.016
            tb.scale_y = 0.168          # 0.7.16 r2 (Michael: "the top is cramped"): 34 px taller at 1080p
            tb.y = 0.413

        ui02 = g.get("_UI072")
        if ui02 is not None:
            ui02.BAR_Y = ROW1_Y
            right_in = ui_r - 0.046
            grps = (getattr(ui02, "_STATE", None) or {}).get("groups") or []
            icons = (getattr(ui02, "_STATE", None) or {}).get("icons") or []
            if grps:
                total = sum(gr["w"] for gr in grps) + ui02.GROUP_GAP * (len(grps) - 1)
                x_cur = right_in - total
                ui02._STATE["bar_left"] = x_cur
                ic_i = 0
                for gr in grps:
                    gr["bg"].x = x_cur + gr["w"] * 0.5
                    gr["bg"].y = ROW1_Y
                    gr["bg"].scale_y = 0.046
                    ix = x_cur + ui02.GROUP_PAD * 0.5 + ui02.ICON_STEP * 0.5
                    for _ in range(gr["n"]):
                        if ic_i < len(icons):
                            ic = icons[ic_i]
                            ic["btn"].x = ix
                            ic["btn"].y = ROW1_Y
                            ic["dot"].x = ix + ui02.ICON_D * 0.36
                            ic["dot"].y = ROW1_Y + ui02.ICON_D * 0.36
                            ix += ui02.ICON_STEP
                            ic_i += 1
                    if gr.get("extra"):
                        vol_x = ix - ui02.ICON_STEP * 0.5 + 0.006 + ui02.VOL_W * 0.5
                        g["VOL_BTN_X"] = vol_x
                        for nm in ("vol_btn_rim", "vol_btn", "vol_txt", "vol_track_bg", "vol_track_fill", "vol_knob_rim", "vol_knob"):
                            ent = g.get(nm)
                            if ent is not None:
                                ent.y = ROW1_Y
                                if nm in ("vol_btn_rim", "vol_btn"):
                                    ent.x = vol_x          # the slider's click box moves with its track
                        if callable(g.get("sync_audio_controls")):
                            try:
                                g["sync_audio_controls"]()
                            except Exception:
                                pass
                    x_cur += gr["w"] + ui02.GROUP_GAP
                mrim = g.get("mute_btn_rim")
                if mrim is not None:
                    mrim.scale_x = 0.004
                    mrim.x = ui02._STATE["bar_left"] - 0.004

        ht = g.get("hud_title")
        if ht is not None:
            ht.origin = (-0.5, 0)
            ht.x = ui_l + 0.056
            ht.y = ROW1_Y
            try:                                   # r2: the status line at 19 px, made smaller only when it is long
                left_edge = float((getattr(ui02, "_STATE", None) or {}).get("bar_left", ui_r - 0.80)) - 0.020 if ui02 is not None else ui_r - 0.80
                room = max(0.30, left_edge - float(ht.x))
                ht.scale = 0.70
                wdt = float(getattr(ht, "width", 0.0) or 0.0)
                if wdt > room > 0:
                    ht.scale = max(0.50, 0.70 * room / wdt)
            except Exception:
                ht.scale = 0.60
            try:                                   # r2: the status line sits on its own cream pill, like the icons,
                from ursina import Entity, camera  # where it lay across the frame's wooden top edge before
                left_edge = float((getattr(ui02, "_STATE", None) or {}).get("bar_left", ui_r - 0.80)) - 0.014 if ui02 is not None else ui_r - 0.80
                p_l = ui_l + 0.040
                p_w = max(0.30, left_edge - p_l)
                pill = g.get("_hud_title_pill16")
                hudm = g.get("_CLEAN_HUD_MOD")
                key = int(p_w * 1000)
                if pill is None:
                    pill = Entity(parent=camera.ui, model="quad", color=color.rgb32(255, 248, 232), unlit=True)
                    pill.z = 0.012
                    g["_hud_title_pill16"] = pill
                if getattr(pill, "_w_key16", None) != key and hudm is not None and ui02 is not None:
                    try:
                        pill.texture = ui02._tex_cached(("title_pill16", key), lambda: hudm.make_v3_pill_button_pil(key, 52, variant="secondary"))
                        pill.color = color.white
                    except Exception:
                        pass
                    pill._w_key16 = key
                pill.scale = (p_w, 0.050)
                pill.position = (p_l + p_w * 0.5, ROW1_Y, 0.012)
                pill.enabled = bool(getattr(tb, "enabled", True)) if tb is not None else True
                ht.x = p_l + 0.020
            except Exception:
                pass

        in_left = ui_l + 0.052
        in_right = ui_r - 0.052
        span = max(0.5, in_right - in_left)
        step = span / 5.0
        warm_rim = color.rgb32(164, 130, 76)
        meter_y = 0.378

        mwidgets = g.get("meter_widgets") or {}
        for _mk, mw_d in mwidgets.items():
            idx = int(mw_d.get("idx", 0))
            mw_w = step - 0.010
            cx = in_left + (idx + 0.5) * step
            tl = cx - mw_w * 0.5 + 0.038
            tw = max(0.11, mw_w - 0.048)
            mw_d["_tl"], mw_d["_tw"] = tl, tw
            mw_d["rim"].color = warm_rim
            mw_d["rim"].scale = (mw_w + 0.004, 0.056)
            mw_d["rim"].position = (cx, meter_y, 0.02)
            mw_d["btn"].scale = (mw_w, 0.052)
            mw_d["btn"].position = (cx, meter_y, 0.01)
            mw_d["icon"].scale = (0.030, 0.030)
            mw_d["icon"].position = (cx - mw_w * 0.5 + 0.020, meter_y, -0.01)
            mw_d["txt"].scale = 0.64
            mw_d["txt"].position = (tl, meter_y + 0.021, -0.02)
            mw_d["arrow"].position = (cx + mw_w * 0.5 - 0.052, meter_y + 0.011, -0.015)
            mw_d["delta_txt"].scale = 0.60
            mw_d["delta_txt"].position = (cx + mw_w * 0.5 - 0.040, meter_y + 0.021, -0.02)
            mw_d["track"].scale = (tw, 0.013)
            mw_d["track"].position = (tl + tw * 0.5, meter_y - 0.013, 0.006)
            mw_d["bar"].y = meter_y - 0.013
            mw_d["bar"].x = tl
            mw_d["bar"].scale_y = 0.010
            mw_d["tick"].y = meter_y - 0.013
            mw_d["tick"].scale_y = 0.017

        h_mw = step - 0.010
        h_cx = in_left + 4.5 * step
        b_left = h_cx - h_mw * 0.5 + 0.038
        b_w = max(0.11, h_mw - 0.048)
        g["BAR_LEFT"] = b_left
        g["BAR_W"] = b_w
        if g.get("hrs_rim_pill") is not None:
            g["hrs_rim_pill"].color = warm_rim
            g["hrs_rim_pill"].scale = (h_mw + 0.004, 0.056)
            g["hrs_rim_pill"].position = (h_cx, meter_y, 0.02)
        if g.get("hrs_pill_bg") is not None:
            g["hrs_pill_bg"].scale = (h_mw, 0.052)
            g["hrs_pill_bg"].position = (h_cx, meter_y, 0.01)
        if g.get("hrs_icon") is not None:
            g["hrs_icon"].scale = (0.030, 0.030)
            g["hrs_icon"].position = (h_cx - h_mw * 0.5 + 0.020, meter_y, -0.01)
        if g.get("hrs_rim") is not None:
            g["hrs_rim"].scale = (b_w + 0.003, 0.015)
            g["hrs_rim"].position = (b_left + b_w * 0.5, meter_y - 0.013, 0.008)
        if g.get("hrs_bg") is not None:
            g["hrs_bg"].scale = (b_w, 0.013)
            g["hrs_bg"].position = (b_left + b_w * 0.5, meter_y - 0.013, 0.005)
        if g.get("hrs_std") is not None:
            g["hrs_std"].position = (b_left, meter_y - 0.013, 0.002)
            g["hrs_std"].scale_y = 0.010
        if g.get("hrs_ot") is not None:
            g["hrs_ot"].position = (b_left + b_w * 0.833, meter_y - 0.013, 0.001)
            g["hrs_ot"].scale_y = 0.010
        if g.get("hrs_ghost") is not None:
            g["hrs_ghost"].y = meter_y - 0.013
            g["hrs_ghost"].scale_y = 0.012
        if g.get("hrs_divider") is not None:
            g["hrs_divider"].position = (b_left + b_w * 0.833, meter_y - 0.013, -0.003)
            g["hrs_divider"].scale_y = 0.017
        if g.get("hrs_txt") is not None:
            g["hrs_txt"].scale = 0.62
            g["hrs_txt"].position = (b_left, meter_y + 0.021, -0.02)

        if ui02 is not None and isinstance((getattr(ui02, "_STATE", None) or {}).get("band"), dict):
            band_y = 0.312
            ui02.BAND_Y = band_y
            bst = ui02._STATE["band"]
            for k in ("edge", "band", "txt", "chip", "chip_shadow", "chip_txt"):
                if bst.get(k) is not None:
                    bst[k].y = band_y
            if bst.get("chip_shadow") is not None:
                mask_right = ui_l + 0.132
                mask_left = -1.60
                bst["chip_shadow"].scale_x = mask_right - mask_left
                bst["chip_shadow"].x = (mask_left + mask_right) * 0.5
                bst["chip_shadow"].z = -0.016
            if bst.get("chip") is not None:
                bst["chip"].x = ui_l + 0.068
                bst["chip"].z = -0.022
            if bst.get("chip_txt") is not None:
                bst["chip_txt"].x = ui_l + 0.068
                bst["chip_txt"].z = -0.028

        ui04 = g.get("_UI074")
        if ui04 is not None and hasattr(ui04, "_roster_top"):
            ui04._roster_top = lambda: 0.272
            rst = (getattr(ui04, "_ST", None) or {}).get("roster") or {}
            if rst.get("hdr_bg") is not None:
                rst["hdr_bg"].y = 0.272
                rst["hdr_bg"].x = ui_l + ui04.R_W * 0.5
            if rst.get("hdr") is not None:
                rst["hdr"].position = (ui_l + 0.014, 0.273, -0.01)
            if rst.get("hint") is not None:
                rst["hint"].position = (ui_l + ui04.R_W - 0.112, 0.273, -0.01)
            if rst.get("save_btn") is not None:
                rst["save_btn"].position = (ui_l + ui04.R_W - 0.052, 0.272, -0.005)
            if rst.get("save_txt") is not None:
                rst["save_txt"].position = (ui_l + ui04.R_W - 0.052, 0.273, -0.012)
            if hasattr(ui04, "_layout_roster"):
                try:
                    ui04._layout_roster()
                except Exception:
                    pass

    _apply_hud_safe_geometry()

    for fn_name in ("relayout_hud", "refresh_board_and_hud"):
        orig_fn = g.get(fn_name)
        if callable(orig_fn) and not getattr(orig_fn, "_chrome_safe0713_3", False):
            def _make_wrapped(f):
                def _w(*a, **kw):
                    res = f(*a, **kw)
                    _apply_hud_safe_geometry()
                    return res
                _w._chrome_safe0713_3 = True
                return _w
            g[fn_name] = _make_wrapped(orig_fn)

    def _sync_entry_badge_y(e, card_y=None):
        cy = float(e["btn"].y if card_y is None else card_y)
        off = e.get("badge_off_y")
        if off is None:
            ch_h = float(getattr(e["btn"], "scale_y", 0.178) or 0.178)
            bg = e.get("badge_bg")
            bh_h = float(getattr(bg, "scale_y", 0.029) or 0.029) if bg is not None else 0.029
            off = -ch_h * 0.5 + (0.023 if bh_h > 0.036 else 0.015)
            e["badge_off_y"] = off
        if e.get("badge_bg") is not None:
            e["badge_bg"].y = cy + off
        if e.get("badge_txt") is not None:
            e["badge_txt"].y = cy + off

    orig_bh = g.get("build_hand_ui")
    if callable(orig_bh) and not getattr(orig_bh, "_bottom_badge0713_3", False):
        def _bh_bottom(*a, **kw):
            res = orig_bh(*a, **kw)
            entries = g.get("tray_entries") or []
            cbtns = g.get("card_buttons") or []
            for idx, e in enumerate(entries):
                if "badge_bg" not in e and (idx * 4 + 3) < len(cbtns):
                    e["badge_bg"] = cbtns[idx * 4 + 2]
                    e["badge_txt"] = cbtns[idx * 4 + 3]
                _sync_entry_badge_y(e, e.get("base_y"))
            return res
        _bh_bottom._bottom_badge0713_3 = True
        g["build_hand_ui"] = _bh_bottom

    orig_shc = g.get("set_highlighted_card")
    if callable(orig_shc) and not getattr(orig_shc, "_bottom_badge0713_3", False):
        def _shc_bottom(slot_i, *a, **kw):
            res = orig_shc(slot_i, *a, **kw)
            for e in (g.get("tray_entries") or []):
                try:
                    _sync_entry_badge_y(e)
                except Exception:
                    pass
            return res
        _shc_bottom._bottom_badge0713_3 = True
        g["set_highlighted_card"] = _shc_bottom

    for ui_mod in (g.get("_UI072"), g.get("_UI073")):
        if ui_mod is None:
            continue
        for hname in ("_hover_on", "_hover_off"):
            oh = getattr(ui_mod, hname, None)
            if callable(oh) and not getattr(oh, "_bottom_badge0713_3", False):
                def _mk_h(fn_h):
                    def _wh(*a, **kw):
                        r = fn_h(*a, **kw)
                        for e in (g.get("tray_entries") or []):
                            try:
                                _sync_entry_badge_y(e)
                            except Exception:
                                pass
                        return r
                    _wh._bottom_badge0713_3 = True
                    return _wh
                setattr(ui_mod, hname, _mk_h(oh))


def _wire_dark_pastel_blue_theme(g):
    try:
        from ursina import color, window
        window.color = color.rgb32(*OUTER_FRAME_RGB)
    except Exception:
        pass


def install(g):
    tex = load_chrome_textures()
    _wire_dark_pastel_blue_theme(g)
    _strip_legacy_modal_layers(g)
    _wire_barnaby_and_santa(g)
    _wire_market_and_standee_picker(g)

    kit = g.get("UI_KIT_TEX")
    if not isinstance(kit, dict):
        kit = {}
        g["UI_KIT_TEX"] = kit
    for k, t in tex.items():
        kit[k] = t

    for var_name, key in (
        ("top_bar", "hud_top_bar"),
        ("hud_top_bg", "hud_top_bar"),
        ("roster_bg", "roster_panel"),
        ("dock_bg", "card_tray"),
        ("hand_tray_bg", "card_tray"),
        ("tooltip_bg", "tooltip"),
    ):
        ent = g.get(var_name)
        if ent is not None and key in tex:
            try:
                ent.texture = tex[key]
                from ursina import color
                ent.color = color.white
            except Exception:
                pass

    modal_shell = {"w": 1.30, "h": 0.78}

    orig_box = g.get("_add_modal_box")
    if callable(orig_box) and not getattr(orig_box, "_chrome_v4_3", False):
        def _framed_box(w, h, x=0.0, y=0.01, z=0.018, fill=None, tex=None):
            # Strip legacy dark espresso title strips so dark ink titles always read cleanly on cream
            if tex is None and h <= 0.085 and _is_dark_espresso_strip(fill):
                return None
            if float(z) >= 0.016 and float(w) >= 0.80 and float(h) >= 0.35:
                modal_shell["w"], modal_shell["h"] = float(w), float(h)
                # 0.7.16 (GEM-385): one frame for every window. The small ornate frame has wide clear margins, so a
                # window that used it (the "X is on your square" prompt) printed its text outside the frame.
                ct = load_chrome_textures().get("panel_large")
                if ct is not None:
                    tex = ct
                    try:
                        from ursina import color
                        fill = color.white
                    except Exception:
                        pass
                elif tex is None and fill is None:
                    try:
                        from ursina import color
                        fill = color.rgb32(*CREAM_FALLBACK_RGB)
                    except Exception:
                        pass
            elif tex is None and float(w) >= 0.80 and load_chrome_textures().get("panel_large") is not None:
                # 0.7.16 r2 (Michael: "the texts are not in the frames"): inside Prism's frame the old list panels
                # showed as a brighter white block, wider than the frame's clear area, with the buttons and text
                # sitting on it instead of on the frame. The block is no longer drawn; the frame is the panel.
                try:
                    c = fill
                    lum = (0.2126 * float(c[0]) + 0.7152 * float(c[1]) + 0.0722 * float(c[2])) if c is not None else 1.0
                    if lum >= 0.86:
                        from ursina import color
                        fill = color.rgba32(255, 253, 246, 0)
                except Exception:
                    pass
            return orig_box(w, h, x, y, z, fill, tex)
        _framed_box._chrome_v4_3 = True
        g["_add_modal_box"] = _framed_box

    orig_txt = g.get("_add_modal_txt")
    if callable(orig_txt) and not getattr(orig_txt, "_chrome_v4_3", False):
        def _safe_modal_txt(text_str, x, y, scale=0.66, origin=(-0.5, 0), col=None, bold=False, italic=False, colorize=True, z=-0.02):
            W = float(modal_shell.get("w", 1.30))
            H = float(modal_shell.get("h", 0.78))
            fx, fy = float(x), float(y)
            max_y = H * 0.405
            min_y = -H * 0.415
            if fy > max_y:
                fy = max_y
            elif fy < min_y:
                fy = min_y
            if origin and origin[0] == -0.5:
                fx = max(-W * 0.435, fx)
            elif origin and origin[0] == 0.5:
                fx = min(W * 0.435, fx)
            # P0_GEM-339 #7: NEVER print white/cream text on cream panels — works WITH or WITHOUT art/ui_chrome_v4!
            if is_light_text_color(col):
                try:
                    from ursina import color
                    col = color.rgb32(*dark_ink_for(col))
                except Exception:
                    pass
            return orig_txt(text_str, fx, fy, scale=scale, origin=origin, col=col, bold=bold, italic=italic, colorize=colorize, z=z)
        _safe_modal_txt._chrome_v4_3 = True
        g["_add_modal_txt"] = _safe_modal_txt

    _reframe_hud_and_cards(g)

    g["forward_step_path_0713"] = forward_step_path
    g["resolve_card_art_path_0713"] = resolve_card_art_path
    g["resolve_standee_path_0713"] = resolve_standee_path
    g["discover_extra_player_standees_0713"] = discover_extra_player_standees
    g["clamp_tooltip_pos_0713"] = clamp_tooltip_pos
    g["UI_CHROME_V4"] = tex
    g["add_modal_close_x"] = lambda W=1.54, H=0.86, token="": add_modal_close_x(g, W=W, H=H, token=token)
    return True

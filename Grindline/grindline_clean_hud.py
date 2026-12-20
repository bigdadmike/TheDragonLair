"""GRINDLINE Clean Tabletop HUD v4 — UI Kit v3 (P0_GEM-150 + P1_GEM-152 + P1_GEM-128).

Implements Prism's UI Kit v3 visual & anti-artifact specification for GRINDLINE 0.6.3+:
1. Anti-Artifact Panda3D/Ursina Texture Pipeline (KIT.md Section 5):
   - Auto-discovers true lossless 32-bit RGBA runtime frames from `ui_kit_v3/`
     (`runtime_modal_wide.png`, `runtime_modal_compact.png`, `runtime_toast_pill.png`,
     `runtime_btn_secondary_cream.png`, `runtime_btn_close_circle.png`) alongside all 22
     `ui_redesign_v2/` assets, with supersampled 2x Lanczos procedural RGBA fallbacks.
   - Applies edge alpha-bleeding (`#2A1F1D` RGB into `alpha == 0` pixels) to eliminate dark
     alpha halos, clamps UV wrap (`WM_clamp`), sets linear min/mag filtering (`FT_linear`),
     and enforces `TransparencyAttrib.M_alpha`.
   - Enforces strict Z-layer separation:
     Board (0.00) -> Top HUD (-0.02) -> Running Ticker (-0.03) -> Toast Lane (-0.05) ->
     Hover Card Preview (-0.08) -> Dim Scrim (-0.10) -> Modal Frame (-0.12) ->
     Modal Content & Buttons (-0.14) -> Tooltips (-0.20).
2. Continuous Running Ticker Band (P0_GEM-150 Section 1):
   - Thin 38px (@1080p) full-width espresso/brass crawl ribbon scrolling right-to-left at
     55 px/s (scaled by 1x / 2x speed), carrying CTSE prices + green/red deltas, active
     Crosstown Herald headline, and short city/rival items. Pauses on hover; click opens
     full Crosstown Herald modal; small Top Bar toggle shows/hides ribbon.
3. Framed Standings Table Modal (P0_GEM-150 Section 2):
   - Wide modal (`1160px` @ 1080p) with dim scrim, `#2A1F1D` header row, 4 player rows with
     6px left seat color stripe, gold highlight on `You`, spelled-out headers
     (`Seat | Tier | Bankroll | Clout | Credentials | Joy | Cash`), right-aligned numbers,
     formatted cash (`$1,079`), inline weekly up/down delta arrows, and 4 `Stats: <Seat>`
     pill buttons underneath.
4. Single Toast Lane (P0_GEM-150 Section 3):
   - Dedicated 2-slot FIFO toast queue (`max_visible = 2`) using `runtime_toast_pill.png`,
     positioned cleanly clear of stat meters with smooth fade-out.
5. Deduplicated Card Text Helper & Walk Speed Multipliers (P0_GEM-150 Section 3 + GEM-119):
   - Prevents duplicate flavor/effect lines on Card Detail modals and provides the 0.6.3
     `1x` walk cadence (~2x slower/clearer than 0.6.1/0.6.2, `2x` double speed, `Instant` snap).

Zero engine rules touched. Zero game/bot RNG calls. 100% safe for `--bot 4` parity.
"""
from __future__ import annotations

import collections
import math
import os
import re
import time

try:
    import grindline_mouse_polish as mp
    clean_button_label = mp.clean_button_label
    HIDDEN_SHORTCUTS = mp.HIDDEN_SHORTCUTS
    format_disabled_reason = mp.format_disabled_reason
    FloatingPopupManager = mp.FloatingPopupManager
    render_clock_dial_png = mp.render_clock_dial_png
except Exception:
    mp = None
    HIDDEN_SHORTCUTS = ()
    FloatingPopupManager = None
    render_clock_dial_png = None

    def clean_button_label(label):
        return str(label or "")

    def format_disabled_reason(reason, *args, **kwargs):
        return str(reason or "")


# Strict UI Kit v3 Z-Layer Separation (KIT.md Section 5.5)
Z_BOARD = 0.00
Z_TOP_HUD = -0.02
Z_TICKER = -0.03
Z_TOAST = -0.05
Z_HOVER_CARD = -0.08
Z_SCRIM = -0.10
Z_MODAL_FRAME = -0.12
Z_MODAL_CONTENT = -0.14
Z_MODAL_BTN_TXT = -0.16
Z_TOOLTIP = -0.20

# Canonical UI Kit v3 Palette (KIT.md Section 1)
PALETTE_V3 = {
    "cream_fill": (251, 246, 234),       # #FBF6EA
    "zebra_alt": (242, 232, 213),        # #F2E8D5
    "sidebar_well": (235, 226, 204),     # #EBE2CC
    "espresso": (42, 31, 29),            # #2A1F1D
    "tabletop_dark": (24, 19, 16),       # #181310
    "body_ink": (30, 28, 26),            # #1E1C1A
    "muted_ink": (100, 116, 139),        # #64748B
    "brass": (201, 162, 77),             # #C9A24D
    "brass_halo": (229, 193, 108),       # #E5C16C
    "emerald": (27, 138, 90),            # #1B8A5A
    "emerald_hover": (34, 168, 110),     # #22A86E
    "emerald_pressed": (19, 104, 67),    # #136843
    "disabled_pri": (174, 184, 180),     # #AEB8B4
    "disabled_sec": (229, 224, 213),     # #E5E0D5
    "table_gain": (15, 118, 110),        # #0F766E
    "table_loss": (190, 24, 93),         # #BE185D
    "ticker_gain": (34, 197, 94),        # #22C55E
    "ticker_loss": (239, 68, 68),        # #EF4444
    "you_row_gold": (245, 203, 92, 72),  # rgba(245, 203, 92, 0.28)
    "scrim_rgba": (24, 19, 16, 148),     # rgba(24, 19, 16, 0.58)
}

SEAT_ORDER = ("You", "Tanner Vance", "Sloane Mercer", "Devon Cho")

SEAT_STRIPE_RGB = {
    "You": (56, 189, 248),               # #38BDF8
    "Tanner Vance": (244, 63, 94),       # #F43F5E
    "Tanner": (244, 63, 94),
    "Sloane Mercer": (168, 85, 247),     # #A855F7
    "Sloane": (168, 85, 247),
    "Devon Cho": (16, 185, 129),         # #10B981
    "Devon": (16, 185, 129),
}

SEAT_COLOR_KEY = {
    "You": "gold",
    "Tanner Vance": "rose",
    "Tanner": "rose",
    "Sloane Mercer": "violet",
    "Sloane": "violet",
    "Devon Cho": "emerald",
    "Devon": "emerald",
}

SEAT_BANNER_RGB = {
    "gold": (245, 196, 56),
    "rose": (244, 63, 94),
    "violet": (168, 85, 247),
    "emerald": (16, 185, 129),
}

UI_REDESIGN_V2_MANIFEST = {
    "banner_gold": "banner_action_gold.png",
    "banner_rose": "banner_action_rose.png",
    "banner_violet": "banner_action_violet.png",
    "banner_emerald": "banner_action_emerald.png",
    "tile_gold": "hud_player_tile_gold.png",
    "tile_rose": "hud_player_tile_rose.png",
    "tile_violet": "hud_player_tile_violet.png",
    "tile_emerald": "hud_player_tile_emerald.png",
    "avatar_gold": "avatar_player_gold.png",
    "avatar_rose": "avatar_tanner_rose.png",
    "avatar_violet": "avatar_sloane_violet.png",
    "avatar_emerald": "avatar_devon_emerald.png",
    "clock_frame": "clock_dial_40h_frame.png",
    "choice_card": "card_choice_float.png",
    "icon_clout": "icon_clout.png",
    "icon_credentials": "icon_credentials.png",
    "icon_joy": "icon_joy.png",
    "icon_stocks": "icon_stocks.png",
    "icon_deed": "icon_deed.png",
    "icon_insurance": "icon_insurance.png",
    "btn_action_emerald": "btn_action_pill_emerald.png",
    "btn_pause_circle": "btn_pause_circle.png",
}

UI_KIT_V3_RUNTIME_MANIFEST = {
    "modal_wide": "runtime_modal_wide.png",
    "modal_compact": "runtime_modal_compact.png",
    "toast_pill": "runtime_toast_pill.png",
    "btn_secondary_cream": "runtime_btn_secondary_cream.png",
    "btn_close_circle": "runtime_btn_close_circle.png",
}

# GEM-119 Piece Walk Timing Constants (0.6.3: 1x takes ~2x as long as 0.6.1/0.6.2; 2x doubles 1x)
WALK_STEP_DT_1X = 0.32
WALK_STEP_DT_2X = 0.16
RIVAL_WALK_DT_1X = 0.24
RIVAL_WALK_DT_2X = 0.12
STANDEE_ANGULAR_SPEED_1X = 1.425
STANDEE_HOP_DUR_1X = 0.76


def walk_step_dt(speed_mode="1x", rival=False):
    mode = str(speed_mode or "1x")
    if mode == "Instant":
        return 0.0
    if rival:
        return RIVAL_WALK_DT_2X if mode == "2x" else RIVAL_WALK_DT_1X
    return WALK_STEP_DT_2X if mode == "2x" else WALK_STEP_DT_1X


def standee_angular_rate(speed_mode="1x"):
    mode = str(speed_mode or "1x")
    if mode == "Instant":
        return 999.0
    mult = 2.0 if mode == "2x" else 1.0
    return STANDEE_ANGULAR_SPEED_1X * mult


def find_art_asset(subdir, filename, search_roots=None):
    here = os.path.dirname(os.path.abspath(__file__))
    roots = list(search_roots or [])
    roots.extend([
        os.path.join(here, "art", subdir),
        os.path.join(here, subdir),
        os.path.join(here, "..", "art", subdir),
        os.path.join(here, "..", "ui_kit_v3") if subdir == "ui_kit_v3" else os.path.join(here, "..", subdir),
        os.path.join(here, "..", "..", "Drops", "GRINDLINE", subdir),
        os.path.join(here, "..", "..", "Art", "GRINDLINE", subdir),
        os.path.join(here, "..", "..", "Drops", "Art", "GRINDLINE", subdir),
    ])
    for r in roots:
        p = os.path.abspath(os.path.join(r, filename))
        if os.path.isfile(p):
            return p
    return None


def find_ui_redesign_asset(filename, search_roots=None):
    return find_art_asset("ui_redesign_v2", filename, search_roots=search_roots)


def find_ui_kit_v3_asset(filename, search_roots=None):
    return find_art_asset("ui_kit_v3", filename, search_roots=search_roots)


def discover_all_ui_v2(search_roots=None):
    return {slot: find_ui_redesign_asset(fn, search_roots=search_roots) for slot, fn in UI_REDESIGN_V2_MANIFEST.items()}


def discover_all_ui_v3(search_roots=None):
    return {slot: find_ui_kit_v3_asset(fn, search_roots=search_roots) for slot, fn in UI_KIT_V3_RUNTIME_MANIFEST.items()}


def is_true_png_file(path):
    """KIT.md Section 5.1: Reject JPEG-in-PNG files on UI quads so borders never show mosquito ringing."""
    if not path or not os.path.isfile(path):
        return False
    try:
        with open(path, "rb") as f:
            sig = f.read(8)
        return sig == b"\x89PNG\r\n\x1a\n"
    except OSError:
        return False


def alpha_bleed_rgba(pil_im, bleed_rgb=(42, 31, 29)):
    """KIT.md Section 5.4: Fill RGB of transparent pixels with border espresso RGB to prevent dark bilinear fringes."""
    from PIL import Image
    im = pil_im.convert("RGBA")
    r, g, b, a = im.split()
    bg = Image.new("RGBA", im.size, tuple(bleed_rgb) + (0,))
    fg_rgb = Image.merge("RGBA", (r, g, b, Image.new("L", im.size, 255)))
    mixed = Image.composite(fg_rgb, bg, a)
    mr, mg, mb, _ = mixed.split()
    return Image.merge("RGBA", (mr, mg, mb, a))


def apply_smooth_ui_tex(ursina_tex):
    """KIT.md Section 5.3: Disable mipmaps, clamp UVs, and force linear filtering on Panda3D UI textures."""
    if ursina_tex is None:
        return None
    try:
        from panda3d.core import SamplerState
        ptex = getattr(ursina_tex, "_texture", None)
        if ptex is not None:
            ptex.setMinfilter(SamplerState.FT_linear)
            ptex.setMagfilter(SamplerState.FT_linear)
            ptex.setWrapU(SamplerState.WM_clamp)
            ptex.setWrapV(SamplerState.WM_clamp)
    except Exception:
        try:
            ursina_tex.filtering = "bilinear"
        except Exception:
            pass
    return ursina_tex


def apply_smooth_ui_entity(ent):
    """KIT.md Section 5.4: Force M_alpha smooth blending on UI quads (never M_binary / cutout)."""
    if ent is None:
        return None
    try:
        from panda3d.core import TransparencyAttrib
        ent.setTransparency(TransparencyAttrib.M_alpha)
    except Exception:
        pass
    return ent


# ---------------------------------------------------------------------------
# Supersampled 2x Lanczos Procedural True-PNG UI Kit v3 Frame & Pill Builders
# ---------------------------------------------------------------------------
def make_v3_modal_pil(width=1160, height=652, title_bar_h=64, radius=18):
    """KIT.md Section 3: #FBF6EA cream modal, 3px #2A1F1D outer stroke, 2px #C9A24D brass keyline,
    64px #2A1F1D title bar, 14px corner brass rivets, rendered at 2x and Lanczos-downsampled."""
    from PIL import Image, ImageDraw
    S = 2
    W, H = width * S, height * S
    R = radius * S
    TH = title_bar_h * S
    im = Image.new("RGBA", (W, H), PALETTE_V3["espresso"] + (0,))
    d = ImageDraw.Draw(im)

    esp = PALETTE_V3["espresso"] + (255,)
    cream = PALETTE_V3["cream_fill"] + (255,)
    brass = PALETTE_V3["brass"] + (255,)
    brass_hi = PALETTE_V3["brass_halo"] + (255,)

    # Soft drop shadow
    pad = 10 * S
    d.rounded_rectangle([pad + 4 * S, pad + 8 * S, W - pad + 2 * S, H - 2 * S], radius=R, fill=(24, 19, 16, 108))

    # Main cream card body + 3px espresso outer stroke
    x0, y0, x1, y1 = pad, pad, W - pad, H - pad - 4 * S
    d.rounded_rectangle([x0, y0, x1, y1], radius=R, fill=cream, outline=esp, width=3 * S)

    # Top 64px #2A1F1D title bar clipped cleanly inside rounded corners
    hdr_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hdr_layer)
    hd.rounded_rectangle([x0 + 2 * S, y0 + 2 * S, x1 - 2 * S, y0 + TH], radius=max(4, R - 2 * S), fill=esp)
    hd.rectangle([x0 + 2 * S, y0 + TH - R, x1 - 2 * S, y0 + TH], fill=esp)
    im.alpha_composite(hdr_layer)
    d.line([(x0 + 3 * S, y0 + TH), (x1 - 3 * S, y0 + TH)], fill=brass, width=2 * S)

    # Inner 2px #C9A24D metro-brass keyline
    inset = 6 * S
    d.rounded_rectangle([x0 + inset, y0 + inset, x1 - inset, y1 - inset], radius=max(4, R - 4 * S), outline=brass, width=2 * S)

    # Four 14x14px corner brass rivets
    rv = 7 * S
    roff = 16 * S
    for cx, cy in ((x0 + roff, y0 + roff), (x1 - roff, y0 + roff), (x0 + roff, y1 - roff), (x1 - roff, y1 - roff)):
        d.ellipse([cx - rv, cy - rv, cx + rv, cy + rv], fill=brass, outline=esp, width=max(2, S))
        d.ellipse([cx - rv // 2, cy - rv // 2, cx + rv // 3, cy + rv // 3], fill=brass_hi)

    out = im.resize((width, height), Image.Resampling.LANCZOS)
    return alpha_bleed_rgba(out)


def make_v3_pill_button_pil(width=240, height=52, variant="primary", state="normal"):
    """KIT.md Section 3.01: Full-pill Primary Emerald / Secondary Cream / Disabled button across states."""
    from PIL import Image, ImageDraw
    S = 2
    W, H = width * S, height * S
    im = Image.new("RGBA", (W, H), PALETTE_V3["espresso"] + (0,))
    d = ImageDraw.Draw(im)
    esp = PALETTE_V3["espresso"] + (255,)
    brass_hi = PALETTE_V3["brass_halo"] + (255,)

    if state == "disabled":
        fill = (PALETTE_V3["disabled_pri"] if variant == "primary" else PALETTE_V3["disabled_sec"]) + (235,)
        stroke = (120, 126, 132, 220)
        y_off, sh_h = 2 * S, 0
    else:
        if variant == "primary":
            rgb = (PALETTE_V3["emerald_hover"] if state == "hover"
                   else (PALETTE_V3["emerald_pressed"] if state == "pressed" else PALETTE_V3["emerald"]))
        elif variant == "amber":
            rgb = (250, 190, 72) if state == "hover" else ((212, 132, 24) if state == "pressed" else (238, 164, 48))
        else:
            rgb = (255, 252, 244) if state == "hover" else ((235, 226, 204) if state == "pressed" else PALETTE_V3["cream_fill"])
        fill = rgb + (255,)
        stroke = brass_hi if state == "hover" else esp
        y_off = 2 * S if state == "pressed" else 0
        sh_h = 1 * S if state == "pressed" else 4 * S

    pad = 4 * S
    rad = (H - 2 * pad - 4 * S) // 2
    if sh_h > 0:
        d.rounded_rectangle([pad, pad + sh_h, W - pad, H - pad], radius=rad, fill=esp)
    d.rounded_rectangle([pad, pad + y_off, W - pad, H - pad - 4 * S + y_off], radius=rad, fill=fill, outline=stroke, width=max(3, int(2.5 * S)))
    if variant == "secondary" and state != "disabled":
        d.rounded_rectangle([pad + 4 * S, pad + 4 * S + y_off, W - pad - 4 * S, H - pad - 8 * S + y_off],
                            radius=max(4, rad - 4 * S), outline=PALETTE_V3["brass"] + (180,), width=max(2, S))

    out = im.resize((width, height), Image.Resampling.LANCZOS)
    return alpha_bleed_rgba(out)


def make_v3_icon_circle_pil(size=52, state="normal", fill_rgb=None):
    """KIT.md Section 3.01: 48x48px circle button with 2.5px #2A1F1D outer stroke + 2px #C9A24D inner ring."""
    from PIL import Image, ImageDraw
    S = 2
    D = size * S
    im = Image.new("RGBA", (D, D), PALETTE_V3["espresso"] + (0,))
    d = ImageDraw.Draw(im)
    esp = PALETTE_V3["espresso"] + (255,)
    brass = (PALETTE_V3["brass_halo"] if state == "hover" else PALETTE_V3["brass"]) + (255,)
    base_rgb = fill_rgb or ((255, 251, 240) if state == "hover" else PALETTE_V3["cream_fill"])
    pad = 5 * S
    if state == "hover":
        d.ellipse([pad - 3 * S, pad - 3 * S, D - pad + 3 * S, D - pad + 3 * S], fill=(229, 193, 108, 95))
    else:
        d.ellipse([pad, pad + 3 * S, D - pad, D - pad + 3 * S], fill=(24, 19, 16, 120))
    d.ellipse([pad, pad, D - pad, D - pad], fill=base_rgb + (255,), outline=esp, width=max(3, int(2.5 * S)))
    inset = pad + 4 * S
    d.ellipse([inset, inset, D - inset, D - inset], outline=brass, width=2 * S)
    out = im.resize((size, size), Image.Resampling.LANCZOS)
    return alpha_bleed_rgba(out)


def make_v3_toast_pill_pil(width=680, height=52):
    """KIT.md Section 5: Crisp single-line espresso/brass notification toast pill."""
    from PIL import Image, ImageDraw
    S = 2
    W, H = width * S, height * S
    im = Image.new("RGBA", (W, H), PALETTE_V3["espresso"] + (0,))
    d = ImageDraw.Draw(im)
    esp = PALETTE_V3["espresso"] + (246,)
    brass = PALETTE_V3["brass"] + (255,)
    pad = 4 * S
    rad = (H - 2 * pad) // 2
    d.rounded_rectangle([pad, pad + 3 * S, W - pad, H - pad + 2 * S], radius=rad, fill=(18, 14, 12, 115))
    d.rounded_rectangle([pad, pad, W - pad, H - pad - 2 * S], radius=rad, fill=esp, outline=brass, width=2 * S)
    out = im.resize((width, height), Image.Resampling.LANCZOS)
    return alpha_bleed_rgba(out)


def make_v3_ticker_ribbon_pil(width=1920, height=40):
    """KIT.md Section 3.04: Full-width 38px continuous #2A1F1D ticker band with 2px #C9A24D top & bottom borders."""
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", (width, height), PALETTE_V3["espresso"] + (248,))
    d = ImageDraw.Draw(im)
    brass = PALETTE_V3["brass"] + (255,)
    d.rectangle([0, 0, width - 1, 2], fill=brass)
    d.rectangle([0, height - 3, width - 1, height - 1], fill=brass)
    return im


def make_action_banner_pil(width=820, height=76, fill_rgb=(245, 196, 56)):
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", (width, height), PALETTE_V3["espresso"] + (0,))
    d = ImageDraw.Draw(im)
    ink = (42, 31, 29, 255)
    d.rounded_rectangle([8, 10, width - 4, height - 2], radius=16, fill=(18, 16, 18, 110))
    d.rounded_rectangle([4, 4, width - 8, height - 8], radius=16, fill=fill_rgb + (248,), outline=ink, width=4)
    hi = tuple(min(255, c + 42) for c in fill_rgb) + (145,)
    d.rounded_rectangle([12, 10, width - 16, height // 2 - 2], radius=10, fill=hi)
    return alpha_bleed_rgba(im)


def load_or_make_banner_pil(who="You", search_roots=None):
    ckey = SEAT_COLOR_KEY.get(who, "gold")
    fn = UI_REDESIGN_V2_MANIFEST[f"banner_{ckey}"]
    ext = find_ui_redesign_asset(fn, search_roots=search_roots)
    if ext and is_true_png_file(ext):
        from PIL import Image
        return alpha_bleed_rgba(trim_alpha_bbox_rgba(Image.open(ext).convert("RGBA")))
    return make_action_banner_pil(fill_rgb=SEAT_BANNER_RGB[ckey])


def load_or_make_v3_runtime_pil(slot, search_roots=None):
    """Load Prism's true lossless 32-bit RGBA PNG from ui_kit_v3/ (tight-cropped + alpha-bled), else 2x Lanczos fallback."""
    fn = UI_KIT_V3_RUNTIME_MANIFEST.get(slot)
    if fn:
        ext = find_ui_kit_v3_asset(fn, search_roots=search_roots)
        if ext and is_true_png_file(ext):
            from PIL import Image
            return alpha_bleed_rgba(trim_alpha_bbox_rgba(Image.open(ext).convert("RGBA")))
    if slot == "modal_wide":
        return make_v3_modal_pil(1160, 652, title_bar_h=64, radius=18)
    if slot == "modal_compact":
        return make_v3_modal_pil(840, 630, title_bar_h=62, radius=18)
    if slot == "toast_pill":
        return make_v3_toast_pill_pil(680, 52)
    if slot == "btn_secondary_cream":
        return make_v3_pill_button_pil(240, 52, variant="secondary", state="normal")
    if slot == "btn_close_circle":
        return make_v3_icon_circle_pil(52, state="normal")
    return make_v3_modal_pil(840, 630)

def trim_alpha_bbox_rgba(pil_im, alpha_thresh=20, pad_px=4):
    """Strip low-alpha corner noise (alpha <= 16) and tight-crop painted runtime PNGs so Ursina quads fit 1:1."""
    from PIL import Image
    im = pil_im.convert("RGBA")
    r, g, b, a = im.split()
    clean_a = a.point(lambda v: 0 if v < 16 else v)
    im = Image.merge("RGBA", (r, g, b, clean_a))
    mask = a.point(lambda v: 255 if v >= alpha_thresh else 0)
    bb = mask.getbbox()
    if bb:
        x0 = max(0, bb[0] - pad_px)
        y0 = max(0, bb[1] - pad_px)
        x1 = min(im.width, bb[2] + pad_px)
        y1 = min(im.height, bb[3] + pad_px)
        im = im.crop((x0, y0, x1, y1))
    return im


def load_or_make_v2_runtime_pil(slot, search_roots=None):
    """Load Prism's ui_redesign_v2 runtime PNG (tight-cropped + alpha-bled) or procedural fallback."""
    fn = UI_REDESIGN_V2_MANIFEST.get(slot)
    if fn:
        ext = find_ui_redesign_asset(fn, search_roots=search_roots)
        if ext and is_true_png_file(ext):
            from PIL import Image
            return alpha_bleed_rgba(trim_alpha_bbox_rgba(Image.open(ext).convert("RGBA")))
    if slot == "btn_action_emerald":
        return make_v3_pill_button_pil(260, 56, variant="primary", state="normal")
    if slot == "btn_pause_circle":
        return make_v3_icon_circle_pil(52, state="normal")
    if slot.startswith("banner_"):
        ckey = slot.split("_", 1)[1]
        return make_action_banner_pil(fill_rgb=SEAT_BANNER_RGB.get(ckey, (245, 196, 56)))
    return make_v3_icon_circle_pil(52, state="normal")


def strip_debug_modal_label(label):
    """GEM-156 A3 + GEM-128: Remove [1], [B1], [Enter / Esc], [Space] hotkey brackets from button labels."""
    s = clean_button_label(str(label or ""))
    s = re.sub(r"^\s*\[[A-Za-z0-9 /+_-]+\]\s*", "", s)
    s = re.sub(r"\s*\[(?:Enter|Esc|Space|Tab|Enter\s*/\s*Esc|Enter\s*/\s*Space|Esc\s*/\s*N)\]\s*$", "", s, flags=re.I)
    return s.strip()


def deduplicate_card_copy(rules_txt="", effect_line="", flavor_txt="", card_name=""):
    """GEM-156 A6: Prevent duplicate effect/rules ('Weekend Flip: +$140.' under '4h · +$140.') and duplicate flavor."""
    def _norm(s):
        return re.sub(r"[^a-z0-9]+", "", str(s or "").lower())

    r_clean = str(rules_txt or "").strip()
    e_clean = str(effect_line or "").strip()
    f_clean = str(flavor_txt or "").strip().strip('"').strip("'")
    c_norm = _norm(card_name)

    nr, ne, nf = _norm(r_clean), _norm(e_clean), _norm(f_clean)
    if nf and nr and (nf in nr or nr in nf):
        if e_clean and ne != nf:
            r_clean = e_clean
            nr = _norm(r_clean)
        else:
            f_clean = ""
            nf = ""

    # Strip '<Card Name>: <Effect>.' when it merely repeats the stats line (owner_playtest_071/f_07.png)
    r_without_name = nr[len(c_norm):] if (c_norm and nr.startswith(c_norm)) else nr
    if r_without_name and ne and (r_without_name == ne or r_without_name in ne):
        r_clean = ""
    elif nr and ne and nr == ne:
        r_clean = ""
    return r_clean, f_clean


def build_running_ticker_stream(prices, prev_prices=None, base_prices=None, herald_entries=None, city_items=None, week=1):
    """Build both plain-text and rich-colorized continuous ticker stream segments (0 RNG)."""
    prev_prices = prev_prices or base_prices or {}
    segments_rich = []
    segments_plain = []

    if prices:
        tk_parts_r = []
        tk_parts_p = []
        for tk, val in prices.items():
            p_now = float(val)
            p_ref = float(prev_prices.get(tk, p_now))
            if p_now > p_ref + 0.01:
                arr_r = f"<tgain>▲ +${p_now - p_ref:,.0f}<tcream>"
                arr_p = f"▲ +${p_now - p_ref:,.0f}"
            elif p_now < p_ref - 0.01:
                arr_r = f"<tloss>▼ -${p_ref - p_now:,.0f}<tcream>"
                arr_p = f"▼ -${p_ref - p_now:,.0f}"
            else:
                arr_r = "•"
                arr_p = "•"
            tk_parts_r.append(f"<tgold>{tk}<tcream> ${p_now:,.0f} {arr_r}")
            tk_parts_p.append(f"{tk} ${p_now:,.0f} {arr_p}")
        segments_rich.append("CTSE  " + "   ".join(tk_parts_r))
        segments_plain.append("CTSE  " + "   ".join(tk_parts_p))

    for en in (herald_entries or [])[:2]:
        hl = str(en.get("headline") or "").strip()
        tip = str(en.get("tooltip") or "").strip()
        if hl:
            seg_p = f"HERALD: {hl}" + (f" ({tip})" if tip else "")
            seg_r = f"<tgold>HERALD:<tcream> {hl}" + (f" ({tip})" if tip else "")
            segments_plain.append(seg_p)
            segments_rich.append(seg_r)

    for item in (city_items or [])[-3:]:
        clean_it = re.sub(r"!+", ".", str(item or "").strip())
        if clean_it:
            segments_plain.append(clean_it)
            segments_rich.append(clean_it)

    if not segments_plain:
        fb = f"Week {week} across Crosstown  ·  Click ticker to open The Crosstown Herald"
        segments_plain.append(fb)
        segments_rich.append(fb)

    sep = "     ◆     "
    plain_loop = sep.join(segments_plain) + sep
    rich_loop = sep.join(segments_rich) + sep
    return plain_loop, rich_loop


def build_standings_rows(players, data, prices, deeds_by_id, stat_sheet_fn=None):
    """Build structured, seat-ordered standings table rows with weekly deltas (0 RNG)."""
    by_key = {}
    for p in (players or []):
        is_you = bool(getattr(p, "human", False)) or getattr(p, "name", "") == "You"
        key = "You" if is_you else getattr(p, "name", "Rival")
        by_key[key] = p

    ordered = [by_key[k] for k in SEAT_ORDER if k in by_key]
    for p in (players or []):
        if p not in ordered:
            ordered.append(p)

    rows = []
    for p in ordered:
        is_you = bool(getattr(p, "human", False)) or getattr(p, "name", "") == "You"
        seat_full = "You" if is_you else getattr(p, "name", "Rival")
        seat_disp = "You" if is_you else seat_full.split()[0]
        m = p.meters(data, prices, deeds_by_id) if (data and prices and deeds_by_id) else {
            "bankroll": 0, "clout": 0, "credentials": 0, "joy": 20, "net_worth": float(getattr(p, "cash", 0.0)),
        }
        deltas = {}
        if callable(stat_sheet_fn):
            try:
                ss = stat_sheet_fn(seat_full) or {}
                deltas = dict(ss.get("week_deltas") or {})
            except Exception:
                deltas = {}
        cash_v = float(getattr(p, "cash", 0.0) or 0.0)
        cash_s = f"-${abs(cash_v):,.0f}" if cash_v < 0 else f"${cash_v:,.0f}"
        rows.append({
            "seat_key": seat_full,
            "seat": seat_disp,
            "is_you": is_you,
            "stripe_rgb": SEAT_STRIPE_RGB.get(seat_full, (201, 162, 77)),
            "tier": int(getattr(p, "tier", 1) or 1),
            "bankroll": int(m.get("bankroll", 0)),
            "clout": int(m.get("clout", 0)),
            "credentials": int(m.get("credentials", 0)),
            "joy": int(m.get("joy", 0)),
            "cash": cash_v,
            "cash_str": cash_s,
            "deltas": {
                "tier": int(deltas.get("tier", 0) or 0),
                "bankroll": int(deltas.get("bankroll", 0) or 0),
                "clout": int(deltas.get("clout", 0) or 0),
                "credentials": int(deltas.get("credentials", 0) or 0),
                "joy": int(deltas.get("joy", 0) or 0),
                "cash": int(round(float(deltas.get("cash", 0.0) or 0.0))),
            },
        })
    return rows


class ToastQueueState:
    """Single-lane FIFO toast manager enforcing max 2 concurrent toasts (P0_GEM-150 Section 3)."""

    def __init__(self, max_visible=2, fade_dur=0.55):
        self.max_visible = int(max_visible)
        self.fade_dur = float(fade_dur)
        self.active = []  # list of {"text": str, "until": float}

    def push(self, msg, now=None, hold_sec=2.9):
        clean = re.sub(r"!+", ".", str(msg or "").strip())
        if not clean:
            return
        t_now = float(time.time() if now is None else now)
        # Coalesce identical consecutive toast text
        for it in self.active:
            if it["text"] == clean:
                it["until"] = t_now + float(hold_sec)
                return
        if len(self.active) >= self.max_visible:
            self.active.pop(0)
        self.active.append({"text": clean[:86], "until": t_now + float(hold_sec)})

    def step(self, now=None):
        t_now = float(time.time() if now is None else now)
        kept = []
        out = []
        for it in self.active:
            rem = it["until"] - t_now
            if rem <= -self.fade_dur:
                continue
            alpha = 1.0 if rem >= 0.0 else max(0.0, 1.0 + rem / self.fade_dur)
            kept.append(it)
            out.append((it["text"], alpha))
        self.active = kept
        return out


class CleanHudOverlay:
    """Optional Ursina HUD helper wrapping FloatingPopupManager & 40h clock dial."""

    def __init__(self, ui_parent, ui_right=0.75, search_roots=None):
        self.ui_parent = ui_parent
        self.ui_right = float(ui_right)
        self.search_roots = list(search_roots or [])
        self.popups = FloatingPopupManager() if FloatingPopupManager is not None else None
        self.popup_texts = []
        self.mounted = False

    def mount_ursina(self):
        self.mounted = True

    def spawn_deltas(self, cash=0, joy=0, clout=0, cred=0, x=0.0, y=0.12):
        if self.popups is not None:
            self.popups.spawn_deltas(cash=cash, joy=joy, clout=clout, cred=cred, x=x, y=y)

    def update_clock_dial(self, hours_used, base_hours=40, overtime_max=8):
        return (hours_used, base_hours, overtime_max)

    def step_popups(self, dt):
        if self.popups is not None:
            return self.popups.step(dt)
        return []

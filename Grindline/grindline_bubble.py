"""GRINDLINE 0.7.7 bubble buttons (Michael, Dec 19: "modern, bubble buttons, raised, in pastel colors").

One shared look for every interface button: a rounded pill in a pastel colour with a soft shine on top, a darker
lip underneath and a drop shadow, so it reads as raised; it brightens under the mouse and sinks a little when
pressed. Drawn in code with PIL, so it needs no art; Prism's GEM-206 sprites can replace it later by dropping
art/ui_077/bubble_<kind>.png in place (a 9-slice is not needed: the pill is redrawn per width).

Installed by grindline_ui076.install() (the last interface layer). It restyles the buttons that use the old UI-kit
button pictures (play, end week, cream, panel, the wide window buttons) and every such button made later; card
faces, the hand tray, plain colour tiles and full-screen click shades keep their own look.
"""
import os

from ursina import Button, Texture, color

HERE = os.path.dirname(os.path.abspath(__file__))
_G = {}
_ST = {"cache": {}, "known": {}, "styled": [], "checks": {"styled": 0}, "patched": False}

# pastel fills (top, bottom), outline, and the ink that reads on them
KINDS = {
    "normal":   {"top": (255, 244, 214), "bot": (252, 226, 176), "edge": (214, 170, 110)},   # butter cream
    "primary":  {"top": (200, 244, 226), "bot": (150, 222, 196), "edge": (64, 160, 132)},    # mint
    "end":      {"top": (255, 222, 204), "bot": (250, 186, 160), "edge": (214, 120, 96)},    # peach
    "accent":   {"top": (232, 222, 255), "bot": (204, 188, 250), "edge": (140, 112, 210)},   # lilac
    "disabled": {"top": (236, 236, 242), "bot": (222, 222, 230), "edge": (176, 176, 190)},   # soft grey, flat
}
BUTTON_SLOTS = {
    "play_normal": "primary", "play_hover": "primary",
    "end_normal": "end", "end_hover": "end", "end_pressed": "end", "end_disabled": "disabled",
    "v3_btn_cream": "normal", "v3_btn_secondary_cream": "normal", "v3_btn_primary": "primary",
    "panel_small": "normal",
}
# 0.7.13: Prism's carved-wood pills (art/ui_chrome_v4) win when they are on this PC, then art/ui_077, then the drawn pill
CHROME_V4 = {"normal": "btn_secondary_cream.png", "primary": "btn_primary_green.png", "end": "btn_accent_coral.png",
             "accent": "btn_accent_lilac.png", "disabled": "btn_disabled_grey.png"}
WIDE_KIND = {"normal": "normal", "primary": "primary", "disabled": "disabled"}


def _pil_bubble(kind, aspect):
    from PIL import Image, ImageDraw, ImageFilter
    k = KINDS[kind]
    H = 96
    W = max(H, int(round(H * max(1.0, min(14.0, aspect)))))
    S = 2                                           # draw at 2x, scale down for smooth edges
    im = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    pad, lip, shadow = 6 * S, 7 * S, 6 * S
    x0, y0, x1, y1 = pad, pad, W * S - pad, H * S - pad - shadow
    r = (y1 - y0) // 2
    flat = kind == "disabled"
    if not flat:                                    # soft drop shadow
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle([x0 + 2 * S, y0 + shadow, x1 - 2 * S, y1 + shadow], radius=r,
                                             fill=(60, 40, 30, 70))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(4 * S)))
    d = ImageDraw.Draw(im)
    # darker lip under the face: the raised edge
    lipc = tuple(max(0, int(c * 0.82)) for c in k["bot"]) + (255,)
    d.rounded_rectangle([x0, y0 + (0 if flat else lip // 2), x1, y1], radius=r, fill=lipc)
    # the face: vertical gradient top -> bottom
    face = Image.new("RGBA", im.size, (0, 0, 0, 0))
    fh = y1 - y0 - (0 if flat else lip // 2)
    grad = Image.new("RGBA", (1, fh))
    for yy in range(fh):
        t = yy / max(1, fh - 1)
        grad.putpixel((0, yy), tuple(int(k["top"][i] * (1 - t) + k["bot"][i] * t) for i in range(3)) + (255,))
    grad = grad.resize((x1 - x0, fh))
    mask = Image.new("L", (x1 - x0, fh), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, x1 - x0 - 1, fh - 1], radius=r, fill=255)
    face.paste(grad, (x0, y0), mask)
    im.alpha_composite(face)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([x0, y0, x1, y0 + fh], radius=r, outline=k["edge"] + (255,), width=2 * S)
    if not flat:                                    # glossy shine on the top half
        shine = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(shine).rounded_rectangle([x0 + r // 2, y0 + 3 * S, x1 - r // 2, y0 + fh * 0.42],
                                                radius=max(2, r // 2), fill=(255, 255, 255, 120))
        im.alpha_composite(shine.filter(ImageFilter.GaussianBlur(1.5 * S)))
    return im.resize((W, H), Image.LANCZOS)


def _sprite_bubble(path, aspect, h=128):
    """0.7.9: Prism's pill sprite is one wide 8:1 pill. Buttons come in every width, so keep the two rounded ends
    (one height wide each) and stretch only the straight middle, so short buttons don't get squashed ends."""
    from PIL import Image
    src = Image.open(path).convert("RGBA")
    bbox = src.split()[3].point(lambda v: 255 if v > 128 else 0).getbbox() or (0, 0, src.width, src.height)   # stray faint pixels off-centre the pill
    src = src.crop(bbox)
    sh = src.height
    src = src.resize((max(2, int(src.width * h / sh)), h), Image.LANCZOS)
    W = max(h, int(round(h * aspect)))
    cap = max(1, min(h, src.width // 2 - 1, W // 2 - 1))
    out = Image.new("RGBA", (W, h), (0, 0, 0, 0))
    out.paste(src.crop((0, 0, cap, h)), (0, 0))
    mid = src.crop((cap, 0, src.width - cap, h)).resize((W - 2 * cap, h), Image.LANCZOS)
    out.paste(mid, (cap, 0))
    out.paste(src.crop((src.width - cap, 0, src.width, h)), (W - cap, 0))
    return out


def bubble_tex(kind, aspect):
    kind = kind if kind in KINDS else "normal"
    key = (kind, round(max(1.0, min(14.0, aspect)) * 2) / 2.0)
    if key not in _ST["cache"]:
        art = os.path.join(HERE, "art", "ui_chrome_v4", CHROME_V4[kind])
        if not os.path.isfile(art):
            art = os.path.join(HERE, "art", "ui_077", f"bubble_{kind}.png")
        try:
            if os.path.isfile(art):                 # Prism's sprite (GEM-206), stretched by its middle only
                pil = _sprite_bubble(art, key[1])
            else:
                pil = _pil_bubble(kind, key[1])
            tx = Texture(pil)
            try:
                tx.filtering = "mipmap"
            except Exception:
                pass
        except Exception:
            tx = None
        _ST["cache"][key] = tx
    return _ST["cache"][key]


def _known():
    """Old button pictures -> bubble kind (rebuilt each time, the UI layers swap textures as they install)."""
    out = {}
    kit = _G.get("UI_KIT_TEX") or {}
    for slot, kind in BUTTON_SLOTS.items():
        tx = kit.get(slot)
        if tx is not None:
            out[id(tx)] = kind
    for wk, tx in (_G.get("WIDE_BTN_TEX_CACHE") or {}).items():
        if tx is not None:
            out[id(tx)] = WIDE_KIND.get(wk, "normal")
    for (kind, _a), tx in _ST["cache"].items():
        if tx is not None:
            out[id(tx)] = "_bubble"
    return out


def style(btn, kind=None):
    """Give one button the bubble look. kind: normal / primary / end / accent / disabled, or None to read it from the
    button's old picture. Returns True when the button was restyled."""
    try:
        tex = getattr(btn, "texture", None)
        kn = _ST["known"]
        if kind is None:
            if tex is None or id(tex) not in kn:
                return False
            kind = kn[id(tex)]
            if kind == "_bubble":
                return False
        sx, sy = float(btn.scale_x), float(btn.scale_y)
        if sy <= 0 or sx > 1.6 or sy > 0.2:
            return False                            # click shades and big panels keep their look
        if kind == "normal" and sy > 0.062 and sx / sy < 5.5:
            return False                            # the roster rows are little panels with three lines of text
        bt = bubble_tex(kind, sx / sy)
        if bt is None:
            return False
        btn.texture = bt
        btn.color = color.white if kind != "disabled" else color.rgb32(246, 246, 250)
        btn.highlight_color = color.rgb32(255, 255, 255)
        btn.pressed_color = color.rgb32(222, 222, 222)
        try:
            btn.pressed_scale = 0.95
        except Exception:
            pass
        if kind != "disabled":                      # a resting tint so the hover brightens it
            btn.color = color.rgb32(244, 244, 244)
        _ST["checks"]["styled"] += 1
        if btn not in _ST["styled"]:
            _ST["styled"].append(btn)
        return True
    except Exception as exc:
        _ST["checks"]["error"] = str(exc)
        return False


def restyle_all():
    _ST["known"] = _known()
    roots = []
    try:
        import ursina
        roots = list(getattr(ursina, "ALL", None) or getattr(ursina.scene, "entities", []) or [])
    except Exception:
        roots = []
    n = 0
    for e in roots:
        if isinstance(e, Button) and style(e):
            n += 1
    return n


def _patch_button():
    if _ST["patched"]:
        return
    orig = Button.__init__

    def __init__(self, *a, **k):
        orig(self, *a, **k)
        try:
            if not _ST["known"]:
                _ST["known"] = _known()
            style(self)
        except Exception:
            pass
    Button.__init__ = __init__
    _ST["patched"] = True


def refresh(btn):
    """For code that swaps a button's picture back (End Week turning grey, for one): restyle it again."""
    _ST["known"] = _known()
    return style(btn)


def step():
    """Called every few frames by the 0.7.6 driver: a button whose code put an old picture back gets the bubble again,
    and destroyed buttons drop off the list."""
    live = []
    kn = None
    for b in _ST["styled"]:
        try:
            if b.is_empty() if callable(getattr(b, "is_empty", None)) else False:
                continue
        except Exception:
            continue
        live.append(b)
        tex = getattr(b, "texture", None)
        if tex is not None:
            if kn is None:
                kn = _ST["known"] = _known()
            if kn.get(id(tex)) not in (None, "_bubble"):
                style(b)
    _ST["styled"] = live


def install(g):
    global _G
    _G = g
    _ST["known"] = _known()
    _patch_button()
    n = restyle_all()
    _ST["checks"]["at_install"] = n
    g["BUBBLE_STATE"] = _ST
    return n

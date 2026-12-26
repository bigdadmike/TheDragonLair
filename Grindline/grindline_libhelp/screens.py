"""GRINDLINE Card Library and Help screens (Ursina).

Michael (Dec 20): "a Searchable Card library that they can see all cards front back and description, what deck,
item, upgrade, event, etc...etc...we need a help system also with a searchable index".

Self-contained: nothing in the game files changes until the build calls install(globals()) once, after the other
interface layers (see WIRING.md). Both screens read the game's own data through catalog.py and helpdex.py.

    import grindline_libhelp.screens as LIBHELP
    LIBHELP.install(globals())
    LIBHELP.open_library()                       # or open_library(query="bike", kind="Item", select="counter:cnt_umbrella")
    LIBHELP.open_help("property")                # a topic id, or open_help(query="rent")

Keys while open: type to search, Backspace, Up/Down, Page Up/Page Down, Enter, Tab (next tab), Esc (close).
Closed: C or F2 opens the Library, F1 or ? opens Help (the game's own F1/? and Help icon call open_help too).
"""
import os
import textwrap
import time as _time

from ursina import Button, Entity, Text, Texture, camera, color

from . import catalog as _cat
from . import helpdex as _hx

VERSION = "1.0 (for GRINDLINE 0.7.10)"
_G = {}
_ST = {"lib": None, "help": None, "open": [], "opened_at": 0.0, "tex": {}, "checks": {}, "prev_text_active": None}
CHAR_W = 0.0150            # one glyph per unit of Text scale (generous, so a line never runs past its column)
LINE_H = 0.031             # one text line per unit of Text scale
Z = -0.30                  # in front of every other window (modals sit at -0.09 to -0.12)
PANEL_W, PANEL_H = 1.70, 0.94
LIB_TABS = [("All", None), ("Cards", "Card"), ("Items", "Item"), ("Upgrades", "Upgrade"), ("Events", "Event"),
            ("Headlines", "Headline"), ("Travellers", "Traveller"), ("Places", "Place"), ("Market", "Market"),
            ("Life", "Life"), ("Setup", "Setup")]
ROWS = 15
GROUP_ROWS = 13
FACT_SC = 0.58             # 0.7.16: the facts beside the pictures (was 0.50)
HELP_ROWS = 17


# ------------------------------------------------------------------------------------------------------ helpers
def _g(name, default=None):
    v = _G.get(name)
    return default if v is None else v


def _here():
    return _g("HERE") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _rgb(r, g, b, a=255):
    return color.rgba32(r, g, b, a) if hasattr(color, "rgba32") else color.rgba(r / 255, g / 255, b / 255, a / 255)


INK = (54, 40, 36)
MUTED = (122, 104, 96)
CREAM = (254, 250, 242)
ESPRESSO = (52, 38, 34)
LILAC = (232, 222, 255)
MINT = (210, 244, 230)
PEACH = (255, 228, 214)
ZEBRA = (247, 240, 228)


def _ink():
    return _g("INK_DARK") or _rgb(*INK)


def _muted():
    return _g("MUTED_INK") or _rgb(*MUTED)


def _wrap(text, width_units, scale, max_lines=99):
    cpl = max(8, int(width_units / (CHAR_W * scale)))
    out = []
    for para in str(text or "").split("\n"):
        out.extend(textwrap.wrap(para, width=cpl) or [""])
    if len(out) > max_lines:
        out = out[:max_lines]
        out[-1] = out[-1][: max(0, cpl - 1)].rstrip(" ,.;") + "…"
    return out


def _bubble_tex(kind, aspect):
    try:
        import grindline_bubble as gb
        return gb.bubble_tex(kind, aspect)
    except Exception:
        return None


def _box(parent, w, h, x, y, z=0.0, col=(255, 255, 255, 255), tex=None, collider=False):
    e = Entity(parent=parent, model="quad", texture=tex, color=_rgb(*col), scale=(w, h), position=(x, y, z))
    if collider:
        e.collider = "box"
    return e


def _txt(parent, s, x, y, scale=0.7, col=None, origin=(-0.5, 0.5), z=-0.01):
    return Text(str(s or ""), parent=parent, position=(x, y, z), origin=origin, scale=scale,
                color=col if col is not None else _ink())


class _Bubble:
    """A pastel bubble button: a quad with grindline_bubble's pill texture and a label beside it (a sibling, so it
    keeps its own scale in real Ursina and shows in the headless renders)."""

    def __init__(self, parent, label, w, h, x, y, kind="normal", on_click=None, scale=0.62, z=-0.02):
        self.parent, self.w, self.h, self.kind = parent, w, h, kind
        self.btn = Button(text="", parent=parent, model="quad", texture=_bubble_tex(kind, w / max(h, 0.001)),
                          color=color.white, scale=(w, h), position=(x, y, z))
        try:
            self.btn.highlight_color = _rgb(255, 252, 236)
            self.btn.pressed_color = _rgb(236, 230, 214)
        except Exception:
            pass
        if on_click is not None:                # ursina 8.3 raises TypeError on None
            self.btn.on_click = on_click
        self.label = Text(str(label), parent=parent, position=(x, y + 0.004, z - 0.005), origin=(0, 0), scale=scale,
                          color=_ink())
        self.base_scale = scale
        self.fit()

    def fit(self):
        s = str(self.label.text)
        n = max(1, len(s))
        room = (self.w - 0.03) / (CHAR_W * n)
        if room < 0.40:                            # still too long at the smallest size: shorten it
            keep = max(4, int((self.w - 0.03) / (CHAR_W * 0.40)) - 1)
            self.label.text = s[:keep].rstrip(" ,:;&") + "…"
            room = 0.40
        self.label.scale = min(self.base_scale, room)

    def set(self, label=None, kind=None, on_click=None, enabled=None):
        if label is not None:
            self.label.text = str(label)
            self.fit()
        if kind is not None and kind != self.kind:
            self.kind = kind
            self.btn.texture = _bubble_tex(kind, self.w / max(self.h, 0.001))
        if on_click is not None:
            self.btn.on_click = on_click
        if enabled is not None:
            self.btn.enabled = enabled
            self.label.enabled = enabled

    def move(self, x, y):
        self.btn.position = (x, y, self.btn.z)
        self.label.position = (x, y + 0.004, self.label.z)


def _palette(paint):
    pal = (_g("CARD_TYPE_PALETTE") or {}).get(paint) or {}
    return pal.get("frame") or (230, 220, 240)


def _pil_to_tex(im):
    try:
        return Texture(im)
    except Exception:
        return None


def _standin_front(e, ribbon=True):
    """The art side when Prism hasn't painted this one yet: a soft card in its type colours with its name and a
    'still to paint' ribbon, so it never looks like the normal side."""
    from PIL import Image, ImageDraw
    pal = (_g("CARD_TYPE_PALETTE") or {}).get(e.get("paint")) or {"frame": (230, 220, 240), "band": (140, 112, 210),
                                                                  "chip": (243, 236, 255), "tag": e.get("kind", "").upper()}
    W, H = 480, 670
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    ink = INK + (255,)
    d.rounded_rectangle([4, 4, W - 5, H - 5], radius=36, fill=(255, 255, 255, 255), outline=ink, width=6)
    d.rounded_rectangle([14, 14, W - 15, H - 15], radius=28, fill=tuple(pal["frame"]) + (255,), outline=ink, width=4)
    d.rounded_rectangle([30, 30, W - 31, H - 31], radius=22, fill=tuple(pal["chip"]) + (255,))
    for i in range(7):                                            # soft polka dots
        for j in range(9):
            cx, cy = 60 + i * 62 + (31 if j % 2 else 0), 60 + j * 66
            if 40 < cx < W - 40 and 40 < cy < H - 40:
                d.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], fill=tuple(pal["frame"]) + (150,))
    d.ellipse([140, 170, 340, 370], fill=(255, 255, 255, 235), outline=ink, width=5)
    face = _g("_draw_kawaii_face")
    try:
        if callable(face):
            face(d, 240, 270, "curious", (249, 138, 148))
        else:
            raise ValueError
    except Exception:
        d.ellipse([198, 250, 214, 266], fill=ink)
        d.ellipse([266, 250, 282, 266], fill=ink)
        d.arc([222, 270, 258, 300], 20, 160, fill=ink, width=4)
    try:
        font = _g("_load_ui_font")
        f_t = font(26, bold=True) if callable(font) else None
        f_s = font(19, bold=True) if callable(font) else None
    except Exception:
        f_t = f_s = None
    name = str(e.get("name", ""))
    lines = textwrap.wrap(name, width=20)[:2]
    for i, ln in enumerate(lines):
        try:
            tb = d.textbbox((0, 0), ln, font=f_t)
            d.text((W // 2 - (tb[2] - tb[0]) // 2, 70 + i * 32), ln, fill=ink, font=f_t)
        except Exception:
            d.text((60, 70 + i * 32), ln, fill=ink)
    if not ribbon:
        return im
    d.rounded_rectangle([60, 430, W - 61, 482], radius=16, fill=tuple(pal["band"]) + (255,), outline=ink, width=3)
    rib = "ART STILL TO PAINT"
    try:
        tb = d.textbbox((0, 0), rib, font=f_s)
        d.text((W // 2 - (tb[2] - tb[0]) // 2, 444), rib, fill=(255, 255, 255, 255), font=f_s)
        sub = str(e.get("deck", ""))[:34]
        tb = d.textbbox((0, 0), sub, font=f_s)
        d.text((W // 2 - (tb[2] - tb[0]) // 2, 520), sub, fill=MUTED + (255,), font=f_s)
    except Exception:
        d.text((150, 444), rib, fill=(255, 255, 255, 255))
    return im


def _info_back(e):
    """Normal side for things that never sit in your hand (squares, policies, headlines, travellers...): the same
    card shape with the full words, and no hours medallion, since they cost no hours."""
    from PIL import Image, ImageDraw
    pal = (_g("CARD_TYPE_PALETTE") or {}).get(e.get("paint")) or {"frame": (230, 220, 240), "band": (140, 112, 210),
                                                                  "chip": (243, 236, 255)}
    W, H = 480, 670
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    ink = INK + (255,)
    d.rounded_rectangle([4, 4, W - 5, H - 5], radius=36, fill=(255, 255, 255, 255), outline=ink, width=6)
    d.rounded_rectangle([14, 14, W - 15, H - 15], radius=28, fill=tuple(pal["frame"]) + (255,), outline=ink, width=4)
    d.rounded_rectangle([26, 26, W - 27, H - 27], radius=22, fill=CREAM + (255,), outline=tuple(pal["band"]) + (220,), width=3)
    font = _g("_load_ui_font")

    def F(sz, bold=True, italic=False):
        try:
            return font(sz, bold=bold, italic=italic) if callable(font) else None
        except Exception:
            return None
    d.rounded_rectangle([40, 38, W - 41, 112], radius=18, fill=tuple(pal["chip"]) + (255,), outline=ink, width=4)
    for i, ln in enumerate(textwrap.wrap(str(e.get("name", "")), width=24)[:2]):
        d.text((58, 48 + i * 28), ln, fill=ink, font=F(23))
    d.rounded_rectangle([40, 122, W - 41, 160], radius=12, fill=tuple(pal["band"]) + (255,), outline=ink, width=3)
    rib = f"{e.get('kind', '').upper()}  ·  {str(e.get('deck_group', '')).upper()}"[:34]
    d.text((58, 130), rib, fill=(255, 255, 255, 255), font=F(18))
    d.rounded_rectangle([40, 172, W - 41, 600], radius=16, fill=(255, 253, 248, 255), outline=ink, width=3)
    y = 186
    for ln in textwrap.wrap(str(e.get("effect", "")), width=31)[:14]:
        d.text((56, y), ln, fill=ink, font=F(19))
        y += 25
    if e.get("flavor") and y < 520:
        d.line([(56, y + 6), (W - 56, y + 6)], fill=(214, 204, 186, 255), width=2)
        y += 16
        for ln in textwrap.wrap(f"\u201c{e['flavor']}\u201d", width=37)[: max(1, (590 - y) // 23)]:
            d.text((56, y), ln, fill=(92, 74, 68, 255), font=F(17, bold=False, italic=True))
            y += 23
    if e.get("cost"):
        d.rounded_rectangle([40, 610, W - 41, 650], radius=14, fill=tuple(pal["chip"]) + (255,), outline=ink, width=3)
        d.text((58, 618), str(e["cost"])[:36], fill=ink, font=F(19))
    return im


def _art_file(e):
    from PIL import Image
    try:
        import grindline_libhelp0713 as _lh0713
        for _cand_id in ([e.get('id')] + list(e.get('art_ids') or [])):
            _hit_p, _is_b = _lh0713.resolve_library_art(_cand_id, _here())
            if _hit_p and os.path.isfile(_hit_p):
                return Image.open(_hit_p).convert('RGBA')
    except Exception:
        pass
    for rel in e.get("art_files") or []:
        for base in (_here(),):
            p = os.path.join(base, rel)
            if os.path.exists(p):
                try:
                    return Image.open(p).convert("RGBA")
                except Exception:
                    pass
    return None


def front_tex(e):
    """(texture, is_art): Prism's art when the game has it, a picture file for places and people, else a stand-in."""
    key = ("front", e["uid"])
    if key in _ST["tex"]:
        return _ST["tex"][key]
    full = _g("KAWAII_FULL_CARD_TEX") or {}
    out = None
    for aid in e.get("art_ids") or []:
        tx = full.get(str(aid).lower())
        if tx is not None:
            out = (tx, True)
            break
    if out is None:
        im = _art_file(e)
        if im is not None:
            from PIL import Image
            card = Image.new("RGBA", (480, 670), (255, 255, 255, 0))
            frame = _standin_front(e, ribbon=False)
            card.alpha_composite(frame)
            pic = im.copy()
            pic.thumbnail((400, 360))
            card.alpha_composite(pic, ((480 - pic.width) // 2, 120 + (300 - pic.height) // 2))
            out = (_pil_to_tex(card), True)
    if out is None:
        out = (_pil_to_tex(_standin_front(e)), False)
    _ST["tex"][key] = out
    return out


def back_tex(e):
    """The normal side: the game's own card painter with the full effect and flavour (the same face as the rack's
    hover), so the Library shows exactly what players see in play."""
    key = ("back", e["uid"])
    if key in _ST["tex"]:
        return _ST["tex"][key]
    painter = _g("paint_procedural_kawaii_card_pil")
    tx = None
    if e.get("kind") not in ("Card",) and not (e.get("kind") == "Item" and e.get("hours")):
        tx = _pil_to_tex(_info_back(e))
        _ST["tex"][key] = tx
        return tx
    if callable(painter):
        try:
            hours = e.get("hours")
            try:
                ch = int(hours) if hours not in (None, "") else 0
            except (TypeError, ValueError):
                ch = 0
            card = {"id": e.get("id"), "name": e.get("name"), "type": e.get("paint") or "perk",
                    "rarity": (e.get("rarity") or e.get("kind") or "").lower()}
            act = e.get("paint") if e.get("paint") in ("promise", "milestone", "item", "clutter") else "shift"
            im = painter(card, act=act, ch=ch, eff_str="", rules_txt=e.get("effect") or "", cc=0,
                         flavor_txt=e.get("flavor") or "")
            tx = _pil_to_tex(im)
        except Exception as exc:
            _ST["checks"]["back_error"] = str(exc)
            tx = None
    if tx is None:
        tx = _pil_to_tex(_standin_front(dict(e, name=e.get("name"), deck=e.get("effect", "")[:30])))
    _ST["tex"][key] = tx
    return tx


def _text_guard(on):
    """While a screen is open, tell the other interface layers someone is typing, so B, P, T and friends don't fire."""
    LS = _g("LATEST_STATE")
    if not isinstance(LS, dict):
        return
    if on:
        if _ST["prev_text_active"] is None:
            _ST["prev_text_active"] = bool(LS.get("heart_text_active"))
        LS["heart_text_active"] = True
    else:
        LS["heart_text_active"] = bool(_ST["prev_text_active"])
        _ST["prev_text_active"] = None


def _sfx(name="ui_click"):
    try:
        _G["play_sfx"](name)
    except Exception:
        pass


# ------------------------------------------------------------------------------------------------------ frame
class _Frame:
    """The shared window: dark scrim that catches clicks, a cream panel, an espresso title bar, a search field."""

    def __init__(self, title, hint):
        self.root = Entity(parent=camera.ui, position=(0, 0, Z), enabled=False)
        r = self.root
        self.scrim = _box(r, 4.0, 2.4, 0, 0, 0.05, (20, 16, 24, 200), collider=True)
        kit = _g("UI_KIT_TEX") or {}
        _box(r, PANEL_W - 0.05, PANEL_H - 0.05, 0, 0, 0.045, CREAM + (255,))     # opaque: nothing shows through
        self.panel = _box(r, PANEL_W, PANEL_H, 0, 0, 0.04, CREAM + (255,), tex=None if _g("UI_CHROME_V4") else kit.get("panel_large"))
        if _g("UI_CHROME_V4") or kit.get("panel_large") is None:   # the 0.7.13 crest frame sits on top of the search row
            self.panel.color = _rgb(*CREAM)
        _box(r, PANEL_W - 0.06, 0.066, 0, PANEL_H / 2 - 0.05, 0.03, ESPRESSO + (255,))
        self.title = _txt(r, title, -PANEL_W / 2 + 0.06, PANEL_H / 2 - 0.05, 0.92,
                          _g("CREAM_HI") or _rgb(*CREAM), origin=(-0.5, 0))
        self.count = _txt(r, "", PANEL_W / 2 - 0.20, PANEL_H / 2 - 0.05, 0.62, _g("BRASS_HI") or _rgb(250, 214, 140),
                          origin=(0.5, 0))
        self.close = _Bubble(r, "Close  Esc", 0.15, 0.052, PANEL_W / 2 - 0.10, PANEL_H / 2 - 0.05, "end",
                             on_click=None, scale=0.55)
        # search field
        sy = PANEL_H / 2 - 0.125
        _box(r, 0.72, 0.058, -PANEL_W / 2 + 0.40, sy, 0.03, (214, 196, 170, 255))
        _box(r, 0.712, 0.050, -PANEL_W / 2 + 0.40, sy, 0.025, (255, 255, 255, 255))
        self.search_txt = _txt(r, "", -PANEL_W / 2 + 0.06, sy, 0.70, _ink(), origin=(-0.5, 0))
        self.hint = _txt(r, hint, PANEL_W / 2 - 0.05, sy - 0.026, 0.58, _muted(), origin=(0.5, 0))
        self.query = ""
        self.placeholder = "Type to search"

    def show_query(self, caret=True):
        q = self.query
        self.search_txt.text = (q + ("|" if caret else "")) if q else ("|  " if caret else "   ") + self.placeholder
        self.search_txt.color = _ink() if q else _muted()


# ------------------------------------------------------------------------------------------------------ library
class Library:
    def __init__(self):
        self.cat = _cat.catalog(_here(), fresh=True)
        self.f = _Frame("Card Library", "Type to search · arrows to pick · click a card to flip")
        self.f.placeholder = "Search every card, item, square and headline"
        r = self.f.root
        self.kind = None
        self.group = None
        self.results = []
        self.sel = 0
        self.top = 0
        self.gtop = 0
        self.zoom = None
        # kind tabs
        self.tabs = []
        n = len(LIB_TABS)
        tw = (PANEL_W - 0.08 - 0.008 * (n - 1)) / n
        ty = PANEL_H / 2 - 0.195
        for i, (lbl, k) in enumerate(LIB_TABS):
            x = -PANEL_W / 2 + 0.04 + tw / 2 + i * (tw + 0.008)
            self.tabs.append((_Bubble(r, lbl, tw, 0.05, x, ty, "normal", on_click=self._tab_fn(k), scale=0.56), k))
        # left: deck groups
        gx, self.gy0 = -PANEL_W / 2 + 0.155, PANEL_H / 2 - 0.262
        _txt(r, "Decks and groups", -PANEL_W / 2 + 0.05, self.gy0 + 0.030, 0.58, _muted(), origin=(-0.5, 0))
        self.gbtns = []
        for i in range(GROUP_ROWS):
            b = _Bubble(r, "", 0.23, 0.044, gx, self.gy0 - 0.012 - i * 0.049, "normal", on_click=self._group_fn(i),
                        scale=0.56)
            self.gbtns.append(b)
        # middle: results list
        lx, self.ly0 = -PANEL_W / 2 + 0.30, PANEL_H / 2 - 0.262
        self.list_x = lx
        self.list_w = 0.50
        self.res_head = _txt(r, "", lx, self.ly0 + 0.030, 0.58, _muted(), origin=(-0.5, 0))
        self.rows = []
        for i in range(ROWS):
            y = self.ly0 - 0.012 - i * 0.0435
            bg = Button(text="", parent=r, model="quad", color=_rgb(*(ZEBRA if i % 2 else CREAM)),
                        scale=(self.list_w, 0.041), position=(lx + self.list_w / 2, y, -0.01))
            bg.on_click = self._row_fn(i)
            dot = _box(r, 0.014, 0.024, lx + 0.014, y, -0.015, (200, 200, 200, 255))
            name = _txt(r, "", lx + 0.030, y + 0.0095, 0.60, _ink(), origin=(-0.5, 0), z=-0.02)      # in front of the row
            sub = _txt(r, "", lx + 0.030, y - 0.0105, 0.52, _muted(), origin=(-0.5, 0), z=-0.02)
            self.rows.append({"bg": bg, "dot": dot, "name": name, "sub": sub})
        self.more = _txt(r, "", lx + self.list_w / 2, self.ly0 - 0.012 - ROWS * 0.0435 + 0.012, 0.54, _muted(), origin=(0, 0))
        # right: detail
        dx0 = lx + self.list_w + 0.03
        self.dx0 = dx0
        self.dw = PANEL_W / 2 - 0.04 - dx0
        cw, chh = 0.25, 0.349           # 0.7.16: the two card pictures are 22% larger (were 0.205 x 0.286)
        cy = PANEL_H / 2 - 0.262 - chh / 2 + 0.01
        self.card_front = Button(text="", parent=r, model="quad", color=color.white, scale=(cw, chh),
                                 position=(dx0 + cw / 2, cy, -0.02))
        self.card_back = Button(text="", parent=r, model="quad", color=color.white, scale=(cw, chh),
                                position=(dx0 + cw * 1.5 + 0.02, cy, -0.02))
        self.card_front.on_click = self._zoom_fn("front")
        self.card_back.on_click = self._zoom_fn("back")
        self.cap_front = _txt(r, "Front", dx0 + cw / 2, cy - chh / 2 - 0.016, 0.54, _muted(), origin=(0, 0))
        self.cap_back = _txt(r, "Back: the normal card", dx0 + cw * 1.5 + 0.02, cy - chh / 2 - 0.016, 0.54, _muted(), origin=(0, 0))
        tx = dx0 + cw * 2 + 0.045
        self.side_x = tx
        self.side_w = PANEL_W / 2 - 0.04 - tx
        self.d_name = _txt(r, "", tx, PANEL_H / 2 - 0.255, 0.74, _ink())
        self.d_facts = _txt(r, "", tx, PANEL_H / 2 - 0.33, FACT_SC, _ink())
        self.badge = _box(r, 0.17, 0.034, tx + 0.085, PANEL_H / 2 - 0.565, -0.01, (255, 214, 170, 255))
        self.badge_t = _txt(r, "", tx + 0.085, PANEL_H / 2 - 0.563, 0.52, _ink(), origin=(0, 0), z=-0.02)
        by = cy - chh / 2 - 0.045
        self.body_y = by
        self.d_body = _txt(r, "", dx0, by, 0.64, _ink())
        self.body_w = PANEL_W / 2 - 0.05 - dx0
        self.help_link = _Bubble(r, "", 0.50, 0.046, dx0 + 0.25, -PANEL_H / 2 + 0.05, "accent", scale=0.56)
        self.help_link.set(enabled=False)
        # zoom view
        self.zroot = Entity(parent=r, position=(0, 0, -0.06), enabled=False)
        _box(self.zroot, 4.0, 2.4, 0, 0, 0.01, (20, 16, 24, 150), collider=True)
        self.zcard = Button(text="", parent=self.zroot, model="quad", color=color.white, scale=(0.56, 0.78),
                            position=(0, 0.0, 0))
        self.zcard.on_click = self._unzoom
        self.zcap = _txt(self.zroot, "Click to close", 0, -0.415, 0.55, _rgb(*CREAM), origin=(0, 0))
        self.f.close.set(on_click=close_library)

    # ---------------------------------------------------------------- callbacks
    def _tab_fn(self, k):
        return lambda: (self.set_kind(k), _sfx())

    def _group_fn(self, i):
        def fn():
            gl = self._group_list()
            j = self.gtop + i
            if j < len(gl):
                self.group = gl[j][0]
                self.refresh(keep=False)
                _sfx()
        return fn

    def _row_fn(self, i):
        def fn():
            j = self.top + i
            if j < len(self.results):
                self.sel = j
                self.refresh_list()
                self.show_detail()
                _sfx("card_hover")
        return fn

    def _zoom_fn(self, side):
        def fn():
            if not self.results:
                return
            e = self.results[self.sel]
            tx = front_tex(e)[0] if side == "front" else back_tex(e)
            self.zcard.texture = tx
            self.zroot.enabled = True
            self.zoom = side
            self.zcap.text = ("Front" if side == "front" else "Back: the normal card") + "  ·  click to close"
            _ST["checks"]["zoom"] = side
        return fn

    def _unzoom(self):
        self.zroot.enabled = False
        self.zoom = None

    # ---------------------------------------------------------------- state
    def set_kind(self, k):
        self.kind = k
        self.group = None
        self.gtop = 0
        self.refresh(keep=False)

    def _group_list(self):
        facets = self.cat.facets(self.kind)
        return [(None, f"All {'kinds' if self.kind is None else self.kind.lower() + ('s' if self.kind not in ('Market', 'Life', 'Setup') else '')}",
                 sum(facets.values()))] + [(g, g, n) for g, n in facets.items()]

    def refresh(self, keep=True):
        prev = self.results[self.sel]["uid"] if (keep and self.results) else None
        self.results = self.cat.search(self.f.query, kind=self.kind, deck_group=self.group)
        self.sel = 0
        if prev:
            for i, e in enumerate(self.results):
                if e["uid"] == prev:
                    self.sel = i
                    break
        self.top = max(0, min(self.sel - 3, len(self.results) - ROWS)) if self.sel >= ROWS else 0
        for b, k in self.tabs:
            b.set(kind="primary" if k == self.kind else "normal")
        gl = self._group_list()
        self.gtop = max(0, min(self.gtop, len(gl) - GROUP_ROWS))
        for i, b in enumerate(self.gbtns):
            j = self.gtop + i
            if j < len(gl):
                gid, lbl, n = gl[j]
                b.set(label=f"{lbl}  {n}", kind="accent" if gid == self.group else "normal", enabled=True)
            else:
                b.set(enabled=False)
        total = len(self.cat.entries)
        self.f.count.text = f"{len(self.results)} of {total}"
        self.f.show_query()
        self.refresh_list()
        self.show_detail()

    def refresh_list(self):
        res = self.results
        if self.sel < self.top:
            self.top = self.sel
        if self.sel >= self.top + ROWS:
            self.top = self.sel - ROWS + 1
        what = "everything" if not self.kind else self.kind.lower()
        self.res_head.text = (f"{len(res)} match{'es' if len(res) != 1 else ''} for \"{self.f.query}\"" if self.f.query
                              else f"{len(res)} in {self.group or what}")
        for i, row in enumerate(self.rows):
            j = self.top + i
            on = j < len(res)
            for k in ("bg", "dot", "name", "sub"):
                row[k].enabled = on
            if not on:
                continue
            e = res[j]
            row["name"].text = _wrap(e["name"], self.list_w - 0.05, 0.60, 1)[0]
            sub = " · ".join(x for x in (e["deck"], e["type"] if e["type"] and e["type"] not in e["deck"] else "") if x)
            row["sub"].text = _wrap(sub, self.list_w - 0.05, 0.52, 1)[0]
            row["dot"].color = _rgb(*_palette(e.get("paint")))
            row["bg"].color = _rgb(*LILAC) if j == self.sel else _rgb(*(ZEBRA if i % 2 else CREAM))
        more = len(res) - (self.top + ROWS)
        self.more.text = f"{more} more below · scroll or arrow down" if more > 0 else ""

    def show_detail(self):
        if not self.results:
            self.card_front.enabled = self.card_back.enabled = False
            self.cap_front.text = self.cap_back.text = ""
            self.d_name.text = "Nothing matches"
            self.d_facts.text = "Try fewer words, or pick All above."
            self.d_body.text = ""
            self.badge.enabled = self.badge_t.enabled = False
            self.help_link.set(enabled=False)
            return
        e = self.results[self.sel]
        self.card_front.enabled = self.card_back.enabled = True
        ftx, is_art = front_tex(e)
        self.card_front.texture = ftx
        self.card_back.texture = back_tex(e)
        self.cap_front.text = "Front: the art" if is_art else "Front: art still to paint"
        self.cap_back.text = "Back: the normal card"
        self.d_name.text = "\n".join(_wrap(e["name"], self.side_w, 0.74, 3))
        facts = [("Kind", e["kind"]), ("Deck", e["deck"]), ("Type", e["type"]), ("Rarity", e["rarity"]),
                 ("Act", f"from Act {e['act']}" if e.get("act") else ""), ("Path", e["path"]), ("Cost", e["cost"])]
        lines = []
        for k, v in facts:
            if v:
                lines.extend(_wrap(f"{k}: {v}", self.side_w, FACT_SC, 2))
        nl = len(self.d_name.text.split("\n"))
        self.d_facts.y = self.d_name.y - nl * LINE_H * 0.74 - 0.012
        self.d_facts.text = "\n".join(lines[:9])
        st = e.get("status")
        self.badge.enabled = self.badge_t.enabled = st == "preview"
        self.badge_t.text = "Next build" if st == "preview" else ""
        # 0.7.16 (Michael: "the writing needs to be larger"): the text under the pictures was 0.54 (15 px on a
        # 1920x1080 screen). It is set at the largest of 0.66 to 0.52 that shows every line above the Rules button.
        room = self.body_y - (-PANEL_H / 2 + 0.085)
        body, body_sc = [], 0.66
        for body_sc in (0.66, 0.62, 0.58, 0.54, 0.52):
            body = []
            if e["effect"]:
                body += ["What it does"] + _wrap(e["effect"], self.body_w, body_sc, 8)
            if e["flavor"]:
                body += [""] + _wrap(f"\u201c{e['flavor']}\u201d", self.body_w, body_sc, 3)
            if e["how"]:
                body += ["", "Where you get it"] + _wrap(e["how"], self.body_w, body_sc, 5)
            if len(body) * LINE_H * body_sc <= room:
                break
        self.d_body.scale = body_sc
        self.d_body.text = "\n".join(body[:int(room / (LINE_H * body_sc))])
        _ST["checks"]["lib_body_scale"] = body_sc
        tid = _topic_for_entry(e)
        if tid:
            t = help_index().get(tid)
            self.help_link.set(label=f"Rules: {t['title']}", enabled=True, on_click=lambda _t=tid: open_help(_t))
        else:
            self.help_link.set(enabled=False)
        _ST["checks"]["lib_shown"] = e["uid"]

    def move(self, d):
        if not self.results:
            return
        self.sel = max(0, min(len(self.results) - 1, self.sel + d))
        self.refresh_list()
        self.show_detail()

    def key(self, key):
        if self.zoom and key in ("escape", "enter", "space"):
            self._unzoom()
            return True
        if key in ("up arrow", "up arrow hold", "arrow_up"):
            self.move(-1)
        elif key in ("down arrow", "down arrow hold", "arrow_down"):
            self.move(1)
        elif key in ("page up", "page_up", "page up hold"):
            self.move(-ROWS)
        elif key in ("page down", "page_down", "page down hold"):
            self.move(ROWS)
        elif key == "scroll up":
            self.move(-3)
        elif key == "scroll down":
            self.move(3)
        elif key in ("enter", "space") and self.results and not self.f.query.endswith(" ") and key == "enter":
            self._zoom_fn("back")()
        elif key == "tab":
            ks = [k for _, k in LIB_TABS]
            i = ks.index(self.kind) if self.kind in ks else 0
            self.set_kind(ks[(i + 1) % len(ks)])
        elif key in ("backspace", "backspace hold"):
            if self.f.query:
                self.f.query = self.f.query[:-1]
                self.refresh()
        else:
            ch = _char(key)
            if ch is None:
                return False
            if len(self.f.query) < 40:
                self.f.query += ch
                self.refresh()
        return True

    def open(self, query="", kind=None, group=None, select=None):
        self.f.query = query or ""
        self.kind = kind
        self.group = group
        self.gtop = 0
        self.results = []
        self.zroot.enabled = False
        self.f.root.enabled = True
        self.refresh(keep=False)
        if select:
            for i, e in enumerate(self.results):
                if e["uid"] == select or e["id"] == select:
                    self.sel = i
                    self.refresh_list()
                    self.show_detail()
                    break


def _char(key):
    if key == "space":
        return " "
    if len(key) == 1 and (key.isalnum() or key in "-'&$."):
        return key.lower()
    return None


# ------------------------------------------------------------------------------------------------------ help
class HelpScreen:
    def __init__(self):
        self.h = help_index()
        self.f = _Frame("Help", "Type to search · arrows to pick · Esc to close")
        self.f.placeholder = "Search the rules: rent, Burnout, Villa, Bandit..."
        r = self.f.root
        self.mode = "topics"           # topics | az
        self.items = []                # [(label, topic_id or None, is_header)]
        self.sel = 0
        self.top = 0
        self.topic = None
        ty = PANEL_H / 2 - 0.195
        self.tab_topics = _Bubble(r, "Topics", 0.17, 0.05, -PANEL_W / 2 + 0.125, ty, "primary",
                                  on_click=lambda: (self.set_mode("topics"), _sfx()), scale=0.55)
        self.tab_az = _Bubble(r, "A to Z", 0.17, 0.05, -PANEL_W / 2 + 0.305, ty, "normal",
                              on_click=lambda: (self.set_mode("az"), _sfx()), scale=0.55)
        self.tab_lib = _Bubble(r, "Card Library", 0.21, 0.05, PANEL_W / 2 - 0.145, ty, "accent",
                               on_click=lambda: (open_library(), _sfx()), scale=0.55)
        lx, self.ly0 = -PANEL_W / 2 + 0.04, PANEL_H / 2 - 0.25
        self.list_w = 0.46
        self.rows = []
        for i in range(HELP_ROWS):
            y = self.ly0 - i * 0.0385
            bg = Button(text="", parent=r, model="quad", color=_rgb(*CREAM), scale=(self.list_w, 0.036),
                        position=(lx + self.list_w / 2, y, -0.01))
            bg.on_click = self._row_fn(i)
            t = _txt(r, "", lx + 0.012, y, 0.58, _ink(), origin=(-0.5, 0), z=-0.02)
            self.rows.append({"bg": bg, "t": t})
        self.more = _txt(r, "", lx + self.list_w / 2, self.ly0 - HELP_ROWS * 0.0385 + 0.006, 0.54, _muted(), origin=(0, 0))
        tx = lx + self.list_w + 0.04
        self.tx = tx
        self.tw = PANEL_W / 2 - 0.05 - tx
        self.t_title = _txt(r, "", tx, PANEL_H / 2 - 0.235, 0.86, _ink())
        self.badge = _box(r, 0.30, 0.036, tx + 0.15, PANEL_H / 2 - 0.300, -0.01, (255, 214, 170, 255))
        self.badge_t = _txt(r, "", tx + 0.15, PANEL_H / 2 - 0.298, 0.54, _ink(), origin=(0, 0), z=-0.02)
        self.t_body = _txt(r, "", tx, PANEL_H / 2 - 0.33, 0.66, _ink())
        self.rel_head = _txt(r, "", tx, -PANEL_H / 2 + 0.165, 0.56, _muted())
        self.rel = [_Bubble(r, "", 0.205, 0.044, tx + 0.105 + i * 0.215, -PANEL_H / 2 + 0.125, "normal", scale=0.54)
                    for i in range(4)]
        self.card_head = _txt(r, "", tx, -PANEL_H / 2 + 0.090, 0.56, _muted())
        self.cardl = [_Bubble(r, "", 0.205, 0.044, tx + 0.105 + i * 0.215, -PANEL_H / 2 + 0.050, "accent", scale=0.54)
                      for i in range(4)]
        self.f.close.set(on_click=close_help)

    def _row_fn(self, i):
        def fn():
            j = self.top + i
            if j < len(self.items) and self.items[j][1]:
                self.sel = j
                self.show(self.items[j][1])
                self.refresh_list()
                _sfx()
        return fn

    def set_mode(self, m):
        self.mode = m
        self.f.query = ""
        self.build_items()

    def build_items(self):
        q = self.f.query
        items = []
        if q:
            res = self.h.search(q)
            items = [(t["title"] + ("  ·  soon" if t["status"] != "in_build" else ""), t["id"], False) for t in res]
            if not items:
                items = [("Nothing found. Try one word, like rent or Bandit.", None, True)]
        elif self.mode == "az":
            for letter, terms in self.h.index():
                items.append((letter, None, True))
                for term, tid in terms:
                    items.append(("   " + term, tid, False))
        else:
            for g in self.h.groups:
                ts = self.h.group_topics(g)
                if not ts:
                    continue
                items.append((g.upper(), None, True))
                for t in ts:
                    items.append(("   " + t["title"] + ("  ·  soon" if t["status"] != "in_build" else ""), t["id"], False))
        self.items = items
        self.tab_topics.set(kind="primary" if self.mode == "topics" else "normal")
        self.tab_az.set(kind="primary" if self.mode == "az" else "normal")
        self.f.count.text = f"{len(self.h.topics)} topics"
        self.f.show_query()
        # keep the topic on screen; select its row if it is listed
        self.sel = next((i for i, it in enumerate(items) if it[1] and it[1] == self.topic), None)
        if self.sel is None:
            self.sel = next((i for i, it in enumerate(items) if it[1]), 0)
            if q and items and items[self.sel][1]:
                self.show(items[self.sel][1])
        self.top = max(0, self.sel - 4)
        self.refresh_list()
        if self.topic is None and items and items[self.sel][1]:
            self.show(items[self.sel][1])

    def refresh_list(self):
        if self.sel < self.top:
            self.top = self.sel
        if self.sel >= self.top + HELP_ROWS:
            self.top = self.sel - HELP_ROWS + 1
        for i, row in enumerate(self.rows):
            j = self.top + i
            on = j < len(self.items)
            row["bg"].enabled = row["t"].enabled = on
            if not on:
                continue
            lbl, tid, hdr = self.items[j]
            row["t"].text = _wrap(lbl, self.list_w - 0.02, 0.58, 1)[0]
            row["t"].color = _muted() if hdr else _ink()
            row["bg"].color = (_rgb(*LILAC) if (j == self.sel and tid) else
                               _rgb(*PEACH) if hdr else _rgb(*(ZEBRA if i % 2 else CREAM)))
        more = len(self.items) - (self.top + HELP_ROWS)
        self.more.text = f"{more} more below · scroll or arrow down" if more > 0 else ""

    def show(self, tid):
        t = self.h.get(tid)
        if not t:
            return
        self.topic = tid
        self.t_title.text = "\n".join(_wrap(t["title"], self.tw, 0.86, 2))
        nl = len(self.t_title.text.split("\n"))
        st = t["status_label"]
        self.badge.enabled = self.badge_t.enabled = bool(st)
        self.badge_t.text = st
        by = self.t_title.y - nl * LINE_H * 0.86 - 0.012
        self.badge.y = by - 0.016
        self.badge_t.y = by - 0.014
        self.t_body.y = by - (0.046 if st else 0.006)
        # 0.7.16: Help's body text was 0.56 (15 px at 1920x1080). It is now the largest of 0.66 to 0.50 that shows
        # the whole topic; only a topic too long for the smallest size is still cut, and it ends with " …".
        lines, sc = [], 0.66
        for sc in (0.66, 0.62, 0.58, 0.54, 0.50):
            avail_lines = int((self.t_body.y - (-PANEL_H / 2 + 0.19)) / (LINE_H * sc))
            lines = []
            for p in t["paras"]:
                lines += _wrap(p, self.tw, sc) + [""]
            while lines and not lines[-1]:
                lines.pop()
            if len(lines) <= avail_lines:
                break
        if len(lines) > avail_lines:
            lines = lines[: max(1, avail_lines)]
            lines[-1] = lines[-1].rstrip() + " …"
        self.t_body.scale = sc
        _ST["checks"]["help_body_scale"] = sc
        self.t_body.text = "\n".join(lines).rstrip()
        rel = [r for r in t.get("related") or [] if self.h.get(r)][:4]
        self.rel_head.text = "Related" if rel else ""
        for i, b in enumerate(self.rel):
            if i < len(rel):
                b.set(label=self.h.get(rel[i])["title"], enabled=True, on_click=lambda _r=rel[i]: self.jump(_r))
            else:
                b.set(enabled=False)
        refs = list(t.get("cards") or [])[:4]
        self.card_head.text = "In the Card Library" if refs else ""
        for i, b in enumerate(self.cardl):
            if i < len(refs):
                b.set(label=_ref_label(refs[i]), enabled=True, on_click=lambda _x=refs[i]: open_library_ref(_x))
            else:
                b.set(enabled=False)
        _ST["checks"]["help_shown"] = tid

    def jump(self, tid):
        self.f.query = ""
        self.mode = "topics"
        self.topic = tid
        self.build_items()
        self.show(tid)
        _sfx()

    def move(self, d):
        if not self.items:
            return
        j = self.sel
        step = 1 if d > 0 else -1
        for _ in range(abs(d)):
            k = j + step
            while 0 <= k < len(self.items) and not self.items[k][1]:
                k += step
            if 0 <= k < len(self.items):
                j = k
        self.sel = j
        if self.items[j][1]:
            self.show(self.items[j][1])
        self.refresh_list()

    def key(self, key):
        if key in ("up arrow", "up arrow hold"):
            self.move(-1)
        elif key in ("down arrow", "down arrow hold"):
            self.move(1)
        elif key in ("page up", "page_up"):
            self.move(-HELP_ROWS)
        elif key in ("page down", "page_down"):
            self.move(HELP_ROWS)
        elif key == "scroll up":
            self.move(-3)
        elif key == "scroll down":
            self.move(3)
        elif key == "tab":
            self.set_mode("az" if self.mode == "topics" else "topics")
        elif key in ("backspace", "backspace hold"):
            if self.f.query:
                self.f.query = self.f.query[:-1]
                self.build_items()
        else:
            ch = _char(key)
            if ch is None:
                return False
            if len(self.f.query) < 40:
                self.f.query += ch
                self.build_items()
        return True

    def open(self, topic=None, query=""):
        self.f.query = query or ""
        self.mode = "topics"
        self.f.root.enabled = True
        self.topic = topic if topic and self.h.get(topic) else (self.topic or "week")
        self.build_items()
        self.show(self.topic if not query else (self.items[self.sel][1] if self.items and self.items[self.sel][1] else self.topic))


def _ref_label(ref):
    if ref.startswith("group:"):
        return ref[6:]
    if ref.startswith("kind:"):
        return "All " + ref[5:].lower() + "s"
    if ref.startswith("uid:"):
        e = _lib_cat().get(ref[4:])
        return e["name"] if e else ref[4:]
    return f"Search: {ref}"


# ------------------------------------------------------------------------------------------------------ links
_TOPIC_BY_GROUP = {}


def _lib_cat():
    return _ST["lib"].cat if _ST["lib"] is not None else _cat.catalog(_here())


def help_index():
    return _hx.help_index(_here())


def _topic_for_entry(e):
    if not _TOPIC_BY_GROUP:
        for t in help_index().topics:
            for ref in t.get("cards") or []:
                _TOPIC_BY_GROUP.setdefault(ref, t["id"])
    for key in (f"uid:{e['uid']}", f"group:{e['deck_group']}", f"kind:{e['kind']}"):
        if key in _TOPIC_BY_GROUP:
            return _TOPIC_BY_GROUP[key]
    return None


def open_library_ref(ref):
    if ref.startswith("group:"):
        open_library(group=ref[6:])
    elif ref.startswith("kind:"):
        open_library(kind=ref[5:])
    elif ref.startswith("uid:"):
        e = _lib_cat().get(ref[4:])
        open_library(kind=e["kind"] if e else None, group=e["deck_group"] if e else None, select=ref[4:])
    else:
        open_library(query=ref)


# ------------------------------------------------------------------------------------------------------ open / close
def _push(name):
    if name in _ST["open"]:
        _ST["open"].remove(name)
    _ST["open"].append(name)
    _ST["opened_at"] = _time.time()
    _text_guard(True)
    _order()


def _order():
    """The screen opened last is the only one drawn.
    0.7.16 (Michael's screenshot, 12-21): Help and the Card Library were both drawn when one was opened from the
    other. Each was pushed 0.02 forward of the one before, but a screen's own parts span more depth than that, so
    the text and buttons of the one behind came through the panel of the one in front. Now the screen underneath
    is switched off while another is on top, and comes back as it was when the top one closes."""
    last = len(_ST["open"]) - 1
    for i, name in enumerate(_ST["open"]):
        scr = _ST.get("lib" if name == "library" else "help")
        if scr is not None:
            scr.f.root.z = Z
            scr.f.root.enabled = (i == last)


def open_library(query="", kind=None, group=None, select=None):
    if _ST["lib"] is None:
        _ST["lib"] = Library()
    _ST["lib"].open(query=query, kind=kind, group=group, select=select)
    _push("library")
    _sfx()
    _ST["checks"]["library_opened"] = _ST["checks"].get("library_opened", 0) + 1
    return _ST["lib"]


def open_help(topic=None, query=""):
    if _ST["help"] is None:
        _ST["help"] = HelpScreen()
    _ST["help"].open(topic=topic, query=query)
    _push("help")
    _sfx()
    _ST["checks"]["help_opened"] = _ST["checks"].get("help_opened", 0) + 1
    return _ST["help"]


def _close(name):
    scr = _ST.get("lib" if name == "library" else "help")
    if scr is not None:
        scr.f.root.enabled = False
    if name in _ST["open"]:
        _ST["open"].remove(name)
    if not _ST["open"]:
        _text_guard(False)
    _order()                                   # 0.7.16: the screen underneath, if any, is drawn again
    _sfx()


def close_library():
    _close("library")


def close_help():
    _close("help")


def is_open():
    return bool(_ST["open"])


def handle_key(key):
    """All keys while a screen is open. Returns True when the key was used (or swallowed)."""
    if not _ST["open"]:
        return False
    top = _ST["open"][-1]
    scr = _ST.get("lib" if top == "library" else "help")
    if key == "escape":
        if top == "library" and scr.zoom:
            scr._unzoom()
        else:
            _close(top)
        return True
    if key in ("f1",) and top == "help" and _time.time() - _ST["opened_at"] > 0.25:
        _close("help")
        return True
    if key in ("f2",) and top == "library" and _time.time() - _ST["opened_at"] > 0.25:
        _close("library")
        return True
    if key.endswith(" up") and key not in ("scroll up", "page up"):
        return True
    scr.key(key)
    return True


class _Driver(Entity):
    def __init__(self):
        super().__init__()
        self.blink = 0.0

    def input(self, key):
        try:
            if _ST["open"]:
                handle_key(key)
                return
            LS = _g("LATEST_STATE") or {}
            if LS.get("heart_text_active"):
                return
            if key in ("c", "f2"):
                open_library()
            elif key in ("f1", "?") and _time.time() - _ST["opened_at"] > 0.25:
                open_help()
        except Exception as exc:
            if not _ST.get("err_printed"):
                _ST["err_printed"] = True
                print(f"[grindline_libhelp] input: {exc}")

    def update(self):
        if not _ST["open"]:
            return
        self.blink += 1
        top = _ST["open"][-1]
        scr = _ST.get("lib" if top == "library" else "help")
        if scr is not None and int(self.blink) % 30 == 0:
            scr.f.show_query(caret=(int(self.blink) // 30) % 2 == 0)


def _wrap_main_input():
    orig = _G.get("input")
    if not callable(orig) or getattr(orig, "_libhelp", False):
        return

    def _input(key):
        if _ST["open"] or (_time.time() - _ST["opened_at"]) < 0.15:
            return                       # the Library and Help own the keyboard while they are up
        return orig(key)
    _input._libhelp = True
    _G["input"] = _input


def install(g):
    """Called once by grindline3d.py with its globals(), after the other interface layers."""
    global _G
    _G = g
    pal = g.get("CARD_TYPE_PALETTE")
    if isinstance(pal, dict):                                   # colour families for things that aren't deck cards
        pal.setdefault("event", {"frame": (254, 215, 170), "band": (234, 88, 12), "chip": (255, 237, 213), "tag": "EVENT"})
        pal.setdefault("headline", {"frame": (226, 232, 240), "band": (71, 85, 105), "chip": (241, 245, 249), "tag": "HERALD"})
    old_help = g.get("open_help_modal")
    if callable(old_help) and not getattr(old_help, "_libhelp", False):
        g["open_help_modal_061"] = old_help

        def _open_help_modal(*a, **k):
            if "help" in _ST["open"]:
                return
            open_help()
        _open_help_modal._libhelp = True
        g["open_help_modal"] = _open_help_modal
    _wrap_main_input()
    _ST["driver"] = _Driver()
    g["open_card_library"] = open_library
    g["open_help_index"] = open_help
    g["LIBHELP"] = _ST
    return True

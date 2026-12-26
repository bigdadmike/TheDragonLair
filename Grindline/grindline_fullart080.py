"""GEM-716 (Michael, 12-22: "when they click it should be the full art card next to the play dialogue also").

A click on a card in the hand opens the play window. Beside it now stands the whole painted card, large. A card that
borrows another card's painting gets its own name on the banner, and a card with no painting yet gets a drawn one in
the same frame, so that no card stands there bare.
"""
from PIL import Image, ImageDraw, ImageFilter

H_UI = 0.585                       # the card's height on the screen (0.420 before)
RIGHT = -0.066                     # its right edge: the play window starts at x = -0.055
MID_Y = 0.034
_MADE = {}
WRONG_RIBBON = ("Boxes for Mom",)   # the painting's own ribbon says "Mom Needs Help Moving" (Dexter)
_G = {}


def _wrap(d, words, font, room):
    out, cur = [], ""
    for w in str(words).split():
        t = (cur + " " + w).strip()
        if cur and d.textlength(t, font=font) > room:
            out.append(cur)
            cur = w
        else:
            cur = t
    return out + ([cur] if cur else [])


def _banner(im, name):
    """The card's own name on a ribbon, over the place where the painting has its banner."""
    font = _G["_load_ui_font"]
    W, H = im.size
    d = ImageDraw.Draw(im)
    x0, x1, y0, y1 = int(W * 0.075), int(W * 0.925), int(H * 0.085), int(H * 0.262)
    d.rounded_rectangle([x0, y0 + 5, x1, y1 + 5], int(W * 0.045), fill=(74, 48, 30))
    d.rounded_rectangle([x0, y0, x1, y1], int(W * 0.045), fill=(255, 247, 228), outline=(122, 80, 44), width=max(3, W // 110))
    q = max(6, W // 60)
    d.rounded_rectangle([x0 + q, y0 + q, x1 - q, y1 - q], int(W * 0.03), outline=(206, 164, 92), width=max(2, W // 200))
    room = x1 - x0 - 5 * q
    for size in range(int(W * 0.105), int(W * 0.05), -2):
        f = font(size, bold=True)
        lines = _wrap(d, name, f, room)
        if len(lines) <= 2 and all(d.textlength(t, font=f) <= room for t in lines) and len(lines) * size * 1.12 <= y1 - y0 - 3 * q:
            break
    step = int(size * 1.12)
    y = (y0 + y1) // 2 - step * (len(lines) - 1) // 2
    for i, t in enumerate(lines[:2]):
        d.text((W // 2, y + i * step), t, fill=(58, 36, 24), font=f, anchor="mm")
    return im


def _cat_face(card, act, w, h):
    import grindline_ui0717_table as T
    face = T._clear_cream(_G["paint_rack_face_0716"](card, act=act).convert("RGBA").crop((64, 276, 416, 474)))
    face = face.crop(face.getbbox())
    k = min(w / face.width, h / face.height)
    face = face.resize((int(face.width * k), int(face.height * k)), Image.LANCZOS)
    return face.filter(ImageFilter.GaussianBlur(1.6))        # the small drawing has hard steps in its lines


def cat_picture(card, act="", size=(700, 560)):
    """The card's cat on its kind's soft colour, for a window that shows a picture and not a whole card."""
    import grindline_ui0717_table as T
    kind = str((card or {}).get("type") or act or "perk").lower()
    band = T.HC.TYPE.get(kind, T.HC.TYPE["perk"])
    im = Image.new("RGB", size, tuple(int(c * 0.20 + 204) for c in band))
    face = _cat_face(card, act or kind, size[0] * 0.5, size[1] * 0.72)
    im.paste(face, ((size[0] - face.width) // 2, (size[1] - face.height) // 2), face)
    return im


def _drawn(card, act, name):
    """No painting here yet: the card's own cat, large, on its kind's colour, in the painted cards' frame."""
    import grindline_ui0717_table as T
    W, H = 720, 960
    kind = str((card or {}).get("type") or act or "perk").lower()
    if act in ("promise", "milestone", "item", "clutter"):
        kind = act
    band = T.HC.TYPE.get(kind, T.HC.TYPE["perk"])
    soft = tuple(int(c * 0.20 + 204) for c in band)
    im = Image.new("RGB", (W, H), soft)
    d = ImageDraw.Draw(im)
    for r in range(330, 0, -22):
        k = 0.55 * (1 - r / 330)
        d.ellipse([W // 2 - r, 610 - r, W // 2 + r, 610 + r], fill=tuple(int(c + (255 - c) * k) for c in soft))
    face = _cat_face(card, act, 500, 480)
    im.paste(face, ((W - face.width) // 2, 600 - face.height // 2), face)
    d.rounded_rectangle([16, 16, W - 17, H - 17], 34, outline=band, width=14)
    d.rounded_rectangle([40, 40, W - 41, H - 41], 22, outline=(206, 164, 92), width=5)
    return _banner(im, name)


def full_card(card, act="", name=""):
    """The picture of the whole card, with round corners and an ink line, and whether it is a painting."""
    import grindline_ui0717_table as T
    cid = str((card or {}).get("id", "")).lower()
    name = str(name or (card or {}).get("name") or "Card").replace("!", "")
    got = T.painting(card)
    if got is None:
        im = _drawn(card, act, name)
    else:
        im, n, style = got
        im = im.copy()
        if name in WRONG_RIBBON or (n != cid and n != (_G.get("FULL_ART_ALIASES") or {}).get(cid)):
            im = _banner(im, name)                   # a borrowed painting carries the other card's name
        if im.width < 700:
            im = im.resize((720, int(720 * im.height / im.width)), Image.LANCZOS)
    im = im.convert("RGBA")
    m = Image.new("L", im.size, 0)
    r = int(im.width * 0.055)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, im.width - 1, im.height - 1], r, fill=255)
    im.putalpha(m)
    ImageDraw.Draw(im).rounded_rectangle([0, 0, im.width - 1, im.height - 1], r, outline=(48, 32, 24, 255), width=max(5, im.width // 110))
    return im, got is not None


def _nothing():
    return None


def texture(card, act="", name=""):
    """(the whole card as a texture, width / height)."""
    key = (str((card or {}).get("id", "")).lower() or name, act, name)
    if key not in _MADE:
        from ursina import Texture
        im, painted = full_card(card, act, name)
        tx = Texture(im)
        try:
            tx.filtering = "mipmap"
        except Exception:
            pass
        _MADE[key] = (tx, im.width / im.height, painted)
    return _MADE[key][:2]


def show(entry):
    """Puts the whole card beside the play window for the hand card that is open."""
    art, glow = _G.get("big_card_art"), _G.get("big_card_glow")
    if art is None:
        return False
    card, act = entry.get("card") or {}, str(entry.get("act") or "")
    tx, ratio = texture(card, act, entry.get("name"))
    w = H_UI * ratio
    art.texture = tx
    art.scale = (w, H_UI)
    art.position = (RIGHT - w / 2, MID_Y, 0.01)
    art.on_click = _nothing                          # Play Card plays it; a press on the picture does nothing by mistake
    if glow is not None:
        glow.scale = (w * 1.12, H_UI * 1.09)
        glow.position = (RIGHT - w / 2, MID_Y, 0.03)
    return True


def install(g):
    global _G
    _G = g
    orig = g["set_highlighted_card"]
    if getattr(orig, "_fullart", False):
        return

    def _set(slot_i, *a, **k):
        res = orig(slot_i, *a, **k)
        es = g.get("tray_entries") or []
        if slot_i is not None and 0 <= slot_i < len(es) and g["big_card_root"].enabled:
            try:
                show(es[slot_i])
            except Exception as exc:
                print("[grindline] full card:", exc)
        return res
    _set._fullart = True
    g["set_highlighted_card"] = _set

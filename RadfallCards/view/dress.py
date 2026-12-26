"""How the table is dressed (0.4.27): the painted iron frames, the card backs and the glass the game is played on. All of it is Crystal's and Dexter's
paint from art/table; this only cuts it to size. A frame is cut in nine, so one painting fits a card of any shape. Nothing here knows the rules.
If a file is missing or won't open, the game draws plain boxes, as it did before."""
import os

import pygame

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(ROOT, "art", "table")
FW, FH = 416, 624                                            # a frame as it is kept
RAIL, CORNER = 47, 95                                        # how wide its iron is, and how far a corner's plate reaches
PARCH = (96, 440, 320, 528)                                  # its parchment, inside the corner plates
_file, _made = {}, {}


def _resolve_art_path(name):
    p = os.path.join(ART, name)
    if os.path.isfile(p):
        return p
    stem, ext = os.path.splitext(name)
    for alt in (".png", ".jpg", ".jpeg"):
        if alt == ext.lower():
            continue
        cand = os.path.join(ART, stem + alt)
        if os.path.isfile(cand):
            return cand
    return p


def load(name, alpha=False):
    if name not in _file:
        im = None
        try:
            im = pygame.image.load(_resolve_art_path(name))
            im = im.convert_alpha() if alpha else im.convert(24)
        except (pygame.error, OSError, ValueError, FileNotFoundError):
            im = None
        _file[name] = im
    return _file[name]


def keep(key, make):
    """Made once for each size and kept: a table is drawn thirty times a second."""
    if key not in _made:
        if len(_made) > 500:
            _made.clear()
        _made[key] = make()
    return _made[key]


def lum_cap(im, cap):
    """Darken a picture until its brightest parts are under cap (0 to 255 a channel, roughly), so words can lie on it."""
    small = pygame.transform.smoothscale(im, (max(2, im.get_width() // 6), max(2, im.get_height() // 6)))
    top = sorted(max(small.get_at((x, y))[:3]) for x in range(small.get_width()) for y in range(small.get_height()))
    hi = top[int(len(top) * 0.98)] or 1
    k = min(255, int(255 * cap / hi))
    if k < 255:
        im.fill((k, k, k), special_flags=pygame.BLEND_RGB_MULT)
    im.fill((min(255, int(cap * 1.25)),) * 3, special_flags=pygame.BLEND_RGB_MIN) if hasattr(pygame, "BLEND_RGB_MIN") else None
    return im


def frame_file(fids, vault=False):
    ids = [f for f in fids if f] or ["vault" if vault else "none"]
    return tuple("frame_%s.jpg" % f for f in ids[:2])


def frame(fids, w, h, rail, vault=False, dim=False):
    """The iron of a card, w by h pixels, its rails `rail` pixels wide. Two factions share one card: the left half is the first one's, the right half the other's."""
    names = frame_file(fids, vault)

    def make():
        halves = [_nine(load(n), w, h, rail) for n in names]
        if halves[0] is None:
            return None
        s = halves[0]
        if len(halves) > 1 and halves[1] is not None:
            s = s.copy()
            s.blit(halves[1], (w // 2, 0), (w // 2, 0, w, h))
        if dim:
            s = s.copy()
            s.fill((112, 112, 112), special_flags=pygame.BLEND_RGB_MULT)
        return s
    return keep(("frame", names, w, h, rail, dim), make)


def _nine(im, w, h, rail):
    if im is None or w < 8 or h < 8:
        return None
    c = max(2, min(int(CORNER * rail / RAIL), w // 2 - 1, h // 2 - 1))
    out = pygame.Surface((w, h))
    out.fill((14, 14, 15))
    cut = pygame.transform.smoothscale

    def part(src, dst):
        if dst[2] > 0 and dst[3] > 0:
            out.blit(cut(im.subsurface(src), (dst[2], dst[3])), dst[:2])
    C = CORNER
    part((C, 0, FW - 2 * C, RAIL), (c, 0, w - 2 * c, rail))
    part((C, FH - RAIL, FW - 2 * C, RAIL), (c, h - rail, w - 2 * c, rail))
    part((0, C, RAIL, 250), (0, c, rail, h - 2 * c))
    part((FW - RAIL, C, RAIL, 250), (w - rail, c, rail, h - 2 * c))
    for sx, dx in ((0, 0), (FW - C, w - c)):
        for sy, dy in ((0, 0), (FH - C, h - c)):
            part((sx, sy, C, C), (dx, dy, c, c))
    return out


def bar(w, h, dark=0.55):
    """A strip of steel, dark enough for cream words."""
    def make():
        im = load("steel.jpg")
        if im is None:
            return None
        iw, ih = im.get_size()
        cw = min(iw, max(8, int(ih * w / h)))                 # a narrow button takes a narrow piece, so the scratches aren't squeezed
        s = pygame.transform.smoothscale(im.subsurface(((iw - cw) // 2, 0, cw, ih)), (w, h))
        k = int(255 * dark)
        s.fill((k, k, k), special_flags=pygame.BLEND_RGB_MULT)
        s.fill((60, 58, 56), special_flags=pygame.BLEND_RGB_MIN)
        return s
    return keep(("bar", w, h, dark), make)


def parchment(fids, w, h, dim=False):
    """A piece of the card's parchment, for dark ink."""
    name = frame_file(fids)[0]

    def make():
        im = load(name)
        if im is None:
            return None
        x0, y0, x1, y1 = PARCH
        s = pygame.transform.smoothscale(im.subsurface((x0, y0, x1 - x0, y1 - y0)), (w, h))
        s.fill((178, 164, 136), special_flags=pygame.BLEND_RGB_MAX)
        if dim:
            s.fill((214, 210, 200), special_flags=pygame.BLEND_RGB_MULT)
        return s
    return keep(("parchment", name, w, h, dim), make)


def back(which, w, h):
    """The back of a card: "main" or "vault" (the Stockpile)."""
    def make():
        im = load("back_%s.jpg" % which)
        return None if im is None else pygame.transform.smoothscale(im, (w, h))
    return keep(("back", which, w, h), make)


ACTS = {"Dig In": (150, 176, 190), "The Run": (196, 176, 140), "The Reckoning": (226, 132, 92)}      # the light on the glass, act by act


# GEM-736 faction battlefields (8/8): maps internal faction ids & display slugs -> art/table/rf_battlefield_*.png/.jpg
BATTLEFIELDS = {
    "spire": "rf_battlefield_sealed", "sealed": "rf_battlefield_sealed",
    "hollow": "rf_battlefield_weirborn", "weirborn": "rf_battlefield_weirborn", "weir": "rf_battlefield_weirborn",
    "road": "rf_battlefield_raiders", "raiders": "rf_battlefield_raiders",
    "ring": "rf_battlefield_collectors", "collectors": "rf_battlefield_collectors",
    "glow": "rf_battlefield_changed", "changed": "rf_battlefield_changed",
    "choir": "rf_battlefield_choir",
    "glass": "rf_battlefield_lens", "lens": "rf_battlefield_lens",
    "rust": "rf_battlefield_rusted", "rusted": "rf_battlefield_rusted",
}


def battlefield(fid, w, h, cap=58):
    """Load a faction's 16:9 overhead battlefield painting from art/table/ (scaled & luminance-capped)."""
    key = BATTLEFIELDS.get(str(fid or "").strip().lower())
    if not key:
        return None

    def make():
        im = load(key + ".png")
        if im is None:
            im = load(key + ".jpg")
        if im is None:
            return None
        s = pygame.transform.smoothscale(im, (max(2, int(w)), max(2, int(h))))
        return lum_cap(s, cap) if cap else s
    return keep(("battlefield", key, w, h, cap), make)


def ground(w, h, act, near, far, fid=None):
    """The table ground (w by h): uses the faction's GEM-736 battlefield when fid is given and present, else glass.jpg."""
    def make():
        bf_name = BATTLEFIELDS.get(str(fid or "").strip().lower()) if fid else None
        im = (load(bf_name + ".png") or load(bf_name + ".jpg")) if bf_name else None
        if im is None:
            im = load("glass.jpg")
        if im is None:
            return None
        s = pygame.transform.smoothscale(im, (w, h))
        light = ACTS.get(act, (170, 170, 170))
        wash = pygame.Surface((2, 64))
        for y in range(64):
            q = y / 63
            side = far if q < 0.5 else near
            k = 0.35 * abs(q - 0.5) * 2
            lit = 0.55 + 0.45 * abs(q - 0.5) * 2  # darker along the middle, where the small print is
            col = tuple(min(255, int((light[n] * (1 - k) + side[n] * k) * lit)) for n in range(3))
            wash.fill(col, (0, y, 2, 1))
        s.blit(pygame.transform.smoothscale(wash, (w, h)), (0, 0), special_flags=pygame.BLEND_RGB_MULT)
        return lum_cap(s, 46)
    return keep(("ground", w, h, act, tuple(near), tuple(far), fid), make)


def arch(im, line=(236, 228, 208), edge=2):
    """A picture cut to a standee: a round head, a pale cut line and a thin dark one outside it. im is a plain surface."""
    w, h = im.get_size()
    r = min(w // 2, int(h * 0.42))

    def shape(s, col, d):
        pygame.draw.rect(s, col, (d, d, w - 2 * d, h - d), border_top_left_radius=max(1, r - d), border_top_right_radius=max(1, r - d))
    big = pygame.Surface((w, h), pygame.SRCALPHA)
    shape(big, (12, 12, 13, 255), 0)
    shape(big, tuple(line) + (255,), max(1, edge // 2))
    mask = pygame.Surface((w, h), pygame.SRCALPHA)
    shape(mask, (255, 255, 255, 255), max(1, edge // 2) + edge)
    pic = im.convert_alpha()
    pic.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    big.blit(pic, (0, 0))
    return big


# The place behind each chapter of the story (0.4.28): a painting in art/table, or a card's own in art/cards. (its name, how far down the cut begins, 0 to 1)
PLACES = {"road": ("../cards/rf_road_032", 0.55), "ring": ("../cards/rf_ring_055", 0.75), "rust": ("../cards/rf_rust_017", 0.45), "hollow": ("vista_spire", 0),
          "glass": ("../cards/rf_glass_004", 0.8), "choir": ("../cards/rf_choir_004", 0.6), "glow": ("../cards/rf_glow_032", 0.5), "spire": ("vista_gate", 0)}


def vista(name, w, h, cap, fade=True, down=0.5):
    """A painted place behind a whole page, dark enough for cream words. fade: darker still down the left, where most words are.
    A painting taller than the page is cut to it: down says from where, 0 its top and 1 its foot."""
    def make():
        im = load(name + ".jpg")
        if im is None:
            return None
        iw, ih = im.get_size()
        tall = min(ih, round(iw * h / w))
        im = im.subsurface((0, round((ih - tall) * down), iw, tall))
        s = pygame.transform.smoothscale(im, (w, h))
        if fade:
            v = pygame.Surface((32, 2))
            for x in range(32):
                q = 110 + int(145 * (x / 31) ** 1.3)
                v.fill((q, q, q), (x, 0, 1, 2))
            s.blit(pygame.transform.smoothscale(v, (w, h)), (0, 0), special_flags=pygame.BLEND_RGB_MULT)
        return lum_cap(s, cap)
    return keep(("vista", name, w, h, cap, fade, down), make)


def logo(h):
    im = load("logo.png", True)
    return None if im is None else keep(("logo", h), lambda: pygame.transform.smoothscale(im, (round(im.get_width() * h / im.get_height()), h)))

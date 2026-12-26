"""GRINDLINE hand card and top bar, Dexter (Design), 2026-12-21, for 0.7.16 r2 / 0.7.17.
hand_card(...) paints ONE small card for the rack from the existing full card art: picture, big hours, name, big effect.
No rules sentence and no flavor line on it: those are on the hover card, which is large enough to read.
Every size is in pixels on a 1920 x 1080 screen; pass scale=2 or 3 for a sharp texture."""
import os
from PIL import Image, ImageDraw, ImageFont

INK, PAPER = (42, 32, 48), (255, 251, 240)
GOOD, BAD, MUTED = (16, 104, 84), (178, 28, 72), (96, 88, 100)
WINDOW = (134, 216, 610, 510)           # the picture inside a 744 x 1039 painted card, clear of its COMMON and ACT tags
# starters whose ids have no painting: borrow the nearest one (only the picture shows, never its printed words)
ALIAS = {"shift_1": "st_standard", "shift_2": "st_standard", "shift_3": "st_standard", "shift_4": "st_standard", "shift_5": "st_standard",
         "study_1": "st_class", "study_2": "st_class", "hustle_1": "c_flip", "network_1": "c_coffee", "network_2": "c_alumni_mix",
         "rest_1": "c_bath", "rest_2": "c_park", "reckless_1": "c_secondjob", "reckless_2": "c_penny_tip"}
TYPE = {"shift": (234, 108, 48), "study": (120, 80, 220), "rest": (14, 140, 100), "hustle": (176, 98, 6), "network": (2, 112, 170),
        "reckless": (205, 26, 66), "perk": (12, 120, 110), "clutter": (110, 90, 116), "promise": (200, 34, 108), "rival": (200, 54, 40),
        "move": (79, 70, 229), "item": (5, 120, 88), "signature": (150, 98, 20), "milestone": (160, 108, 4)}


def font(path, size):
    return ImageFont.truetype(path, max(8, int(round(size))))


def fit(d, words, path, box_w, box_h, sizes, lines=2, k=1.0):
    """Largest size at which the words fit; wraps at spaces, never cuts a word. Returns (font, lines, fitted)."""
    if ", " in words:                       # two effects: one on each line
        parts = words.split(", ", 1)
        for s in sizes:
            f = font(path, s * k)
            if max(d.textlength(p, font=f) for p in parts) <= box_w and 2 * s * k * 1.12 <= box_h + 1:
                return f, parts, True
    for s in sizes:
        f, out, cur = font(path, s * k), [], ""
        for w in words.split():
            t = (cur + " " + w).strip()
            if d.textlength(t, font=f) <= box_w or not cur:
                cur = t
            else:
                out.append(cur)
                cur = w
        out.append(cur)
        lh = s * k * 1.12
        if len(out) <= lines and len(out) * lh <= box_h + 1 and max(d.textlength(l, font=f) for l in out) <= box_w:
            return f, out, True
    return f, out[:lines], False


def hand_card(art, font_bold, cid, ctype, name, hours, effect, state="play", w=138, h=193, scale=3, misses=None):
    """state: play, over (needs overtime), done (played), no (cannot play). effect: "+$150", "+6 Clout", "+$240, 1 Burnout"."""
    k = scale
    W, H = w * k, h * k
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    band = TYPE.get(ctype, TYPE["perk"])
    d.rounded_rectangle([0, 0, W - 1, H - 1], 12 * k, fill=PAPER, outline=INK, width=3 * k)
    # picture
    f = None
    if isinstance(art, str):                # a folder of paintings; the game passes the picture itself
        f = next((p for p in (os.path.join(art, "%s.png" % c) for c in (cid, ALIAS.get(cid, ""))) if os.path.isfile(p)), None)
    px, py, pw, ph = 6 * k, 6 * k, W - 12 * k, 78 * k
    if f or (art is not None and not isinstance(art, str)):
        src = Image.open(f).convert("RGB").crop(WINDOW) if f else art
        sh = int(src.width * ph / pw)
        top = max(0, (src.height - sh) // 2)
        pic = src.crop((0, top, src.width, top + sh)).resize((pw, ph), Image.LANCZOS)
    else:
        pic = Image.new("RGB", (pw, ph), tuple(int(c * .35 + 165) for c in band))
    m = Image.new("L", (pw, ph), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, pw - 1, ph - 1], 8 * k, fill=255)
    im.paste(pic, (px, py), m)
    d.rounded_rectangle([px, py, px + pw, py + ph], 8 * k, outline=INK, width=2 * k)
    # name band
    ny, nh = py + ph + 3 * k, 45 * k
    d.rounded_rectangle([px, ny, px + pw, ny + nh], 8 * k, fill=tuple(int(c * .42 + 148) for c in band), outline=INK, width=int(1.5 * k))
    nf, ls, ok1 = fit(d, name, font_bold, pw - 8 * k, nh - 2 * k, (20, 19, 18, 17, 16), 2, k)
    if not ok1:                             # a handful of very long names take three lines
        nf, ls, ok1 = fit(d, name, font_bold, pw - 6 * k, nh, (14, 13), 3, k)
    lh = nf.size * 1.12
    for i, l in enumerate(ls):
        d.text((W / 2, ny + nh / 2 + (i - (len(ls) - 1) / 2) * lh), l, font=nf, fill=INK, anchor="mm")
    # effect
    ey, eh = ny + nh + 2 * k, H - 6 * k - (ny + nh + 2 * k)
    words = {"done": "Played", "no": effect}.get(state, effect)
    ef, ls, ok2 = fit(d, words, font_bold, pw - 4 * k, eh, (25, 23, 21, 19, 18, 17), 2, k)
    lh = ef.size * 1.10
    for i, l in enumerate(ls):
        col = MUTED if state in ("done", "no") else BAD if l.lstrip().startswith("-") or "Burnout" in l else GOOD if "+" in l else INK
        d.text((W / 2, ey + eh / 2 + (i - (len(ls) - 1) / 2) * lh), l, font=ef, fill=col, anchor="mm")
    # hours: a big round badge over the picture's corner
    r = 21 * k
    cx, cy = 4 * k + r, 4 * k + r
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 214, 120) if state == "over" else PAPER, outline=INK, width=3 * k)
    d.text((cx, cy), "%dh" % hours, font=font(font_bold, (22 if hours < 10 else 18) * k), fill=INK, anchor="mm")
    if state in ("done", "no"):                 # quiet, still readable; never the word LOCK
        veil = Image.new("RGBA", im.size, (236, 230, 222, 120))
        veil.putalpha(Image.composite(veil.split()[3], Image.new("L", im.size, 0), im.split()[3]))
        im = Image.alpha_composite(im, veil)
    if misses is not None and not (ok1 and ok2):
        misses.append((name, effect))
    return im


def shape(d, kind, cx, cy, s, col):
    n = max(2, int(s * .1))
    if kind == "cash":
        d.ellipse([cx - s / 2, cy - s / 2, cx + s / 2, cy + s / 2], fill=(255, 214, 120), outline=INK, width=n)
    elif kind == "clout":
        import math
        d.polygon([(cx + (s * .56 if i % 2 == 0 else s * .25) * math.sin(i * math.pi / 5), cy - (s * .56 if i % 2 == 0 else s * .25) * math.cos(i * math.pi / 5)) for i in range(10)], fill=col, outline=INK)
    elif kind == "cred":
        d.polygon([(cx - s * .55, cy - s * .1), (cx, cy - s * .4), (cx + s * .55, cy - s * .1), (cx, cy + s * .2)], fill=col, outline=INK)
        d.arc([cx - s * .32, cy - s * .15, cx + s * .32, cy + s * .42], 0, 180, fill=INK, width=n)
    elif kind == "joy":
        d.ellipse([cx - s / 2, cy - s / 2, cx + s / 2, cy + s / 2], fill=(255, 190, 205), outline=INK, width=n)
        d.arc([cx - s * .26, cy - s * .2, cx + s * .26, cy + s * .28], 15, 165, fill=INK, width=n)
        for a in (-.16, .16):
            d.ellipse([cx + a * s - n, cy - s * .12 - n, cx + a * s + n, cy - s * .12 + n], fill=INK)
    elif kind == "hours":
        d.ellipse([cx - s / 2, cy - s / 2, cx + s / 2, cy + s / 2], fill=PAPER, outline=INK, width=n)
        d.line([cx, cy, cx, cy - s * .3], fill=INK, width=n)
        d.line([cx, cy, cx + s * .2, cy + s * .06], fill=INK, width=n)


# top bar, 1920 x 122: what a player needs first is biggest. [x, width] of each meter
TOP = {"height": 122, "who": [28, 22, 380], "meters": {"cash": [430, 214], "clout": [656, 232], "cred": [900, 232], "joy": [1144, 200], "hours": [1356, 262]},
       "buttons": {"x": 1640, "y": 12, "size": 60, "gap": 8, "order": ["Goals", "Friends", "Sound", "Menu"]}}


def top_bar(font_bold, font_reg, week, weeks, job, place, vals, W=1920):
    im = Image.new("RGBA", (W, TOP["height"] + 8), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([8, 4, W - 8, TOP["height"]], 22, fill=PAPER, outline=INK, width=4)
    x, y, w = TOP["who"]
    d.text((x, y), "Week %d of %d" % (week, weeks), font=font(font_bold, 32), fill=INK)
    d.text((x, y + 40), job, font=font(font_bold, 24), fill=(150, 90, 20))
    d.text((x, y + 68), place, font=font(font_reg, 22), fill=MUTED)
    names = {"cash": "Cash", "clout": "Clout", "cred": "Credentials", "joy": "Joy", "hours": "Hours left"}
    cols = {"cash": (214, 130, 20), "clout": (2, 132, 199), "cred": (139, 92, 246), "joy": (226, 70, 120), "hours": (14, 148, 116)}
    for key, (mx, mw) in TOP["meters"].items():
        v = vals[key]
        shape(d, key, mx + 20, 40, 36, cols[key])
        d.text((mx + 48, 14), names[key], font=font(font_bold, 22), fill=INK)
        d.text((mx + 48, 38), v["big"], font=font(font_bold, 32), fill=INK)
        if v.get("change"):
            bw = d.textlength(v["big"], font=font(font_bold, 32))
            d.text((mx + 48 + bw + 10, 47), v["change"], font=font(font_bold, 22), fill=GOOD if v["change"][0] == "+" else BAD)
        if "bar" in v:
            bx0, bx1 = mx + 2, mx + mw - 14
            d.rounded_rectangle([bx0, 82, bx1, 102], 10, fill=(226, 218, 206), outline=INK, width=2)
            fx = bx0 + (bx1 - bx0) * max(0, min(1, v["bar"]))
            if fx - bx0 > 20:
                d.rounded_rectangle([bx0, 82, fx, 102], 10, fill=cols[key], outline=INK, width=2)
            if v.get("need") is not None:                  # the flag marks what the next job asks for
                nx = bx0 + (bx1 - bx0) * v["need"]
                d.line([nx, 76, nx, 108], fill=INK, width=4)
                d.polygon([(nx, 74), (nx + 16, 80), (nx, 87)], fill=(255, 196, 40), outline=INK)
        else:
            d.text((mx + 48, 80), v["note"], font=font(font_reg, 22), fill=MUTED)
    b = TOP["buttons"]
    for i, n in enumerate(b["order"]):
        x0 = b["x"] + i * (b["size"] + b["gap"])
        d.rounded_rectangle([x0, b["y"] + 4, x0 + b["size"], b["y"] + b["size"] + 4], 16, fill=(196, 150, 90))
        d.rounded_rectangle([x0, b["y"], x0 + b["size"], b["y"] + b["size"]], 16, fill=(255, 240, 206), outline=INK, width=3)
        c, m = x0 + b["size"] / 2, b["y"] + b["size"] / 2
        if n == "Goals":
            d.polygon([(c - 14, m - 16), (c + 14, m - 16), (c + 8, m + 6), (c - 8, m + 6)], fill=(255, 196, 40), outline=INK)
            d.rectangle([c - 10, m + 12, c + 10, m + 17], fill=INK)
            d.line([c, m + 6, c, m + 12], fill=INK, width=4)
        elif n == "Friends":
            for dx in (-9, 9):
                d.ellipse([c + dx - 7, m - 16, c + dx + 7, m - 2], fill=INK)
                d.pieslice([c + dx - 12, m, c + dx + 12, m + 28], 180, 360, fill=INK)
        elif n == "Sound":
            d.polygon([(c - 16, m - 6), (c - 8, m - 6), (c + 2, m - 15), (c + 2, m + 15), (c - 8, m + 6), (c - 16, m + 6)], fill=INK)
            d.arc([c - 6, m - 12, c + 16, m + 12], -50, 50, fill=INK, width=4)
        else:
            for dy in (-11, 0, 11):
                d.line([c - 15, m + dy, c + 15, m + dy], fill=INK, width=5)
        d.text((c, b["y"] + b["size"] + 20), n, font=font(font_bold, 18), fill=INK, anchor="mm")
    return im

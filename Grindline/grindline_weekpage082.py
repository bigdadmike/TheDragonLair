"""0.8.2: the week's close is the Herald's Sunday page (Michael, 12-22 22:10: "The weekly summary page could look more polished
like the newspaper screen"). The same painted paper, masthead and reporter as Monday's page; the week's own numbers on it.

page(menu, bp) -> (picture, buttons), or None where the painted paper is not here (the plain window stays).
Looks only: the rows, the words and the two buttons are the ones the old window has.
"""
import os
import re

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
_ST = {}
W, H = 1640, 922
INK, BROWN, RULE, SOFT = (62, 42, 34), (128, 78, 14), (112, 88, 70), (244, 232, 204)
GOOD, BAD = (14, 104, 82), (176, 28, 68)


def _pil(name):
    if name not in _ST:
        p = os.path.join(HERE, "art", "herald", name + ".png")
        _ST[name] = Image.open(p).convert("RGBA") if os.path.isfile(p) else None
    return _ST[name]


def _paper():
    """The painted page with its boxes lifted off: bare paper under the masthead and the edition line."""
    if "paper" in _ST:
        return _ST["paper"]
    src = _pil("herald_page_bg")
    if src is None:
        _ST["paper"] = None
        return None
    im = src.resize((W, H), Image.LANCZOS)
    k = W / 1120.0
    q = lambda *b: tuple(int(round(v * k)) for v in b)
    clean = im.crop(q(300, 158, 548, 602))
    x = q(26)[0]
    while x < q(1096)[0]:
        c = clean.crop((0, 0, min(clean.width, q(1096)[0] - x), clean.height))
        im.paste(c, (x, q(158)[0]))
        x += clean.width
    _ST["paper"] = im
    return im


def _box(d, b, fill=None, wide=3):
    """The paper's own double line."""
    d.rectangle(b, fill=fill, outline=RULE, width=wide)
    d.rectangle((b[0] + 7, b[1] + 7, b[2] - 7, b[3] - 7), outline=RULE, width=1)


def _tab(d, bp, cx, y, words):
    """A small ribbon over a box, like the painted IN BRIEF."""
    f = bp.F(26, "ExtraBold")
    w = d.textlength(words, font=f) + 44
    d.polygon([(cx - w / 2 - 22, y + 8), (cx - w / 2 + 6, y + 8), (cx - w / 2 + 6, y + 40), (cx - w / 2 - 22, y + 40), (cx - w / 2 - 12, y + 24)], fill=(226, 200, 166), outline=RULE)
    d.polygon([(cx + w / 2 + 22, y + 8), (cx + w / 2 - 6, y + 8), (cx + w / 2 - 6, y + 40), (cx + w / 2 + 22, y + 40), (cx + w / 2 + 12, y + 24)], fill=(226, 200, 166), outline=RULE)
    d.rectangle((cx - w / 2, y, cx + w / 2, y + 36), fill=(250, 226, 196), outline=RULE, width=2)
    d.text((cx, y + 18), words, font=f, fill=INK, anchor="mm")


def headline(rows, title):
    """The week in one line, from the week's own numbers."""
    r = dict((a, b) for a, b in rows if a)
    if r.get("Promotion"):
        return "Moving up: " + str(r["Promotion"])
    m = re.search(r"\(([+\-\u2212])\$?([\d,]+)\)", str(r.get("Cash") or ""))
    if not m or m.group(2) == "0":
        return "A steady week"
    if m.group(1) == "+":
        return "A good week: $%s more in hand" % m.group(2)
    return "A tight week: $%s less in hand" % m.group(2)


def flow(d, bp, words, tx, x0, x1, y, side, end):
    """The story beside the portrait, then under it across the whole column; the largest letters that fit."""
    for px in range(34, 17, -1):
        f, lh = bp.F(px, "SemiBold"), px * 1.2
        out, cur, yy = [], "", y
        left = words.split()
        while left:
            x = tx if yy < side else x0
            t = (cur + " " + left[0]).strip()
            if cur and d.textlength(t, font=f) > x1 - x:
                out.append((x, yy, cur))
                cur, yy = "", yy + lh
            else:
                cur = t
                left.pop(0)
        out.append((tx if yy < side else x0, yy, cur))
        if yy + lh <= end + 2:
            break
    else:
        bp.OVER.append((words[:50], int(x1 - x0), int(end - y)))
    for x, yy, t in out:
        d.text((x, yy), t, font=f, fill=INK)


def page(menu, bp):
    paper = _paper()
    if paper is None:
        return None
    im = paper.copy()
    d = ImageDraw.Draw(im)
    clean, write, dry = bp.clean, bp.write, bp.MEASURE[0]
    rows = [(str(a), clean(b)) for a, b in (r for r in menu.get("rows") or [] if r)]
    title = clean(menu.get("title"))
    d.text((W / 2, 197), ("SUNDAY EDITION  \u00b7  " + title).upper(), font=bp.F(27, "ExtraBold"), fill=INK, anchor="mm")
    top, foot = 240, 768
    # ------------------------------------------------ left: the story, and Roz who wrote it
    x0, x1 = 54, 700
    y = write(d, x0, top - 6, headline(rows, title), x1 - x0, 58, 44, 28, "ExtraBold", INK, color=False) + 10
    news = next((b for a, b in rows if a == "Herald"), "")
    note_h = 0
    if news:
        f, ls, lh = bp.fit(d, news, x1 - x0 - 44, 104, 28, 22)
        note_h = int(len(ls) * lh) + 50
        by = foot - note_h
        _box(d, (x0, by, x1, foot), SOFT)
        _tab(d, bp, (x0 + x1) / 2, by - 20, "Still in the news")
        write(d, x0 + 22, by + 26, news, x1 - x0 - 44, note_h - 34, f.size, 20, color=False)
        note_h += 34
    end = foot - note_h
    roz, rw = _pil("herald_reporter"), 0
    if roz is not None:
        rw, rh = (170, int(min(206, end - y))) if news else (270, int(min(330, end - y)))
        fr = (x0, y, x0 + rw, y + rh)
        d.rectangle(fr, fill=(222, 238, 240))
        if not dry and rh > 60:
            k = rw * 1.21 / roz.width
            g = roz.resize((int(roz.width * k), int(roz.height * k)), Image.LANCZOS)
            sky = Image.new("RGBA", (rw, rh), (222, 238, 240, 255))
            town = _pil("herald_icon_town")
            if town is not None:
                t = town.resize((rw + 40, rw + 40), Image.LANCZOS)
                t.putalpha(t.getchannel("A").point(lambda v: int(v * .45)))
                sky.alpha_composite(t, (0, max(0, rh - 230)), (20, 0))
            sky.alpha_composite(g.crop((0, 0, g.width, min(g.height, rh - 6))).crop((max(0, (g.width - rw) // 2), 0, max(0, (g.width - rw) // 2) + rw, min(g.height, rh - 6))), (0, 6))
            im.paste(sky.convert("RGB"), (int(x0), int(y)))
        d = ImageDraw.Draw(im)
        d.rectangle(fr, outline=RULE, width=4)
        d.rectangle((fr[0] + 7, fr[1] + 7, fr[2] - 7, fr[3] - 7), outline=(255, 250, 236), width=2)
    tx = x0 + rw + (22 if rw else 0)
    write(d, tx, y - 4, "By Roz Tuttle", x1 - tx, 36, 27, 22, "ExtraBold", BROWN, color=False)
    flow(d, bp, clean(menu.get("roz")).replace(" Roz Tuttle: ", " "), tx, x0, x1, y + 34, y + (rh + 10 if rw else 0), end)
    # ------------------------------------------------ right: three big figures, then the ledger
    rx0, rx1 = 736, W - 54
    d.line((718, top, 718, foot), fill=RULE, width=2)
    r = dict((a, b) for a, b in rows if a)
    big = [(n, r[n]) for n in ("Cash", "All you own", "Hours worked") if r.get(n)]
    gap = 18
    bw = (rx1 - rx0 - gap * (len(big) - 1)) / max(1, len(big))
    for i, (n, v) in enumerate(big):
        b = (int(rx0 + i * (bw + gap)), top, int(rx0 + i * (bw + gap) + bw), top + 136)
        _box(d, b, SOFT)
        m = re.match(r"^(\S+)\s*(.*)$", v)
        a, rest = (m.group(1), m.group(2).strip("() ")) if m else (v, "")
        if n == "Cash" and rest:
            rest += " this week"
        write(d, b[0] + 14, b[1] + 10, n, bw - 28, 34, 27, 22, "ExtraBold", BROWN, center=True, color=False)
        write(d, b[0] + 14, b[1] + (38 if rest else 48), a, bw - 28, 56, 46, 28, "ExtraBold", INK, center=True, color=False)
        write(d, b[0] + 14, b[1] + 92, rest, bw - 28, 32, 26, 20, "Bold", center=True)
    led = [(a, b) for a, b in rows if (a, b) not in big and a not in ("Herald", "Promotion")]
    y = top + (136 + 20 if big else 0)
    full = foot - y
    size = 31
    while True:
        need = [max(1, len(bp.wrap(d, b, bp.F(size, "SemiBold"), rx1 - rx0 - 226))) * size * 1.18 + 13 for a, b in led]
        if sum(need) <= full or size <= 20:
            break
        size -= 1
    add = min(14, max(0, (full - sum(need)) / max(1, len(led))))
    for (a, b), nh in zip(led, need):
        nh += add
        write(d, rx0 + 4, y + (add + 6) / 2, a, 208, nh, size, 18, "ExtraBold", BROWN, color=False)
        write(d, rx0 + 222, y + (add + 6) / 2, b, rx1 - rx0 - 226, nh + 6, size, 18, col=INK)
        y += nh
        if y < foot - 6:
            for x in range(rx0, rx1, 12):                                       # the ledger's dotted line
                d.line((x, y - 2, x + 5, y - 2), fill=(176, 152, 126), width=2)
    # ------------------------------------------------ the foot: two buttons
    d.line((40, foot + 14, W - 40, foot + 14), fill=RULE, width=3)
    d.line((40, foot + 20, W - 40, foot + 20), fill=RULE, width=1)
    hits = []
    for t, key, bx, w, fill in (("My stats", "stats", 58, 380, bp.CREAM), (clean(menu.get("next") or "Go on"), "go", W - 58 - 760, 760, bp.GREEN)):
        box = (bx, H - 122, bx + w, H - 44)
        bp.button(d, box, fill, 30)
        write(d, bx + 14, box[1], t, w - 28, 76, 38, 26, "ExtraBold", center=True, middle=True, color=False)
        hits.append((box, key, False, "", 30))
    return im, hits

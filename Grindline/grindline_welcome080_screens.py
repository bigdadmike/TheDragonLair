"""GRINDLINE 0.8.0, the welcome: from the train to Monday morning (Dexter, 12-22, GEM-694 item 5, draft for Duet).
Same manners as grindline_skills_screens.py, and it stands beside it: every paint_* returns (PIL image 1920 x 1110, hits), hits = [(x0, y0, x1, y1, token)]
in picture pixels, live buttons only. No game imports and no rules in here. Words: Shakespeare's GRL_0.8.0_welcome_words_SHK_v1.json and its v2 additions; names, jobs,
cards and gear come from the game's own files through st. Nothing under 24 px on the sheet. Dark words on light, always.

Nine pages. Every one has Back, and Back keeps what was picked:
  1 paint_hello   how hard        2 paint_dice   whose dice        3 paint_you   a face and a name        4 paint_work   a career and its first job
  5, 6            paint_skills and paint_feats, as they are (step=(5, 9) and (6, 9))
  7 paint_bag     two cards and one thing        8 paint_dream        9 paint_ready
Clicking a card CHOOSES it and the page stays; the green button goes on. So a wrong click costs nothing."""
import json
import os
import re

from PIL import Image, ImageDraw

import grindline_skills_screens as K
from grindline_skills_screens import W, H, INK, MUTE, CREAM, PAPER, LINE, GREEN, BRASS, OFF, _f, _para, _one, _Sheet

PAGES = 9
PICK, WARM = (214, 240, 224), (255, 250, 236)
NAME_BOX = (980, 250, 1872, 340)                                       # the game writes the letters you type here, large


def words(here=None):
    with open(os.path.join(here or K.HERE, "GRL_0.8.0_welcome_words_SHK_v1.json"), encoding="utf-8") as fh:
        w = json.load(fh)
    with open(os.path.join(here or K.HERE, "GRL_0.8.0_welcome_words_SHK_v2-additions.json"), encoding="utf-8") as fh:
        more = json.load(fh)
    w["ready"].update(more.pop("ready"))
    w.update(more)
    return w


def say(t, **k):
    for a, b in k.items():
        t = t.replace("{%s}" % a, str(b))
    return t


# ------------------------------------------------------------------------------------------------ parts
_TILES = {}


def pic(s, im, box, r=14, fill=PAPER, line=INK):
    """A painting cut to fill the box; a figure on nothing stands inside it. Each one is cut once and kept, so a page answers the mouse fast."""
    x0, y0, x1, y1 = [int(v) for v in box]
    w, h = x1 - x0, y1 - y0
    key = (id(im), w, h, r, tuple(fill))
    if key not in _TILES:
        _TILES[key] = _cut(im, w, h, r, fill)
    s.im.paste(_TILES[key][0], (x0, y0), _TILES[key][1])
    if line:
        s.dr.rounded_rectangle((x0, y0, x1 - 1, y1 - 1), r, outline=line, width=3)


def _cut(im, w, h, r, fill):
    m = Image.new("L", (w * 2, h * 2), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w * 2 - 1, h * 2 - 1), r * 2, fill=255)
    tile = Image.new("RGB", (w, h), tuple(fill))
    if im is not None:
        if im.mode == "RGBA" and im.getextrema()[3][0] < 40:
            p = im.crop(im.getchannel("A").point(lambda a: 255 if a > 40 else 0).getbbox() or (0, 0) + im.size)
            k = min((w - 14) / p.width, (h - 12) / p.height)
            p = p.resize((max(1, int(p.width * k)), max(1, int(p.height * k))), Image.LANCZOS)
            tile.paste(p, ((w - p.width) // 2, h - p.height - 4), p)
        else:
            p = im.convert("RGB")
            k = max(w / p.width, h / p.height)
            p = p.resize((int(p.width * k) + 1, int(p.height * k) + 1), Image.LANCZOS)
            tile.paste(p, ((w - p.width) // 2, (h - p.height) // 2))
    return tile, m.resize((w, h), Image.LANCZOS)


def box(s, b, on, tok, live=True):
    """A card to choose. Chosen: green, a thick line and a tick, so the colour is never the only sign."""
    hot = tok == s.hover
    s.dr.rounded_rectangle((b[0], b[1] + 5, b[2], b[3] + 5), 18, fill=(196, 176, 140))
    s.dr.rounded_rectangle(b, 18, fill=PICK if on else (255, 253, 244) if hot else WARM, outline=GREEN if on else INK if hot else LINE, width=6 if on else 4 if hot else 3)
    if live:
        s.hits.append((*b, tok))


def no_hours(t):
    """The circle on the card has the hours already."""
    t = re.sub(r"^\d+ hours?[.,]\s*", "", t)
    return t[:1].upper() + t[1:]


def tick(s, x, y, r=20):
    s.dr.ellipse((x - r, y - r, x + r, y + r), fill=GREEN, outline=INK, width=3)
    s.dr.line([(x - r * .45, y), (x - r * .1, y + r * .4), (x + r * .5, y - r * .4)], fill=CREAM, width=5, joint="curve")


def sheet(title, sub, n, hover):
    s = _Sheet(title, (n, PAGES), hover)
    if sub:
        _para(s.dr, 52, 122, sub, W - 104, 72, 30, 26, MUTE)
    return s


def foot(s, label, on=True, back=True, why=""):
    if back:
        s.btn((48, 1004, 270, 1074), "Back", "")
    if why and not on:
        s.dr.text((1290, 1040), why, font=_f(28), fill=MUTE, anchor="rm")
    s.btn((1310, 1000, W - 48, 1076), label, "next", on=on, primary=True, px=34)


def d6(s, x, y, r, n, fill=(255, 255, 255)):
    s.dr.rounded_rectangle((x - r, y - r + 6, x + r, y + r + 6), r // 3, fill=(170, 150, 120))
    s.dr.rounded_rectangle((x - r, y - r, x + r, y + r), r // 3, fill=fill, outline=INK, width=4)
    q = {1: [(0, 0)], 2: [(-1, -1), (1, 1)], 3: [(-1, -1), (0, 0), (1, 1)], 4: [(-1, -1), (1, -1), (-1, 1), (1, 1)], 5: [(-1, -1), (1, -1), (0, 0), (-1, 1), (1, 1)], 6: [(-1, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (1, 1)]}[n]
    for a, b in q:
        a, b, k = x + a * r * .5, y + b * r * .5, r * .15
        s.dr.ellipse((a - k, b - k, a + k, b + k), fill=INK)


# ------------------------------------------------------------------------------------------------ 1. how hard
def paint_hello(w, st, hover=None):
    """st: pick "story"/"thick"/"master", facts {id: what it does in numbers, the game's own line}, pics {"*": the town}, locked (Family Table: only Story)."""
    s = sheet(w["hello"]["title"], None, 1, hover)
    d = s.dr
    pic(s, st["pics"].get("*"), (48, 130, 900, 470))
    _para(d, 940, 142, w["hello"]["text"], 930, 220, 38, 30)
    d.text((940, 440), w["difficulty"]["title"], font=_f(46, "ExtraBold"), fill=INK, anchor="lm")
    cw = (W - 96 - 48) // 3
    for i, k in enumerate(("story", "thick", "master")):
        x = 48 + i * (cw + 24)
        b = (x, 500, x + cw, 960)
        on, shut = st["pick"] == k, bool(st.get("locked")) and st["locked"] != k
        box(s, b, on, "pick:" + k, not shut)
        name, line = w["difficulty"][k]
        _one(d, x + 28, 552, name, cw - 100, 42)
        if on:
            tick(s, b[2] - 44, 552)
        _para(d, x + 28, 600, line, cw - 56, 180, 32, 26, INK, "SemiBold")
        d.line((x + 28, 790, b[2] - 28, 790), fill=LINE, width=3)
        _para(d, x + 28, 804, w["family_table"]["story"] if st.get("locked") == k else w["family_table"]["others"] if shut else st["facts"][k], cw - 56, 146, 28, 24, MUTE)
    foot(s, w["next"]["1"])
    s.btn((290, 1004, 760, 1074), "Skills and feats: " + ("on" if st.get("skills_on", True) else "off"), "skills_switch", px=28)
    return s.im, s.hits


# ------------------------------------------------------------------------------------------------ 2. whose dice
def paint_dice(w, st, hover=None):
    """st: pick "own"/"game", locked: the reason own dice can't be used (two or more people here), or None."""
    s = sheet(w["dice"]["title"], None, 2, hover)
    d = s.dr
    cw = (W - 96 - 32) // 2
    for i, k in enumerate(("own", "game")):
        x = 48 + i * (cw + 32)
        b, on, shut = (x, 150, x + cw, 940), st["pick"] == k, k == "own" and st.get("locked")
        box(s, b, on, "pick:" + k, not shut)
        cx = x + cw // 2
        if k == "own":                                                 # two dice on a table, and the numbers you press
            d.ellipse((cx - 330, 330, cx + 330, 520), fill=(214, 184, 138), outline=INK, width=4)
            d6(s, cx - 96, 356, 66, 5)
            d6(s, cx + 84, 390, 66, 2)
            for n in range(6):
                q = (cx - 285 + n * 97, 546, cx - 285 + n * 97 + 84, 612)
                d.rounded_rectangle(q, 14, fill=(250, 224, 160), outline=INK, width=3)
                d.text(((q[0] + q[2]) / 2, 578), str(n + 1), font=_f(36, "ExtraBold"), fill=INK, anchor="mm")
        else:                                                          # the same two, on a screen
            d.rounded_rectangle((cx - 330, 230, cx + 330, 560), 26, fill=(74, 92, 110), outline=INK, width=5)
            d.rounded_rectangle((cx - 304, 256, cx + 304, 534), 14, fill=(206, 230, 238), outline=INK, width=3)
            d.polygon([(cx - 60, 560), (cx + 60, 560), (cx + 96, 612), (cx - 96, 612)], fill=(74, 92, 110), outline=INK)
            d6(s, cx - 96, 386, 66, 5)
            d6(s, cx + 96, 398, 66, 2)
        name, line = w["dice"][k]
        d.text((cx, 672), name, font=_f(44, "ExtraBold"), fill=INK, anchor="mm")
        if on:
            tick(s, b[2] - 48, 200)
        f_ = st["locked"] if shut else line
        _para(d, x + 60, 716, f_, cw - 120, 190, 34, 28, MUTE if shut else INK, "SemiBold")
    foot(s, w["next"]["2"])
    return s.im, s.hits


# ------------------------------------------------------------------------------------------------ 3. a face and a name
def paint_you(w, st, hover=None):
    """st: chars [{id, label, bio, rgb}], pick, name, pics {id: figure}. The letters are typed in NAME_BOX; draw_name False when the game writes them itself."""
    s = sheet(w["look"]["title"], w["look"]["sub"], 3, hover)
    d = s.dr
    n = len(st["chars"])
    cols = 3 if n in (5, 6) else 4 if n > 4 else n          # Dexter, 0.8.0 step 1 (Shakespeare): five were four and one. Three and two, the two in the middle.
    rows = (n + cols - 1) // cols
    gap, x0, y0, wide, high = 16, 48, 178, 890, 800
    cw, ch = (wide - gap * (cols - 1)) / cols, (high - gap * (rows - 1)) / rows
    short = n - (rows - 1) * cols                            # how many stand in the last row
    for i, c in enumerate(st["chars"]):
        x, y = x0 + (i % cols) * (cw + gap), y0 + (i // cols) * (ch + gap)
        if i // cols == rows - 1:
            x += (cols - short) * (cw + gap) / 2
        on = c["id"] == st["pick"]
        box(s, (x, y, x + cw, y + ch), on, "pick:" + c["id"], not c.get("taken"))
        pic(s, st["pics"].get(c["id"]), (x + 12, y + 12, x + cw - 12, y + ch - 14), fill=c.get("rgb") or PAPER, line=None)
        if c.get("taken"):                                       # somebody else at the table is this one (0.8.1)
            d.rounded_rectangle((x + 12, y + ch - 74, x + cw - 12, y + ch - 14), 12, fill=WARM, outline=INK, width=3)
            d.text((x + cw / 2, y + ch - 44), "Taken", font=_f(32, "ExtraBold"), fill=INK, anchor="mm")
        if on:
            tick(s, x + cw - 32, y + 32)
    me = next(c for c in st["chars"] if c["id"] == st["pick"])
    d.text((980, 206), w["name"]["title"], font=_f(40, "ExtraBold"), fill=INK, anchor="lm")
    d.rounded_rectangle(NAME_BOX, 16, fill=(255, 255, 255), outline=INK, width=4)
    if st.get("draw_name", True):
        _one(d, 1010, 296, st["name"], 830, 48, 28)
    _para(d, 980, 356, w["name"]["sub"], 600, 80, 28, 24, MUTE)
    s.btn((1600, 362, 1872, 426), w["roll_name"], "roll", px=28)
    b = (980, 460, 1872, 978)
    d.rounded_rectangle(b, 18, fill=WARM, outline=INK, width=3)
    pic(s, st["pics"].get(me["id"]), (1000, 480, 1352, 958), fill=me.get("rgb") or PAPER)
    _para(d, 1384, 500, me["label"], 460, 100, 40, 30, INK, "ExtraBold")
    _para(d, 1384, 620, me["bio"], 460, 200, 32, 26, INK, "SemiBold")
    _para(d, 1384, 850, w["look_note"], 460, 90, 28, 24, MUTE)
    foot(s, w["next"]["3"], bool(st["name"].strip()), why=w["why_name"])
    return s.im, s.hits


# ------------------------------------------------------------------------------------------------ 4. a career, and the first job in it
def paint_work(w, st, hover=None):
    """st: careers [{id, name, first, last, pay, hours}], pick, jobs [{id, title, employer, effect, pay, hours}] of that career, job, pics {career id: picture}."""
    s = sheet(w["career"]["title"], w["career"]["sub"], 4, hover)
    d = s.dr
    cw, ch, gap = 440, 188, 14
    for i, c in enumerate(st["careers"]):
        x, y = 48 + (i % 2) * (cw + gap), 178 + (i // 2) * (ch + gap)
        on = c["id"] == st["pick"]
        box(s, (x, y, x + cw, y + ch), on, "pick:" + c["id"])
        pic(s, st["pics"].get(c["id"]), (x + 12, y + 12, x + 152, y + ch - 12))
        _para(d, x + 168, y + 16, c["name"], cw - 182 - (40 if on else 0), 76, 30, 24, INK, "ExtraBold")
        _para(d, x + 168, y + 98, "%s to %s" % (c["first"], c["last"]), cw - 182, 84, 26, 24, MUTE)
        if on:
            tick(s, x + cw - 30, y + 32, 17)
    x0 = 980
    me = next(c for c in st["careers"] if c["id"] == st["pick"])
    d.rounded_rectangle((x0 - 18, 178, W - 48, 978), 18, fill=PAPER, outline=INK, width=3)
    d.text((x0 + 8, 214), w["first_job"]["title"], font=_f(40, "ExtraBold"), fill=INK, anchor="lm")
    d.text((W - 72, 214), me["name"], font=_f(28), fill=MUTE, anchor="rm")
    _para(d, x0 + 8, 244, w["first_job"]["sub"], W - x0 - 90, 40, 28, 24, MUTE)
    for i, j in enumerate(st["jobs"]):
        y = 300 + i * 224
        on = j["id"] == st["job"]
        box(s, (x0 + 6, y, W - 72, y + 208), on, "job:" + j["id"])
        _one(d, x0 + 34, y + 38, j["title"], 560, 34, 26)
        d.text((W - 100 - (50 if on else 0), y + 38), "$%d a shift, %d hours" % (j["pay"], j["hours"]), font=_f(28, "ExtraBold"), fill=GREEN, anchor="rm")
        _one(d, x0 + 34, y + 80, j["employer"], 780, 27, 24, MUTE, "Bold")
        _para(d, x0 + 34, y + 108, j["effect"], W - x0 - 140, 88, 30, 24, INK, "SemiBold")
        if on:
            tick(s, W - 104, y + 38, 18)
    foot(s, w["next"]["4" if st.get("skills_on", True) else "4_no_skills"], bool(st["job"]), why=w["why_job"])
    return s.im, s.hits


# ------------------------------------------------------------------------------------------------ 7. what you bring: two cards, one thing
def paint_bag(w, st, hover=None):
    """st: cards [{id, name, hours, text}] (six), cards_picked [ids], gear [{id, name, text}] (eight), gear_pick, pics {id: picture}."""
    s = sheet(w["bag"]["title"], w["bag"]["sub"], 7, hover)
    d = s.dr
    got = st["cards_picked"]
    left = 2 - len(got)
    d.text((52, 200), w["bag"]["cards"], font=_f(34, "ExtraBold"), fill=INK, anchor="lm")
    d.text((W - 52, 200), w["bag"]["left"][str(left)], font=_f(30, "ExtraBold"), fill=GREEN if not left else INK, anchor="rm")
    gap = 14
    cw = (W - 96 - gap * 5) / 6
    for i, c in enumerate(st["cards"]):
        x = 48 + i * (cw + gap)
        b, on = (x, 224, x + cw, 572), c["id"] in got
        box(s, b, on, "card:" + c["id"], on or left > 0)
        pic(s, st["pics"].get(c["id"]), (x + 10, 234, x + cw - 10, 354))
        d.ellipse((x + 16, 240, x + 66, 290), fill=CREAM, outline=INK, width=3)
        d.text((x + 41, 264), "%dh" % c["hours"], font=_f(24 if c["hours"] < 10 else 19, "ExtraBold"), fill=INK, anchor="mm")
        if on:
            tick(s, x + cw - 34, 264, 18)
        yy = _para(d, x + 14, 360, c["name"], cw - 28, 62, 27, 24, INK, "ExtraBold")
        _para(d, x + 14, yy + 2, no_hours(c["text"]), cw - 28, 562 - yy - 2, 26, 24, INK, "SemiBold")
    d.text((52, 602), w["bag"]["thing"], font=_f(34, "ExtraBold"), fill=INK, anchor="lm")
    cw, ch = (W - 96 - gap * 3) / 4, 176
    for i, g in enumerate(st["gear"]):
        x, y = 48 + (i % 4) * (cw + gap), 626 + (i // 4) * (ch + 12)
        on = g["id"] == st["gear_pick"]
        box(s, (x, y, x + cw, y + ch), on, "gear:" + g["id"])
        pic(s, st["pics"].get(g["id"]), (x + 10, y + 10, x + 112, y + 112), line=None)
        yy = _para(d, x + 122, y + 8, g["name"], cw - 132 - (36 if on else 0), 60, 26, 24, INK, "ExtraBold") + 2
        _para(d, x + 122, yy, g["text"], cw - 130, y + ch - 6 - yy, 26, 24, INK, "SemiBold")
        if on:
            tick(s, x + cw - 26, y + 28, 15)
    foot(s, w["next"]["7"], not left and bool(st["gear_pick"]), why=w["bag"]["why"])
    return s.im, s.hits


# ------------------------------------------------------------------------------------------------ 8. the dream
def paint_dream(w, st, hover=None):
    """st: dreams [{id, name, text, steps [three names]}] as dealt, pick, pics."""
    s = sheet(w["dream"]["title"], w["dream"]["sub"], 8, hover)
    d = s.dr
    n = len(st["dreams"])
    gap = 28
    cw = min(720, (W - 96 - gap * (n - 1)) / n)
    x0 = W / 2 - (cw * n + gap * (n - 1)) / 2
    for i, q in enumerate(st["dreams"]):
        x = x0 + i * (cw + gap)
        on = q["id"] == st["pick"]
        box(s, (x, 178, x + cw, 970), on, "pick:" + q["id"])
        pic(s, st["pics"].get(q["id"]), (x + 18, 196, x + cw - 18, 590))
        if on:
            tick(s, x + cw - 56, 234, 26)
        y = _para(d, x + 34, 610, q["name"], cw - 68, 110, 44, 32, INK, "ExtraBold") + 8
        _para(d, x + 34, y, q["text"], cw - 68, 752 - y, 32, 26, INK, "SemiBold")
        d.line((x + 34, 772, x + cw - 34, 772), fill=LINE, width=3)
        for k, t in enumerate(q["steps"]):
            cy = 812 + k * 54
            d.ellipse((x + 34, cy - 20, x + 74, cy + 20), fill=CREAM, outline=INK, width=3)
            d.text((x + 54, cy), str(k + 1), font=_f(26, "ExtraBold"), fill=INK, anchor="mm")
            _one(d, x + 90, cy, t, cw - 124, 30, 24, INK, "Bold")
    foot(s, w["next"]["8"], bool(st["pick"]), why=w["why_dream"])
    return s.im, s.hits


# ------------------------------------------------------------------------------------------------ 9. here you are
def paint_ready(w, st, hover=None):
    """st: name, career, skill, feat, feat2, dream (its short form after "to"), job "Intern at ...", char {id, rgb}, bag [(name, id)] three, table [short lines: difficulty, dice, season],
    skills_on. pics {char id, bag ids}. Press a line to go back to that page: token "page:N"."""
    s = sheet(w["ready"]["title"], None, 9, hover)
    d = s.dr
    pic(s, st["pics"].get(st["char"]["id"]), (48, 130, 640, 970), fill=st["char"].get("rgb") or PAPER)
    plate = (90, 880, 598, 950)
    d.rounded_rectangle(plate, 14, fill=(255, 252, 240), outline=INK, width=4)
    _one(d, 344, 915, st["name"], 480, 40, 26, anchor="mm")
    t = w["ready"]["text"] if st.get("skills_on", True) else "{name}. {career}. Would like, one day, to {dream}."
    lines = say(t, name=st["name"], career=st["career"], skill=st.get("skill", ""), feat=st.get("feat", ""), feat2=st.get("feat2", ""), dream=st["dream"])
    _para(d, 690, 136, lines, W - 48 - 690, 250, 48, 32, INK, "ExtraBold")
    d.line((690, 398, W - 52, 398), fill=LINE, width=3)
    rows = [(w["ready"]["first_job"], st["job"], 4), (w["ready"]["bag"], ", ".join(a for a, _ in st["bag"]), 7), (w["ready"]["table"], ". ".join(st["table"]) + ".", 1)]
    for i, (a, b, p) in enumerate(rows):
        y = 418 + i * 118
        q = (690, y, W - 52, y + 104)
        s.dr.rounded_rectangle(q, 14, fill=(255, 253, 244) if hover == "page:%d" % p else WARM, outline=LINE, width=3)
        d.text((714, y + 52), a, font=_f(28), fill=MUTE, anchor="lm")
        _para(d, 900, y + 8, b, W - 52 - 900 - 150, 88, 30, 24, INK, "ExtraBold", mid=True)
        s.btn((W - 196, y + 20, W - 68, y + 82), w["ready"]["change"], "page:%d" % p, px=24)
    for i, (a, k) in enumerate(st["bag"]):
        pic(s, st["pics"].get(k), (690 + i * 280, 784, 690 + i * 280 + 262, 970))
    s.btn((48, 1004, 270, 1074), "Back", "")
    s.btn((290, 1004, 700, 1074), w["ready"]["again"], "redo", px=28)
    s.btn((1310, 1000, W - 48, 1076), w["ready"]["button"], "next", primary=True, px=38)
    return s.im, s.hits

"""The last page of a season, painted as one picture (Dexter, 12-22, for 0.7.17).
paint(d) -> PIL image 1920 x 1110 (the finale sheet's own shape, 1.28 x 0.74). No game imports, so it can be tested alone.
d: week, weeks, act, district, shape, shape_line, dream, people [str], memory, money_line, winner, win_how, you_won,
   worth, worth_parts [(name, amount)], seats [{name, job, worth, meters (4 ints), you}]
Order of the page: who you became, the people, then who won. Nothing under 24 px on this sheet (about 21 px on a 1080 screen)."""
import os
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1920, 1110
INK, MUTE, CREAM, PAPER, LINE, RED = (38, 28, 24), (104, 84, 72), (250, 244, 228), (241, 231, 206), (196, 176, 140), (166, 64, 24)
ACC = {"Southside": (217, 107, 39), "Northgate": (52, 112, 140), "Midtown": (96, 104, 124), "Harborline": (196, 146, 32)}
MET = [("Money", (217, 119, 6)), ("Clout", (2, 132, 199)), ("Study", (126, 34, 206)), ("Joy", (15, 138, 118))]


def _f(px, w="Bold"):
    return ImageFont.truetype(os.path.join(HERE, "fonts", f"Nunito-{w}.ttf"), px)


def _wrap(dr, t, f, w):
    out, cur = [], ""
    for word in str(t).split():
        n = (cur + " " + word).strip()
        if cur and dr.textlength(n, font=f) > w:
            out.append(cur); cur = word
        else:
            cur = n
    return out + ([cur] if cur else [])


def _fit(dr, t, w, h, hi, lo, wt="Bold", lead=1.22):
    """Largest size whose wrapped lines fit w x h."""
    for px in range(hi, lo - 1, -2):
        f = _f(px, wt); ls = _wrap(dr, t, f, w)
        if len(ls) * px * lead <= h and all(dr.textlength(x, font=f) <= w for x in ls):
            return f, ls, int(px * lead)
    return f, ls, int(px * lead)


def _block(dr, xy, t, w, h, hi, lo, fill=INK, wt="Bold", center=False):
    f, ls, step = _fit(dr, t, w, h, hi, lo, wt)
    x, y = xy
    if center and len(ls) > 1:                            # even lines: no single word left alone at the end
        n, k = len(ls), w
        while k > w * .45 and len(_wrap(dr, t, f, k - 20)) == n:
            k -= 20
        ls = _wrap(dr, t, f, k)
    for l in ls:
        dr.text((x + (w - dr.textlength(l, font=f)) / 2 if center else x, y), l, font=f, fill=fill); y += step
    return y


def _usd(v):
    return f"-${-v:,.0f}" if v <= -0.5 else f"${abs(v):,.0f}"


def paint(d):
    acc = ACC.get(d.get("district"), ACC["Southside"])
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    dr.rounded_rectangle((0, 0, W - 1, H - 1), 26, fill=CREAM, outline=INK, width=5)
    dr.rounded_rectangle((5, 5, W - 6, 34), 20, fill=acc); dr.rectangle((5, 22, W - 6, 34), fill=acc)
    dr.text((W / 2, 72), "THE CROSSTOWN HERALD", font=_f(46, "ExtraBold"), fill=INK, anchor="mm")
    now = d.get("now") or d["week"]
    dr.text((48, 74), f"Week {now} of {d['weeks']}" if d.get("weeks") else f"Week {now}", font=_f(26), fill=MUTE, anchor="lm")
    dr.text((W - 48, 74), f"{d.get('district', 'Crosstown')} edition", font=_f(26), fill=MUTE, anchor="rm")
    dr.line((48, 106, W - 48, 106), fill=INK, width=4); dr.line((48, 114, W - 48, 114), fill=INK, width=1)
    # 1. who you became
    who1 = d.get("reader")                                   # 0.8.1: with more than one person at the table every page has its reader's name
    two = d.get("headline")                                 # 0.7.18, Finish My Season: the page prints a second time, about you
    if two:
        fh, lh, _ = _fit(dr, two, W - 200, 60, 48, 34, "ExtraBold")
        dr.text((W / 2, 148), " ".join(lh), font=fh, fill=RED, anchor="mm")
        dr.text((W / 2, 190), d.get("under") or "", font=_f(28), fill=MUTE, anchor="mm")
    else:
        dr.text((W / 2, 146), (f"{who1.upper()} WON, AND THIS IS WHO {who1.upper()} BECAME" if d.get("you_won") else f"HOW {who1.upper()}'S STORY CAME OUT") if who1 else
                "YOU WON, AND THIS IS WHO YOU BECAME" if d.get("you_won") else "HOW YOUR STORY CAME OUT", font=_f(26, "ExtraBold"), fill=RED, anchor="mm")
    f, ls, st = _fit(dr, d["shape"], W - 200, 70 if two else 92, 60 if two else 84, 40 if two else 48, "ExtraBold")
    dr.text((W / 2, 246 if two else 208), " ".join(ls), font=f, fill=INK, anchor="mm")
    _block(dr, (170, 284 if two else 262), d["shape_line"], W - 340, 84 if two else 104, 34 if two else 38, 26 if two else 28, MUTE, "SemiBoldItalic", True)
    # 2. your people and your dream
    x0, y0, x1, y1 = 48, 380, 1130, 868
    dr.rounded_rectangle((x0, y0, x1, y1), 18, fill=PAPER, outline=LINE, width=3)
    rows = [x for x in [d.get("dream"), d.get("story")] + list(d.get("people") or []) + [d.get("memory")] if x][:8]
    if rows:
        px = 34
        gap = 14 if len(rows) < 7 else 8
        while px > 22:                                    # one size for every row, the largest that fits them all
            f = _f(px); wr = [_wrap(dr, r, f, x1 - x0 - 92) for r in rows]
            need = sum(len(r) for r in wr) * px * 1.2 + (len(rows) - 1) * gap
            if need <= y1 - y0 - 24:
                break
            px -= 1
        f = _f(px); wr = [_wrap(dr, r, f, x1 - x0 - 92) for r in rows]
        need = sum(len(r) for r in wr) * px * 1.2 + (len(rows) - 1) * gap
        y = y0 + max(12, (y1 - y0 - need) / 2)
        for i, r in enumerate(wr):
            cy = y + px * .62
            dr.ellipse((x0 + 30, cy - 9, x0 + 48, cy + 9), fill=acc if (i == 0 and d.get("dream")) else (70, 104, 150) if (d.get("story") and i == (1 if d.get("dream") else 0)) else RED)
            for l in r:
                dr.text((x0 + 72, y), l, font=f, fill=INK); y += px * 1.2
            y += gap
    # 3. who won, and where everyone stood
    x0, x1 = 1154, W - 48
    dr.rounded_rectangle((x0, y0, x1, y1), 18, fill=PAPER, outline=LINE, width=3)
    who = ("You won" if d.get("you_won") and not who1 else f"{str(d['winner']).split()[0] if who1 else d['winner']} won") + f" in week {d['week']}" if d.get("winner") else "Nobody won this season"
    fw, _, _ = _fit(dr, who, x1 - x0 - 48, 48, 36, 24, "ExtraBold")
    dr.text((x0 + 24, y0 + 18), who, font=fw, fill=INK)
    if d.get("win_how"):
        fw, lw, _ = _fit(dr, d["win_how"], x1 - x0 - 48, 30, 26, 20)
        dr.text((x0 + 24, y0 + 62), " ".join(lw), font=fw, fill=RED)
    dn = 0
    if d.get("win_why"):                                        # a tie: why the other seat got it
        fw, lw, st = _fit(dr, d["win_why"], x1 - x0 - 48, 68, 28, 24)      # hand play: one line of 18 ran out of its box
        for n, l in enumerate(lw[:2]):
            dr.text((x0 + 24, y0 + 96 + n * 32), l, font=fw, fill=INK)
        dn = 32 * len(lw[:2])
    seats = sorted(d["seats"], key=lambda s: -s["worth"]); yy = y0 + 128 + dn; rh = (y1 - yy - 12) / max(4, len(seats))
    bw = (x1 - x0 - 52 - 36) / 4
    for k, (n, c) in enumerate(MET):
        dr.text((x0 + 26 + k * (bw + 12), y0 + 98 + dn), n, font=_f(24, "ExtraBold"), fill=tuple(int(v * .8) for v in c))
    for i, s in enumerate(seats):
        ty = yy + i * rh
        if s.get("you"):
            dr.rounded_rectangle((x0 + 10, ty, x1 - 10, ty + rh - 6), 12, fill=(255, 250, 236), outline=acc, width=3)
        dr.text((x0 + 26, ty + 6), ("You" if s.get("you") and not who1 else s["name"]), font=_f(28, "ExtraBold"), fill=INK)
        dr.text((x1 - 26, ty + 6), _usd(s['worth']), font=_f(28, "ExtraBold"), fill=INK, anchor="ra")
        nw = dr.textlength("You" if s.get("you") and not who1 else s["name"], font=_f(28, "ExtraBold"))
        room = x1 - 40 - dr.textlength(_usd(s['worth']), font=_f(28, "ExtraBold")) - (x0 + 40 + nw)
        if s.get("job") and dr.textlength(s["job"], font=_f(24)) <= room:
            dr.text((x0 + 40 + nw, ty + 9), s["job"], font=_f(24), fill=MUTE)
        for k, v in enumerate(s["meters"][:4]):
            bx = x0 + 26 + k * (bw + 12); by = ty + rh - 28
            dr.rounded_rectangle((bx, by, bx + bw, by + 14), 7, fill=(214, 200, 170))
            if k == 3 and s.get("joy_keep"):                    # what the keepsakes add: lighter, and in words
                j2 = min(100, v + s["joy_keep"])
                dr.rounded_rectangle((bx, by, bx + max(14, bw * j2 / 100), by + 14), 7, fill=(148, 204, 190))
                if s.get("you"):
                    wx = x1 - 44 - dr.textlength(_usd(s['worth']), font=_f(28, "ExtraBold"))
                    dr.text((wx, ty + 11), f"Joy +{s['joy_keep']} from keepsakes", font=_f(22), fill=(12, 96, 82), anchor="ra")
            if v > 2:
                dr.rounded_rectangle((bx, by, bx + max(14, bw * min(100, v) / 100), by + 14), 7, fill=MET[k][1])
    # what you own, in words that add up
    dr.rounded_rectangle((48, 884, W - 48, 950), 14, fill=INK)
    parts = " + ".join(f"{n} ${a:,.0f}" if a >= 0 else f"{n} -${-a:,.0f}" for n, a in d.get("worth_parts") or [])
    line = (f"{who1} owns" if who1 else "You own") + " " + _usd(d['worth']) + (f"  =  {parts}" if parts else "")
    ml = str(d.get("money_line") or "")
    f = _f(30)
    while f.size > 22 and dr.textlength(line, font=f) + dr.textlength(ml, font=f) > W - 220:
        f = _f(f.size - 1)
    dr.text((78, 917), line, font=f, fill=(255, 226, 150), anchor="lm")
    if ml and dr.textlength(line, font=f) + dr.textlength(ml, font=f) <= W - 200:
        dr.text((W - 78, 917), ml, font=f, fill=CREAM, anchor="rm")
    return im                                                 # y 962 to 1090 is left free for the game's buttons


if __name__ == "__main__":
    demo = dict(week=14, weeks=24, district="Southside", shape="The Full Table",
                shape_line="There isn't enough room at your table for everyone. Somebody always brings a folding chair.",
                dream="Finish the Degree: You walked. Someone in the seats yelled your full name.",
                people=["Sam says you were the best decision of their life.", "Robin still tells the story about the school play. You were in the front row.",
                        "You and Marcus text on birthdays. Long texts.", "Ruth has a key to your place. She uses it to leave food.",
                        "Mrs. Okafor still calls to ask how you'd handle things. She's usually already handled them."],
                memory="You and Marcus have a joke about the loan that nobody else gets.", money_line="You're fine. Fine is underrated.",
                winner="Sloane Mercer", win_how="Top marks in three subjects, and a life besides.", you_won=False, worth=8812,
                worth_parts=[("cash", 3486), ("stocks", 4232), ("keepsakes", 1094)],
                seats=[dict(name="Tanner", job="Master Tech", worth=12700, meters=[98, 96, 100, 100]), dict(name="Sloane", job="Sr. Director", worth=13100, meters=[100, 96, 100, 100]),
                       dict(name="Devon", job="Partner", worth=13050, meters=[100, 90, 100, 35]), dict(name="You", you=True, job="Master Tech", worth=8812, meters=[59, 88, 100, 68], joy_keep=32)])
    paint(demo).save("/tmp/fin.png")

"""GRINDLINE 0.8: the skills, feats, character sheet and "your bonuses" pictures (Dexter, 12-22, draft for Duet).
Every paint_* returns (PIL image 1920 x 1110, hits). hits = [(x0, y0, x1, y1, token)] in picture pixels, live buttons only.
No game imports and no rules in here: the game says what is chosen, what is greyed out and why. All words come from
grindline_skills_feats.json. Nothing under 24 px on this sheet (about 21 px on a 1080 screen). Dark words on light, always."""
import json
import os
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1920, 1110
INK, MUTE, CREAM, PAPER, LINE = (38, 28, 24), (96, 78, 68), (250, 244, 228), (241, 231, 206), (196, 176, 140)
RED, GREEN, BRASS, OFF = (166, 52, 24), (16, 108, 72), (232, 178, 66), (226, 218, 202)
CAT = {"work": ((52, 112, 140), (218, 234, 242)), "money": ((160, 104, 10), (252, 236, 190)),
       "streets": ((192, 88, 24), (252, 224, 200)), "heart": ((168, 52, 96), (250, 220, 230))}
_FC = {}
OVER = []                                              # texts that did not fit their box; the test wants this empty


def load(here=None):
    with open(os.path.join(here or HERE, "grindline_skills_feats.json"), encoding="utf-8") as fh:
        return json.load(fh)


def _f(px, w="Bold"):
    if (px, w) not in _FC:
        _FC[(px, w)] = ImageFont.truetype(os.path.join(HERE, "fonts", f"Nunito-{w}.ttf"), px)
    return _FC[(px, w)]


def _wrap(dr, t, f, w):
    out, cur = [], ""
    for word in str(t).split():
        n = (cur + " " + word).strip()
        if cur and dr.textlength(n, font=f) > w:
            out.append(cur); cur = word
        else:
            cur = n
    return out + ([cur] if cur else [])


def _para(dr, x, y, t, w, h, hi=28, lo=24, fill=INK, wt="Bold", mid=False):
    """The largest size from hi down to lo whose whole text fits w x h. Never cut."""
    for px in range(hi, lo - 1, -1):
        f = _f(px, wt); ls = _wrap(dr, t, f, w); st = int(px * 1.22)
        if len(ls) * st <= h + 4:
            break
    else:
        OVER.append(str(t))
    if mid:
        y += (h - len(ls) * st) // 2
    for l in ls:
        dr.text((x, y), l, font=f, fill=fill); y += st
    return y


def _one(dr, x, y, t, w, hi, lo=24, fill=INK, wt="ExtraBold", anchor="lm"):
    px = hi
    while px > lo and dr.textlength(t, font=_f(px, wt)) > w:
        px -= 1
    if dr.textlength(t, font=_f(px, wt)) > w + 1:
        OVER.append(str(t))
    dr.text((x, y), t, font=_f(px, wt), fill=fill, anchor=anchor)


def cap_hours(R):
    n = R["weekly_hours_cap"]
    return "Counts toward your 1 extra hour a week" if n == 1 else f"Counts toward your {n} extra hours a week"


class _Sheet:
    def __init__(self, title, right=None, hover=None):
        self.im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); self.dr = ImageDraw.Draw(self.im); self.hits = []; self.hover = hover
        d = self.dr
        d.rounded_rectangle((0, 0, W - 1, H - 1), 26, fill=CREAM, outline=INK, width=5)
        d.text((52, 62), title, font=_f(50, "ExtraBold"), fill=INK, anchor="lm")
        if isinstance(right, tuple):                                     # (4, 9): where you are, as stops on the line
            n, of = right
            for i in range(of):
                cx = W - 74 - (of - 1 - i) * 40; r = 13 if i + 1 == n else 9
                if i:
                    d.line((cx - 28, 62, cx - 12, 62), fill=LINE, width=4)
                d.ellipse((cx - r, 62 - r, cx + r, 62 + r), fill=BRASS if i + 1 == n else GREEN if i + 1 < n else CREAM, outline=INK, width=3)
            d.text((W - 74 - of * 40 + 10, 62), "%d of %d" % (n, of), font=_f(28), fill=MUTE, anchor="rm")
        elif right:
            d.text((W - 52, 62), right, font=_f(30), fill=MUTE, anchor="rm")
        d.line((48, 106, W - 48, 106), fill=LINE, width=3)

    def btn(self, box, label, tok, on=True, primary=False, px=30, fill=None):
        x0, y0, x1, y1 = box; hot = on and tok == self.hover
        c = fill or ((160, 224, 190) if primary else (250, 224, 160))
        if not on:
            c = OFF
        self.dr.rounded_rectangle((x0, y0 + 4, x1, y1 + 4), 16, fill=INK if on else (170, 158, 142))
        self.dr.rounded_rectangle(box, 16, fill=tuple(min(255, v + 12) for v in c) if hot else c, outline=INK if on else (170, 158, 142), width=5 if hot else 3)
        _one(self.dr, (x0 + x1) / 2, (y0 + y1) / 2, label, x1 - x0 - 20, px, fill=INK if on else MUTE, anchor="mm")
        if on:
            self.hits.append((x0, y0, x1, y1, tok))

    def pips(self, x, y, n, of=3, r=13, col=(52, 112, 140)):
        for i in range(of):
            cx = x + i * (2 * r + 8)
            self.dr.ellipse((cx - r, y - r, cx + r, y + r), fill=col if i < n else CREAM, outline=INK, width=3)


def _cap_bar(s, x, y, w, words, have, cap, unit):
    """A weekly cap: what you have, what a week can hold."""
    d = s.dr; full = have >= cap
    d.text((x, y), words, font=_f(26), fill=INK)
    t = f"+{have} of {cap} hour{'' if cap == 1 else 's'}" if unit == "h" else f"${have} of ${cap}"
    d.text((x + w, y), t + (" · full" if full else ""), font=_f(26, "ExtraBold"), fill=GREEN if full else INK, anchor="ra")
    d.rounded_rectangle((x, y + 38, x + w, y + 54), 8, fill=(214, 200, 170))
    if have > 0 and cap:
        d.rounded_rectangle((x, y + 38, x + max(16, w * min(have, cap) / cap), y + 54), 8, fill=GREEN)


# ------------------------------------------------------------------------------------------------ 1. six skill points
def paint_skills(data, st, hover=None):
    """st: ranks {id: 0..3}, sel (id shown large at the bottom), career (its name), step (2, 3)."""
    R = data["rules"]; ranks = st.get("ranks") or {}; used = sum(ranks.values()); left = R["skill_points"] - used
    s = _Sheet(data["titles"]["skills_page"], tuple(st.get("step", (5, 9))), hover); d = s.dr
    d.text((52, 142), data["titles"]["skills_sub"], font=_f(28), fill=MUTE, anchor="lm")
    for i in range(R["skill_points"]):                                   # the points themselves, spent and left
        cx = W - 70 - (R["skill_points"] - 1 - i) * 46
        d.ellipse((cx - 17, 125, cx + 17, 159), fill=BRASS if i < left else CREAM, outline=INK if i < left else LINE, width=3)
    d.text((W - 70 - 6 * 46 + 10, 142), f"{left} left" if left else "All spent", font=_f(30, "ExtraBold"), fill=INK if left else GREEN, anchor="rm")
    sel = st.get("sel") or data["skills"][0]["id"]
    cw, rh, y0 = 902, 92, 178
    for i, k in enumerate(data["skills"]):
        x, y = 48 + (i // 7) * (cw + 20), y0 + (i % 7) * rh; n = int(ranks.get(k["id"], 0)); me = k["id"] == sel
        tok = "look:" + k["id"]
        d.rounded_rectangle((x, y, x + cw, y + rh - 8), 14, fill=(255, 250, 236) if me or tok == hover else PAPER, outline=INK if me else LINE, width=4 if me else 2)
        d.text((x + 20, y + 11), k["name"], font=_f(31, "ExtraBold"), fill=INK)
        d.text((x + 20, y + 48), k["tag"], font=_f(24, "SemiBold"), fill=MUTE)
        s.pips(x + cw - 330, y + 42, n)
        s.hits.append((x, y, x + cw - 380, y + rh - 8, tok))
        s.btn((x + cw - 196, y + 12, x + cw - 112, y + rh - 24), "-", "less:" + k["id"], on=n > 0, px=40)
        s.btn((x + cw - 100, y + 12, x + cw - 16, y + rh - 24), "+", "more:" + k["id"], on=n < R["max_skill_rank"] and left > 0, px=40)
    k = next(q for q in data["skills"] if q["id"] == sel); n = int(ranks.get(sel, 0)); y = 830
    d.rounded_rectangle((48, y, W - 48, y + 150), 16, fill=(255, 250, 236), outline=INK, width=3)
    d.text((76, y + 20), k["name"], font=_f(34, "ExtraBold"), fill=INK)
    if k.get("cap_group"):
        _para(d, 76, y + 66, f"Counts toward the ${R['weekly_cash_cap']} a week your skills and feats can save." if k["cap_group"] == "money" else cap_hours(R), 380, 80, 24, 24, MUTE, "SemiBold")
    for j in range(3):                                                   # all three ranks, so nobody has to click to find out
        yy = y + 30 + j * 45; on = j + 1 == n
        if on:
            d.rounded_rectangle((480, yy - 21, W - 64, yy + 21), 10, fill=(206, 234, 214))
        s.pips(508, yy, j + 1, r=9)
        _one(d, 600, yy, k["ranks"][j], W - 64 - 616, 28, fill=INK, wt="ExtraBold" if on else "SemiBold")
    s.btn((48, 1004, 270, 1074), "Back", "")
    s.btn((290, 1004, 750, 1074), data["titles"]["suggest"] + ": " + st.get("career_short", "my job"), "suggest", px=28)
    s.btn((770, 1004, 1030, 1074), "Clear points", "clear", on=used > 0, px=28)
    if left:
        d.text((1390, 1040), "Spend %d more" % left, font=_f(28), fill=MUTE, anchor="rm")
    s.btn((1410, 1000, W - 48, 1076), "Next: pick 2 feats", "next", on=left == 0, primary=True, px=34)
    return s.im, s.hits


# ------------------------------------------------------------------------------------------------ 2. feats (start, and each promotion)
def paint_feats(data, st, hover=None):
    """st: tab (category id), picked [ids], owned [ids], need (2 at the start, 1 on a promotion), grey {id: why},
    title, sub, step or None, can_back."""
    tab = st.get("tab", "work"); picked = list(st.get("picked") or []); owned = set(st.get("owned") or []); grey = st.get("grey") or {}; need = int(st.get("need", 2))
    s = _Sheet(st.get("title") or data["titles"]["promotion_page" if need == 1 else "feats_page"], tuple(st["step"]) if st.get("step") else None, hover); d = s.dr
    d.text((52, 142), st.get("sub") or data["titles"]["promotion_sub" if need == 1 else "feats_sub"], font=_f(28), fill=MUTE, anchor="lm")
    tw = (W - 96 - 3 * 14) / 4
    for i, c in enumerate(data["categories"]):
        dark, light = CAT[c["id"]]; x = 48 + i * (tw + 14); on = c["id"] == tab; tok = "tab:" + c["id"]
        d.rounded_rectangle((x, 172, x + tw, 236), 16, fill=light if on or tok == hover else PAPER, outline=INK if on else LINE, width=5 if on else 3)
        cnt = sum(1 for f in data["feats"] if f["cat"] == c["id"] and f["id"] in picked)
        d.text((x + tw / 2, 204), c["name"] + (f"  ·  {cnt} picked" if cnt else ""), font=_f(32, "ExtraBold"), fill=INK, anchor="mm")
        s.hits.append((x, 172, x + tw, 236, tok))
    dark, light = CAT[tab]; cw = (W - 96 - 3 * 18) / 4; ch = 302
    for i, f in enumerate([q for q in data["feats"] if q["cat"] == tab]):
        x, y = 48 + (i % 4) * (cw + 18), 254 + (i // 4) * (ch + 16); fid = f["id"]; tok = "feat:" + fid
        have, on, why = fid in owned, fid in picked, grey.get(fid)
        live = not have                                                # Gandor v2: a greyed feat may still be picked. The card says what it won't give
        d.rounded_rectangle((x, y, x + cw, y + ch), 18, fill=(255, 250, 236) if on or (live and tok == hover) else OFF if (have or why) else PAPER, outline=INK if on or (live and tok == hover) else LINE, width=6 if on else 3)
        d.rounded_rectangle((x + 10, y + 10, x + cw - 10, y + 70), 12, fill=OFF if (have or why) else light)
        _one(d, x + 26, y + 40, f["name"], cw - 52 - (44 if on else 0), 34, 26)
        if on:                                                            # a tick, drawn
            d.ellipse((x + cw - 62, y + 18, x + cw - 20, y + 60), fill=GREEN); d.line((x + cw - 52, y + 40, x + cw - 44, y + 48, x + cw - 30, y + 30), fill=CREAM, width=6)
        _para(d, x + 26, y + 88, f["text"], cw - 52, 150, 31, 25, INK if live else MUTE)
        foot = "You have this" if have else why if why else {"hours": cap_hours(data["rules"]), "money": f"Counts toward your ${data['rules']['weekly_cash_cap']} a week"}.get(f.get("cap_group"))
        if foot:
            _para(d, x + 26, y + ch - 76, foot, cw - 52, 60, 25, 24, RED if why else GREEN if have else MUTE, "Bold" if why or have else "SemiBold", mid=True)
        if live and (on or len(picked) < need or need == 1):
            s.hits.append((x, y, x + cw, y + ch, tok))
    y = 906; nm = {f["id"]: f for f in data["feats"]}
    d.text((52, y + 36), "Your picks" if need > 1 else "Your pick", font=_f(30, "ExtraBold"), fill=INK, anchor="lm")
    for i in range(need):                                                 # what you have picked stays in sight on every tab
        x = 230 + i * 440; box = (x, y + 4, x + 424, y + 70)
        if i < len(picked):
            f = nm[picked[i]]; d.rounded_rectangle(box, 14, fill=CAT[f["cat"]][1], outline=INK, width=3)
            _one(d, x + 20, y + 37, f["name"], 330, 30)
            d.text((x + 404, y + 37), "Remove", font=_f(24), fill=RED, anchor="rm"); s.hits.append((*box, "feat:" + f["id"]))
        else:
            d.rounded_rectangle(box, 14, fill=CREAM, outline=LINE, width=3); d.text((x + 212, y + 37), "Empty", font=_f(28), fill=MUTE, anchor="mm")
    if need > 1 and len(picked) >= need:
        d.text((230 + need * 440 + 10, y + 37), "Remove one to change it.", font=_f(26), fill=MUTE, anchor="lm")
    if st.get("can_back", True):
        s.btn((48, 1004, 270, 1074), "Back", "")
    s.btn((1410, 1000, W - 48, 1076), st.get("go") or ("Next: your bag" if need > 1 else "Take this feat"), "next", on=len(picked) == need, primary=True, px=34)
    return s.im, s.hits


# ------------------------------------------------------------------------------------------------ 3. the character sheet, in play
def paint_sheet(data, st, hover=None):
    """st: name, career, path, job, tier, xp_line, week_line, passive, ability_state ("ready"|"used"|"no"), ability_why,
    ranks, feats [(id, state)], state "on" | "ready" | "used" + when, hours_have, cash_have, all_skills (bool)."""
    s = _Sheet(st["name"], st["week_line"], hover); d = s.dr
    d.text((52, 142), f"{st['career']}  ·  {st['job']}  ·  {st['xp_line']}", font=_f(30), fill=MUTE, anchor="lm")
    a = next(q for q in data["abilities"] if q["path"] == st["path"]); ready = st["ability_state"] == "ready"
    d.rounded_rectangle((48, 172, W - 48, 336), 18, fill=(255, 240, 200) if ready else OFF, outline=INK, width=4)
    d.text((76, 190), "Once a week" + (f"  ·  takes {a['cost_hours']} hours" if a["cost_hours"] else "  ·  takes no time"), font=_f(26), fill=MUTE)
    d.text((76, 224), a["name"], font=_f(42, "ExtraBold"), fill=INK)
    _para(d, 76, 284, a["text"], 1330, 44, 30, 24)
    if ready:
        s.btn((1470, 204, W - 80, 300), a["button"], "use_ability", primary=True, px=36)
    else:
        _para(d, 1450, 196, st.get("ability_why") or "Used. Ready again on Monday.", 380, 116, 30, 25, INK, mid=True)
    d.text((52, 366), "Your job also gives you:", font=_f(26), fill=MUTE, anchor="lm")
    _one(d, 52 + d.textlength("Your job also gives you:", font=_f(26)) + 14, 366, st["passive"], 1450, 28, wt="Bold")
    # skills, left
    ranks = st.get("ranks") or {}; show = [k for k in data["skills"] if ranks.get(k["id"])]; x0, x1, y0, y1 = 48, 950, 394, 976
    d.rounded_rectangle((x0, y0, x1, y1), 18, fill=PAPER, outline=LINE, width=3)
    d.text((x0 + 24, y0 + 34), "Skills", font=_f(34, "ExtraBold"), fill=INK, anchor="lm")
    s.btn((x1 - 270, y0 + 10, x1 - 18, y0 + 58), "Show all 14" if not st.get("all_skills") else "Show mine", "all_skills", px=26)
    if st.get("all_skills"):
        cw = (x1 - x0 - 48) / 2
        for i, k in enumerate(data["skills"]):
            x, y = x0 + 24 + (i // 7) * cw, y0 + 76 + (i % 7) * 57; n = ranks.get(k["id"], 0)
            d.text((x, y + 26), k["name"], font=_f(28, "ExtraBold" if n else "SemiBold"), fill=INK if n else MUTE, anchor="lm"); s.pips(x + cw - 110, y + 26, n, r=11)
    else:
        rh = min(124, (y1 - y0 - 82) / max(1, len(show))); big = rh > 100
        for i, k in enumerate(show):
            y = y0 + 74 + i * rh; n = ranks[k["id"]]
            if i:
                d.line((x0 + 24, y, x1 - 24, y), fill=LINE, width=2)
            s.pips(x0 + 40, y + (30 if big else rh / 2), n, r=11)
            d.text((x0 + 134, y + (30 if big else rh / 2)), k["name"], font=_f(30 if big else 27, "ExtraBold"), fill=INK, anchor="lm")
            nx = d.textlength(k["name"], font=_f(27, "ExtraBold"))
            if big:
                _para(d, x0 + 134, y + 48, k["ranks"][n - 1], x1 - x0 - 160, rh - 50, 27, 24, INK, "SemiBold")
            else:
                _para(d, x0 + 150 + nx, y + 4, k["ranks"][n - 1], x1 - x0 - 176 - nx, rh - 6, 25, 24, INK, "SemiBold", mid=True)
    # feats, right
    x0, x1 = 970, W - 48; nm = {f["id"]: f for f in data["feats"]}; fs = st.get("feats") or []
    d.rounded_rectangle((x0, y0, x1, y1), 18, fill=PAPER, outline=LINE, width=3)
    d.text((x0 + 24, y0 + 34), "Feats", font=_f(34, "ExtraBold"), fill=INK, anchor="lm")
    if st.get("next_feat"):
        d.text((x1 - 24, y0 + 34), st["next_feat"], font=_f(26), fill=MUTE, anchor="rm")
    n = len(fs); two = n > 4; rows = (n + 1) // 2 if two else n
    cw = (x1 - x0 - 48 - (16 if two else 0)) / (2 if two else 1); rh = (y1 - y0 - 82) / max(rows, 4 if two else 3)
    for i, (fid, state) in enumerate(fs):
        f = nm[fid]; x = x0 + 24 + (i % 2) * (cw + 16) if two else x0 + 24; y = y0 + 72 + (i // 2 if two else i) * rh; used = state.startswith("used")
        d.rounded_rectangle((x, y, x + cw, y + rh - 8), 12, fill=OFF if used else CAT[f["cat"]][1], outline=LINE, width=2)
        tag = "" if state == "on" else "Ready" if state == "ready" else state[5:] or "Used"      # "used:Week 33" says when it is back
        tw2 = d.textlength(tag, font=_f(24, "ExtraBold")) + 14 if tag else 0
        _one(d, x + 14, y + 23, f["name"], cw - 28 - tw2, 28, 24)
        if tag:
            d.text((x + cw - 14, y + 23), tag, font=_f(24, "ExtraBold"), fill=GREEN if state == "ready" else MUTE, anchor="rm")
        _para(d, x + 14, y + 42, f["text"], cw - 28, rh - 54, 27, 24, INK, "SemiBold", mid=False)
    if not fs:
        d.text(((x0 + x1) / 2, (y0 + y1) / 2), "None yet", font=_f(30), fill=MUTE, anchor="mm")
    # the two caps, always in sight
    R = data["rules"]
    _cap_bar(s, 60, 1008, 640, "Extra hours a week", st.get("hours_have", 0), R["weekly_hours_cap"], "h")
    _cap_bar(s, 740, 1008, 640, "Extra money a week", st.get("cash_have", 0), R["weekly_cash_cap"], "$")
    s.btn((1500, 1004, W - 48, 1076), "Close", "", px=34)
    return s.im, s.hits


# ------------------------------------------------------------------------------------------------ the two pages as one flow
class Flow:
    """Creation (skills, then 2 feats) or a promotion (1 feat). No window in here: click(token) -> None, "back" or "done".
    grey(picked, tab) -> {feat id: why} is the game's own rule for wasted picks; leave it out and nothing is grey."""

    def __init__(self, data, path, need=2, owned=(), title=None, sub=None, go=None, grey=None):
        self.data, self.path, self.need, self.owned = data, path, need, list(owned)
        self.page = "skills" if need > 1 else "feats"; self.promo = need == 1
        self.ranks, self.sel, self.tab, self.picked = {}, data["skills"][0]["id"], "work", []
        self.title, self.sub, self.go, self.grey = title, sub, go, grey

    def paint(self, hover=None):
        if self.page == "skills":
            return paint_skills(self.data, dict(ranks=self.ranks, sel=self.sel, career_short=SHORT.get(self.path, "my job")), hover)
        return paint_feats(self.data, dict(tab=self.tab, picked=self.picked, owned=self.owned, need=self.need, step=None if self.promo else (3, 3), title=self.title,
                                           sub=self.sub, go=self.go, can_back=not self.promo, grey=self.grey(self.picked, self.tab) if self.grey else {}), hover)

    def click(self, tok):
        R = self.data["rules"]; kind, _, i = tok.partition(":"); used = sum(self.ranks.values())
        if self.page == "skills":
            if kind in ("look", "more", "less"):
                self.sel = i
            if kind == "more" and used < R["skill_points"] and self.ranks.get(i, 0) < R["max_skill_rank"]:
                self.ranks[i] = self.ranks.get(i, 0) + 1
            elif kind == "less" and self.ranks.get(i, 0) > 0:
                self.ranks[i] -= 1
                if not self.ranks[i]:
                    del self.ranks[i]
            elif tok == "suggest":
                self.ranks = dict(self.data["starter_packs"].get(self.path) or {}); self.sel = max(self.ranks, key=self.ranks.get)
            elif tok == "clear":
                self.ranks = {}
            elif tok == "next" and used == R["skill_points"]:
                self.page = "feats"
            elif tok == "":
                return "back"
            return None
        if kind == "tab":
            self.tab = i
        elif kind == "feat" and i not in self.owned:
            if i in self.picked:
                self.picked.remove(i)
            elif self.need == 1:
                self.picked = [i]
            elif len(self.picked) < self.need:
                self.picked.append(i)
        elif tok == "next" and len(self.picked) == self.need:
            return "done"
        elif tok == "" and not self.promo:
            self.page = "skills"
        return None


SHORT = {"corporate": "Corporate", "tech": "Tech", "trades": "Trades", "healthcare": "Healthcare", "creator": "Creator",
         "finance": "Finance", "hospitality": "Hospitality", "entrepreneur": "Entrepreneur"}


# ------------------------------------------------------------------------------------------------ 4. what helps this roll
def bonus_strip(parts, target, die=20, own=False, helps=None, hover=None, w=1100):
    """The strip for the dice window. parts [(name, +n)], target = the number the total must reach.
    helps [(label, token)]: things that are ready and can still help this roll. Returns (image w x h, hits)."""
    tot = sum(n for _, n in parts); need = max(1, min(die + 1, target - tot)); rows = (len(parts) + 1) // 2
    h = 200 + max(1, rows) * 44 + (82 if helps else 0)
    s = _Sheet.__new__(_Sheet); s.im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); s.dr = ImageDraw.Draw(s.im); s.hits = []; s.hover = hover; d = s.dr
    d.rounded_rectangle((0, 0, w - 1, h - 1), 20, fill=CREAM, outline=INK, width=4)
    can = need <= die; n_in = die + 1 - need
    d.text((28, 58), ("Roll %d or more" % need) if can and need > 1 else "Any roll will do" if can else "No roll is enough today", font=_f(50, "ExtraBold"), fill=INK if can else RED, anchor="lm")
    if can and need > 1:
        d.text((w - 28, 58), f"{n_in} in {die}", font=_f(40, "ExtraBold"), fill=GREEN if n_in * 2 >= die else RED, anchor="rm")
    d.text((28, 112), f"You need {target}. You bring +{tot}." if tot else f"You need {target}. Nothing helps this roll yet.", font=_f(28), fill=MUTE, anchor="lm")
    d.line((28, 138, w - 28, 138), fill=LINE, width=2)
    cw = (w - 56) / 2
    for i, (nm, n) in enumerate(parts):
        x, y = 28 + (i % 2) * cw, 168 + (i // 2) * 44
        d.text((x + 58, y), ("+%d" % n) if n >= 0 else str(n), font=_f(30, "ExtraBold"), fill=GREEN if n >= 0 else RED, anchor="rm"); _one(d, x + 74, y, nm, cw - 96, 28, wt="Bold")
    y = 154 + max(1, rows) * 44
    if helps:
        bw = min(420, (w - 56 - 16 * (len(helps) - 1)) / len(helps))
        for i, (lab, tok) in enumerate(helps):
            s.btn((28 + i * (bw + 16), y + 2, 28 + i * (bw + 16) + bw, y + 62), lab, tok, px=28)
        y += 82
    if own:
        d.text((28, y + 14), "Your own die: press the number on the die. We add the rest.", font=_f(25, "SemiBold"), fill=INK, anchor="lm")
    else:
        d.text((28, y + 14), "Everything above is already counted.", font=_f(25, "SemiBold"), fill=MUTE, anchor="lm")
    return s.im, s.hits

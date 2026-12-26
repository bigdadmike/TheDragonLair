"""GRINDLINE 0.7.17: two windows a player opens most, in large print.

Goals (was Standings): the five ways to win, each with a picture and what it still needs, checked off as it is met.
A second tab shows everyone at the table.
Stats (was the Stat Sheet): the four meters, the next job, your money piece by piece, your things, and your last cards.
The old windows printed "T2", "Bankroll 7", "+4 wk" and 15 px lines. These say the same facts in words.
Only looks: no rule, no dice, nothing in a save."""
import os
import sys

from ursina import Button, Entity, Func, Text, camera, color

import grindline_hand_card as HC

_G = {}
_ST = {"root": None, "tab": "me", "tex": {}, "checks": {}, "stats": None}
HERE = os.path.dirname(os.path.abspath(__file__))
K = 2
INK, GOOD, BAD, SOFT, AMBER = (42, 32, 38), (16, 104, 84), (170, 28, 62), (92, 78, 74), (140, 82, 16)
CARD, CARD2, LINE = (255, 252, 243), (250, 242, 226), (214, 186, 140)
WINS = (("early_retirement", "Early Retirement"), ("corner_office", "Corner Office"), ("polymath", "Polymath"),
        ("four_meter", "Four-Meter Finish"), ("market_singularity", "Market Singularity"))
HOMES = {1: "a Midtown Studio or better", 2: "a Northgate Condo or better", 3: "the Harborline Loft"}


def _g(k, d=None):
    return _G.get(k, d)


def T():
    return sys.modules["grindline_ui0717_table"]


def _f(sz, bold=True):
    return _g("_load_ui_font")(int(round(sz * K)), bold=bold)


def _m(n):
    n = float(n or 0)
    return ("-" if n < 0 else "") + f"${abs(int(n)):,}"


class Page:
    """A sheet painted in 1080p pixels."""

    def __init__(self, w, h):
        from PIL import Image, ImageDraw
        self.w, self.h = w, h
        self.im = Image.new("RGBA", (w * K, h * K), (253, 247, 233, 0))
        self.d = ImageDraw.Draw(self.im)

    def box(self, x, y, w, h, fill=CARD, line=LINE, r=14, lw=2):
        self.d.rounded_rectangle([x * K, y * K, (x + w) * K, (y + h) * K], r * K, fill=fill, outline=line, width=lw * K)

    def wid(self, s, sz, bold=True):
        return self.d.textlength(str(s), font=_f(sz, bold)) / K

    def txt(self, s, x, y, sz=22, col=INK, bold=True, right=None, room=None, low=18, mid=False):
        """Text with its top at y. `room` makes it smaller, down to `low`, and then shortens it at a word."""
        s = str(s)
        while room and sz > low and self.wid(s, sz, bold) > room:
            sz -= 1
        if room and self.wid(s, sz, bold) > room:
            ws = s.split()
            while len(ws) > 1 and self.wid(" ".join(ws) + "...", sz, bold) > room:
                ws.pop()
            s = " ".join(ws).rstrip(",.;") + "..."
            _ST["checks"]["shortened"] = _ST["checks"].get("shortened", 0) + 1
        w = self.wid(s, sz, bold)
        xx = right - w if right is not None else (x - w / 2 if mid else x)
        self.d.text((xx * K, y * K), s, font=_f(sz, bold), fill=col)
        return w

    def bar(self, x, y, w, h, frac, col, need=None):
        d = self.d
        d.rounded_rectangle([x * K, y * K, (x + w) * K, (y + h) * K], h / 2 * K, fill=(226, 218, 206), outline=INK, width=2 * K)
        fx = w * max(0.0, min(1.0, frac))
        if fx > h:
            d.rounded_rectangle([x * K, y * K, (x + fx) * K, (y + h) * K], h / 2 * K, fill=col, outline=INK, width=2 * K)
        elif fx > 2:
            d.ellipse([x * K, y * K, (x + h) * K, (y + h) * K], fill=col, outline=INK, width=2 * K)
        if need is not None:
            nx = x + w * max(0.02, min(0.98, need))
            d.line([nx * K, (y - 5) * K, nx * K, (y + h + 5) * K], fill=INK, width=4 * K)
            d.polygon([(nx * K, (y - 7) * K), ((nx + 15) * K, (y - 1) * K), (nx * K, (y + 6) * K)], fill=(255, 196, 40), outline=INK)

    def pic(self, rel, x, y, s, fade=False):
        from PIL import Image
        p = os.path.join(HERE, "art", rel)
        if not os.path.isfile(p):
            return False
        im = Image.open(p).convert("RGBA")
        k = s * K / max(im.size)
        im = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.LANCZOS)
        if fade:
            im.putalpha(im.split()[3].point(lambda v: v // 3))
        self.im.alpha_composite(im, (int(x * K + (s * K - im.width) / 2), int(y * K + (s * K - im.height) / 2)))
        return True

    def tick(self, x, y, on):
        """A green tick for what is met, an empty ring for what is not."""
        d = self.d
        d.ellipse([x * K, y * K, (x + 20) * K, (y + 20) * K], fill=(86, 186, 116) if on else (255, 252, 243), outline=INK if on else (150, 130, 110), width=2 * K)
        if on:
            d.line([((x + 5) * K, (y + 10) * K), ((x + 9) * K, (y + 14) * K), ((x + 15) * K, (y + 6) * K)], fill=(255, 255, 255), width=3 * K, joint="curve")


# ------------------------------------------------------------------------------------------------ facts
def _me():
    return _g("gp").PLAY.get("me")


def _seat(name):
    ls = _g("LATEST_STATE")
    return next((q for q in ls.get("players") or [] if (name == "You" and getattr(q, "human", False)) or q.name == name or q.name.split()[0] == name), None)


def needs(p):
    """What each of the five wins asks for: [(words, met)], from the same table the game judges by."""
    ls, gp = _g("LATEST_STATE"), _g("gp")
    data, prices, deeds = ls["data"], ls["prices"], ls["deeds_by_id"]
    wc, m, div = data["win_conditions"], p.meters(data, prices, deeds), gp.TUNE.get("bankdiv", 100)
    worth, wk = p.net_worth(prices, deeds), int(ls.get("week") or 1)
    bad = p.count_burnout_hangry()

    def money(marks):
        return f"Worth {_m(worth)} of {_m(marks * div)}", m["bankroll"] >= marks

    def upto(name, have, want):
        return f"{name} {int(have)} of {int(want)}", have >= want

    def joy(want):
        """0.8.0 fix (hand play, week 20): a home sets how high Joy can go, and nothing on the way to a win said so."""
        words, met = upto("Joy", m["joy"], want)
        rl = gp.RL.on()
        top = int(m["joy"]) + int(rl.room(p, "joy")) if rl is not None else 100
        return (f"{words}. This home stops it at {top}: move up", met) if not met and top < int(want) else (words, met)
    clean = ("no Burnout or Hangry cards", bad <= 0)
    er, co, pm, ms, fm = wc["early_retirement"], wc["corner_office"], wc["polymath"], wc["market_singularity"], wc.get("four_meter") or {}
    t = wc["standard_target"]
    mk = gp.R17.get("market") if getattr(gp, "R17", None) is not None else None
    liquid = p.cash + p.portfolio_value(prices) + (mk.net_worth(p) if mk is not None else 0)
    out = {"four_meter": [money(t), upto("Clout", m["clout"], t), upto("Credentials", m["credentials"], t), joy(t)]
           + ([clean, ("no debt", p.debt <= 0)] if fm.get("clean_required") else []),
           "early_retirement": [money(er["bankroll"]), joy(er["joy"]), ("own the Harborline Loft", bool(p.loft_owned)), ("no debt", p.debt <= er["max_debt"])],
           "corner_office": [upto("Tier", p.tier, co["min_tier"]), upto("Clout", m["clout"], co["clout"]), money(co["bankroll"]), joy(co.get("min_joy", 0)),
                             (HOMES.get(co.get("min_housing_idx", 0), "a home"), p.housing_idx >= co.get("min_housing_idx", 0)),
                             (f"by week {co['max_week']}", wk <= co["max_week"])],
           "polymath": [upto("Credentials", m["credentials"], pm["credentials"]), upto("Study tracks", len(p.completed_tracks), pm["min_tracks"]),
                        *([upto("Tier", p.tier, pm["min_tier"])] if pm.get("min_tier") else []), money(pm.get("min_bankroll", 0)), joy(pm["joy"]), clean],
           "market_singularity": [(f"Worth {_m(worth)} of {_m(ms['net_worth'])}", m["net_worth"] >= ms["net_worth"]),
                                  upto("Different shares or funds", sum(1 for q in p.portfolio.values() if q > 0), ms["min_tickers_held"]),
                                  ("then a good week on the Exchange" if gp.R17 is not None else "a boom week", int((gp.PLAY or {}).get("market_swing", 6) or 6) >= 10)]}
    if er.get("min_liquid_after_loft"):
        out["early_retirement"].append((f"{_m(er['min_liquid_after_loft'])} in cash, shares and 401k", liquid >= er["min_liquid_after_loft"]))
    if p.fired_count or p.evicted_count:
        out["corner_office"].append(("never fired, never evicted", False))
    if co["max_week"] >= 999:
        out["corner_office"] = [x for x in out["corner_office"] if not x[0].startswith("by week")]
    return out


def _race(p):
    import grindline076
    ls, gp = _g("LATEST_STATE"), _g("gp")
    return grindline076.race(p, ls["data"], ls["prices"], ls["deeds_by_id"], int(ls.get("week") or 1), int((gp.PLAY or {}).get("market_swing", 6) or 6))


# ------------------------------------------------------------------------------------------------ painting: goals
def paint_goals(w=1660, h=770):
    p = _me()
    pg = Page(w, h)
    race, need = _race(p)["paths"], needs(p)
    order = sorted(WINS, key=lambda x: (race[x[0]]["closed"], -race[x[0]]["pct"]))
    fin = _g("gp").R17.get("finish") if getattr(_g("gp"), "R17", None) is not None else None
    top = 0
    if fin is not None and fin.on:                                         # 0.7.18: the season is won
        top = 42
        pg.txt(fin.w["goals_page"], 20, 2, 28)
    else:                                                                   # 0.8.0 step 3 (NetRunner, Shakespeare): what holding on asks
        gp, on = _g("gp"), None
        bk, on = gp.R17.get("brink") if getattr(gp, "R17", None) is not None else None, dict((gp.PLAY or {}).get("brink") or {})
        who = next((n for n in on if n == getattr(p, "name", "?")), None) or next(iter(on), None)
        slack = int(getattr(bk, "slack", 0) or 0)
        if who and slack:
            top = 42
            pg.txt(f"{'You are' if who == getattr(p, 'name', '?') else who.split()[0] + ' is'} On the Brink. Each meter may slip {slack} points now and still count.", 20, 4, 26, room=w - 40)
    rh = (h - 4 - top) / 5.0
    for i, (k, name) in enumerate(order):
        y, r = top + i * rh, race[k]
        pg.box(1, y + 2, w - 3, rh - 12, fill=(255, 240, 196) if i == 0 and not r["closed"] else CARD if i % 2 else CARD2)
        pg.pic(f"ui_076/win_{k}.png", 18, y + 20, 96, fade=r["closed"])
        pg.txt(name, 134, y + 12, 30, room=420)
        if r["closed"]:
            pg.txt("Too late for this one now", 134 + pg.wid(name, 30) + 18, y + 16, 26, BAD, False)
        elif i == 0:
            pg.txt("your closest", 134 + pg.wid(name, 30) + 18, y + 16, 26, AMBER)
        pg.bar(w - 420, y + 21, 300, 24, r["pct"] / 100.0, (201, 146, 40))
        pg.txt(f"{r['pct']}%", 0, y + 14, 28, right=w - 26)
        x, yy = 134, y + 54
        for words, met in need[k]:
            ww = pg.wid(words, 26, met) + 26 + 26
            if x + ww > w - 20:
                x, yy = 134, yy + 36
            pg.tick(x, yy + 7, met)
            pg.txt(words, x + 28, yy, 26, GOOD if met else INK, met)
            x += ww
        _ST["checks"]["goal_lines_out"] = max(_ST["checks"].get("goal_lines_out", 0), yy + 32 - (y + rh - 10))
    return pg.im


COLS = (("Player", 90, 0), ("Job", 300, 0), ("Worth", 700, 1), ("Clout", 800, 1), ("Credentials", 950, 1), ("Joy", 1030, 1), ("Closest goal", 1066, 0))


def paint_table(w=1480, h=760):
    ls, gp = _g("LATEST_STATE"), _g("gp")
    pg = Page(w, h)
    data, prices, deeds = ls["data"], ls["prices"], ls["deeds_by_id"]
    seats = list(ls.get("players") or [])[:6]
    rows = []
    for q in seats:
        r = _race(q)
        rows.append((q, r["paths"][r["best"]]["pct"], dict(WINS)[r["best"]]))
    rows.sort(key=lambda x: -x[1])
    for name, x, right in COLS:
        pg.txt(name, x, 6, 22, SOFT, right=x if right else None)
    rh = min(112, (h - 46) / max(1, len(rows)))
    _ST["checks"]["table_rows"] = len(rows)
    brink = dict((gp.PLAY or {}).get("brink") or {})
    g076 = getattr(gp, "G076", None)
    for i, (q, pct, goal) in enumerate(rows):
        y, me = 44 + i * rh, bool(getattr(q, "human", False))
        m = q.meters(data, prices, deeds)
        c = y + rh / 2 - 6
        pg.box(1, y, w - 3, rh - 10, fill=(255, 240, 196) if me else CARD if i % 2 else CARD2)
        nm = (str(ls.get("player_display_name") or "You").split()[0] if me else q.name.split()[0])
        one = getattr(q, "person", False) and (gp.PLAY or {}).get("table") is not None          # 0.8.1: somebody at this table, not a rival
        u81 = sys.modules.get("grindline_ui081")
        if one or not (not me and pg.pic(f"ui_076/portrait_{nm.lower()}.png", 14, c - 30, 60)):
            col = u81.RGB.get(u81._ST["where"].get(q.name), (56, 160, 230)) if one and u81 is not None else {"Tanner": (228, 70, 90), "Sloane": (150, 90, 230), "Devon": (24, 160, 110)}.get(nm, (56, 160, 230))
            pg.d.ellipse([20 * K, (c - 24) * K, 68 * K, (c + 24) * K], fill=col, outline=INK, width=3 * K)
            pg.txt(nm[:1], 44, c - 18, 28, (255, 255, 255), mid=True)
        pg.txt(nm, 90, c - 30, 26, room=200)
        pg.txt("you" if me else "at this table" if one else "rival", 90, c + 2, 20, SOFT, False)
        pg.txt(str(q.path["titles"][q.tier - 1]), 300, c - 30, 24, room=290)
        pg.txt(f"tier {q.tier}", 300, c + 2, 20, SOFT, False)
        pg.txt(_m(q.net_worth(prices, deeds)), 0, c - 30, 26, right=700)
        pg.txt(f"{_m(q.cash)} cash", 0, c + 2, 20, SOFT, False, right=700)
        for val, x in ((m["clout"], 800), (m["credentials"], 950), (m["joy"], 1030)):
            pg.txt(int(val), 0, c - 18, 26, right=x)
        pg.txt(goal, 1066, c - 34, 22, room=290)
        pg.bar(1066, c + 2, 270, 18, pct / 100.0, (201, 146, 40))
        pg.txt(f"{pct}%", 0, c - 10, 26, right=w - 24)
        note = "About to win!" if brink.get(q.name) else ""
        if not note and not me and g076 is not None and getattr(g076, "grudges", None) is not None:
            try:
                b = g076.grudges.badge(q)
                note = f"grudge: {b}" if b else ""
            except Exception:
                note = ""
        if note:
            pg.txt(note.replace("!", ""), 1066, c + 22, 18, BAD, room=300, low=16)
    return pg.im


# ------------------------------------------------------------------------------------------------ painting: stats
def paint_stats(seat, w=1480, h=700):
    ls, gp = _g("LATEST_STATE"), _g("gp")
    p, me = _seat(seat), seat == "You"
    ss = gp.stat_sheet(seat) or {}
    data, prices, deeds = ls["data"], ls["prices"], ls["deeds_by_id"]
    pg = Page(w, h)
    m, d, pt = ss.get("meters") or {}, ss.get("week_deltas") or {}, ss.get("promo_targets") or {}
    lw = 700
    # left: the meters and the next job
    pg.box(1, 1, lw, 372)
    y = 14
    for key, lab, kind, col in (("clout", "Clout", "clout", (2, 132, 199)), ("credentials", "Credentials", "cred", (139, 92, 246)), ("joy", "Joy", "joy", (226, 70, 120))):
        v, t = int(m.get(key, 0)), pt.get(key) if key != "joy" else None
        HC.shape(pg.d, kind, 36 * K, (y + 26) * K, 38 * K, col)
        pg.txt(lab, 66, y, 24)
        a = pg.txt(f"{v}", 66 + pg.wid(lab, 24) + 14, y - 3, 28)
        ch = int(d.get(key, 0) or 0)
        if ch:
            pg.txt(f"{ch:+d} this week", 66 + pg.wid(lab, 24) + 28 + a, y + 2, 20, GOOD if ch > 0 else BAD)
        if key == "joy" and gp.RL.on() is not None:                    # Oracle, week 5: a ceiling nobody named
            top = min(100, v + int(gp.RL.on().room(p, "joy")))
            if top < 100:
                pg.txt(f"full at {top}. A better home lifts it" if top <= v else f"room up to {top} for now", 0, y + 2, 20, SOFT, False, right=lw - 18)
        if t and pt.get("next_tier"):
            pg.txt(f"next job needs {t}", 0, y + 2, 20, SOFT, False, right=lw - 18)
        pg.bar(66, y + 38, lw - 90, 20, v / 100.0, col, need=(t / 100.0) if t and pt.get("next_tier") else None)
        y += 80
    if pt.get("next_tier"):
        pg.d.line([20 * K, (y + 2) * K, (lw - 20) * K, (y + 2) * K], fill=LINE, width=2 * K)
        pg.txt(f"Next job: {pt.get('next_job', '')}", 20, y + 12, 26, AMBER, room=lw - 40)
        gate = f" It opens in week {pt['open_week']}." if pt.get("gate_locked") else ""
        short = [f"{int(pt[k]) - int(m.get(k, 0))} more {n}" for k, n in (("clout", "Clout"), ("credentials", "Credentials")) if int(pt.get(k) or 0) > int(m.get(k, 0))]
        pg.txt(("Still needs " + " and ".join(short) + "." if short else "Clout and Credentials are high enough.") + gate, 20, y + 48, 22, INK, False, room=lw - 40)
        pg.txt(f"Then an interview: roll {pt.get('interview_dc', 10)} or more on the 20-sided die.", 20, y + 80, 22, SOFT, False, room=lw - 40)
    else:
        pg.txt("This is the top job.", 20, y + 20, 26, AMBER)
    # right: the money
    rx, rw = lw + 20, w - lw - 22
    pg.box(rx, 1, rw, 372)
    pg.txt("Money", rx + 20, 12, 26, AMBER)
    mk = gp.R17.get("market") if getattr(gp, "R17", None) is not None else None
    cash, shares = float(ss.get("cash") or 0), float(p.portfolio_value(prices))
    k4 = float(mk.net_worth(p)) if mk is not None else 0.0
    debt, worth = float(ss.get("debt") or 0), float(p.net_worth(prices, deeds))
    rest = worth - cash - shares - k4 + debt
    rest = 0.0 if abs(rest) < 0.5 else rest                       # never "-$0" in red
    held = sum(1 for q in p.portfolio.values() if q)
    lines = [("Cash", cash, "")] + [("Shares and funds", shares, f"{held} kinds" if held else "none yet")] + ([("401k", k4, "money for later")] if mk is not None else []) \
        + [("Home and property", rest, str(ss.get("housing") or ""))] + ([("Owed", -debt, "")] if debt >= 1 else [])
    yy = 54
    for lab, val, note in lines:
        a = pg.txt(lab, rx + 20, yy, 24, bold=False)
        pg.txt(note, rx + 34 + a, yy + 3, 20, SOFT, False, room=rw - a - 200)
        pg.txt(_m(val), 0, yy, 26, BAD if val < 0 else INK, right=rx + rw - 22)
        yy += 42
    pg.d.line([(rx + 20) * K, (yy + 4) * K, (rx + rw - 20) * K, (yy + 4) * K], fill=INK, width=2 * K)
    pg.txt("Worth in all", rx + 20, yy + 14, 26)
    pg.txt(_m(worth), 0, yy + 10, 32, GOOD, right=rx + rw - 22)
    if held:
        names = ", ".join(f"{q} {t}" for t, q in p.portfolio.items() if q)
        pg.txt("Shares: " + names, rx + 20, yy + 62, 20, SOFT, False, room=rw - 40)
    # below: things, and the last cards
    by, bh = 392, h - 394
    pg.box(1, by, lw, bh)
    pg.txt("Your things" if me else "Their things", 20, by + 10, 26, AMBER)

    def names_of(k):
        return [x for x in ((i.get("label") or i.get("name") or i.get("id") or "") if isinstance(i, dict) else str(i) for i in ss.get(k) or []) if x]
    things = []
    sg = (getattr(p, "starter_gear_item", None) or {}).get("name")
    if sg:
        things.append(("From the start", sg))
    for k, lab in (("items", "Gear"), ("deeds", "Places you own" if me else "Places"), ("subscriptions", "Memberships")):
        n = names_of(k)
        if n:
            things.append((lab, ", ".join(x.replace("_", " ") for x in n)))
    line = str(getattr(sys.modules.get("grindline_ui076"), "_ST", {}).get("checks", {}).get("role_line") or "")
    if "unlock: " in line:
        things.append(("Next career card", line.split("unlock: ", 1)[1].rstrip(".")))
    ne = (ss.get("news_effect") or {}).get("summary") or ""
    if ne:
        things.append(("This week's news", ne))
    if not things:
        things.append(("", "Nothing yet. The Shop is in the Market."))
    yy = by + 50
    wrap = _g("wrap_to_width_0716")
    for lab, val in things[:6]:
        a = pg.txt(lab + ":", 20, yy, 22) + 10 if lab else 0
        pg.txt(val, 20 + a, yy, 22, SOFT, False, room=lw - 40 - a, low=19)
        yy += 36
    pg.box(rx, by, rw, bh)
    pg.txt("Last cards played", rx + 20, by + 10, 26, AMBER)
    yy = by + 50
    plays = list(ss.get("last_plays") or [])[-3:]
    if not plays:
        pg.txt("None yet.", rx + 20, yy, 22, SOFT, False)
    for pl in reversed(plays):
        pg.txt(f"Week {pl.get('week', '')}: {pl.get('name') or 'a card'}", rx + 20, yy, 22, room=rw - 40)
        eff = str(pl.get("effect_text") or pl.get("caption") or "")
        eff = "" if eff == "worked" else eff.replace("Cred ", "Credentials ").replace("!", "")
        cost = str(pl.get("cost") or "")
        cost = cost[:-1] + " hours" if cost.endswith("h") and cost[:-1].isdigit() else cost
        pg.txt(", ".join(x for x in (cost, eff) if x) or "done", rx + 20, yy + 30, 20, SOFT, False, room=rw - 40)
        yy += 70
    _ST["checks"]["stats_seat"] = seat
    return pg.im


# ------------------------------------------------------------------------------------------------ windows
W, H = 1.66, 0.93


def _btn(root, words, x, y, w, h, fn, primary=False, on=False):
    b = Button(text="", parent=root, model="quad", scale=(w, h), position=(x, y, -0.02), color=color.white, highlight_color=color.rgb32(255, 248, 225))
    try:
        sys.modules["grindline_bubble"].style(b, "primary" if primary or on else "normal")
    except Exception:
        b.color = color.rgb32(250, 226, 160)
    b.on_click = Func(fn)
    t = Text(words, parent=root, position=(x, y, -0.03), origin=(0, 0), scale=0.76, color=_g("INK_DARK"))
    room = w - 0.05
    if float(t.width) * 0.76 > room:
        t.scale = max(0.56, room / float(t.width))
    return b


def _shell(root, title, close, extra_h=0.0):
    fr = sys.modules["grindline_ui072"].frame_tex(W, H, 0.0)
    Entity(parent=root, model="quad", texture=fr, color=color.white if fr else color.rgb32(253, 247, 233), scale=(W, H), position=(0, 0, 0.03), unlit=True)
    Text(title, parent=root, position=(0, H * 0.5 - 0.066, -0.02), origin=(0, 0), scale=1.25, color=_g("INK_DARK"))
    ct = (_g("UI_KIT_TEX") or {}).get("v3_close")
    x = Button(text="" if ct else "X", parent=root, model="quad", texture=ct, color=color.white, highlight_color=color.rgb32(255, 236, 200), scale=(0.056, 0.056),
               position=(W * 0.5 - 0.066, H * 0.5 - 0.066, -0.03))
    x.on_click = Func(close)


def _sheet(root, im, x, y):
    from ursina import Entity as E
    e = E(parent=root, model="quad", texture=T()._tex(im), color=color.white, scale=(im.width / K / 1080.0, im.height / K / 1080.0), position=(x, y, 0.0), unlit=True)
    return e


def open_goals(tab=None):
    u2 = sys.modules["grindline_ui072"]
    u2.close_standings()
    ls = _g("LATEST_STATE")
    if _me() is None or not ls.get("prices") or not ls.get("deeds_by_id"):
        _g("show_action_toast")("Your goals show here once week 1 is under way.", 2.2)
        return
    _ST["tab"] = tab or _ST["tab"]
    root = Entity(parent=camera.ui, z=-0.13)
    u2._STATE["standings"] = root
    sh = Button(text="", parent=root, model="quad", color=color.rgba32(12, 10, 8, 170), highlight_color=color.rgba32(12, 10, 8, 170), scale=(4, 2), position=(0, 0, 0.05))
    sh.on_click = u2.close_standings
    _shell(root, "Goals: five ways to win, and you need only one" if _ST["tab"] == "me" else "Everyone at the table", u2.close_standings)
    try:
        im = paint_goals() if _ST["tab"] == "me" else paint_table()
        _sheet(root, im, 0.0, 0.006)
    except Exception as exc:
        print(f"[grindline_ui0717_pages] goals: {exc}")
        _ST["checks"]["goals_error"] = str(exc)
    y = -H * 0.5 + 0.066
    _btn(root, "My goals", -0.44, y, 0.34, 0.060, lambda: open_goals("me"), on=_ST["tab"] == "me")
    _btn(root, "Everyone", -0.08, y, 0.34, 0.060, lambda: open_goals("all"), on=_ST["tab"] != "me")
    _btn(root, "Close", 0.48, y, 0.30, 0.060, u2.close_standings)
    try:
        _g("play_sfx")("ui_click")
    except Exception:
        pass


def _wrap_stats():
    orig = _g("open_stat_sheet")
    root = _g("stat_sheet_root")
    if not callable(orig) or root is None:
        return

    def _open(seat_name="You"):
        orig(seat_name)
        try:
            if _seat(seat_name) is None:
                return
            off = T()._ST["off"]
            mine = _ST["stats"] or []
            for c in list(root.children):
                if c not in mine and not (type(c).__name__ == "Entity" and float(c.scale_x) > 2.0):
                    c.parent = off                       # the old sheet's pieces: still written to, never seen
            for e in mine:
                _g("_destroy_quiet")(e) if callable(_g("_destroy_quiet")) else None
            hold = Entity(parent=root, z=0.0)
            _ST["stats"] = [hold]
            p = _seat(seat_name)
            me = seat_name == "You"
            nm = str(_g("LATEST_STATE").get("player_display_name") or "You") if me else p.name
            sp = (_g("SPACE_BY_IDX") or {}).get(int(p.pos) % int(_g("BOARD_N", 40)), {})
            _shell(hold, f"{nm}: {p.path['titles'][p.tier - 1]}, tier {p.tier}, at {sp.get('name') or 'home'}", _g("close_stat_sheet"))
            _sheet(hold, paint_stats("You" if me else p.name), 0.0, 0.034)
            seats = [("You", "You")] + [(q.name, q.name.split()[0]) for q in _g("LATEST_STATE").get("players") or [] if not getattr(q, "human", False)][:4]
            y, bw = -H * 0.5 + 0.066, 0.21
            for i, (key, lab) in enumerate(seats):
                _btn(hold, lab, -0.64 + i * (bw + 0.02), y, bw, 0.060, lambda k=key: _g("open_stat_sheet")(k), on=(key == "You") == me and (me or key == p.name))
            _btn(hold, "Close", 0.60, y, 0.28, 0.060, _g("close_stat_sheet"))
            _ST["checks"]["stats_page"] = _ST["checks"].get("stats_page", 0) + 1
        except Exception as exc:
            print(f"[grindline_ui0717_pages] stats: {exc}")
            _ST["checks"]["stats_error"] = str(exc)
    _open.__name__ = "open_stat_sheet"
    _G["open_stat_sheet"] = _open


def install(g):
    global _G
    _G = g
    _wrap_stats()
    u2 = sys.modules.get("grindline_ui072")
    if u2 is not None:
        u2.open_standings = open_goals
    _G["open_standings"] = open_goals

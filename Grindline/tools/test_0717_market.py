#!/usr/bin/env python3
"""GRINDLINE 0.7.17: the 8 companies, the 4 funds, the 401k and Auto-Invest. Run from anywhere: python tools/test_0717_market.py
Numbers are read from Gandor's signed file, so a new signed file needs no change here."""
import contextlib, copy, io, json, os, random, sys
from types import SimpleNamespace as N
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE); os.chdir(HERE)
import grindline_play as gp, grindline_rules0717 as R
S = json.load(open("grindline_payday0718.json", encoding="utf-8"))
bad = []


def check(ok, what):
    print(("  ok   " if ok else "  FAIL ") + what)
    if not ok:
        bad.append(what)


def fresh(seed=7, family=False, mode="standard_36"):
    data = gp.load_data()
    data["meta"]["mode_id"] = mode
    r = R.Rules0717(gp, data, seed, family=family, auto=True, say=lambda *a: None)
    import grindline_market0717 as M
    mk = r.add("market", M.build(r))
    prices = {t: 1 for t in ("XTWN", "CTIX")}
    p = N(name="You", human=True, cash=1000.0, portfolio={}, subscriptions=[])
    p.weekly_food = lambda d: 60.0
    p.monthly_fixed = lambda d, n: 640.0
    q = N(name="Devon Cho", human=False, cash=500.0, portfolio={})
    mk.start_season([p, q], prices)
    return mk, prices, p, q


mk, pr, me, dev = fresh()
check(len(mk.stocks) == 8 and len(mk.funds) == 4 and len(pr) == 12, "8 companies and 4 funds, all with a price")
check(all(abs(sum(f["mix"].values()) + f["bond"] - 1) < 1e-9 for f in mk.funds.values()), "every fund adds up to 100 percent")
check(all(abs(sum(l["mix"].values()) - 1) < 1e-9 for l in mk.levels.values()), "every 401k level adds up to 100 percent")
check(dev.k401["level"] == "bold" and me.k401["level"] == S["k401"]["start_level"], "Devon is Bold, the player starts on the signed level")
wc = mk.data["win_conditions"]
check(wc["standard_target"] == S["win_marks"]["standard_36"]["standard_target"] and wc["market_singularity"]["net_worth"] == S["win_marks"]["standard_36"]["market_singularity"]["net_worth"],
      "the 36 week win marks are the signed ones")
check(fresh(mode="classic_24")[0].data["win_conditions"]["standard_target"] == 100, "24 weeks keeps its own marks")

# prices
a, b = dict(pr), dict(pr)
m2 = fresh()[0]
for w in range(1, 13):
    mk.roll(None, a, w); m2.roll(None, b, w)
check(a == b, "the same season gives the same prices")
before = dict(a); peek = dict(a); s = mk.peek_roll(None, None, peek)
check(a == before and set(peek) == set(mk.stocks), "a look ahead moves nothing and talks about companies only")
s2 = mk.roll(None, a, 13)
check(s == s2 and all(peek[k] == a[k] for k in peek), "a look ahead sees the real next Monday")
check(all(mk.reason(k) for k in mk.first), "every name has a reason")
x = dict(a); mk.news("MDLP", 0.25, a, "A story"); one = a["MDLP"]; mk.news("MDLP", 0.25, a)
check(a["MDLP"] == one > x["MDLP"], "one story moves a company once a week")
check(mk.reason("MDLP") == "A story", "and the window says which story")
x = dict(a); mk.news("XTWN", 0.25, a)
check(a == x, "news never moves a fund by itself")
keep = copy.deepcopy(S["market"]["companies"]["BECO"]["why_up"])
m3, p3, *_ = fresh(); m3.stocks["BECO"]["why_up"] = keep[:1]; m4, p4, *_ = fresh()
for w in range(1, 25):
    m3.roll(None, p3, w); m4.roll(None, p4, w)
check(p3 == p4, "changing the words never moves a price")

# the bond never falls; a Balanced account is lower after 12 weeks in some seasons, not most
low = fell = 0; ends = {k: [] for k in mk.first}
for seed in range(200):
    m, p, me_, _ = fresh(seed)
    m.shift_paid(me_, 10000, 1); start = m.balance(me_)
    for w in range(1, 37):
        was = p["CTSB"]; m.roll(None, p, w); m.sunday(me_, w, {}); fell += p["CTSB"] < was
        if w == 12:
            low += m.balance(me_) < start
    for k in ends:
        ends[k].append(p[k] / m.first[k])
check(fell == 0, "the Safe Bond never falls")
check(20 < low < 80, f"a Balanced 401k was lower after 12 weeks in {low} of 200 seasons (signed page: 46)")
mid = {k: round(1000 * sorted(v)[100]) for k, v in ends.items()}
# Gandor's own module, run the same way (600 seasons, no news): the prices here must behave like his. His page's higher table has the news in it.
want = dict(XTWN=1200, BECO=1160, MDLP=1083, CLBX=1200, CRSC=1050, TRAM=1156, HBWS=1125, NBLF=1186, SCRN=1133, CTSB=1130, BCMX=1150, CTGR=1195)
off = {k: (mid[k], want[k]) for k in want if abs(mid[k] / want[k] - 1) > (0.30 if k in ("SCRN", "CRSC", "CLBX") else 0.12)}
print("       $1,000 after 36 weeks, here:", mid)
check(not off, f"prices behave like Gandor's own module {off or ''}")

# the 401k
m, p, me, _ = fresh()
m.week_open(1, [me]); m.shift_paid(me, 600, 1)
check(me.cash == 982 and m.balance(me) == 36, "$600 of pay: $18 from you and $18 from the boss")
m.shift_paid(me, 10, 1)
check(me.cash == 981 and m.balance(me) == 38, "at least $1 each")
m.shift_paid(me, 0, 1); check(m.balance(me) == 38, "no pay, nothing goes in")
shown = m.shown(me)
total_ok = True
for w in range(1, 30):
    m.roll(None, p, w); m.week_open(w, [me]); m.shift_paid(me, 333, w); m.sunday(me, w, {}); k = me.k401
    total_ok &= m.shown(me) == shown + k["you"] + k["boss"] + k["moved"]; shown = m.shown(me)
check(total_ok, "the Sunday line adds up every week, in whole dollars")
print("      ", m.words(me))
check("$" in m.words(me) and "{" not in m.words(me), "the Sunday line has its numbers")
check(m.free_reason(me, 12) == "" and m.free_reason(me, 20) != "", "a fee before Act 4, none in it")
all_, fee, got = m.cash_out_numbers(me, 12); c = me.cash
check(fee == round(all_ * 0.1) or abs(fee - all_ * 0.1) <= 0.5, "the early fee is 1 dollar in 10")
m.event_hit(me, {"id": "ev_dental"}, 12); check(m.cash_out_numbers(me, 12)[1] == 0 and m.cash_out_numbers(me, 13)[1] > 0, "no fee in a week with a clinic bill")
m.cash_out(me, 13); check(me.cash == c + got and m.balance(me) == 0, "taking it out pays exactly what was shown")
check(fresh(family=True)[0].cash_out_numbers(me, 3)[1] == 0, "no fee at the Family Table")
m.set_level(me, "careful"); m.shift_paid(me, 1000, 20); v = m.balance(me); m.roll(None, p, 30); m.sunday(me, 30, {})
check(m.balance(me) > v, "Careful goes up")

# Auto-Invest
m, p, me, dev = fresh()
m.set_auto(me, 50); m.after_prices(1, [me, dev], p)
check(me.cash == 950 and me.auto_index["pot"] == 50 and me.portfolio["XTWN"] == 0, "Auto-Invest saves up until it can buy a whole share")
m.after_prices(2, [me], p); check(me.portfolio["XTWN"] == 1 and me.auto_index["pot"] == 100 - p["XTWN"], "then it buys the Index")
me.cash = 640; m.after_prices(4, [me], p); check(me.cash == 640 and "waited" in me.auto_index["line"], "it waits when the money is needed for this week's bills")
me.auto_index["pot"] = 30; back = m.set_auto(me, 0); check(back == 30 and me.cash == 670, "stopping hands back what was saved up")
check(m.net_worth(me) == m.shown(me), "nothing is left behind")

# the windows' menus, answered through the real desk
import grindline_desk as GD
m, p, me, dev = fresh()
me.path_id, me.gear, me.pos, me.net_worth = "tech", {}, 0, lambda *a, **k: 0
gp.R17, gp.PLAY["prices"], gp.PLAY["prices_prev"], gp.PLAY["me"] = m.r, p, dict(p), me
script, seen = [], []


def answer(prompt=""):
    menu = gp.current_menu(); seen.append(menu)
    return script.pop(0) if script else ""


m.r.ask = answer
desk = GD.Desk(m.data, say=lambda *a: None, ask=answer)
for w in range(1, 4):
    m.roll(None, p, w)
c = me.cash; script[:] = ["b2", "1", "a", "2", "s2", "m", ""]
desk.run_stocks(me, {"prices": p, "week": 3})
ids = [x["id"] for x in seen]
check(ids == ["desk_stocks", "desk_qty", "desk_stocks", "desk_auto", "desk_stocks", "desk_qty", "desk_stocks"], f"the exchange opens, buys, sets Auto-Invest and sells {ids}")
check(me.portfolio["BECO"] == 0 and c - me.cash == 5 and m._auto(me)["weekly"] == 50, "one share bought and sold costs the $5 fee")
rows = [o for o in seen[0]["options"] if o.get("category") == "buy"]
check(len(rows) == 12 and all(o["news_line"] and o["name"] and "..." not in o["button_label"] for o in rows), "12 names, each with a reason, nothing cut")
m.shift_paid(me, 2000, 3); seen.clear(); script[:] = ["3", "t", "", "t", "y", ""]; c, v = me.cash, m.shown(me)
m.desk(me, "k401", {"week": 3})
check(me.k401["level"] == "bold" and me.cash == c + v - round(v * 0.1) and m.balance(me) == 0, "the 401k window changes the level, asks before taking it out, and pays after the fee")
check([x["id"] for x in seen].count("k401_out") == 2, "No, let it grow leaves the money where it is")
gp.R17 = None

# whole seasons, and no leak into the old rules
import subprocess
for extra in ([], ["--rules-0716"]):
    out = subprocess.run([sys.executable, "grindline_play.py", "--auto", "--seed", "5"] + extra, capture_output=True, text=True, timeout=300)
    check(out.returncode == 0 and "Traceback" not in out.stderr, f"a whole season runs {'with the old rules' if extra else ''}")
import grindline_market0717 as M
ev = gp.window_text_061()["events"]
M.event_words(gp, 0.4); a1 = ev["ev_flu"]["effect_line"]; M.event_words(gp); a2 = ev["ev_flu"]["effect_line"]
check("MDLP +10%" in a1 and "MDLP +25%" in a2, "the event window tells the new number, and the old one for an old season")
print("ALL PASS" if not bad else f"{len(bad)} FAILED"); sys.exit(1 if bad else 0)

#!/usr/bin/env python3
"""0.7.12 tests: last place keeps two Payday Pack cards, Clock's GEM-207 balance (paths, win rules, Clinic,
first win week per mode), Quill's Weekly Draw and visit words, and the Jackpot Fever headline."""
import json, os, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "tools"))
os.chdir(HERE)
import grindline_play as gp
import grindline_deck as gd
import grindline_lottery as glt
import grindline_property as gpr

quiet = lambda *a, **k: None
FAILS = []


def check(name, ok, info=""):
    print(("PASS: " if ok else "FAIL: ") + name + (f"  ({info})" if info and not ok else ""))
    if not ok:
        FAILS.append(name)


def test_payday_last_place():
    data = gp.load_data()
    dk = gd.Deck(json.load(open("grindline_deck.json", encoding="utf-8")), data, 3, say=quiet, ask=quiet, auto=True)
    ps = [gp.RivalState(data["rivals"][k], data) for k in range(3)]
    for i, p in enumerate(ps):
        p.cash = 1000 * (i + 1)
    gp.PLAY.update({"players": ps, "prices": {}, "deeds_by_id": {}})
    gp.G076 = gp.G076 or object()          # the keep-two rule is part of the 0.7.6+ rules
    check("the poorest seat is last place", dk._is_last(ps[0]) and not dk._is_last(ps[2]))
    before = [len(p.deck) + len(p.discard) + len(p.hand) for p in ps]
    for p in ps:
        dk.packs(p, 3)
    after = [len(p.deck) + len(p.discard) + len(p.hand) for p in ps]
    check("last place keeps two Payday Pack cards, the others one",
          after[0] - before[0] == after[1] - before[1] + 1, f"{before} -> {after}")
    # a live human in last place is asked twice
    asked = []
    dk2 = gd.Deck(json.load(open("grindline_deck.json", encoding="utf-8")), data, 4, say=quiet,
                  ask=lambda q="": (asked.append(q), "")[1], auto=False)
    me = ps[0]
    me.human = True
    dk2.show = lambda p: p is me
    dk2.packs(me, 3)
    check("a human in last place picks a second card", any("second card" in q for q in asked), str(asked))
    gp.PLAY["players"] = []


def test_clock_078():
    b = json.load(open("grindline_078_balance.json", encoding="utf-8"))
    m = json.load(open("grindline_modes.json", encoding="utf-8"))
    std = next(x for x in m["modes"] if x["id"] == "standard_36")
    check("modes take Clock's GEM-207 bankdiv and Corner Office week",
          std["bankdiv"] == b["modes"]["standard_36"]["bankdiv"]
          and std["corner_office_max_week"] == b["modes"]["standard_36"]["corner_office_max_week"])
    r = json.load(open("grindline_076_rules.json", encoding="utf-8"))
    l1 = r["grl10_watch_list"]["lever_1_burnout_clinic"]
    check("the Clinic thresholds are Clock's", l1["monday_hand_clutter_trigger"] == 5
          and l1["sunday_untreated_burnout_hangry_threshold"]["master"] == 12)
    import balance_0711 as b11
    rows = b11.run(6, True)
    wk = [r["win_week"] for r in rows if r.get("win_week")]
    check("no win counts before week 28 in a 36-week season", all(w >= 28 for w in wk), str(wk))
    g = gp.G076
    check("Clock's per-mode first win week is loaded", (getattr(g, "min_win_week", {}) or {}).get("endless") == 19)
    tr = (gp.load_data().get("paths") or {})
    d = gp.load_data()
    import grindline076 as g76
    g76.apply_balance_077(gp, g, d)
    check("Trades pay is Clock's GEM-207 line", d["paths"]["trades"]["shift_pay"][-1] == 700,
          str(d["paths"]["trades"]["shift_pay"]))
    check("Polymath needs three tracks again", d["win_conditions"]["polymath"]["min_tracks"] == 3)


def test_lottery_words():
    lt = glt.Lottery(glt.load(HERE), 3, say=quiet, ask=quiet, auto=True)

    class P:
        def __init__(s, n):
            s.name, s.cash = n, 100
    ps = [P("You"), P("Tanner")]
    names, roz = set(), 0
    for w in range(2, 40):
        r = lt.monday(w, ps)
        if r["town_winner"]:
            names.add(r["town_winner"])
            check_once = r["town_winner"] in lt.headline(r)
        if lt.roz_line(r):
            roz += 1
    check("a stranger who wins has a name from Quill's list", len(names) >= 3 and not any("Okafor" in n for n in names),
          str(names))
    check("Roz has a line for every Monday draw", roz == 38, str(roz))
    h = json.load(open("grindline_herald.json", encoding="utf-8"))
    check("the Jackpot Fever headline is in the Herald", any(x["id"] == "news_jackpot_fever" for x in h["headlines"]))


def test_visit_words():
    data = gp.load_data()
    out = []
    pr = gpr.Property(gpr.load(HERE), seed=3, say=out.append, ask=lambda *a: "1", auto=False)
    ps = [gp.RivalState(data["rivals"][k], data) for k in range(2)]
    me, ow = ps
    me.name, me.human = "You", True
    me.cash = ow.cash = 5000
    pr._live = lambda s: s is me
    pr.week_open(6, ps)
    lot = pr.lots[0]
    pr.unlock(ow)
    pr.owner[lot["id"]] = ow
    pr.level[lot["id"]] = 1
    pr.ext.addons[lot["id"]] = ["cafe"]
    pr.ext.stop_in(me, lot, ps, {}, landed=True)
    check("a stop-in tells Quill's scene", any("Joy" in l and l.startswith("   ") for l in out[-3:]), str(out[-3:]))
    check("the Ticker gets Quill's visit line, with 'you'", any("you" in l for _, l in pr.log[-2:]), str(pr.log[-2:]))


if __name__ == "__main__":
    test_payday_last_place()
    test_clock_078()
    test_lottery_words()
    test_visit_words()
    print("ALL 0.7.12 CHECKS PASSED!" if not FAILS else f"{len(FAILS)} FAILED: {FAILS}")
    sys.exit(1 if FAILS else 0)

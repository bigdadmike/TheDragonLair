"""On the Brink (Gandor, 12-22): nobody wins without a week's warning; the last week counts at once; old rules are untouched."""
import collections, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bots_0717 as B
bad = 0
def ok(name, c, extra=""):
    global bad
    bad += not c
    print(("PASS " if c else "FAIL ") + name, extra)
folder = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
gp = B.load_engine(folder)
gp = gp or sys.modules["grindline_play"]
import grindline_brink0717 as K
log = []
_on, _off = K.Brink._on, K.Brink._off
K.Brink._on = lambda s, p, road, since, when, *a: (log.append(("on", p.name, road, s._wk, when)), _on(s, p, road, since, when, *a))[1]
K.Brink._off = lambda s, p, road, *a: (log.append(("off", p.name, road, s._wk, 0)), _off(s, p, road, *a))[1]
_sw = K.Brink.sunday_wins
def sw(s, players, prices, deeds, week, *a):
    s._wk = week
    out = _sw(s, players, prices, deeds, week, *a)
    for c in out:
        wins.append((c[3].name, c[4], week, s.last))
    return out
K.Brink.sunday_wins = sw
roads, slips, total, early = collections.Counter(), 0, 0, []
base = {"dice": "system", "path": None, "switches": {}, "folder": folder}
for mode in ("classic_24", "standard_36", "extended_48"):
    for seed in range(4000, 4008):
        log.clear(); wins = []
        B.season(seed, "careful", "thick", mode, rules="0717", **base)
        slips += sum(1 for e in log if e[0] == "off")
        for nm, road, wk, last in wins:
            total += 1; roads[road] += 1
            if wk >= last:
                continue
            warned = [e for e in log if e[0] == "on" and e[1] == nm and e[3] < wk]
            gone = [e[3] for e in log if e[0] == "off" and e[1] == nm]
            if not warned or (gone and max(gone) >= max(e[3] for e in warned)):
                early.append((mode, seed, nm, road, wk))
ok("every win before the last week was told at least a week ahead", not early and total > 0, f"{total} wins, {dict(roads)}, {slips} slips {early[:3]}")
log.clear(); wins = []
B.season(4001, "careful", "thick", "standard_36", rules="0716", **base)
ok("a season with the 0.7.16 rules never asks the new rule", not log and not wins)
# the words
w = K.R.load_json(K.FILE)
blob = str(w)
ok("every road has a line for a rival and for you", set(w["roads"]) == {"Four-Meter Finish", "Early Retirement", "Corner Office", "Polymath", "Market Singularity"} and all({"rival", "you"} <= set(v) for v in w["roads"].values()))
ok("no exclamation marks or dashes in the words", "!" not in blob and "\u2014" not in blob)
# r2: the last Sunday keeps the promise the window made (hand play: Corner Office met in week 23 of 24, held, and lost)
class Seat:
    def __init__(s, name): s.name, s.burnout_lost = name, False
    def count_clutter(s): return 0
def last_sunday(on, hit, wait=0):
    b = K.Brink.__new__(K.Brink); p = Seat("You"); b.gp = type("G", (), {"BRINK": {id(p): on} if on else {}, "check_win": staticmethod(lambda q, d, *a, **k: (hit if d == "soft" else None, {"net_worth": 22941.0, "joy": 100})), "PLAY": {}, "TRAVELLERS": None})
    b.last, b.data, b.soft, b._keeps_promise = 24, "strict", lambda: "soft", lambda: True
    return [c[4] for c in _sw(b, [p], {}, {}, 24, 0, {"market"}, [], 20, lambda q, w: wait)]
ok("last Sunday: On the Brink since week 23 and still holding wins", last_sunday(("Corner Office", 23), "Corner Office") == ["Corner Office"])
ok("last Sunday: On the Brink and slipped does not win", last_sunday(("Corner Office", 23), None) == [])
ok("last Sunday: never On the Brink gets no slack", last_sunday(None, "Corner Office") == [])
ok("last Sunday: a rival who has to wait does not win on slack", last_sunday(("Corner Office", 23), "Corner Office", 99) == [])
doc = K.R.load_json("grindline_rulings0717.json")
ok("the switch is on for new seasons and off for one saved in the first 0.7.17", doc["measured"]["brink_holds_on_the_last_sunday"]["on"] is True and doc["before_r2"]["brink_holds_on_the_last_sunday"]["on"] is False)
print("ALL PASS" if not bad else f"{bad} FAILED"); sys.exit(1 if bad else 0)

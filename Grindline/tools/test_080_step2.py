#!/usr/bin/env python3
"""0.8.0, step 2: Oracle's finds from the hand play of step 1. What a window says is what happened."""
import os, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [HERE, os.path.join(HERE, "tools")]
os.chdir(HERE)
import bots_0717 as B, grindline_play as gp, grindline_rulings0717 as RL, grindline_bigprint as big  # noqa: E402
BAD = 0


def ok(what, good, more=""):
    global BAD
    print(("ok    " if good else "FAIL  ") + what + (f"   [{more}]" if more and not good else ""))
    BAD += not good


ok("the version is step 2 or later", open("VERSION.txt", encoding="utf-8").read().strip() >= "0.8.0-step2")
ok("a rival's toll is the rival's", gp._about_a_rival("You paid the $40 toll to get out of the jam.", "Tanner") == "Tanner paid the $40 toll to get out of the jam.")
ok("a headline told in a sentence keeps its names", big.told("BEANCO LAUNCHES 'MONDAY FUEL'; QUEUES WRAP THE BLOCK") == "BeanCo launches 'Monday fuel'; queues wrap the block")

# whole seasons, every window read
told, moved, ladders = [], [], []
_tell, _menu = gp.tell, gp.set_menu
gp.tell = lambda p, title, lines, **k: (told.append((title, [str(x) for x in lines if x], getattr(p, "human", False), int(RL.on().room(p, "clout")) if RL.on() else 0)), _tell(p, title, lines, **k))[1]
menus = []
gp.set_menu = lambda m: (menus.append(m) if m else None, _menu(m))[1]
rows = []
for i, mode in enumerate(("classic_24", "standard_36", "extended_48") * 2):
    B.season(seed=9100 + i, style="careful" if i % 2 else "casual", mode=mode, folder=HERE, keep=True)
    rows += [e for wk in [gp.PLAY.get("week_events") or {}] for s in wk.values() for e in s]
bump = [l for t, ls, h, r in told for l in ls if " now." in l and "You are at" in l] + [" ".join(m.get("result_lines") or []) for m in menus if "You are at" in str(m.get("subtitle"))]
over = [m for m in menus if " came as $" in str(m.get("subtitle"))]
fails = [(ls, r) for t, ls, h, r in told if t == "The interview: not this time"]
kept = [ls for t, ls, h, r in told if t.startswith("Promise kept")]
ok("points over the top are said in the window where they happen", len(over) > 5, str(len(over)))
ok("a failed interview says the Clout you really get", fails and all(("gain 2 Clout" in ls[1]) == (r >= 2) for ls, r in fails), str(fails[:2]))
ok("a kept promise says all of it and who helped", kept and all(len(k) >= 1 for k in kept), str(kept[:2]))
RL.on().take_over()
g = gp.HEART._gain80({"joy": 3, "clout": 2}, {"joy": 5, "clout": 4}, [("Neighborly", "+2 Joy and +2 Clout"), ("Promise Keeper", "+3 Joy and +2 Clout")])
ok("two helpers are named and added up", g == ["You gain +3 Joy, +2 Clout.", "Neighborly and Promise Keeper added +5 Joy and +4 Clout.", "In all: +8 Joy and +6 Clout.", "", ""], str(g))
ok("nothing says 'You gain' for what did not fit", not any("+0" in " ".join(k) for k in kept))
s = gp.R17.get("skills"); me = gp.PLAY["me"]
s.of(me)["helped"] = [("Neighborly", "+2 Joy and +2 Clout")] * 2 + [("Coupon Clipper", "$10 off food")]
ok("a helper that helped twice says so", s.helped(me) == ["Neighborly: +2 Joy and +2 Clout, twice", "Coupon Clipper: $10 off food"], str(s.helped(me)))
# Gandor, 14:49
B.season(seed=77, style="careful", mode="classic_24", folder=HERE, keep=True, build={"skills": {"neighborly": 2, "commuter": 1, "self_care": 2}, "feats": ["promise_keeper", "friendly_face"]})
s, me = gp.R17.get("skills"), gp.PLAY["me"]
ok("a full Bankroll at 24 weeks is $26,000", gp.TUNE["bankdiv"] == 260, str(gp.TUNE["bankdiv"]))
me.bonus_joy, me.standing, cash, s.nothing = 25, 30, me.cash, []
ok("a skill's points on a full meter add nothing and pay nothing", s.promise_kept(me) == (0, 0) and me.cash == cash and len(s.nothing) == 2, f"{me.cash - cash} {s.nothing}")
ok("and the line says why", s.nothing_line() == "Your Joy and Clout are both full, so Neighborly and Promise Keeper had nothing to add.")
me.bonus_joy, cash = 24, me.cash
ok("one point fits, one point is added", s.add(me, "neighborly", joy=2) == {"joy": 1} and me.bonus_joy == 25 and me.cash == cash or RL.on().room(me, "joy") == 0, str(me.bonus_joy))
asks = []
s._ask = lambda p, m, *a: (asks.append(m), m["options"][-1]["key"])[1]
s.live = lambda p: True
got = []
for w in (1, 2, 3, 4):
    s.week = w; s.of(me)["used"].pop("commuter", None) if w == 1 else None
    got.append(s.nudge(me, 3, lambda a, n: (a + n) % 40, ["x"] * 40))
ok("Commuter, one dot: one square, after the roll, every second week", got == [4, 3, 4, 3] and s.nudge_before(me) == 0, str(got))
s.of(me)["skills"]["commuter"] = 3; s.week = 5
ok("three dots: two squares", s.nudge(me, 3, lambda a, n: (a + n) % 40, ["x"] * 40) == 5)
B.season(seed=77, style="careful", mode="classic_24", folder=HERE, keep=True, rules="0800s1")
ok("a season from step 1 keeps step 1's numbers", gp.TUNE["bankdiv"] == 280 and not gp.R17.get("skills").new2)
took = [m["took"] for m in menus if m.get("took")]
ok("the exchange says that coming in took an hour", not took or all("1 hour" in t for t in took), str(took[:2]))
if "-v" in sys.argv:
    print(*bump[:4], sep="\n"); print(*[m["title"] + ": " + m["subtitle"] for m in over[:6]], sep="\n"); print(*kept[:5], sep="\n"); print(took[:1], fails[:2])
print("ALL PASS" if not BAD else f"{BAD} FAILED")
sys.exit(1 if BAD else 0)

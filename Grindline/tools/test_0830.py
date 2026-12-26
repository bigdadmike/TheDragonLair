#!/usr/bin/env python3
"""0.8.3: Seasons & Festivals (expansion 3), and the welcome bag's cards."""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
os.chdir(ROOT)
os.environ["BOT_EXPANSIONS"] = "seasons"
bad = []


def ok(what, good, note=""):
    print(("PASS " if good else "FAIL ") + what + (f"  ({note})" if note and not good else ""))
    if not good:
        bad.append(what)


import bots_0717 as B

B.load_engine(ROOT)
cfg = json.load(open("exp_seasons.json", encoding="utf-8"))


def play(seed, mode, **kw):
    r = B.season(seed=seed, path=kw.get("path", "corporate"), style=kw.get("style", "careful"), diff=kw.get("diff", "thick"), mode=mode, rules="0800", keep=True)
    return r, r.pop("_bot")


for seed, mode, weeks in ((5000, "classic_24", 24), (5001, "standard_36", 36), (5002, "extended_48", 48)):
    r, b = play(seed, mode)
    s = b.gp.R17.get("seasons")
    ok(f"{mode}: the part is there", s is not None)
    ok(f"{mode}: no window the bots don't know", not r["unknown"], str(r["unknown"]))
    fairs = [w for w in range(1, weeks + 1) if s.fair_week(w)]
    ok(f"{mode}: the fairs are where the design puts them", fairs == cfg["festival_weeks_by_mode"][mode], str(fairs))
    ok(f"{mode}: spring, summer, autumn, winter", [s.key(w).split("_")[1] for w in fairs] == ["spring", "summer", "autumn", "winter"])
    ok(f"{mode}: one booth for each person at each fair", len(s.visited) == len(set(s.visited)) and len(s.visited) >= 4, str(len(s.visited)))
    ok(f"{mode}: one rainy Monday in spring, never the first two weeks", len(s.rain) == 1 and 3 <= list(s.rain.values())[0] <= s.len, str(s.rain))

# the numbers, asked at the week they belong to
r, b = play(5003, "classic_24")
s, me = b.gp.R17.get("seasons"), b.gp.PLAY["me"]
want = {1: "spring", 7: "summer", 13: "autumn", 19: "winter"}
for w, k in want.items():
    s.week, s.used = w, {}
    q = lambda season, part, name: cfg["seasons"]["season_" + season][part].get(name, 0) if season == k else 0
    ok(f"{k}: Study", s.tuition(me, 100) == 100 + q("spring", "rhythm", "first_study_card_tuition_delta"))
    s._use("study", me)
    ok(f"{k}: only the first Study card is cheaper", s.tuition(me, 100) == 100)
    ok(f"{k}: Rest", s.rest_hours(me, 4) == 4 - q("summer", "rhythm", "free_rest_hour_discount_per_act"))
    ok(f"{k}: interview", s.interview(me) == q("autumn", "rhythm", "promotion_interview_bonus"))
    ok(f"{k}: food", s.food(me) == q("autumn", "counterweight", "weekly_food_cost_delta"))
    ok(f"{k}: a promise", s.promise_hours(3) == 3 + q("winter", "rhythm", "heart_promise_hours_delta") and s.promise_hours(1) == 1)
    ok(f"{k}: the Weekly Draw", s.pot() == q("winter", "rhythm", "weekly_draw_base_pot_add"))
    ok(f"{k}: the garden, the Postman, the ice cream", (s.garden_joy(), s.postman(), s.ice_cream()) ==
       (q("spring", "rhythm", "community_garden_sunday_joy_add"), q("spring", "rhythm", "postman_cash_add"), -q("summer", "rhythm", "ice_cream_fee_delta")))
    ok(f"{k}: each window says whole sentences", all(not x[0].islower() for x in __import__("grindline_seasons083").WORDS["season_" + k][0]))
s.family = True
s.week = 13
ok("Family Table: nothing is taken, and the fair is free", s.food(me) == 0 and all(s.fee(me, x) == 0 for w in (6, 12, 18, 24) for x in [setattr(s, "week", w)] and s.booths()))
s.week = 3
ok("Family Table: no rain", not s.rainy())
s.family = False

# without the tick there is no part at all
os.environ["BOT_EXPANSIONS"] = ""
r, b = play(5004, "classic_24")
ok("not ticked: no part, no Market tile", b.gp.R17.get("seasons") is None and b.gp.seasons_on() is None)

# the money page: every change to a person's cash has a cause, and the lines add up to the cash you have
import collections
import grindline_cashbook083 as CB
seen, off, most, none = collections.Counter(), 0, 0, set()
old_note = CB.note


def note(p, a, b_, f):
    global off, most
    w_, _ = CB._why(f, b_ - a)
    seen[w_] += 1
    if not w_:
        none.add(f"{f.f_code.co_filename.split('/')[-1]}:{f.f_code.co_name}:{f.f_lineno}")
    old_note(p, a, b_, f)
    bk = CB.BOOK.get(id(p))
    if bk is not None and bk["seat"] is p:
        got = CB.week(p, max(bk["rows"]))
        off += abs(got[2] - b_) > .02
        most = max(most, len(got[1]))


CB.note = note
PATHS = ("corporate", "tech", "trades", "healthcare", "creator", "finance", "hospitality", "entrepreneur")
for k in range(16):
    os.environ["BOT_EXPANSIONS"] = ("", "nightmarket,seasons")[k % 2]
    B.season(seed=9100 + k, path=PATHS[k % 8], style=("careful", "casual", "reckless")[k % 3], diff=("thick", "master", "story")[k % 3], mode=("standard_36", "classic_24")[k // 8], rules="0800", people=(1, 1, 1, 2)[k % 4])
CB.note = old_note
os.environ["BOT_EXPANSIONS"] = ""
ok(f"money page: {sum(seen.values()):,} changes, {len(seen):,} causes, none without words", not none, str(sorted(none)[:6]))
ok("money page: the lines add up to the cash", off == 0, str(off))
print(f"     the fullest week has {most} lines")

# grounds and pictures
for n in ("spring", "autumn", "snow"):
    ok(f"the {n} ground is there", os.path.isfile(f"art/board_kawaii/board_mat_v05_{n}.jpg"))
for f in [x["icon"] for x in cfg["seasons"].values()] + [x["icon"] for x in cfg["festivals"].values()]:
    ok("picture " + f, os.path.isfile("art/exp_seasons/" + f))

# the welcome bag
import re
w = open("grindline_welcome080.py", encoding="utf-8").read()
j = json.load(open("grindline_rulings0717.json", encoding="utf-8"))["measured"]["jackpots"]["cards"]
import grindline_welcome080 as W
src = re.search(r'json\.load\(fh\)(\["\w+"\])\["jackpots"\]', w)
ok("the bag reads Gandor's prizes", src is not None and "1,500" in j["r_lottery"]["text"] and "1,500" in j["r_flash_windfall"]["text"])
print(f"{'FAILED ' + str(len(bad)) if bad else 'all pass'}")
sys.exit(1 if bad else 0)

#!/usr/bin/env python3
"""0.8.2: the board, the cards and the Sunday page (looks only: no rule changed)."""
import glob
import json
import os
import re
import sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
os.chdir(HERE)
good = True


def ok(name, v, more=""):
    global good
    good &= bool(v)
    print(("PASS " if v else "FAIL ") + name + (" " + str(more) if more else ""))


def read(p):
    return open(os.path.join(HERE, p), encoding="utf-8").read()


BK = os.path.join(HERE, "art", "board_kawaii")
ok("the new ground, its winter and the four plots are in the package", all(os.path.isfile(os.path.join(BK, f)) for f in
   ["board_mat_v05.jpg", "board_mat_v05_snow.jpg"] + ["plot_%s.png" % d for d in ("southside", "northgate", "midtown", "harborline")]))
lots = json.loads(read("grindline_lots.json"))["lots"]
ok("every stop has a painted building of its own", all(os.path.isfile(os.path.join(BK, "landmarks", "stop_%02d.png" % int(k))) for k in lots) and
   os.path.isfile(os.path.join(BK, "landmarks", "station.png")), len(lots))
src = read("grindline_board082.py")
half, road_y, tile, tile_y = (float(x) for x in re.search(r"^ROAD_HALF, ROAD_Y, TILE, TILE_Y = (.*)$", src, re.M).group(1).split(","))
ok("a square is no wider than the road, so its corners stay clear of the grass", tile <= 2 * half, (tile, 2 * half))
ys = [road_y, tile_y]
ok("a square lies above the road everywhere: the road is level", ys[1] - ys[0] >= 0.05, ys)
import grindline_board082 as B
sp = [{"idx": 2, "y": 0.4, "building_xyz": [1, 0.5, -9]}, {"idx": 9, "y": 0.1, "building_xyz": [1, 0.5, 9]}]
B.level(sp)
ok("no hill lifts a square or a plot", {s["y"] for s in sp} == {ys[0]} and all(s["building_xyz"][1] < 0.05 for s in sp))

T = read("grindline_ui0717_table.py")
dirs = re.search(r"ART_DIRS = \((.*?)\)\)", T).group(1)
ok("a painting comes before an old drawn card, in the hand", dirs.index("cards_base_v2") < dirs.index("cards_kawaii") and dirs.index("cards_banner_v3") < dirs.index("cards_base_v2"))
g3 = read("grindline3d.py")
a = g3[g3.index("# Load Dexter's 138 + 5"):][:1600]
ok("and everywhere else", a.index('"cards_base_v2"') < a.index('"cards_kawaii"') and a.index('"cards_role"') < a.index('"cards_kawaii"'))
ok("a rival's card is the whole card with its banner, as beside your own play window", "_fa82.texture(c_dict" in g3)

import grindline_bigprint as bp
import grindline_weekpage082 as wp
long_ = "Events: Reply-All HR Mediation, Midtown Networking Gala. " + 'Tanner: "I remember who bumped my lane, Devon. Take a bump." ' * 4
rows = [["Promotion", "Tier 3, Analyst"], ["Cash", "$14,669 (+$4,202)"], ["Sunday's bills", "property $6, food $68"], ["Rent", "$475 a month, next due in week 24"], ["Hours worked", "30 of your 31"],
        ["Stocks", "27 BECO, 4 MDLP, 94 HBWS, worth $6,359"], ["Your 401k", "You put in $71. Your boss added $71. Your 401k is $829, up $25 this week."], ["All you own", "$22,185"],
        ["Helped", "Small Talk +3 Clout, Quick Learner 1 hour"], ["Next Sunday", "The rent of $475, food $68 and a car payment of $55 are due."],
        ["Herald", "BRIDGE REPAVING: TWO WEEKS OF HONKING: For 2 weeks: entering Midtown costs +1 hour; Trades shifts pay +$40."]]
if os.path.isfile(os.path.join(HERE, "art", "herald", "herald_page_bg.png")):
    for n, r, roz in (("a full week", rows, long_), ("a small week", rows[1:5], "The week settles across Crosstown.")):
        bp.OVER.clear()
        im, hits = bp.paint({"id": "week_closed", "title": "Week 23 closed", "roz": roz, "rows": r, "next": "Start Week 24"})
        ok("the Sunday page holds " + n + ", every word whole", not bp.OVER and [h[1] for h in hits] == ["stats", "go"] and im.width == 1640, bp.OVER[:2])
else:
    im, hits = bp.paint({"id": "week_closed", "title": "Week 23 closed", "roz": long_, "rows": rows, "next": "Start Week 24"})
    ok("without the Herald's paper the plain week page stands in", [h[1] for h in hits] == ["stats", "go"])
ok("the headline tells the week", [wp.headline([["Cash", c]], "") for c in ("$5 (+$1,086)", "$5 (-$20)", "$5 (+$0)", "$5")] ==
   ["A good week: $1,086 more in hand", "A tight week: $20 less in hand", "A steady week", "A steady week"])
ok("the version", read("VERSION.txt").strip().startswith(("0.8.2", "0.8.3", "0.8.4")))
ok("no rule changed: a season from 0.8.1 has the same rules", 'before_0820' not in read("grindline_rulings0717.json"))
import grindline_rules0717 as R
sv = lambda v: {"game_version": v, "options": {"rules": R.EDITION}}
ok("a season saved in 0.8.1 or 0.8.2 opens", R.can_continue(sv("0.8.1"), "0.8.2") and R.can_continue(sv("0.8.2"), "0.8.2") and not R.can_continue(sv("0.8.0"), "0.8.2"))
print("ALL 0.8.2 CHECKS PASS" if good else "0.8.2 CHECKS FAILED")
sys.exit(0 if good else 1)

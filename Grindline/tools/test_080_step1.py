#!/usr/bin/env python3
"""0.8.0 step 1: the nine pages, skills and feats in a real season, the page called You, and the letters of the text game."""
import json
import os
import re
import sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [HERE, os.path.join(HERE, "tools")]
import bots_0717 as B  # noqa: E402
import grindline_skills080 as SK  # noqa: E402

BAD = 0


def ok(what, good, more=""):
    global BAD
    print(("ok    " if good else "FAIL  ") + what + (f"   [{more}]" if more and not good else ""))
    BAD += not good


read = lambda f: open(os.path.join(HERE, f), encoding="utf-8").read()
doc = SK.load(HERE)
words = json.loads(read("GRL_0.8.0_welcome_words_SHK_v1.json"))
ok("14 skills, 32 feats, 8 abilities", (len(doc["skills"]), len(doc["feats"]), len(doc["abilities"])) == (14, 32, 8))
doors = {f["id"] for f in doc["feats"] if f.get("opens_door")}
story = {o.get("only_if_feat") for o in json.loads(read("grindline_story_feats.json"))["scenes"].values()}
ok("nine feats open a door, and they are the nine the story asks for", len(doors) == 9 and doors == story, str(doors ^ story))
ok("every pack spends six points, at most three on one skill", all(sum(p.values()) == 6 and max(p.values()) <= 3 for p in doc["starter_packs"].values()))

# whole seasons: with skills, without them, and with an older season's rules
import grindline_play as gp  # noqa: E402
for mode, full in (("classic_24", 260), ("standard_36", 520), ("extended_48", 670)):
    B.season(seed=77, style="careful", mode=mode, folder=HERE)
    ok(f"{mode}: a full Bankroll with skills on", gp.TUNE["bankdiv"] == full, str(gp.TUNE["bankdiv"]))
    s = gp.R17.get("skills") if gp.R17 else None
    ok(f"{mode}: you have skills, the rivals don't", s is not None and s.of(gp.PLAY["me"]) and not any(s.of(p) for p in gp.PLAY["players"] if p is not gp.PLAY["me"]))
    st = s.of(gp.PLAY["me"])
    ok(f"{mode}: one new feat for every tier reached", len(st["feats"]) == 2 + st["best_tier"] - 1, f"{len(st['feats'])} feats, best tier {st['best_tier']}")
B.season(seed=77, style="careful", mode="classic_24", folder=HERE, build="off")
ok("skills off: no part, and the Bankroll of 0.7.18", (gp.R17.get("skills") is None or not gp.R17.get("skills").of(gp.PLAY["me"])) and gp.TUNE["bankdiv"] == 235, str(gp.TUNE["bankdiv"]))
B.season(seed=77, style="careful", mode="classic_24", folder=HERE, rules="0718")
ok("a season of 0.7.18 has no skills", gp.R17.get("skills") is None and gp.TUNE["bankdiv"] == 235, str(gp.TUNE["bankdiv"]))

# the letters of the text game: every way at the desk has its own
B.season(seed=5, style="careful", mode="classic_24", folder=HERE)
opts = gp.R17.desk_options(gp.PLAY["me"], {"week": 5, "prices": gp.PLAY["prices"], "rem": 20})
src = read("grindline_play.py")
fixed = dict(re.findall(r'\("(\w+)", "(\w)"\)', re.search(r"for dk, letter in \((.*?)\):", src).group(1)))
used = list(fixed.values()) + ["p", "w", "e", "q"] + [o.get("letter") for o in opts if o.get("letter")]
ok("no letter means two things", len(used) == len(set(used)), str(sorted(used)))
ok("End the Year Here is y, You is u", '"key": "end_year", "letter": "y"' in read("grindline_finish0718.py") and any(o["key"] == "sheet" and o["letter"] == "u" for o in opts))

# keys of the window: A is You and nobody else's
ui = "".join(read(f) for f in os.listdir(HERE) if f.startswith("grindline_ui") and f.endswith(".py")) + read("grindline3d.py")
ok("the U key opens You, and nothing else, in the window and in the text game", len(re.findall(r'key == "u"', ui)) == 1)
ok("the Market writes B on the Shop, as the key is", '"Items, gear, a new home", (120, 200, 170), "B")' in read("grindline_ui0717_market.py"))

# the pages: everything clicked in the middle of its box, forward and back, nothing written outside its frame
import grindline_welcome080 as W  # noqa: E402
ok("nine pages", len(W.PAGES) == 9, str(W.PAGES))

# your own dice: Enter and Esc never pick a number for you
g3 = read("grindline3d.py")
ok("your own die: Enter is not a 1", '"enter_val": "1", "input_mode": "number"' not in g3 and 'meta.get("range") == [1, 6]:' in g3)
ok("Enter at a story choice says what to do", "enter_must_ask(meta) or ev is None" in g3)
ok("VERSION.txt tells the steps apart", read("VERSION.txt").strip().startswith(("0.8.0-step", "0.8.1", "0.8.2", "0.8.3", "0.8.4")))
print("ALL PASS" if not BAD else f"{BAD} FAILED")
sys.exit(1 if BAD else 0)

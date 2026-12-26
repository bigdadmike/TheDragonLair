#!/usr/bin/env python3
"""0.8.2: every button has a note, and the note is its own. Runs over every window the bots met (bigprint_menus.json)."""
import json
import os
import sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import grindline_tips082 as T

ok = True


def check(name, good, more=""):
    global ok
    ok &= bool(good)
    print(("PASS " if good else "FAIL ") + name + (" " + str(more) if more else ""))


menus = json.load(open(os.path.join(HERE, "bigprint_menus.json"), encoding="utf-8"))
n, plain, long_, bad = 0, {}, [], []
for mid, some in menus.items():
    for m in some:
        for o in list(m.get("options") or []) + list(m.get("tiles") or []):
            t, w = T.for_menu(mid, o.get("key", ""), o, bool(o.get("disabled")), o.get("disabled_reason") or "")
            n += 1
            if "Picks this answer" in w:
                plain.setdefault("%s:%s" % (mid, o.get("key")), t)
            if len(t) + len(w) > 330:
                long_.append((mid, o.get("key"), len(t) + len(w)))
            if not t or not w or "!" in t + w or "{" in t + w or "\u2014" in t + w:
                bad.append((mid, o.get("key"), t, w[:60]))
check("every button of every window the bots met has a note", n > 2500 and not bad, (n, bad[:4]))
check("and says what it does, not only that it is a choice", not plain, list(plain.items())[:12])
check("no note is a page long", not long_, long_[:5])
d = T.doc()
said = [x for part in ("tag", "call", "menu", "key", "page", "label") for x in d[part].values()] + [x[1] for x in d["starts"]]
check("the notes are short: a title and at most two or three sentences", all(len(x[0]) <= 34 and 8 <= len(x[1]) <= 170 or "{" in "".join(x) for x in said),
      [x for x in said if len(x[0]) > 34 or not 8 <= len(x[1]) <= 170][:4])
im = T.paint("Apply for Promotion", "Go for the next job. You see your chance first.\nNot now: You need 4 hours.")
check("a note is painted, small enough for the screen", im.width < 520 and im.height < 300, im.size)
for tok in ("", "next", "pick:tech", "more:haggle", "feat:night_owl", "job:x", "gear:flask", "card:x", "page:4", "redo"):
    check("a painted page's button %r has a note" % tok, len(T.for_page(tok)[1]) > 8)
check("words on a button find their note", T.for_label("Save  F5") and T.for_label("End Week\n(28h left)") and T.for_label("Resume")[0] == "Resume")
# 0.8.2, found by hand: the bots never open some windows (a skill's question, an early finish), so every window the code can open is looked up too
import glob
import re
LATER = {"coop_hall", "council_chamber", "express_depot", "festival_fair",                     # expansions that are not in the game yet
         "human_pick", "cc_season", "field_guide", "help_f1_0713"}                            # the hand and the help pages have their own
named = {k.split(":")[0] for k in T.doc()["menu"]}
found = {}
for f in glob.glob("grindline_*.py"):
    for m in re.finditer(r"""["']id["']\s*:\s*["']([a-z_0-9]+)["']\s*,\s*["']title["']""", open(f, encoding="utf-8").read()):
        found.setdefault(m[1], f)
lack = sorted((i, f) for i, f in found.items() if i not in named | LATER)
check("each of the %d windows in the code has notes of its own" % len(found), len(found) > 50 and not lack, lack)
check("a skill's question says what each answer does", T.for_menu("skill_nudge", "2", {"button_label": "1 fewer: Pier Nine Lot"})[1].startswith("Commuter"))
print("ALL TIPS TESTS PASS" if ok else "TIPS TESTS FAILED")
sys.exit(0 if ok else 1)

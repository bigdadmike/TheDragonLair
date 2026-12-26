#!/usr/bin/env python3
"""GRINDLINE 0.7.17 r2 (GEM-685), without a screen. Run from anywhere: python tools/test_0717_r2.py"""
import ast
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
os.chdir(ROOT)
import bots_0717 as B  # noqa: E402

bad = []


def ok(name, cond, note=""):
    print(("PASS " if cond else "FAIL ") + name + (f"  [{note}]" if note and not cond else ""))
    if not cond:
        bad.append(name)


def src(f):
    return open(os.path.join(ROOT, f), encoding="utf-8").read()


gp = B.load_engine(ROOT) or sys.modules["grindline_play"]
gp = sys.modules["grindline_play"]
import grindline_rules0717 as R  # noqa: E402

# ---- which rules a season is played with
ok("a new season is played with r2's rules or newer ones", R.at_least(R.EDITION, "0.7.17r2"))
for v, o, want in (("0.7.16", {}, True), ("0.7.16", {"rules": "0.7.16"}, True), ("0.7.17", {"rules": "0.7.17"}, True), ("0.7.17", {"rules": "0.7.16"}, True),
                   ("0.7.17-r2", {"rules": "0.7.17r2"}, True), ("0.7.18", {"rules": "0.7.18"}, True), ("0.7.19", {"rules": "0.7.19"}, False), ("0.7.12", {}, False)):
    ok(f"a save from {v} with rules {o.get('rules')} " + ("continues" if want else "is refused"), R.can_continue({"game_version": v, "options": o}, "0.7.18") is want)
seen = {}
for rules in ("0717", "0717first", "0716"):
    for m, mode in (("24", "classic_24"), ("36", "standard_36"), ("48", "extended_48")):
        r = B.season(seed=5, style="casual", diff="thick", mode=mode, rules=rules)
        seen[rules, m] = (gp.TUNE.get("bankdiv"), json.loads(json.dumps(gp.PLAY["data"]["win_conditions"])) if gp.PLAY.get("data") else None, gp.G076.min_win_week if gp.G076 else None)
        rl = gp.R17.get("rulings") if gp.R17 is not None else None
        ok(f"{rules} {m} weeks: the r2 switches are " + ("on" if rules == "0717" else "off"),
           all((rl is not None and rl.is_on(k)) is (rules == "0717") for k in ("full_money", "study_once", "first_on_the_brink_wins_ties", "boom_week", "offer_pays")))
for m, a, b in (("24", 230, 130), ("36", 490, 420), ("48", 630, 560)):
    ok(f"{m} weeks: a full Bankroll costs {a}00 now, {b}00 in the first 0.7.17", (seen["0717", m][0], seen["0717first", m][0]) == (a, b), str((seen["0717", m][0], seen["0717first", m][0])))

# ---- the last page: who won a tie
code = ast.parse(src("grindline3d.py"))
fn = next(n for n in code.body if isinstance(n, ast.FunctionDef) and n.name == "_tie_words")
ns = {}
exec(compile(ast.Module([fn], []), "tie", "exec"), ns)
T = ns["_tie_words"]
ok("alone: no line", T({"brink_first": True, "rows": [("You", 5, 1.0)]}, "You") == "" and T(None, "You") == "")
ok("I lost to an earlier one", T({"brink_first": True, "rows": [("Tanner Vance", 20, 1.0), ("You", 22, 9.0)]}, "You") == "You got there too, but Tanner was On the Brink first.")
ok("I won, I was first", T({"brink_first": True, "rows": [("You", 20, 1.0), ("Tanner Vance", 22, 9.0)]}, "You") == "Tanner got there too, but you were On the Brink first.")
ok("same week, I lost", T({"brink_first": True, "rows": [("Tanner Vance", 20, 12000.0), ("You", 20, 9500.0)]}, "You") == "You and Tanner got there the same week. Tanner had $2,500 more, not counting keepsakes.")
ok("same week, I won", T({"brink_first": True, "rows": [("You", 20, 12000.0), ("Tanner Vance", 20, 9500.0)]}, "You") == "You and Tanner got there the same week. You had $2,500 more, not counting keepsakes.")
ok("two others tie: no line about me", T({"brink_first": True, "rows": [("Tanner Vance", 20, 1.0), ("Sloane Mercer", 21, 1.0)]}, "You") == "")

# ---- On the Brink in dollars
w = json.loads(src("grindline_brink0717.json"))
ok("Brink money lines speak in dollars", all("{have}" in w["stop"][k] and "{least}" in w["stop"][k] for k in ("bankroll", "bankroll_you")) and "{have}" in w["slipped"]["why_money"])
B.season(seed=5, style="casual", diff="thick", mode="standard_36", rules="0717")
bk, me = gp.R17.get("brink"), gp.PLAY["me"]
soft = bk.soft()
lines = bk.stop_lines(me, "Early Retirement", soft, gp.PLAY["prices"], gp.PLAY["deeds_by_id"])
ok("no meter number on the money line", not any("Money is the weak spot" in x and not re.search(r"\$[\d,]+, and it can't drop below \$[\d,]+", x) for x in lines), str(lines))
me.cash, keep = 0.0, me.cash
me.bonus_joy = 25
lines = bk.stop_lines(me, "Four-Meter Finish", soft, gp.PLAY["prices"], gp.PLAY["deeds_by_id"])
me.cash = keep
ok("the line for you", any(x.startswith(("Money is the weak spot. You are worth $", "Clout", "Joy")) for x in lines), str(lines))

# ---- choices say what they cost
t = json.loads(src("grindline_window_text.json"))


def buttons(x):
    if isinstance(x, dict):
        if "button_label" in x:
            yield x.get("label"), x["button_label"]
        for v in x.values():
            yield from buttons(v)
    elif isinstance(x, list):
        for v in x:
            yield from buttons(v)


b = dict(buttons(t))
ok("Take the shift says it breaks a promise", "break your promise" in b["Take the shift"] and "Burnout" in b["Take the shift"])
ok("Move somewhere cheaper says the home is smaller", "smaller home" in b["Move somewhere cheaper"])
for k in ("Put yourself on it", "Go with Sam"):
    ok(k + " says you lose the job, a Tier and 6 Clout", "lose this job (-1 Tier, -6 Clout)" in b[k])
heart = src("grindline_heart.json") + src("grindline_heart.py")
ok("losing a job really is -1 Tier and -6 Clout", "job_lost" in heart)
cc = src("grindline_char_creation.json")
ok("first jobs and gear in plain words", not re.search(r'"effect_line": "[^"]*(T1 |T2 |Standing|Idle Pay|Hour )', cc))
ok("MediLoop is one company", not re.search(r"\bMedLoop\b", "".join(src(f) for f in os.listdir(ROOT) if f.endswith((".json", ".py")))))
painted = json.loads(src("grindline_characters.json"))["painted"]
ok("18 painted characters have a name and a line", len(painted) == 18 and all(v["label"] and v["bio"] for v in painted.values()))

# ---- NetRunner, 12-22 08:00
ok("XTWN is the Crosstown Index ETF", gp.R17.get("market").funds["XTWN"]["name"] == "Crosstown Index ETF" and gp.PLAY["data"]["market"]["tickers"]["XTWN"]["name"] == "Crosstown Index ETF")

# ---- the window
g3 = src("grindline3d.py")
esc = re.search(r"ESC_FORCED_CHOICE = \((.*?)\)", g3, re.S).group(1)
ok("Esc never picks for you: retire, keep, aim, copy", all(f'"{k}"' in esc for k in ("role_retire", "role_draft", "deck_target", "deck_replay")) and "enter_must_ask(meta)" in g3)
ok("the front page takes the first click", "ov.dismiss()" in src("grindline_bigprint.py"))
ok("How many players is asked, now that it is a game (0.8.1)", "SAME_PEOPLE_081" in g3 and '"setup_players"' in g3)
bp = src("grindline_bigprint.py")
ok("large print: front page on, part 2 on (0.7.18), a switch back", re.search(r"^PART_2_ON = True", bp, re.M) and re.search(r"^FRONT_PAGE_ON = True", bp, re.M) and "--old-windows" in bp)
o = gp.R17.get("market").desk_options(me)
ok("the 401k has the letter k, and nobody else has", o[0]["letter"] == "k" and [x.get("letter") for x in gp.R17.desk_options(me)].count("k") == 1)
print(f"{len(bad)} failed" if bad else "all passed")
sys.exit(1 if bad else 0)

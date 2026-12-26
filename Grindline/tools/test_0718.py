"""0.7.18: the story, Finish My Season, the marks, Auto-Invest, and seasons saved in older builds."""
import json, os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bots_0717 as B
bad = 0
def ok(name, c, extra=""):
    global bad
    bad += not c
    print(("PASS " if c else "FAIL ") + name, extra if not c else "")
here = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
gp = B.load_engine(here) or sys.modules["grindline_play"]
import grindline_rules0717 as R, grindline_story0718 as S
J = lambda n: json.load(open(os.path.join(here, n), encoding="utf-8"))
main, side, modes = J(S.MAIN), J(S.SIDE), J("grindline_modes.json")
ids = {m["id"] for m in modes["modes"]}
# Oracle: a wrong key means a whole story missing and no error
for f in sorted(x for x in os.listdir(here) if x.endswith(".json")):
    def keys(n, path=""):
        if isinstance(n, dict):
            ks = [k for k in n if re.fullmatch(r"(classic|standard|extended)_\d+", str(k))]
            for k in ks:
                yield k, path
            for k, v in n.items():
                yield from keys(v, path + "/" + str(k))
        elif isinstance(n, list):
            for i, v in enumerate(n):
                yield from keys(v, f"{path}[{i}]")
    wrong = [(k, p) for k, p in keys(J(f)) if k not in ids]
    if wrong:
        ok(f"{f}: every season length it names exists", False, str(wrong[:3]))
ok("every season length named in a data file exists in grindline_modes.json", not bad)
three = ("classic_24", "standard_36", "extended_48")
ok("every main scene has a week at all three lengths", all(set(s.get("weeks") or {}) == set(three) or s.get("weeks_after") for s in main["scenes"]))
flags = {o["effects"]["flag"] for s in main["scenes"] + side["scenes"] for o in s["options"]} | {x["effects"]["flag"] for s in main["scenes"] for o in s["options"] for x in o.get("effects_if") or [] if x["effects"].get("flag")} | {"ms_three_districts"}
asked = {x["flag"] for s in main["scenes"] + side["scenes"] for k in ("text_if",) for x in s.get(k) or []} | {o["only_if"] for s in main["scenes"] for o in s["options"] if o.get("only_if")} | {f for s in main["scenes"] for f in s.get("only_if_any") or []}
ok("every flag a scene asks for is set somewhere", asked <= flags, str(asked - flags))

ROADS = {
    "signs, keeps the hours": {"ms_02_two_more_hours": "Sign", "ms_04_what_did_you_do_with_it": "Say work", "ms_05_page_nine": "Pay for her cab", "ms_08_the_vote": "Ring it at six"},
    "signs, gives them back": {"ms_02_two_more_hours": "Sign", "ms_04_what_did_you_do_with_it": "Give Sam one evening a week", "ms_05_page_nine": "Give your hours back", "ms_08_the_vote": "Let Dawnwick have the bell"},
    "never signs, drives Ruth": {"ms_02_two_more_hours": "Not yet", "ms_04_what_did_you_do_with_it": "Say work", "ms_05_page_nine": "Drive her yourself", "ms_08_the_vote": "Ring it at six"},
    "never signs, pays the cab": {"ms_02_two_more_hours": "Not yet", "ms_04_what_did_you_do_with_it": "Say work", "ms_05_page_nine": "Pay for her cab"},
    "never signs, says nothing": {"ms_02_two_more_hours": "Not yet", "ms_04_what_did_you_do_with_it": "Say work", "ms_05_page_nine": "Say nothing"},
}
WANT = {"signs, keeps the hours": (2, False), "signs, gives them back": (0, True), "never signs, drives Ruth": (1, True), "never signs, pays the cab": (1, True), "never signs, says nothing": (0, False)}
log = []
_tell = gp.tell
gp.tell = lambda p, title, lines, **k: (log.append((gp.PLAY.get("week"), title, " ".join(str(x) for x in lines))), _tell(p, title, lines, **k))[1]
hours_seen = {}
_h = S.Story.hours
for mode in three:
    for name, road in ROADS.items():
        log.clear()
        r = B.season(4100, "casual", "thick", mode, folder=here, road=road, finish=True, keep=True)
        h, st = gp.HEART, gp.R17.get("story")
        weeks = {s["id"]: s["weeks"][mode] for s in main["scenes"] + side["scenes"] if (s.get("weeks") or {}).get(mode)}
        ok(f"{mode}, {name}: every scene of the season played once", sorted(st.done) == sorted(set(st.done)) and set(weeks) <= set(st.done), str(set(weeks) - set(st.done)))
        got = sum(n for u, n in h.hours_fx if u is None) - 0
        story_hours = {"signs, keeps the hours": 2 - 2}.get(name)       # Six O'Clock takes the two hours back in the last scene
        own = "ms_own_hour" in h.flags
        ok(f"{mode}, {name}: the clerk comes only when somebody asked whose hour it was", own is WANT[name][1], str(own))
        ends = st.last_page()
        ok(f"{mode}, {name}: the last page has the ending and one side story", len(ends) == 2 and not any("{" in x for x in ends), str(ends))
        ok(f"{mode}, {name}: the rivals' hour ends with the vote unless Dawnwick won it", st.rival_hour is ("ms_end_long" in h.flags), str(st.rival_hour))
        ok(f"{mode}, {name}: no text with a missing word", not any("{" in t or "None" in t for _, _, t in log), str([t for t in log if "{" in t[2] or "None" in t[2]][:2]))
# the button words
st = gp.R17.get("story")
o = main["scenes"][1]["options"][0]
ok("the button says two hours a week", st._words(o, st._effects(o)) == "+2 hours a week", st._words(o, st._effects(o)))
o = side["scenes"][0]["options"][0]
ok("The Recipe says its two hours", st._words(o, st._effects(o)).startswith("2 hours this week"), st._words(o, st._effects(o)))
# 5b gives two hours to the one who drove Ruth
sc = st.scenes["ms_05b_whose_hour"]["options"][0]
gp.HEART.flags = ["ms_not_yet", "ms_drove_ruth"]
ok("driving Ruth: two hours come back", st._effects(sc)["hours_weekly"] == 2 and st._line(sc, "after").startswith("Two hours"))
gp.HEART.flags = ["ms_signed", "ms_gave_back"]
ok("everybody else: one hour", st._effects(sc)["hours_weekly"] == 1 and st._line(sc, "after").startswith("One hour"))
# three districts: three finished projects open the third choice
pr = gp.R17.get("projects")
ok("a season allows three projects", int(pr.rules["max_completed_per_season"]) == 3)
done = list(pr.m.cfg["projects"])[:3]
_done, pr.done = pr.done, lambda p: done
gp.HEART.flags = []
st._districts()
vote = st.scenes["ms_08_the_vote"]
ok("three districts open Everybody's Hour", "ms_three_districts" in gp.HEART.flags and len([o for o in vote["options"] if not o.get("only_if_feat") and (not o.get("only_if") or st.has(o["only_if"]))]) == 3)
pr.done = lambda p: done[:2]; gp.HEART.flags = []; st._districts()
ok("two do not", "ms_three_districts" not in gp.HEART.flags)
pr.done = _done

# Finish My Season
lost = played = got = 0
aimed = []
import grindline_deck as D
_aim = D.Deck._aim
def aim(self, src, t, card, depth=0):
    if gp.finishing() and getattr(t, "human", False) and not getattr(src, "human", False):
        aimed.append((src.name, gp.PLAY.get("week")))
    return _aim(self, src, t, card, depth)
D.Deck._aim = aim
for seed in range(4200, 4216):
    log.clear()
    r = B.season(seed, "casual", "thick", "extended_48", folder=here, finish=True)
    f = gp.PLAY.get("finishing")
    if not f:
        continue
    played += 1
    after = [x for x in log if x[0] > f["week"]]
    ok(f"seed {seed}: the winner stays the winner", (r["winner"], r["week"]) == (f["winner"], f["week"]) and gp.PLAY["week"] == 48, str((r["winner"], f, gp.PLAY["week"])))
    ok(f"seed {seed}: nobody is On the Brink after that", not gp.BRINK and not any("Brink" in t for _, t, _ in after) and not any("could win soon" in t for _, t, _ in after), str([x[:2] for x in after][:6]))
    ok(f"seed {seed}: the first Monday says how many weeks are left", any(w == f["week"] + 1 and t == "The Rest of the Year" and "{" not in x for w, t, x in after))
    if not f["you"]:
        lost += 1; got += bool(f["got"])
        ok(f"seed {seed}: 'You Got There Too' shows once, exactly when it is true", sum(t == "You Got There Too" for _, t, _ in log) == (1 if f["got"] else 0))
    lp = gp.R17.get("finish").last_page(gp.HEART.milestone >= 3)
    ok(f"seed {seed}: the second last page has its two lines", lp and "{" not in lp["headline"] + lp["under"], str(lp))
ok("seasons were played on after a win, some of them lost ones", played >= 8 and lost >= 2, f"{played} {lost} {got}")
ok("no rival aimed a card at the player in those weeks", not aimed, str(aimed[:3]))
# the last week never asks
ok("the last week never offers it", gp.R17.get("finish").offer(48, "Tanner Vance", "Polymath", False) is False)
# ending the year by hand
class P: human = True
gp.PLAY["finishing"] = {"week": 40, "winner": "Tanner Vance", "cond": "Polymath", "you": False, "got": None, "last": 48}
_ask, gp.ask = gp.ask, lambda *a: "y"
try:
    gp.R17.desk(P(), "end_year", {}); stopped = False
except gp.StopYear:
    stopped = True
gp.ask = lambda *a: ""
ok("End the Year Here stops the season on Print It, and not on Not Yet", stopped and gp.R17.desk(P(), "end_year", {}) == 0)
gp.ask = _ask
gp.PLAY["finishing"] = None
ok("the choice is not there before somebody has won", not any(o["key"] == "end_year" for o in gp.R17.desk_options(gp.PLAY["me"])))

# numbers by edition
want = {"0718": (235, 520, 670, 6, True), "0717": (230, 490, 630, 3, False), "0717first": (100, 420, 560, 3, False)}
for ru, (a, b, c, n, new) in want.items():
    div = []
    for m in three:
        B.season(9, "casual", "thick", m, folder=here, rules=ru)
        div.append(gp.TUNE["bankdiv"])
    mk = gp.R17.get("market")
    ok(f"{ru}: full Bankroll and Auto-Invest amounts", (div[1:], len(mk.auto_choices())) == ([b, c], n) and (ru == "0717first" or div[0] == a), str((div, mk.auto_choices())))
    ok(f"{ru}: the story and Finish My Season are {'there' if new else 'not there'}", (gp.R17.get("story") is not None) is new and (gp.R17.get("finish") is not None) is new)
# Oracle and NetRunner, 12-22: a class pays what it prints, a promotion raises the pay the same week, one Joy ceiling
for ru, on_ in (("0718", True), ("0717", False)):
    B.season(11, "casual", "thick", "classic_24", folder=here, rules=ru, keep=True)
    rl, me = gp.R17.get("rulings"), gp.PLAY["me"]
    ok(f"{ru}: the three switches are {'on' if on_ else 'off'}", all(rl.is_on(k) is on_ for k in ("class_pays", "raise_now", "one_joy_ceiling")))
    me.bonus_joy, me.cash = 24, 1000.0
    gave = rl.give(me, joy=5)
    ok(f"{ru}: an event with Joy nearly full", gave is on_ and (not on_ or (me.bonus_joy == 25 and me.cash >= 1040)), str((gave, me.bonus_joy, me.cash)))
    if on_:
        me.bonus_joy = -8
        rl.give(me, joy=-5)
        ok("an event that takes Joy stops at -10", me.bonus_joy == -10, str(me.bonus_joy))
import cards_pay_0718 as C, collections
seen = collections.defaultdict(list)
C.watch(gp, seen)
for i in range(6):
    B.season(7000 + i, "careful", "thick", "standard_36", folder=here)
cls = {k: v for k, v in seen.items() if k[2] == "study" and any(x[1] for x in v)}
ok("class cards pay the Clout and Joy they print", len(cls) >= 2 and all(sum(x[1] != x[2] for x in v) <= .3 * len(v) for v in cls.values()), str({k: v[:4] for k, v in cls.items()}))
ok("saves: 0.7.16, both 0.7.17s and 0.7.18 open; a newer one does not",
   all(R.can_continue({"game_version": v, "options": {"rules": e}}, "0.7.18") for v, e in (("0.7.16", "0.7.16"), ("0.7.17", "0.7.17"), ("0.7.17-r2", "0.7.17r2"), ("0.7.18", "0.7.18")))
   and not R.can_continue({"game_version": "0.7.19", "options": {"rules": "0.7.19"}}, "0.7.18"))
print("ALL PASS" if not bad else f"{bad} FAILED"); sys.exit(1 if bad else 0)

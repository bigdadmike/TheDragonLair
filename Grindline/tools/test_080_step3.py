#!/usr/bin/env python3
"""0.8.0, step 3: true and fair. Items 6 to 14 of the addendum and what came after it."""
import os, sys, types
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [HERE, os.path.join(HERE, "tools")]
os.chdir(HERE)
import bots_0717 as B, grindline_play as gp, grindline_rulings0717 as RL, grindline_rules0717 as R, grindline_deck as D  # noqa: E402
BAD = 0


def ok(what, good, more=""):
    global BAD
    print(("ok    " if good else "FAIL  ") + what + (f"   [{more}]" if more != "" and not good else ""))
    BAD += not good


ok("a new edition, and step 2's seasons are still playable", R.at_least(R.EDITION, "0.8.0-3") and "0.8.0-2" in R.OLD_SAVES_WE_CAN_PLAY)

told, menus, offers, spilled = [], [], [], []
_tell, _menu, _off, _over = gp.tell, gp.set_menu, D.Deck._offer if hasattr(D, "Deck") else None, RL.over
gp.tell = lambda p, title, lines, **k: (told.append((title, [str(x) for x in lines if x], getattr(p, "human", False))), _tell(p, title, lines, **k))[1]
gp.set_menu = lambda m: (menus.append(m) if m else None, _menu(m))[1]
D._set_menu, _dm = (lambda m: (menus.append(m) if m else None, _dm(m))[1]), D._set_menu
sundays = []
_sl = RL.Rulings.sunday_lines
RL.Rulings.sunday_lines = lambda self, p: (lambda r: (sundays.append((self.week, r, self.big_sunday(p))) if r else None, r)[1])(_sl(self, p))
wk_close = RL.Rulings.week_close


def close(self, week, players):
    for p in players:
        if getattr(p, "human", False):
            self.r.sunday_lines(p)
    return wk_close(self, week, players)


RL.Rulings.week_close = close
word = []
for i in range(10):
    B.season(seed=9300 + i, style="careful" if i % 2 else "casual", mode=("classic_24", "standard_36", "extended_48")[i % 3], folder=HERE, keep=True)
    word.append((gp.HEART.word_act, gp.HEART.word_plus, len(gp.HEART.kept), len(gp.HEART.broken)))
rl = RL.on()

# 6
ok("the Sunday before the four-week bills names the sum", sundays and all(w % 4 == 3 for w, _, _ in sundays) and all(RL.money(sum(b.values())) in r[0] for _, r, b in sundays), str(sundays[:1]))
promos = [l for t, ls, h in told for l in ls if "living costs go from" in l]
ok("a promotion says what living costs do", len(promos) > 5, promos[:1])
# 7
clown = [o for m in menus for o in m.get("options", []) if "rade places with" in str(o.get("button_label"))]
ok("the Clown says who you trade places with, and where they are", all(", who is at " in o["button_label"] for o in clown), str(clown[:1]))
# 8
p = gp.PLAY["me"]
cash, p.standing = p.cash, 30
D_card = next(c for c in gp.DECK.rivalp["common"] if c["id"] == "i_coffee_truce")
RL.over(p, clout=3)
ok("a coffee with a full Clout meter pays $30", p.cash == cash + 30, p.cash - cash)
# 11
plain = [m for m in menus if m.get("id") == "deck_retire_plain"]
ok("Retire a Plain Card says what it earns", plain and all("It earns $" in m["subtitle"] for m in plain), plain[:1])
a, b = (dict(c, id=c["id"]) for c in [next(c for c in map(gp.DECK.norm, gp.DECK.D["starter"]) if c["id"] == i) for i in ("st_split", "st_standard")])
ok("the pay and hours it names are the shift's own", all(gp.DECK._plain_pay(p, c)[0] == int(gp.DECK.shift_pay(p, c, p.path["shift_pay"][p.tier - 1])) for c in (a, b)))
# 12
rare = {c["id"]: c for c in gp.DECK.pool["rare"]}
ok("the two jackpots", rare["r_lottery"]["cash_d20"] == {"20": 1500, "15": 100} and rare["r_flash_windfall"]["cash_d20"] == {"20": 1500, "15": 200} and "$1,500" in rare["r_flash_windfall"]["text"])
dk = gp.DECK
dk.S(p)["said_no"] = {}
x = [{"id": "c_a"}, {"id": "c_b"}]
dk.week = 10
dk._said_no(p, x, [x[0]]); once = dk._resting(p)
dk.week = 12
dk._said_no(p, x, [x[0]])
rests = [w for w in range(12, 22) if "c_b" in dk._resting(p, w)]
ok("a card turned down twice rests six weeks, and once does not", not once and rests == list(range(12, 19)), str((once, rests)))
packs = [m for m in menus if m.get("id") == "deck_pack"]
ok("packs still have their cards", packs and all(len(m["options"]) >= 2 for m in packs))
# offers
desk = gp.DESK if getattr(gp, "DESK", None) is not None else None
if desk is not None:
    t = p.tier
    p.tier = 3
    ok("Two Offers at tier 3 holds until tier 5", "until your next offer, at Tier 5" in desk.offer_menu(p)["subtitle"])
    p.tier, p.offers80 = 5, {5: "p"}
    ok("a tier won back is not asked again", desk._offer_again(p) == "p" and "rest of the season" in desk.offer_menu(p)["subtitle"])
    p.tier = t
# promises
H = gp.HEART
A = __import__("grindline_heart").ACT_WEEKS
lo = A[2][0]
H.kept, H.broken = [{"_week80": lo}, {"_week80": lo + 1}, {"_week80": lo, "coach": True}], []
H._word_kept(2)
two = (H.word_act, H.word_plus)
H.broken = [{"_week80": lo + 1}]
H._word_kept(2)
ok("every promise of an act kept: +2 at interviews; one broken: none", two == (2, 2) and H.word_plus == 0, str(two))
H.word_act, H.word_plus, H.interview = 2, 2, 0
parts = dict(gp.interview_parts(p)[3])
ok("the interview names it, and uses it more than once", parts.get("Your word") == 2 and H.interview_bonus() == 2 and H.interview_bonus() == 2, str(parts))
# polymath
import grindline076 as g76
p.completed_tracks = []
r = g76.race(p, gp.PLAY["data"], gp.PLAY["prices"], gp.PLAY["deeds_by_id"], 10, 6)["paths"]["polymath"]["pct"]
ok("Polymath shows 40 at most with no track done", r <= 40, r)
# insurance
if desk is not None:
    got = []
    desk._ask, _a = (lambda m, *k: (got.append(m), "m" if len(got) == 1 else "")[1]), desk._ask
    p.subscriptions.discard("insurance")
    desk.run_insurance(p, {})
    desk._ask = _a
    ok("the Everything Plan is at the insurance desk", "insurance" in p.subscriptions and any(o.get("plan") for o in got[0]["options"]))
    ls = []
    rl._ask, _r = (lambda m, *k: (ls.append(m), "")[1]), rl._ask
    rl._home_life(p, {})
    rl._ask = _r
    ok("and not in Home Life", not any(o.get("membership") == "insurance" for o in ls[0]["options"]))
# property
pr = gp.PROPERTY
if pr is not None and pr.by_front:
    i, lot = next((i, l) for i, l in pr.by_front.items())
    pr.owner.pop(lot["id"], None)
    pr.is_unlocked = lambda q: True
    p.pos = i
    m = pr.list_menu(p)
    ok("the lot you stand on can be bought from the Property page", m["options"][0]["key"] == "b" and m["options"][0]["lot_id"] == lot["id"], str(m["options"][0]))

# hand play and the team's last finds
import json, random
ok("the wrong-way event that ends on START opens the property desk", rl.is_on("start_by_detour"))
H.me = p
q = next(x for x in gp.PLAY["players"] if x is not p)
c = H.ctx
own, ds = c["deed_owners"], c["deeds_by_id"]
keep = dict(own)
own.clear()
did = min(ds, key=lambda d: ds[d]["cost"])
own[did] = q
q.deeds[did] = {"mortgaged": False}
p.cash = 0
none = H._cheap_rival_deed()
p.cash = ds[did]["cost"]
got = H._cheap_rival_deed()
n = len(told)
H._buy_rival_deed()
ok("a rival's deed at half price is offered when you can pay, and the window says whose it was", none is None and got == (did, q, ds[did]["cost"] / 2.0)
   and own[did] is p and any(t == "The deed is yours" and q.name.split()[0] in ls[0] and "$" in ls[0] for t, ls, _ in told[n:]), str((none, got, told[n:])))
own.clear(); own.update(keep)
sk = getattr(gp, "SKILLS", None) or gp.R17.get("skills")
p.standing, cash = 30, p.cash
none = sk._own(p, clout=4)
ok("an ability adds nothing to a full meter, and pays nothing", not none.get("clout") and p.cash == cash, str((none, p.cash - cash)))
bk = gp.R17.get("brink")
gp.BRINK.clear()
for win, (mine, his) in {"same": (20, 20), "you_first": (20, 21), "they_first": (21, 20)}.items():
    gp.BRINK[id(p)], gp.BRINK[id(q)] = ("Four-Meter Finish", mine), ("Four-Meter Finish", his)
    bk.windows = [((p, "On the Brink", ["x"]), {})]
    bk._both([p, q], gp.PLAY["prices"], ds)
    ls = bk.windows[-1][0][2]
    ok(f"both On the Brink ({win}): the window says what settles it", len(ls) == 2 and gp._short_seat_name(q) in ls[1], str(ls))
bk.windows = []
gp.BRINK.clear()
ev = next(e for e in gp.PLAY["data"]["events"] if e["id"] == "ev_windfall")
ok("Algorithmic Windfall pays $50 a point", rl.windfall(ev) == 50 and not any("$80" in x for t, ls, _ in told for x in ls if t.startswith("Algorithmic")))
pool = [e for e in gp.PLAY["data"]["events"] if e["kind"] != "rival"]
rl.city = [e["id"] for e in pool[:6]]
seen = [rl.stand_in(random.Random(i), pool)["id"] for i in range(3)]
ok("an event that steps in is not one of the last four, and is written down", seen[0] not in [e["id"] for e in pool[2:6]] and len(set(seen)) == 3 and rl.city[-3:] == seen, str(seen))
ok("Boardwalk Jackpot's card says what it pays", "$3,500" not in gp.card_text_info("r_flash_windfall")["effect_line"] and "$1,500" in gp.card_text_info("r_flash_windfall")["effect_line"])
names = {i: b["name"] for i, b in enumerate(gp.PLAY["data"]["board_spaces"])}
tx = [x for x in (lambda j: j if isinstance(j, list) else next(v for v in j.values() if isinstance(v, list) and v and "idx" in v[0]))(json.load(open("grindline_squares_text.json", encoding="utf-8")))]
ok("a square's window has the square's own name", not [x["idx"] for x in tx if x.get("text", {}).get("title") not in (None, names.get(x["idx"]))], str([x["idx"] for x in tx if x.get("text", {}).get("title") not in (None, names.get(x["idx"]))]))
import grindline_labels080 as LB
ok("the top bar counts the week's change from Monday morning", gp.PLAY.get("monday_cash") and gp.PLAY["monday_cash"][0] == gp.PLAY["week"])
q16 = open("grindline_ui0716.py", encoding="utf-8").read()
ok("Quit to Desktop asks first", 'quit_until' in q16 and q16.index("Press again to quit") < q16.index("application.quit()"))
ok("a name label that would be half covered is put away, and you come first",
   LB.keep([("you", (0, 0, 2, 1)), ("tanner", (1, 0, 3, 1)), ("santa", (5, 0, 7, 1)), ("clown", (8, 0, 9, 1)), ("gone", None)], [(6, 0, 7.5, 2)]) == ["you", "clown"])
topic = next(t for t in json.load(open("grindline_libhelp/help_topics.json", encoding="utf-8"))["topics"] if t["id"] == "character_creation")
ok("Help knows the nine welcome pages", "nine short pages" in topic["body"][0])

# a season begun in step 2 keeps its rules
B.season(seed=77, style="careful", mode="classic_24", folder=HERE, keep=True, rules="0800s2")
rl = RL.on()
ok("a step 2 season keeps step 2's rules", rl is not None and not any(rl.is_on(k) for k in ("polymath_marks", "coffee_pays_out", "deal_sheet_rests", "jackpots", "offer_once", "kept_word", "weakest_plain", "one_insurance_desk", "buy_where_you_stand",
                                                                                                      "start_by_detour", "deed_named", "abilities_no_money", "windfall_pays", "stand_in_rests", "moved_told_first"))
   and next(c for c in gp.DECK.pool["rare"] if c["id"] == "r_flash_windfall")["cash_d20"]["20"] == 3500 and gp.HEART.word_plus == 0)
print("ALL PASS" if not BAD else f"{BAD} FAILED")
sys.exit(1 if BAD else 0)

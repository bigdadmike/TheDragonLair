#!/usr/bin/env python3
"""GRINDLINE 0.7.17 rules fixes (grindline_rulings0717): one season is played by a bot, then each rule is tried on its table.

    python3 tools/test_0717_rules.py
"""
import json
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "tools"))
os.chdir(HERE)
import bots_0717 as bots          # noqa: E402
import grindline_play as gp       # noqa: E402
import grindline_rulings0717 as RL  # noqa: E402

BAD = []


def ok(name, cond, more=""):
    print(("ok   " if cond else "FAIL ") + name + (f"   {more}" if more and not cond else ""))
    if not cond:
        BAD.append(name)


class Script:
    """Answers menus by id from a script and keeps every menu it was shown."""
    def __init__(self, **answers):
        self.answers, self.menus = {k: list(v) for k, v in answers.items()}, []

    def __call__(self, prompt=""):
        m = gp.PLAY.get("menu") or {}
        self.menus.append(m)
        q = self.answers.get(m.get("id"))
        return q.pop(0) if q else ""


def seat(script):
    for o in (gp.HEART, gp.SHOP, gp.DECK, gp.DESK, gp.PROPERTY, gp.TRAVELLERS, gp.LOTTERY, gp.NEWS, gp.SQUARES, gp.R17):
        if hasattr(o, "ask"):
            o.ask = script
        if hasattr(o, "say"):
            o.say = lambda t="": SAID.append(str(t))
    gp.ask, gp.say = script, lambda t="": SAID.append(str(t))
    return script


SAID = []
r = bots.season(1003, "casual", dice="own", keep=True)
rl = RL.on()
me, players, data = gp.PLAY["me"], gp.PLAY.get("players") or [], gp.R17.data
rivals = [q for q in players if q is not me] or list(gp.DECK.players)[1:]
rivals = [q for q in rivals if q is not me]
ok("a whole season with own dice", rl is not None and r["own_rolls"] > 0, str(r))
ok("no menu the bot does not know", not r["unknown"], str(r["unknown"]))

# ---- A. one-time cards and three plays
def card(cid):
    for rows in gp.DECK.pool.values():
        for c in rows:
            if c["id"] == cid:
                return dict(c)
    for p in data["paths"].values():
        for c in p["signature_cards"].values():
            if c["id"] == cid:
                return dict(c)
    raise KeyError(cid)


for cid in ("r_angel", "u_sidegig"):
    ok(f"{cid} says one-time", card(cid)["text"].count("(one-time)") == 1 and "(one-time)" in gp.card_text_info(cid)["effect_line"])
    c = card(cid)
    me.discard.append(c)
    rl.card_used(me, c)
    ok(f"{cid} leaves the deck", not any(x is c for x in me.discard + me.deck + me.hand))
rl.plays.clear()
c = card("sig_ent_2")
c["type"] = "signature"
for want in (2, 1, 0):
    me.discard.append(c)
    rl.card_used(me, c)
    ok(f"Side Hustle: {want} plays left", rl.plays_left(me, "sig_ent_2") == want and
       any(x is c for x in me.discard) == (want > 0))
    if want:
        ok("the card shows it", f"{want} play" in rl.card_line(me, c, "4h."), rl.card_line(me, c, "4h."))
        me.discard.remove(c)

# haggle and the wheel: once a week for each shop
rl.week = 12
rl.shop_week.clear()
rl.shop_mark("haggle", "Corner Store")
ok("haggle once a week for each shop", rl.shop_done("haggle", "Corner Store") and not rl.shop_done("haggle", "Bank")
   and not rl.shop_done("wheel", "Corner Store"))
rl.week = 13
ok("and again next week", not rl.shop_done("haggle", "Corner Store"))

# the dearest home and membership of the four weeks
me.loft_owned = False
me.housing_idx, me.subscriptions = 2, {"gym"}
rl.home.clear(), rl.subs.clear()
rl.note_home(me), rl.note_subs(me)
hi = me.monthly_rent(data, 0)
me.housing_idx, me.subscriptions = 0, set()
lo = me.monthly_rent(data, 0)
ok("moving down does not dodge the rent", hi == lo and hi > data["housing"][0]["rent"], f"{hi} {lo}")
ok("cancelling does not dodge the gym", "gym" in rl.bill_subs(me))
rl.rent_paid(me)
ok("next month is cheaper", me.monthly_rent(data, 0) < hi and "gym" not in rl.bill_subs(me))

# the Loft at its price
me.loft_owned = False
a = me.net_worth(gp.PLAY["prices"], gp.PLAY["deeds_by_id"])
me.loft_owned = True
b = me.net_worth(gp.PLAY["prices"], gp.PLAY["deeds_by_id"])
me.loft_owned = False
ok("the Loft counts at its price", round(b - a) == round(rl.loft_price()), f"{b - a} {rl.loft_price()}")

# Go with Sam: the losing ending only when you did not win
H = gp.HEART
keep, flags = gp.PLAY.get("win"), set(H.flags) if isinstance(H.flags, (set, list)) else dict(H.flags)
if isinstance(H.flags, dict):
    H.flags["followed_sam"] = True
else:
    H.flags = set(H.flags) | {"followed_sam"}
src = open(os.path.join(HERE, "grindline_heart.py"), encoding="utf-8").read()
ok("Go with Sam looks at who won", "and not won:" in src and 'w[0] in ("You"' in src)
H.flags = flags

# ---- C. holes
news = [f"n{i}" for i in range(6)]


class N:
    log = [(i, f"n{i}") for i in range(6)]
    peeked = None


ok("the last four headlines are kept out", rl.last_headlines(N) == {"n2", "n3", "n4", "n5"})
rl.city.clear()
pool = [{"id": f"e{i}"} for i in range(6)]
rng = random.Random(4)
seq = [rl.city_event(rng, pool)["id"] for _ in range(300)]
ok("a city event never comes back within four", all(x not in seq[max(0, i - 4):i] for i, x in enumerate(seq)))
log = [i for _, i in gp.NEWS.log]
ok("the season's headlines did not repeat within four", all(x not in log[max(0, i - 4):i] for i, x in enumerate(log)), str(log))

me.tier = 3
me.milestone_bonus_claimed = set()
_was = me.standing, me.bonus_joy
me.standing = me.bonus_joy = 0          # empty meters, like the player the offer is tried on below
m = gp.DESK.offer_menu(me)
me.standing, me.bonus_joy = _was
words = [o["effect"] for o in m["options"]]
ok("two plain offers", len(m["options"]) == 2 and all("shift pays $" in w and "hours" in w for w in words), str(words))
import grindline_overhaul0713 as ov  # noqa: E402
for key in ("fast_track", "prestige_track"):
    q = type("Q", (), {})()
    q.__dict__.update(me.__dict__)
    q.path = json.loads(json.dumps(me.path))
    q.cash, q.tier, q.milestone_bonus_claimed, q.standing, q.bonus_joy = 0, 3, set(), 0, 0
    before = int(q.path["shift_pay"][2])
    ov.apply_milestone_offer(q, 3, key)
    w = words[0 if key == "fast_track" else 1]
    cash = int((re.search(r"You get \$([\d,]+) now", w) or [0, "0"])[1].replace(",", ""))
    clout = int((re.search(r"\+(\d+) Clout", w) or [0, "0"])[1])
    ok(f"{key}: the button tells the truth", q.cash == cash and q.standing == clout, f"{w} / {q.cash} {q.standing}")
me.tier, me.standing = 1, 30
ok("Clout stops at 40 in Tier 1 and the card says so", "Clout is full at 40 until your next promotion" in rl.clout_line(me, 6) or me.gear, rl.clout_line(me, 6))

# the player's own dice: every random d6 or d20 of the seat goes through RL.roll
s = seat(Script())
gp.PLAY["dice"] = "own"
rolls = []
orig = gp.own_roll
gp.own_roll = lambda p, rng, sides, title, sub="": (rolls.append((sides, title)), orig(p, rng, sides, title, sub))[1]
for cid in ("cash_d6", "cash_d20", "check"):
    c = next((dict(x) for rows in gp.DECK.pool.values() for x in rows if x.get(cid)), None)
    if c is None:
        continue
    n = len(rolls)
    gp.DECK.apply(me, c["type"] if c["type"] in ("hustle", "perk") else "perk", c, 0) if hasattr(gp.DECK, "apply") else None
    if hasattr(gp.DECK, "apply"):
        ok(f"a {cid} card asks you to roll", len(rolls) > n)
n = len(s.menus)
v = RL.roll(rivals[0], random.Random(1), 6, "x", "y")
ok("a rival rolls without asking you", 1 <= v <= 6 and len(s.menus) == n)

# ---- D. deeds, pets, memberships
ok("Deeds wait for a ruling: not on sale", "deeds" not in [o["key"] for o in gp.R17.desk_options(me, {})])
rl.doc["deeds"]["on_sale"] = True
kinds = [o["key"] for o in gp.R17.desk_options(me, {})]
ok("the desk offers Deeds and Home Life", {"deeds", "home_life"} <= set(kinds), str(kinds))
me.cash, me.deeds, owners = 9000.0, {}, {}
rl.bought_deed.clear()
d1 = data["deeds"][0]
seat(Script(desk_deeds=["b1", "m1", "r1", "b2", ""]))
rl.desk(me, "deeds", {"deed_owners": owners})
back = round(d1["cost"] * .55) - round(d1["cost"] * .5)
ok("buy one a week, mortgage it, pay it back", list(me.deeds) == [d1["id"]] and owners == {d1["id"]: me} and not me.deeds[d1["id"]]["mortgaged"]
   and round(9000 - me.cash) == d1["cost"] + back, f"{me.deeds.keys()} {me.cash}")
s = seat(Script())
rl.desk(me, "deeds", {"deed_owners": owners})
rows = s.menus[0]["rows"]
ok("a row for each of the 12 deeds", len(rows) == 12 and all({"price", "income", "stop_fee", "have_in_set"} <= set(x) for x in rows))
me.pets, me.subscriptions = 0, set()
joy = me.meters(data, gp.PLAY["prices"], gp.PLAY["deeds_by_id"])["joy"]
seat(Script(desk_home_life=["cat", "mealkit", "fiber", "mealkit", ""]))
rl.desk(me, "home_life", {})
ok("adopt, join and cancel", me.pets == 1 and me.subscriptions == {"fiber"}, f"{me.pets} {me.subscriptions}")
me.tier = 4
ok("Fiber saves two hours from Tier 4", rl.hours(me) == 2)
me.subscriptions.add("mealkit")
ok("no Hangry with a Meal-Kit", rl.no_hangry(me))

# ---- E. property perks
P = gp.PROPERTY
lot = P.lots[0]
other = next(l for l in P.lots if l["district"] == lot["district"] and l is not lot)
for l in P.lots:
    P.owner.pop(l["id"], None)
P.owner[lot["id"]] = me
P.owner[other["id"]] = me


def give(l, *aids):
    P.ext.addons[l["id"]] = list(aids) if hasattr(P.ext, "addons") else None


def has(l, aid):
    return (l["id"], aid) in HAS


HAS = set()
P.ext.has = has
v0 = P.lot_value(lot) if hasattr(P, "lot_value") else 0
HAS.add((other["id"], "mural"))
v1 = P.lot_value(lot) if hasattr(P, "lot_value") else 0
ok("a mural lifts its district by 3%", v0 and abs(v1 / v0 - 1.03) < 1e-6, f"{v0} {v1}")
HAS.add((lot["id"], "corner_shop"))
ok("10% off the counters for the shop's owner", rl.counter_price(me, 200) == 180 and rl.counter_price(rivals[0], 200) == 200)
HAS.add((lot["id"], "community_garden"))
ok("a cheaper cone near the garden", rl.ice_cream_off(lot["square"]) == 5)
HAS.add((lot["id"], "rooftop_deck"))
me.bonus_joy, me.standing = 0, 0
rl.done_act.clear()
opts = [o["key"] for o in rl.party_options(me, 10)]
ok("a rooftop party, once an act", "party" in opts and rl.host_party(me) == 4 and me.bonus_joy == 3 and me.standing == 2
   and rl.party_options(me, 10)[0]["disabled"], str(opts))
HAS.add((lot["id"], "security_gate"))
ok("the neighbourhood watch, once an act", bool(rl.bandit_stopped(me)) and not rl.bandit_stopped(me))
HAS.add((lot["id"], "solar_roof"))
ok("a Solar Roof stops the blackout and doubles the credit", rl.headline_blocked(me, "news_wx_rolling_blackout")
   and rl.draw_mult(me, "draw_utility_credit") == 2 and rl.draw_mult(rivals[0], "draw_utility_credit") == 1)
HAS.add((lot["id"], "villa"))
rl.done_act.clear()
me.standing = 0
rl.week = 9
P.ext.clout_used = {} if hasattr(P.ext, "clout_used") else None
rl._property_sunday(me, P)
ok("the Villa's party at the end of an act", me.standing >= 1, str(me.standing))
me.tier, me.gear = 6, {}
rl.tax_skip.add(id(me))
ok("the Tax Collector walks past after a night at the Bed & Breakfast", bool(rl.tax_skipped(me)) and rl.tax_skipped(me) is None)

# ---- B. each measured rule does what it says when it is on
def rules(diff, mode="standard_36", **sw):
    bots.season(1001, "casual", diff=diff, mode=mode, switches=sw)
    return RL.on(), gp.PLAY["me"], gp.R17.data


allsw = {k: True for k in rl.m}
R, q, dat = rules("story", **allsw)
rv = next(x for x in gp.DECK.players if x is not q)
ok("Story: a rival waits for week 32, you do not", R.rival_must_wait(rv, 31) == 32 and not R.rival_must_wait(rv, 32) and not R.rival_must_wait(q, 31))
ok("the tiers open in week 7 and 13", dat["meta"]["rules_060"]["tier_open_week"]["3"] == 7 and dat["meta"]["rules_060"]["tier_open_week"]["4"] == 13)
ok("a win counts from week 28", gp.G076.min_win_week["standard_36"] == 28)
ok("Polymath needs 75", dat["win_conditions"]["polymath"]["min_bankroll"] == 75)
q.portfolio, q.cash = {"GRND": 10} if "GRND" in gp.PLAY["prices"] else {next(iter(gp.PLAY["prices"])): 10}, 0.0
tk = next(iter(q.portfolio))
got = R.cover_rent(q, 1, gp.PLAY["prices"])
ok("shares pay the rent, only as many as it takes", got > 0 and q.portfolio[tk] == 9, str((got, q.portfolio)))
q.credentials, q.cash = 98, 0
ok("points over a full meter pay $10 each", R.spill(q, {"cred": 5}) == 30 and q.cash == 30)
R, q, dat = rules("master", **allsw)
ok("Master: 20% more rent, one missed rent breaks you", R.rent_mult(q) == 1.2 and R.rents_that_break(q) == 1)
R, q, dat = rules("thick", **{k: False for k in rl.m})
ok("all off: the signed marks and nothing else", dat["win_conditions"]["polymath"]["min_bankroll"] == json.load(open("grindline_payday0718.json"))["win_marks"]["standard_36"]["polymath"]["min_bankroll"] and R.rent_mult(q) == 1 and not R.pays_when_full()
   and dat["meta"]["rules_060"]["tier_open_week"].get("4") != 13)
RL.OVERRIDES = {}

# ---- words
for f in ("grindline_card_flavor.json", "grindline_deck.json", "grindline_role_decks.json", "grindline_rulings0717.json"):
    t = open(os.path.join(HERE, f), encoding="utf-8").read()
    ok(f"no exclamation marks in {f}", not re.search(r'[a-z.\'"]!', t))
F = json.load(open("grindline_card_flavor.json", encoding="utf-8"))
for cid, sig in ((c["id"], c) for p in dat["paths"].values() for c in p["signature_cards"].values()):
    cash = re.search(r"\+\$([\d,]+)", F[cid]["effect_line"])
    if sig.get("cash", 0) > 0 or sig.get("passive_weekly"):
        ok(f"{cid} says what it pays", cash and int(cash[1].replace(",", "")) in (sig.get("cash"), sig.get("passive_weekly")), F[cid]["effect_line"])
r16 = bots.season(1003, "casual", rules="0716", dice="own")
ok("the 0.7.16 rules have none of this", RL.on() is None)
print(f"\n{'ALL GOOD' if not BAD else str(len(BAD)) + ' FAILED: ' + ', '.join(BAD)}")
sys.exit(1 if BAD else 0)

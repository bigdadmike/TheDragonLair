#!/usr/bin/env python3
"""GRINDLINE 0.7.17: Weekend Projects, Rival Favors, the keepsakes, the signposts and the Help words, without a screen.

    python3 tools/test_0717_projects.py          (about 2 minutes)

A scripted player answers every question of the text game, so these are whole seasons through the real engine.
"""
import builtins
import contextlib
import io
import json
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import grindline_play as gp                                                       # noqa: E402

FAILS = []


def check(ok, what):
    print(("ok    " if ok else "FAIL  ") + what)
    if not ok:
        FAILS.append(what)


class Player:
    """Answers questions. project: which of the four to pick (a key), favor: y or n. Keeps every answer and event."""

    def __init__(self, project="1", favor="y", stop_week=None, replay=None):
        self.project, self.favor, self.stop, self.replay = project, favor, stop_week, list(replay or [])
        self.replaying = bool(replay)
        self.answers, self.menus, self.seen = [], [], []

    def __call__(self, prompt=""):
        menu = gp.current_menu()
        wk = int(gp.PLAY.get("week") or 0)
        if self.stop and wk >= self.stop:
            raise SystemExit("stop")
        if self.replay:
            a = self.replay.pop(0)
        else:
            a = self.think(menu, str(prompt), wk)
        self.answers.append(a)
        if len(self.answers) > 6000:
            raise SystemExit(f"the scripted player is going round in circles at {menu and menu['id']}")
        if menu:
            self.seen.append((wk, menu["id"], a, menu))
        return a

    def think(self, menu, prompt, wk):
        if not menu:
            return ""
        mid = menu["id"]
        if mid == "human_pick":
            o = next((d for d in menu["desk"] if d["key"] == "projects"), None)
            part = gp.R17.get("projects") if gp.R17 else None
            me = gp.PLAY["me"]
            tried = any(w == wk and m == "desk_projects" for w, m, _a, _x in self.seen)
            if self.project and o and not o["disabled"] and not tried and (part.active(me) or len(part.done(me)) < 1):
                return "o"
            live = [x for x in menu["options"] if x["act"] not in ("end_week",) and not x["disabled"] and not x["overtime"]]
            keep = [x for x in live if str(x["card_id"]).startswith("ks_")]
            return (keep or live)[0]["key"] if live else "e"
        if mid == "project_pick":
            return self.project
        if mid == "desk_projects":
            return next((x["key"] for x in menu["options"] if x["key"] and not x["disabled"]), "")
        if mid == "favor_offer":
            return self.favor
        if mid.startswith("desk_") or len(self.answers) > 4000:      # the scripted player does not shop
            return ""
        if mid == "deck_retire":                    # the scripted player never throws a keepsake away
            return next((x["key"] for x in menu["options"] if x["key"] and not x.get("disabled")
                         and not any(n in str(x.get("label")) + str(x.get("button_label")) for n in ("Tune-Up Kit", "Fresh Basket", "Press Clippings", "Festival Pass"))), "")
        o = next((x for x in menu.get("options") or [] if x["key"] and not x.get("disabled")), None)
        return o["key"] if o else ""


def season(player, seed=7, args=()):
    old_in, old_argv = builtins.input, sys.argv
    builtins.input = gp.ask = player
    sys.argv = ["grindline_play.py", "--seed", str(seed), "--path", "tech", "--difficulty", "thick", "--dice", "system",
                "--players", "1", *args]
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            gp.main()
    except SystemExit as exc:
        if str(exc) != "stop":
            raise
    finally:
        builtins.input, sys.argv = old_in, old_argv
    player.text = buf.getvalue()
    player.end = [(p.name, round(p.cash, 2), p.tier, p.standing, p.bonus_joy, p.credentials, p.pos, sorted(c.get("id", "") for c in p.deck + p.hand + p.discard))
                  for p in gp.PLAY["players"]]
    return player


def events(kind):
    return [(w, s, e) for w, m in (gp.PLAY.get("week_events_by_week") or {}).items() for s, l in m.items() for e in l if e.get("kind") == kind]


def all_cards(p):
    return p.deck + p.hand + p.discard


# ------------------------------------------------------------------------------------------ 1. a whole season, played
def test_season():
    a = season(Player(project="2"), seed=7)
    part, me = gp.R17.get("projects"), gp.PLAY["me"]
    ids = [m for _w, m, _a, _x in a.seen]
    steps = [w for w, m, ans, x in a.seen if m == "desk_projects" and ans == "1"]
    check("project_pick" in ids and min(w for w, m, _a, _x in a.seen if m == "project_pick") == 3, "the picker opens in week 3, not before")
    check(len(steps) == 3 and len(set(steps)) == 3, f"three steps in three different weeks: {steps}")
    check(part.done(me) == ["proj_backyard_greenhouse"], "the greenhouse is finished")
    check(sum(1 for c in all_cards(me) if c.get("id") == "ks_fresh_basket") == 1, "one Fresh Basket is in the deck")
    played = [w for w, m, ans, x in a.seen if m == "human_pick" and any(o["key"] == ans and o["card_id"] == "ks_fresh_basket" for o in x["options"])]
    check(len(played) >= 1, f"the Fresh Basket came up and was played in weeks {played}")
    check("Your Fresh Basket saved you $15 on food." in a.text, "Sunday says what the basket saved")
    fav = [w for w, m, _a, _x in a.seen if m == "favor_offer"]
    acts = [next(int(x["act"]) for x in gp.PLAY["data"]["meta"]["acts"] if x["weeks"][0] <= w <= x["weeks"][1]) for w in fav]
    check(1 <= len(fav) <= 4 and len(set(acts)) == len(acts), f"favors in weeks {fav}: at most one an act")
    rivals = {s for _w, s, _e in events("project_done") if s != me.name}
    check(len(rivals) >= 1, f"rivals finished projects too: {sorted(rivals)}")

    # save and resume: the same answers through a fresh season give the same season
    b = season(Player(replay=a.answers), seed=7)
    check(b.end == a.end and not b.replay, "the same answers played again give the same season, to the cent and the card")
    # ... also from the middle: the first half of the answers replayed, then the same player goes on
    half = Player(project="2", replay=a.answers[:len(a.answers) // 2])
    check(season(half, seed=7).end == a.end, "stopped half way and continued: the same season")
    # nothing leaks from one season to the next
    c = season(Player(project=None, favor="n", stop_week=2), seed=8)
    p2, me2 = gp.R17.get("projects"), gp.PLAY["me"]
    check(not p2.m.active_project and not p2.m.completed_projects and not p2.m.favor_act_used and not getattr(me2, "next_interview_bonus", 0),
          "a new season starts with no project, no favor and no interview bonus")
    return a


# ------------------------------------------------------------------------------------------ 2. rules at the desk
def bench(seed=11, week=5, args=()):
    """A season stopped at the given week, then the parts are tried by hand."""
    pl = season(Player(project=None, favor="n", stop_week=week), seed=seed, args=args)
    part, me = gp.R17.get("projects"), gp.PLAY["me"]
    ans = []
    menus = []

    def ask(_p=""):
        menus.append(gp.current_menu())
        return ans.pop(0) if ans else ""
    gp.R17.ask = gp.ask = ask
    gp.R17.say = lambda *a, **k: None
    return part, me, ans, menus


def test_desk():
    part, me, ans, menus = bench()
    d = gp.PLAY["data"]
    sq = {"Southside": 6, "Northgate": 11, "Midtown": 16, "Harborline": 27}
    me.pos, me.cash = sq["Midtown"], 500.0
    ans += ["1", "1", ""]
    h = part.desk(me, "projects", {"rem_regular": 10})
    check(h == 2 and me.cash == 475.0, f"Corner Van away from home: 2 hours and $25 (hours {h}, cash {me.cash})")
    check([m["id"] for m in menus] == ["project_pick", "desk_projects", "desk_projects"], "pick, work, see the result")
    check([m["project"]["steps"] for m in menus[1:]] == [0, 1], "the pips go from 0 to 1 of 3")
    menus.clear(); ans += ["1"]
    check(part.desk(me, "projects", {"rem_regular": 10}) == 0 and menus[0]["options"][0]["disabled_reason"] == "Done for this week",
          "only once a week")
    part.week += 1
    menus.clear(); ans += ["1"]
    check(part.desk(me, "projects", {"rem_regular": 1}) == 0 and "regular hours" in menus[0]["options"][0]["disabled_reason"], "never on overtime")
    me.cash = 10.0
    menus.clear(); ans += ["1"]
    check(part.desk(me, "projects", {"rem_regular": 9}) == 0 and "Needs $25, or stop in Southside" == menus[0]["options"][0]["disabled_reason"], "no money: says so")
    me.pos = sq["Southside"]
    ans += ["1", ""]
    check(part.desk(me, "projects", {"rem_regular": 9}) == 2 and me.cash == 10.0, "free in its home district")
    part.week += 1
    joy, n = me.bonus_joy, len(all_cards(me))
    ans.clear(); ans += ["1", ""]
    menus.clear()
    part.desk(me, "projects", {"rem_regular": 9})
    check(menus[-1]["id"] == "project_done" and me.bonus_joy == min(25, joy + 2) and len(all_cards(me)) == n + 1, "third step: +2 Joy and the card")
    kit = next(c for c in all_cards(me) if c.get("id") == "ks_tune_up_kit")
    import grindline_travellers as gt
    check(gt._is_protected_card(kit, include_role=False) and gt._is_protected_card(kit), "Bandit and Clown both leave a keepsake alone")
    me.hand, deck, disc = [kit], me.deck, me.discard
    me.deck, me.discard = [], []
    check(gp.TRAVELLERS.best_card(me)[0] is None, "the Bandit finds nothing to take when only keepsakes are there")
    other = next(p for p in gp.PLAY["players"] if p is not me)
    other.hand = [{"id": "x", "type": "shift"}]
    gp.DECK._resolve(other, me, {"name": "Swap", "aim": "steal", "steal": {"card_swap": 1}})
    check(me.hand == [kit], "a rival's card swap cannot take it either")
    me.hand, me.deck, me.discard = [], deck, disc

    # each keepsake, played
    wk = part.week
    me.cash, me.gear = 100.0, {}
    part.card_played(me, "signature", kit, wk)
    check(me.cash == 145.0, "Tune-Up Kit: +$45")
    me.gear = {"escooter": {"bargain": True, "mortgaged": False}}
    ans.clear(); ans += ["2"]
    part.card_played(me, "signature", kit, wk)
    check(me.cash == 145.0 and me.gear["escooter"]["bargain"] is False, "Tune-Up Kit: or a bargain item repaired")
    basket = part.keepsake_card("proj_backyard_greenhouse")
    me.discard.append({"id": "burnout", "type": "clutter"})
    b0 = sum(1 for c in all_cards(me) if c.get("id") == "burnout")
    part.card_played(me, "signature", basket, wk)
    check(sum(1 for c in all_cards(me) if c.get("id") == "burnout") == b0 - 1 and basket["joy"] == 1 and basket["hours"] == 0, "Fresh Basket: one Burnout gone, +1 Joy, no time")
    cash = me.cash
    part.sunday(me, wk, {})
    check(me.cash == cash + 15 and any("$15" in l for l in part.sunday_lines(me)), "Fresh Basket: $15 less for food")
    part.sunday(me, wk + 1, {})
    check(me.cash == cash + 15, "... on that Sunday only")
    before = gp.promotion_bonus(me)
    clip = part.keepsake_card("proj_neighborhood_zine")
    part.card_played(me, "signature", clip, wk)
    check(gp.promotion_bonus(me) == before + 1 and clip["clout"] == 2, "Press Clippings: +2 Clout and +1 in the odds the Career Desk shows")
    me.tier = 1
    gp.promotion_interview(me, random.Random(1), d)
    check(getattr(me, "next_interview_bonus", 0) == 0, "... spent on the next interview")
    fest = part.keepsake_card("proj_harbor_lanterns")
    gr = gp.G076.grudges
    gr.hold[id(other)] = {"target": me, "since": wk, "why": "test"}
    part.card_played(me, "signature", fest, wk)
    check(gr.grudge_of(other) is None and fest["draw"] == 1 and fest["joy"] == 2, "Festival Pass: +2 Joy, one card, and the grudge is gone")
    hand = len(me.hand)
    gp.DECK.after_play(me, "signature", fest, gp.DECK.ctx)
    check(len(me.hand) == hand + 1, "... and the card is really drawn")


# ------------------------------------------------------------------------------------------ 3. favors
def favor(part, me, ans, menus, name, answer="y"):
    q = next(p for p in gp.PLAY["players"] if p.name == name)
    for p in gp.PLAY["players"]:
        if p is not me:
            p.pos = gp._GB.BOARD.step(me.pos, 15)
    q.pos = me.pos
    part.m.favor_act_used.clear()
    menus.clear(); ans.clear(); ans += [answer, ""]
    return q, part.land(me, me.pos, {"rem": 20})


def test_favors():
    part, me, ans, menus = bench()
    me.cash = 500.0
    q0 = next(p for p in gp.PLAY["players"] if p.name == "Tanner Vance")
    gp.G076.grudges.hold[id(q0)] = {"target": me, "since": part.week, "why": "test"}
    q, h = favor(part, me, ans, menus, "Tanner Vance")
    check(h == -1 and me.cash == 560.0 and gp.G076.grudges.grudge_of(q) is None, "Tanner: 1 hour, +$60, the grudge is gone")
    check(part.land(me, me.pos, {"rem": 20}) == 0, "a second favor in the same act never comes")
    st, b = me.standing, gp.promotion_bonus(me)
    q, h = favor(part, me, ans, menus, "Sloane Mercer")
    check(h == -1 and me.cash == 515.0 and me.standing == st + 1 and gp.promotion_bonus(me) == b + 2, "Sloane: $45, +1 Clout, +2 interview")
    q, h = favor(part, me, ans, menus, "Devon Cho", "n")
    check(h == 0 and me.cash == 515.0 and [m["id"] for m in menus] == ["favor_offer"], "no thanks costs nothing")
    me.discard.append({"id": "burnout", "type": "clutter"})
    n = sum(1 for c in all_cards(me) if c.get("id") == "burnout")
    q, h = favor(part, me, ans, menus, "Devon Cho")
    check(h == -1 and sum(1 for c in all_cards(me) if c.get("id") == "burnout") == n - 1, "Devon: 1 hour, one Burnout gone")
    check(menus[-1]["tip"]["headline"] and menus[-1]["tip"]["market"], "Devon: the tip is in the window")

    # is the tip true? play a season where the player takes Devon's walk, and look at the Monday after
    told = 0
    for seed in range(20, 60):
        pl = Player(project=None, favor="y")
        real = {}
        import grindline_market0717 as gm
        roll = gm.Market.roll

        def spy(self, rng, prices, week, _r=roll):
            s = _r(self, rng, prices, week)
            real[week] = (s, [e["item"].get("headline") for e in gp.NEWS.active])
            return s
        gm.Market.roll = spy
        try:
            season(pl, seed=seed, args=("--mode", "classic_24"))
        finally:
            gm.Market.roll = roll
        for w, m, _a, x in pl.seen:
            if m == "favor_result" and x.get("tip") and w + 1 in real:
                s, heads = real[w + 1]
                word = {1: "crash", 2: "weak", 3: "weak", 10: "good", 11: "good", 12: "boom"}.get(s, "quiet")
                told += 1
                if x["tip"]["headline"] not in heads or word not in x["tip"]["market"]:
                    check(False, f"seed {seed} week {w}: Devon said {x['tip']}, Monday was {s} {heads}")
        if told >= 20:
            break
    check(told >= 20, f"Devon's tip was true every time ({told} Mondays)")


def test_family_table():
    part, me, ans, menus = bench(args=("--expansions", "family_table"))
    me.cash = 500.0
    check(part.r.family, "Family Table is on")
    j = me.bonus_joy
    q, h = favor(part, me, ans, menus, "Tanner Vance")
    check(h == -1 and me.cash == 560.0 and me.bonus_joy == min(25, j + 1), "Family Table: Tanner also gives +1 Joy")
    q, h = favor(part, me, ans, menus, "Sloane Mercer")
    check(me.cash == 535.0, "Family Table: Sloane costs $25")
    q, h = favor(part, me, ans, menus, "Devon Cho")
    check(h == 0, "Family Table: Devon's walk takes no time")
    check("grudge" not in part.keepsake_words(part._proj("proj_harbor_lanterns")["keepsake"]), "no word of grudges where there are none")


def test_modes():
    part, me, ans, menus = bench(week=4, args=("--mode", "extended_48"))
    check(part.opens_week() == 4, "48 weeks: projects open in week 4")
    part, me, ans, menus = bench(week=4, args=("--mode", "endless"))
    part.week_open(40, gp.PLAY["players"])
    check(part.rules["max_completed_per_season"] == 6, "Endless: three projects a year since 0.7.18")


def test_words():
    import re
    part = gp.R17.get("projects")
    blob = json.dumps(part.text) + open(os.path.join(ROOT, "grindline_projects0717.py"), encoding="utf-8").read()
    shown = json.dumps(part.text, ensure_ascii=False)
    check("!" not in shown, "no exclamation marks in the stories")
    check(not re.search(r"\b(CTSE|OT|Cred|Disc|T2)\b|\dh\b", shown), "no shorthand in the stories")
    for f in ("proj_corner_truck", "proj_backyard_greenhouse", "proj_neighborhood_zine", "proj_harbor_lanterns", "favor_tanner_swap", "favor_sloane_intro", "favor_devon_tip"):
        if not os.path.isfile(os.path.join(ROOT, "art", "ui_0715", f + ".png")):
            check(False, f"picture {f}")
    check(True, "seven pictures are there")


def test_signposts():
    from types import SimpleNamespace as NS
    import grindline_ux0713 as ux
    with open("grindline_data.json", encoding="utf-8") as f:
        d = json.load(f)
    # overtime: the words follow the engine's rule
    check([ux.overtime_burnout(*a)[1] for a in ((28, 28), (29, 28), (33, 28, 1), (36, 28, 2))] == [0, 1, 1, 0], "overtime: one Burnout a card, never a third")
    check(ux.overtime_burnout(33, 28, 1, family_table=True) == (True, 0), "overtime: one a week at the Family Table")
    check(ux.overtime_note(28, 28) == "" and "1 Burnout" in ux.overtime_note(30, 28), "overtime: words only when there is overtime")
    # promotion
    need = int(d["tiers"][1]["cred_floor"])
    yes = NS(tier=1, credentials=need, promo_attempt_week=0)
    check(ux.promotion_ready(yes, d, 5, 4) and not ux.promotion_ready(yes, d, 5, 3), "Promotion ready needs 4 hours")
    check(not ux.promotion_ready(NS(tier=1, credentials=need - 1, promo_attempt_week=0), d, 5, 9)
          and not ux.promotion_ready(NS(tier=1, credentials=need, promo_attempt_week=5), d, 5, 9), "... the Credentials, and no try this week")
    # rides
    cat = {g["id"]: g for g in d["gear"]}
    rides = [g for g in ("escooter", "hatchback", "suv") if g in cat]
    if len(rides) >= 2:
        low, high = NS(gear={rides[0]: {"mortgaged": False}}), NS(gear={rides[-1]: {"mortgaged": False}})
        a, b = ux.transport_note(low, rides[-1], cat), ux.transport_note(high, rides[0], cat)
        check("You get $" in a and a.startswith("Replaces your") and b == "You already own better.", f"rides: {a} / {b}")
        check(ux.transport_note(NS(gear={}), rides[0], cat) == "", "rides: nothing to say for the first one")
    # draw
    check(ux.chance_words(3, 21) == "1 in 7" and ux.chance_words(0, 21) == "no chance yet", "Weekly Draw: chance in plain words")
    # road watch, on the real board
    bench()
    bd = gp._GB.BOARD
    tv = NS(pos={"bandit": bd.step(6, 3), "tax_man": bd.step(6, 7)})
    w = ux.road_watch(6, tv, bd)
    check([(n, t) for n, t, _ in w] == [(3, "bandit")] and ux.road_watch_rolls(w) == "A 3 lands you on the Bandit.", "Road Watch: 3 ahead is shown, 7 ahead is not")
    check(ux.road_watch(6, tv, bd, family_table=True) == [], "Road Watch: no Bandit at the Family Table")


def test_help():
    import re
    sys.path.insert(0, os.path.join(ROOT, "grindline_libhelp"))
    from helpdex import Help
    h = Help()
    check(h.unresolved == [], f"Help: every number is found ({h.unresolved[:3]})")
    ids = set(h.by_id)
    check({"projects", "favors", "stocks", "funds", "k401"} <= ids, "Help: the new topics are there")
    check(all(r in ids for t in h.topics for r in t.get("related") or []), "Help: every related link goes somewhere")
    check(all(t["status"] == "in_build" for t in h.topics), "Help: nothing is promised for later")
    allt = " ".join(t["title"] + " " + " ".join(t["paras"]) for t in h.topics)
    check("!" not in allt and not re.search(r"\b(placeholder|Gandor|Clock's|iron-grind|hot-seat)\b", allt), "Help: no exclamation marks, no team talk")
    k = h.get("k401")["paras"]
    with open("grindline_payday0718.json", encoding="utf-8") as f:
        mk = json.load(f)
    check(f"{mk['k401']['you_pct']}%" in k[0] and f"{round(mk['k401']['early_fee'] * 100)}%" in " ".join(k), "Help: the 401k numbers come from the data file")
    st = " ".join(h.get("stocks")["paras"]) + " ".join(h.get("funds")["paras"])
    check(all(v["name"] in st for v in list(mk["market"]["companies"].values()) + list(mk["market"]["funds"].values())), "Help: all 8 stocks and 4 funds are named")
    from catalog import Catalog
    c = Catalog()
    check(len(c.search("", deck_group="Weekend Keepsakes")) == 4 and len(c.search("", deck_group="Stocks")) == 12, "Card Library: 4 keepsakes, 12 names to buy")
    with open("README.md", encoding="utf-8") as f:
        rd = f.read()
    check("Players_Guide" not in rd and "players (hot-seat)" not in rd, "README: no guide file and no hot-seat promised")
    import grindline_welcome072 as w
    g = " ".join(w.FIELD_GUIDE_LINES)
    check("!" not in g and "counters in the Market" not in g and not re.search(r"\dh\b|/wk", g), "Field Guide: plain and true")


if __name__ == "__main__":
    for fn in (test_season, test_desk, test_favors, test_family_table, test_modes, test_words, test_signposts, test_help):
        print(f"--- {fn.__name__}")
        fn()
    print("FAILED: " + str(len(FAILS)) if FAILS else "ALL PASS")
    sys.exit(1 if FAILS else 0)

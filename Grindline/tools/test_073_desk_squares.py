#!/usr/bin/env python3
"""0.7.3 engine tests: City Desk (Shop, Insurance, Stocks), landing effects on every square, and the 1d6 bump."""
import json, os, random, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
os.chdir(HERE)
import grindline_play as gp
import grindline_shop as gs
import grindline_062_systems as g62
import grindline_desk as gdk
import grindline_squares as gsq

quiet = lambda *a, **k: None
MENUS = []
gp.PLAY["on_menu"] = lambda m: MENUS.append(m.get("id"))


def scripted(answers):
    q = list(answers)

    def _ask(prompt=""):
        return q.pop(0) if q else ""
    _ask.left = q
    return _ask


def make_world(seed=3, answers=()):
    data = gp.load_data()
    ask = scripted(answers)
    gp.say = quiet
    gp.ask = ask
    gp.PLAY.update({"on": True, "auto": False, "week": 3})
    shop = gs.Shop(json.load(open("grindline_shop.json", encoding="utf-8")), seed, say=quiet, ask=ask, auto=False)
    sysm = g62.Systems062(seed=seed, enabled=True, say=quiet, ask=ask, auto=False)
    sysm.week_open(3)
    players = [gp.RivalState(r, data) for r in data["rivals"]]
    me = players[0]
    me.human = True
    me.cash = 3000
    shop.ctx = {"data": data, "prices": {}, "deeds_by_id": {}}
    shop.week_open(3, me)
    desk = gdk.Desk(data, sys062=sysm, shop=shop, say=quiet, ask=ask)
    prices = {t: c["base"] for t, c in data["market"]["tickers"].items()}
    return data, players, me, desk, sysm, shop, prices, ask


def test_desk_shop_gear():
    data, players, me, desk, sysm, shop, prices, ask = make_world(answers=["g", "escooter", ""])
    me.pos = 0
    MENUS.clear()
    cash0 = me.cash
    used = desk.run(me, "shop", {"week": 3, "rem": 40, "prices": prices})
    assert used == 1, used
    assert "escooter" in me.gear and me.cash == cash0 - 300, (me.gear, me.cash)
    assert MENUS[:2] == ["desk_shop", "desk_gear"], MENUS
    ask.left.extend(["", ""])
    assert desk.run(me, "shop", {"week": 3, "rem": 40}) == 0, "errand already paid this week"
    print("PASS: Shop window opens, Gear & Big Buys sells the E-Scooter, errand costs 1h once a week")


def test_desk_shop_store():
    data, players, me, desk, sysm, shop, prices, ask = make_world()
    me.pos = 0
    store_names = list(shop.shops.keys())
    # open the first store and buy its first special at retail
    ask.left.extend(["1", "1", ""])
    MENUS.clear()
    n_owned = len(shop.upgrades) + sum(1 for c in me.deck if c.get("type") == "item")
    cash0 = me.cash
    used = desk.run(me, "shop", {"week": 3, "rem": 40})
    assert used == 1 and MENUS[:2] == ["desk_shop", "shop_visit"], (used, MENUS)
    assert me.cash < cash0, "a store item was bought"
    print(f"PASS: Shop window opens {store_names[0]}'s full shop and completes a buy")
    # standing on a store square: free
    me.pos = shop.shops[store_names[1]]["space"]
    sysm.week_open(4)
    ask.left.extend(["2", ""])
    assert desk.run(me, "shop", {"week": 4, "rem": 40}) == 0
    print("PASS: the store you stand on is free")


def test_desk_insurance():
    data, players, me, desk, sysm, shop, prices, ask = make_world(answers=["s1", "r3", ""])
    MENUS.clear()
    assert desk.run(me, "insurance", {"week": 3}) == 0
    pol = sysm.S(me)["policies"]
    assert pol == {"care": "standard", "continuity": "cut_rate"}, pol
    assert MENUS == ["desk_insurance"] * 3, MENUS
    cash0 = me.cash
    sysm.apply_week_close_idle_and_upkeep(me, 40, 40, 3)
    assert me.cash == cash0 - (g62.POLICIES["care"]["standard"] + g62.POLICIES["continuity"]["cut_rate"])
    ask.left.extend(["c1", ""])
    desk.run(me, "insurance", {"week": 3})
    assert "care" not in sysm.S(me)["policies"]
    print("PASS: Insurance window buys Standard and Cut-Rate, bills them on Sunday, and cancels")


def test_desk_stocks():
    data, players, me, desk, sysm, shop, prices, ask = make_world(answers=["b1", "5", "s1", "1", "a", ""])
    me.pos = 2
    MENUS.clear()
    tk = list(data["market"]["tickers"])[0]
    used = desk.run(me, "stocks", {"week": 3, "rem": 40, "prices": prices})
    assert used == 1, used
    assert me.portfolio[tk] == 4, me.portfolio
    assert sysm.S(me)["auto_invest"] is True
    assert MENUS[:2] == ["desk_stocks", "desk_qty"], MENUS
    ask.left.extend([""])
    assert desk.run(me, "stocks", {"week": 3, "rem": 40, "prices": prices}) == 0, "exchange already open this week"
    me.pos = 16
    sysm.week_open(4)
    ask.left.extend([""])
    assert desk.run(me, "stocks", {"week": 4, "rem": 40, "prices": prices}) == 0, "free on #16"
    print("PASS: Stocks window buys 5, sells 1, toggles Auto-Invest; 1h first time a week, free after and on #16")


def test_desk_options_shape():
    data, players, me, desk, sysm, shop, prices, ask = make_world()
    o = desk.options(me, {"week": 3, "rem": 0, "prices": prices})
    assert [x["key"] for x in o] == ["career", "shop", "insurance", "stocks"]   # 0.7.13: Career desk first
    k = {x["key"]: x["disabled"] for x in o}
    assert k["shop"] and k["stocks"] and not k["insurance"] and not k["career"], o
    print("PASS: desk buttons grey out Shop and Stocks with no hours left, Insurance stays open")


def squares_obj(seed=3, answers=(), auto=False, diff="thick"):
    doc = gsq.load(HERE)
    return gsq.Squares(doc, seed, say=quiet, ask=scripted(answers), auto=auto, difficulty=diff)


def _snap(p):
    return (p.cash, p.bonus_joy, p.standing, p.credentials, p.count_clutter(), p.pos)


def test_every_square_does_something():
    doc = gsq.load(HERE)
    import grindline_board as _gb  # 0.7.5 board: size from data
    assert len(doc["squares"]) == _gb.BOARD.size and sorted(s["idx"] for s in doc["squares"]) == list(range(_gb.BOARD.size))
    data = gp.load_data()
    dead = []
    prop_sq = [s["idx"] for s in doc["squares"] if s.get("type") in ("property", "property_square")]
    for s in doc["squares"]:
        if s["idx"] in prop_sq:
            continue                     # 0.7.5: a property square's landing belongs to grindline_property (test_075)
        assert s.get("effect"), f"square {s['idx']} has no effect"
        changed = False
        for seed in range(1, 13):
            sq = squares_obj(seed, auto=True)
            p = gp.RivalState(data["rivals"][1], data)
            p.cash = 2000
            p.add_clutter("burnout")
            before = _snap(p)
            h = sq.land(p, s["idx"], {"rem": 40})
            if _snap(p) != before or h or s["effect"].get("opens"):
                changed = True
                break
        if not changed:
            dead.append(s["idx"])
    assert not dead, f"dead squares: {dead}"
    print(f"PASS: all {_gb.BOARD.size} squares are in grindline_squares.json; every one that is not a property square "
          f"changes something on landing ({len(prop_sq)} property squares are tested in test_075)")


def test_human_landing_popup_and_choice():
    data = gp.load_data()
    gp.PLAY.update({"on": True, "auto": False})
    sq = squares_obj(answers=["b"])
    p = gp.RivalState(data["rivals"][0], data)
    p.human = True
    p.cash = 500
    MENUS.clear()
    h = sq.land(p, 2, {"rem": 40})       # QuickCup: b = work from the window seat (2h, +$45)
    assert MENUS == ["square_land"] and h == -2 and p.cash == 545, (MENUS, h, p.cash)
    assert sq.last["choice"] == "b" and "+$45" in sq.last["result"], sq.last
    MENUS.clear()
    sq2 = squares_obj(answers=[""])
    sq2.land(p, 11, {"rem": 40})          # Clinic: a plain popup with a Continue button
    assert MENUS == ["square_land"], MENUS
    print("PASS: landing shows a popup; a choice square spends hours/cash and pays out")


def test_bump():
    data = gp.load_data()
    gp.PLAY.update({"on": True, "auto": False})
    ps = [gp.RivalState(r, data) for r in data["rivals"]]
    a, b, c = ps[0], ps[1], ps[2]
    for q in ps:
        q.pos = 9
    b.cash = a.cash + 1000              # b is ahead: a bot bumps it
    c.cash = 0
    sq = squares_obj(seed=5, auto=True)
    sq.week_open(4)
    res = sq.bump(a, ps, {"rem": 40})
    hit = {t.name: (n, pos) for t, n, pos in res}
    assert b.name in hit and 1 <= hit[b.name][0] <= 6 and b.pos == (9 - hit[b.name][0]) % 28, hit
    assert c.name not in hit, "a bot leaves a seat that is far behind alone"
    b.pos = 9
    assert not sq.bump(a, ps, {})[:1] or all(t is not b for t, _, _ in sq.bump(a, ps, {})), "once per target per week"
    # protected START square
    for q in ps:
        q.pos = 0
    assert sq.bump(a, ps, {}) == []
    # human chooses
    a.human = True
    for q in ps:
        q.pos = 13
    sqh = squares_obj(seed=7, answers=["b", ""], auto=False)
    sqh.week_open(5)
    MENUS.clear()
    out = sqh.bump(a, ps, {"rem": 40})
    assert MENUS.count("square_bump") == 2 and len(out) == 1, (MENUS, out)
    t, n, pos = out[0]
    evs = gp.PLAY.get("week_events", {}).get(t.name, [])
    assert any(e.get("kind") == "bump" for e in evs), "bump move event recorded for the animation"
    assert any(e.get("type") == "square" and e.get("off_turn") for e in evs), "bumped seat resolved its new square"
    # Easy: bots never bump the human
    a.human = False
    me = ps[1]
    me.human = True
    me.cash = 99999
    for q in ps:
        q.pos = 20
    easy = squares_obj(seed=2, auto=True, diff="story")
    easy.week_open(6)
    assert all(t is not me for t, _, _ in easy.bump(ps[0], ps, {}))
    print("PASS: bump: bots bump seats ahead of them, once a week, never off START, never the human on Story; "
          "the human gets a Bump / Leave them be choice; the bumped seat resolves its new square")


def test_full_seasons():
    data0 = gp.load_data()
    totals = {"square": 0, "bump": 0}
    for seed in (1, 2, 3, 7, 11):
        gp.PLAY.update({"on": False, "auto": True, "week_events": {}, "week_events_by_week": {}})
        data = gp.load_data()
        layers = gp.parse_layers("all")
        gp.SQUARES = gsq.Squares(gsq.load(HERE), seed, say=quiet, ask=lambda *a: "", auto=True)
        try:
            res = gp.run_season(data, layers, random.Random(seed))
        finally:
            sq = gp.SQUARES
            gp.SQUARES = None
        totals["square"] += len(sq.log)
        totals["bump"] += sum(1 for _, _, t in sq.log if "bump" in t.lower())
    assert totals["square"] > 200 and totals["bump"] > 0, totals
    print(f"PASS: 5 full bot seasons with squares on: {totals['square']} landings/bumps logged, {totals['bump']} bumps")


def test_engine_desk_pick():
    """The card-pick loop accepts a desk pick, spends its hour, and reopens the hand."""
    seed = 4
    data = gp.load_data()
    layers = gp.parse_layers("all")
    answers = ["b2", "1", ""]          # Stocks: buy 1 share of the 2nd ticker, leave
    ask = scripted(answers)
    gp.say = quiet
    gp.ask = lambda *a: ""
    gp.PLAY.update({"on": True, "auto": False, "dice": "system", "me": None, "week_events": {}})
    gp.SYS062 = g62.Systems062(seed=seed, enabled=True, say=quiet, ask=ask, auto=False)
    gp.DESK = gdk.Desk(data, sys062=gp.SYS062, shop=None, say=quiet, ask=ask)
    calls = {"n": 0, "spent": []}

    def fake_pick(p, candidates, hours, hours_spent, max_spendable, d, prices, dbi, shift_pay):
        calls["n"] += 1
        calls["spent"].append(hours_spent)
        calls["p"] = p
        if calls["n"] == 1:
            return gdk.desk_pick("stocks")
        raise SystemExit("stop")
    orig = gp.human_pick
    gp.human_pick = fake_pick
    try:
        try:
            gp.PLAY["players_override"] = None
            players_hook = gp.RivalState.__init__

            def _init(self, r, d, _o=players_hook):
                _o(self, r, d)
                if r is data["rivals"][0]:
                    self.human = True
                    gp.PLAY["me"] = self
            gp.RivalState.__init__ = _init
            gp.run_season(data, layers, random.Random(seed))
        except SystemExit:
            pass
    finally:
        gp.human_pick = orig
        gp.RivalState.__init__ = players_hook
        gp.DESK = None
        gp.SYS062 = None
    assert calls["n"] >= 2 and calls["spent"][1] == calls["spent"][0] + 1, calls
    me = calls["p"]
    assert sum(me.portfolio.values()) == 1, me.portfolio
    print("PASS: engine loop runs the Stocks window from a desk pick, charges 1h, then reopens the hand")


if __name__ == "__main__":
    test_desk_shop_gear()
    test_desk_shop_store()
    test_desk_insurance()
    test_desk_stocks()
    test_desk_options_shape()
    test_every_square_does_something()
    test_human_landing_popup_and_choice()
    test_bump()
    test_full_seasons()
    test_engine_desk_pick()
    print("ALL 0.7.3 DESK + SQUARES TESTS PASSED!")

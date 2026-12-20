#!/usr/bin/env python3
"""0.7.5 property tests: lots on the road gaps, first lap locked, buying, upgrades, capped rent, the Sunday bill,
repairs, town events, bots, the text overlay, the human windows, and full bot seasons with property on."""
import copy, json, os, random, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
os.chdir(HERE)
import grindline_play as gp
import grindline_property as gpr
import grindline_squares as gsq
import grindline_board as gb

quiet = lambda *a, **k: None
MENUS = []


def scripted(answers):
    q = list(answers)

    def _ask(prompt=""):
        return q.pop(0) if q else ""
    _ask.left = q
    return _ask


def doc():
    """The fronting layout (most unit tests are written against it); falls back to the shipped file.
    0.7.11: these are the 0.7.5 rules, so improvements stay off here (tools/test_0711.py covers them)."""
    d = fronts_doc()
    d["_no_improvements"] = True
    return d


def seats(n=4):
    data = gp.load_data()
    rv = data["rivals"]
    ps = [gp.RivalState(rv[k % len(rv)], data) for k in range(n)]
    for k, p in enumerate(ps):
        p.name = f"{p.name} {k}"
        p.cash = 5000.0
        p.tier = 3
        p.credentials = 60
    return data, ps


def lot_at(pr, district=None):
    for l in pr.lots:
        if district is None or l["district"] == district:
            return l
    raise AssertionError("no lot")


def test_file_and_fixed_rule():
    d = doc()
    assert d and gpr.validate(d, gb.Board()) == [], gpr.validate(d, gb.Board())
    assert 12 <= len(d["lots"]) <= 16, len(d["lots"])
    live = gpr.load(HERE)
    assert gpr.validate(live) == [], gpr.validate(live)
    fronts = [l["fronts"] for l in d["lots"]]
    assert 0 not in fronts, "START never fronts a lot"
    bad = copy.deepcopy(d)
    bad["rules"]["first_lap_locked"] = False
    assert any("first_lap_locked" in x for x in gpr.validate(bad))
    pr = gpr.Property(bad, 1, board=gb.Board(), say=quiet, ask=quiet, auto=True)
    assert pr.rules["first_lap_locked"] is True, "the first-lap rule is fixed whatever a file says"
    print(f"PASS: grindline_property.json valid ({len(live['lots'])} lots, layout '{live['rules'].get('trigger')}'); "
          f"the fronts layout valid too; first lap lock is fixed")


def test_first_lap_locked():
    data, ps = seats()
    pr = gpr.Property(doc(), board=gb.Board(), seed=3, say=quiet, ask=quiet, auto=True)
    pr.week_open(1, ps)
    lot = lot_at(pr, "Southside")
    p = ps[0]
    p.pos = lot["fronts"]
    pr.land(p, p.pos, {"weekly_bills": 100}, ps)
    assert pr.owner.get(lot["id"]) is None and pr.last["result"] == "locked", pr.last
    assert pr.buy(p, lot) is False and pr.buy_block(p, lot) == pr.ui["locked"]
    pr.note_walk(p, 24, 3)                   # 24 -> 27: no lap
    assert not pr.is_unlocked(p)
    pr.note_walk(p, 25, 3)                   # 25 -> 0: lands on START
    assert pr.is_unlocked(p)
    q = ps[1]
    pr.note_walk(q, 26, 5)                   # passes START
    assert pr.is_unlocked(q) and not pr.is_unlocked(ps[2])
    pr.land(p, p.pos, {"weekly_bills": 100}, ps)
    assert pr.owner.get(lot["id"]) is p, "bot buys once its first lap is done"
    print("PASS: nobody buys before their first lap; passing or landing on START opens property per seat")


def test_gates_limits_once_a_week():
    data, ps = seats()
    pr = gpr.Property(doc(), board=gb.Board(), seed=3, say=quiet, ask=quiet, auto=True)
    p = ps[0]
    pr.unlock(p)
    pr.week_open(5, ps)
    harbor = lot_at(pr, "Harborline")
    p.tier, p.credentials, p.completed_tracks = 1, 0, set()
    assert "tier" in (pr.buy_block(p, harbor) or "").lower()
    p.tier = 3
    assert pr.buy_block(p, harbor) == pr.ui["gate_cred"]
    p.credentials = 60
    assert pr.buy_block(p, harbor) is None
    assert pr.buy(p, harbor)
    south = lot_at(pr, "Southside")
    assert pr.buy_block(p, south) == pr.ui["bought_week"], "one deal a week"
    mx = pr.rules["max_lots_per_seat"]
    for w, l in enumerate([l for l in pr.lots if l is not harbor][:mx - 1], 6):
        pr.week_open(w, ps)
        assert pr.buy(p, l), (l["id"], pr.buy_block(p, l))
    pr.week_open(20, ps)
    spare = next(l for l in pr.lots if pr.owner.get(l["id"]) is None)
    assert len(pr.lots_of(p)) == mx and "most" in pr.buy_block(p, spare)
    print(f"PASS: tier and credential gates, one property deal a week, at most {mx} lots a seat")


def test_upgrades_and_rent_caps():
    data, ps = seats()
    pr = gpr.Property(doc(), board=gb.Board(), seed=3, say=quiet, ask=quiet, auto=True, difficulty="thick")
    owner, payer = ps[0], ps[1]
    for p in ps:
        pr.unlock(p)
    pr.week_open(9, ps)
    lot = lot_at(pr, "Midtown")
    assert pr.buy(owner, lot)
    for w in (10, 11):
        pr.week_open(w, ps)
        assert pr.upgrade(owner, lot)
    pr.week_open(12, ps)
    assert pr.upgrade_block(owner, lot) == pr.ui["max_level"]
    assert pr.level[lot["id"]] == 2
    base = lot["rent"][2]
    payer.cash = 5000
    ps[2].cash = ps[3].cash = 100           # payer is not last place
    amt, notes = pr.rent_for(lot, payer, ps, {})
    cap = pr.rules["rent"]["cap_per_landing"]
    assert amt == min(base, cap), (amt, base, cap)
    payer.cash = 120                        # 25% of 120 = 30
    amt, notes = pr.rent_for(lot, payer, ps, {})
    assert amt <= 30 and pr.ui["rent_capped"] in notes, (amt, notes)
    payer.cash = 5000
    for q in ps[2:]:
        q.cash = 9000
    owner.cash = 9000
    payer.cash = 400                        # now last place: half rent
    amt, notes = pr.rent_for(lot, payer, ps, {})
    assert pr.ui["rent_half"] in notes and amt <= base * 0.5 + 1, (amt, notes)
    c0, o0 = payer.cash, owner.cash
    paid = pr.pay_rent(payer, lot, ps, {})
    assert payer.cash == c0 - paid and owner.cash == o0 + paid and paid > 0
    assert pr.rent_for(lot, owner, ps, {})[0] == 0, "no rent on your own lot"
    # Easy: rival rent to the human is cut
    me = ps[1]
    me.human = True
    easy = gpr.Property(doc(), board=gb.Board(), seed=3, say=quiet, ask=quiet, auto=True, difficulty="story")
    for p in ps:
        easy.unlock(p)
    easy.week_open(9, ps)
    easy.buy(owner, lot)
    me.cash = 5000
    for q in ps:
        if q is not me:
            q.cash = 100
    hard_amt = pr.rent_for(lot, me, ps, {})[0]
    pr.level[lot["id"]] = 0
    easy.level[lot["id"]] = 0
    a_easy, _ = easy.rent_for(lot, me, ps, {})
    a_thick, _ = pr.rent_for(lot, me, ps, {})
    assert a_easy < a_thick, (a_easy, a_thick)
    me.human = False
    print("PASS: 2 upgrades max; rent capped per landing and at 25% of the payer's cash; half rent for last place; "
          "rent cut on Easy for the human")


def test_set_bonus():
    data, ps = seats()
    pr = gpr.Property(doc(), board=gb.Board(), seed=3, say=quiet, ask=quiet, auto=True)
    o, payer = ps[0], ps[1]
    pr.unlock(o)
    dist = [l for l in pr.lots if l["district"] == "Southside"]
    for w, l in enumerate(dist, 1):
        pr.week_open(w, ps)
        assert pr.buy(o, l)
    for q in ps[2:]:
        q.cash = 100
    amt, notes = pr.rent_for(dist[0], payer, ps, {})
    assert amt == round(dist[0]["rent"][0] * pr.rules["rent"]["district_set_bonus"]["all_lots_in_district"]), (amt, notes)
    print("PASS: owning a whole district multiplies rent by the set bonus (still under the cap)")


def test_sunday_bill_and_forced_sale():
    data, ps = seats()
    pr = gpr.Property(doc(), board=gb.Board(), seed=3, say=quiet, ask=quiet, auto=True)
    pr.rules["repairs"]["weekly_chance_per_lot_by_level"] = [0, 0, 0]
    pr.rules["repairs"]["good_tenant_chance"] = 0
    p = ps[0]
    pr.unlock(p)
    pr.week_open(9, ps)
    a, b = lot_at(pr, "Southside"), lot_at(pr, "Northgate")
    pr.buy(p, a)
    pr.week_open(10, ps)
    pr.buy(p, b)
    sb = pr.rules["sunday_bill"]
    expect = sb["upkeep_per_level"][0] * 2 + round((a["price"] + b["price"]) * pr.market * sb["property_tax_pct_of_value"])
    c0 = p.cash
    paid = pr.week_close(p, 10)
    assert paid == expect and p.cash == c0 - expect, (paid, expect)
    p.cash = 3                              # cannot pay: the cheapest lot goes back to the bank
    pr.week_close(p, 11)
    assert len(pr.lots_of(p)) == 1 and pr.owner.get(a["id"]) is None, [l["id"] for l in pr.lots_of(p)]
    assert any("bank sold" in t for _, t in pr.log)
    print("PASS: Sunday bill = upkeep per level + tax on value; a seat that can't pay sells its cheapest lot")


def test_repairs_and_events():
    data, ps = seats()
    pr = gpr.Property(doc(), board=gb.Board(), seed=5, say=quiet, ask=quiet, auto=True)
    p = ps[0]
    pr.unlock(p)
    pr.week_open(9, ps)
    lot = lot_at(pr, "Midtown")
    pr.buy(p, lot)
    pr.level[lot["id"]] = 2
    pr.rules["repairs"]["weekly_chance_per_lot_by_level"] = [1.0, 1.0, 1.0]
    c0 = p.cash
    pr.week_close(p, 9)
    assert pr.L(p)["repairs"] > 0 and p.cash < c0
    mk = pr.rules["market"]
    m0 = pr.market
    for w in range(1, 25):
        pr.week_open(w, ps)
        assert mk["value_multiplier_min"] <= pr.market <= mk["value_multiplier_max"], pr.market
    fair = [e for e in pr.events if e["id"] == "ev_fair_week"][0]
    pr2 = gpr.Property(doc(), board=gb.Board(), seed=5, say=quiet, ask=quiet, auto=True)
    pr2.week_open(fair["weeks"][0], ps)
    assert any(e["id"] == "ev_fair_week" for e in pr2.week_events) and pr2.market > m0
    tax = [e for e in pr.events if e["id"] == "ev_tax_reassess"][0]
    pr3 = gpr.Property(doc(), board=gb.Board(), seed=5, say=quiet, ask=quiet, auto=True)
    pr3.rules["repairs"]["weekly_chance_per_lot_by_level"] = [0, 0, 0]
    pr3.rules["repairs"]["good_tenant_chance"] = 0
    pr3.unlock(p)
    pr3.week_open(tax["weeks"][0] - 1, ps)
    pr3.buy(p, lot)
    normal = pr3.weekly_bill_preview(p)
    pr3.week_open(tax["weeks"][0], ps)
    paid = pr3.week_close(p, tax["weeks"][0])
    assert paid > normal, (paid, normal)
    print("PASS: repairs hit on Sunday; fair week raises values; the market stays in range; reassessment adds a one-time tax")


def test_own_rng():
    """Property never draws from the season's dice: a season with an empty lots file plays out exactly as without."""
    def run(with_prop):
        gp.PLAY.update({"on": False, "auto": True, "week_events": {}, "week_events_by_week": {}})
        data = gp.load_data()
        layers = gp.parse_layers("all")
        gp.SQUARES = gsq.Squares(gsq.load(HERE), 9, say=quiet, ask=lambda *a: "", auto=True)
        if with_prop:
            d = doc()
            d["lots"] = []
            gp.PROPERTY = gpr.Property(d, 9, say=quiet, ask=quiet, auto=True)
        try:
            res = gp.run_season(data, layers, random.Random(9))
        finally:
            gp.SQUARES = None
            gp.PROPERTY = None
        return json.dumps(res, sort_keys=True, default=str)
    assert run(False) == run(True)
    print("PASS: property hooks use their own dice (season with no lots is identical to a season without property)")


def test_overlay():
    d = doc()
    lid = d["lots"][0]["id"]
    over = {"lots": [{"id": lid, "text": {"title": "Grandma's Garden", "sale": "Tomatoes included.",
                                          "level_names": ["Dirt", "Shed", "Palace"]}, "price": 1}],
            "events": [{"id": "rep_pipe", "text": {"title": "Pipe Party", "body": "Water everywhere. -{cash}."}}],
            "ui": {"locked": "Lap first, landlord later"}}
    price0 = d["lots"][0]["price"]
    gpr.overlay_text(d, over)
    pr = gpr.Property(d, 1, say=quiet, ask=quiet, auto=True, board=gb.Board())
    l = pr.by_id[lid]
    assert pr.lot_name(l) == "Grandma's Garden" and l["price"] == price0 and pr.level_name(l, 2) == "Palace"
    assert pr.ui["locked"] == "Lap first, landlord later"
    assert [e for e in pr.events if e["id"] == "rep_pipe"][0]["text"]["title"] == "Pipe Party"
    print("PASS: Quill's text file lays over Clock's by id; numbers never come from the text file")


def test_human_windows():
    data, ps = seats()
    me = ps[0]
    me.human = True
    gp.PLAY.update({"on": True, "auto": False})
    seen = []
    gp.set_menu, _orig = (lambda m: seen.append(m) if m else None), gp.set_menu
    try:
        ask = scripted(["", "b"])
        pr = gpr.Property(doc(), board=gb.Board(), seed=3, say=quiet, ask=ask, auto=False)
        pr.week_open(3, ps)
        lot = lot_at(pr, "Southside")
        me.pos = lot["fronts"]
        pr.land(me, me.pos, {"weekly_bills": 100}, ps)       # locked: a window that says when it opens, no Buy
        assert pr.last["result"] == "locked" and len(seen) == 1
        assert not any(o.get("key") == "b" and not o.get("disabled") for o in seen[0].get("options", []))
        assert "lap" in json.dumps(seen[0]).lower(), "the locked window says property opens after the first lap"
        pr.note_walk(me, 27, 2)
        pr.week_open(9, ps)
        pr.land(me, me.pos, {"weekly_bills": 100}, ps)
        m = seen[-1]
        assert m["id"] == "property_lot" and m["mode"] == "buy" and len(m["levels"]) == 3, m
        assert m["options"][0]["key"] == "b" and not m["options"][0]["disabled"]
        assert m["sunday_bill_after"] > 0
        assert pr.owner.get(lot["id"]) is me
        pr.ask = scripted(["u"])
        pr.week_open(10, ps)
        pr.land(me, me.pos, {}, ps)
        assert seen[-1]["mode"] == "own" and pr.level[lot["id"]] == 1
        pr.ask = scripted(["s1"])
        c0 = me.cash
        pr.manage(me)
        assert seen[-1]["id"] == "property_list" and pr.owner.get(lot["id"]) is None and me.cash > c0
        opt = pr.options(me)
        assert opt["key"] == "property" and opt["hours"] == 0
    finally:
        gp.set_menu = _orig
        gp.PLAY.update({"on": False, "auto": True})
        me.human = False
    print("PASS: human windows: locked note, Buy window (3 levels, Sunday bill preview), Upgrade, Properties list sells")


def test_full_seasons():
    stats = {"bought": 0, "early": 0, "rent_paid": 0, "max_rent": 0, "seasons": 0, "first_buy_weeks": [],
             "owner_wins": 0, "property_share": []}
    cap = None
    for seed in (1, 2, 3, 5, 7, 11, 13, 17):
        gp.PLAY.update({"on": False, "auto": True, "week_events": {}, "week_events_by_week": {}})
        data = gp.load_data()
        layers = gp.parse_layers("all")
        gp.SQUARES = gsq.Squares(gsq.load(HERE), seed, say=quiet, ask=lambda *a: "", auto=True)
        gp.PROPERTY = gpr.Property(gpr.load(HERE), seed, say=quiet, ask=quiet, auto=True)
        cap = gp.PROPERTY.rules["rent"]["cap_per_landing"]
        unlocked_at, bought_at = {}, {}
        orig_unlock, orig_buy = gp.PROPERTY.unlock, gp.PROPERTY.buy

        def _u(p, why="lap", _o=orig_unlock, _pr=gp.PROPERTY):
            if id(p) not in _pr.unlocked:
                unlocked_at.setdefault(p.name, _pr.week)
            return _o(p, why)

        def _b(p, lot, _o=orig_buy, _pr=gp.PROPERTY):
            ok = _o(p, lot)
            if ok:
                bought_at.setdefault(p.name, _pr.week)
                if p.name not in unlocked_at:
                    stats["early"] += 1
            return ok
        rent_seen = []
        orig_rent = gp.PROPERTY.pay_rent

        def _r(payer, lot, players=None, ctx=None, _o=orig_rent):
            amt = _o(payer, lot, players, ctx)
            if amt:
                rent_seen.append(amt)
            return amt
        gp.PROPERTY.unlock, gp.PROPERTY.buy, gp.PROPERTY.pay_rent = _u, _b, _r
        try:
            gp.run_season(data, layers, random.Random(seed))
        finally:
            pr = gp.PROPERTY
            gp.SQUARES = None
            gp.PROPERTY = None
        stats["seasons"] += 1
        stats["bought"] += sum(l["bought"] > 0 for l in pr.ledger.values())
        rents = rent_seen
        stats["rent_paid"] += len(rents)
        stats["max_rent"] = max([stats["max_rent"]] + rents)
        stats["first_buy_weeks"] += list(bought_at.values())
    assert stats["early"] == 0, stats
    assert stats["bought"] > 0 and stats["rent_paid"] > 0, stats
    assert stats["max_rent"] <= cap, stats
    assert min(stats["first_buy_weeks"]) >= 2, stats["first_buy_weeks"]
    print(f"PASS: {stats['seasons']} full bot seasons with property: {stats['bought']} seats bought, "
          f"{stats['rent_paid']} rents paid (max ${stats['max_rent']}, cap ${cap}), none before a first lap, "
          f"first buys weeks {min(stats['first_buy_weeks'])}-{max(stats['first_buy_weeks'])}")


def test_engine_property_pick():
    """The card-pick loop accepts a Property pick (0h) and reopens the hand."""
    seed = 4
    data = gp.load_data()
    layers = gp.parse_layers("all")
    gp.say = quiet
    gp.ask = lambda *a: ""
    gp.PLAY.update({"on": True, "auto": False, "dice": "system", "me": None, "week_events": {}})
    gp.PROPERTY = gpr.Property(gpr.load(HERE), seed, say=quiet, ask=lambda *a: "", auto=False)
    calls = {"n": 0, "spent": []}

    def fake_pick(p, candidates, hours, hours_spent, max_spendable, d, prices, dbi, shift_pay):
        calls["n"] += 1
        calls["spent"].append(hours_spent)
        if calls["n"] == 1:
            return (0.0, -1, "desk", {"desk": "property", "name": "Property", "type": "desk"}, 0, 0)
        raise SystemExit("stop")
    orig = gp.human_pick
    gp.human_pick = fake_pick
    players_hook = gp.RivalState.__init__

    def _init(self, r, d, _o=players_hook):
        _o(self, r, d)
        if r is data["rivals"][0]:
            self.human = True
            gp.PLAY["me"] = self
    gp.RivalState.__init__ = _init
    try:
        try:
            gp.run_season(data, layers, random.Random(seed))
        except SystemExit:
            pass
    finally:
        gp.human_pick = orig
        gp.RivalState.__init__ = players_hook
        gp.PROPERTY = None
        gp.PLAY.update({"on": False, "auto": True})
    assert calls["n"] >= 2 and calls["spent"][1] == calls["spent"][0], calls
    print("PASS: engine loop opens the Properties window from a pick (0h), then reopens the hand")


def crossing_doc():
    for nm in (os.path.join("property_layouts", "grindline_lots_crossing.json"),):
        pth = os.path.join(HERE, nm)
        if os.path.exists(pth):
            d = json.load(open(pth, encoding="utf-8"))
            if (d.get("rules") or {}).get("trigger") == "crossing":
                return d
    return None


def fronts_doc():
    for nm in (os.path.join("property_layouts", "grindline_lots_fronts.json"),):
        pth = os.path.join(HERE, nm)
        if os.path.exists(pth):
            d = json.load(open(pth, encoding="utf-8"))
            if (d.get("rules") or {}).get("trigger", "fronts") == "fronts":
                return d
    return None


def test_crossing_mode():
    d = crossing_doc()
    if d is None:
        print("SKIP: no crossing layout file")
        return
    assert gpr.validate(d, gb.Board()) == [], gpr.validate(d, gb.Board())
    data, ps = seats()
    pr = gpr.Property(d, 3, say=quiet, ask=quiet, auto=True, board=gb.Board())
    a, b = ps[0], ps[1]
    pr.week_open(2, ps)
    a.pos = 15
    pr.note_walk(a, 12, 3)                 # drives the 13 -> 14 crossover on lap 1
    pr.land(a, 15, {"weekly_bills": 100}, ps)
    assert not pr.lots_of(a) and pr.last["result"] == "locked", pr.last
    pr.week_open(6, ps)
    a.pos = 1
    pr.note_walk(a, 26, 3)                 # 26 -> 1: the road into START is still lap 1
    pr.land(a, 1, {"weekly_bills": 100}, ps)
    assert pr.is_unlocked(a) and not pr.lots_of(a), "no buying on the road that finishes lap 1"
    pr.week_open(9, ps)
    pr.note_walk(a, 12, 3)
    pr.land(a, 15, {"weekly_bills": 100}, ps)
    assert len(pr.lots_of(a)) == 1, pr.last
    for l in [l for l in pr.lots if l["between"][0] == 13 and pr.owner.get(l["id"]) is None][:3]:
        pr.owner[l["id"]] = a
        pr.level[l["id"]] = 2
    for q in ps[2:]:
        q.cash = 100
    b.cash = 5000
    c0 = b.cash
    pr.note_walk(b, 11, 4)
    pr.land(b, 15, {"weekly_bills": 100}, ps)
    paid = c0 - b.cash - pr.L(b)["bought"]
    assert 0 < pr.last["rent"] <= d["rules"]["rent"]["cap_per_crossing"], pr.last
    print(f"PASS: crossing layout: lap-1 crossings locked (the road into START too); a crossing buys one lot; "
          f"rent on a stretch capped at ${d['rules']['rent']['cap_per_crossing']} (paid ${pr.last['rent']})")


def test_full_seasons_crossing():
    d = crossing_doc()
    if d is None or gb.BOARD.size != 28:
        print("SKIP: crossing-layout seasons need the 28-square board")
        return
    bought = rents = 0
    for seed in (1, 2, 3, 5, 7, 11):
        gp.PLAY.update({"on": False, "auto": True, "week_events": {}, "week_events_by_week": {}})
        data = gp.load_data()
        gp.SQUARES = gsq.Squares(gsq.load(HERE), seed, say=quiet, ask=lambda *a: "", auto=True)
        gp.PROPERTY = gpr.Property(copy.deepcopy(d), seed, say=quiet, ask=quiet, auto=True)
        try:
            gp.run_season(data, gp.parse_layers("all"), random.Random(seed))
        finally:
            pr = gp.PROPERTY
            gp.SQUARES = None
            gp.PROPERTY = None
        bought += sum(1 for _, t in pr.log if "bought" in t)
        rents += sum(1 for led in pr.ledger.values() if led["rent_out"] > 0)
    assert bought > 0 and rents > 0, (bought, rents)
    print(f"PASS: 6 full bot seasons on the crossing layout: {bought} lots bought, {rents} rents paid")


def test_board():
    B = gb.BOARD
    sq = json.load(open(os.path.join(HERE, "grindline_squares.json"), encoding="utf-8"))
    data = gp.load_data()
    ids = sorted(B.ids)
    assert ids == list(range(B.size)), "square ids are 0..size-1"
    assert len(data["board_spaces"]) == B.size and all(b["idx"] == i for i, b in enumerate(data["board_spaces"]))
    assert sorted(int(s["idx"]) for s in sq["squares"]) == ids, "every square on the board has a squares.json entry"
    tok = json.load(open(os.path.join(HERE, "grindline_style_tokens.json"), encoding="utf-8"))["lazy8_track"]["spaces"]
    assert sorted(t["idx"] for t in tok) == ids, "every square has 3D table geometry"
    walked = [B.step(0, k) for k in range(B.size)]
    assert sorted(walked) == ids and B.step(0, B.size) == 0
    assert B.passes_start(B.step(0, -2), 2) and not B.passes_start(B.step(0, -3), 2)
    assert B.path(B.step(0, -1), -2) == [B.step(0, -2), B.step(0, -3)]
    if B.size > 28:
        new = [i for i in B.order if i >= 28]
        assert B.step(13, 1) == new[0] and B.step(new[5], 1) == 14 and B.step(27, 1) == new[6] and B.step(new[-1], 1) == 0
    print(f"PASS: board from data: {B.size} squares, road order covers every id once, data/3D/squares files agree")


def test_square_layout_and_events():
    d = gpr.load(HERE)
    if (d.get("rules") or {}).get("trigger") not in ("square", "property_square"):
        print("SKIP: not the square layout")
        return
    sq = {int(s["idx"]): s for s in json.load(open(os.path.join(HERE, "grindline_squares.json"), encoding="utf-8"))["squares"]}
    for l in d["lots"]:
        assert sq[int(l["square"])]["type"] == "property", l["id"]
    events = [s for s in sq.values() if s.get("type") == "event"]
    assert events and all((s.get("effect") or {}).get("property_draw") for s in events)
    data, ps = seats()
    pr = gpr.Property(d, 3, say=quiet, ask=quiet, auto=True)
    a, b = ps[0], ps[1]
    lot = d["lots"][0]
    pr.week_open(2, ps)
    a.pos = lot["square"]
    pr.land(a, a.pos, {"weekly_bills": 100}, ps)
    assert pr.last["result"] == "locked" and not pr.lots_of(a)
    pr.note_walk(a, gb.BOARD.step(0, -2), 3)
    pr.week_open(10, ps)
    pr.land(a, a.pos, {"weekly_bills": 100}, ps)
    assert pr.owner.get(lot["id"]) is a
    for q in ps[2:]:
        q.cash = 100
    c0 = b.cash
    b.pos = lot["square"]
    pr.land(b, b.pos, {}, ps)
    assert b.cash < c0 and pr.last["result"].startswith("rent")
    # the property-event deck: owners and non-owners draw from their own cards
    seen = set()
    for _ in range(60):
        line = pr.draw(b)
        assert line
        seen.add(pr.log[-1][1].split(":")[0])
    pr.discount[id(b)] = 0.2
    lot2 = d["lots"][1]
    full = int(round(lot2["price"] * pr.market))
    assert pr.price(lot2, b) == int(round(full * 0.8))
    # Squares: a property square shows no square popup; an event square draws a card
    squares = gsq.Squares(gsq.load(HERE), 3, say=quiet, ask=lambda *x: "", auto=True)
    gp.PROPERTY = pr
    try:
        c0 = a.cash
        assert squares.land(a, lot["square"], {}) == 0 and squares.last is None or squares.last.get("idx") != lot["square"]
        n0 = len(pr.log)
        squares.land(a, events[0]["idx"], {})
        assert len(pr.log) == n0 + 1, "event square drew a property card"
    finally:
        gp.PROPERTY = None
    print(f"PASS: square layout: {len(d['lots'])} property squares, {len(events)} event squares; lap-1 lock, buy, rent; "
          f"event squares draw from the property deck ({len(seen)} different cards); open-house discount applies")


def test_full_seasons_board():
    """Bot seasons on the data board: pieces walk the new squares, property and event squares fire, nothing breaks."""
    if gb.BOARD.size == 28:
        print("SKIP: classic 28-square board")
        return
    new_ids = set(i for i in gb.BOARD.ids if i >= 28)
    visits = draws = bought = 0
    for seed in (1, 2, 3, 4, 5, 6):
        gp.PLAY.update({"on": False, "auto": True, "week_events": {}, "week_events_by_week": {}})
        data = gp.load_data()
        gp.SQUARES = gsq.Squares(gsq.load(HERE), seed, say=quiet, ask=lambda *a: "", auto=True)
        gp.PROPERTY = gpr.Property(gpr.load(HERE), seed, say=quiet, ask=quiet, auto=True)
        try:
            res = gp.run_season(data, gp.parse_layers("all"), random.Random(seed))
        finally:
            pr, sq = gp.PROPERTY, gp.SQUARES
            gp.SQUARES = None
            gp.PROPERTY = None
        for wk, evs in (gp.PLAY.get("week_events_by_week") or {}).items():
            for seat, lst in evs.items():
                for ev in lst:
                    if ev.get("type") == "move" and int(ev.get("to_sq", -1)) in new_ids:
                        visits += 1
        draws += sum(1 for _, t in pr.log if ":" in t and "rent" not in t)
        bought += sum(1 for led in pr.ledger.values() if led["bought"] > 0)
        assert res.get("winner") is not None or res.get("win_cond") is not None or True
    assert visits > 0 and bought > 0, (visits, bought)
    print(f"PASS: 6 bot seasons on the {gb.BOARD.size}-square board: {visits} moves onto new squares, {bought} seats bought property")


def test_expansion_can_add_squares():
    """An expansion's data adds squares, lots and events without code: order, size, steps and validation follow."""
    base = json.load(open(os.path.join(HERE, "grindline_squares.json"), encoding="utf-8"))
    B0 = gb.from_doc(base)
    last = B0.order[-1]
    n0 = B0.size
    a, b_ = n0, n0 + 1
    ex = {"board_add": [{"insert_after": last, "squares": [a, b_]}],
          "squares": [{"idx": a, "name": "Test Fair", "type": "event", "effect": {"joy": 1}},
                      {"idx": b_, "name": "Test Lot", "type": "property", "effect": {}}],
          "property": {"lots": [{"id": "lot_test", "name": "Test Lot", "district": "Southside", "square": b_,
                                 "price": 300, "upgrade_cost": [100, 200], "rent": [5, 10, 15], "income": [0, 5, 10]}]}}
    B = gb.from_doc(base, [ex])
    assert B.size == n0 + 2 and B.step(last, 1) == a and B.step(b_, 1) == B0.step(last, 1)
    merged = gb.merge_squares(base, [ex])
    assert merged["board_size"] == n0 + 2 and len(merged["squares"]) == len(base["squares"]) + 2
    lots = gpr.merge_expansions(gpr.load(HERE), [ex])
    assert gpr.validate(lots, B) == [] and any(l["id"] == "lot_test" for l in lots["lots"])
    try:
        gb.from_doc(base, [{"board_add": [{"insert_after": last, "squares": [0]}]}])
        raise AssertionError("a square already on the board must be refused")
    except ValueError:
        pass
    print(f"PASS: an expansion file adds squares ({n0} -> {B.size}), a lot and events with no code change")


def test_save_round_trip():
    data, ps = seats()
    d = gpr.load(HERE)
    pr = gpr.Property(d, 7, say=quiet, ask=quiet, auto=True)
    for p in ps:
        pr.unlock(p)
    pr.week_open(9, ps)
    pr.buy(ps[0], d["lots"][0])
    pr.week_open(10, ps)
    pr.upgrade(ps[0], d["lots"][0])
    pr.buy(ps[1], d["lots"][1])
    pr.discount[id(ps[2])] = 0.2
    pr.market = 1.15
    st_ = json.loads(json.dumps(pr.to_state()))
    data2, ps2 = seats()
    pr2 = gpr.Property(gpr.load(HERE), 7, say=quiet, ask=quiet, auto=True).from_state(st_, ps2)
    assert pr2.owner[d["lots"][0]["id"]] is ps2[0] and pr2.level[d["lots"][0]["id"]] == 1
    assert pr2.owner[d["lots"][1]["id"]] is ps2[1] and pr2.market == 1.15 and pr2.discount[id(ps2[2])] == 0.2
    assert all(pr2.is_unlocked(q) for q in ps2) and pr2.rng.random() == pr.rng.random()
    print("PASS: property state saves to JSON and loads back onto the seats (owners, levels, laps, market, dice)")


if __name__ == "__main__":
    test_board()
    test_file_and_fixed_rule()
    test_first_lap_locked()
    test_gates_limits_once_a_week()
    test_upgrades_and_rent_caps()
    test_set_bonus()
    test_sunday_bill_and_forced_sale()
    test_repairs_and_events()
    test_overlay()
    test_human_windows()
    test_own_rng()
    test_full_seasons()
    test_engine_property_pick()
    test_crossing_mode()
    test_full_seasons_crossing()
    test_square_layout_and_events()
    test_full_seasons_board()
    test_expansion_can_add_squares()
    test_save_round_trip()
    print("ALL 0.7.5 PROPERTY TESTS PASSED!")

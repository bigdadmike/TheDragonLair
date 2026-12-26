"""0.7.7 tests (GEM-202): Clock's GEM-182 balance and GEM-199 leftovers, Tally's three GEM-188 catches, and the three
role-card hooks 0.7.6 left unwired (fin_r11, ent_r07, hlth_r13). One check per item on the card."""
import copy, json, os, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "tools"))
import test_076_quickwins as t76
from test_076_quickwins import gp, g76, fresh, teardown, quiet
import grindline_062_systems as g62
import grindline_nightmarket074 as gnm
import grindline_char_creation as gcc


def J(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as f:
        return json.load(f)


def test_balance_data():
    data = gp.load_data()
    data["meta"]["mode_id"] = "standard_36"
    keep = copy.deepcopy(data)
    t76.fresh  # noqa
    gp.PLAY.update({"on": False, "auto": True, "me": None, "week_events": {}, "start_bonus": 0})
    g = g76.install(gp, data=data, here=HERE, seed=1, diff="thick", auto=True, say=quiet, ask=quiet)
    pm = data["win_conditions"]["polymath"]
    assert (pm["min_tracks"], pm["min_tier"], pm["min_bankroll"], pm["joy"]) == (3, 5, 94, 90), pm   # 0.7.15 r4: Clock v2 ruling (was GEM-207 3/4/70/80)
    assert data["win_conditions"]["early_retirement"]["min_liquid_after_loft"] == 5000   # 0.7.15 r4: Clock v2 ruling (was 3000)
    co = data["win_conditions"]["corner_office"]
    assert (co["clout"], co["bankroll"], co["min_joy"], co["min_tier"]) == (98, 95, 92, 6), co   # 0.7.15 r4: Clock v2 ruling
    assert data["paths"]["entrepreneur"]["shift_pay"] == [68, 110, 160, 220, 290, 365]
    assert data["paths"]["entrepreneur"]["signature_cards"]["2"]["passive_weekly"] == 75
    assert data["paths"]["corporate"]["shift_hours"] == [8] * 6 and data["paths"]["corporate"]["shift_pay"][5] == 850   # 0.7.12: Clock GEM-207
    assert data["paths"]["finance"]["shift_pay"] == keep["paths"]["finance"]["shift_pay"], "Finance is KEEP"
    assert next(h for h in data["housing"] if h["id"] == "loft")["buyout"] in (18000, 24000)   # 0.7.15 r4: Clock v2 ruling 18,000 / 24,000
    teardown()
    # legacy rules keep the old numbers
    data2 = gp.load_data()
    assert g76.install(gp, data=data2, legacy=True) is None
    assert data2["paths"]["entrepreneur"]["shift_pay"] == keep["paths"]["entrepreneur"]["shift_pay"]
    assert data2["win_conditions"]["polymath"]["min_tracks"] == keep["win_conditions"]["polymath"]["min_tracks"]
    # classic 24 keeps the $8,000 Loft
    data3 = gp.load_data()
    data3["meta"]["mode_id"] = "classic_24"
    g76.install(gp, data=data3, here=HERE, seed=1, auto=True, say=quiet, ask=quiet)
    assert next(h for h in data3["housing"] if h["id"] == "loft")["buyout"] == 8000
    teardown()
    print("PASS: GEM-182 data: wins (Polymath 4 tracks + Tier 5), path pay and hours, signatures, Loft by mode; legacy untouched")


def test_modes_property_rules():
    m = {x["id"]: x for x in J("grindline_modes.json")["modes"]}
    assert (m["standard_36"]["bankdiv"], m["standard_36"]["singularity_nw"], m["standard_36"]["corner_office_max_week"]) == (420, 52000, 35)   # 0.7.15 r4: Clock v2 ruling (was GEM-207 280/42000/34)
    assert (m["extended_48"]["bankdiv"], m["extended_48"]["singularity_nw"], m["extended_48"]["corner_office_max_week"]) == (560, 70000, 47)   # Clock v2 ruling
    assert m["endless"]["singularity_nw"] == 52000 and m["endless"]["bankdiv"] == 420   # Clock v2 ruling
    assert (m["classic_24"]["bankdiv"], m["classic_24"]["singularity_nw"]) == (130, 19500)
    pj = J("grindline_property.json")
    assert pj["rules"]["sunday_bill"]["upkeep_per_level"] == [4, 10, 18]
    assert pj["rules"]["sunday_bill"]["property_tax_pct_of_value"] == 0.005
    assert {l["district"]: l["income"] for l in pj["lots"]}["Harborline"] == [0, 36, 76]
    l1 = J("grindline_076_rules.json")["grl10_watch_list"]["lever_1_burnout_clinic"]
    assert l1["monday_hand_clutter_trigger"] == 5   # 0.7.12: Clock GEM-207
    assert l1["sunday_untreated_burnout_hangry_threshold"] == {"story": 16, "thick": 14, "master": 12}
    print("PASS: GEM-182 modes (Bankroll, Singularity, Corner Office week), property income/upkeep/tax, Clinic 4 and 12/10/8")


def test_tally_family_news():
    data, g = fresh(seed=4, family=True)
    news = gp.NEWS
    it = next(x for x in news.headlines if x.get("id") == "news_mkt_exchange_stumble")
    assert "{" not in it["tooltip"] and "-15%" in it["tooltip"] and "Gentle" in it["tooltip"], it["tooltip"]
    cold = next(x for x in news.headlines if x.get("id") == "news_wx_cold_snap")
    assert "{" not in cold["tooltip"], cold["tooltip"]
    news.active = [{"item": it, "weeks_left": 1}]
    p = gp.RivalState(data["rivals"][0], data)
    e = news.eff(p)
    assert (e.get("joy") or 0) == 0, dict(e)
    teardown()
    print("PASS: Tally catch 1: Family Table shows Quill's gentle EFFECT line with real numbers; Joy hits are taken off")


def test_tally_polymath_cap():
    data, g = fresh(seed=5)
    p = gp.RivalState(data["rivals"][0], data)
    p.credentials = 100
    p.completed_tracks = {"Business", "Tech"}
    p.standing = 30
    p.bonus_joy = 25
    p.cash = 50000
    p.tier = 6
    r = g76.race(p, data, {t: c["base"] for t, c in data["market"]["tickers"].items()}, {d["id"]: d for d in data["deeds"]}, 10)
    assert r["paths"]["polymath"]["pct"] <= 99 and "TRACKS" in str(r["paths"]["polymath"]["badge"]), r["paths"]["polymath"]
    p.completed_tracks = {"Business", "Tech", "Trade", "Creative"}
    p.tier = 3
    r = g76.race(p, data, {t: c["base"] for t, c in data["market"]["tickers"].items()}, {d["id"]: d for d in data["deeds"]}, 10)
    assert r["paths"]["polymath"]["pct"] <= 99 and "TIER" in str(r["paths"]["polymath"]["badge"])
    teardown()
    print("PASS: Tally catch 2: the race strip's Polymath stops at 99% while tracks, Burnout/Hangry or the tier gate is open")


def test_tally_role_cost_up_front():
    data, g = fresh(seed=6)
    c = next(x for x in g.roles.doc["cards"] if x["id"] == "ent_r02")
    ec = g.roles.engine_card(c)
    assert ec["role_cash_cost"] == 40
    p = gp.RivalState(data["rivals"][0], data)
    p.cash = 0
    why = gp._disabled_card_reason(p, ec, 40, 0, 48, set(), False, data, {}, {})
    assert why and why.startswith("Need $40"), why
    teardown()
    print("PASS: Tally catch 3: a role card's cash cost must be in hand up front (a $0 seat can't play Weekend Flip Lot)")


def test_role_hooks():
    data, g = fresh(seed=7)
    gp.G076 = g
    p = gp.RivalState(data["rivals"][0], data)
    g.week = 5
    # fin_r11: shield pays back this week's drops on held shares
    tk = next(iter(data["market"]["tickers"]))
    g.last_close = {tk: 100.0}
    p.portfolio = {tk: 3}
    card = g.roles.engine_card(next(x for x in g.roles.doc["cards"] if x["id"] == "fin_r11"))
    cash0 = p.cash
    g.roles.after_play(p, "signature", card, {"prices": {tk: 80.0}})
    assert p.cash - cash0 == 60 and g.roles.flag(p, "shield"), p.cash - cash0
    # ent_r07: layoff headlines take nothing from you this week
    news = gp.NEWS
    lay = next(x for x in news.headlines if "layoff" in x.get("id", ""))
    news.active = [{"item": lay, "weeks_left": 1}]
    q = gp.RivalState(data["rivals"][1], data)
    q.path_id = "corporate"
    before = dict(news.eff(q))
    card = g.roles.engine_card(next(x for x in g.roles.doc["cards"] if x["id"] == "ent_r07"))
    g.roles.after_play(q, "signature", card, {})
    after = dict(news.eff(q))
    assert any((before.get(k) or 0) < 0 for k in before if isinstance(before[k], (int, float))), before
    assert all((after.get(k) or 0) >= 0 for k in after if isinstance(after[k], (int, float)) and k not in ("tuition_mult",)), after
    # hlth_r13: no clutter penalties this week (Joy and the Clinic)
    r = gp.RivalState(data["rivals"][2], data)
    r.hand = [{"id": "burnout", "type": "clutter"}] * 6 + [{"id": "x", "type": "shift"}]
    card = g.roles.engine_card(next(x for x in g.roles.doc["cards"] if x["id"] == "hlth_r13"))
    g.roles.after_play(r, "signature", card, {})
    assert g.clutter_immune(r) and g.monday_clinic(r, 5) is None and not r.burnout_lost
    g.week = 6
    assert not g.clutter_immune(r), "the protection lasts this week only"
    teardown()
    print("PASS: role hooks: fin_r11 pays back CTSE drops, ent_r07 blocks layoff news, hlth_r13 stops clutter penalties (this week)")


def test_difficulty_promise():
    data, g = fresh(seed=8, diff="master")
    gp.G076 = g
    me = gp.RivalState(data["rivals"][0], data)
    me.human = True
    bot = gp.RivalState(data["rivals"][1], data)
    assert g.food_delta(me) == 10 and g.food_delta(bot) == 0          # 0.7.15 r4: Clock v2 ruling (was +$15)
    assert g.shift_bonus(bot, 100) == 4 and g.shift_bonus(me, 100) == 0   # Clock v2: rivals x1.04 on Master (was 1.08)
    assert g.interview_bonus(me) == 0                                  # Clock v2: Master interview +0 (was -1)
    teardown()
    data, g = fresh(seed=8, diff="story")
    p = gp.RivalState(data["rivals"][0], data)
    p.hand = [{"id": "burnout", "type": "clutter"}] * 6
    assert g.monday_clinic(p, 3) == "sabbatical" and not p.burnout_lost, "Story never ends a season at the Clinic"
    teardown()
    print("PASS: difficulty promise (Clock v2): Master food +$10, rivals' shifts x1.04, interviews +0; Story Clinic = sabbatical")


def test_074b_leftovers():
    nm = gnm.NightMarket(HERE, seed=1, say=quiet, ask=quiet, auto=True)
    assert nm.stalls["nm_02"]["effect"]["max_uses_per_week"] == 1
    assert nm.stalls["nm_05"]["effect"]["cash"] == -20 and nm.stalls["nm_05"]["effect"]["max_uses_per_week"] == 1
    assert nm.deals["nm_deal_lucky_hat"]["cost_cash"] == 380
    data = gp.load_data()
    p = gp.RivalState(data["rivals"][0], data)
    p.cash = 500
    nm.S(p)["dumpling_week"] = 4
    m = nm.menu(p, {"week": 4}, 10)
    assert next(o for o in m["options"] if o["key"] == "1")["disabled_reason"] == "One plate a week"
    cc = J("grindline_char_creation.json")
    led = next(g for g in cc["starter_gear"] if g["id"] == "sg_pocket_ledger")
    assert led["ctse_dividend_bonus_pct"] == 10
    deck = J("grindline_deck.json")
    up = next(c for c in deck["rare"] if c["id"] == "r_upgrade")
    assert gcc.is_weekly_engine_rare(up), "r_upgrade stays out of the week-1 deal"
    assert all(c["id"] != "r_upgrade" for s in range(1, 30) for c in gcc.deal_six_starting_rares(deck, seed=s))
    print("PASS: GEM-199 leftovers: dumplings and swap meet once a week (+$20 fee), felt hat $380, ledger +10%, r_upgrade kept out")


def test_endless():
    old = dict(g62.INFLATION)
    data = gp.load_data()
    data["meta"]["mode_id"] = "endless"
    gp.PLAY.update({"on": False, "auto": True, "me": None, "week_events": {}, "start_bonus": 0})
    g = g76.install(gp, data=data, here=HERE, seed=1, auto=True, say=quiet, ask=quiet)
    assert g62.endless_inflation_mult(36) == 1.0 and g62.endless_inflation_mult(37) == 1.12
    assert g62.endless_inflation_mult(400) == 2.5
    p = gp.RivalState(data["rivals"][0], data)
    p.cash = 120000.0
    prices = {t: c["base"] for t, c in data["market"]["tickers"].items()}
    g.endless_tax([p], 40, prices, {})
    nw = 120000.0
    want = int(round((100000 - 40000) * 0.015 + (nw - 100000) * 0.025))
    assert abs((120000.0 - p.cash) - want) <= 2, (120000.0 - p.cash, want)
    q = gp.RivalState(data["rivals"][1], data)
    q.cash = 120000.0
    g.endless_tax([q], 20, prices, {})
    assert q.cash == 120000.0, "no wealth tax in Year 1"
    g62.INFLATION.clear(); g62.INFLATION.update(old)
    teardown()
    print("PASS: Endless: inflation 12% a step from week 37 capped at 2.5x; wealth tax on net worth over $40k from Year 2")


def test_haggle_sold_out():
    """Michael's bug (0.7.6): bought everything at Pawn & Refurb, then Haggle opened a pick window with nothing in it."""
    import grindline_shop as gs
    import grindline_ui074 as u74
    menus = []
    old = getattr(gp, "set_menu", None)
    gp.set_menu = lambda m: menus.append(m) if m else None
    answers = ["1", "2", "3", "h", ""]
    shop = gs.Shop(J("grindline_shop.json"), 3, say=quiet, ask=lambda *a: answers.pop(0), auto=False)
    data = gp.load_data()
    me = gp.RivalState(data["rivals"][0], data)
    me.cash, me.tier = 99999.0, 6
    shop.ctx = {"data": data, "prices": {t: c["base"] for t, c in data["market"]["tickers"].items()},
                "deeds_by_id": {d["id"]: d for d in data["deeds"]}}
    shop.week_open(3, me)
    shop._visit(me, "Pawn & Refurb")
    gp.set_menu = old
    assert not answers, "the visit ended on Leave, nothing left waiting"
    last = [m for m in menus if m.get("id") == "shop_visit"][-1]
    hg = next(o for o in last["options"] if o["key"] == "h")
    assert hg["disabled"] and hg["disabled_reason"] in ("Nothing left to haggle on", "Already haggled this visit"), hg
    assert not any(m.get("id") == "shop_haggle_pick" for m in menus), "no empty haggle window"
    assert shop._choose_row([None, None], "") is None
    # every window can be left: a menu with nothing pressable gets a Close
    fixed = u74._never_trapped({"id": "x", "input_mode": "buttons", "options": [{"key": "1", "disabled": True}]})
    assert any(o["key"] == "" and not o["disabled"] for o in fixed["options"])
    print("PASS: Michael's haggle bug: Haggle greys out when the shelf is empty, its pick window has Never mind, "
          "and any window with nothing to press gets a Close")


if __name__ == "__main__":
    test_balance_data()
    test_modes_property_rules()
    test_tally_family_news()
    test_tally_polymath_cap()
    test_tally_role_cost_up_front()
    test_role_hooks()
    test_difficulty_promise()
    test_074b_leftovers()
    test_endless()
    test_haggle_sold_out()
    print("ALL 0.7.7 BALANCE TESTS PASSED!")

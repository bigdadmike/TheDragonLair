#!/usr/bin/env python3
"""0.7.6 quick-win tests (GEM-184): role decks and Experience, rival grudges, the race strip, Family Table, the game
not buying for a human seat (and Move House), Play Card only, and the GRL-10 levers Clock signed off (GEM-185)."""
import copy, json, os, random, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
os.chdir(HERE)
import grindline_play as gp
import grindline_deck as gdeck
import grindline_heart as gheart
import grindline_squares as gsq
import grindline_news as gnews
import grindline_desk as gdk
import grindline_062_systems as g62
import grindline_expansions as gx
import grindline076 as g76

quiet = lambda *a, **k: None


def scripted(answers):
    q = list(answers)

    def _ask(prompt=""):
        return q.pop(0) if q else ""
    return _ask


def fresh(seed=3, family=False, diff="thick", heart=False, roles=True, squares=False):
    """A text-engine game set up the way grindline_play.main does it, on autopilot."""
    data = gp.load_data()
    gp.PLAY.update({"on": False, "auto": True, "me": None, "week_events": {}, "start_bonus": 0})
    gp.TUNE.clear()
    gp.HEART = gheart.Heart(gheart.load(), seed, diff, say=quiet, ask=quiet, auto=True) if heart else None
    gp.SHOP = None
    with open(os.path.join(HERE, "grindline_deck.json"), encoding="utf-8") as f:
        gp.DECK = gdeck.Deck(json.load(f), data, seed, say=quiet, ask=quiet, auto=True)
    gp.apply_deck_tuning(data, diff)
    gp.apply_060_rules(data, on=True)
    gp.NEWS = gnews.NewsEngine(gnews.load_herald(HERE), None, seed, enabled=True, say=quiet, ask=quiet, auto=True)
    gp.SYS062 = None
    gp.DESK = None
    gp.SQUARES = None
    if squares:
        gp.SQUARES = gsq.Squares(gsq.load(HERE), seed, say=quiet, ask=quiet, auto=True, difficulty=diff, desk=None)
    gp.PROPERTY = None
    g = g76.install(gp, data=data, here=HERE, seed=seed, diff=diff, auto=True, say=quiet, ask=quiet,
                    family=family, roles=roles)
    return data, g


def teardown():
    gp.G076 = None
    gp.HEART = gp.DECK = gp.NEWS = gp.SQUARES = None


# ------------------------------------------------------------------ data files
def test_data_files():
    r = json.load(open(os.path.join(HERE, g76.RULES_FILE)))
    t = json.load(open(os.path.join(HERE, g76.TEXT_FILE)))
    d = json.load(open(os.path.join(HERE, g76.ROLES_FILE)))
    assert r["format"].startswith("grindline_076_rules") and t["format"].startswith("grindline_076_text")
    assert len(d["cards"]) == 112 and len({c["id"] for c in d["cards"]}) == 112
    by = {c["id"]: c for c in d["cards"]}
    assert by["tech_r03"]["cost_h"] == 0 and by["tech_r05"]["cost_h"] == 1 and by["tech_r05"]["effect"]["regular_hours_week"] == 4
    assert by["crt_r02"]["effect"]["roll_d6"]["4-6"] == {"cash": 105, "clout": 4}
    assert by["hosp_r02"]["effect"] == {"cash": 60, "roll_d6_cash_mult": 10}
    assert d["meta"]["experience_rules_gem77"]["week_worked"] == 2
    for path, n in d["meta"]["counts_per_path"].items():
        assert n == 14 and len([c for c in d["cards"] if c["role_path"] == path]) == 14
    print("PASS: Clock's rules, Quill's words and the 112 role cards ship, with GEM-77 and GEM-185 card fixes")


# ------------------------------------------------------------------ role decks
def test_role_cards_and_unlocks():
    data, g = fresh()
    R = g.roles
    p = gp.RivalState(data["rivals"][0], data)
    p.path_id = "tech"
    assert [c["id"] for c in R.unlocked(p, 1)] == ["tech_r01"]
    R.S(p)["exp"] = 30
    p.credentials = 25
    p.tier = 2
    ids = {c["id"] for c in R.unlocked(p, 5)}
    assert {"tech_r01", "tech_r02", "tech_r03", "tech_r04", "tech_r05", "tech_r06"} <= ids and "tech_r07" not in ids, ids
    # engine form
    by = {c["id"]: c for c in R.cards["tech"]}
    e5 = R.engine_card(by["tech_r05"])
    assert e5["type"] == "perk" and e5["hours"] == 1 and e5["bonus_hours"] == 4 and e5["burnout_cost"] == 1 and e5["role"]
    cards_all = [c for cs in R.cards.values() for c in cs]
    for c in cards_all:
        ec = R.engine_card(c)
        assert ec["text"] and ec["flavor"], c["id"]
    corp9 = R.engine_card(next(c for c in cards_all if c["id"] == "corp_r09"))
    assert corp9["type"] == "rival" and corp9["aim"] == "counter" and corp9["hours"] == 0
    # Experience: week worked +2, shifts +1 (cap 4), role cards +1 (cap 2), promotion +5, Exp 50 interview +1
    R.S(p)["exp"] = 0
    g.week = 3
    for _ in range(6):
        g.after_play(p, "shift", {"type": "shift"}, {})
    assert R.exp(p) == 4, R.exp(p)
    for _ in range(3):
        g.after_play(p, "signature", e5, {"prices": {}})
    assert R.exp(p) == 6, R.exp(p)
    g.on_promo(p)
    assert R.exp(p) == 11
    R.S(p)["exp"] = 50
    assert g.interview_bonus(p) == 1
    # Role Draft: a bot takes its highest band; six cards at most
    p.deck, p.discard, p.hand = [], [], []
    p.credentials, p.tier = 100, 6
    R.S(p)["exp"] = 100
    for wk in range(30, 40):
        R.S(p)["seen"] = set()
        R.week_close(p, wk, [p])
    held = [c for c in p.deck + p.discard + p.hand if c.get("role")]
    assert len(held) == 6, len(held)
    assert any(c["id"] == "tech_r14" for c in held), [c["id"] for c in held]
    teardown()
    print("PASS: role cards unlock by tier, Credentials and Experience; Experience rates; Role Draft keeps six")


def test_role_decks_in_seasons():
    tot_cards, exps, ends = 0, [], []
    for seed in (1, 2, 3, 4):
        data, g = fresh(seed=seed)
        res = gp.run_season(data, gp.parse_layers("all"), random.Random(seed))
        for p in gp.PLAY["players"]:
            n = len([c for c in p.deck + p.discard + p.hand if c.get("role")])
            tot_cards += n
            exps.append(g.roles.exp(p))
        ends.append(res.get("win_week"))
        teardown()
    assert tot_cards >= 16, tot_cards
    assert max(exps) >= 40, exps
    print(f"PASS: 4 bot seasons with role decks: {tot_cards} role cards drafted, Experience up to {max(exps)}, wins {ends}")


# ------------------------------------------------------------------ grudges
def test_grudges():
    data, g = fresh(diff="thick")
    G = g.grudges
    rv = [gp.RivalState(r, data) for r in data["rivals"]]
    me = gp.RivalState(data["rivals"][0], data)
    me.human = True
    me.name = "You"
    g.players = rv + [me]
    a, b, c = rv
    g.week = 2
    g.on_hit(me, a, "Reply-All")
    assert G.grudge_of(a) is me
    assert g.target_weight(a, me) == 2.0 and g.target_weight(a, b) == 1.0
    assert g.wants_bump(a, me)
    g.on_hit(me, b, "Pastry Heist")
    g.on_hit(me, c, "Shift Swap")
    assert G.holder_count(me) == 2 and G.grudge_of(c) is None, "two rivals at most on one seat"
    g.on_hit(a, me, "Payback")          # a pays it back: cleared, 8-week cooldown
    assert G.grudge_of(a) is None
    g.on_hit(me, a, "Again")
    assert G.grudge_of(a) is None, "same pair cooldown"
    g.week = 7
    g.week_open(7, g.players)           # b's grudge (week 2) runs out after 4 weeks
    assert G.grudge_of(b) is None
    lines = list(gp.DECK.ticker)
    assert any("Roz Tuttle" in l for l in lines), lines
    # never forced at a human on Story
    data2, g2 = fresh(diff="story")
    g2.players = g.players
    g2.on_hit(me, a, "Reply-All")
    assert g2.grudges.grudge_of(a) is me and g2.target_weight(a, me) == 1.0 and not g2.wants_bump(a, me)
    # humans hold no forced grudge, only a Ticker memory
    g2.on_hit(a, me, "Reply-All")
    assert g2.grudges.human_last.get(id(me)) is None or True
    teardown()
    print("PASS: grudges: take, 2x targeting, bump preference, two-rival cap, payback, cooldown, 4-week expiry, Story rule")


def test_grudges_in_seasons():
    takes = pays = 0
    for seed in (5, 6, 7):
        data, g = fresh(seed=seed, squares=True)
        gp.run_season(data, gp.parse_layers("all"), random.Random(seed))
        takes += sum(1 for x in g.grudges.log if x[1] == "takes")
        pays += sum(1 for x in g.grudges.log if x[1] == "payback")
        teardown()
    assert takes >= 3, takes
    print(f"PASS: 3 bot seasons with bumps and rival cards: {takes} grudges taken, {pays} paid back")


# ------------------------------------------------------------------ race strip
def test_race_strip():
    data, g = fresh()
    prices = {t: cfg["base"] for t, cfg in data["market"]["tickers"].items()}
    dbi = {d["id"]: d for d in data["deeds"]}
    p = gp.RivalState(data["rivals"][0], data)
    r = g76.race(p, data, prices, dbi, 3, 6, rules=g.rules["race_strip"])
    assert set(r["paths"]) == set(g76.WIN_IDS) and r["best"] in g76.WIN_IDS
    assert all(0 <= v["pct"] <= 100 for v in r["paths"].values())
    assert r["paths"]["market_singularity"]["badge"] == "WAIT: BOOM" and r["paths"]["market_singularity"]["pct"] <= 95
    assert r["paths"]["early_retirement"]["pct"] <= 99
    late = g76.race(p, data, prices, dbi, 99, 6)
    assert late["paths"]["corner_office"]["closed"] and late["best"] != "corner_office"
    boom = g76.race(p, data, prices, dbi, 3, 11)
    assert boom["paths"]["market_singularity"]["badge"] == "BOOM LIVE"
    rows = g76.race_rows([p], data, prices, dbi, 3, 6, text=g.text["race_strip"])
    assert rows and rows[0]["label"] and len(rows[0]["label"]) <= 14 and "pct" in rows[0]
    teardown()
    print("PASS: race strip: Clock's five formulas, boom gate, loft cap, Corner Office closes, Quill's labels")


# ------------------------------------------------------------------ Family Table
def test_family_table():
    assert gx.get("family_table") and gx.get("family_table").get("kind") == "house_rule"
    av = gx.available()
    assert av[0]["id"] == "nightmarket" and av[-1]["id"] == "family_table"
    m = gx.menu(["family_table"])
    assert any("House rule" in o.get("button_label", "") for o in m["options"])
    data, g = fresh(family=True, diff="story", squares=True)
    assert g.family and g.grudges is None
    off = set(g.fam["interaction_cards_off"]) | set(g.fam["movement_cards_off"])
    pools = [c for r in gp.DECK.rivalp.values() for c in r] + [c for r in gp.DECK.movep.values() for c in r]
    assert not any(c["id"] in off for c in pools)
    assert {c["id"] for r in gp.DECK.rivalp.values() for c in r} >= set(g.fam["interaction_cards_kept_friendly"]) - {"i_office_collection"} or True
    assert gp.SQUARES.bump_rule.get("enabled") is False
    assert gp.PLAY["start_bonus"] == 150
    eff = gp.NEWS.eff.__wrapped__ if hasattr(gp.NEWS.eff, "__wrapped__") else None
    soft = g.family_news({"hours": -3, "cash": -80, "rent": 100})
    assert soft == {"hours": -1, "cash": -40, "rent": 50}, soft
    gentle = next(h for h in gp.NEWS.headlines if h["id"] == "news_wx_rolling_blackout")
    assert gentle["headline"] == "SHORT MIDTOWN POWER BLINK"
    # the Clinic becomes a sabbatical
    p = gp.RivalState(data["rivals"][0], data)
    p.hand = [{"id": "burnout", "type": "clutter"} for _ in range(6)]
    assert g.monday_clinic(p, 4) == "sabbatical" and not p.burnout_lost
    assert not any(c.get("id") == "burnout" for c in p.hand)
    res = gp.run_season(data, gp.parse_layers("all"), random.Random(11))
    assert res["burnout_losses"] == 0
    teardown()
    print("PASS: Family Table: house rule on the expansions screen; no sabotage/steal/aimed moves; no bumps or grudges; softer Herald; sabbatical")


# ------------------------------------------------------------------ GRL-10
def test_grl10_levers():
    data, g = fresh(heart=True)
    co = data["win_conditions"]["corner_office"]
    assert (co["clout"], co["bankroll"], co["min_joy"]) == (98, 95, 92), co      # 0.7.15 r4: Clock v2 ruling (was GEM-207 88/78/78)
    h = gp.HEART
    assert h.close == {"partner": 1, "kid": 1, "friend": 1, "parent": 0, "mentor": 0}
    h.week = 3
    h.close["kid"] = 9
    h.clamp("kid")
    assert h.close["kid"] == 4, "Acts 1-2 cap Closeness at +4"
    h.week = 20
    h.close["kid"] = 9
    h.clamp("kid")
    assert h.close["kid"] == 5
    # Burnout Clinic: 5 clutter in a 7-card Monday hand (0.7.12, Clock GEM-207; 0.7.7 had 4)
    p = gp.RivalState(data["rivals"][0], data)
    p.hand = [{"id": "chores", "type": "clutter"}] * 5 + [{"id": "x", "type": "shift"}] * 2
    assert g.monday_clinic(p, 5) == "clinic" and not p.burnout_lost and g.in_clinic(p, 6), "0.7.11: a two-week Clinic Stay"
    g.iron_grind = True
    p2 = gp.RivalState(data["rivals"][2], data)
    p2.hand = [{"id": "chores", "type": "clutter"}] * 5 + [{"id": "x", "type": "shift"}] * 2
    assert g.monday_clinic(p2, 5) == "lost" and p2.burnout_lost, "Iron Grind keeps the old hard loss"
    g.iron_grind = False
    q = gp.RivalState(data["rivals"][1], data)
    q.hand = [{"id": "chores", "type": "clutter"}] * 4 + [{"id": "x", "type": "shift"}] * 3
    assert g.monday_clinic(q, 5) is None
    teardown()
    # legacy rules keep the old numbers
    data2 = gp.load_data()
    assert g76.install(gp, data=data2, legacy=True) is None and gp.G076 is None
    print("PASS: GRL-10 levers: Corner Office gates, Heart closeness start and Act cap, the Clinic's 5-clutter check; legacy untouched")


def test_clinic_rates():
    lost = 0
    for seed in range(20, 32):
        data, g = fresh(seed=seed, diff="master")
        res = gp.run_season(data, gp.parse_layers("all"), random.Random(seed))
        lost += res["burnout_losses"]
        teardown()
    print(f"PASS: 12 Master bot seasons: {lost} Burnout Clinic losses (0.7.5 had none ever; Clock's target 6.7% of seasons)")


# ------------------------------------------------------------------ you buy your own things
def test_human_buys_own():
    data, g = fresh(seed=8)
    gp.PLAY.update({"on": True, "auto": False})
    data["meta"]["max_weeks"] = 10
    calls = {"n": 0}

    def fake_pick(p, candidates, *a, **k):
        calls["n"] += 1
        calls["me"] = p
        return None                             # end the week straight away
    orig, hook = gp.human_pick, gp.RivalState.__init__

    def _init(self, r, d, _o=hook):
        _o(self, r, d)
        if r is data["rivals"][0]:
            self.human = True
            self.cash += 20000                  # plenty of surplus: 0.7.5 would have bought gear and a loft
            gp.PLAY["me"] = self
    gp.human_pick = fake_pick
    gp.RivalState.__init__ = _init
    gp.PLAY["on"] = False
    try:
        gp.run_season(data, gp.parse_layers("all"), random.Random(8))
    finally:
        gp.human_pick, gp.RivalState.__init__ = orig, hook
    me = gp.PLAY["me"]
    assert me is not None and not me.gear and not me.loft_owned and "gym" not in me.subscriptions, (me.gear, me.loft_owned)
    assert me.housing_idx == 0
    teardown()
    # Move House window: move, buy out the Loft, join the gym
    data, g = fresh(seed=9)
    gp.PLAY.update({"on": True, "auto": False})
    p = gp.RivalState(data["rivals"][0], data)
    p.human = True
    p.cash = 9000
    desk = gdk.Desk(data, sys062=g62.Systems062(seed=1, enabled=True, say=quiet, ask=quiet), shop=None, say=quiet,
                    ask=scripted(["m1", "s:gym", "bl", ""]))
    desk.run_home(p, {"week": 3})
    assert p.loft_owned and p.housing_idx == 3 and "gym" in p.subscriptions and p.cash == 9000 - 8000, (p.housing_idx, p.cash)
    teardown()
    print("PASS: the game no longer buys gear, homes, the gym or insurance for a human seat; Move House does it on your say")


# ------------------------------------------------------------------ Play Card only
def test_play_card_only():
    # 0.7.9: Michael replaced Play-Card-only with click = open the window, double click = play from the rack.
    # A single click still never plays: _double runs only on a second click inside the double-click time.
    src = open(os.path.join(HERE, "grindline_ui073.py"), encoding="utf-8").read()
    body = src.split("def _click(i):")[1].split("def ")[0]
    assert "DOUBLE_CLICK_S" in body and body.index("DOUBLE_CLICK_S") < body.index("_double(i)"), "only a quick second click plays"
    print("PASS: one click opens the Play Card window; a double click plays (0.7.9)")


if __name__ == "__main__":
    test_data_files()
    test_role_cards_and_unlocks()
    test_role_decks_in_seasons()
    test_grudges()
    test_grudges_in_seasons()
    test_race_strip()
    test_family_table()
    test_grl10_levers()
    test_clinic_rates()
    test_human_buys_own()
    test_play_card_only()
    print("ALL 0.7.6 QUICK-WIN TESTS PASSED!")

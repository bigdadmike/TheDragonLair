#!/usr/bin/env python3
"""0.7.5 rule changes folded in with property: Clock GEM-191 shortcuts (#5/#7 resolve first, then an optional ride;
bots 35%), starting rares (no weekly-engine rares in the week-1 deal), Entrepreneur offers, Endless keep playing or
retire, Endless 36-week years, and Clock's GEM-178 season pacing in grindline_modes.json."""
import json, os, random, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
os.chdir(HERE)
import grindline_play as gp
import grindline_board as gb
import grindline_squares as gsq
import grindline_modes as gm
import grindline_char_creation as gcc


def quiet(*a, **k):
    return ""


def scripted(answers):
    it = iter(answers)
    return lambda *a, **k: next(it, "")


def seat(data, k=1):
    p = gp.RivalState(data["rivals"][k], data)
    return p


def test_shortcut_rule_unit():
    data = gp.load_data()
    gp.SHORTCUT_RULE = gb.shortcut_rule(HERE)
    assert gp.SHORTCUT_RULE and gp.SHORTCUT_RULE["bot_take_probability"] == 0.35
    gp.SC_RNG = random.Random(5)
    gp.PLAY.update({"on": False, "auto": True, "week_events": {}, "week_events_by_week": {}})
    took = 0
    for _ in range(2000):
        p = seat(data)
        p.pos = 5
        if gp.shortcut_after_landing(p, data["board_spaces"][5], data):
            took += 1
            assert p.pos == 21
        else:
            assert p.pos == 5
    assert 0.31 < took / 2000 < 0.39, took
    # the human chooses
    gp.PLAY.update({"on": True, "auto": False})
    me = seat(data); me.human = True
    seen = []
    old_menu, old_ask = gp.set_menu, gp.ask
    gp.set_menu = lambda m: seen.append(m) if m else None
    try:
        gp.ask = scripted(["y"]); me.pos = 7
        assert gp.shortcut_after_landing(me, data["board_spaces"][7], data) and me.pos == 14
        gp.ask = scripted([""]); me.pos = 7
        assert not gp.shortcut_after_landing(me, data["board_spaces"][7], data) and me.pos == 7
    finally:
        gp.set_menu, gp.ask = old_menu, old_ask
        gp.PLAY.update({"on": False, "auto": True})
    assert seen and seen[0]["id"] == "shortcut_choice" and len(seen[0]["options"]) == 2
    print(f"PASS: shortcut after #5/#7: bots ride {took / 20:.1f}% of the time, the human gets Take it / Stay on track")


def _seasons(rule_on, seeds=(1, 2, 3, 4, 5, 6, 7, 8)):
    hits = {5: 0, 7: 0, 21: 0, "north": 0}
    shortcuts = 0
    for seed in seeds:
        gp.PLAY.update({"on": False, "auto": True, "week_events": {}, "week_events_by_week": {}})
        data = gp.load_data()
        layers = gp.parse_layers("all")
        gp.SHORTCUT_RULE = gb.shortcut_rule(HERE) if rule_on else None
        gp.SC_RNG = random.Random(seed * 733 + 5)
        gp.SQUARES = gsq.Squares(gsq.load(HERE), seed, say=quiet, ask=lambda *a: "", auto=True)
        landed = []
        _orig = gp.SQUARES.land

        def _land(p, idx, ctx, *a, _o=_orig, **k):
            if not k.get("off_turn"):
                landed.append(int(idx))
            return _o(p, idx, ctx, *a, **k)
        gp.SQUARES.land = _land
        try:
            gp.run_season(data, layers, random.Random(seed))
        finally:
            gp.SQUARES = None
        for i in landed:
            if i in (5, 7, 21):
                hits[i] += 1
            if 8 <= i <= 13:
                hits["north"] += 1
        for evs in (gp.PLAY.get("week_events_by_week") or {}).values():
            for lst in (evs or {}).values():
                shortcuts += sum(1 for e in lst if e.get("type") == "shortcut")
    gp.SHORTCUT_RULE = None
    return hits, shortcuts


def test_shortcut_rule_seasons():
    new, sc_new = _seasons(True)
    old, sc_old = _seasons(False)
    assert new[5] > old[5] * 2 and new[7] > old[7] * 2, (new, old)
    assert new[21] < old[21], (new, old)
    assert new["north"] > old["north"], (new, old)
    print(f"PASS: 8 bot seasons: #5 resolves {old[5]} -> {new[5]}, #7 {old[7]} -> {new[7]}, #21 {old[21]} -> {new[21]}, "
          f"Northgate #8-13 {old['north']} -> {new['north']} (old order vs Clock's GEM-191 order)")


def test_starting_rares_and_offers():
    deck = json.load(open(os.path.join(HERE, "grindline_deck.json"), encoding="utf-8"))
    for s in range(1, 300):
        ids = {c["id"] for c in gcc.deal_six_starting_rares(deck, s)}
        assert not ids & {"r_angel", "r_royalty_stream", "r_four_day_week"}
    assert gcc.scale_starting_rare_cash(200, 1, 36) == 100 and gcc.scale_starting_rare_cash(200, 10, 36) == 150
    assert gcc.scale_starting_rare_cash(200, 19, 36) == 200 and gcc.scale_starting_rare_cash(200, 12, 48) == 100
    c = gcc.scale_starting_rare({"cash": 100, "passive_weekly": 200, "cash_per_hour": 40}, 1, 36)
    assert (c["cash"], c["passive_weekly"], c["cash_per_hour"]) == (50, 100, 20)
    cc = json.load(open(os.path.join(HERE, "grindline_char_creation.json"), encoding="utf-8"))
    offs = {}

    def walk(o):
        if isinstance(o, dict):
            if str(o.get("id", "")).startswith("jo_ent_"):
                offs[o["id"]] = o.get("tier1_shift_pay_delta")
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(cc)
    assert offs == {"jo_ent_a": 8, "jo_ent_b": -5, "jo_ent_c": -8}, offs
    print("PASS: week-1 rare deal leaves out weekly-income rares; act scaling follows 36/48-week seasons; "
          "Entrepreneur offers +$8 / -$5 / -$8")


def test_modes_and_endless():
    gm.load()
    m36, m48, me = gm.get("standard_36"), gm.get("extended_48"), gm.get("endless")
    assert m36["corner_office_max_week"] == 34 and m36["bankdiv"] == 280     # 0.7.12: Clock GEM-207
    assert m48["corner_office_max_week"] == 45 and m48["bankdiv"] == 380   # 0.7.12: Clock GEM-207
    assert me["act_len"] == 9 and me["year_len"] == 36 and me["retire_min_week"] == 18
    data = gp.load_data()
    gm.apply_mode(gp, data, "endless")
    try:
        assert gm.year_week(37) == (2, 1) and gm.year_week(36) == (1, 36)
        players = [seat(data, k) for k in range(3)]
        me_ = players[0]
        me_.human = True
        gp.PLAY.update({"on": True, "auto": False, "me": me_})
        old_menu, old_ask = gp.set_menu, gp.ask
        seen = []
        gp.set_menu = lambda m: seen.append(m) if m else None
        try:
            prices = {k: v["start"] for k, v in data.get("stocks", {}).items()} if isinstance(data.get("stocks"), dict) else {}
            gp.ask = scripted(["r"])
            assert gp.endless_retire_offer(9, players, data, prices, {}) is None and not seen      # before week 18
            assert gp.endless_retire_offer(20, players, data, prices, {}) is None and not seen     # not an act end
            gp.ask = scripted([""])
            assert gp.endless_retire_offer(18, players, data, prices, {}) is None and seen[-1]["id"] == "endless_retire"
            gp.ask = scripted(["r"])
            lead = gp.endless_retire_offer(27, players, data, prices, {})
            assert lead in players
        finally:
            gp.set_menu, gp.ask = old_menu, old_ask
            gp.PLAY.update({"on": False, "auto": True, "me": None})
    finally:
        gm.apply_mode(gp, gp.load_data(), "classic_24")
    print("PASS: Clock's 40-square pacing in grindline_modes.json; Endless years are 36 weeks; "
          "keep playing or retire at each act end from week 18")


if __name__ == "__main__":
    test_shortcut_rule_unit()
    test_shortcut_rule_seasons()
    test_starting_rares_and_offers()
    test_modes_and_endless()
    print("ALL 0.7.5 RULE TESTS PASSED!")

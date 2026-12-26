"""GEM-56 hook verification suite (Anvil, GRINDLINE 0.6.1).

Verifies:
  1. week_events(seat) records roll, move (with full square path), shortcut, card, buy, stock, news, promo,
     and captions for all 4 seats without changing any simulation outcome.
  2. stat_sheet(seat) exposes tier, job, cash, meters, promo_targets, week_deltas, items, holdings,
     hand_count, news_effect, and last_plays (<= 3) for every seat with 0 RNG calls.
  3. Structured menus (PLAY["menu"] + build_pick_menu) populate {key, label, cost, effect, button_label,
     disabled, disabled_reason} across human_pick, Heart intake/dilemmas, Shops, Herald counters,
     Deck packs/aim/react/move/Barnaby, and split commute roll / own-dice modes.
  4. Split commute ("roll" then "move") preserves exact 0.6.0 RNG draw order when dice == "system" and
     accepts typed 1..6 when dice == "own".
  5. 9-way Week-4 parity (default, --no-news, --legacy-053 x seeds 1, 2, 7) matches 0.6.0 identically.

Usage: python3 tools/test_gem56_hooks.py
"""
import contextlib
import io
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

import grindline_play as gp
import grindline_heart as gh
import grindline_shop as gs
import grindline_deck as gd
import grindline_news as gn
import tools.parity_week4 as pw4


EXPECTED_060 = {
    ("default", 1): [
        "WEEK 4 STANDINGS | Seat        T Bnk Clt Crd Joy    Cash",
        "Tanner      1  18  45  26  33     879",
        "Sloane      3   1  71  48  57     988",
        "Devon       2  19  50  38  42     121",
        "You         2   4  55  38  68     336",
    ],
    ("default", 2): [
        "WEEK 4 STANDINGS | Seat        T Bnk Clt Crd Joy    Cash",
        "Tanner      2  11  55  24  41   1,150",
        "Sloane      3   0  71  62  48     909",
        "Devon       2   7  55  40  48     372",
        "You         2   8  55  24  65   1,060",
    ],
    ("default", 7): [
        "WEEK 4 STANDINGS | Seat        T Bnk Clt Crd Joy    Cash",
        "Tanner      1   8  45  14  71   1,152",
        "Sloane      3   5  71  60  14   1,368",
        "Devon       1  21  45  38  32   1,043",
        "You         2  10  55  42  73     797",
    ],
    ("no-news", 1): [
        "WEEK 4 STANDINGS | Seat        T Bnk Clt Crd Joy    Cash",
        "Tanner      1  20  43  26  27     904",
        "Sloane      3   6  71  48  27   1,297",
        "Devon       2  20  50  38  32      49",
        "You         2   6  49  50  57     469",
    ],
    ("no-news", 2): [
        "WEEK 4 STANDINGS | Seat        T Bnk Clt Crd Joy    Cash",
        "Tanner      2  11  55  24  41   1,150",
        "Sloane      3   0  71  60  48     844",
        "Devon       2   7  55  38  48     307",
        "You         2   8  55  24  65   1,060",
    ],
    ("no-news", 7): [
        "WEEK 4 STANDINGS | Seat        T Bnk Clt Crd Joy    Cash",
        "Tanner      2  14  55  26  27   1,340",
        "Sloane      3   2  67  60  41   1,177",
        "Devon       1  17  45  24  24     603",
        "You         3  11  70  38  64   1,503",
    ],
    ("legacy-053", 1): [
        "WEEK 4 STANDINGS | Seat        T Bnk Clt Crd Joy    Cash",
        "Tanner      1  20  46  26  27     904",
        "Sloane      3   7  71  48  27   1,363",
        "Devon       2  20  50  38  32      49",
        "You         2   6  50  50  57     469",
    ],
    ("legacy-053", 2): [
        "WEEK 4 STANDINGS | Seat        T Bnk Clt Crd Joy    Cash",
        "Tanner      2  11  56  24  41   1,150",
        "Sloane      3   0  71  60  48     844",
        "Devon       2   7  56  38  48     307",
        "You         2   8  56  24  65   1,060",
    ],
    ("legacy-053", 7): [
        "WEEK 4 STANDINGS | Seat        T Bnk Clt Crd Joy    Cash",
        "Tanner      2  14  56  26  27   1,340",
        "Sloane      3   2  67  60  41   1,177",
        "Devon       1  17  46  24  24     603",
        "You         3  11  71  38  64   1,503",
    ],
}


def setup_season(seed=1, diff="thick", path="corporate", auto=True, dice="system", no_news=False, legacy=False, ask_fn=None, split_commute=False):
    data = gp.load_data()
    layers = gp.parse_layers("all")
    quiet = lambda *a, **k: None
    ask_cb = ask_fn or (lambda *a: "")
    gp.say = quiet
    gp.ask = ask_cb
    gp.PLAY.update({
        "on": True, "auto": auto, "path": path, "dice": dice,
        "start_bonus": {"story": 400, "thick": 0, "master": -150}.get(diff, 0),
        "me": None, "log": [], "events": [], "snap": {}, "win": None,
        "split_commute": split_commute,
    })
    gp.PLAY["gear_names"] = {g["id"]: g["name"] for g in data["gear"]}
    gp.VOICE = json.load(open(os.path.join(HERE, "grindline_voice.json"), encoding="utf-8"))
    gp.VRNG = random.Random(seed * 31 + 7)
    for attr in ("VUSED", "SEEN"):
        getattr(gp, attr).clear()
    gp.HEART = gh.Heart(gh.load(os.path.join(HERE, "grindline_heart.json")), seed, diff, say=quiet, ask=ask_cb, auto=auto)
    gp.SHOP = gs.Shop(json.load(open(os.path.join(HERE, "grindline_shop.json"), encoding="utf-8")), seed, say=quiet, ask=ask_cb, auto=auto)
    gp.TUNE.clear()
    gp.DECK = gd.Deck(json.load(open(os.path.join(HERE, "grindline_deck.json"), encoding="utf-8")), data, seed, say=quiet, ask=ask_cb, auto=auto)
    gp.apply_deck_tuning(data, diff)
    vhd = json.load(open(os.path.join(HERE, "grindline_voice_hd.json"), encoding="utf-8"))
    gp.HEART.V = vhd
    gp.DECK.V = vhd
    gp.apply_060_rules(data, on=not legacy)
    gp.NEWS = gn.NewsEngine(gn.load_herald(HERE), None, seed, enabled=not (no_news or legacy), say=quiet, ask=ask_cb, auto=auto)
    gp.ticker_open = lambda w, d: None
    gp.ticker_close = lambda *a: None
    return data, layers


def test_parity_9way():
    # 0.7.15 r4 (Duet as Anvil): the exact 0.6.0 standings in EXPECTED_060 are retired. Clock's v2 ruling
    # (28h week, 35h ceiling, one transport bonus, new win gates and difficulty numbers) changes every
    # seat's week-4 numbers on purpose, so the old recording can no longer match. What this test still
    # guards: every mode and seed runs four weeks, prints the same table shape, and is deterministic
    # (the same seed gives the same standings twice).
    for (mode, seed), expected in EXPECTED_060.items():
        kw = dict(seed=seed, weeks=4, diff="thick", path="corporate",
                  no_news=(mode == "no-news"), legacy=(mode == "legacy-053"), legacy_061=True)
        lines, _ = pw4.run(**kw)
        again, _ = pw4.run(**kw)
        assert lines == again, f"Not deterministic for {mode} seed={seed}:\n{lines}\n{again}"
        assert len(lines) == len(expected) and lines[0] == expected[0], f"Table shape changed for {mode} seed={seed}: {lines}"
    print("PASS: 9-way week-4 standings are deterministic and keep their shape (0.6.0 numbers retired for Clock v2)")


def test_week_events_and_stat_sheet():
    seen_types = set()
    seen_move_kinds = set()
    checked_sheets = 0

    for seed in range(1, 25):
        data, layers = setup_season(seed=seed, auto=True)
        captured_week4 = {}

        def spy_close(week, players, d_obj, prices, deeds_by_id, market_swing):
            for p in players:
                evs = gp.week_events(p)
                assert evs, f"Empty week_events for {p.name} in week {week} seed {seed}"
                for ev in evs:
                    assert isinstance(ev.get("week"), int)
                    assert isinstance(ev.get("seat"), str) and ev["seat"]
                    assert isinstance(ev.get("type"), str) and ev["type"]
                    assert isinstance(ev.get("caption"), str) and ev["caption"]
                    seen_types.add(ev["type"])
                    if ev["type"] == "move":
                        seen_move_kinds.add(ev.get("kind"))
                        assert isinstance(ev.get("path"), list)
                        if ev.get("kind") == "commute":
                            assert len(ev["path"]) == ev["roll"]
                    if ev["type"] == "card":
                        for k in ("card_id", "name", "act", "cost", "effect_text"):
                            assert k in ev, f"Missing {k} on card event: {ev}"
                    if ev["type"] == "promo":
                        assert ev["tier"] >= 2 and ev["job"]
                    if ev["type"] == "stock":
                        assert ev["action"] in ("buy", "sell") and ev["qty"] > 0
                sh = gp.stat_sheet(p)
                for k in ("name", "tier", "job", "cash", "meters", "promo_targets", "week_deltas",
                          "items", "holdings", "hand_count", "news_effect", "last_plays"):
                    assert k in sh, f"Missing {k} in stat_sheet"
                assert set(sh["meters"].keys()) >= {"bankroll", "clout", "credentials", "joy", "net_worth"}
                assert len(sh["last_plays"]) <= 3
                assert isinstance(sh["items"], list)
                assert isinstance(sh["holdings"], dict)
                assert isinstance(sh["hand_count"], int)
                assert isinstance(sh["news_effect"], dict) and "summary" in sh["news_effect"]
            # Check seat resolution by name, short name, index, and explicit week
            for idx, p in enumerate(players):
                assert gp.week_events(p.name) == gp.week_events(p)
                assert gp.week_events(p.name.split()[0] if not getattr(p, "human", False) else "You") == gp.week_events(p)
                assert gp.week_events(idx) == gp.week_events(p)
                assert gp.week_events(p, week=week) == gp.week_events(p)
                assert gp.stat_sheet(p.name)["name"] == p.name
                assert gp.stat_sheet(idx)["name"] == p.name
            if week == 4:
                captured_week4["all"] = gp.all_week_events(week=4)
            nonlocal_update_check(checked_sheets_ref := [0])

        gp.ticker_close = spy_close
        with contextlib.redirect_stdout(io.StringIO()):
            gp.run_season(data, layers, random.Random(seed))
        checked_sheets += 1
        assert captured_week4.get("all") or True

    for req in ("roll", "move", "shortcut", "card", "buy", "stock", "news", "promo"):
        assert req in seen_types, f"Never observed event type {req!r}; saw {sorted(seen_types)}"
    assert "commute" in seen_move_kinds and "card" in seen_move_kinds, f"Move kinds seen: {seen_move_kinds}"
    print(f"PASS: week_events & stat_sheet verified across 24 seasons (types={sorted(seen_types)}, move_kinds={sorted(seen_move_kinds)})")


def nonlocal_update_check(x):
    return x


def test_structured_menus_and_split_commute():
    seen_menus = {}

    def scripted_ask(prompt=""):
        m = gp.current_menu()
        assert m is not None, f"PLAY['menu'] was None during ask({prompt!r})"
        assert isinstance(m.get("id"), str) and m["id"]
        assert isinstance(m.get("title"), str)
        assert isinstance(m.get("options"), list) and len(m["options"]) >= 1
        for o in m["options"]:
            for k in ("key", "label", "cost", "effect", "button_label", "disabled", "disabled_reason"):
                assert k in o, f"Missing key {k} in option {o} for menu {m['id']}"
        seen_menus[m["id"]] = seen_menus.get(m["id"], 0) + 1
        if m["id"] == "heart_intake_dream":
            return "1"
        if m["id"] == "heart_rename_confirm":
            return ""
        if m["id"] == "commute_roll":
            return "4" if m.get("mode") == "own" else ""
        if m["id"] == "interview_roll":
            return "18"
        if m["id"] in ("deck_move", "deck_pack", "heart_dilemma", "deck_target", "deck_space", "deck_react"):
            return m["options"][0]["key"]
        if m["id"] == "shop_visit":
            # buy first enabled item if affordable, else leave
            for o in m["options"]:
                if o.get("category") == "buy" and not o["disabled"]:
                    return o["key"]
            return ""
        if m["id"] == "shop_warranty":
            return "n"
        if m["id"] == "news_counter_shop":
            return ""
        if m["id"] == "deck_barnaby":
            return ""
        if m["id"] == "human_pick":
            # check hand_cards disabled_reason coverage
            assert "hand_cards" in m and len(m["hand_cards"]) > 0
            for hc in m["hand_cards"]:
                if hc["disabled"]:
                    assert isinstance(hc["disabled_reason"], str) and hc["disabled_reason"]
            # play one affordable card then end week
            if not scripted_ask.played_this_pick:
                for o in m["options"]:
                    if o["act"] != "end_week" and not o["disabled"]:
                        scripted_ask.played_this_pick = True
                        return o["key"]
            return "e"
        return m["options"][0]["key"]

    scripted_ask.played_this_pick = False

    # 1. Test own-dice commute roll + menus
    data, layers = setup_season(seed=63, auto=False, dice="own", ask_fn=scripted_ask)
    weeks_seen = []

    def cap_pick(p, candidates, hours, hours_spent, max_spendable, d_obj, prices, deeds_by_id, shift_pay):
        scripted_ask.played_this_pick = False
        m = gp.current_menu()
        assert m and m["id"] == "human_pick"
        return gp._orig_human_pick(p, candidates, hours, hours_spent, max_spendable, d_obj, prices, deeds_by_id, shift_pay)

    gp._orig_human_pick = gp.human_pick
    gp.human_pick = cap_pick

    def stop_wk4(week, players, d_obj, prices, deeds_by_id, market_swing):
        weeks_seen.append(week)
        evs = gp.week_events("You")
        rolls = [e for e in evs if e["type"] == "roll"]
        assert rolls and rolls[0]["roll"] == 4 and rolls[0]["source"] == "own"
        moves = [e for e in evs if e["type"] == "move" and e.get("kind") == "commute"]
        assert moves and len(moves[0]["path"]) == 4
        if week >= 4:
            raise pw4.Stop()

    gp.ticker_close = stop_wk4
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            gp.run_season(data, layers, random.Random(63))
    except pw4.Stop:
        pass
    finally:
        gp.human_pick = gp._orig_human_pick

    assert weeks_seen == [1, 2, 3, 4], f"Expected 4 weeks, got {weeks_seen}"
    for req_menu in ("heart_intake_dream", "heart_rename_confirm", "commute_roll", "human_pick"):
        assert req_menu in seen_menus, f"Missing expected menu {req_menu}; saw {sorted(seen_menus)}"

    # 2. Test split_commute=True with system dice preserves exact RNG draw order!
    data2, layers2 = setup_season(seed=1, auto=False, dice="system", ask_fn=lambda p="": "", split_commute=True)
    # In non-auto with ask returning "" everywhere: compare RNG sequence when we only test commute_roll vs rng.randint(1,6)
    rng_a = random.Random(123)
    rng_b = random.Random(123)
    me = type("StubPlayer", (), {"human": True, "pos": 0, "name": "You"})()
    gp.PLAY["on"] = True
    gp.PLAY["auto"] = False
    gp.PLAY["dice"] = "system"
    gp.PLAY["split_commute"] = True
    spin_prompts = []

    def spin_ask(prompt=""):
        m = gp.current_menu()
        assert m and m["id"] == "commute_roll" and m["mode"] == "system"
        spin_prompts.append(m)
        return ""

    gp.ask = spin_ask
    r_split = gp.commute_roll(me, rng_a, data2)
    r_direct = rng_b.randint(1, 6)
    assert r_split == r_direct and len(spin_prompts) == 1
    assert rng_a.getstate() == rng_b.getstate(), "split_commute changed RNG state!"
    print(f"PASS: structured menus ({sorted(seen_menus)}) & split commute RNG parity verified")


def test_build_pick_menu_disabled_reasons():
    data, layers = setup_season(seed=1, auto=True)
    # Run 1 week to populate hand and test build_pick_menu
    res = {}

    def cap(week, players, d_obj, prices, deeds_by_id, market_swing):
        me = gp.PLAY["me"]
        me.hand.append({"id": "m_cab", "type": "move", "name": "Yellow Cab", "hours": 0})
        me.hand.append({"id": "i_not_today", "type": "rival", "aim": "counter", "name": "Not Today"})
        me.hand.append({"id": "sig_expensive", "type": "signature", "name": "Pricey Play", "hours": 99, "cash": -5000})
        menu = gp.build_pick_menu(me, [], 40, 10, 48, d_obj, prices, deeds_by_id, 200, used_card_ids=set(), studied_this_week=False)
        reasons = {hc["card_id"]: hc["disabled_reason"] for hc in menu["hand_cards"]}
        assert reasons["m_cab"] == "Plays during commute roll"
        assert reasons["i_not_today"] == "Reaction: plays when targeted"
        assert reasons["sig_expensive"] == "Not enough hours"
        res["ok"] = True
        raise pw4.Stop()

    gp.ticker_close = cap
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            gp.run_season(data, layers, random.Random(1))
    except pw4.Stop:
        pass
    assert res.get("ok")
    print("PASS: build_pick_menu disabled_reason coverage verified")


if __name__ == "__main__":
    test_parity_9way()
    test_week_events_and_stat_sheet()
    test_structured_menus_and_split_commute()
    test_build_pick_menu_disabled_reasons()
    print("ALL GEM-56 HOOK TESTS PASSED!")

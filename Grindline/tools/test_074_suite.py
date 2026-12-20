#!/usr/bin/env python3
"""0.7.4 engine tests: season lengths (36 / 48 / Endless / classic 24), the expansions list (Night Market is #1),
the Night Market stalls, and the save recorder's record-and-replay round trip."""
import json, os, queue, random, subprocess, sys, tempfile, threading

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
os.chdir(HERE)
import grindline_play as gp
import grindline_shop as gs
import grindline_062_systems as g62
import grindline_desk as gdk
import grindline_deck as gdeck
import grindline_modes as gm
import grindline_expansions as gx
import grindline_nightmarket074 as gnm
import grindline_save074 as gsave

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
    gp.SHOP = shop
    desk = gdk.Desk(data, sys062=sysm, shop=shop, say=quiet, ask=ask)
    gp.DECK = gdeck.Deck(json.load(open("grindline_deck.json", encoding="utf-8")), data, seed, say=quiet, ask=ask)
    return data, players, me, desk, ask


# ------------------------------------------------------------------ seasons
def test_modes_data():
    ids = [m["id"] for m in gm.modes()]
    assert ids[:3] == ["standard_36", "extended_48", "endless"] and "classic_24" in ids, ids
    assert "nightmarket" not in ids, "Night Market is an expansion now, not a season"
    assert gm.default_id() == "standard_36"
    for mid, wk in (("standard_36", 36), ("extended_48", 48), ("classic_24", 24)):
        data = gp.load_data()
        m = gm.apply_mode(gp, data, mid)
        acts = data["meta"]["acts"]
        assert data["meta"]["max_weeks"] == wk, (mid, data["meta"]["max_weeks"])
        assert [a["act"] for a in acts] == [1, 2, 3, 4] and acts[0]["weeks"][0] == 1 and acts[-1]["weeks"][1] == wk, acts
        assert gm.label_week(m, wk).endswith(f"{wk}") or str(wk) in gm.label_week(m, wk), gm.label_week(m, wk)
    data = gp.load_data()
    m = gm.apply_mode(gp, data, "endless")
    assert gm.is_endless(m) and data["meta"]["max_weeks"] >= 9999
    assert gp._check_win_074 is not None, "Endless wraps check_win so a win is a milestone"
    data = gp.load_data()
    gm.apply_mode(gp, data, "standard_36")
    assert gp._check_win_074 is None, "leaving Endless restores the normal win check"
    print("PASS: seasons from grindline_modes.json: 36, 48, Endless and classic 24 set weeks, acts and wins")


def test_mode_menu_shape():
    menu = gm.menu()
    assert menu["id"] == "title_mode" and menu["options"][-1]["key"] == ""
    assert all(o["label"] for o in menu["options"])
    print("PASS: season-length menu lists every season with a Back button")


# ------------------------------------------------------------------ expansions
def test_expansions_manifest():
    av = gx.available()
    assert av and av[0]["id"] == "nightmarket" and int(av[0]["n"]) == 1, av
    assert gx.parse("NightMarket, bogus") == ["nightmarket"]
    picks = iter(["x:nightmarket", "x:nightmarket", "x:nightmarket", "go"])
    seen = []

    def ask_menu(menu):
        seen.append([o["label"] for o in menu["options"]])
        return next(picks)
    assert gx.choose(ask_menu, []) == ["nightmarket"]
    assert seen[0][0].startswith("[ ]") and seen[1][0].startswith("[x]"), seen[:2]
    assert gx.choose(lambda m: "", []) is None, "Back returns None"
    objs = gx.start(["nightmarket"], here=HERE, seed=4, desk=None, say=quiet, ask=quiet, auto=True)
    assert isinstance(objs.get("nightmarket"), gnm.NightMarket)
    print("PASS: expansions come from grindline_expansions.json; tick/untick/Start/Back work; Night Market starts")


def test_nightmarket_stalls():
    # Enter from Pawn & Refurb (free), eat dumplings, open a crate, leave
    data, players, me, desk, ask = make_world(answers=["1", "2", ""])
    nm = gnm.NightMarket(HERE, seed=4, desk=desk, say=quiet, ask=ask, auto=False)
    assert desk.nightmarket is nm
    opts = {o["key"]: o for o in desk.options(me, {"week": 3, "rem": 40})}
    assert "night" in opts, opts.keys()
    me.pos = 4
    me.add_clutter("hangry")
    joy0, cash0 = me.bonus_joy, me.cash
    MENUS.clear()
    used = desk.run(me, "night", {"week": 3, "rem": 40})
    assert used == 2, used                                        # crate 2h, entry free on square 4
    assert me.bonus_joy == joy0 + 2 + 6, (me.bonus_joy, joy0)
    assert not any(c.get("id") == "hangry" for c in me.discard), "dumplings shred the Hangry card"
    flips = nm.stalls["nm_03"]["effect"]["flip_d6_cash"]
    assert me.cash - cash0 + 35 + 120 in flips, (me.cash, cash0)
    assert MENUS.count("desk_nightmarket") == 3, MENUS
    # Same week again: no entry fee, crate is used up
    ask.left.extend(["2", ""])
    me.pos = 10
    assert desk.run(me, "night", {"week": 3, "rem": 38}) == 0
    # Next week, away from the Pawn: a 1h errand
    ask.left.extend([""])
    assert desk.run(me, "night", {"week": 4, "rem": 40}) == 1
    print("PASS: Night Market: free from Pawn & Refurb, 1h errand elsewhere, dumplings, Benny's crate once a week")


def test_nightmarket_bench_swap_barnaby():
    data, players, me, desk, ask = make_world(answers=["3", "4", "1", "5", "2", ""])
    nm = gnm.NightMarket(HERE, seed=4, desk=desk, say=quiet, ask=ask, auto=False)
    me.pos = 4
    me.gear["escooter"] = {"bargain": True, "mortgaged": False}
    me.add_clutter("couch")
    deck0 = len(me.deck) + len(me.discard)
    standing0, cash0 = me.standing, me.cash
    used = desk.run(me, "night", {"week": 5, "rem": 40})
    assert used == 4, used
    assert me.gear["escooter"]["bargain"] is False, "repair bench strips the flaw"
    assert len(me.deck) + len(me.discard) == deck0, "swap meet trades one card for one card"
    assert any(c.get("rarity") == "uncommon" for c in me.deck + me.discard), "an Uncommon card came back"
    assert nm.S(me)["hat"] and me.cash == cash0 - 40 - 20 - 380, (me.cash, cash0)   # 0.7.7: $20 swap fee, $380 hat (Clock GEM-199)
    assert gp.SHOP.interview_bonus(me) >= 2, "the felt hat helps interviews"
    print("PASS: Night Market: repair bench, swap meet (clutter for an Uncommon), Barnaby's felt hat")


def test_nightmarket_blocked_without_hours():
    data, players, me, desk, ask = make_world()
    gnm.NightMarket(HERE, seed=4, desk=desk, say=quiet, ask=ask)
    me.pos = 12
    o = next(o for o in desk.options(me, {"week": 6, "rem": 0}) if o["key"] == "night")
    assert o["disabled"] and o["reason"], o
    print("PASS: Night Market button greys out with a reason when no hours are left")


# ------------------------------------------------------------------ save recorder
def _fake_season(req_q, ans_q, rng_seed, log):
    """A tiny engine: asks 6 questions, including a card pick, and logs what it got."""
    rng = random.Random(rng_seed)
    state = {"cash": 100}
    for i in range(6):
        if i == 2:
            cands = [("card", k, rng.randint(1, 9)) for k in range(3)]
            req_q.put(("pick", "you", cands))
            a = ans_q.get()
            state["cash"] += a[2] if a else 0
        elif i == 4:
            req_q.put(("sunday", {"week": 1}))
            req_q.put(("ask", "Next week?"))
            a = ans_q.get()
            state["cash"] += len(str(a))
        else:
            req_q.put(("ask", f"q{i}"))
            a = ans_q.get()
            state["cash"] += int(a or 0) * (i + 1)
        log.append(dict(state))
    req_q.put(("done",))


def _table(req_q, ans_q, answers, shown):
    q = list(answers)
    while True:
        item = req_q.get()
        shown.append(item[0])
        if item[0] == "done":
            return
        if item[0] in gsave.PASS_THROUGH:
            continue
        a = q.pop(0)
        if a == "PICK1":
            a = item[2][1]
        ans_q.put(a)


def test_save_round_trip():
    tmp = tempfile.mkdtemp()
    path = os.path.join(tmp, "slot1.json")
    req_q, ans_q = queue.Queue(), queue.Queue()
    rec = gsave.Recorder(req_q, ans_q)
    rec.options = {"seed": 7, "mode": "endless", "expansions": ["nightmarket"]}
    log1, shown1 = [], []
    t = threading.Thread(target=_table, args=(req_q, ans_q, ["3", "1", "PICK1", "2", "yes", "5"], shown1))
    t.start()
    _fake_season(req_q, ans_q, 7, log1)
    t.join(5)
    doc = gsave.write(path, rec, "Week 1", 1, {"week": 1, "players": [["you", log1[-1]["cash"], 1, 0]]}, "0.7.4")
    back, why = gsave.read(path)
    assert why is None and back["options"]["expansions"] == ["nightmarket"] and back["options"]["mode"] == "endless"
    assert back["answers"][2] == {"pick": 1}, back["answers"]
    # Load: same seed, replay every answer; the table sees only the pass-through messages
    req_q2, ans_q2 = queue.Queue(), queue.Queue()
    rec2 = gsave.Recorder(req_q2, ans_q2)
    done = {"n": 0}
    rec2.on_replay_done = lambda: done.__setitem__("n", done["n"] + 1)
    rec2.start_replay(back["answers"])
    log2, shown2 = [], []
    t2 = threading.Thread(target=_table, args=(req_q2, ans_q2, [], shown2))
    t2.start()
    _fake_season(req_q2, ans_q2, 7, log2)
    t2.join(5)
    assert log2 == log1, (log1, log2)
    assert done["n"] == 1 and not rec2.replaying
    assert shown2 == ["done"], shown2          # replay shows nothing, not even the Sunday screens
    assert rec2.answers == back["answers"], "a save made after loading keeps the full history"
    print("PASS: save records every answer (card picks by position), load replays them silently to the same state")


def test_save_messages():
    tmp = tempfile.mkdtemp()
    p = os.path.join(tmp, "old.json")
    json.dump({"week": 4, "players": []}, open(p, "w"))
    doc, why = gsave.read(p)
    assert doc is None and why, "a non-save file gets a clear message"
    open(p, "w").write("{broken")
    doc, why = gsave.read(p)
    assert doc is None and why
    assert gsave.compatible({"game_version": "0.7.4"}, "0.7.4") and not gsave.compatible({"game_version": "0.7.3"}, "0.7.4")
    print("PASS: old, damaged and wrong-version saves fail with a message instead of crashing")


def test_text_front_seasons():
    for mid in ("standard_36", "extended_48", "classic_24"):
        out = subprocess.run([sys.executable, "grindline_play.py", "--auto", "--seed", "5", "--mode", mid,
                              "--expansions", "nightmarket"], capture_output=True, text=True, timeout=600)
        assert out.returncode == 0, (mid, out.stderr[-800:])
        assert ("season ends" in out.stdout or "won it in week" in out.stdout or "door" in out.stdout
                or "You won." in out.stdout), (mid, out.stdout[-400:])     # 0.7.6: the auto seat can win too
    print("PASS: full auto seasons finish in 36, 48 and 24-week modes with Night Market ticked")


# ------------------------------------------------------------------ starter gear (0.7.4 wires all eight)
def _gear_world(gid, answers=()):
    import grindline_gear074 as gg
    import grindline_welcome072 as gw
    data, players, me, desk, ask = make_world(answers=answers)
    cc = json.load(open("grindline_char_creation.json", encoding="utf-8"))
    me.starter_gear_item = next(g for g in cc["starter_gear"] if g["id"] == gid)
    gp.DESK = desk
    gp.SYS062 = desk.sys
    gp.NEWS = None
    gp.PLAY["week"] = 3
    assert gid in gw.LIVE_GEAR
    return gg, data, players, me, desk, ask


def test_starter_gear_all_live():
    import grindline_welcome072 as gw
    cc = json.load(open("grindline_char_creation.json", encoding="utf-8"))
    assert {g["id"] for g in cc["starter_gear"]} <= set(gw.LIVE_GEAR), "every starter gear item is selectable"
    flow = gw.WelcomeFlow(gp.load_data(), json.load(open("grindline_deck.json", encoding="utf-8")),
                          cc_data=cc, seed=3)
    m = flow.step_menu(4)
    assert not any(o.get("disabled") for o in m["options"] if o.get("gear_id")), m["options"]
    assert not any("later build" in str(o) for o in flow.season_menu()["options"])
    print("PASS: all 8 starter gear items are live (none greyed out 'coming in a later build')")


def test_starter_gear_hooks():
    gg, data, players, me, desk, ask = _gear_world("sg_tiffin_lunchbox")
    base = gp.DECK.no_hangry
    gg.install(gp, me, live=False)
    assert gp.DECK.no_hangry(me)
    gp.PLAY["week"] = 20
    assert gp.DECK.no_hangry(me) == base(me), "lunchbox only covers Act 1"

    gg, data, players, me, desk, ask = _gear_world("sg_pocket_ledger", answers=["", ""])
    gp.DESK = desk
    gg.install(gp, me, live=False)
    me.pos = 3
    assert me.dividend_boost > 1.0
    assert desk.sys.exchange_cost_hours(me) == 0, "first Exchange visit of the Act is free"
    prices = {t: c["base"] for t, c in data["market"]["tickers"].items()}
    used = desk.run_stocks(me, {"week": 3, "rem": 40, "prices": prices})
    assert used == 0, used
    assert desk.sys.exchange_cost_hours(me) == 0, "open for the rest of the week"
    desk.sys.S(me)["exchange_unlocked_week"] = None
    assert desk.sys.exchange_cost_hours(me) == 1, "second visit in the same Act costs the hour again"

    gg, data, players, me, desk, ask = _gear_world("sg_earbuds")
    gg.install(gp, me, live=False)
    n0 = sum(1 for c in me.discard if c.get("id") == "burnout")
    gp.PLAY["_ot_phase"] = True
    me.add_clutter("burnout"); me.add_clutter("burnout")
    gp.PLAY["_ot_phase"] = False
    me.add_clutter("burnout")
    assert sum(1 for c in me.discard if c.get("id") == "burnout") == n0 + 2, "only the first overtime Burnout is blocked"

    gg, data, players, me, desk, ask = _gear_world("sg_used_tablet")
    gg.install(gp, me, live=False)
    gp.DECK.hours_mod(me)
    _, t = gp.DECK.study_mod({"id": "x", "type": "study"}, 4, 200)
    assert t == 170, t
    c0 = me.credentials
    gp.DECK.after_play(me, "study", {"id": "st", "type": "study"}, {"data": data, "week": 3, "prices": {}, "deeds_by_id": {}})
    gp.DECK.after_play(me, "study", {"id": "st", "type": "study"}, {"data": data, "week": 3, "prices": {}, "deeds_by_id": {}})
    assert me.credentials >= c0 + 1
    print("PASS: starter gear hooks: lunchbox (Act 1 Hangry), ledger (free Exchange per Act, dividends), "
          "earbuds (first overtime Burnout), study tablet (tuition, weekly Cred)")


def test_herald_reshuffles():
    import grindline_news as gn
    nw = gn.NewsEngine(gn.load_herald(HERE), None, 5, enabled=True, say=quiet, ask=quiet, auto=True)
    got = [nw.week_open(w) for w in range(1, 61)]
    assert all(g for g in got), "the Herald keeps printing past week 36"
    print("PASS: the Herald reshuffles its headlines in 48-week and Endless seasons")


def test_0741_fixes():
    """0.7.4.1: pack-card hover guard (GEM-200), no doubled subtitles, landing titles use the board name."""
    import ast
    src = open(os.path.join(HERE, "grindline3d.py"), encoding="utf-8").read()
    tree = ast.parse(src)
    fns = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    ns = {"re": __import__("re")}
    exec(compile(ast.Module(body=[fns["_same_words"]], type_ignores=[]), "g3d", "exec"), ns)
    sw = ns["_same_words"]
    assert sw("How many players at this computer?", "How many players at this computer?")
    assert sw("Overtime Thursday. Stay late?", "Overtime Thursday: stay late")
    assert not sw("Cash $850", "Pick a card to keep.")
    assert not sw("", "anything")
    assert "_destroy_quiet(b)" in src and src.count("_destroy_quiet(b)") >= 3
    import grindline_ui072 as u2, grindline_ui073 as u3

    class Gone:
        def is_empty(self):
            return True

    class Live:
        def is_empty(self):
            return False
    for u in (u2, u3):
        assert u._gone(None) and u._gone(Gone()) and not u._gone(Live()) and not u._gone(object())
    import grindline_ui074 as u4
    u4._G = {"LAZY8_SPACES": [{"short": "x"}] * 8 + [{"short": "Park Gazebo"}] + [{"short": "Plaza Fntn"}] * 6
                              + [{"short": "Midtown Twrs"}]}
    m = u4._board_named_title({"id": "square_land", "title": "Family Milestone", "square_idx": 8})
    assert m["title"] == "Park Gazebo · Family Milestone", m["title"]
    m = u4._board_named_title({"id": "square_land", "title": "Life Crossroads", "square_idx": 9})
    assert m["title"] == "Plaza Fountain · Life Crossroads", m["title"]
    m = u4._board_named_title({"id": "square_land", "title": "Midtown Towers", "square_idx": 15})
    assert m["title"] == "Midtown Towers", m["title"]
    print("PASS: 0.7.4.1 pack hover guard, single subtitles, board names on landing windows")


if __name__ == "__main__":
    test_modes_data()
    test_mode_menu_shape()
    test_expansions_manifest()
    test_nightmarket_stalls()
    test_nightmarket_bench_swap_barnaby()
    test_nightmarket_blocked_without_hours()
    test_save_round_trip()
    test_save_messages()
    test_starter_gear_all_live()
    test_starter_gear_hooks()
    test_herald_reshuffles()
    test_text_front_seasons()
    test_0741_fixes()
    print("ALL 0.7.4 TESTS PASSED!")

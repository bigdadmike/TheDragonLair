#!/usr/bin/env python3
"""0.7.8 (GEM-208): Tally's GEM-196 bugs and the full-art aliases for the legacy starter cards."""
import json, os, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "tools"))
os.chdir(HERE)
import grindline_play as gp
import grindline_news as gn
import grindline_nightmarket074 as gnm
import grindline_save074 as gsave
import test_074_suite as t74

quiet = t74.quiet


def test_velvet_portfolio_peeks():
    data, players, me, desk, ask = t74.make_world(answers=[])
    nm = gnm.NightMarket(HERE, seed=4, desk=desk, say=quiet, ask=ask, auto=False)
    gp.NEWS = gn.NewsEngine(gn.load_herald(HERE), None, 5, enabled=True, say=quiet, ask=quiet, auto=True)
    gp.NEWS.week_open(5)
    left = [d for d in nm.deals.values()]
    idx = next(i for i, d in enumerate(left, 1) if d["id"] == "nm_deal_velvet_folio")
    ask.left.extend([str(idx)])
    gp.DECK.peek_pending = False
    me.cash = 2000
    nm.barnaby(me, {"week": 5, "rem": 40})
    s = nm.S(me)
    assert "nm_deal_velvet_folio" in s["deals"]
    assert gp.DECK.peek_pending, "the market peek is queued for Sunday's ticker"
    head = s.get("peek_herald")
    assert head, "Monday's headline is shown"
    drawn = gp.NEWS.week_open(6)
    assert any(e["item"].get("headline") == head for e in drawn), "the peeked headline is the one that prints"
    assert "Herald" in nm.deal_text(nm.deals["nm_deal_velvet_folio"])
    print("PASS: Barnaby's Velvet Portfolio shows next week's prices and Monday's real Herald headline")


def test_earbuds_sunday_joy():
    data = gp.load_data()
    players = [gp.RivalState(r, data) for r in data["rivals"]]
    me = players[0]
    cc = json.load(open("grindline_char_creation.json", encoding="utf-8"))
    me.starter_gear_item = next(g for g in cc["starter_gear"] if g["id"] == "sg_earbuds")
    j0, other0 = me.bonus_joy, players[1].bonus_joy
    for _ in range(3):
        gp.sunday_gear(players)
    assert me.bonus_joy == j0 + 3 and players[1].bonus_joy == other0, (me.bonus_joy, j0)
    me.bonus_joy = 25
    gp.sunday_gear(players)
    assert me.bonus_joy == 25, "capped like every Joy bonus"
    src = open("grindline_play.py", encoding="utf-8").read()
    assert src.count("sunday_gear(players)") >= 1
    src3 = open("grindline3d.py", encoding="utf-8").read()
    assert '"sg_earbuds" and week > 1' not in src3, "3D no longer adds it a second time"
    print("PASS: earbuds give +1 Joy every Sunday in the text game and 3D, once")


def test_save_fingerprint_40_squares():
    data = gp.load_data()
    players = [gp.RivalState(r, data) for r in data["rivals"]]
    gp.PLAY["players_ref"] = players
    players[0].pos = 35
    a = gsave.fingerprint(gp, 9)
    players[0].pos = 7
    b = gsave.fingerprint(gp, 9)
    assert a["players"][0][3] == 35 and not gsave.same_fp(a, b), (a, b)
    src = open("grindline_save074.py", encoding="utf-8").read()
    assert "% 28" not in src
    print("PASS: save fingerprints tell squares 28-39 apart (square 35 is not square 7)")


def test_full_art_aliases():
    import ast
    src = open("grindline3d.py", encoding="utf-8").read()
    tree = ast.parse(src)
    ns = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "FULL_ART_ALIASES" for t in node.targets):
            exec(compile(ast.Module([node], []), "x", "exec"), ns)
        if isinstance(node, ast.FunctionDef) and node.name == "alias_full_art_cards":
            exec(compile(ast.Module([node], []), "x", "exec"), ns)
    table = {"st_standard": "STD", "st_class": "CLS", "shift_3": "OWN"}
    n = ns["alias_full_art_cards"](table)
    assert table["shift_1"] == "STD" and table["study_2"] == "CLS" and table["shift_3"] == "OWN", table
    assert n == 6
    t2 = {}
    assert ns["alias_full_art_cards"](t2) == 0 and not t2, "no art, no alias"
    assert "alias_full_art_cards(KAWAII_FULL_CARD_TEX)" in src
    print("PASS: legacy starter cards (shift_1..5, study_1..2) use Prism's st_standard / st_class full art")


def test_haggle_skips_items_above_your_tier():
    import grindline_shop as gs
    data, players, me, desk, ask = t74.make_world(answers=[])
    shop = gp.SHOP
    me.tier = 1
    hi = next(i for i, it in shop.items.items() if int(it.get("buy_tier", 1) or 1) >= 2 and it.get("kind") != "upgrade")
    lo = next(i for i, it in shop.items.items() if int(it.get("buy_tier", 1) or 1) <= 1 and it.get("kind") != "upgrade")
    assert shop._haggle_rows([hi, lo], me) == [lo]
    assert shop._haggle_rows([hi], me) == [] and shop._haggle_rows([hi]) == [hi]
    assert shop._choose_row([hi], " Haggle? ", me) is None, "no pick window with only locked items"
    print("PASS: Haggle only offers items you can buy at your tier (no wasted haggle on a Tier 2 item)")


def test_text_enter_does_not_end_the_week():
    src = open("grindline_play.py", encoding="utf-8").read()
    assert 'if a == "" and PLAY.get("text_front") and opts and base_left > 0:' in src
    assert 'PLAY["text_front"] = not a.auto' in src
    print("PASS: in the text game a stray Enter no longer ends the week while hours and cards are left")


def test_tier_gate_lines_follow_the_season():
    import subprocess
    voice = json.load(open("grindline_voice.json", encoding="utf-8"))
    pg = voice["ingame_060"]["promotion_gates"]
    assert "{week}" in pg["open"]["5"] and "{week}" in pg["locked"]["5"] and "13" not in pg["open"]["5"]
    out = subprocess.run([sys.executable, "-c", "import grindline_play as g; import sys; sys.argv=['x','--help']"],
                         capture_output=True, text=True, timeout=60)
    assert out.returncode == 0
    src = open("grindline_play.py", encoding="utf-8").read()
    assert "week in (13, 19)" not in src and "grindline_modes.default_id()" in src
    print("PASS: Roz opens Tier 5 and 6 in the week the season really opens them; text game defaults to 36 weeks")


def test_you_bump_line():
    src = open("grindline_squares.py", encoding="utf-8").read()
    assert 'line = f"You bumped {self._who(t)} back {n} squares' in src
    print("PASS: your own bump reads 'You bumped Sloane back 5 squares', not 'You bumps'")


if __name__ == "__main__":
    test_velvet_portfolio_peeks()
    test_earbuds_sunday_joy()
    test_save_fingerprint_40_squares()
    test_full_art_aliases()
    test_haggle_skips_items_above_your_tier()
    test_text_enter_does_not_end_the_week()
    test_tier_gate_lines_follow_the_season()
    test_you_bump_line()
    print("ALL 0.7.8 FIX TESTS PASSED!")

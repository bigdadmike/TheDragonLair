#!/usr/bin/env python3
"""0.7.15 r4 tests (Duet as Anvil, GEM-365): promotion rewards at the Career Desk, Bargain copy by item kind,
shop label fit, the installer's .cmd files, and fetch_art without Pillow."""
import os, re, runpy, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "tools"))
os.chdir(HERE)
import grindline_play as gp
import test_073_desk_squares as t73


class FixedRng:
    def __init__(self, r):
        self.r = r

    def randint(self, a, b):
        return self.r

    def random(self):
        return 0.5

    def choice(self, s):
        return s[0]

    def shuffle(self, s):
        return None


def test_promotion_rewards():
    data, players, me, desk, sysm, shop, prices, ask = t73.make_world()
    me.tier = 1
    sig = me.path["signature_cards"].get("2")
    cards0 = len(me.deck) + len(me.discard) + len(me.hand)
    ok = gp.promotion_interview(me, FixedRng(20), data)
    assert ok and me.tier == 2, "a natural 20 passes"
    if sig:
        assert len(me.deck) + len(me.discard) + len(me.hand) > cards0, "the tier-2 signature card joins the discard pile"
    me2 = players[1]
    me2.tier = 1
    assert not gp.promotion_interview(me2, FixedRng(1), data), "a natural 1 fails"
    print("PASS: Career Desk promotion uses the shared interview: pass adds the tier, signature card and rewards")


def test_suit_counts():
    data, players, me, desk, sysm, shop, prices, ask = t73.make_world()
    b0 = gp.promotion_bonus(me)
    me.gear["suit"] = {"bargain": False, "mortgaged": False}
    assert gp.promotion_bonus(me) == b0 + 3, "the suit adds +3 to the interview"
    print("PASS: the interview suit adds +3 at the desk")


def test_bargain_copy():
    import grindline_ui0713_shopcards as sc
    assert sc.bargain_flaw_copy({"item_id": "coffee_punch", "label": "Buy Coffee Punch Card"}, {}).endswith("1 in 6 do nothing.")
    assert sc.bargain_flaw_copy({"item_id": "meal_prep_tubs"}, {}).endswith("1 in 6 do nothing.")
    assert sc.bargain_flaw_copy({"item_id": "lunchbox_upgrade"}, {}).endswith("1 in 6 break down.")
    assert sc.bargain_flaw_copy({"label": "Buy Coffee Punch Card"}, {}).endswith("1 in 6 do nothing."), "'car' must not match 'card'"
    assert sc.bargain_flaw_copy({}, {}, menu_id="desk_gear").endswith("1 in 6 break down.")
    print("PASS: Bargain copy follows the shop's item kind (a used-up item may do nothing, a kept one may break down)")


def test_label_fit():
    import grindline_ui0713_shopcards as sc

    class Lbl:
        def __init__(self):
            self.scale_x = 0.58
            self.width = 0.9

        @property
        def scale(self):
            return self.scale_x

        @scale.setter
        def scale(self, v):
            self.scale_x = v
    lb = Lbl()
    sc._fit_btn_label(lb, "Pet the Cat · 1 Rest card · +2 Joy", 0.30)
    assert lb.width * lb.scale_x <= 0.30 * 0.66 + 1e-9 or lb.scale_x == 0.26, lb.scale_x
    print("PASS: long labels shrink to fit inside the pill")


def test_cmd_files():
    for n in ("Install-Game.cmd", "GRINDLINE.cmd", os.path.join("tools", "pick-python.cmd")):
        raw = open(n, "rb").read()
        assert not raw.startswith(b"\xef\xbb\xbf"), n + ": no byte-order mark"
        raw.decode("ascii")
        assert raw.count(b"\r\n") == raw.count(b"\n"), n + ": CRLF line ends"
    inst = open("Install-Game.cmd", encoding="ascii").read()
    assert not re.search(r"\(\s*\r?$", inst, re.M), "no ( ) blocks, so no echo can close one early"
    assert "pick-python.cmd" in inst and "fetch_art.py" in inst and ":artfail" in inst
    pick = open(os.path.join("tools", "pick-python.cmd"), encoding="ascii").read()
    assert "3.13 3.12 3.14" in pick and "<= (3, 14)" in pick, "3.15 is skipped"
    print("PASS: Install-Game.cmd, GRINDLINE.cmd and pick-python.cmd are ASCII with CRLF; Python 3.13/3.12/3.14, 3.15 skipped")


def test_fetch_art_needs_pillow():
    saved = sys.modules.get("PIL", "absent")
    sys.modules["PIL"] = None
    argv = sys.argv
    sys.argv = ["fetch_art.py", "--near", HERE]
    code = None
    try:
        runpy.run_path(os.path.join("tools", "fetch_art.py"), run_name="__main__")
    except SystemExit as e:
        code = e.code
    finally:
        sys.argv = argv
        if saved == "absent":
            del sys.modules["PIL"]
        else:
            sys.modules["PIL"] = saved
    assert code not in (0, None), "fetch_art must stop with an error without Pillow"
    print("PASS: fetch_art stops with exit code 1 when Pillow is missing")


if __name__ == "__main__":
    test_promotion_rewards()
    test_suit_counts()
    test_bargain_copy()
    test_label_fit()
    test_cmd_files()
    test_fetch_art_needs_pillow()
    print("ALL 0.7.15 r4 TESTS PASSED!")

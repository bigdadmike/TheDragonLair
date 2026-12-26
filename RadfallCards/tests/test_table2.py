"""Unit checks for view/table2.py (P1_GEM-736 Step 2, Gamerz 3 plain fixes, Gandor help line)."""
import os
import re
import sys
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "view"))

import play as V
import table2 as T2
from radfall import cards as C, engine as E


class Table2Checks(unittest.TestCase):
    def test_gandor_help_line_present(self):
        self.assertIn("Two of the same keyword: only the bigger number counts.", V.HELP)

    def test_merged_keyword_badge(self):
        class FakePerm:
            def __init__(self, kws):
                self.uid = 1
                self.card = {"keywords": kws}

        class FakeGame:
            board = []

        badge = T2._merged_keyword_badge(FakeGame(), {"keywords": ["Irradiate 2"]}, FakePerm(["Irradiate 1"]))
        self.assertEqual(badge, "Irradiate 2 (highest counts)")
        none_badge = T2._merged_keyword_badge(FakeGame(), {"keywords": ["Guard"]}, FakePerm(["Irradiate 1"]))
        self.assertIsNone(none_badge)

    def test_clean_target_prefixes(self):
        cards = C.load_cards()
        fac = C.derive_factions(cards)
        decks = C.load_decks(cards, fac)
        g = E.Game(decks["glass"], decks["rust"], names=("The Lens", "The Rusted"), humans=(True, False), seed=7, cards=cards, factions=fac)
        o_player = {"label": "The Rusted (the player)", "value": ("player", 1)}
        self.assertTrue(T2._clean_target_label(g, o_player, 0).startswith("Rival Chief: The Rusted"))

    def test_own_ip_and_zero_exclamations(self):
        with open(os.path.join(ROOT, "view", "table2.py"), encoding="utf-8") as fh:
            src = fh.read()
        bad = re.compile(r"\{T\}|\b[Tt]apped\b|\b[Uu]ntap|\b[Tt]ap\b|Fallout|Vault-Tec|\bmana\b|\bgraveyard\b|\bplaneswalker\b", re.IGNORECASE)
        for m in re.finditer(r"\"([^\"\n]*)\"", src):
            s = m.group(1)
            self.assertIsNone(re.search(r"[A-Za-z.]![\s]|[A-Za-z]!$", s), s)
            self.assertIsNone(bad.search(s), s)

    def test_game_over_dict_sync_and_end_overlay(self):
        app = T2.Table2App(win_size=(1280, 720))
        app.pick.update(diff="thick", dice="game", you="glass", rival="rust")
        app.start(seed=7)
        app.stage = "table"
        for over in (
            {"winner": 0, "why": "Last One Standing"},
            {"winner": 1, "why": "The Reckoning"},
            {"winner": None, "why": "sixty turns"},
        ):
            app._fx_over = False
            app.g.over = over
            app.look = False
            app.draw_table2()


if __name__ == "__main__":
    unittest.main()

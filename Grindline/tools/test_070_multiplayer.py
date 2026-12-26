#!/usr/bin/env python3
"""GRINDLINE 0.7.1 Hot-Seat Multiplayer Test Suite (P1_GEM-153)."""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import grindline_hotseat as hs


class TestHotSeat071(unittest.TestCase):
    def test_01_three_human_one_ai_full_season(self):
        humans = [
            {"name": "Alex", "color": "gold", "path": "corporate"},
            {"name": "Sloane", "color": "violet", "path": "tech"},
            {"name": "Devon", "color": "emerald", "path": "finance"},
        ]
        sess = hs.HotSeatSession(humans=humans, fill_ai=True, difficulty="thick", dice_mode="own", seed=7, max_weeks=24)
        self.assertEqual(len(sess.seats), 4)
        self.assertEqual(sum(1 for s in sess.seats if s["human"]), 3)
        self.assertEqual(sum(1 for s in sess.seats if not s["human"]), 1)
        self.assertEqual(sess.dice_mode, "system")
        self.assertTrue(sess.handoff_active)
        self.assertEqual(sess.visible_hand(), [])
        while not sess.finished:
            if sess.handoff_active:
                self.assertEqual(sess.visible_hand(), [])
                hc = sess.handoff_card()
                self.assertTrue(hc["prompt"].startswith("Pass the mouse to "))
                self.assertEqual(hc["button"], "I'm ready")
                sess.confirm_ready()
            if sess.active_seat["human"]:
                self.assertTrue(len(sess.visible_hand()) > 0)
            else:
                self.assertEqual(sess.visible_hand(), [])
            sess.play_turn_step()
            sess.end_turn()
        ws = sess.winner_screen()
        self.assertIsNotNone(ws)
        self.assertEqual(len(ws["table"]), 4)
        self.assertEqual(ws["play_again_button"], "Play again with the same people")
        again = sess.play_again_same_people()
        self.assertEqual([s["name"] for s in again.seats], [s["name"] for s in sess.seats])

    def test_02_dice_lock_for_multiplayer_only(self):
        solo = hs.build_dice_options(1)
        self.assertFalse(solo[1]["disabled"])
        self.assertIsNone(solo[1]["disabled_reason"])
        mp = hs.build_dice_options(2)
        self.assertTrue(mp[1]["disabled"])
        self.assertEqual(mp[1]["disabled_reason"], "Multiplayer games use the game's dice")

    def test_03_no_ai_option(self):
        humans = [{"name": "P1", "color": "gold"}, {"name": "P2", "color": "rose"}]
        sess = hs.HotSeatSession(humans=humans, fill_ai=False, seed=3)
        self.assertEqual(len(sess.seats), 2)
        self.assertTrue(all(s["human"] for s in sess.seats))

    def test_04_mid_turn_save_load_resumes_on_handoff_hidden_hand(self):
        humans = [{"name": "P1", "color": "gold"}, {"name": "P2", "color": "rose"}, {"name": "P3", "color": "violet"}]
        sess = hs.HotSeatSession(humans=humans, fill_ai=True, seed=11)
        sess.confirm_ready()
        sess.play_turn_step()
        sess.end_turn()  # now P2's turn
        sess.confirm_ready()
        sess.play_turn_step()
        with tempfile.NamedTemporaryFile("w+", suffix=".json", delete=False) as tf:
            json.dump(sess.to_save_dict(), tf)
            path = tf.name
        try:
            with open(path, "r", encoding="utf-8") as f:
                loaded = hs.HotSeatSession.from_save_dict(json.load(f))
            self.assertEqual(loaded.active_seat["name"], "P2")
            self.assertTrue(loaded.handoff_active)
            self.assertEqual(loaded.visible_hand(), [])
            self.assertEqual(loaded.handoff_card()["prompt"], "Pass the mouse to P2")
        finally:
            os.remove(path)

    def test_05_welcome_flow_and_multiplayer_launcher(self):
        wm = hs.build_welcome_players_menu()
        self.assertEqual(wm["title"], "How many players at this computer?")
        self.assertEqual([o["players"] for o in wm["options"]], [1, 2, 3, 4])
        self.assertTrue(os.path.isfile(os.path.join(HERE, "GRINDLINE.cmd")))
        with open(os.path.join(HERE, "grindline_play.py"), "r", encoding="utf-8") as f:
            gp_txt = f.read()
        self.assertIn("How many people at this computer?", gp_txt)
        self.assertIn("--players", gp_txt)
        with open(os.path.join(HERE, "grindline3d.py"), "r", encoding="utf-8") as f:
            g3_txt = f.read()
        self.assertIn("setup_players", g3_txt)
        self.assertIn("WELCOME_PLAYERS_PROMPT", g3_txt)


if __name__ == "__main__":
    unittest.main(verbosity=2)

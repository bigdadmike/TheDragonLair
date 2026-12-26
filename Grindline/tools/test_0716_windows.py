"""GRINDLINE 0.7.16: the window-order rule, checked without a screen.

    python tools/test_0716_windows.py

Michael, 12-21: "we should look to limit collisions" (screens overlapping), after Help drew through the Card Library.
grindline_ui0716.plan() is the one rule that orders every window. This walks every ordered pair and every ordered
triple of the game's windows through it and checks, for each:
  - never two player-opened windows at once (opening one closes the other);
  - every game-opened window is behind every player-opened window;
  - each window gets its own slab of depth, at least SLAB apart, and a slab is wider than a window is deep;
  - windows the game opens keep the order they opened in; closing one never reorders the rest;
  - Help / Card Library and Pause sit in front of everything else.
The real-window walk (every pair opened for real, screenshots compared) is QA/window_pairs_0716.md in the build.
"""
import itertools
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import grindline_ui0716 as W

ENGINE = list(W.ENGINE_ROOTS)
OVERLAY = ["stat_sheet", "piles", "help_061", "market", "standings", "sound"]
KIND = {**{n: "engine" for n in ENGINE}, **{n: "overlay" for n in OVERLAY}}
WINDOW_DEPTH = 0.09          # the deepest window's own parts, front to back


def run(seq):
    """Open the windows of seq one frame after another; return the final (order, closed list, depth of each)."""
    open_set, order, closed_all = [], [], []
    for name in seq:
        open_set.append(name)
        order, to_close = W.plan([(n, KIND[n]) for n in open_set], order)
        for n in to_close:
            open_set.remove(n)
            closed_all.append(n)
        order = [n for n in order if n not in to_close]
    depth, ei = {}, 0
    for n in order:
        if KIND[n] == "engine":
            depth[n] = W.ENGINE_Z0 - W.SLAB * ei
            ei += 1
        else:
            depth[n] = W.OVERLAY_Z
    return order, closed_all, depth


class WindowOrder(unittest.TestCase):
    def check(self, seq):
        order, closed, depth = run(seq)
        overlays = [n for n in order if KIND[n] == "overlay"]
        self.assertLessEqual(len(overlays), 1, f"{seq}: two player windows open: {overlays}")
        if overlays:
            self.assertEqual(order[-1], overlays[0], f"{seq}: a game window is in front of the player's window")
            newest = [n for n in seq if KIND[n] == "overlay"][-1]
            self.assertEqual(overlays[0], newest, f"{seq}: the newest player window is not the one kept")
        engines = [n for n in order if KIND[n] == "engine"]
        self.assertEqual(engines, [n for n in seq if KIND[n] == "engine"], f"{seq}: game windows changed order")
        zs = sorted(depth.values())
        for a, b in zip(zs, zs[1:]):
            self.assertGreaterEqual(b - a, W.SLAB - 1e-9, f"{seq}: two windows share a slab of depth")
        for n in order:                                  # smaller z is nearer the eye
            self.assertGreater(depth[n], W.LIBHELP_Z + WINDOW_DEPTH, f"{seq}: {n} reaches Help's depth")
        return order

    def test_slab_is_wider_than_a_window(self):
        self.assertGreater(W.SLAB, WINDOW_DEPTH)
        self.assertLess(W.PAUSE_Z, W.LIBHELP_Z - WINDOW_DEPTH)
        self.assertLess(W.LIBHELP_Z, W.OVERLAY_Z - WINDOW_DEPTH)
        # eight game windows stacked still stay behind the player's window
        self.assertGreater(W.ENGINE_Z0 - W.SLAB * (len(ENGINE) - 1), W.OVERLAY_Z + WINDOW_DEPTH)

    def test_every_pair(self):
        n = 0
        for a, b in itertools.permutations(ENGINE + OVERLAY, 2):
            self.check([a, b])
            n += 1
        self.assertEqual(n, 14 * 13)

    def test_every_triple(self):
        for seq in itertools.permutations(ENGINE + OVERLAY, 3):
            self.check(list(seq))

    def test_closing_keeps_the_rest_in_order(self):
        order = []
        open_now = [("modal_root", "engine"), ("cutin_root", "engine"), ("market", "overlay")]
        order, _ = W.plan(open_now, order)
        self.assertEqual(order, ["modal_root", "cutin_root", "market"])
        order, to_close = W.plan([("cutin_root", "engine"), ("market", "overlay")], order)   # the first one closed
        self.assertEqual((order, to_close), (["cutin_root", "market"], []))
        order, to_close = W.plan([("cutin_root", "engine"), ("market", "overlay"), ("sound", "overlay")], order)
        self.assertEqual(to_close, ["market"])
        self.assertEqual([n for n in order if n not in to_close], ["cutin_root", "sound"])

    def test_same_frame_two_overlays_keeps_one(self):
        order, to_close = W.plan([("stat_sheet", "overlay"), ("piles", "overlay")], [])
        self.assertEqual(len([n for n in order if n not in to_close]), 1)


if __name__ == "__main__":
    unittest.main(verbosity=1)

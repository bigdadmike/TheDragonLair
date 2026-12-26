"""Dexter, after 0.4.17: the reader says who across the table is ready to Toll the card, and whether you could pay."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_v0415 import X, bare, body, named, new, to


class TollNotes(unittest.TestCase):
    def table(self):
        g = bare(to(new(), "main"))
        g.board[:] = []
        clerk = body(g, 1, "Gate Ledger Clerk", 0, 4, uses=named("Gate Ledger Clerk")["uses"])
        return g, clerk

    def sites(self, g, n):
        for _ in range(n):
            g.enter(named("Roadhouse"), 0).tapped = False

    def test_nothing_left_to_pay_is_said(self):
        g, clerk = self.table()
        self.assertEqual(X.toll_notes(g, 0, named("Old-World Medkit")), ["Gate Ledger Clerk is ready to ask a Toll of 1 for it. You would have nothing left: it could be cancelled."])
        self.sites(g, 1)
        self.assertIn("nothing left", X.toll_notes(g, 0, named("Floor It"))[0])            # the one Site pays for the card itself
        self.sites(g, 2)
        self.assertIn("You would have 2 left, enough to pay.", X.toll_notes(g, 0, named("Floor It"))[0])

    def test_a_spent_clerk_and_a_survivor_card_say_nothing(self):
        g, clerk = self.table()
        self.sites(g, 5)
        self.assertEqual(X.toll_notes(g, 0, named("Barrel Roller")), [])
        self.assertEqual(X.toll_notes(g, 0, named("Signal Jammer")), [])                   # it answers a card; it is not answered itself
        clerk.tapped = True
        self.assertEqual(X.toll_notes(g, 0, named("Floor It")), [])

    def test_it_changes_nothing(self):
        g, clerk = self.table()
        self.sites(g, 2)
        before = [(x.uid, x.tapped) for x in g.board], g.pending["kind"], len(g.log)
        X.toll_notes(g, 0, named("Floor It"))
        self.assertEqual(before, ([(x.uid, x.tapped) for x in g.board], g.pending["kind"], len(g.log)))


if __name__ == "__main__":
    unittest.main()

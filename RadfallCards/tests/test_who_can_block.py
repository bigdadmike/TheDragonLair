"""Dexter, after 0.4.16: the line under "Send them" counts only the blockers who can block what is sent."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_v0415 import X, bare, body, new


def line(g, *send):
    return next(l for l in X.attack_notes(g, 0, [x.uid for x in send]) if "ready" in l)


class WhoCanBlock(unittest.TestCase):
    def table(self):
        g = bare(new())
        sky, foot = body(g, 0, "Skiff", 4, 3), body(g, 0, "Biker", 3, 3)
        sky.card["keywords"] = ["Aloft"]
        self.assertTrue(g.has(sky, "Aloft"))
        return g, sky, foot

    def test_a_blocker_on_foot_does_not_count_against_aloft(self):
        g, sky, foot = self.table()
        body(g, 1, "Clerk", 0, 4)
        self.assertIn("nobody ready who can block it, so at least 4 gets through", line(g, sky))
        spot = body(g, 1, "Watcher", 1, 9)
        spot.card["keywords"] = ["Spotter"]
        self.assertIn("1 of 2 ready who can block it.", line(g, sky))
        self.assertIn("2 ready to block.", line(g, foot))
        self.assertIn("2 ready to block.", line(g, sky, foot))

    def test_what_gets_through_is_counted_blocker_by_blocker(self):
        g, sky, foot = self.table()
        spot = body(g, 1, "Watcher", 1, 9)
        spot.card["keywords"] = ["Spotter"]
        two = body(g, 0, "Second Skiff", 5, 3)
        two.card["keywords"] = ["Aloft"]
        body(g, 1, "Clerk", 0, 4)
        self.assertIn("at least 4 gets through", line(g, sky, two, foot))       # the Watcher takes the 5, the Clerk the Biker
        self.assertIn("at least 4 gets through", line(g, sky, two))             # the Clerk can reach neither


if __name__ == "__main__":
    unittest.main()


class MayAnswer(WhoCanBlock):
    """0.4.32, by hand: "At least 10 gets through: that finishes The Lens". A Flare took one of them, and 8 got through."""

    def words(self, g, *send):
        return next(l for l in X.attack_notes(g, 0, [x.uid for x in send]) if "gets through" in l)

    def test_a_sure_win_is_only_sure_when_nobody_can_answer(self):
        g, sky, foot = self.table()
        foe = g.p[1]
        foe.life, foe.hand, foe.shards, foe.keys = 5, [], 0, 0
        self.assertEqual(self.words(g, sky, foot), "At least 7 gets through: that finishes %s." % foe.name)
        foe.hand = [next(iter(g.cards))]
        self.assertNotIn("unless", self.words(g, sky, foot))                    # a card, and nothing to pay with
        foe.shards = 1
        self.assertIn("At least 7 gets through, unless they answer with a card: that finishes", self.words(g, sky, foot))

    def test_an_open_stockpile_counts_and_a_shut_one_does_not(self):
        g, sky, foot = self.table()
        foe = g.p[1]
        foe.life, foe.hand, foe.shards, foe.keys = 5, [], 0, 2
        foe.vault = [{"id": next(i for i, c in g.cards.items() if c["vault"]), "used": False}]
        g.stockpile_shut = lambda pid: ""
        self.assertIn("unless they answer", self.words(g, sky, foot))
        g.stockpile_shut = lambda pid: "shut: no Chief in play"
        self.assertNotIn("unless", self.words(g, sky, foot))

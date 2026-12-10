"""NL-104 (NetRunner 12-09): a fight that ends between rounds (the ford reached on 'bank') does not crash on the next look."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ninthlamp import fight as fight_mod, party, world  # noqa: E402

FORD = ["E.E.E.E", ".......", "~~~~~~~", "~~...~~", "~~~~~~~", ".......", "P.P.P.P"]


class AfterTheBank(unittest.TestCase):
    def test_nobody_has_a_turn_once_the_fight_is_over(self):
        w = world.World(chapter='ch07', seed=3, heroes=party.ready_party(7))
        f = fight_mod.FordFight(w.party, FORD, bearer='')
        f.over = 'bank'
        f.turn = len(f.order)                  # where _advance leaves it on 'bank'
        self.assertIsNone(f.current())
        self.assertFalse(f.hero_turn())
        f.end_turn()                           # no IndexError


if __name__ == '__main__':
    unittest.main()

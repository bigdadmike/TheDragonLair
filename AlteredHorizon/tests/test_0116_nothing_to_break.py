"""0.1.16: when nothing in there has to be broken, the board says nothing about breakers (Gandor, 22 December)."""
import unittest

from tests.test_netrun import city
from altered import game, netrun


class NothingToBreak(unittest.TestCase):
    def test_long_odds_only_with_something_to_break(self):
        free = walled = 0
        for seed in range(40):
            for danger in (3, 4, 5):
                st = city(seed, danger=danger)
                o = netrun.offer(st, game.here(st))
                line = netrun.long_odds(st, o)
                if netrun.has_to_break(o, st):
                    walled += 'long odds' in line
                else:
                    free += 1
                    self.assertNotIn('long odds', line)
        self.assertGreater(free, 0)
        self.assertGreater(walled, 0)


if __name__ == '__main__':
    unittest.main()

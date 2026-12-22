"""Dexter, by hand on 0.1.12: the board is door 1 on the first night and on every other. A ticket out of the city had taken its number."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_0111_leave_home import N, game  # noqa: E402
from altered import city, echoes  # noqa: E402


class Doors(unittest.TestCase):
    def test_the_same_four_doors_always(self):
        more = 0
        for seed in range(40):
            for creds in (0, 149, 150, 5):
                st = N.city(seed, danger=1 + seed % 5)
                st['At'] = city.gate_id(st['City'])
                st['Screen'], st['Creds'] = 'district', creds
                o = [c for _, c in game.options(st)]
                self.assertEqual(o[:4], ['board', 'street', 'room', 'move'], (seed, creds))
                more += len(o) > 4 and o[4] != 'no'
        self.assertGreater(more, 20)


if __name__ == '__main__':
    unittest.main()

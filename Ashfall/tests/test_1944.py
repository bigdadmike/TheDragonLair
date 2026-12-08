"""1.9.44: the world map knows a town you reached by the gate board (it showed Tallow Cross as a rumour, and YOU ARE HERE at
Cinder Hollow, after you had walked into it), and draws the road to it."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from ashfall import chargen, game, mapview, rng  # noqa: E402


class GateBoardTown(unittest.TestCase):
    def test_a_town_you_stood_in_is_seen_and_is_here(self):
        rng.init(4)
        st, _ = game.new_game(chargen.quick('pure', 'rover', 'vault', 'Rook'), seed=4, tutor=False, start='hollow:board')
        game.goto(st, 'hollow:square')
        mp = mapview.load()
        self.assertNotEqual(mapview.known(st, mp).get('cross'), 'seen')
        game.goto(st, 'cross:cross-hub')
        kn = mapview.known(st, mp)
        self.assertEqual(kn.get('cross'), 'seen')
        self.assertEqual(mapview.here(st, mp, kn)['Id'], 'cross')
        game.goto(st, 'hollow:square')
        self.assertEqual(mapview.here(st, mp, mapview.known(st, mp))['Id'], 'hollow')


if __name__ == '__main__':
    unittest.main()

"""1.9.43 (BACKLOG-Ashfall #12): a site's rooms say what stands in them, for the first-person view."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from ashfall import battle, chargen, game, gm, rng  # noqa: E402


class SiteRooms(unittest.TestCase):
    def test_every_room_names_its_kind(self):
        kinds = set()
        for seed in range(1, 60):
            rng.init(seed)
            st, _ = game.new_game(chargen.quick('pure', 'warden', 'vault', 'Rook'), seed=seed, tutor=False, start='hollow:board')
            gm.site(st, 'e-s', 'hollow:square', 'hollow', 'ruins')
            for rid, s in gm.scenes(st).items():
                if rid.startswith('e-sr') and rid[4:].isdigit():
                    self.assertIn(s.get('Room'), ('bare', 'shelves', 'hazard', 'lair', 'door', 'body', 'case', 'heart'), rid)
                    kinds.add(s['Room'])
        self.assertGreaterEqual(len(kinds), 7)

    def test_get_out_is_the_way_back(self):
        self.assertIn('back', battle.corridor([('Get out of here.', 'go x')]))


if __name__ == '__main__':
    unittest.main()

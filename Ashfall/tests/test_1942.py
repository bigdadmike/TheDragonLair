"""1.9.42 (BACKLOG-Ashfall #8): a site room you have finished reads as finished."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from ashfall import chargen, game, gm, rng  # noqa: E402


class DoneRooms(unittest.TestCase):
    def test_every_room_has_its_after_text_and_shows_it_once_done(self):
        seen = 0
        for seed in range(1, 25):
            rng.init(seed)
            st, _ = game.new_game(chargen.quick('pure', 'warden', 'vault', 'Rook'), seed=seed, tutor=False, start='hollow:board')
            gm.site(st, 'e-s', 'hollow:square', 'hollow', 'ruins')
            for rid, s in gm.scenes(st).items():
                if not (rid.startswith('e-sr') and rid[4:].isdigit()):
                    continue
                self.assertIn('Done', s, rid)
                first = '\n'.join(game.goto(st, gm.GM + ':' + rid))
                self.assertNotIn(s['Done']['Text'][1], first)
                st['Flags'].append(s['Done']['Flag'])
                again = '\n'.join(game.goto(st, gm.GM + ':' + rid))
                self.assertIn(s['Done']['Text'][1], again)
                self.assertNotIn('waits inside', again)
                seen += 1
        self.assertGreater(seen, 50)


if __name__ == '__main__':
    unittest.main()

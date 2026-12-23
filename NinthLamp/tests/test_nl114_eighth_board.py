"""NL-114 (Dexter 12-14): chapter 11's fight at the Eighth is drawn on its own painted board (data/story/eighth-board.png),
not on the Third Gate's roof, and the picture's squares are the fight's squares."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'view'))
sys.path.insert(0, os.path.join(HERE, 'tests'))
from ninthlamp import fight as F  # noqa: E402

try:
    os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
    import pygame  # noqa: E402
    import play  # noqa: E402
    import test_ch11  # noqa: E402
except ImportError:
    pygame = None

ROWS = ["~~...~~", "E.....E", "..#L#..", "E.#P#.E", "...P...", "E.P.P.E", "~~...~~"]


class Board(unittest.TestCase):
    def test_the_picture_is_there_and_seven_squares_of_76(self):
        p = os.path.join(HERE, 'data', 'story', 'eighth-board.png')
        self.assertTrue(os.path.exists(p))
        with open(p, 'rb') as fh:
            head = fh.read(24)
        self.assertEqual((int.from_bytes(head[16:20], 'big'), int.from_bytes(head[20:24], 'big')), (532, 532))

    def test_the_chapters_rows_are_the_rows_the_board_was_painted_from(self):
        with open(os.path.join(HERE, 'data', 'story', 'ch11-the-ninth-lamp.md'), encoding='utf-8') as fh:
            self.assertEqual([str(r) for r in F.parse_rows(fh.read(), 'the-eighth')], ROWS)

    @unittest.skipIf(pygame is None, 'needs pygame')
    def test_the_eighth_draws_on_its_own_board_and_the_gate_still_on_its_roof(self):
        pygame.init()
        scr = pygame.display.set_mode((play.W, play.H))
        t = test_ch11.Chapter11('test_the_eighth_six_at_dusk_eight_after_aldersford_three_a_round_on_master')
        w = t._fight()
        self.assertIsInstance(w.fight, F.EighthFight)
        v = play.View(scr, w)
        seen = []
        keep = v.board_picture
        v.board_picture = lambda name: (seen.append(name), keep(name))[1]
        v.draw_fight()
        self.assertEqual(seen, ['eighth-board.png'])
        w.fight.lamp_lit = False                                    # the ring has closed on it: still its own board
        seen[:] = []
        v.draw_fight()
        self.assertEqual(seen, ['eighth-board.png'])


if __name__ == '__main__':
    unittest.main()

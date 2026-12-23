"""NL-125 (Dexter 12-14): chapter 1's ring on the green, the game's first fight, is drawn on its own painted board
(data/story/aldersford-green-board.png), a full 7x7 board (not an inset like the cellar), from the chapter's own rows."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'view'))
from ninthlamp import fight as F, world  # noqa: E402

try:
    os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
    import pygame  # noqa: E402
    import play  # noqa: E402
except ImportError:
    pygame = None


class GreenBoard(unittest.TestCase):
    def test_the_picture_is_532_square(self):
        with open(os.path.join(HERE, 'data', 'story', 'aldersford-green-board.png'), 'rb') as fh:
            h = fh.read(24)
        self.assertEqual((int.from_bytes(h[16:20], 'big'), int.from_bytes(h[20:24], 'big')), (532, 532))

    @unittest.skipIf(pygame is None, 'needs pygame')
    def test_the_green_draws_on_its_board_with_the_lamp_on_its_own_square(self):
        rows = F.parse_rows(world._load('ch01-the-ninth-lamp.md'), 'aldersford-green')
        self.assertEqual([str(r) for r in rows], play.GREEN_ROWS)
        pygame.init()
        w = world.World(chapter='ch01', seed=5)
        w.fight = F.Fight(w.party, rows, bearer=w.party[-1]['Name'], foes=['the shepherd', 'the woman in the wedding dress', 'the schoolmaster with the slate'])
        v = play.View(pygame.display.set_mode((play.W, play.H)), w)
        seen = []
        keep = v.board_picture
        v.board_picture = lambda name: (seen.append(name), keep(name))[1]
        v.draw_fight()
        self.assertEqual(seen, ['aldersford-green-board.png'])
        ox, oy, cs = v.fight_geom
        self.assertEqual(ox, (play.W - cs * 7) // 2)                # not inset: square (0, 0) is the board's corner


if __name__ == '__main__':
    unittest.main()

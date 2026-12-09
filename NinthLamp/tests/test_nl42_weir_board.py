"""NL-42 (Dexter 12-08): chapter 2's drowned weir fights on its painted board (data/story/weir-board.png, 7 x 7 of 76),
drawn from K12 s3's walk mask row for row; the cellar keeps its own board."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'view'))
from ninthlamp import world, fight as fight_mod  # noqa: E402

try:
    os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
    import pygame  # noqa: E402
    import play  # noqa: E402
except ImportError:
    pygame = None


@unittest.skipIf(pygame is None, 'needs pygame')
class WeirBoard(unittest.TestCase):
    def setUp(self):
        pygame.init()
        self.scr = pygame.display.set_mode((play.W, play.H))

    def test_the_mask_is_k12s_rows(self):
        rows = fight_mod.parse_rows(world._load('ch02-the-ninth-lamp.md'), 'drowned-weir')
        self.assertEqual(rows, play.WEIR_ROWS)

    def test_the_weir_draws_on_its_picture_full_size(self):
        w = world.World(seed=3)
        w.fight = fight_mod.Fight(w.party, list(play.WEIR_ROWS), bearer=w.party[-1]['Name'])
        w.scene = {'Stage': 'fight', 'Id': 's09'}
        v = play.View(self.scr, w)
        v.draw_fight()
        pic = v.board_picture('weir-board.png')
        self.assertIsNotNone(pic)
        self.assertEqual(pic.get_size(), (532, 532))
        ox, oy, cs = v.fight_geom
        self.assertEqual(cs, 76)
        self.assertEqual(((play.W - cs * 7) // 2, 30), (ox, oy))    # the whole 7 x 7 is the board: no inset as the cellar has

    def test_the_cellar_keeps_its_board(self):
        w = world.World(seed=3)
        w.fight = fight_mod.Fight(w.party, ['PP...', 'PP...', '.....', '.....', '...E.'], bearer=w.party[-1]['Name'], foes=['the man in the cellar'])
        w.scene = {'Stage': 'fight', 'Id': 's1'}
        v = play.View(self.scr, w)
        v.draw_fight()
        ox, oy, cs = v.fight_geom
        self.assertEqual(((play.W - cs * 7) // 2 + cs, 30 + cs), (ox, oy))


if __name__ == '__main__':
    unittest.main()

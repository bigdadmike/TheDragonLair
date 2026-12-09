"""NL-75 (Dexter 12-09): chapter 4's undercroft fights on its painted board (K14 s3): undercroft-board.png for the guardian,
undercroft-board-nest.png for the rats (undercroft-bare). Seven wide, six deep, 532 x 456, no inset; the title says THE UNDERCROFT."""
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
class UndercroftBoard(unittest.TestCase):
    def setUp(self):
        pygame.init()
        self.scr = pygame.display.set_mode((play.W, play.H))
        self.w = world.World(chapter='ch04', seed=11)
        self.rows = fight_mod.parse_rows(world._load('ch04-the-ninth-lamp.md'), 'undercroft-guardian')
        self.w.scene = {'Stage': 'fight', 'Id': 'ch04:s06'}

    def seen(self, rows, foes, **kw):
        self.w.fight = fight_mod.Fight(self.w.party, rows, bearer=self.w.party[-1]['Name'], fourth=False, foes=foes, lit_squares='P', **kw)
        v = play.View(self.scr, self.w)
        got = []
        real = v.board_picture
        v.board_picture = lambda name: got.append(name) or real(name)
        v.draw_fight()
        return got, v, real

    def test_the_guardian(self):
        self.assertEqual(len(self.rows), 6)
        got, v, real = self.seen(self.rows, ["the king's servant"], stats=fight_mod.GUARDIAN, words=True)
        self.assertEqual(got, ['undercroft-board.png'])
        self.assertEqual(real('undercroft-board.png').get_size(), (532, 456))
        ox, oy, cs = v.fight_geom
        self.assertEqual(((play.W - cs * 7) // 2, 30), (ox, oy))         # no inset: the picture is the whole room

    def test_the_rats_have_their_nest(self):
        rows = [r.replace('E', '.') for r in self.rows]
        rows[1] = '#E.E.E#'                                             # as world.py builds the rats' fight
        got, v, real = self.seen(rows, ['a giant rat', 'a second rat', 'a third rat'], stats=fight_mod.RAT)
        self.assertEqual(got, ['undercroft-board-nest.png'])
        self.assertEqual(real('undercroft-board-nest.png').get_size(), (532, 456))


if __name__ == '__main__':
    unittest.main()

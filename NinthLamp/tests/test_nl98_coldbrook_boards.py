"""NL-98 (Dexter 12-09): chapter 8's two fights (K18) draw on their painted boards: the ford at Coldbrook (the stream, the ford's three
stones) and the undercroft at Coldbrook (the stone table and the Seal, the alcoves, the stair). Full 7 x 7, no inset. The rows are the
scribe's (ch08) until NL-96 brings the chapter into the frame."""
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

FORD = ["E.E.E.E", ".......", "~~~~~~~", "~~...~~", "~~~~~~~", ".......", "P.P.P.P"]
CRYPT = ["###.###", "#E...E#", "#..T..#", "#E.G.E#", "#.....#", "#E.P.E#", "##P.P##"]


@unittest.skipIf(pygame is None, 'needs pygame')
class ColdbrookBoards(unittest.TestCase):
    def seen(self, rows):
        pygame.init()
        scr = pygame.display.set_mode((play.W, play.H))
        w = world.World(chapter='ch05', seed=11)
        w.fight = fight_mod.Fight(w.party, rows, bearer='', fourth=False, foes=['a soldier of the Host', 'a second soldier'])
        w.scene = {'Stage': 'fight', 'Id': 'ch08:s04'}
        v = play.View(scr, w)
        got = []
        real = v.board_picture
        v.board_picture = lambda name: got.append(name) or real(name)
        v.draw_fight()
        ox, oy, cs = v.fight_geom
        self.assertEqual(((play.W - cs * 7) // 2, 30), (ox, oy))
        return got, real

    def test_the_ford(self):
        got, real = self.seen(FORD)
        self.assertEqual(got, ['coldbrook-ford.png'])
        self.assertEqual(real('coldbrook-ford.png').get_size(), (532, 532))

    def test_the_undercroft(self):
        got, real = self.seen(CRYPT)
        self.assertEqual(got, ['coldbrook-undercroft.png'])


if __name__ == '__main__':
    unittest.main()

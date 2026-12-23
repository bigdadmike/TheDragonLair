"""NL-94 (Dexter 12-09): chapter 7's House of Arrears (K17) fights on its painted room: whitewashed walls, the shelves, the black
door X in the far wall, the hand-lamp set down (an ordinary lamp, painted: the frame draws no great lamp over it). Full 7 x 7, no inset.
The rows are the scribe's (ch07 FIGHT house-of-arrears) until NL-92 brings the chapter into the frame."""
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

ARREARS = ["#.#X#.#", "#.....#", "#=.E.=#", "#..E..#", "#=...=#", "#.L.P.#", "#P...P#"]


@unittest.skipIf(pygame is None, 'needs pygame')
class ArrearsBoard(unittest.TestCase):
    def test_the_room(self):
        pygame.init()
        scr = pygame.display.set_mode((play.W, play.H))
        w = world.World(chapter='ch05', seed=11)
        w.fight = fight_mod.Fight(w.party, ARREARS, bearer='', fourth=False, foes=['the first of the owed', 'the second of the owed'])
        w.scene = {'Stage': 'fight', 'Id': 'ch07:s08'}
        v = play.View(scr, w)
        seen = []
        real = v.board_picture
        v.board_picture = lambda name: seen.append(name) or real(name)
        v.draw_fight()
        self.assertEqual(seen, ['arrears-board.png'])
        self.assertEqual(real('arrears-board.png').get_size(), (532, 532))
        ox, oy, cs = v.fight_geom
        self.assertEqual(((play.W - cs * 7) // 2, 30), (ox, oy))


if __name__ == '__main__':
    unittest.main()

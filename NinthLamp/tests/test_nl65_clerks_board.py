"""NL-65 (Dexter 12-09): chapter 3's clerk's road fights on its painted board, the half-wrapped lamp flapping
(clerks-board.png); once the cloth is torn away, clerks-board-torn.png. Full 7 x 7, no inset."""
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
class ClerksBoard(unittest.TestCase):
    def setUp(self):
        pygame.init()
        self.scr = pygame.display.set_mode((play.W, play.H))
        self.w = world.World(chapter='ch03', seed=11)
        rows = fight_mod.parse_rows(world._load('ch03-the-ninth-lamp.md'), 'clerks-road')
        self.w.fight = fight_mod.Fight(self.w.party, rows, bearer=self.w.party[-1]['Name'], fourth=False, flicker=True,
                                       foes=['the first dun', 'the second dun', 'the third dun', 'the fourth dun'])
        self.w.scene = {'Stage': 'fight', 'Id': 'ch03:s10'}

    def test_the_wrapped_lamp_then_the_torn_cloth(self):
        v = play.View(self.scr, self.w)
        seen = []
        real = v.board_picture
        v.board_picture = lambda name: seen.append(name) or real(name)
        v.draw_fight()
        self.w.fight.steady = True
        v.draw_fight()
        self.assertEqual(seen, ['clerks-board.png', 'clerks-board-torn.png'])
        self.assertEqual(real('clerks-board.png').get_size(), (532, 532))
        ox, oy, cs = v.fight_geom
        self.assertEqual(((play.W - cs * 7) // 2, 30), (ox, oy))


if __name__ == '__main__':
    unittest.main()

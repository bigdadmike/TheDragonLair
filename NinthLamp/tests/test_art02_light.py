"""ART-02 (Dexter 12-09): the fight frame lays the light once. A board's painted lights come from '<board>-lights.json' beside it;
the great lamp, when lit, lights the floor round it; a cold light darkens. Which squares are lit (the rules) is never changed."""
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


def bright(scr, x, y):
    c = scr.get_at((x, y))
    return c[0] + c[1] + c[2]


@unittest.skipIf(pygame is None, 'needs pygame')
class FrameLight(unittest.TestCase):
    def setUp(self):
        pygame.init()
        self.scr = pygame.display.set_mode((play.W, play.H))

    def arrears(self, lights):
        w = world.World(chapter='ch05', seed=11)
        w.fight = fight_mod.Fight(w.party, ARREARS, bearer='', fourth=False, foes=['the first of the owed'])
        w.scene = {'Stage': 'fight', 'Id': 'ch07:s08'}
        v = play.View(self.scr, w)
        if not lights:
            v.board_lights = lambda name: []
        self.scr.fill((0, 0, 0))
        v.draw_fight()
        return v

    def test_the_arrears_lamp_and_the_cold_door(self):
        v = play.View(self.scr, world.World(chapter='ch05', seed=11))
        ls = v.board_lights('arrears-board.png')
        self.assertEqual([(L['X'], L['Y'], bool(L.get('Cold'))) for L in ls], [(2, 5, False), (3, 0, True)])
        lit = self.arrears(True)
        ox, oy, cs = lit.fight_geom
        lamp_near = (ox + 1 * cs + cs // 2, oy + 5 * cs + cs // 2)        # the square west of the hand-lamp
        door_front = (ox + 3 * cs + cs // 2, oy + 1 * cs + 10)            # just under the black door
        a, b = bright(self.scr, *lamp_near), bright(self.scr, *door_front)
        self.arrears(False)
        self.assertGreater(a, bright(self.scr, *lamp_near) + 30)
        self.assertLess(b, bright(self.scr, *door_front))

    def test_no_lights_file_no_lights(self):
        v = play.View(self.scr, world.World(chapter='ch05', seed=11))
        self.assertEqual(v.board_lights('no-such-board.png'), [])


if __name__ == '__main__':
    unittest.main()

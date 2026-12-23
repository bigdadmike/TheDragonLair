"""ART-09 (Dexter 12-09): walls throw shadows. A lit lamp beside a wall lights the square on its side more than the
square straight behind the stone; walls are lit as whole faces; with no walls the light is the ART-02 light unchanged."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'view'))

try:
    os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
    import pygame  # noqa: E402
    import light2d  # noqa: E402
except ImportError:
    pygame = None


@unittest.skipIf(pygame is None, 'needs pygame')
class Shadows(unittest.TestCase):
    def setUp(self):
        pygame.init()

    def test_behind_the_wall_is_dark(self):
        cs, R = 20, 3.0
        m = light2d.shadow_mask({(3, 3)}, 2.5, 3.5, R, cs)     # the light one square west of a wall
        at = lambda x, y: m.get_at((int((x - 2.5 + R) * cs), int((y - 3.5 + R) * cs)))[0]
        self.assertLess(at(4.5, 3.5), 80)                    # straight behind the stone
        self.assertGreater(at(1.5, 3.5), 240)                # open ground the other side
        self.assertGreater(at(3.1, 3.5), 240)                # the wall's own lit face

    def test_open_ground_no_mask(self):
        c = light2d.ShadowCache()
        self.assertIsNone(c.mask({(20, 20)}, 2.5, 2.5, 2.0, 20))
        g = pygame.Surface((80, 80))
        self.assertIs(c.shade(g, set(), 2.5, 2.5, 2.0, 20), g)

    def test_rim_lifts_the_lamp_side_only(self):
        s = pygame.Surface((8, 8), pygame.SRCALPHA)
        s.fill((0, 0, 0, 0))
        s.fill((40, 40, 40, 255), (2, 2, 4, 4))
        r = light2d.rim(s, (1, 0), (200, 150, 60), 1.0)       # the light is east
        self.assertGreater(r.get_at((5, 3))[0], 40)          # the east edge is lifted
        self.assertEqual(r.get_at((2, 3))[0], 40)            # the west edge is not
        self.assertEqual(r.get_at((0, 0))[3], 0)             # nothing drawn outside the figure

    def test_solid_of(self):
        self.assertEqual(light2d.solid_of(['#.', '.#']), {(0, 0), (1, 1)})


if __name__ == '__main__':
    unittest.main()

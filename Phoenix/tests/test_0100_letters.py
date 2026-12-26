"""0.10.0 (Oracle 12-23 06:21, done-list 29): the game draws with letters of its own, which measure the same in pygame and in pygame-ce."""
import os, re, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..'), os.path.join(HERE, '..', 'view')]
import pygame  # noqa: E402

import typeface  # noqa: E402


class Letters(unittest.TestCase):
    def test_no_window_uses_the_built_in_ones(self):
        for d in ('view', 'web'):
            for f in sorted(os.listdir(os.path.join(HERE, '..', d))):
                if f.endswith('.py') and f != 'typeface.py':
                    with open(os.path.join(HERE, '..', d, f), encoding='utf-8') as h:
                        self.assertIsNone(re.search(r'Font\(None|SysFont|get_default_font', h.read()), f)

    def test_the_license_is_beside_them(self):
        with open(os.path.join(os.path.dirname(typeface.PATH), 'LiberationSans-LICENSE.txt'), encoding='utf-8') as h:
            self.assertIn('SIL OPEN FONT LICENSE', h.read())

    def test_a_line_measures_what_it_measured_here(self):
        """Taken with pygame 2.6.1 and with pygame-ce 2.5.8."""
        pygame.font.init()
        t = 'The warden of the ninth lamp puts one hand on the rail and looks down into the dark.'
        self.assertEqual([typeface.font(s).size(t)[0] for s in (26, 21, 19, 30)], [678, 587, 531, 815])
        self.assertEqual([(f.get_height(), f.get_linesize()) for f in map(typeface.font, (26, 21, 19, 30))], [(17, 19), (14, 16), (13, 15), (20, 22)])


if __name__ == '__main__':
    unittest.main()

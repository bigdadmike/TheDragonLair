"""0.4.16 (Duet): eight classes walk into the same room, and each of them sees something else. Words only."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..'), HERE]
from clearance import sheet, world  # noqa: E402
from test_0412_in_a_fight_too import team  # noqa: E402


class Eyes(unittest.TestCase):
    def test_every_scene_and_every_class(self):
        E, names = world.data('eyes')['Scenes'], [c['Name'] for c in sheet.book()['Classes']]
        want = {'%d %s' % (i + 1, s) for i, m in enumerate(world.MISSIONS) for s in world.data(m)['Scenes']} - {'4 s3f'}
        self.assertEqual(set(E), want)
        lines = [x for v in E.values() for x in v.values()]
        self.assertEqual(len(lines), len(set(lines)))
        for v in E.values():
            self.assertEqual(sorted(v), sorted(names))
        for x in lines:
            self.assertTrue(len(x) <= 160 and x[-1] in '.!?"', x)
            self.assertNotRegex(x, '\u2014|\u2013')

    def test_you_see_yours_and_it_costs_no_die(self):
        for c in ('Hygienist', 'Archivist'):
            w = team(c, 0, seed=5)
            out = w.goto('s1')
            self.assertEqual(sum(x.startswith('What %s %s sees: ' % ('an' if c[0] == 'A' else 'a', c)) for x in out), 1)


if __name__ == '__main__':
    unittest.main()

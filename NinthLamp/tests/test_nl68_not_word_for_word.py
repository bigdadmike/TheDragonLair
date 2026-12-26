"""0.18.4: nights, and who comes in a long fight, are not the same sentence every time; one comes, two come."""
import os
import re
import sys
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, ROOT)
from ninthlamp import fight, world


class NotWordForWord(unittest.TestCase):
    def test_nights(self):
        self.assertEqual(len(set(world.World.NIGHTS)), len(world.World.NIGHTS))
        got = set()
        for n in range(1, 8):
            w = world.World(chapter='ch%02d' % n, seed=2)
            out = w._effects(['CAMP'])
            got |= {x for x in out for y in world.World.NIGHTS if x.startswith(y)}
        self.assertGreaterEqual(len(got), 6)

    def test_one_comes_two_come(self):
        lines = (('One more comes.', '{who} more come.'), ('One.', '{who}.'))
        self.assertEqual([fight.said(t, lines, w, n) for t, w, n in ((0, 'One', 1), (2, 'Three', 3), (3, 'Two', 2))], ['One more comes.', 'Three more come.', 'Two.'])

    def test_every_pair_in_the_source(self):
        s = open(os.path.join(ROOT, 'ninthlamp', 'fight.py'), encoding='utf-8').read()
        pairs = re.findall(r"\('(One [^']*)', '(\{who\} [^']*)'\)", s)
        self.assertGreaterEqual(len(pairs), 9)
        for one, more in pairs:
            self.assertNotIn('they', one.lower())
            self.assertNotRegex(one, r'\bcome\b(?! home)')


if __name__ == '__main__':
    unittest.main()

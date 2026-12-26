"""0.18.3: twenty things that a company did were put down as a flag, and nobody ever spoke of them again. Each has a line now, later on the road."""
import re
import unittest

from ninthlamp import script, world
from ninthlamp.world import _load

COMES_BACK = {
    'ch03': {8: ('watched-iverson', 'spoke-in-court')}, 'ch04': {8: ('warned-of-company',)}, 'ch05': {5: ('viggo-thanks',)}, 'ch07': {11: ('kelpmouth-afraid',)},
    'ch08': {2: ('named-her-first',), 3: ('unwrapped-the-road-lamp',)}, 'ch09': {8: ('burned-her-letter',)},
    'ch11': {4: ('the-flour-wall',), 5: ('oswin-rang',), 8: ('word-to-oswin',), 12: ('shadow-left',)},
    'ch12': {1: ('named-aldwin', 'knows-not-yet', 'door-guards-stood-down'), 2: ('looked-through',), 3: ('left-the-shelf', 'learned-where-it-goes'), 7: ('the-flour-wall',), 9: ('ysmay-stood-aside',)},
    'ch13': {4: ('wife-left', 'name-left')}}


def road():
    return ['ch%02d' % i for i in range(1, 14)] + ['in%02d' % i for i in range(1, 9)]


class ComesBack(unittest.TestCase):
    def test_each_is_set_before_it_is_spoken_of(self):
        when = {}
        for ch in road():
            t = re.sub(r'\((?:With|Without) FLAG [a-z0-9-]+\)', '', _load('%s-the-ninth-lamp.md' % ch))
            for f in re.findall(r'FLAG ([a-z0-9-]+)', t):
                when.setdefault(f, ch)
        for ch, scenes in COMES_BACK.items():
            for n, flags in scenes.items():
                for f in flags:
                    self.assertIn(f, when)
                    self.assertTrue(when[f][:2] == 'in' or when[f] <= ch, (f, when[f], ch))

    def test_it_is_said_to_those_who_did_it_and_to_nobody_else(self):
        for ch, scenes in COMES_BACK.items():
            parsed = script.parse(_load('%s-the-ninth-lamp.md' % ch), ch)
            for n, flags in scenes.items():
                sc = parsed['%s:s%02d' % (ch, n)]
                for f in flags:
                    mine = [p for p in sc['Text'] if p.startswith('(With FLAG %s)' % f)]
                    self.assertEqual(len(mine), 1, (ch, n, f))
                    self.assertGreater(len(mine[0]), 60)


if __name__ == '__main__':
    unittest.main()

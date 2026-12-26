"""0.10.4 (Gandor, 12-23 11:34): The Rivals Collide stops once and asks, like the street. And what else was found by hand."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, 'tests'), os.path.join(ROOT, 'view')]
from phoenix import act3, city, nights      # noqa: E402
import test_090_act3 as T                   # noqa: E402
import test_093_act3_by_hand as H           # noqa: E402


class Rivals(unittest.TestCase):
    def home(self, line, seed):
        return H.HomeAgain('test_zen_counts_them_once').home(line, seed=seed)

    def test_they_stop_once_and_ask(self):
        asked, ways = 0, set()
        for line in ('RES', 'ZION', 'GUARD', 'SYN', None):
            for seed in range(6):
                c = self.home(line, seed)
                out = city.act(c, next(x for x in T.cmds(c) if x.startswith('act3 A3-6')))
                if not c.get('great'):                                   # over in two rounds
                    self.assertEqual(c['act3']['done'], act3.SQUAD)
                    continue
                asked += 1
                self.assertEqual(c['act3']['done'], act3.SAILED)
                self.assertTrue(any(x in out for x in act3.S('A3-6', 'breath').values()), out)
                self.assertFalse(any(x.startswith('THE FIGHT') for x in out))
                self.assertFalse(any(x in out for x in act3.S('A3-6', 'sent').values()) and out.count(act3.W('A3-6')['Scene'][0]) != 1)
                c = T.again(c)                                           # kept, and opened, in the middle of it
                o = T.cmds(c)
                self.assertTrue(o and all(x.startswith('act2 stand ') for x in o), o)
                way = o[seed % len(o)]
                ways.add(way)
                out = city.act(c, way)
                self.assertFalse(c.get('great'))
                self.assertEqual(sum(x.startswith('THE FIGHT') for x in out), 1)
                self.assertTrue(any('dealt the most damage' in x for x in out), out)
                self.assertEqual(c['act3']['done'], act3.SQUAD)
                self.assertTrue(c['act3']['ask'])
        self.assertGreater(asked, 15)
        self.assertEqual(len(ways), 3)

    def test_nobody_is_said_to_have_gone_down_twice(self):
        for seed in range(25):
            c = self.home('GUARD', seed)
            out = city.act(c, 'act3 A3-6 go')
            if c.get('great'):
                out = out + city.act(c, 'act2 stand press')
            t = next(x for x in out if x.startswith('THE FIGHT'))
            for h in c['crew']:
                self.assertLessEqual(t.split('.')[1].count(h['name']), 1, t)

    def test_the_window_shows_the_circuit_and_the_faces(self):
        import pygame
        import city as view
        pygame.init()
        for seed in range(8):
            c = self.home('ZION', seed)
            city.act(c, 'act3 A3-6 go')
            if c.get('great'):
                break
        v = view.View.__new__(view.View)
        v.c = c
        self.assertEqual(v.waiting(), ('d_melted-circuit_night', 'THE RIVALS COLLIDE'))


if __name__ == '__main__':
    unittest.main()

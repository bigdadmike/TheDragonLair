"""0.10.3, NetRunner 12-23 10:48: what a city is remembered by is its own copy."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from phoenix import act2, city, paths      # noqa: E402


class PutAway(unittest.TestCase):
    def go(self, old=False):
        c = city.new_city(seed=5)
        c.pop('sq_band', None)
        act2.travel(c, [])
        if old:                                                          # a save kept by 0.10.2
            c['been']['elysium-drift'].pop('sq_band')
        c['sq_band']['nj1'] = 'FULL'
        act2.go_home(c, [])
        return c

    def test_home_does_not_carry_the_other_citys_looks(self):
        for old in (False, True):
            c = self.go(old)
            self.assertEqual(c['sq_band'], {})
            c['sq_band']['q41'] = 'HALF'
            self.assertEqual(c['been']['new-jerusalem']['sq_band'], {'nj1': 'FULL'})

    def test_nothing_put_away_is_shared(self):
        c = self.go()
        there = c['been']['new-jerusalem']
        for k in act2.BEEN:
            if isinstance(c.get(k), (dict, list)):
                self.assertIsNot(c[k], there.get(k), k)

    def test_the_switch_says_what_it_does(self):
        self.assertIn('for each time it has worked', str(vars(paths)))


if __name__ == '__main__':
    unittest.main()

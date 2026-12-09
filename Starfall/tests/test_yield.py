"""Gandor 12-08 14:51: striking your colours takes half the lots (rounded up, fullest hold first) and a tenth of the marks. Doc SF-04."""
import unittest

from starfall import shipfight
from tests.test_loads import yard, go


def fight(cargo, marks=20000):
    st = yard(marks=marks)
    st['Ship']['Cargo'] = dict(cargo)
    st['Sub'] = ''
    e = shipfight.make_foe('raider', 'LL')
    shipfight.start(st, [e], why='test', band='medium')
    return st


class Yield(unittest.TestCase):
    def test_half_rounded_up_fullest_first(self):
        st = fight({'machinery': 4, 'provisions': 1})
        self.assertIn('yield', [c for _, c in shipfight.options(st)])
        self.assertTrue(any('half the cargo' in l for l, c in shipfight.options(st) if c == 'yield'))
        out = go(st, 'yield')
        self.assertEqual(st['Ship']['Cargo'], {'machinery': 1, 'provisions': 1})      # 5 lots: 3 taken, all from the fullest
        self.assertEqual(st['Marks'], 18000)
        self.assertTrue(any('take 3 lots of the 5' in l for l in out), out)
        self.assertTrue(any('still aboard' in l for l in out))

    def test_one_lot_goes(self):
        st = fight({'ore': 1})
        go(st, 'yield')
        self.assertEqual(st['Ship']['Cargo'], {})

    def test_empty_hold(self):
        st = fight({})
        out = go(st, 'yield')
        self.assertTrue(any('find an empty hold' in l for l in out), out)
        self.assertEqual(st['Marks'], 18000)


if __name__ == '__main__':
    unittest.main()

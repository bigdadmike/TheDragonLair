"""RIFT-24 (NetRunner 12-15 push 2): on a FEWER on the way down the crew chooses (Shakespeare's two buttons); the day ends at the engine."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from phoenix import city as C, needs as N  # noqa: E402


class DescentChoice(unittest.TestCase):
    def setUp(self):
        self.c = C.new_city(seed=18)
        self.c['day'] = N.OPENS
        C.act(self.c, 'need KEY-1 B')          # seed 18: the tide line goes FEWER

    def test_the_stair_waits_and_offers_only_the_two(self):
        self.assertTrue(N.start(self.c).get('descent'))
        self.assertEqual([o['cmd'] for o in C.options(self.c)], ['need DESCENT dice', 'need DESCENT strain'])
        self.assertEqual(self.c['day'], N.OPENS)

    def test_strain_then_the_rest_of_the_way(self):
        hd = [h['hd'] for h in self.c['crew']]
        out = C.act(self.c, 'need DESCENT strain')
        self.assertIn('(1 Strain each.)', ' '.join(out))
        self.assertEqual([h['hd'] for h in self.c['crew']], hd)
        self.assertFalse(N.start(self.c).get('descent'))
        self.assertEqual(self.c['day'], N.OPENS + 1)
        self.assertEqual(self.c['at'], 'the-underveil')

    def test_dice_costs_two_hit_dice_each(self):
        hd = [h['hd'] for h in self.c['crew']]
        C.act(self.c, 'need DESCENT dice')
        self.assertFalse(N.start(self.c).get('descent'))
        self.assertEqual(self.c['day'], N.OPENS + 1)

    def test_a_sim_can_keep_the_old_pick(self):
        c = C.new_city(seed=18)
        c['day'], c['auto_descent'] = N.OPENS, True
        C.act(c, 'need KEY-1 B')
        self.assertFalse(N.start(c).get('descent'))
        self.assertEqual(c['day'], N.OPENS + 1)


if __name__ == '__main__':
    unittest.main()

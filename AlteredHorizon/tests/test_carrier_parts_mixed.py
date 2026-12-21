"""Tally 12-19 (NetRunner): when one Carrier behind a power is at +2 and another at -2, both parts show and they cancel."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from altered import echoes


class MixedCarriers(unittest.TestCase):
    def st(self, a, b):
        return {'City': {'Carriers': {'Kestrel': ['corp'], 'Halden': ['corp'], 'Other': ['gang']}},
                'CarrierStanding': {'Kestrel': a, 'Halden': b}}

    def test_friend_and_foe_both_count(self):
        parts = echoes.carrier_parts_for(self.st(2, -2), 'corp', 'talk')
        self.assertEqual(sorted(m for m, _ in parts), [-1, 1])
        self.assertEqual(sum(m for m, _ in parts), 0)

    def test_one_sided_unchanged(self):
        self.assertEqual(echoes.carrier_parts_for(self.st(3, 0), 'corp', 'deal'), [(1, 'a Carrier file in your favour')])
        self.assertEqual(echoes.carrier_parts_for(self.st(0, -2), 'corp', 'bluff'), [(-1, 'a Carrier flag on your file')])
        self.assertEqual(echoes.carrier_parts_for(self.st(1, -1), 'corp', 'talk'), [])

    def test_not_for_other_ways_or_powers(self):
        self.assertEqual(echoes.carrier_parts_for(self.st(2, -2), 'corp', 'fight'), [])
        self.assertEqual(echoes.carrier_parts_for(self.st(2, -2), 'gang', 'talk'), [])


if __name__ == '__main__':
    unittest.main()

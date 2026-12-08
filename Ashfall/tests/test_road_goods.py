"""NetRunner (2026-12-02): Ashfall GM-DESIGN s18.1, goods of the road: a town's kind sets what it MAKES (sold at x0.6) and
WANTS (paid x1.5; a tech town pays x2 for Old World things); five new bulk goods (hides, wire, glass, salt, chemicals)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ashfall import barter, rules  # noqa: E402


def at(shop, deal=0):
    return {'Shop': {'Id': shop, 'Deal': deal}}


class TheGoods(unittest.TestCase):
    def test_five_new_bulk(self):
        for iid, bv in (('Hides', 2), ('Wire', 3), ('Glass', 2), ('Salt', 2), ('Chemicals', 4)):
            self.assertEqual((rules.item(iid)['Kind'], rules.item(iid)['Bv']), ('goods', bv), iid)

    def test_makers_stock_what_they_make(self):
        s = barter.shops()
        self.assertIn('Hides', s['settle-farm']['Stock'])
        self.assertIn('Wire', s['settle-salvage']['Stock'])
        self.assertIn('Glass', s['settle-salvage']['Stock'])
        self.assertIn('Scrubber', s['settle-tech']['Stock'])


class Prices(unittest.TestCase):
    def test_made_here_is_cheap(self):
        self.assertEqual(barter.price_buy(at('settle-tech'), 'Toolkit'), round(10 * 0.6 * 1.25))
        self.assertEqual(barter.price_buy(at('hollow-market'), 'Toolkit'), round(10 * 1.25))

    def test_wanted_here_pays_half_again(self):
        self.assertEqual(barter.price_sell(at('settle-farm'), 'Toolkit'), int(10 * 1.5 * 0.5))
        self.assertEqual(barter.price_sell(at('hollow-market'), 'Toolkit'), int(10 * 0.5))

    def test_a_tech_town_pays_double_for_the_old_world(self):
        self.assertEqual(barter.price_sell(at('settle-tech'), 'Voice box'), int(90 * 2 * 0.5))
        self.assertEqual(barter.price_sell(at('settle-farm'), 'Voice box'), int(90 * 0.5))

    def test_the_deal_still_counts(self):
        self.assertEqual(barter.price_sell(at('settle-farm', 20), 'Toolkit'), int(10 * 1.5 * 0.5 * 1.2))

    def test_the_shop_says_what_the_town_makes_and_wants(self):
        line = barter.kind_line(at('settle-arms'))
        self.assertTrue(line.startswith('An arms town.'), line)
        self.assertIn('hides', line)
        self.assertEqual(barter.kind_line(at('hollow-market')), '')


if __name__ == '__main__':
    unittest.main()

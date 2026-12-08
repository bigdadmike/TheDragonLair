"""shop.py - ported by meaning from the reference's Test-SH.Shop.ps1 (31 checks)."""
import unittest

from helpers import DATA
from splithorizon import content, rng, shop, state

PROGRAMS = [
    {'Id': 'p-free', 'Price': 0, 'MemoryCost': 1},
    {'Id': 'p-mid', 'Price': 300, 'MemoryCost': 2},
    {'Id': 'p-dear', 'Price': 9000, 'MemoryCost': 3},
    {'Id': 'p-cheap', 'Price': 100, 'MemoryCost': 1},
    {'Id': 'p-also', 'Price': 300, 'MemoryCost': 2},
    {'Id': 'p-have', 'Price': 200, 'MemoryCost': 1},
]


class ShopTests(unittest.TestCase):
    def setUp(self):
        rng.init(5)
        self.s = state.new_state('shop', 5)
        self.s['Deck']['Owned'], self.s['Deck']['Loaded'] = ['p-have'], []

    def test_stock_is_priced_not_owned_cheapest_first_then_by_id(self):
        self.assertEqual([p['Id'] for p in shop.stock(self.s, PROGRAMS)], ['p-cheap', 'p-also', 'p-mid', 'p-dear'])

    def test_refusals_cost_nothing(self):
        s = self.s
        self.assertEqual(shop.purchase(s, PROGRAMS, 'p-none'), (False, 'unknown program'))
        self.assertEqual(shop.purchase(s, PROGRAMS, 'p-have'), (False, 'already owned'))
        self.assertEqual(shop.purchase(s, PROGRAMS, 'p-free'), (False, 'not for sale'))
        self.assertEqual(shop.purchase(s, PROGRAMS, 'p-dear'), (False, 'not enough credits'))
        self.assertEqual((s['Credits'], s['Deck']['Owned'], s['Journal']), (400, ['p-have'], []))

    def test_a_purchase_takes_the_price_and_is_in_the_journal(self):
        s = self.s
        self.assertEqual(shop.purchase(s, PROGRAMS, 'p-cheap'), (True, ''))
        self.assertEqual((s['Credits'], s['Deck']['Owned']), (300, ['p-have', 'p-cheap']))
        entry = s['Journal'][-1]
        self.assertEqual((entry['Stat'], entry['Amount'], entry['Kind'], entry['Text'], entry['Balance']), ('credits', -100, 'buy', 'program p-cheap', 300))
        self.assertEqual(shop.purchase(s, PROGRAMS, 'p-cheap'), (False, 'already owned'))
        self.assertEqual(s['Credits'], 300)

    def test_exactly_the_price_is_enough(self):
        s = self.s
        self.assertEqual(shop.purchase(s, PROGRAMS, 'p-cheap'), (True, ''))
        self.assertEqual(shop.purchase(s, PROGRAMS, 'p-mid'), (True, ''))
        self.assertEqual(s['Credits'], 0)

    def test_loadout_memory(self):
        self.assertEqual(shop.loadout_memory(PROGRAMS, ['p-cheap', 'p-mid']), 3)
        self.assertEqual(shop.loadout_memory(PROGRAMS, []), 0)
        with self.assertRaises(shop.ShopError) as caught:
            shop.loadout_memory(PROGRAMS, ['unknown'])
        self.assertEqual(str(caught.exception), 'Unknown program: unknown')

    def test_a_refused_loadout_changes_nothing(self):
        s = self.s
        self.assertEqual(shop.set_loadout(s, PROGRAMS, ['p-cheap']), (False, 'not owned: p-cheap'))
        self.assertEqual(s['Deck']['Loaded'], [])
        s['Deck']['Owned'] = ['p-cheap', 'p-mid', 'p-dear', 'p-ghost']
        s['Deck']['Loaded'] = ['p-mid']
        self.assertEqual(shop.set_loadout(s, PROGRAMS, ['p-ghost']), (False, 'not owned: p-ghost'), 'owned but not a program')
        self.assertEqual(shop.set_loadout(s, PROGRAMS, ['p-cheap', 'p-cheap']), (False, 'duplicate: p-cheap'))
        self.assertEqual(shop.set_loadout(s, PROGRAMS, ['p-mid', 'p-dear']), (False, 'over memory: 5 of 4'))
        self.assertEqual(s['Deck']['Loaded'], ['p-mid'])

    def test_a_loadout_that_fits(self):
        s = self.s
        s['Deck']['Owned'] = ['p-cheap', 'p-mid', 'p-dear']
        self.assertEqual(shop.set_loadout(s, PROGRAMS, ['p-cheap', 'p-dear']), (True, ''), 'exactly the memory is allowed')
        self.assertEqual(s['Deck']['Loaded'], ['p-cheap', 'p-dear'])
        self.assertEqual(shop.set_loadout(s, PROGRAMS, []), (True, ''))
        self.assertEqual(s['Deck']['Loaded'], [])

    def test_with_the_games_own_programs(self):
        game = content.load_content(DATA)
        s = state.new_state('real', 5)
        self.assertEqual(shop.stock(s, game['Programs'])[0]['Id'], 'utl-1')
        self.assertEqual(len(shop.stock(s, game['Programs'])), 17)
        self.assertEqual(shop.purchase(s, game['Programs'], 'utl-1'), (True, ''))
        self.assertEqual(s['Credits'], 50)
        self.assertEqual(shop.set_loadout(s, game['Programs'], ['brk-1', 'scn-1', 'utl-1']), (True, ''))
        self.assertEqual(shop.set_loadout(s, game['Programs'], ['brk-1', 'stl-1', 'scn-1']), (False, 'over memory: 5 of 4'))


if __name__ == '__main__':
    unittest.main()

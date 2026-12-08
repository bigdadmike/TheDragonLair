"""NetRunner N15 (2026-12-01): the DealerPct hook, third of the gear hooks in Gandor's G6 order. The Ledger eye
(cyb-06, installed) takes 5 percent off every dealer's price; the Market Ear (chip-05, socketed) takes 10 off at a
dealer who trusts you 30 or more. They add."""
import json
import os
import unittest

from helpers import ROOT
from splithorizon import chrome, console, gear, moves


def start(carry=(), seed=7, credits=20000):
    game, _ = console.start('michael', seed, role='decker')
    k = 0
    while console.prompt(game) == 'choice' and k < 20:
        console.command(game, '1')
        k += 1
    game['State']['Credits'] = credits
    for item_id in carry:
        gear.have(game['State'])[item_id] = 1
    return game


def say(game, line):
    return [str(l) for l in console.command(game, line)]


def price(game, item_id, dealer):
    it = gear.item(game['Content'], item_id)
    return next(s['Price'] for s in gear.sellers(game['State'], game['Content'], it) if s['Name'] == dealer)


class TheData(unittest.TestCase):
    def test_the_percent_is_dexters_row_and_the_narrowing_is_his_words(self):
        with open(os.path.join(ROOT, 'data', 'gear.json'), encoding='utf-8') as handle:
            table = {i['Id']: i for i in json.load(handle)['Items']}
        with open(os.path.join(ROOT, 'data', 'gear_ruled.json'), encoding='utf-8') as handle:
            ruled = json.load(handle)
        rows = {i: next(r for r in table[i]['Sh2'] if r['Key'] == 'DealerPct') for i in ('cyb-06', 'chip-05')}
        self.assertEqual((rows['cyb-06']['Value'], rows['chip-05']['Value']), (-5, -10))
        self.assertIn('trust is 30 or more', rows['chip-05']['Differs'])
        self.assertIn('everywhere', rows['cyb-06']['Differs'])
        self.assertEqual(ruled['DealerPct'], {'chip-05': {'TrustAtLeast': 30}})
        self.assertIn('DealerPct', ruled['HooksBuilt'])
        self.assertEqual(ruled['Reads']['cyb-06'], 'dealer mark-up -5: percent, everywhere', 'the half that waits is off the line (G6 change 1)')

    def test_both_are_on_shelves_now_and_not_without_the_hook(self):
        game = start()
        c = game['Content']
        for item_id in ('cyb-06', 'chip-05'):
            self.assertTrue(gear.for_you(c, gear.item(c, item_id)), item_id)
        gear.have(game['State'])['cyb-06'] = 1
        self.assertEqual(gear.dealer_pct(game['State'], c, 'washline'), -5)
        gear.book(c)['HooksBuilt'] = ['RunUse', 'FirstTicks']
        self.assertFalse(gear.ready(c, gear.item(c, 'cyb-06')))
        self.assertEqual(gear.dealer_pct(game['State'], c, 'washline'), 0, 'an eye put in before the hook takes nothing off')


class TheEye(unittest.TestCase):
    def test_five_off_everywhere_rounded_down_and_it_is_what_you_pay(self):
        plain, game = start(), start(['cyb-06'])
        self.assertEqual(gear.dealer_pct(plain['State'], plain['Content'], 'washline'), 0)
        for item_id, dealer in (('gad-06', 'Thumbs'), ('con-01', 'Old Teru'), ('con-01', 'Nurse Ledger'), ('wpn-03', 'the Tally'), ('chip-05', 'the Teller')):
            was = price(plain, item_id, dealer)
            self.assertEqual(price(game, item_id, dealer), was * 95 // 100, '%s at %s' % (item_id, dealer))
        self.assertEqual((price(plain, 'gad-06', 'Thumbs'), price(game, 'gad-06', 'Thumbs')), (35, 33))
        before = int(game['State']['Credits'])
        self.assertEqual(say(game, 'dealer thumbs buy gad-06')[0], 'Thumbs: Paper notebook, 33 cr.')
        self.assertEqual(int(game['State']['Credits']), before - 33)
        shelf = say(game, 'dealer teru')
        self.assertIn('Your gear takes 5% off every price here.', shelf)
        self.assertTrue(any(l.startswith('  con-01 ') and ' 133 cr ' in l for l in shelf), shelf)
        self.assertNotIn('Your gear takes 5% off every price here.', say(plain, 'dealer teru'))

    def test_the_window_list_and_what_you_can_afford_follow_the_price(self):
        game = start(['cyb-06'], credits=33)
        buys = [m for m in moves.moves(game, 'dealers')['Moves'] if m['Command'].startswith('dealer ')]
        self.assertIn('Thumbs: Paper notebook, 33 cr', [m['Label'].split('. ')[0] for m in buys])
        plain = [m['Label'] for m in moves.moves(start(credits=33), 'dealers')['Moves'] if m['Command'].startswith('dealer ')]
        self.assertFalse([l for l in plain if 'Paper notebook' in l], 'at 35 it is not offered to someone with 33')

    def test_a_price_is_never_nothing(self):
        game = start(['cyb-06'])
        c = game['Content']
        it = dict(gear.item(c, 'gad-06'), SoldBy=[dict(gear.item(c, 'gad-06')['SoldBy'][0], Price=1)])
        self.assertEqual(gear.sellers(game['State'], c, it)[0]['Price'], 1)
        self.assertEqual((gear.sellers(game['State'], c, it)[0]['List'], gear.sellers(game['State'], c, it)[0]['Pct']), (1, -5))


class TheEar(unittest.TestCase):
    def test_ten_off_only_where_you_are_trusted_thirty_and_only_socketed(self):
        game = start()
        state, c = game['State'], game['Content']
        ch = chrome.ensure(state, c)
        ch['Chips'] = list(ch['Chips']) + [{'Id': 'chip-05', 'Charges': 6, 'Socket': -1}]
        state['Standing']['washline'] = 30
        self.assertEqual(gear.dealer_pct(state, c, 'washline'), 0, 'in the drawer it does nothing')
        ch['Processor'] = 'np-2'                            # the first processor with a yellow socket
        self.assertIn('socketed', say(game, 'chrome socket chip-05')[0])
        self.assertEqual(gear.dealer_pct(state, c, 'washline'), -10)
        self.assertEqual(gear.dealer_pct(state, c, 'commons'), 0, 'standing 0 with commons: Old Teru does not know you')
        state['Standing']['washline'] = 29
        self.assertEqual(gear.dealer_pct(state, c, 'washline'), 0)
        state['Standing']['washline'] = 30
        self.assertEqual(price(game, 'gad-06', 'Thumbs'), 35 * 90 // 100)
        self.assertEqual(price(game, 'con-01', 'Old Teru'), 140)
        gear.have(state)['cyb-06'] = 1
        self.assertEqual(gear.dealer_pct(state, c, 'washline'), -15, 'the eye and the ear add')
        self.assertEqual(gear.dealer_pct(state, c, 'commons'), -5)
        self.assertEqual(price(game, 'gad-06', 'Thumbs'), 35 * 85 // 100)
        self.assertIn('Your gear takes 15% off every price here.', say(game, 'dealer thumbs'))


if __name__ == '__main__':
    unittest.main()

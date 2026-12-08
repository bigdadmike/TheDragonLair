"""NetRunner N16 (2026-12-01): the DealerTrust hook, fourth of the gear hooks in Gandor's G6 order. The Lantern pole
(gad-07, carried) counts for +2 with every Lantern Market dealer; the Deep Racks token (con-10, used on the board)
counts for +10 with Spare, for good, once."""
import json
import os
import unittest

from helpers import ROOT
from splithorizon import chrome, console, gear


def start(carry=(), seed=7, credits=20000):
    game, _ = console.start('michael', seed, role='decker')
    k = 0
    while console.prompt(game) == 'choice' and k < 20:
        console.command(game, '1')
        k += 1
    game['State']['Credits'] = credits
    for item_id in carry:
        gear.have(game['State'])[item_id] = gear.count(game['State'], item_id) + 1
    return game


def say(game, line):
    return [str(l) for l in console.command(game, line)]


def row(game, item_id, dealer):
    it = gear.item(game['Content'], item_id)
    return next(s for s in gear.sellers(game['State'], game['Content'], it) if s['Name'] == dealer)


class TheData(unittest.TestCase):
    def test_the_amount_is_dexters_row_and_the_place_is_his_words(self):
        with open(os.path.join(ROOT, 'data', 'gear.json'), encoding='utf-8') as handle:
            table = json.load(handle)
        items = {i['Id']: i for i in table['Items']}
        with open(os.path.join(ROOT, 'data', 'gear_ruled.json'), encoding='utf-8') as handle:
            ruled = json.load(handle)
        rows = {i: next(r for r in items[i]['Sh2'] if r['Key'] == 'DealerTrust') for i in ('gad-07', 'con-10')}
        self.assertEqual((rows['gad-07']['Value'], rows['con-10']['Value']), (2, 10))
        self.assertIn('every Lantern Market dealer, while carried', rows['gad-07']['Differs'])
        self.assertIn('with Spare, once', rows['con-10']['Differs'])
        self.assertEqual(ruled['DealerTrust'], {'gad-07': {'District': 'Lantern Market'}, 'con-10': {'Dealer': 'dl-spare', 'Once': True}})
        dealers = {d['Id']: d for d in table['Dealers']}
        self.assertEqual(dealers['dl-spare']['Name'], 'Spare')
        self.assertEqual([d['Id'] for d in table['Dealers'] if d['District'] == 'Lantern Market'], ['dl-teru'], 'today the pole has one dealer to work on')
        self.assertIn('DealerTrust', ruled['HooksBuilt'])

    def test_both_are_on_a_shelf_now_and_not_without_the_hook(self):
        game = start(['gad-07'])
        c = game['Content']
        for item_id in ('gad-07', 'con-10'):
            self.assertTrue(gear.for_you(c, gear.item(c, item_id)), item_id)
        self.assertEqual(gear.trust_gear(game['State'], c, 'dl-teru'), 2)
        gear.book(c)['HooksBuilt'] = ['RunUse', 'FirstTicks', 'DealerPct']
        self.assertFalse(gear.ready(c, gear.item(c, 'gad-07')))
        self.assertEqual(gear.trust_gear(game['State'], c, 'dl-teru'), 0, 'a pole carried before the hook counts for nothing')
        gear.have(game['State'])['con-10'] = 1
        self.assertEqual(say(game, 'gear use con-10'), ['! the Deep Racks token is not a thing you use up. It works while you have it.'], 'and a token cannot be given')
        self.assertEqual((gear.count(game['State'], 'con-10'), game['State'].get('GearTrust')), (1, None))


class ThePole(unittest.TestCase):
    def test_two_with_teru_while_carried_and_nowhere_else(self):
        game = start()
        state, c = game['State'], game['Content']
        state['Standing']['commons'] = 58
        self.assertFalse(row(game, 'con-10', 'Old Teru')['Open'], 'Teru keeps the token for standing 60')
        gear.have(state)['gad-07'] = 1
        self.assertEqual([gear.trust_gear(state, c, d) for d in ('dl-teru', 'dl-spare', 'dl-sumi', 'dl-thumbs')], [2, 0, 0, 0],
                         'Spare and Sumi are commons too, but not Lantern Market')
        self.assertTrue(row(game, 'con-10', 'Old Teru')['Open'], '58 and the pole is 60 at Teru')
        self.assertFalse(row(game, 'gad-10', 'Spare')['Open'], 'and still 58 at Spare')
        self.assertEqual(state['Standing']['commons'], 58, 'your standing with the faction is not touched')
        state['Standing']['commons'] = 57
        self.assertFalse(row(game, 'con-10', 'Old Teru')['Open'])
        state['Standing']['commons'] = 58
        del gear.have(state)['gad-07']
        self.assertFalse(row(game, 'con-10', 'Old Teru')['Open'], 'put down, it stops')

    def test_the_shelf_and_the_list_say_so(self):
        game = start(['gad-07'])
        self.assertIn('Your gear counts for +2 with Old Teru: 2 here.', say(game, 'dealer teru'))
        self.assertFalse([l for l in say(game, 'dealer thumbs') if l.startswith('Your gear counts')])
        lines = say(game, 'dealers')
        self.assertTrue(any(l.strip().startswith('Old Teru') and l.endswith('(your standing with commons: 0, your gear +2 here)') for l in lines), lines)
        self.assertTrue(any(l.strip().startswith('Sumi') and l.endswith('(your standing with commons: 0)') for l in lines), lines)

    def test_it_does_not_call_off_a_faction_that_is_hunting_you(self):
        game = start(['gad-07'])
        state = game['State']
        open_shelf = row(game, 'con-01', 'Old Teru')
        self.assertTrue(open_shelf['Open'])
        state['Standing']['commons'] = -100
        self.assertFalse(row(game, 'con-01', 'Old Teru')['Open'], 'the open shelf shuts on the hunted, pole or no pole')

    def test_a_quartermaster_goes_by_rank_and_takes_no_notice(self):
        game = start(['gad-07'])
        state, c = game['State'], game['Content']
        masters = [d['Id'] for d in gear.dealer_list(c) if d['Id'] not in gear.book(c)['Dealers']]
        self.assertTrue(masters)
        gear.book(c)['DealerTrust']['gad-07'] = {'District': next(d['District'] for d in gear.dealer_list(c) if d['Id'] == masters[0])}
        self.assertEqual(gear.trust_gear(state, c, masters[0]), 0, 'even pointed at its district')


class TheToken(unittest.TestCase):
    def test_ten_with_spare_for_good_and_only_ever_once(self):
        game = start(['con-10', 'con-10'])
        state, c = game['State'], game['Content']
        state['Standing']['commons'] = 20
        self.assertFalse(row(game, 'chip-07', 'Spare')['Open'])
        self.assertEqual(say(game, 'gear use con-10'), ['You use the Deep Racks token. It is gone.', 'Spare trusts you +10 from now on. Your standing with commons is as it was.'])
        self.assertEqual((state['GearTrust'], state['GearGiven'], gear.count(state, 'con-10'), state['Standing']['commons']), ({'dl-spare': 10}, ['con-10'], 1, 20))
        self.assertTrue(row(game, 'chip-07', 'Spare')['Open'], '20 and the token is 30 at Spare')
        self.assertEqual([gear.trust_gear(state, c, d) for d in ('dl-spare', 'dl-sumi', 'dl-teru')], [10, 0, 0], 'Spare only')
        self.assertEqual(say(game, 'gear use con-10'), ['! Spare has had one from you already. It only works once.'])
        self.assertEqual((gear.count(state, 'con-10'), state['GearTrust']), (1, {'dl-spare': 10}), 'refused: kept, and nothing added')
        self.assertIn('Your gear counts for +10 with Spare: 30 here.', say(game, 'dealer spare'))
        self.assertEqual(json.loads(json.dumps({k: state[k] for k in ('GearTrust', 'GearGiven')})), {'GearTrust': {'dl-spare': 10}, 'GearGiven': ['con-10']}, 'plain data: it saves')

    def test_it_is_not_a_run_thing_and_carried_it_does_nothing(self):
        game = start(['con-10'])
        state, c = game['State'], game['Content']
        self.assertEqual(gear.trust_gear(state, c, 'dl-spare'), 0, 'in your pocket it is not yet given')
        self.assertIsNone(gear.run_item(state, c, 'con-10'))

    def test_it_counts_for_the_market_ear_at_spare(self):
        game = start(['con-10'])
        state, c = game['State'], game['Content']
        ch = chrome.ensure(state, c)
        ch['Chips'] = list(ch['Chips']) + [{'Id': 'chip-05', 'Charges': 6, 'Socket': -1}]
        ch['Processor'] = 'np-2'
        self.assertIn('socketed', say(game, 'chrome socket chip-05')[0])
        state['Standing']['commons'] = 20
        self.assertEqual(gear.dealer_pct(state, c, 'commons', 'dl-spare'), 0)
        say(game, 'gear use con-10')
        self.assertEqual(gear.dealer_pct(state, c, 'commons', 'dl-spare'), -10, 'Spare trusts you 30 now: the Ear works there')
        self.assertEqual(gear.dealer_pct(state, c, 'commons', 'dl-teru'), 0, 'and only there')
        self.assertEqual(row(game, 'gad-06', 'Spare')['Price'], row(game, 'gad-06', 'Spare')['List'] * 90 // 100)


if __name__ == '__main__':
    unittest.main()

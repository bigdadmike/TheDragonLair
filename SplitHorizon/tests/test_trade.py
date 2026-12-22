"""The trade network: fifty sites, a warehouse, contraband and stops, events, intel, side jobs (owner 2026-11-25 23:41-23:51)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
from test_crew import board_game                       # noqa: E402

from splithorizon import console, moves, pulse, trade  # noqa: E402


def rich(act=2):
    game = board_game(act=act)
    game['State']['Credits'] = 20000
    return game, game['State'], game['Content']


class TradeTests(unittest.TestCase):
    def test_fifty_sites_and_named_ones(self):
        _, state, content = rich()
        all_sites = trade.sites(content)
        self.assertEqual(len(all_sites), 50)
        self.assertEqual(len({s['Id'] for s in all_sites}), 50)
        self.assertEqual(trade.site(content, 'neon cairo')['Id'], 'undertow-grey')

    def test_the_warehouse_limits_what_you_hold(self):
        game, state, content = rich()
        console.command(game, 'goods go 17')
        console.command(game, 'goods buy protein 100')
        self.assertEqual(trade.used(state, content), 6, 'pockets hold six')
        console.command(game, 'goods rent locker')
        console.command(game, 'goods buy protein 100')
        self.assertEqual(trade.used(state, content), 12, "sh2.37: a market deals in 500 credits' worth a day")
        console.command(game, 'goods buy water 100')
        self.assertEqual(trade.used(state, content), 12 + 5)
        console.command(game, 'goods buy vatcoffee 100')
        self.assertEqual(trade.used(state, content), 20, 'the locker is full')
        console.command(game, 'goods upgrade dock')
        self.assertEqual(trade.space(state, content), 30)
        self.assertEqual(trade.weekly(state, content), 40 + 40)

    def test_prices_move_by_day_by_hour_and_by_event(self):
        game, state, content = rich()
        s = trade.site(content, '16')
        week = {trade.price(state, content, s, 'coolant', day=d) for d in range(1, 15)}
        self.assertGreater(len(week), 5)
        state['Hour'] = 8
        a = [trade.price(state, content, s, g) for g in trade.goods(content)]
        state['Hour'] = 16
        self.assertNotEqual(a, [trade.price(state, content, s, g) for g in trade.goods(content)], 'trading goes on all day')
        ev = trade.event(state, content)
        self.assertTrue(ev['Up'] and ev['Down'], 'an event drives some up and others down')

    def test_contraband_only_on_grey_boards_and_it_moves_your_name(self):
        game, state, content = rich()
        console.command(game, 'goods rent lockup')
        console.command(game, 'goods go 16')
        self.assertTrue(console.command(game, 'goods buy glow 5')[0].startswith('!'))
        console.command(game, 'goods go 49')
        console.command(game, 'goods buy glow 10')
        if trade.ensure(state)['Stop']:
            console.command(game, 'goods fine')
        heat, street = int(state['Heat']), int(state['Rep']['Street'])
        state['Day'] = int(state['Day']) + 1                          # sh2.37: what they sold you today they will not buy back today
        console.command(game, 'goods sell glow all')
        if trade.ensure(state)['Stop']:
            console.command(game, 'goods dump')
        self.assertGreater(int(state['Rep']['Street']), street)
        self.assertGreater(int(state['Heat']), heat)

    def test_a_stop_blocks_trade_until_answered_and_shows_its_rolls(self):
        game, state, content = rich()
        t = trade.ensure(state)
        console.command(game, 'goods rent lockup')
        console.command(game, 'goods go 49')
        console.command(game, 'goods buy glow 5')
        t['Stop'] = {'Site': 'undertow-grey', 'Good': 'glow', 'Qty': 5, 'Worth': 1000, 'Security': 1, 'Seq': 99}
        self.assertTrue(console.command(game, 'goods buy protein 1')[0].startswith('STOPPED'))
        self.assertEqual(moves.moves(game, 'trade')['Moves'][0]['Command'], 'goods bribe')
        lines = console.command(game, 'goods hack')
        self.assertTrue(lines[0].startswith('[ROLL] You wipe the flag (Intrusion)'), lines)
        self.assertIsNone(t['Stop'])

    def test_a_finished_job_leaves_intel_that_brokers_buy(self):
        game, state, content = rich()
        lines = trade.intel_from_job(state, content, {'Name': 'test', 'Faction': 'corvid'}, 3)
        self.assertTrue(lines[0].startswith('Intel: '))
        item = trade.ensure(state)['Intel'][0]
        self.assertIn(item['Rarity'], ('common', 'uncommon', 'rare', 'legendary'))
        console.command(game, 'goods go 20')
        credits = int(state['Credits'])
        console.command(game, 'goods intel all')
        self.assertGreater(int(state['Credits']), credits)
        self.assertEqual(trade.ensure(state)['Intel'], [])

    def test_rarity_spread(self):
        game, state, content = rich()
        for n in range(300):
            trade.intel_from_job(state, content, {'Name': 'job %d' % n, 'Faction': 'corvid'}, 1)
        got = [i['Rarity'] for i in trade.ensure(state)['Intel']]
        self.assertGreater(got.count('common'), got.count('uncommon'))
        self.assertGreater(got.count('uncommon'), got.count('rare'))
        self.assertIn('rare', got)

    def test_side_jobs_find_you_and_pay(self):
        game, state, content = rich()
        console.command(game, 'goods rent lockup')
        t = trade.ensure(state)
        fixer = next(e for e in trade.encounters(content) if e['Id'] == 'fixer-water')
        here = trade.site(content, '17')
        t['Site'] = here['Id']
        t['Offer'] = {'Id': fixer['Id'], 'Fill': trade._fill(state, content, fixer, here), 'Seq': 1}
        self.assertEqual(moves.moves(game, 'trade')['Moves'][0]['Command'], 'goods yes')
        console.command(game, 'goods yes')
        q = t['Quests'][0]
        target = trade.site(content, q['Site'])
        t['Cargo']['water'] = {'Qty': 10, 'Paid': 900}
        t['Site'] = target['Id']
        credits = int(state['Credits'])
        lines = console.command(game, 'goods deliver')
        self.assertIn('pays 600', ' '.join(lines))
        self.assertEqual(int(state['Credits']), credits + 600)
        self.assertGreater(int(state['Standing']['washline']), 0)

    def test_billing_charges_the_warehouse(self):
        game, state, content = rich()
        console.command(game, 'goods rent bay')
        from splithorizon import economy
        credits = int(state['Credits'])
        lines = economy.billing(state, content)
        self.assertTrue(any(l.startswith('Warehouse 260') for l in lines), lines)

    def test_the_stock_market_still_owns_the_word_trade(self):
        game, state, content = rich()
        self.assertFalse(console.command(game, 'trade')[0].startswith('---- THE TRADE NET'))


class TradeCrewTests(unittest.TestCase):
    def test_the_crew_changes_the_odds_of_a_stop(self):
        game, state, content = rich(act=3)
        t = trade.ensure(state)
        t['Stop'] = {'Site': 'undertow-grey', 'Good': 'glow', 'Qty': 5, 'Worth': 1000, 'Security': 1, 'Seq': 7}
        before = trade.stop_options(state, content)
        console.command(game, 'hire brask')
        after = trade.stop_options(state, content)
        self.assertGreater(after['talk'][0], before['talk'][0])
        self.assertIn('Brask stands behind you', ' '.join(trade.stop_text(state, content)))
        lines = console.command(game, 'goods talk')
        self.assertIn('Brask stands behind you', lines[0])

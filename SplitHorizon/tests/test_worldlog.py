"""worldlog.py - ported by meaning from the reference's Test-SH.WorldLog.ps1 (20 checks)."""
import json
import os
import subprocess
import sys
import tempfile
import unittest

from helpers import DATA, ROOT
from splithorizon import content, rng, state, world, worldlog


def play(seed, days, between=0):
    """A fresh runner and `days` new days. `between`: main-stream draws the player makes before each day."""
    game = content.load_content(DATA)
    rng.init(seed)
    s = state.new_state('log', seed)
    s['Rivals'] = worldlog.new_rivals(game)
    news, moved = [], 0
    for _ in range(days):
        for _ in range(between):
            rng.randint(1, 100)
        before, feed_before = rng.state(), list(s['Feed'])
        world.new_day(s, game)
        moved += 0 if rng.state() == before else 1
        fresh = [line for line in s['Feed'] if line not in feed_before] if len(s['Feed']) < 12 or s['Feed'] != feed_before else []
        news.append(fresh)
    return game, s, moved


class WorldLogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.game, cls.s, cls.moved = play(7, 60)
        cls.log = cls.s['WorldLog']

    def test_every_day_is_in_the_log(self):
        self.assertEqual(sorted({r['Day'] for r in self.log}), list(range(2, 62)))

    def test_every_ticker_has_a_market_record_every_day(self):
        tickers = sorted(f['Ticker'] for f in self.game['Factions'] if f['Ticker'])
        self.assertEqual(len(tickers), 5)
        for day in range(2, 62):
            self.assertEqual(sorted(r['Actor'] for r in worldlog.get_log(self.s, day) if r['Kind'] == 'market'), tickers, day)

    def test_the_kinds(self):
        kinds = {r['Kind'] for r in self.log}
        self.assertTrue(kinds <= {'rival_win', 'rival_fail', 'rival_jailed', 'market', 'city'})
        self.assertTrue({'rival_win', 'rival_fail', 'market', 'city'} <= kinds)

    def test_ids_count_up_from_1(self):
        self.assertEqual([r['Id'] for r in self.log], list(range(1, len(self.log) + 1)))
        self.assertEqual(self.s['WorldSeq'], len(self.log))

    def test_the_feed_is_the_log_told_as_news(self):
        told = ['day %d: %s' % (r['Day'], line) for r in self.log for line in [worldlog.feed_line(r, self.game['Feed'])] if line]
        self.assertGreater(len(told), 30)
        from_log = [line for line in self.s['Feed'] if ': MARKETS: ' not in line]      # the exchange's own headlines are not log records
        self.assertEqual(from_log, told[-len(from_log):])
        for line in told:
            self.assertNotRegex(line, r'\{.\}')

    def test_only_a_big_market_move_is_news(self):
        market = [r for r in self.log if r['Kind'] == 'market']
        quiet = [r for r in market if abs(r['Value']) < 5]
        loud = [r for r in market if abs(r['Value']) >= 5]
        self.assertTrue(quiet and loud)
        self.assertTrue(all(r['Template'] == -1 and worldlog.feed_line(r, self.game['Feed']) == '' for r in quiet))
        self.assertTrue(all(r['Template'] >= 0 and worldlog.feed_line(r, self.game['Feed']) != '' for r in loud))
        self.assertTrue(all(-6 <= r['Value'] <= 6 and r['Dir'] == ('falls' if r['Value'] < 0 else 'rises') and r['Ticks'] >= 5 for r in market))

    def test_a_market_move_runs_from_6_down_to_6_up(self):
        moves = {r['Value'] for r in self.log if r['Kind'] == 'market'}
        self.assertEqual((min(moves), max(moves)), (-6, 6))

    def test_the_market_in_the_state_is_the_last_price_logged(self):
        for ticker, price in self.s['Market'].items():
            last = [r for r in self.log if r['Kind'] == 'market' and r['Actor'] == ticker][-1]
            self.assertEqual(last['Ticks'], price)

    def test_rival_records(self):
        names = {r['Name'] for r in self.game['Rivals']}
        corps = {f['Name'] for f in self.game['Factions'] if f['Kind'] == 'corp'}
        wins = [r for r in self.log if r['Kind'] == 'rival_win']
        fails = [r for r in self.log if r['Kind'] in ('rival_fail', 'rival_jailed')]
        self.assertTrue(wins and fails)
        for r in wins:
            self.assertIn(r['Actor'], names)
            self.assertIn(r['Target'], corps)
            self.assertTrue(18 <= r['Ticks'] <= 38 and r['Value'] == 50)
            self.assertIn(r['Actor'], worldlog.feed_line(r, self.game['Feed']))
        self.assertTrue(all(r['Value'] == -30 for r in fails))
        for day in range(2, 62):
            self.assertLessEqual(len([r for r in worldlog.get_log(self.s, day) if r['Kind'].startswith('rival')]), 2)

    def test_rivals_take_turns_and_not_every_day(self):
        acts = [r for r in self.log if r['Kind'].startswith('rival')]
        self.assertGreater(len({r['Actor'] for r in acts}), 4, 'more than the first two on the list get work')
        quiet_days = [day for day in range(2, 62) if not [r for r in worldlog.get_log(self.s, day) if r['Kind'].startswith('rival')]]
        self.assertLessEqual(len(quiet_days), 4, 'with fifteen rivals at 30 in 100 a day with no rival at work is rare')
        first = self.game['Rivals'][0]['Name']
        self.assertLess(len([r for r in acts if r['Actor'] == first]), 40, 'the first on the list does not work every day')

    def test_the_city_speaks_on_some_days_not_all(self):
        game, s, _ = play(7, 60)
        days = {int(r['Day']) for r in s['WorldLog'] if r['Kind'] == 'city'}
        self.assertGreater(len(days), 8, 'city news at 35 in 100 over 60 days')
        self.assertLess(len(days), 36, 'the city is not in the news every day')

    def test_a_price_never_falls_below_5(self):
        game = content.load_content(DATA)
        rng.init(3)
        s = state.new_state('low', 3)
        for ticker in s['Market']:
            s['Market'][ticker] = 6
        for _ in range(40):
            world.new_day(s, game)
        prices = [r['Ticks'] for r in s['WorldLog'] if r['Kind'] == 'market']
        self.assertEqual(min(prices), 5)
        self.assertTrue(all(p >= 5 for p in prices))

    def test_a_jailed_rival_stops_working(self):
        jailed = [r for r in self.log if r['Kind'] == 'rival_jailed']
        for record in jailed:
            later = [r for r in self.log if r['Id'] > record['Id'] and r['Actor'] == record['Actor'] and r['Kind'].startswith('rival')]
            self.assertEqual(later, [])
            self.assertEqual(worldlog.feed_line(record, self.game['Feed']), '%s was picked up by Port Authority. Bail pending.' % record['Actor'])
        live = [r for r in self.s['Rivals'] if r['Jailed']]
        self.assertEqual(sorted(r['Name'] for r in live), sorted(r['Actor'] for r in jailed))

    def test_the_line_is_the_template_with_the_record_filled_in(self):
        feed = {'rival_win': ['{R} cleared a {F} host in {T} ticks. Clean.'], 'market': ['{F} stock {D} after a reported breach.']}
        win = {'Kind': 'rival_win', 'Actor': 'Saltwire', 'Target': 'Corvid Logistics', 'Template': 0, 'Ticks': 23, 'Dir': ''}
        move = {'Kind': 'market', 'Actor': 'CRV', 'Target': 'Corvid Logistics', 'Template': 0, 'Ticks': 61, 'Dir': 'falls'}
        self.assertEqual(worldlog.feed_line(win, feed), 'Saltwire cleared a Corvid Logistics host in 23 ticks. Clean.')
        self.assertEqual(worldlog.feed_line(move, feed), 'Corvid Logistics stock falls after a reported breach.')
        self.assertEqual(worldlog.feed_line(dict(win, Template=5), feed), '')
        self.assertEqual(worldlog.feed_line(dict(win, Template=-1), feed), '')
        self.assertEqual(worldlog.feed_line(dict(win, Kind='weather'), feed), '')
        self.assertEqual(worldlog.feed_line(dict(win, Kind='city'), feed), '')

    def test_the_same_seed_writes_the_same_log(self):
        _, again, _ = play(7, 60)
        _, other, _ = play(8, 60)
        self.assertEqual(again['WorldLog'], self.log)
        self.assertEqual(again['Market'], self.s['Market'])
        self.assertNotEqual(other['WorldLog'], self.log)

    def test_a_world_day_never_moves_the_main_sequence(self):
        self.assertEqual(self.moved, 0)
        self.assertEqual(len({rng.day_seed(7, day) for day in range(2, 62)}), 60)

    def test_what_the_player_draws_between_days_does_not_change_the_world(self):
        _, busy, _ = play(7, 60, between=13)
        self.assertEqual([r for r in busy['WorldLog'] if r['Day'] == 40], [r for r in self.log if r['Day'] == 40])
        self.assertEqual(busy['WorldLog'], self.log)

    def test_the_log_survives_a_save(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'log.json')
            state.save(self.s, path)
            loaded = state.load(path)
        self.assertEqual(loaded['WorldLog'], self.log)
        self.assertEqual(loaded['Feed'], self.s['Feed'])

    def test_the_newest_600_are_kept(self):
        _, long, _ = play(7, 130)
        self.assertGreater(long['WorldSeq'], 600)
        self.assertEqual(len(long['WorldLog']), 600)
        self.assertEqual(long['WorldLog'][-1]['Id'], long['WorldSeq'])
        self.assertEqual(long['WorldLog'][0]['Id'], long['WorldSeq'] - 599)

    def test_the_same_world_in_another_process(self):
        script = ("import sys, json; sys.path.insert(0, %r); sys.path.insert(0, %r)\n"
                  "from test_worldlog import play\n"
                  "g, s, m = play(7, 30)\n"
                  "print(json.dumps([s['WorldLog'], s['Market'], s['Feed']], sort_keys=True))" % (ROOT, os.path.join(ROOT, 'tests')))
        outputs = []
        for hash_seed in ('1', '987654'):
            env = dict(os.environ, PYTHONHASHSEED=hash_seed, PYTHONDONTWRITEBYTECODE='1')
            outputs.append(subprocess.run([sys.executable, '-c', script], capture_output=True, text=True, env=env, check=True).stdout)
        self.assertEqual(outputs[0], outputs[1])
        _, here, _ = play(7, 30)
        self.assertEqual(json.loads(outputs[0])[0], here['WorldLog'])


if __name__ == '__main__':
    unittest.main()

"""4.0.0-sh2.37 (GEM-703): Gandor's three answers of 2026-12-22 11:29, in Shakespeare's words, and names that Windows keeps for itself."""
import json
import os
import random
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from splithorizon import console, crew, moves, sheet, sound, state as state_module, studio, system, trade, window
from test_crew import board_game
from test_party import _start, _take


def _trader(game, until):
    """Sees every price, hops to the best next market all day long, and moves up a warehouse when it can. By the game's own commands."""
    state, content = game['State'], game['Content']
    houses = trade.rules(content)['Warehouses']
    sites, hops = trade.sites(content), 0

    def plan(a, b, room, cash):
        rows, total, buy = [], 0, []
        for gid, g in trade.goods(content).items():
            p, s = trade.price(state, content, a, gid), trade.sell_price(state, content, b, g)
            if not g.get('Illegal') and s > p:
                size = int(g.get('Size', 1))
                rows.append((min((s - p) / size, (s - p) * cash / (p * max(1, room))), gid, p, s, size))
        for _, gid, p, s, size in sorted(rows, reverse=True):
            q = min(room // size, cash // p, trade.left(state, content, a, gid), trade.left(state, content, b, gid))
            if q > 0:
                buy.append((gid, q))
                total, room, cash = total + q * (s - p), room - q * size, cash - q * p
        return total, buy

    while int(state['Day']) < until and hops < 40 * until:
        hops += 1
        while console.prompt(game) == 'choice':
            console.command(game, '1')
        t = trade.ensure(state)
        if t['Offer']:
            console.command(game, 'goods no')
        if t['Stop']:
            console.command(game, 'goods dump')
        here = trade.here(state, content)
        if here is None:
            console.command(game, 'goods go 17')
            continue
        for gid in list(t['Cargo']):
            console.command(game, 'goods sell %s all' % gid)
        k = next(i for i, w in enumerate(houses) if w['Id'] == t['Warehouse'])
        if k < 4 and int(state['Credits']) > 3 * int(houses[k + 1]['Deposit']) + 300:
            console.command(game, 'goods rent %s' % houses[k + 1]['Id'])
        room, best = trade.space(state, content) - trade.used(state, content), (0, None, [])
        for b in sites:
            if b['Id'] != here['Id']:
                total, buy = plan(here, b, room, int(state['Credits']) - b['Fee'])
                best = max(best, ((total - b['Fee']) / b['Hours'], b, buy), key=lambda x: x[0])
        if best[1] is None:
            day = int(state['Day'])
            console.command(game, 'goods go %d' % (1 + (hops * 7) % 50))
            if int(state['Credits']) < 60 and int(state['Day']) == day:
                console.command(game, 'rest')
            continue
        for gid, q in best[2]:
            console.command(game, 'goods buy %s %d' % (gid, q))
        console.command(game, 'goods go %d' % best[1]['Number'])
    return int(state['Credits']) + sum(int(s['Paid']) for s in trade.ensure(state)['Cargo'].values())


class MarketTests(unittest.TestCase):
    def _at(self, number, act=2, house='hangar'):
        game = board_game(act=act)
        state, content = game['State'], game['Content']
        state['Credits'] = 50000
        trade.ensure(state)['Warehouse'] = house
        console.command(game, 'goods go %d' % number)
        trade.ensure(state)['Offer'] = None
        return game, state, content, trade.here(state, content)

    def test_what_a_market_deals_in_by_warehouse(self):
        game, state, content, s = self._at(17)
        for house, worth in (('none', 500), ('locker', 500), ('lockup', 600), ('bay', 750), ('hangar', 1000)):
            trade.ensure(state)['Warehouse'] = house
            for gid, g in trade.goods(content).items():
                self.assertEqual(trade.daily(state, content, gid), max(1, worth * (2 if g.get('Illegal') else 1) // int(g['Base'])), (house, gid))

    def test_bought_and_sold_count_together_and_the_morning_is_fresh(self):
        game, state, content, s = self._at(17, house='none')
        said = console.command(game, 'goods buy protein 4')
        self.assertIn('They have 8 to sell today.', ' '.join(said))
        self.assertIn("They'll take 4 more today.", ' '.join(console.command(game, 'goods sell protein all')))
        trade.ensure(state)['Cargo']['protein'] = {'Qty': 10, 'Paid': 400}
        console.command(game, 'goods sell protein all')
        self.assertEqual(trade.ensure(state)['Cargo']['protein']['Qty'], 6, 'they took four and no more')
        self.assertIn('They have all of that they want today.', console.command(game, 'goods sell protein all')[0])
        self.assertIn("That's all they have.", console.command(game, 'goods buy protein 1')[0])
        self.assertEqual(trade.left(state, content, trade.site(content, '22'), 'protein'), 12, 'another market is another market')
        state = game['State'] = json.loads(json.dumps(state))
        self.assertEqual(trade.left(state, content, s, 'protein'), 0, 'kept in the save')
        state['Day'] += 1
        self.assertEqual(trade.left(state, content, s, 'protein'), 12)

    def test_the_window_says_it_before_a_refusal(self):
        game, state, content, s = self._at(17, house='none')
        for gid in ('protein', 'water'):
            trade.ensure(state)['Cargo'][gid] = {'Qty': 40, 'Paid': 1000}
        page = moves.moves(game, 'trade')
        sell = next(m for m in page['Moves'] if m['Command'].startswith('goods sell protein'))
        self.assertIn('Sell 12 of your 40', sell['Label'])
        self.assertIn("They'll take 12 more today.", sell['Label'])
        before = state['Credits']
        console.command(game, sell['Command'])
        self.assertGreater(state['Credits'], before)
        page = moves.moves(game, 'trade')
        self.assertFalse([m for m in page['Moves'] if m['Command'].startswith('goods sell protein')])
        self.assertIn('They have all of that they want today.', page['Title'])
        for m in page['Moves']:                                    # nothing on the page is refused
            if m['Command'].startswith(('goods sell', 'goods buy')):
                g2 = dict(game, State=json.loads(json.dumps(state)))
                self.assertFalse(console.command(g2, m['Command'])[0].startswith('!'), m)

    def test_demand_and_the_markets_share(self):
        game, state, content, s = self._at(17)
        keeps = int(trade.limits(content)['Keeps'])
        seen = {trade.demand(state, one, gid, content) for one in trade.sites(content) for gid in trade.goods(content)}
        self.assertEqual((min(seen), max(seen)), (-15, 15))
        g = trade.goods(content)['optics']
        p = trade.price(state, content, s, 'optics')
        self.assertLessEqual(abs(trade.sell_price(state, content, s, g) - p * (100 - keeps) // 100), p // 10)
        self.assertIn('They keep %d%% of what you sell.' % keeps, trade.text(state, content))

    def test_a_buy_is_only_offered_when_it_can_pay_for_the_trip(self):
        """Duet's hand play, 2026-12-22: "Buy at 246 (sells up to 254 today)" sold at 234 two hours later. Prices drift 6% either way."""
        import re
        game = board_game(act=2)
        state, content = game['State'], game['Content']
        state['Credits'], state['Scene'] = 5000, None
        seen = 0
        for day in range(2, 20):
            state['Day'] = day
            for number in ('12', '13', '17', '49'):
                trade.ensure(state)['Site'] = trade.site(content, number)['Id']
                for m in moves.moves(game, 'trade')['Moves']:
                    if m['Command'].startswith('goods buy'):
                        each, top = map(int, re.search(r' at (\d+) \(sells up to (\d+) now\)', m['Label']).groups())
                        self.assertGreater(top * 94, each * 100, m['Label'])
                        seen += 1
        self.assertGreater(seen, 40)

    def test_an_all_day_trader_has_less_than_10000_on_day_14(self):
        """Gandor's own test for it."""
        for seed in (3, 6):
            game, _ = _start('decker', seed)
            self.assertLess(_trader(game, 14), 10000, seed)

    def test_an_old_save_with_a_full_hangar_opens_and_trades(self):
        game, state, content, s = self._at(17)
        t = trade.ensure(state)
        del t['Dealt']
        t['Cargo']['optics'] = {'Qty': 300, 'Paid': 90000}
        state = game['State'] = json.loads(json.dumps(state))
        console.command(game, 'goods sell optics all')
        self.assertEqual(state['Trade']['Cargo']['optics']['Qty'], 298)


class StudioTests(unittest.TestCase):
    def _release(self, game, axis=9):
        state, content = game['State'], game['Content']
        studio.ensure(state)['Project'] = {'Kind': 'program', 'Category': 'Breaker', 'Protocol': 'brute', 'Phase': 3, 'Axes': {'power': axis}, 'Bugs': 0,
                                           'Points': 30, 'Title': 'a breaker', 'For': None, 'Started': 1}
        studio.release(state, content)
        return studio.ensure(state)['Programs'][-1], studio.ensure(state)['Released'][-1]

    def _update(self, game, item):
        state, content = game['State'], game['Content']
        studio.update(state, content, item['Name'])
        studio.ensure(state)['Project']['Bugs'] = 0
        return studio.finish_update(state, content)

    def test_two_updates_make_it_stronger_and_no_more(self):
        game = board_game(act=1)
        record, item = self._release(game, 0)
        base, sold, said = record['Strength'], [], []
        for n in range(6):
            said.append(' '.join(self._update(game, item)))
            sold.append(item['UpdatePct'])
        self.assertEqual(record['Strength'], base + 2)
        self.assertEqual(record['Version'], 7)
        self.assertEqual(sold, [50, 25, 12, 6, 3, 1])
        self.assertTrue(all('is stronger for it. Strength +1.' in x for x in said[:2]))
        self.assertTrue(all("It's cleaner, and no stronger." in x for x in said[2:]))
        self.assertTrue(all('Fewer people pay for this one.' in x for x in said))

    def test_nothing_goes_above_the_shops_best(self):
        game = board_game(act=3)
        best = max(int(p['Strength']) for p in game['Content']['Programs'])
        self.assertEqual(best, 9)
        record, item = self._release(game, 60)
        self.assertEqual(record['Strength'], best)
        self.assertIn("It's cleaner, and no stronger.", ' '.join(self._update(game, item)))
        self.assertEqual(record['Strength'], best)

    def test_an_old_save_counts_the_updates_it_had(self):
        game = board_game(act=1)
        record, item = self._release(game, 0)
        record['Version'], record['Strength'] = 4, 14                  # three updates on sh2.36, and past the shop's best
        item.pop('Updates', None)
        self._update(game, item)
        self.assertEqual(record['Strength'], 14)

    def test_each_update_sells_to_fewer(self):
        game = board_game(act=1)
        state, content = game['State'], game['Content']
        record, item = self._release(game, 0)
        item['Score'] = 10
        sold = []
        for _ in range(4):
            before = item['Sold']
            studio.week_sales(state, content)
            sold.append(item['Sold'] - before)
            self._update(game, item)
        self.assertEqual(sold, sorted(sold, reverse=True))
        self.assertLess(sold[2], sold[0] // 2)


class BurnTests(unittest.TestCase):
    def _on_a_crossing(self):
        game, _ = _start('mage', 5)
        for who in ('wren', 'juno'):
            crew.ensure(game['State'])['Roster'].append(who)
        _take(game)
        run = game['Run']
        self.assertIsNotNone(run)
        live = run['System']
        target = system.neighbors(live, run['Position'])[0]
        node = system.node(live, target)
        node['Ley'], live['LeyKnown'] = 2, True
        node['Ice'] = {'Id': 'test', 'Name': 'Test Wall', 'Type': 'Barrier', 'Strength': 3, 'Damage': 0, 'Broken': False, 'Bypassed': False}
        self.assertTrue(crew.mage(run)['You'])
        return game, run, target, node

    def test_a_mage_you_play_is_asked_once_and_may(self):
        game, run, target, node = self._on_a_crossing()
        state = game['State']
        ticks, burnout = run['Ticks'], crew.mage(run)['Burnout']
        said = console.command(game, 'burn %s' % target)
        self.assertIn('Burn this crossing? It will be gone for good', said[0])
        self.assertEqual((run['Ticks'], crew.mage(run)['Burnout'], node['Ley'], node['Ice']['Broken']), (ticks, burnout, 2, False), 'asking costs nothing')
        loyal = {who: int(crew.condition(state, who)['Loyalty']) for who in ('wren', 'juno')}
        said = ' '.join(console.command(game, 'burn %s yes' % target))
        self.assertIn('You ask it for everything, once.', said)
        self.assertEqual((node['Ley'], node['Ice']['Broken']), (0, True))
        self.assertEqual(crew.mage(run)['Burnout'], burnout + 4)
        self.assertEqual(len(crew.ensure(state)['Burned']), 1)
        likes = {who: int((crew.member_record(game['Content'], who).get('Likes') or {}).get('burned', 0)) for who in loyal}
        self.assertEqual({who: int(crew.condition(state, who)['Loyalty']) for who in loyal}, {who: loyal[who] + likes[who] for who in loyal},
                         'as when Juno does it')

    def test_the_window_asks_with_her_words_and_sends_yes(self):
        game, run, target, node = self._on_a_crossing()
        m = next(m for m in moves.moves(game)['Moves'] if m['Command'].startswith('burn '))
        self.assertEqual(m['Command'], 'burn %s yes' % target)
        self.assertTrue(m['Confirm'].startswith('Burn this crossing?'))
        console.command(game, m['Command'])
        self.assertTrue(node['Ice']['Broken'])

    def test_a_node_that_is_no_crossing_says_so(self):
        game, run, target, node = self._on_a_crossing()
        node['Ley'] = 0
        for line in ('burn %s' % target, 'burn %s yes' % target, 'burn', 'burn zz yes'):
            self.assertTrue(console.command(game, line)[0].startswith('!'), line)

    def test_the_words_fit_any_mage_and_the_spell_is_heard(self):
        content = console.start('Con', 3)[0]['Content']
        look = next(x for x in content['Crew']['Spells'] if x['Id'] == 'look')['Text']
        self.assertNotIn(' her ', look)
        net = {'Alarm': 0, 'Jacked': True, 'TraceShare': 0.1}
        for text in (look, content['Crew']['BurnWords']['done']):
            self.assertIn('spell', str(sound.cues(net, net, [text])))

    def test_wren_still_refuses(self):
        game, _ = _start('decker', 5)
        run = {'Crew': [{'Id': 'wren', 'Name': 'Wren', 'Class': 'Mage', 'Burns': False, 'Burnout': 0, 'Down': False}],
               'System': {'Nodes': [], 'Links': []}, 'Position': 'n1'}
        self.assertTrue(crew.cast(game['State'], game['Content'], run, 'burn', 'n1', sure=True)[0].startswith('Wren> No.'))


class NameTests(unittest.TestCase):
    def test_names_windows_keeps_and_the_games_own(self):
        with tempfile.TemporaryDirectory() as folder:
            for name in ('con', 'NUL', 'Aux', 'prn', 'com1', 'LPT9', 'settings'):
                path = window.save_path_for(folder, name)
                stem = os.path.basename(path).split('.')[0]
                self.assertEqual(stem, name.lower() + '-')
                self.assertNotIn(stem, state_module.NOT_FILES)
                game, _ = console.start(name, 5, path)
                state_module.save(game['State'], path)
                page = sheet.write(game, folder, console.DATA)
                self.assertNotIn(os.path.basename(page).split('.')[0].lower(), state_module.NOT_FILES)
            self.assertEqual({s['Handle'].lower() for s in window.list_saves(folder)}, {'con', 'nul', 'aux', 'prn', 'com1', 'lpt9', 'settings'})

    def test_every_other_name_keeps_its_file(self):
        for name in ('michael', 'Connie', 'com', 'com10', 'null', 'lpt', 'my-settings'):
            self.assertEqual(os.path.basename(window.save_path_for('x', name)), name.lower() + '.json')


if __name__ == '__main__':
    unittest.main()

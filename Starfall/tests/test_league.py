"""NetRunner (2026-12-02): GM-DESIGN s6.4 (the captain's Trade Rating) and s5.2-5.3 (rival crews earn points, level and buy
hulls), Gandor 15:32 item 4. Doc keeps 5.1's league screen; rivals.table() is what it reads."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import commissions, freight, game, rivals, rng, sector, shipfight, trade  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


def fresh():
    st = game.load(FIX)
    st['Out'] = []
    st['Sub'] = ''
    rng.init(4)
    return st


class TradeRating(unittest.TestCase):
    def test_the_letters(self):
        self.assertEqual([commissions.letter_for(p) for p in (0, 3, 4, 9, 10, 23, 24, 51, 52, 99, 100, 500)],
                         ['F', 'F', 'E', 'E', 'D', 'D', 'C', 'C', 'B', 'B', 'A', 'A'])

    def test_a_point_a_five_thousand_of_profit(self):
        st = fresh()
        commissions.trade_profit(st, 4999)
        self.assertEqual(commissions.trade_points(st), 0)
        commissions.trade_profit(st, 1)
        self.assertEqual(commissions.trade_points(st), 1)
        commissions.trade_profit(st, -20000)
        self.assertEqual(commissions.trade_points(st), 1, 'a loss does not take points back')
        commissions.trade_profit(st, 15000)
        self.assertEqual(commissions.trade_points(st), 4)
        self.assertIn('*** TRADE RATING E. The exchange knows your name now. ***', st['Out'])

    def test_selling_counts(self):
        st = fresh()
        st['Marks'] = 10 ** 6
        here = sector.here(st)
        g = [g for g in trade.GOODS if trade.buys(here, g)][0]
        st['Ship']['Cargo'] = {g: 8}
        st['Paid'][g] = 0
        trade.sell(st, here, g, 8)
        self.assertGreater(commissions.trade_points(st), 0)

    def test_contracts_and_a_missed_payment(self):
        st = fresh()
        dest, n, pay = freight.offers(st)[0]
        freight.take(st, 0)
        st['At'] = dest
        freight.on_land(st, sector.here(st))
        self.assertEqual(commissions.trade_points(st), 2)
        st['At'] = 'S03'
        dest, n, pay = freight.offers(st)[0]
        freight.take(st, 0)
        freight.on_depart(st, 2)
        st['At'] = dest
        st['Day'] += 7
        freight.on_land(st, sector.here(st))
        self.assertEqual(commissions.trade_points(st), -1, 'late: -3')
        st['TradePts'] = 10
        st['Ship']['Balance'] = 10 ** 6
        st['Marks'] = 0
        st['Due'] = st['Day'] - 1
        from starfall import ship as shipmod
        missed = st['Ship']['Missed']
        shipmod.month_end(st)
        self.assertEqual(st['Ship']['Missed'], missed + 1)
        self.assertEqual(commissions.trade_points(st), 5, 'a missed payment: -5')

    def test_the_sheet_and_the_ribbon(self):
        st = fresh()
        st['TradePts'] = 12
        game.command(st, 'sub:sheet')
        self.assertIn('  Unit Rating %s.   Trade Rating D (12 points).' % commissions.rating(st), game.body(st))
        self.assertIn(('Trade', 'D'), game.ribbon(st))

    def test_enemies_scale_to_it(self):
        st = fresh()
        st['TradePts'] = 52
        self.assertEqual(shipfight.band(st), 1, 'a B captain on day 16: one step above the day, no more (Gandor 17:05)')
        st['Day'] = 200
        self.assertEqual(shipfight.band(st), 4, 'and B by day 200')


class TheLeague(unittest.TestCase):
    def test_six_crews_enemies_first(self):
        st = fresh()
        st['Enemies'] = ['R08']
        crews = rivals.league(st)
        self.assertEqual(len(crews), 6)
        self.assertEqual(crews[0]['Id'], 'R08')
        self.assertTrue(all(rivals.info(r)['Style'] in rivals.LEAGUE_STYLES for r in crews))

    def test_luck_is_a_month_and_draws_no_dice(self):
        st = fresh()
        r = rivals.league(st)[0]
        rng.init(9)
        values = {round(rivals.luck(st, r, m), 2) for m in range(200)}
        self.assertTrue(min(values) >= 0.6 and max(values) <= 1.4 and len(values) > 30)
        self.assertEqual(rng.state()['Draws'], 0)

    def test_rates_and_the_early_months(self):
        st = fresh()
        for r in st['Rivals']:
            r['Pts'] = 0
        st['Day'] = 100
        rivals.earn(st, 7)
        crews = rivals.league(st)
        for i, r in enumerate(crews):
            self.assertAlmostEqual(r['Pts'], rivals.RATES[i] * 7 * rivals.luck(st, r, 100 // 28))
        for r in crews:
            r['Pts'] = 0
        st['Day'] = 30
        rivals.earn(st, 7)
        self.assertAlmostEqual(crews[0]['Pts'], 0.6 * rivals.RATES[0] * 7 * rivals.luck(st, crews[0], 1))

    def test_a_crew_at_c_buys_a_puffin_and_at_b_a_skua(self):
        st = fresh()
        r = rivals.league(st)[0]
        r['Pts'] = 23.9
        r['Hull'] = 'tern'
        rivals.earn(st, 7)
        self.assertEqual(r['Hull'], 'puffin')
        self.assertIn('has done well enough for a Puffin', st['News'][-1][1])
        r['Pts'] = 51.99
        rivals.earn(st, 7)
        self.assertEqual(r['Hull'], 'skua')

    def test_out_trading_them_on_their_pair_costs_five(self):
        st = fresh()
        st['Day'] = 60
        r = rivals.by_id(st, 'R05')
        r['Pts'] = 12
        names = {s['Name']: s for s in st['Sector']['Systems']}
        a, b = names['Dolan'], names['Slag']
        r['Pair'], r['PairDue'], r['Attitude'] = [a['Id'], b['Id'], 'ore'], 999, 0
        st['Marks'] = 10 ** 6
        st['Ship']['Cargo'] = {}
        trade.buy(st, a, 'ore', 1)
        trade.sell(st, b, 'ore', 1)
        self.assertEqual(r['Pts'], 7)

    def test_the_ruled_numbers(self):
        self.assertEqual(rivals.RATES, [0.175, 0.15, 0.13, 0.11, 0.09, 0.07])
        st = fresh()
        r = rivals.league(st)[0]
        for day, share in ((59, 0.6), (60, 1.0)):
            r['Pts'] = 0
            st['Day'] = day
            rivals.earn(st, 1)
            self.assertAlmostEqual(r['Pts'], share * 0.175 * rivals.luck(st, r, day // 28), msg=day)

    def test_levels(self):
        st = fresh()
        st['Day'] = 100
        self.assertEqual((rivals.level(st), rivals.broker(st)), (3, 2))
        st['Day'] = 200
        self.assertEqual((rivals.level(st), rivals.broker(st)), (5, 2))
        st['Day'] = 47
        self.assertEqual(rivals.level(st), 1)

    def test_the_table_for_the_screen(self):
        st = fresh()
        st['TradePts'] = 30
        rows = rivals.table(st)
        self.assertEqual(len(rows), 7)
        self.assertEqual(rows[0][0], 'Captain %s' % st['Pc']['Name'])
        self.assertEqual(rows[0][2:], ('C', 30))

    def test_a_week_earns(self):
        st = fresh()
        st['Day'] = 100
        r = rivals.league(st)[0]
        r['Pts'] = 0
        rivals.week(st)
        self.assertGreater(r['Pts'], 0)


if __name__ == '__main__':
    unittest.main()


class SecondPair(unittest.TestCase):
    """s5.3: each new hull works one more pair (a Puffin two, a Skua three); taken when no free trader is left."""
    def setUp(self):
        self.st = st = fresh()
        st['Day'] = 60
        st['Marks'] = 10 ** 6
        st['Ship']['Cargo'] = {}
        self.names = {s['Name']: s for s in st['Sector']['Systems']}

    def test_allowed(self):
        r = {'Hull': 'tern'}
        self.assertEqual([rivals.pairs_allowed(dict(r, Hull=h)) for h in ('tern', 'puffin', 'skua')], [1, 2, 3])

    def test_a_puffin_crew_takes_slag_and_the_pits_when_nobody_else_can(self):
        st, n = self.st, self.names
        traders = [r for r in st['Rivals'] if rivals.info(r)['Style'] in ('hauler', 'speculator')]
        far = [n['Kettle']['Id'], n['Saltmere']['Id'], 'ore']
        for r in traders:
            r['Pair'], r['PairDue'], r['PairSince'] = list(far), 999, 1
        grown = rivals.by_id(st, 'R05')
        grown['Hull'], grown['Pts'] = 'puffin', 30
        a, b = n['Slag'], n['the Pits']
        g = [g for g in trade.GOODS if trade.sells(a, g) and trade.buys(b, g)][0]
        for _ in range(3):
            trade.buy(st, a, g, 1)
            trade.sell(st, b, g, 1)
        self.assertEqual(rivals.on_pair(st, a['Id'], b['Id']), [grown])
        self.assertEqual(len(rivals.recs(grown)), 2)
        self.assertTrue(any('has started working this pair too.' in l for l in st['Out']))
        self.assertIn('has a second run now', st['News'][-1][1])

    def test_both_pairs_are_worked(self):
        st, n = self.st, self.names
        r = rivals.by_id(st, 'R05')
        dolan, slag, pits = n['Dolan'], n['Slag'], n['the Pits']
        for x in st['Rivals']:
            x.pop('Pair', None)
        r['Pair'], r['PairDue'], r['PairSince'] = [dolan['Id'], slag['Id'], 'ore'], st['Day'], 50
        g = [g for g in trade.GOODS if trade.sells(pits, g) and trade.buys(slag, g)][0]
        r['More'] = [{'Pair': [pits['Id'], slag['Id'], g], 'PairDue': st['Day'], 'PairSince': 55, 'PairSells': []}]
        dolan['Port']['ore']['Stock'] = dolan['Port']['ore']['Cap']
        pits['Port'][g]['Stock'] = pits['Port'][g]['Cap']
        rivals.work_pairs(st)
        self.assertLess(dolan['Port']['ore']['Stock'], dolan['Port']['ore']['Cap'])
        self.assertLess(pits['Port'][g]['Stock'], pits['Port'][g]['Cap'])
        self.assertEqual(rivals.crews_at(st, pits['Id']), [r])
        self.assertEqual(rivals.late_here(st, pits)[0], r, 'met at either of its ports')

    def test_never_the_same_pair_twice(self):
        st, n = self.st, self.names
        a, b = n['Slag'], n['the Pits']
        g = [g for g in trade.GOODS if trade.sells(a, g) and trade.buys(b, g)][0]
        far = [n['Kettle']['Id'], n['Saltmere']['Id'], 'ore']
        for r in st['Rivals']:
            if rivals.info(r)['Style'] in ('hauler', 'speculator'):
                r['Pair'], r['PairDue'], r['PairSince'] = list(far), 999, 1
        grown = rivals.by_id(st, 'R05')
        grown['Pair'], grown['Hull'] = [a['Id'], b['Id'], g], 'skua'
        for _ in range(10):
            trade.buy(st, a, g, 1)
            trade.sell(st, b, g, 1)
        self.assertEqual(len(rivals.recs(grown)), 1)

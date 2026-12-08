"""NetRunner (2026-12-02, Doc's push N1 second half; Gandor G10 2 and 6, 13:18 "this is yours"): rival traders work the
pairs you work. Sell on a pair you bought on, and the pair counts; at the third sale a rival hauler moves onto it, at the
eighth a second, never a third. A rival on a pair buys at the source and sells at the market 8 days later, 2 lots, once
in 32 days (ruled), after the port's own refill since that day. The exchange names who was there; two crews is the signal
to move, and the game says so. Working a rival's pair costs you with that rival, once a month."""
import copy
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import game, rivals, rng, sector, trade  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


def fresh():
    st = game.load(FIX)
    st['Out'] = []
    st['Marks'] = 10 ** 7
    st['Ship']['Cargo'] = {}
    st['Day'] = 60                                       # Gandor 14:18: no rival before the first payment (day 56)
    return st


def pair(st, a='Dolan', b='Slag'):
    names = {s['Name']: s for s in st['Sector']['Systems']}
    A, B = names[a], names[b]
    gid = [g for g in trade.GOODS if trade.sells(A, g) and trade.buys(B, g)][0]
    return A, B, gid


def run_it(st, A, B, gid, times):
    for _ in range(times):
        st['At'] = A['Id']
        trade.buy(st, A, gid, 1)
        st['At'] = B['Id']
        trade.sell(st, B, gid, 1)


def traders(st):
    return [r for r in st['Rivals'] if r.get('Pair')]


class WhereTheMoneyIs(unittest.TestCase):
    """Gandor 14:18 (1): the learning loop never draws a rival; nothing before day 56; a rich pair does."""
    def test_the_learning_loop_never_has_a_rival(self):
        st = fresh()
        A, B, gid = pair(st, 'Saltmere', 'Kettle')
        run_it(st, A, B, gid, 12)
        self.assertEqual(traders(st), [])

    def test_no_rival_before_day_56(self):
        st = fresh()
        st['Day'] = 40
        A, B, gid = pair(st)
        run_it(st, A, B, gid, 5)
        self.assertEqual(traders(st), [])


class TheyCome(unittest.TestCase):
    def test_the_third_sale_brings_a_hauler_and_the_exchange_says_who(self):
        st = fresh()
        A, B, gid = pair(st)
        run_it(st, A, B, gid, 2)
        self.assertEqual(traders(st), [], 'two sales: nobody yet')
        run_it(st, A, B, gid, 1)
        (r,) = traders(st)
        d = rivals.info(r)
        self.assertIn(d['Style'], ('hauler', 'speculator'))
        self.assertEqual(r['Pair'], [A['Id'], B['Id'], gid])
        self.assertIn('Word on the exchange: the %s, Captain %s, has started working this pair.' % (d['Ship'], d['Captain']), st['Out'])
        self.assertIn('Dock talk: the %s has started running' % d['Ship'], st['News'][-1][1])
        self.assertEqual(st['Pairs'][rivals.pair_key(A['Id'], B['Id'])], 3)

    def test_the_eighth_brings_a_second_and_the_game_says_move_and_never_a_third(self):
        st = fresh()
        A, B, gid = pair(st)
        run_it(st, A, B, gid, 7)
        self.assertEqual(len(traders(st)), 1)
        run_it(st, A, B, gid, 1)
        self.assertEqual(len(traders(st)), 2)
        self.assertIn('%s> The log has two other ships on this pair this cycle, Captain. The log has two ships taking from it. The log will have the price lower by the next call.' % st['Ship']['Name'], st['Out'])
        run_it(st, A, B, gid, 20)
        self.assertEqual(len(traders(st)), 2, 'at most two on a pair')

    def test_either_way_round_is_the_same_pair(self):
        st = fresh()
        A, B, gid = pair(st)
        run_it(st, A, B, gid, 2)
        back = [g for g in trade.GOODS if trade.sells(B, g) and trade.buys(A, g)][0]
        run_it(st, B, A, back, 1)
        self.assertEqual(len(traders(st)), 1)

    def test_selling_where_you_bought_is_no_pair(self):
        st = fresh()
        A, B, gid = pair(st)
        trade.buy(st, A, gid, 5)
        self.assertEqual(st['BoughtAt'][gid], A['Id'], 'the buy remembers where')
        st['BoughtAt'][gid] = B['Id']                     # as if bought here, at the market
        for _ in range(5):
            trade.sell(st, B, gid, 1)
        self.assertEqual(st.get('Pairs', {}), {})

    def test_only_traders_take_a_pair(self):
        st = fresh()
        A, B, gid = pair(st)
        for r in st['Rivals']:
            if rivals.info(r)['Style'] in ('hauler', 'speculator'):
                r['Pair'] = ['x', 'y', 'z']
        run_it(st, A, B, gid, 10)
        self.assertEqual(rivals.on_pair(st, A['Id'], B['Id']), [], 'no free trader: no one comes, a pirate does not haul')


class TheyWork(unittest.TestCase):
    def setUp(self):
        self.st = fresh()
        self.A, self.B, self.gid = pair(self.st)
        self.r = [r for r in self.st['Rivals'] if rivals.info(r)['Style'] == 'hauler'][0]
        self.r['Pair'] = [self.A['Id'], self.B['Id'], self.gid]
        self.r['PairDue'] = self.st['Day']

    def test_it_buys_on_the_day_and_sells_eight_days_later(self):
        st, A, B, gid = self.st, self.A, self.B, self.gid
        A['Port'][gid]['Stock'] = A['Port'][gid]['Cap']
        stock, room = A['Port'][gid]['Stock'], B['Port'][gid]['Room']
        rivals.work_pairs(st)
        self.assertEqual(A['Port'][gid]['Stock'], stock - 8, 'eight lots (ruled B)')
        self.assertEqual(B['Port'][gid]['Room'], room, 'not sold yet')
        self.assertEqual(self.r['PairSells'], [st['Day'] + 8])
        self.assertEqual(self.r['PairDue'], st['Day'] + 4)
        self.assertEqual(B['Wake'] if 'Wake' in B else [], [])
        ship = rivals.info(self.r)['Ship']
        st['Day'] += 8                          # two more buys fell due (day+4, day+8) and the first sell
        rivals.work_pairs(st)
        self.assertEqual(self.r['PairSells'], [st['Day'] + 4, st['Day'] + 8], 'two loads on the way at once')
        self.assertEqual(B['Wake'][-1], [st['Day'], ship, min(8, room), gid, 'sold'])
        self.assertEqual([w[4] for w in A['Wake']], ['bought'] * 3)

    def test_a_save_from_before_b_keeps_its_sell(self):
        st, B, gid = self.st, self.B, self.gid
        self.r['PairSell'] = st['Day']
        self.r['PairDue'] = st['Day'] + 2
        rivals.work_pairs(st)
        self.assertNotIn('PairSell', self.r)
        self.assertEqual(B['Wake'][-1][4], 'sold')

    def test_a_move_days_ago_is_applied_after_the_refill_since(self):
        st, A, gid = self.st, self.A, self.gid
        A['Port'][gid]['Stock'] = A['Port'][gid]['Cap']
        stock = A['Port'][gid]['Stock']
        st['Day'] += 3
        rivals.work_pairs(st)
        back = int(A['Port'][gid]['Cap'] * trade.rules()['Price']['refill_share_of_cap_per_day'] * 3)
        self.assertEqual(A['Port'][gid]['Stock'], stock - max(0, 8 - back), 'three days of refill since the buy')
        self.assertEqual(A['Wake'][-1][0], st['Day'] - 3, 'the exchange still says when it happened')
        self.assertEqual(rivals._left({'Cap': 10}, 2, 1), 1, 'a small port refills one lot a day')
        self.assertEqual(rivals._left({'Cap': 80}, 8, 0), 8)
        self.assertEqual(rivals._left({'Cap': 40}, 8, 1), 4)

    def test_the_board_names_who_was_there_for_a_week(self):
        st, A, gid = self.st, self.A, self.gid
        A['Port'][gid]['Stock'] = A['Port'][gid]['Cap']
        rivals.work_pairs(st)
        self.r['Pair'] = None                   # it stops working the pair: watch the chalk age
        ship = rivals.info(self.r)['Ship']
        self.assertIn('The %s bought 8 lots of %s here today.' % (ship, trade.name(gid).lower()), trade.board(st, A))
        st['Day'] += 1
        self.assertIn('The %s bought 8 lots of %s here yesterday.' % (ship, trade.name(gid).lower()), trade.board(st, A))
        st['Day'] += 6
        self.assertTrue(any('7 days ago' in l for l in trade.board(st, A)))
        st['Day'] += 1
        self.assertFalse(any(ship in l for l in trade.board(st, A)), 'after a week the board forgets')

    def test_one_line_a_ship_and_two_ships_say_so_in_chalk(self):
        st, A, gid = self.st, self.A, self.gid
        other = [r for r in st['Rivals'] if rivals.info(r)['Style'] in ('hauler', 'speculator') and r is not self.r][0]
        other['Pair'], other['PairDue'] = list(self.r['Pair']), st['Day'] + 2
        st['Day'] += 6
        rivals.work_pairs(st)
        said = trade.wake_lines(st, A)
        one, two = rivals.info(self.r)['Ship'], rivals.info(other)['Ship']
        self.assertEqual(len([l for l in said if l.startswith('The %s ' % one)]), 1, 'its latest move only')
        chalk = [l for l in said if l.endswith('have both worked this pair this cycle. The board says so in chalk.')]
        self.assertEqual(len(chalk), 1, said)
        self.assertTrue(one in chalk[0] and two in chalk[0], chalk)
        self.assertTrue(all(l.startswith('The ') and l.endswith('.') for l in said), said)
        self.r['Pair'] = other['Pair'] = None
        st['Day'] += 12
        self.assertEqual(len(trade.wake_lines(st, A)), 1, 'a week on, only the chalk of the cycle is left')
        st['Day'] += 18
        self.assertEqual(trade.wake_lines(st, A), [], 'a cycle later the chalk is gone')

    def test_first_pairs_come_from_dexters_table(self):
        self.assertEqual(sorted(map(sorted, rivals.first_pairs('R05'))), [['Dolan', 'Slag'], ['Slag', 'the Pits']])
        st = fresh()
        A, B, gid = pair(st)
        for r in st['Rivals']:
            r['Haunts'] = [A['Id']] if r['Id'] == 'R04' else ['nowhere']     # the Honest Weight haunts Dolan; the table still wins
        run_it(st, A, B, gid, 3)
        self.assertEqual([r['Id'] for r in traders(st)], ['R05'], 'the Good Neighbour works Dolan-Slag first (tradewars.json)')

    def test_working_their_pair_costs_you_once_a_month(self):
        st, A, B, gid = self.st, self.A, self.B, self.gid
        self.r['Attitude'] = 0
        run_it(st, A, B, gid, 1)
        self.assertEqual(self.r['Attitude'], -1)
        self.assertEqual(self.r['Memory'][-1][2], 'you work their pair')
        run_it(st, A, B, gid, 1)
        self.assertEqual(self.r['Attitude'], -1, 'not again the same month')
        st['Day'] += 28
        run_it(st, A, B, gid, 1)
        self.assertEqual(self.r['Attitude'], -2)

    def test_working_their_pair_makes_them_cold_never_an_enemy(self):
        st, A, B, gid = self.st, self.A, self.B, self.gid
        self.r['Attitude'] = -2
        for _ in range(6):
            run_it(st, A, B, gid, 1)
            st['Day'] += 28
        self.assertEqual(self.r['Attitude'], -3, 'the tutorial loop is a pair: trading it must not make an enemy')

    def test_a_rival_on_a_pair_is_there_and_the_dice_are_the_same(self):
        st = self.st
        plain = copy.deepcopy(st)
        for r in plain['Rivals']:
            r.pop('Pair', None)
        rng.init(11)
        rivals.week(plain)
        after_plain = rng.randint(1, 10 ** 6)
        rng.init(11)
        rivals.week(st)
        self.assertEqual(rng.randint(1, 10 ** 6), after_plain, 'a rival on a pair draws what it would have drawn')
        self.assertIn(self.r['At'], (self.A['Id'], self.B['Id']))
        st['Day'] += 7
        was = self.r['At']
        rivals.week(st)
        self.assertNotEqual(self.r['At'], was, 'a week at each end')

    def test_on_a_pair_it_does_not_also_trade_its_haunts(self):
        ship = rivals.info(self.r)['Ship']
        for seed in range(60):
            plain = copy.deepcopy(self.st)
            plain['Rivals'] = [r for r in plain['Rivals'] if r['Id'] == self.r['Id']]
            plain['Rivals'][0].pop('Pair')
            had = len(plain.get('News', []))
            rng.init(seed)
            rivals.week(plain)
            if any(ship in n[1] and 'The price has moved' in n[1] for n in plain.get('News', [])[had:]):
                break
        else:
            self.fail('no seed in 60 where it trades its haunts')
        paired = copy.deepcopy(self.st)
        paired['Rivals'] = [r for r in paired['Rivals'] if r['Id'] == self.r['Id']]
        had = len(paired.get('News', []))
        rng.init(seed)
        rivals.week(paired)
        self.assertFalse(any(ship in n[1] and 'The price has moved' in n[1] for n in paired.get('News', [])[had:]))

    def test_at_most_two_crews_drain_one_port_and_the_board_says_three(self):
        st = self.st
        slag = next(s for s in st['Sector']['Systems'] if s['Name'] == 'Slag')
        pits = next(s for s in st['Sector']['Systems'] if s['Name'] == 'the Pits')
        dolan = next(s for s in st['Sector']['Systems'] if s['Name'] == 'Dolan')
        hauls = [r for r in st['Rivals'] if rivals.info(r)['Style'] in ('hauler', 'speculator')]
        for r in st['Rivals']:
            r.pop('Pair', None)
        g1 = [g for g in trade.GOODS if trade.sells(dolan, g) and trade.buys(slag, g)][0]
        g2 = [g for g in trade.GOODS if trade.sells(pits, g) and trade.buys(slag, g)][0]
        for i, (r, pair) in enumerate(zip(hauls[:3], ([dolan['Id'], slag['Id'], g1], [dolan['Id'], slag['Id'], g1], [pits['Id'], slag['Id'], g2]))):
            r['Pair'], r['PairSince'], r['PairDue'] = pair, i, st['Day']
        self.assertEqual([r['Id'] for r in rivals.crews_at(st, slag['Id'])], [r['Id'] for r in hauls[:3]])
        third = hauls[2]
        self.assertFalse(rivals.drains(st, third, slag['Id']), 'the third crew through Slag drains nothing there')
        self.assertTrue(rivals.drains(st, third, pits['Id']), 'but it is the first at the Pits')
        pits['Port'][g2]['Stock'] = pits['Port'][g2]['Cap']
        room = slag['Port'][g2]['Room']
        rivals.work_pairs(st)
        self.assertLess(pits['Port'][g2]['Stock'], pits['Port'][g2]['Cap'], 'it bought at the Pits')
        st['Day'] += 8
        rivals.work_pairs(st)
        self.assertEqual(slag['Port'][g2]['Room'], room - (16 if g1 == g2 else 0), 'the first two sell at Slag; the third takes nothing')
        self.assertIn('Three crews are working Slag this cycle.', trade.wake_lines(st, slag))
        self.assertFalse(any('crews are working' in l for l in trade.wake_lines(st, dolan)), 'two at Dolan: no line')
        g3 = [g for g in trade.GOODS if trade.sells(slag, g) and trade.buys(pits, g)][0]
        third['Pair'], third['PairDue'], third['PairSells'] = [slag['Id'], pits['Id'], g3], st['Day'], []
        slag['Port'][g3]['Stock'] = stock = slag['Port'][g3]['Cap']
        for r in hauls[:2]:
            r['PairDue'] = st['Day'] + 100
        rivals.work_pairs(st)
        self.assertEqual(slag['Port'][g3]['Stock'], stock, 'nor does it buy there')

    def test_no_new_crew_through_a_port_that_has_two(self):
        st = fresh()
        dolan, slag, gid = pair(st, 'Dolan', 'Slag')
        run_it(st, dolan, slag, gid, 8)
        self.assertEqual(len(traders(st)), 2, 'Dolan-Slag: two crews, so Slag has two')
        pits = next(s for s in st['Sector']['Systems'] if s['Name'] == 'the Pits')
        g2 = [g for g in trade.GOODS if trade.sells(slag, g) and trade.buys(pits, g)][0]
        run_it(st, slag, pits, g2, 12)
        self.assertEqual(rivals.on_pair(st, slag['Id'], pits['Id']), [], 'Slag-the Pits gets none: Slag is full (Gandor 15:00)')
        g3 = [g for g in trade.GOODS if trade.sells(pits, g) and trade.buys(slag, g)][0]
        run_it(st, pits, slag, g3, 12)
        self.assertEqual(rivals.on_pair(st, slag['Id'], pits['Id']), [], 'nor the other way round, Slag at the market end')

    def test_numbers_are_ruled(self):
        self.assertEqual((rivals.PAIR_LOTS, rivals.PAIR_EVERY, rivals.PAIR_LEG, rivals.PAIR_MAX), (8, 4, 8, 2), 'Gandor 13:45, B')


if __name__ == '__main__':
    unittest.main()

"""NetRunner (2026-12-02, Doc's N2 of 14:00): G10 3 freight by the lot and G10 4 the Charter mail contract, with
Shakespeare's scenes G1 (the shipper) and G2 (the postmaster). 200 mk a lot a span, paid when it lands; late, half;
lost, owed back x2; small port 1-2 lots a destination, medium 1-3, large 2-5; whole shipments only. Mail: a Charter
post office, LAW +3, a gunner aboard; one lot kept; 1,500 mk a span, paid at a post office."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import freight, game, rng, sector, ship as shipmod, trade, travel  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


def fresh():
    st = game.load(FIX)
    st['Out'] = []
    st['Ship']['Cargo'] = {}
    st['Marks'] = 100000
    st['Flags'].append('first-payment')
    st['Sub'] = ''
    return st


def named(st, name):
    return next(s for s in st['Sector']['Systems'] if s['Name'] == name)


def gunner(st):
    st['Ship']['Crew'].append({'Name': 'Ada Kell', 'Role': 'Gunner', 'Skill': 'Gunnery', 'Level': 2, 'Pay': 600})


class TheBoard(unittest.TestCase):
    def test_a_shipment_for_every_port_one_span_away_sized_by_this_port(self):
        st = fresh()
        board = freight.offers(st)
        reach = [i for i in sector.reach(st, st['Ship']['Span']) if sector.get(st, i)['Pattern']]
        self.assertEqual(sorted(d for d, _, _ in board), sorted(reach))
        for dest, n, pay in board:
            self.assertTrue(2 <= n <= 5, 'Saltmere is large: 2 to 5 lots')
            self.assertEqual(pay, 200 * n)

    def test_every_size_in_its_range_reaches_both_ends(self):
        st = fresh()
        seen = set()
        for day in range(300):
            st['CallDay'] = day
            seen |= {n for _, n, _ in freight.offers(st)}
        self.assertEqual(seen, {2, 3, 4, 5}, 'a large port: 2 to 5, both ends included')

    def test_small_and_medium_ports(self):
        st = fresh()
        for size, (lo, hi) in (('small', (1, 2)), ('medium', (1, 3))):
            sector.here(st)['Size'] = size
            self.assertTrue(all(lo <= n <= hi for _, n, _ in freight.offers(st)), size)

    def test_the_board_holds_for_the_port_call_and_draws_no_dice(self):
        st = fresh()
        rng.init(5)
        st['CallDay'] = st['Day']
        first = freight.offers(st)
        st['Day'] += 1
        self.assertEqual(freight.offers(st), first, 'waiting a day does not deal a new board')
        self.assertEqual(rng.state()['Draws'], 0)
        st['CallDay'] = st['Day'] + 30
        self.assertNotEqual([n for _, n, _ in freight.offers(st)], [n for _, n, _ in first], 'a new call, a new board')

    def test_take_it_whole_and_it_leaves_the_board(self):
        st = fresh()
        dest, n, pay = freight.offers(st)[0]
        free = trade.free_holds(st)
        freight.take(st, 0)
        self.assertEqual(st['Ship']['Freight'], [{'To': dest, 'Lots': n, 'Pay': pay, 'From': st['At'], 'Late': False}])
        self.assertEqual(trade.free_holds(st), free - n)
        self.assertNotIn(dest, [d for d, _, _ in freight.offers(st)])
        st['Day'] += 7
        freight.on_land(st, sector.here(st))
        self.assertEqual(st['FreightTaken'], [], 'a new call forgets what was taken at the last')

    def test_whole_lots_only(self):
        st = fresh()
        st['Ship']['Cargo'] = {'ore': trade.free_holds(st) - 1}
        board = freight.offers(st)
        big = next(i for i, (_, n, _) in enumerate(board) if n > 1)
        freight.take(st, big)
        self.assertEqual(st['Ship'].get('Freight', []), [])
        self.assertIn('"Whole lots only," says the shipper. You have room for 1.', st['Out'])
        self.assertFalse(any(c == 'freight:%d' % big for _, c in freight.options(st)), 'the option is not offered')


class Delivery(unittest.TestCase):
    def go(self, st, dest_id, late):
        rng.init(1)
        travel.freight.on_depart(st, late)
        st['At'] = dest_id
        st['Out'] = []
        freight.on_land(st, sector.get(st, dest_id))

    def test_paid_when_it_lands(self):
        st = fresh()
        dest, n, pay = freight.offers(st)[0]
        freight.take(st, 0)
        marks = st['Marks']
        self.go(st, dest, 0)
        self.assertEqual(st['Marks'], marks + pay)
        self.assertEqual(st['Ship']['Freight'], [])
        self.assertIn('Freight delivered: %d lot%s, %s.' % (n, '' if n == 1 else 's', freight.core.mk(pay)), st['Out'])

    def test_late_is_half(self):
        st = fresh()
        dest, n, pay = freight.offers(st)[0]
        freight.take(st, 0)
        marks = st['Marks']
        self.go(st, dest, 2)
        self.assertEqual(st['Marks'], marks + pay // 2)
        self.assertTrue(st['Out'][-1].endswith('Late, so half.'))

    def test_somewhere_else_it_stays_aboard(self):
        st = fresh()
        board = freight.offers(st)
        freight.take(st, 0)
        self.go(st, board[1][0], 0)
        self.assertEqual(len(st['Ship']['Freight']), 1)

    def test_a_real_span_carries_it(self):
        st = fresh()
        dest, n, pay = freight.offers(st)[0]
        freight.take(st, 0)
        rng.init(3)
        st['Ship']['Fuel'] = 5
        travel.depart(st, dest)
        for _ in range(6):
            if st['Screen'] == 'port':
                break
            game.command(st, next(c for _, c in game.options(st)))
        self.assertEqual(st['Ship'].get('Freight'), [], 'delivered on landing')

    def test_lost_is_owed_back_double(self):
        st = fresh()
        dest, n, pay = freight.offers(st)[0]
        freight.take(st, 0)
        marks = st['Marks']
        shipmod.towed(st)
        self.assertEqual(st['Ship']['Freight'], [])
        self.assertLessEqual(st['Marks'], marks - 2 * pay)
        self.assertTrue(any('The freight went with it.' in l for l in st['Out']))


class Mail(unittest.TestCase):
    def at_anchorhold(self):
        st = fresh()
        st['At'] = named(st, 'Anchorhold')['Id']
        return st

    def test_only_at_a_post_office(self):
        st = fresh()
        self.assertNotIn('scene:post:g2', [c for _, c in game.options(st)], 'Saltmere is not the Charter')
        self.assertIn("scene:shipper:g1", [c for _, c in game.options(st)])
        st = self.at_anchorhold()
        self.assertIn('scene:post:g2', [c for _, c in game.options(st)])
        self.assertEqual({s['Name'] for s in st['Sector']['Systems'] if freight.post_office(s)}, {'Anchorhold', 'Hollowell', 'Orrery', 'Lastlight'})

    def test_below_law_three_she_sends_you_away(self):
        st = self.at_anchorhold()
        gunner(st)
        game.command(st, 'scene:post:g2')
        said = game.body(st)
        self.assertIn('"Come back when the Charter knows your name. Kindly."', said)
        self.assertEqual([c for _, c in game.options(st)], ['pick:0'])
        self.assertEqual([t for t, _ in game.options(st)], ['Leave.'])

    def test_the_law_is_checked_in_the_code_too(self):
        st = self.at_anchorhold()
        gunner(st)
        freight.sign(st)
        self.assertFalse(st.get('MailContract'), 'LAW 0')
        st['Law'] = 3
        freight.sign(st)
        self.assertTrue(st.get('MailContract'))

    def test_no_gunner_no_contract(self):
        st = self.at_anchorhold()
        st['Law'] = 3
        game.command(st, 'scene:post:g2')
        self.assertEqual([t for t, _ in game.options(st)], ['"Not yet."'])

    def test_sign_fly_and_be_paid_at_a_post_office(self):
        st = self.at_anchorhold()
        st['Law'] = 3
        gunner(st)
        free = trade.free_holds(st)
        game.command(st, 'scene:post:g2')
        self.assertEqual(game.options(st)[0][0], 'Sign the contract.')
        game.command(st, 'pick:0')
        self.assertTrue(st['MailContract'])
        self.assertEqual(trade.free_holds(st), free - 1, 'one lot kept')
        freight.on_depart(st, 0)
        st['At'] = named(st, 'Saltmere')['Id']
        marks = st['Marks']
        freight.on_land(st, sector.here(st))
        self.assertEqual(st['Marks'], marks, 'Saltmere has no post office')
        freight.on_depart(st, 3)
        st['At'] = named(st, 'Anchorhold')['Id']
        freight.on_land(st, sector.here(st))
        self.assertEqual(st['Marks'], marks + 3000, 'two spans, late or not')
        self.assertIn('Charter mail, 2 spans: 3,000 mk.', st['Out'])
        freight.on_depart(st, 0)
        marks = st['Marks']
        game.command(st, 'sub:freight')
        game.command(st, 'mailend')
        self.assertIsNone(st['MailContract'])
        self.assertEqual(st['Marks'], marks + 1500, 'closing pays what is owed')
        self.assertEqual(trade.free_holds(st), free)


class TheShipper(unittest.TestCase):
    def test_the_scene_counts_your_hold_and_takes_you_to_the_board(self):
        st = fresh()
        game.command(st, 'scene:shipper:g1')
        self.assertIn('%s> The log has room in the hold for %d, Captain. The log has the board.' % (st['Ship']['Name'], trade.free_holds(st)), game.body(st))
        game.command(st, 'pick:0')
        self.assertEqual((st['Screen'], st['Sub']), ('port', 'freight'))
        self.assertTrue(any(c.startswith('freight:') for _, c in game.options(st)))
        self.assertTrue(any(l.startswith("THE SHIPPER'S BOARD") for l in game.body(st)))
        game.command(st, 'freight:0')
        self.assertEqual(len(st['Ship']['Freight']), 1)


if __name__ == '__main__':
    unittest.main()

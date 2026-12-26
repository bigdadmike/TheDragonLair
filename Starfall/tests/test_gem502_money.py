"""GEM-502 (NetRunner, from Duet's 0.15.6 review M-01, M-02, M-03, C1): the sell-first haggle loop makes no money, a
refused ship trade changes nothing, an accepted one carries everything aboard, and a paid-off ship is not billed for
the months she owed nothing."""
import copy
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import core, game, sector, ship as shipmod, trade  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


def load():
    return game.load(FIX)


class HaggleSellFirst(unittest.TestCase):
    def test_sell_first_then_buy_back_ten_times_ends_no_richer(self):
        for pct in (5, 15, 20):
            st = load()
            here = sector.here(st)
            gid = next(g for g in here['Port'] if sector.pattern(here['Pattern'])['Sells'].get(g) is not None
                       and sector.pattern(here['Pattern'])['Buys'].get(g) is not None)
            st['Ship']['Cargo'] = {gid: 4}
            st['Marks'] = 500000
            st['Haggle'] = {gid: pct}
            st['HaggleWay'] = {}
            start = st['Marks']
            for _ in range(10):
                game.command(st, 'sell:%s:1' % gid)
                game.command(st, 'buy:%s:1' % gid)
            self.assertEqual(st.get('HaggleWay', {}).get(gid), 'sell')
            self.assertLessEqual(st['Marks'], start, (gid, pct))
            self.assertEqual(st['Ship']['Cargo'].get(gid), 4)

    def test_a_sell_haggle_still_pays_on_the_sale_itself(self):
        st = load()
        here = sector.here(st)
        gid = next(iter(here['Port']))
        st['HaggleWay'] = {}
        st['Haggle'] = {gid: 0}
        plain = trade.sell_price(st, here, gid)
        st['Haggle'] = {gid: 15}
        self.assertGreater(trade.sell_price(st, here, gid), plain)


class ShipTrades(unittest.TestCase):
    def yard(self):
        st = load()
        y = next(s for s in st['Sector']['Systems'] if s.get('Yard'))
        st['At'], st['Sub'] = y['Id'], ''
        st['Marks'] = 5000000
        return st

    def other_hulls(self, st):
        return [h for h in shipmod.hulls() if h['Id'] != st['Ship']['Hull']]

    def test_a_refused_trade_changes_nothing(self):
        st = self.yard()
        st['Tech'] = {'Done': ['racks', 'racks2', 'drill'], 'Fit': [], 'Project': None}
        small = min(self.other_hulls(st), key=lambda h: h['CargoLots'])
        st['Ship']['Holds'] = 200
        st['Ship']['Cargo'] = {next(iter(sector.here(st)['Port'])): small['CargoLots'] + 5}
        trade.used_holds(st)                                      # (reading the hold may add an empty list; not a change)
        before = copy.deepcopy(st['Ship'])
        marks = st['Marks']
        for _ in range(5):
            game._port_act(st, 'hull:%s' % small['Id'])
        self.assertEqual(st['Ship'], before)                      # same hold, same everything, five clicks later
        self.assertEqual(st['Marks'], marks)
        self.assertTrue(any('will not fit' in l for l in st['Out']))

    def test_too_many_crew_is_refused_and_says_so(self):
        st = self.yard()
        small = min(self.other_hulls(st), key=lambda h: h['Cabins'])
        st['Ship']['Cargo'] = {}
        st['Ship']['Sealed'] = 0
        st['Ship']['Crew'] = [dict(st['Ship']['Crew'][0], Name='Hand %d' % i) if st['Ship']['Crew'] else {'Name': 'Hand %d' % i} for i in range(small['Cabins'] + 2)]
        before = st['Ship']['Hull']
        game._port_act(st, 'hull:%s' % small['Id'])
        self.assertEqual(st['Ship']['Hull'], before)
        self.assertTrue(any('berths for' in l for l in st['Out']), st['Out'])

    def test_an_accepted_trade_carries_everything_aboard(self):
        st = self.yard()
        big = max(self.other_hulls(st), key=lambda h: h['CargoLots'])
        ship = st['Ship']
        ship['Cargo'] = {next(iter(sector.here(st)['Port'])): 2}
        ship.update({'Spec': [{'Id': 'raremetals', 'Lots': 2, 'Paid': 20000}], 'Settlers': 20, 'Spares': 9, 'Bench': True,
                     'FuelQ': 2, 'Missiles': 3, 'Loads': ['missile'], 'Freight': [{'Lots': 1, 'To': 'S01', 'Pay': 900, 'Due': 99}]})
        keep = {k: copy.deepcopy(ship[k]) for k in ('Cargo', 'Spec', 'Settlers', 'Spares', 'Bench', 'FuelQ', 'Missiles', 'Freight', 'Crew')}          # (0.15.7: Loads as the game keeps them, a list, one a turret)
        game._port_act(st, 'hull:%s' % big['Id'])
        new = st['Ship']
        self.assertEqual(new['Hull'], big['Id'], st['Out'])
        for k, v in keep.items():
            self.assertEqual(new.get(k), v, k)
        self.assertNotIn('Systems', [k for k in new if k == 'Systems' and new[k] is ship.get('Systems')])
        self.assertIn('missile', new['Loads'])
        self.assertEqual(new['Holds'], big['CargoLots'] - 1)      # the bench took its lot in the new hold


class PaidOffShip(unittest.TestCase):
    def test_new_paper_on_day_600_is_billed_one_month_only(self):
        every = core.data()['Paper']['Every']
        st = load()
        st['Sub'] = ''
        st['Ship']['Balance'] = 0                                 # paid off on about day 300
        st['Due'] = 308
        st['Day'] = st['Cycle'] = 600
        st['Cycle'] += every
        st['Marks'] = 20000
        game.command(st, 'sub:sheet')                             # any command at all while nothing is owing
        self.assertGreaterEqual(st['Due'], 600 + every)
        st['Ship']['Balance'] = 300000                            # new paper today (a hull, a tug bill, wages short)
        st['Ship']['Payment'] = 6000
        st['Ship']['Missed'] = 0
        falls = int(st.get('PaperFalls', 0))
        st['Day'] = 601
        st['Out'] = []
        shipmod.month_end(st)
        self.assertEqual(int(st.get('PaperFalls', 0)), falls)     # nothing falls due the day after
        self.assertEqual(st['Ship']['Missed'], 0)
        st['Day'] = st['Due'] + 1
        shipmod.month_end(st)
        self.assertEqual(int(st.get('PaperFalls', 0)), falls + 1)  # and a month on, one payment, not eleven
        self.assertEqual(st['Ship']['Missed'], 0)

    def test_a_ship_with_paper_keeps_her_due_day(self):
        st = load()
        st['Sub'] = ''
        due = st['Due']
        self.assertGreater(st['Ship']['Balance'], 0)
        game.command(st, 'sub:sheet')
        self.assertEqual(st['Due'], due)


if __name__ == '__main__':
    unittest.main()

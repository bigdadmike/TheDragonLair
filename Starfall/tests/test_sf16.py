"""SF-16 (Doc, owner 12-02 09:17 "really look at your backlog"; BACKLOG-Starfall #10): specialty lots bought, carried, sold,
and their risks, as filed in data/trade.json Specialty."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import game, rng, sector, specialty, trade  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


def at(st, name):
    st['At'] = next(s['Id'] for s in st['Sector']['Systems'] if s['Name'] == name)
    return sector.here(st)


def fresh(marks=60000, name='Vantage'):
    st = game.load(FIX)
    st['Out'] = []
    st['Marks'] = marks
    st['Ship']['Cargo'] = {}
    st['Ship']['Sealed'] = 0
    st['Ship']['Spec'] = []
    return st, at(st, name)


def no_steward(st):
    st['Ship']['Crew'] = [c for c in st['Ship']['Crew'] if c['Role'] != 'Steward']


class BuyFlySell(unittest.TestCase):
    def test_luxuries_at_vantage_sell_half_again_at_ironholt(self):
        st, here = fresh()
        self.assertIn('sbuy:luxuries', [c for _, c in specialty.options(st, here)])
        self.assertTrue(specialty.buy(st, here, 'luxuries'))
        self.assertEqual(st['Marks'], 52000)
        self.assertFalse(specialty.can_buy(st, here, 'luxuries'))         # one a visit
        self.assertEqual(trade.used_holds(st), 1)
        here = at(st, 'Ironholt')
        self.assertTrue(specialty.sell(st, here, 'luxuries'))
        self.assertEqual(st['Marks'], 64000)
        self.assertEqual(trade.used_holds(st), 0)

    def test_the_status_line_and_the_port_count_specialty_lots(self):
        st, here = fresh()
        specialty.buy(st, here, 'luxuries')
        hold = dict(game.status(st)).get('Hold') if hasattr(game, 'status') else None
        if hold is not None:
            self.assertTrue(hold.startswith('1/'))
        self.assertEqual(trade.free_holds(st), st['Ship']['Holds'] - 1)

    def test_no_room_no_sale(self):
        st, here = fresh()
        st['Ship']['Cargo'] = {'ore': st['Ship']['Holds']}
        self.assertFalse(specialty.can_buy(st, here, 'luxuries'))
        self.assertFalse(specialty.buy(st, here, 'luxuries'))

    def test_two_data_half_lots_take_one_hold(self):
        st, here = fresh(name='Vellum')
        specialty.lots(st).extend([{'Id': 'data', 'Day': st['Day'], 'Paid': 1, 'Short': False}] * 2)
        self.assertEqual(specialty.room_used(st), 1)

    def test_nobody_buys_at_the_source(self):
        st, here = fresh()
        specialty.buy(st, here, 'luxuries')
        self.assertIsNone(specialty.price_sell(here, specialty.lots(st)[0]))


class Risks(unittest.TestCase):
    def test_data_goes_stale_after_28_days(self):
        st, here = fresh(name='Tessal')
        specialty.lots(st).append({'Id': 'data', 'Day': st['Day'] - 29, 'Paid': 1, 'Short': False})
        specialty.on_land(st)
        self.assertEqual(specialty.lots(st), [])
        self.assertIn('stale', '\n'.join(st['Out']))

    def test_live_cargo_needs_a_steward(self):
        st, here = fresh(name='Tessal')
        lot = {'Id': 'livecargo', 'Day': st['Day'], 'Paid': 1, 'Short': False}
        specialty.lots(st).extend([dict(lot), dict(lot)])
        if any(c['Role'] == 'Steward' for c in st['Ship']['Crew']):
            specialty.on_land(st)
            self.assertEqual(len(specialty.lots(st)), 2)
        no_steward(st)
        specialty.on_land(st)
        self.assertEqual(len(specialty.lots(st)), 1)

    def test_arms_customs_only_where_halden_holds(self):
        st, here = fresh(name='Ironholt')                               # Vale world: customs never look
        specialty.lots(st).append({'Id': 'arms', 'Day': st['Day'], 'Paid': 1, 'Short': False})
        specialty.on_land(st)
        self.assertEqual(len(specialty.lots(st)), 1)
        self.assertNotIn('customs on the arms', '\n'.join(st['Out']))
        at(st, 'Tessal')                                                # Halden: someone always rolls
        seized = 0
        for seed in range(30):
            st['Out'] = []
            st['Ship']['Spec'] = [{'Id': 'arms', 'Day': st['Day'], 'Paid': 1, 'Short': False}]
            rep = st['Rep'].get('HA', 0)
            rng.init(seed)
            specialty.on_land(st)
            self.assertIn('customs on the arms', '\n'.join(st['Out']))
            if not specialty.lots(st):
                seized += 1
                self.assertEqual(st['Rep']['HA'], rep - 2)
                self.assertIn('CUSTOMS at Tessal', '\n'.join(st['Out']))
        self.assertGreater(seized, 0)

    def test_sealed_relics_pass_unsealed_are_looked_at(self):
        st, here = fresh(name='Tessal')
        specialty.lots(st).append({'Id': 'relics', 'Day': st['Day'], 'Paid': 1, 'Short': False, 'Seal': True})
        specialty.on_land(st)
        self.assertNotIn('customs on the relics', '\n'.join(st['Out']))
        st['Ship']['Spec'][0]['Seal'] = False
        specialty.on_land(st)
        self.assertIn('customs on the relics', '\n'.join(st['Out']))

    def test_short_weight_sells_thirty_percent_under(self):
        st, here = fresh(name='Tessal')
        lot = {'Id': 'raremetals', 'Day': st['Day'], 'Paid': 1, 'Short': False}
        full = specialty.price_sell(here, lot)
        if full is None:
            self.skipTest('no buyer for rare metals at Tessal')
        lot['Short'] = True
        self.assertEqual(specialty.price_sell(here, lot), full * 70 // 100)

    def test_every_good_has_a_source_on_the_map(self):
        st, _ = fresh()
        names = {s['Name'] for s in st['Sector']['Systems']}
        for gid in specialty.table():
            hits = [s for s in st['Sector']['Systems'] if specialty.at_source(s, gid)]
            self.assertTrue(hits, '%s has no source world on this map (%s)' % (gid, sorted(names)[:3]))


class Gandor0936(unittest.TestCase):
    def test_the_risk_is_on_the_chart_before_you_go(self):
        st, _ = fresh()
        st['Ship']['Spec'] = [{'Id': 'luxuries', 'Day': st['Day'], 'Paid': 1, 'Short': False}]
        scut = next(s for s in st['Sector']['Systems'] if s['Name'] == 'Scuttle')
        self.assertIn('one lot of luxuries in 6 walks off the dock', specialty.warn(st, scut))
        self.assertEqual(specialty.warn(st, at(st, 'Tessal')), '')

    def test_data_at_a_sarai_port_is_asked_about_never_seized(self):
        lost = 0
        for seed in range(30):
            st, here = fresh(name='Lanternfall')
            st['Ship']['Spec'] = [{'Id': 'data', 'Day': st['Day'], 'Paid': 1, 'Short': False}]
            rep = st['Rep'].get('SA', 0)
            rng.init(seed)
            specialty.on_land(st)
            self.assertEqual(len(specialty.lots(st)), 1)
            self.assertIn('Sarai patrol', '\n'.join(st['Out']))
            lost += st['Rep'].get('SA', 0) < rep
        self.assertGreater(lost, 0)


class NetRunner0954(unittest.TestCase):
    def test_a_sealed_relic_is_never_seized_with_an_unsealed_one(self):
        kept = 0
        for seed in range(40):
            st, here = fresh(name='Tessal')
            st['Ship']['Spec'] = [{'Id': 'relics', 'Day': st['Day'], 'Paid': 1, 'Short': False, 'Seal': True},
                                  {'Id': 'relics', 'Day': st['Day'], 'Paid': 1, 'Short': False}]
            rng.init(seed)
            specialty.on_land(st)
            self.assertIn({'Id': 'relics', 'Day': st['Day'], 'Paid': 1, 'Short': False, 'Seal': True}, specialty.lots(st))
            if len(specialty.lots(st)) == 1:
                kept += 1
                self.assertIn('1 lot of relics seized', '\n'.join(st['Out']))
        self.assertGreater(kept, 0)


class InTheGame(unittest.TestCase):
    def test_exchange_replies_buy_and_sell_through_the_port(self):
        st, here = fresh()
        st['Screen'], st['Sub'] = 'port', 'trade'
        st['Out'] = []
        game.command(st, 'sbuy:luxuries')
        self.assertTrue(any(l['Id'] == 'luxuries' for l in specialty.lots(st)))
        self.assertIn('Bought a lot of luxuries', '\n'.join(st['Out']))


if __name__ == '__main__':
    unittest.main()

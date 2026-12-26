"""NetRunner (2026-12-02): Gandor GM-DESIGN s19, STILLWORT. 12,000 a half-lot from Lowlane; Halden markets +40 taxed 20%,
Vellum and the Sarai depot +60, havens +80; the Free Exchange refuses it; never at the tutorial ports; seized in the
Compact (DC 18, Compact -5, held 14 days, twice and wanted); grey at Law 4+ elsewhere (DC 14); one lot in four goes grey a
span without a climate hold (the cold store, or an empty ice berth a lot)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import game, law, rng, specialty, trade  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


def table(at='Lowlane', lots=1):
    st = game.load(FIX)
    st['Out'] = []
    n = {s['Name']: s for s in st['Sector']['Systems']}
    st['At'] = n[at]['Id']
    st['Ship']['Spec'] = [{'Id': 'stillwort', 'Day': 16, 'Paid': 12000, 'Short': False} for _ in range(lots)]
    return st, n


class Dice:
    def __init__(self, *rolls):
        self.rolls = list(rolls)

    def __enter__(self):
        self.real = rng.randint
        rng.randint = lambda a, b: self.rolls.pop(0) if self.rolls else b

    def __exit__(self, *a):
        rng.randint = self.real


class Where(unittest.TestCase):
    def test_the_good(self):
        g = specialty.good('stillwort')
        self.assertEqual((g['Buy'], g['LotSize'], g['Source']), (12000, 0.5, ['Lowlane']))

    def test_who_buys_and_for_what(self):
        st, n = table()
        lot = st['Ship']['Spec'][0]
        self.assertEqual(specialty.price_sell(n['Vantage'], lot), 12000 * 140 // 100 * 80 // 100, 'Halden +40, then the 20% tax')
        self.assertEqual(specialty.price_sell(n['Vellum'], lot), 19200)
        self.assertEqual(specialty.price_sell(n['Lanternfall'], lot), 19200)
        self.assertEqual(specialty.price_sell(n['Blacktide'], lot), 21600)
        for name in ('Scuttle', 'Saltmere', 'Kettle', 'Anchorhold', 'Ironholt', 'Lowlane', 'Dolan'):
            self.assertIsNone(specialty.price_sell(n[name], lot), name)

    def test_never_at_the_tutorial_ports(self):
        st, n = table('Saltmere')
        st['Sub'] = 'trade'
        self.assertFalse([l for l in game.body(st) if 'tillwort' in l and 'carry' not in l and 'Your specialty' not in l])

    def test_the_free_exchange_says_why(self):
        st, n = table('Scuttle')
        self.assertTrue(any('the Free Exchange will not take it' in l for l in specialty.board(st, n['Scuttle'])))

    def test_half_a_lot_of_hold(self):
        st, n = table(lots=2)
        self.assertEqual(specialty.room_used(st), 1)


class Customs(unittest.TestCase):
    def land(self, name, roll):
        st, n = table(name, 2)
        st['Ship']['Ice'] = 99                                 # no spoiling in these tests
        with Dice(roll):
            specialty.on_land(st)
        return st

    def test_the_compact_seizes_holds_and_marks_you(self):
        st = self.land('Ironholt', 1)
        self.assertEqual(st['Ship']['Spec'], [])
        self.assertEqual(st['Rep'].get('VA'), -5)
        self.assertEqual(st['Day'], 30, 'held 14 days')

    def test_twice_and_you_are_wanted(self):
        st, n = table('Ironholt', 1)
        st['Ship']['Ice'] = 99
        lw = law.law(st)
        with Dice(1):
            specialty.on_land(st)
        self.assertEqual(law.law(st), lw)
        st['Ship']['Spec'] = [{'Id': 'stillwort', 'Day': 16, 'Paid': 12000, 'Short': False}]
        with Dice(1):
            specialty.on_land(st)
        self.assertEqual(law.law(st), lw - 3)

    def test_a_pass_keeps_it(self):
        st = self.land('Ironholt', 20)
        self.assertEqual(len(st['Ship']['Spec']), 2)

    def test_grey_at_law_4_elsewhere_and_dc_14(self):
        st, n = table()
        self.assertEqual(specialty.customs_for(st, n['Vellum'], 'stillwort')['Dc'], 14)
        self.assertIsNone(specialty.customs_for(st, n['Pale'], 'stillwort'), 'law 3')
        self.assertIsNone(specialty.customs_for(st, n['Vantage'], 'stillwort'), 'Halden licenses it')
        self.assertEqual(specialty.customs_for(st, n['Redoubt'], 'stillwort')['Dc'], 18, 'the Compact at any law')

    def test_the_chart_says_it_first(self):
        st, n = table()
        self.assertIn('customs look at the stillwort (DC', specialty.warn(st, n['Ironholt']))


class Spoiling(unittest.TestCase):
    def test_one_in_four_goes_grey(self):
        st, n = table(lots=3)
        st['Ship']['Ice'], st['BookedIce'] = 0, 0
        with Dice(1, 2, 1):
            specialty._spoil_warm(st)
        self.assertEqual(len(st['Ship']['Spec']), 1)
        self.assertTrue(any('went grey' in l for l in st['Out']))

    def test_an_empty_ice_berth_keeps_a_lot(self):
        st, n = table(lots=3)
        st['Ship']['Ice'], st['BookedIce'] = 3, 1
        with Dice(1, 1, 1):
            specialty._spoil_warm(st)
        self.assertEqual(len(st['Ship']['Spec']), 2, 'two empty berths keep two')

    def test_the_cold_store_keeps_them_all(self):
        st, n = table(lots=3)
        st['Ship']['Ice'] = 0
        st.setdefault('Tech', {}).setdefault('Done', []).append('cold')
        with Dice(1, 1, 1):
            specialty._spoil_warm(st)
        self.assertEqual(len(st['Ship']['Spec']), 3)


if __name__ == '__main__':
    unittest.main()

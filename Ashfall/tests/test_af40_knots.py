"""AF-40 rule 6 (Gandor, RULINGS-S17 addendum AF-40): the Knot table built from the map holds the rule."""
import json, os, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..')
sys.path[:0] = [ROOT, os.path.join(ROOT, 'tools')]
import build_knots                                       # noqa: E402
from ashfall import seams                                # noqa: E402


def shipped():
    with open(os.path.join(ROOT, 'data', 'knots.json'), encoding='utf-8') as f:
        return json.load(f)['Knots']


class KnotRuleTests(unittest.TestCase):
    def test_every_late_region_has_exactly_one_knot(self):
        late = []
        for f in os.listdir(os.path.join(ROOT, 'data', 'modules')):
            with open(os.path.join(ROOT, 'data', 'modules', f), encoding='utf-8') as h:
                lv = str(json.load(h).get('Levels', ''))
            if lv and int(lv.split('-')[0]) >= 6:
                late.append(f[:-5])
        regions = [k['Region'] for k in shipped()]
        self.assertEqual(sorted(regions), sorted(late))
        self.assertEqual(len(regions), len(set(regions)))

    def test_no_town_or_place_is_cinder_hollow(self):
        for k in shipped():
            self.assertNotIn('Cinder Hollow', (k['Town'], k['Place']))
            self.assertNotIn('Cinder Hollow', k['Places'])

    def test_hinge_opens_first(self):
        st = {'Seed': 3}
        out = []
        for w in range(40):
            out += seams.week_tick(st, w, 9, shipped())
        first = [l for l in out if l.startswith('NEWS: a Seam opened')][0]
        self.assertIn('Hinge', first)

    def test_the_build_is_the_same_twice_and_matches_the_shipped_file(self):
        a, b = build_knots.build(), build_knots.build()
        self.assertEqual(a, b)
        self.assertEqual(a['Knots'], shipped())

    def test_no_gate_town_puts_the_rise_on_the_bill(self):
        st = {'Seed': 3}
        for w in range(40):
            seams.week_tick(st, w, 9, shipped())
        e = seams.effects(st)
        self.assertEqual(e['FoodPct'], {})
        self.assertEqual(e['BillPct'], seams.FOOD_PCT)

    def test_the_words_read(self):
        st = {'Seed': 3}
        out = []
        for w in range(80):
            out += seams.week_tick(st, w, 9, shipped())
        for l in out:
            self.assertNotIn('the the', l.lower())
            self.assertNotIn('knot-', l)



class BillTests(unittest.TestCase):
    def test_the_bill_rises_with_an_open_seam_past_clock_2(self):
        from ashfall import bill
        party = [{'Name': 'A'}, {'Name': 'B'}, {'Name': 'C'}, {'Name': 'D'}]
        st = {'Seed': 3, 'Party': party}
        base = bill.a_week(st)
        for w in range(40):
            seams.week_tick(st, w, 9, shipped())
        self.assertEqual(seams.effects(st)['BillPct'], 20)
        self.assertEqual(bill.a_week(st), int(round(base * 1.1)))
        self.assertGreater(bill.a_week(st), base)


if __name__ == '__main__':
    unittest.main()

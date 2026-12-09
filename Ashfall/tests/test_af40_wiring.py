"""AF-40 wiring (NetRunner): one day-turn helper; every seventh day the Seams take their week; their news joins the
command's lines; with no Knots authored (data\\knots.json empty) nothing opens and nothing changes."""
import json, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from ashfall import game, rules, seams

KNOTS = [{'Id': 'K%d' % i, 'Town': 'Town%d' % i, 'Line': 'Line%d' % (i % 2), 'Place': 'Place%d' % i} for i in range(5)]


_tune = rules.tune


def setUpModule():                                       # these tests run with the Seams on; the rest of the suite does not
    rules.tune = lambda g, k, d: True if (g, k) == ('Seams', 'On') else _tune(g, k, d)


def tearDownModule():
    rules.tune = _tune


def fresh():
    st = {'Day': 1, 'Seed': 7, 'Party': [{'Level': 7}]}
    return st


class WiringTests(unittest.TestCase):
    def test_no_knots_means_nothing_opens(self):
        was = game.knots
        game.knots = lambda: []
        try:
            st = fresh()
            for _ in range(7 * 40):
                game.new_day(st)
        finally:
            game.knots = was
        self.assertEqual(st['Day'], 1 + 7 * 40)
        self.assertEqual(seams.ensure(st)['Open'], [])
        self.assertEqual(st.get('DayNews', []), [])

    def test_with_knots_a_seam_opens_at_level_7_and_says_so(self):
        was = game.knots
        game.knots = lambda: KNOTS
        try:
            st = fresh()
            for _ in range(7 * 20):
                game.new_day(st)
        finally:
            game.knots = was
        self.assertTrue(seams.ensure(st)['Open'] or seams.ensure(st)['Comers'])
        self.assertTrue(any('SEAM' in l for l in st['DayNews']))

    def test_below_level_7_nothing_opens(self):
        was = game.knots
        game.knots = lambda: KNOTS
        try:
            st = fresh(); st['Party'] = [{'Level': 6}]
            for _ in range(7 * 20):
                game.new_day(st)
        finally:
            game.knots = was
        self.assertEqual(seams.ensure(st)['Open'], [])

    def test_the_state_still_saves_as_json(self):
        st = fresh()
        game.knots, was = (lambda: KNOTS), game.knots
        try:
            for _ in range(7 * 20):
                game.new_day(st)
        finally:
            game.knots = was
        json.loads(json.dumps(st))

    def test_switched_off_nothing_happens(self):          # Gandor 12-09 11:37: the game ships with the Seams ON; OFF must still mean off
        rules.tune = lambda g, k, d: False if (g, k) == ('Seams', 'On') else _tune(g, k, d)
        try:
            game.knots, was = (lambda: KNOTS), game.knots
            st = fresh()
            for _ in range(7 * 20):
                game.new_day(st)
        finally:
            game.knots = was
            rules.tune = lambda g, k, d: True if (g, k) == ('Seams', 'On') else _tune(g, k, d)
        self.assertNotIn('Seams', st)

    def test_the_shipped_knot_table_loads(self):
        self.assertIsInstance(game.knots(), list)


if __name__ == '__main__':
    unittest.main()

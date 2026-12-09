"""AF-40 step (1)-(3) rules as a module (NetRunner WIP): the opener, the clock's marks, the closings, the effects."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from ashfall import seams

KNOTS = [{'Id': 'K%d' % i, 'Town': 'Town%d' % i, 'Line': 'Line%d' % (i % 2), 'Place': 'Place%d' % i} for i in range(5)]


def year(st, level=7, weeks=60, act=None):
    lines = []
    for w in range(weeks):
        lines += seams.week_tick(st, w, level, KNOTS)
        if act:
            act(st, w)
    return lines


class Seams(unittest.TestCase):
    def test_none_before_level_7(self):
        st = {'Seed': 1}
        self.assertEqual(year(st, level=6), [])
        self.assertEqual(st['Seams']['Open'], [])

    def test_cadence_warning_and_three_at_most(self):
        for seed in range(30):
            st = {'Seed': seed}
            opened = []
            for w in range(80):
                for l in seams.week_tick(st, w, 7, KNOTS):
                    if l.startswith('NEWS'):
                        opened.append(w)
                self.assertLessEqual(len(st['Seams']['Open']), 3)
            gaps = [b - a for a, b in zip(opened, opened[1:])]
            self.assertTrue(opened and 6 <= opened[0] <= 10, (seed, opened))
            self.assertTrue(all(g >= 6 for g in gaps), (seed, gaps))

    def test_the_clock_and_its_three_marks(self):
        st = {'Seed': 3}
        lines = year(st, weeks=40)
        first = st['Seams']['Open'][0]
        self.assertEqual(first['Clock'], 6)
        for mark in ('clock 2', 'clock 4', 'clock 6'):
            self.assertTrue(any(mark in l and first['Knot'] in l for l in lines), mark)
        e = seams.effects(st)
        self.assertIn(first['Town'], e['FoodPct'])
        self.assertIn(first['Line'], e['DarkLines'])
        self.assertIn(first['Place'], e['ComerPlaces'])
        self.assertEqual(e['PayCutPct'], min(50, 10 * len(st['Seams']['Comers'])))

    def test_closing_costs(self):
        st = {'Seed': 4}
        year(st, weeks=12)
        sid = st['Seams']['Open'][0]['Id']
        self.assertEqual(seams.close(st, sid, 'hold')[0], 0)
        self.assertEqual(len(st['Seams']['Open']), 1)
        knot = st['Seams']['Open'][0]['Knot']
        self.assertEqual(seams.close(st, sid, 'line')[0], 0)
        self.assertIn(knot, st['Seams']['Burned'])
        self.assertEqual(seams.effects(st)['BurnedBvAWeek'], 1)
        year(st, weeks=40)
        other = st['Seams']['Open'][0]['Id']
        self.assertEqual(seams.close(st, other, 'price')[0], 40)
        self.assertNotIn(knot, [x['Knot'] for x in st['Seams']['Open']], 'a burned Knot never opens again')

    def test_same_seed_same_year(self):
        a, b = {'Seed': 9}, {'Seed': 9}
        self.assertEqual(year(a), year(b))


if __name__ == '__main__':
    unittest.main()

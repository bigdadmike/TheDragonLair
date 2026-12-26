"""NetRunner (2026-12-02): GM-DESIGN s5.4, enemies scale to the highest of the day's band, the Unit Rating and the Trade
Rating: F a lone Wasp, E a Wasp pair, D a lowlane Tern, C an armed Skua, B a hull the match of yours with a wing, A the
Red Wake raider and its wing. Danger 4-5 one step up."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import commissions, game, rng, sector, shipfight, travel  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


def fresh(day=16, unit=0):
    st = game.load(FIX)
    st['Out'] = []
    st['Day'] = day
    st['Unit'] = unit
    rng.init(5)
    return st


class TheLadder(unittest.TestCase):
    def test_the_days(self):
        self.assertEqual([shipfight.band(fresh(d)) for d in (16, 27, 28, 83, 84, 167, 168, 335, 336, 900)], [0, 0, 1, 1, 2, 2, 3, 3, 4, 4])

    def test_the_unit_rating_counts_when_it_is_higher(self):
        per = commissions.rules()['PerThree']
        self.assertEqual(shipfight.band(fresh(16, 2 * per)), 1, 'rating D on day 16: capped one step above the day (Gandor 17:05)')
        self.assertEqual(shipfight.band(fresh(100, 2 * per)), 2, 'D on day 100 meets D: inside the cap')
        self.assertEqual(shipfight.band(fresh(200, per)), 3, 'the day is higher')
        self.assertEqual(shipfight.band(fresh(16, 99 * per)), 1)
        self.assertEqual(shipfight.band(fresh(400, 99 * per)), 5, 'A after day 336')

    def test_kinds_and_danger(self):
        calm, wild = {'Danger': 0}, {'Danger': 4}
        self.assertEqual([shipfight.pirate_kind(fresh(d), calm) for d in (16, 28, 84, 168, 336)], ['wasp', 'wasps', 'raider', 'corsair', 'even'])
        self.assertEqual([shipfight.pirate_kind(fresh(d), wild) for d in (16, 28, 84, 168, 336)], ['wasps', 'raider', 'corsair', 'even', 'wake'])
        self.assertEqual(shipfight.pirate_kind(fresh(16, 99 * commissions.rules()['PerThree']), wild), 'wasps', 'danger inside the same cap')
        self.assertEqual(shipfight.pirate_kind(fresh(400, 99 * commissions.rules()['PerThree']), wild), 'wake', 'never past A')

    def test_b_is_your_own_hull_with_a_wing(self):
        st = fresh(336)
        foe = shipfight.pirate_foe(st, {'Danger': 0}, 'LL')
        self.assertEqual((foe['Kind'], foe['Wing']), ('even', 2))
        self.assertEqual(foe['MaxHull'], shipfight.shipmod.hull(st['Ship']['Hull'])['HullPoints'])


class AtTheArrival(unittest.TestCase):
    def test_a_day_sixteen_pirate_is_a_lone_wasp(self):
        st = fresh()
        dest = sector.get(st, 'S04')
        origin = sector.here(st)
        st['Stats']['Spans'] = 5
        real = rng.randint
        rng.randint = lambda a, b: 17 if (a, b) == (1, 20) else real(a, b)
        try:
            travel._event(st, origin, dest)
        finally:
            rng.randint = real
        self.assertEqual(st['Screen'], 'fight')
        self.assertEqual(st['Fight']['Foes'][0]['Kind'], 'wasp')
        self.assertTrue(any('Contact off the exit point: a lone Wasp, no hull behind it. They have been waiting.' in str(l) for l in st['Fight'].get('Text', []) + st['Out']), st['Out'])


if __name__ == '__main__':
    unittest.main()

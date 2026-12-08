"""NetRunner (2026-12-02): Gandor 13:45 item 5 and Shakespeare's G3 "You Are Late". A rival who worked your pair at this
port in the last 4 days is met there on a 1 in 3; the rival's attitude line plays; three replies move the attitude."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import game, rivals, rng, sector, trade, travel  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


def setup(ago=2):
    st = game.load(FIX)
    st['Out'] = []
    st['Sub'] = ''
    st['Day'] = 60
    st['Flags'].append('first-payment')
    names = {s['Name']: s for s in st['Sector']['Systems']}
    dolan, slag = names['Dolan'], names['Slag']
    r = rivals.by_id(st, 'R05')
    r['Pair'], r['PairSince'], r['PairDue'], r['Attitude'] = [dolan['Id'], slag['Id'], 'ore'], 56, 999, 0
    slag['Wake'] = [[st['Day'] - ago, rivals.info(r)['Ship'], 8, 'ore', 'sold']]
    st['At'] = slag['Id']
    return st, slag, r


class WhoIsThere(unittest.TestCase):
    def test_four_days_of_chalk(self):
        st, slag, r = setup(4)
        self.assertIs(rivals.late_here(st, slag)[0], r)
        st, slag, r = setup(5)
        self.assertIsNone(rivals.late_here(st, slag))

    def test_the_latest_chalk_is_who_is_there(self):
        st, slag, r = setup(3)
        other = rivals.by_id(st, 'R08')
        other['Pair'], other['PairSince'], other['PairDue'] = [slag['Id'], r['Pair'][0], 'machinery'], 57, 999
        slag['Wake'].append([st['Day'] - 1, rivals.info(other)['Ship'], 8, 'machinery', 'bought'])
        self.assertIs(rivals.late_here(st, slag)[0], other)

    def test_one_in_three(self):
        met = 0
        for seed in range(300):
            st, slag, r = setup()
            rng.init(seed)
            met += rivals.meet_late(st, slag) == 'late:g3'
        self.assertTrue(80 <= met <= 120, met)

    def test_no_chalk_no_meeting_and_no_dice(self):
        st, slag, r = setup()
        slag['Wake'] = []
        rng.init(1)
        self.assertIsNone(rivals.meet_late(st, slag))
        self.assertEqual(rng.state()['Draws'], 0)


class TheScene(unittest.TestCase):
    def land(self, seed):
        st, slag, r = setup()
        for s in range(seed, seed + 50):
            st, slag, r = setup()
            rng.init(s)
            travel.land(st)
            if st.get('Pending') == 'late:g3':
                game.command(st, 'sub:')
                return st, r
        self.fail('never met in 50 seeds')

    def test_landing_plays_g3_with_the_rival_named(self):
        st, r = self.land(0)
        self.assertEqual(st['Screen'], 'scene')
        body = game.body(st)
        self.assertTrue(body[0].startswith('The berth you always take is taken. Captain Mungo Leith of the Good Neighbour is on the gantry'), body[0])
        self.assertIn('Mungo Leith> "%s"' % rivals.hail(r), body)
        self.assertIn('%s> The log has the Good Neighbour. The log has the Good Neighbour at this port 2 days ago, and the price down since.' % st['Ship']['Name'], body)
        self.assertEqual([t for t, _ in game.options(st)][2], 'Buy Mungo Leith a drink at the bar.')

    def test_other_pairs(self):
        st, r = self.land(0)
        game.command(st, 'pick:0')
        self.assertEqual(r['Attitude'], 0)
        self.assertIn('Mungo Leith shrugs and goes aboard.', st['Out'])

    def test_early_next_time(self):
        st, r = self.land(0)
        game.command(st, 'pick:1')
        self.assertEqual(r['Attitude'], -1)
        self.assertIn('racing-R05', st['Flags'])
        self.assertIn('"Try it," says Mungo Leith.', st['Out'])

    def test_a_drink_once_a_cycle_and_a_true_tip(self):
        st, r = self.land(0)
        game.command(st, 'pick:2')
        self.assertEqual(r['Attitude'], 1)
        tip = rivals.open_pair(st)
        self.assertIsNotNone(tip)
        names = {s['Name']: s['Id'] for s in st['Sector']['Systems']}
        self.assertEqual(rivals.on_pair(st, names[tip[0]], names[tip[1]]), [], 'true: nobody works it')
        self.assertIn('Mungo Leith> "Nobody is working %s and %s this cycle. Not yet."' % tip, st['Out'])
        rivals.drink(st)
        self.assertEqual(r['Attitude'], 1, 'once a cycle')
        st['Day'] += 28
        rivals.drink(st)
        self.assertEqual(r['Attitude'], 2)

    def test_the_tip_skips_worked_pairs(self):
        st, slag, r = setup()
        first = rivals.open_pair(st)
        names = {s['Name']: s['Id'] for s in st['Sector']['Systems']}
        other = [x for x in st['Rivals'] if x is not r][0]
        other['Pair'] = [names[first[0]], names[first[1]], 'ore']
        self.assertNotEqual(rivals.open_pair(st), first)


if __name__ == '__main__':
    unittest.main()

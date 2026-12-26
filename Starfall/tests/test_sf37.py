"""SF-37 (Doc; Gandor GM-DESIGN s9): the endless board."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import game, jobs, sector, trade  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


def at(name):
    st = game.load(FIX)
    st['Out'], st['Marks'], st['Sub'], st['Screen'] = [], 100000, '', 'port'
    st['At'] = next(s['Id'] for s in st['Sector']['Systems'] if s['Name'] == name)
    st['Ship']['Cargo'] = {}
    return st


class TheBoard(unittest.TestCase):
    def test_a_hub_shows_six_the_same_all_day(self):
        st = at('Anchorhold')
        a = jobs.board(st, sector.here(st))
        self.assertEqual(len(a), 6)
        self.assertEqual([j['Key'] for j in a], [j['Key'] for j in jobs.board(st, sector.here(st))])

    def test_never_the_same_job_twice_inside_28_days(self):
        st = at('Anchorhold')
        seen = []
        for d in range(28):
            st['Day'] = 16 + d
            seen += [j['Key'] for j in jobs.board(st, sector.here(st))]
        self.assertEqual(len(seen), len(set(seen)))

    def test_pay_is_the_verbs_flat_price(self):
        # Gandor RULINGS 18:15 1 (NetRunner SF-too-hard): flat by the verb, x1.5 at danger 3+, x2 illegal
        st = at('Anchorhold')
        for j in jobs.board(st, sector.here(st)):
            p = jobs.PRICE[j['Verb']] * (3 if sector.get(st, j['Place'])['Danger'] >= 3 else 2) // 2 * (2 if jobs.VERBS[j['Verb']].get('Illegal') else 1)
            p += jobs.PER_DAY * 7 * max(0, sector.distance(st, st['At'], j['Place']) - 1)      # Gandor 19:00 (3): off her way
            self.assertEqual(j['Pay'], p // 50 * 50, j)

    def test_take_carry_and_get_paid_on_landing(self):
        st = at('Anchorhold')
        st['Day'] = 16
        for d in range(60):
            st['Day'] = 16 + d
            js = jobs.board(st, sector.here(st))
            i = next((k for k, j in enumerate(js) if j['Verb'] in ('carry', 'deliver') and j['Comp'] in ('none', 'deadline', 'dead')), None)
            if i is not None:
                break
        j = js[i]
        game.command(st, 'sub:jobs')
        game.command(st, 'job:take:%d' % i)
        self.assertEqual(len(st['Gigs']), 1)
        self.assertEqual(trade.free_holds(st), st['Ship']['Holds'] - j['Lots'])
        marks = st['Marks']
        st['At'] = j['Place']
        jobs.on_land(st)
        self.assertEqual(st['Marks'], marks + j['Pay'])
        self.assertEqual(st['Gigs'], [])
        self.assertEqual(trade.free_holds(st), st['Ship']['Holds'])

    def test_fetch_turns_and_comes_back(self):
        st = at('Anchorhold')
        for d in range(200):
            st['Day'] = 16 + d
            js = jobs.board(st, sector.here(st))
            i = next((k for k, j in enumerate(js) if j['Verb'] == 'fetch'), None)
            if i is not None:
                break
        j = js[i]
        jobs.take(st, i)
        st['At'] = j['Place']
        jobs.on_land(st)
        self.assertEqual(st['Gigs'][0]['Phase'], 'back')
        st['At'] = j['From']
        marks = st['Marks']
        jobs.on_land(st)
        self.assertGreater(st['Marks'], marks)


if __name__ == '__main__':
    unittest.main()

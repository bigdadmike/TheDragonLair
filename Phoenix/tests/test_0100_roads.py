"""0.10.0 (Gandor 12-23 05:26, Dexter 05:23): no ending is shut by the order a player did things in."""
import os, random, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_090_act3 as T
from phoenix import act3, city, missions3, roads

F = {'RES': 'Resistance', 'SYN': 'Syndicate', 'GUARD': 'Riftguard', 'ZION': 'Zion'}


def home(line, at, seed=5):
    c = T.there(seed, T.LINE.get(line), 'PAID')
    T.north(c)
    T.days_in_havnholm(c, line)
    c['standing'][F[line]] = at
    return c


def job(c, f, result='Full'):
    return city.settle(c, {'id': 'x', 'who': f, 'hit': None, 'kind': 'street', 'major': False, 'at': c['at'], 'pay': 100, 'text': '', '_t': ''}, result)


class Roads(unittest.TestCase):
    def test_the_line_says_where_to_go(self):
        for line, f in F.items():
            c = home(line, 7)
            left = roads.trouble(c, f)
            said = next(x['label'] for x in missions3.options(c) if not x['cmd'])
            self.assertIn('You are at +7.', said)
            self.assertIn('Somebody at the' if left else 'The next job you do for them will count.', said)
            for q in left:
                self.assertIn(city.district(c, q['At'])['Name'].replace('The ', ''), said)
            if left:                                                # a job does nothing yet, and says what would
                self.assertIn('Somebody at the', ' '.join(job(c, f)))
                self.assertEqual(c['standing'][f], 7)

    def test_with_no_trouble_left_the_next_job_counts_and_no_further(self):
        for line, f in F.items():
            for start in (6, 7):
                c = home(line, start)
                for q in c['data']['Quests']:
                    c['quests'].setdefault(q['Id'], 'x')
                self.assertTrue(roads.open_(c, f))
                self.assertIn(f, [j['who'] for j in city.board(c)] if c['day'] not in c['story_days'] else [f])
                self.assertEqual(sum(x['who'] == f for x in [city.board(c, d)[2] for d in range(c['day'], c['day'] + 40) if len(city.board(c, d)) > 2]) > 8, True)
                job(c, f, 'Fewer')
                self.assertEqual(c['standing'][f], start)
                for n in range(start, 8):
                    self.assertIn('nothing left to ask', ' '.join(job(c, f, 'Half')))
                self.assertEqual(c['standing'][f], 8)
                self.assertFalse(roads.open_(c, f))
                self.assertTrue(any(x['cmd'] == 'mission %s-6 go' % line for x in missions3.options(c)))
                job(c, f)
                self.assertEqual(c['standing'][f], 8)

    def test_mission_five_done_well_is_the_road(self):
        for full, to in ((True, 8), (False, 7)):
            c = T.there(5, 'Resistance', 'PAID')
            c['standing']['Resistance'] = 6
            missions3._done(c, 'RES-5', [], full)
            self.assertEqual(c['standing']['Resistance'], to)

    def test_the_two_who_have_no_questline(self):
        c = home('RES', 7)
        c['standing']['GridCorp'] = 5
        self.assertIn('with anybody', ' '.join(city.move(c, 'GridCorp', 1, 'x')))
        self.assertIn('no lower', ' '.join(city.move(dict(c, standing=dict(c['standing'], Zion=-5)), 'Zion', -1, 'x', board_job=True)))


if __name__ == '__main__':
    unittest.main()

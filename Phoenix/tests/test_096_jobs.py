"""0.9.6: a street job on the board has a place, a word for what each of you does there, and an end of its own."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from phoenix import city, rounds

SIX = {'Stealth', 'Investigation', 'Persuasion', 'Athletics', 'Tech', 'Insight'}


def job(D, t, **kw):
    return dict({'kind': 'street', '_t': t, 'at': D['Districts'][0]['Id'], 'who': 'Syndicate', 'hit': None, 'id': 'd1-1', 'major': False, 'pay': 200, 'rank': 5, 'dc': 14, 'text': t, 'day': 1}, **kw)


class Jobs(unittest.TestCase):
    def test_every_street_job_in_every_city_has_one(self):
        ends = []
        for cid in ('elysium_drift', 'new_jerusalem', 'havnholm'):
            D = city.load(cid)
            c = {'data': D, 'seed': 1}
            for t in D['Lines']['Jobs']['street']:
                s = city.job_scene(c, job(D, t))
                self.assertEqual(set(s['Skills']), SIX, t)
                self.assertTrue(s['Place'] and s['Full'] and s['Fewer'])
                self.assertIn('{missed}', s['Half'])
                for x in s['Skills'].values():
                    self.assertLessEqual(len(x), 74, x)
                    self.assertFalse(x.endswith('.'), x)
                ends += [s['Full'], s['Half'], s['Fewer']]
        self.assertEqual(len(ends), len(set(ends)))

    def test_a_dive_and_an_older_job_go_as_they_did(self):
        D = city.load('elysium_drift')
        c = city.new_city(seed=3)
        self.assertEqual(city.job_scene(c, job(D, 'x', kind='dive')), {})
        self.assertEqual(city.job_scene(c, {k: v for k, v in job(D, 'x').items() if k != '_t'}), {})
        self.assertTrue(city.job_entries(c, {k: v for k, v in job(D, 'x').items() if k != '_t'}))

    def test_it_is_told(self):
        said = set()
        for seed in range(40):
            c = city.new_city(seed=seed, opening=False)
            t = c['data']['Lines']['Jobs']['street'][seed % 6]
            c['job'] = job(c['data'], t)
            s = city.job_scene(c, c['job'])
            es = rounds.odds(city.job_entries(c, c['job']), 14)
            self.assertEqual(es, rounds.odds(rounds.entries(c['crew'], sorted(SIX)), 14))      # the words change no chance
            out = city.act(c, 'job quiet')
            self.assertEqual(out[0], s['Place'])
            self.assertTrue(all('(' in x for x in out if x.startswith('[ROLL]') and 'vs DC' in x))
            end = next(k for k in ('Full', 'Half', 'Fewer') if any('(%s)' % k in x for x in out))
            said.add(end)
            self.assertTrue(any(x.startswith(s[end].split('{missed}')[0][:20]) for x in out), out)
            self.assertFalse(any('{' in x for x in out))
        self.assertEqual(said, {'Full', 'Half', 'Fewer'})


class ComesBack(unittest.TestCase):
    def test_what_was_done_comes_back_only_when_all_is_done(self):
        for data in ('elysium-drift', 'new-jerusalem'):
            c = city.new_city(seed=5, opening=False)
            if data == 'new-jerusalem':
                c['data'] = city.load(data.replace('-', '_'))
            W = c['data']['Lines']['Jobs']
            did = {'street': [], 'dive': []}
            for day in range(2, 80):
                c['day'] = day
                b = city.board(c)
                self.assertEqual(len({j['_t'] for j in b}), len(b), [j['_t'] for j in b])
                for j in b[:1]:
                    k = j['kind']
                    if len(did[k]) == len(W[k]):
                        did[k] = did[k][-1:]
                    self.assertNotIn(j['_t'], did[k])
                    did[k].append(j['_t'])
                    city.settle(c, j, 'Full')


if __name__ == '__main__':
    unittest.main()

"""0.10.3 (by hand, day 20 at Karnak): what you did to a sentry is still done when it catches you up."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from phoenix import city, metasphere as M      # noqa: E402


class Hurt(unittest.TestCase):
    def test_they_come_as_you_left_them(self):
        n = 0
        for seed in range(60):
            c = city.new_city(seed=seed)
            d = M.start(M.generate(seed, 'deep'), c['crew'], seed=seed)
            M._fight_start(d, M._sentries(d, 2), [])
            f = d['fight']['foes']
            f[0]['hp'] -= 9
            was = (f[0]['n'], f[0]['hp'])
            M.act(d, 'run')
            if d['over'] or not d['chase']:
                continue
            M.act(d, 'turn')
            now = d['fight']['foes']
            self.assertIn(was, [(x['n'], x['hp']) for x in now])
            self.assertEqual(len({x['n'] for x in now}), len(now))
            self.assertGreaterEqual(len(now), 2)
            n += 1
        self.assertGreater(n, 20)

    def test_another_stands_where_one_had_come_apart(self):
        for seed in range(30):
            c = city.new_city(seed=seed)
            d = M.start(M.generate(seed, 'deep'), c['crew'], seed=seed)
            M._fight_start(d, M._sentries(d, 2), [])
            d['fight']['foes'][0]['hp'] = 0
            left = d['fight']['foes'][1]['n']
            M.act(d, 'run')
            if d['over']:
                continue
            M.act(d, 'turn')
            now = d['fight']['foes']
            self.assertIn(left, [x['n'] for x in now])
            self.assertTrue(all(x['hp'] > 0 for x in now))

    def test_one_step(self):
        c = city.new_city(seed=1)
        d = M.start(M.generate(1, 'deep'), c['crew'], seed=1)
        M._chase_start(d, [], 1)
        self.assertIn('(1 step between you)', ' '.join(o['label'] for o in M.options(d)))


if __name__ == '__main__':
    unittest.main()

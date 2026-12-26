"""0.10.4 (Duet, by hand): a fight down in the net is told as the city's fights are. Every number is there, and no die is thrown for it."""
import copy
import json
import os
import random
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, ".."), HERE]
from phoenix import blows, metasphere as M  # noqa: E402
import test_090_act3 as T  # noqa: E402


def dive(crew, s, owner='company'):
    return M.start(M.generate(s, 'deep', owner, difficulty='thick'), copy.deepcopy(crew), seed=s)


def go(d, s, each):
    for i in range(90):
        if d['over']:
            return
        o = [x['cmd'] for x in M.options(d)]
        c = 'fight' if 'fight' in o else random.Random(s * 100 + i).choice([x for x in o if x not in ('out', 'run')] or o)
        was, n = {f['n']: f['hp'] for f in (d['fight'] or {}).get('foes', [])}, len(d['log'])
        av = {a['name']: a['integrity'] for a in d['avatars']}
        M.act(d, c)
        each(c, was, av, d['log'][n:])


class ToldInTheNet(unittest.TestCase):
    def test_every_number_is_there(self):
        crew, seen = T.there()["crew"], 0
        for s in range(1, 25):
            d = dive(crew, s, ('company', 'power')[s % 2])
            F = {}

            def each(c, was, av, log):
                nonlocal seen
                if c != 'fight':
                    return
                seen += 1
                text = ' '.join(log)
                self.assertNotIn(' as code', text)
                for a in d['avatars']:
                    lost = av[a['name']] - a['integrity']
                    got = sum(int(x) for x in re.findall(r'%s takes (\d+) from' % re.escape(a['name']), text))
                    self.assertTrue(got == lost or a['integrity'] == 0 and got >= lost, text)
                fs = (d['fight'] or {}).get('foes', [])
                for f in fs:
                    lost = was[f['n']] - f['hp']
                    m = re.search(r'%s takes ([^:]+?)(?:: \d+ left|, and comes apart)' % re.escape(f['n']), text)
                    got = sum(int(x) for x in re.findall(r'(\d+) from', m.group(1))) if m else 0
                    self.assertTrue(got == lost or f['hp'] == 0 and got >= lost, text)
            go(d, s, each)
        self.assertGreater(seen, 20)

    def test_the_words_throw_no_die(self):
        crew = T.there()["crew"]
        for s in (3, 4, 8):
            a, b = dive(crew, s), dive(crew, s)
            b['told'] = {k: 1 for k in ('code big', 'code last', 'them', 'won')}
            go(a, s, lambda *x: None)
            go(b, s, lambda *x: None)
            self.assertEqual(a['journal'], b['journal'])

    def test_words(self):
        for k, v in blows.words()['net'].items():
            for x in (v if isinstance(v, list) else v['big'] + v['last']):
                y = x.format(who='Ann Bell', foe='Usher', Foe='Usher')
                self.assertNotRegex(y, r'[{}]|\u2014')
                self.assertTrue(len(y) < 170 and y[-1] in '."', y)


if __name__ == '__main__':
    unittest.main()

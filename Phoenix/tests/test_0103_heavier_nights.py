"""0.10.3 (Gandor 12-23 10:47): street trouble and pressure are heavier, but not alike, and the sledges on the ice road ask too."""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from phoenix import act3, city, nights, rules          # noqa: E402


def night(kind, level, seed=3):
    c = city.new_city(seed=seed, crew=rules.new_crew(level=level))
    c['level'] = level
    r = nights.street_ranks(level) if kind == 'street' else nights.pressure_ranks(level)
    c['nights'] = [{'kind': kind, 'what': kind, 'at': c['at'], 'when': 'ice' if kind == 'ice' else 'night', 'then': 'ashore', 'faction': None if kind == 'street' else 'Syndicate', 'n': 0, 'ranks': r}]
    return c


class Heavier(unittest.TestCase):
    def test_pressure_is_worse_than_trouble_and_a_kill_squad_worse_than_both(self):
        for lv in range(6, 11):
            s, p, k = nights.street_ranks(lv), nights.pressure_ranks(lv), city.CALM[lv]
            self.assertLess(sum(s[:3]), sum(p), lv)
            self.assertLess(sum(p), sum(k), lv)

    def test_somebody_goes_down_now_and_then(self):
        """A rough count, wide of the mark on purpose: the real one is in the note to Gandor (600 and 700 fights a line)."""
        def down(kind, lv, n=120):
            got = 0
            for s in range(n):
                c = night(kind, lv, s)
                x, out = nights.now(c), []
                if nights.street(c, x, x['ranks'], out) is None:
                    nights.street_on(c, x, 'press', out)
                t = next(o for o in out if o.startswith('THE FIGHT'))
                got += ' went down' in t and 'nobody went down' not in t
            return 100.0 * got / n
        self.assertGreater(down('pressure', 7), 4)
        self.assertLess(down('street', 8), 20)


class TheIceRoad(unittest.TestCase):
    def waits(self):
        for s in range(40):
            c = night('ice', 10, s)
            out = []
            nights.act(c, 'night fight', out)
            if nights.now(c) and nights.now(c).get('mid'):
                return c, out
        self.fail('it never asked')

    def test_it_stops_and_asks_in_its_own_words(self):
        c, out = self.waits()
        o = nights.options(c)
        self.assertEqual([x['cmd'] for x in o if x['cmd']][0], 'night press')
        said = ' '.join(out + [x['label'] for x in o])
        self.assertNotIn('street', said)
        self.assertIn('sledge', said)
        self.assertIn('the first sledge', said.lower())
        self.assertNotIn('first first', said)
        self.assertNotIn('of three sledges (', said)

    def test_it_is_in_the_save_and_every_answer_ends_it(self):
        for way in ('press', 'hold', 'cover'):
            c, _ = self.waits()
            c = city.from_plain(json.loads(json.dumps(city.to_plain(c))))
            if 'night ' + way not in [x['cmd'] for x in nights.options(c)]:
                continue
            out = []
            nights.act(c, 'night ' + way, out)
            self.assertFalse((nights.now(c) or {}).get('mid'))
            self.assertTrue(any(x in out for x in (act3.T('Ice', 'won'), act3.T('Ice', 'lost'))), out)


if __name__ == '__main__':
    unittest.main()

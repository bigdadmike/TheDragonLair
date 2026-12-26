"""0.4.14: every choice has a name that fits on a small card. Until now 76 of them ended in "..."."""
import glob
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'tests'))
from clearance import world as W          # noqa: E402
from test_0412_in_a_fight_too import fight  # noqa: E402


def texts(o):
    if isinstance(o, dict):
        if isinstance(o.get('Text'), str) and ('Do' in o or 'Pass' in o or 'Go' in o):
            yield o['Text'].strip()
        for v in o.values():
            yield from texts(v)
    elif isinstance(o, list):
        for v in o:
            yield from texts(v)


class ShortTitles(unittest.TestCase):
    def setUp(self):
        self.w = W.World(1)
        self.all = set()
        for f in glob.glob(os.path.join(ROOT, 'clearance', 'data', '**', '*.json'), recursive=True):
            with open(f, encoding='utf-8') as h:
                self.all |= set(texts(json.load(h)))

    def test_no_choice_is_cut(self):
        self.assertGreater(len(self.all), 180)
        self.assertEqual([t for t in self.all if self.w._short(t).endswith('...')], [])

    def test_every_short_name_belongs_to_a_choice_and_to_one_only(self):
        S = W.short_titles()
        self.assertEqual([t for t in S if t not in self.all], [])
        self.assertEqual(len(set(S.values())), len(S))
        self.assertTrue(all(12 <= len(v) <= 46 and not v.endswith('.') for v in S.values()))

    def test_three_stewards_have_three_whole_names(self):
        w = fight(mi=4)
        t = [c['title'] for c in w.card_options() if c['cmd'].startswith('fight hit')]
        self.assertEqual(t, ['Strike the first steward', 'Strike the second steward', 'Strike the third steward'])


if __name__ == '__main__':
    unittest.main()

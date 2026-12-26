"""0.4.16 (Duet, by hand): SUNNY's small line on a card is not the same on every check of a campaign."""
import collections
import os
import random
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..'), HERE]
from clearance import sheet, world  # noqa: E402
from test_0412_in_a_fight_too import team  # noqa: E402


class SunnyNotes(unittest.TestCase):
    def test_the_lines(self):
        N = world.sunny_notes()
        self.assertEqual(set(N['Classes']), {c['Name'] for c in sheet.book()['Classes']})
        self.assertEqual(set(N['Abilities']), {'Str', 'Dex', 'Con', 'Int', 'Wis', 'Cha'})
        lines = [x for g in ('Skills', 'Kinds') for v in N[g].values() for x in v] + [x for g in ('Classes', 'Abilities') for x in N[g].values()]
        self.assertEqual(len(lines), len(set(lines)))
        for x in lines:
            self.assertTrue(len(x) <= 100 and x[-1] in '.!?', x)
            self.assertNotRegex(x, '\u2014|\u2013')

    def test_a_campaign_hears_many(self):
        for s in range(4):
            r, seen, cards = random.Random(s), collections.Counter(), set()
            w = team(sheet.book()['Classes'][s * 2]['Name'], 0, seed=s + 3)
            before = None
            for _ in range(250):
                o = [k for _, k in w.options()]
                if not o or w.screen == 'welcome':
                    break
                die = w.rng.getstate() if hasattr(w, 'rng') else None
                for c in w.card_options():
                    if (c['title'], w.mi) not in cards:
                        cards.add((c['title'], w.mi))
                        seen[c['sunny_note']] += 1
                        self.assertTrue(c['sunny_note'].startswith('SUNNY notes: '))
                if die:
                    self.assertEqual(die, w.rng.getstate())
                k = r.choice(o)
                w.act(o[0] if 'end' in k or k in ('home', 'quit') else k)
            self.assertGreater(len(seen), 40)
            self.assertLess(max(seen.values()), .12 * sum(seen.values()) + 3, seen.most_common(3))


if __name__ == '__main__':
    unittest.main()

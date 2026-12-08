"""1.9.23: hover cards (owner 2026-12-01 23:06: hover descriptions on sheets, store, backpack; links on keywords)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from ashfall import glossary, rules  # noqa: E402


class Cards(unittest.TestCase):
    def test_everything_named_has_a_card(self):
        c = rules.content()
        names = [i['Id'] for i in c['Items']] + [x['Name'] for x in c['Creatures']] + [m['Name'] for m in c['Mutations']] + \
            [o['Name'] for o in c['Origins']] + [r['Name'] for r in c['Roles']] + list(c['Skills']) + list(glossary.ABILITIES)
        for n in names:
            d = glossary.describe(n)
            self.assertIsNotNone(d, n)
            self.assertTrue(all(isinstance(l, str) for l in d[2]), n)
            self.assertTrue(any(l.strip() for l in d[2]), n)

    def test_unknown_things_keep_their_secret(self):
        for it in rules.content()['Items']:
            if it['Kind'] == 'unknown':
                text = ' '.join(glossary.describe(it['Id'])[2])
                self.assertNotIn(it['Becomes'], text, it['Id'])

    def test_numbered_foe_and_links(self):
        self.assertEqual(glossary.describe('Rust-hound 2')[1], 'Creature')
        found = glossary.pattern().findall('Bram gives Tamsin a Stim, then a Rust-hound 1 bites. water, Water, the Glow.')
        self.assertEqual(found, ['Stim', 'Rust-hound', 'Water', 'the Glow'])
        self.assertIsNone(glossary.describe('nothing at all'))


if __name__ == '__main__':
    unittest.main()


class NoDevNotes(unittest.TestCase):
    """1.9.28 hand-play: a creature's words carried a note for us ('Gandor G5 v1.1'). Nothing a player reads may."""
    def test_no_dev_notes_in_player_words(self):
        import re
        pat = re.compile(r'Gandor|\bG5 v|\bv1\.\d\b|\[CHECK\]|TODO|hand-play|1\.9\.\d')
        for c in rules.content()['Creatures']:
            self.assertIsNone(pat.search(c.get('Text', '')), c['Id'])
        for it in rules.content()['Items']:
            self.assertIsNone(pat.search(it.get('Text', '') or ''), it['Id'])

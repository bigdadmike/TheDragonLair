"""NetRunner N28 (2026-12-02): three small words in SH2's data. Gandor 09:33 (names: Harrow is Ashfall's, so SH2's
"Harrow Freight Office" becomes "Brackwater Freight Office"); Shakespeare lines_1202 (the corp contact Ilse Varn ->
Ursel Draycott; the ganger's line that read wrong when the player is the Gun)."""
import json
import os
import unittest

from helpers import ROOT

DATA = os.path.join(ROOT, 'data')


def every_string(x):
    if isinstance(x, dict):
        for v in x.values():
            yield from every_string(v)
    elif isinstance(x, list):
        for v in x:
            yield from every_string(v)
    elif isinstance(x, str):
        yield x


class Words(unittest.TestCase):
    def test_no_name_from_another_game_is_left(self):
        for name in os.listdir(DATA):
            if not name.endswith('.json'):
                continue
            with open(os.path.join(DATA, name), encoding='utf-8') as handle:
                said = list(every_string(json.load(handle)))
            for word in ('Harrow', 'Ilse Varn', ' Varn'):
                self.assertFalse([s for s in said if word in s], '%s still says %r' % (name, word))

    def test_the_three_new_words(self):
        with open(os.path.join(DATA, 'systems.json'), encoding='utf-8') as handle:
            systems = json.load(handle)
        systems = systems if isinstance(systems, list) else systems.get('Systems', systems)
        self.assertIn('Brackwater Freight Office', list(every_string(systems)))
        with open(os.path.join(DATA, 'backgrounds.json'), encoding='utf-8') as handle:
            text = list(every_string(json.load(handle)))
        self.assertIn('Ursel Draycott', text)
        self.assertIn("Your crew's Gun shoots +2 better. If the Gun is you, the colours taught you.", text)
        self.assertNotIn('Your Gun shoots +2 better: you taught him a few things.', text)


if __name__ == '__main__':
    unittest.main()

"""SF-73 (Shakespeare desk 12-09; Gandor 12:39/12:40): only the old fleets call her "the Marigold"; the crew, the narration, the log,
the Trust and the ledger say {ship}. When she has been renamed, the first fleet scene says once: "Her fleet papers still say Marigold." """
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import game  # noqa: E402

MODS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'modules')
FLEET = ('Fleet packet Marigold', '"Marigold. We sent you out', '"Captain of the Marigold,"', 'Keep the letters, Marigold',
         'Her fleet papers still say Marigold.')


def texts(o):
    if isinstance(o, dict):
        for v in o.values():
            yield from texts(v)
    elif isinstance(o, list):
        for v in o:
            yield from texts(v)
    elif isinstance(o, str):
        yield o


class Marigold(unittest.TestCase):
    def test_only_the_fleets_say_marigold_in_the_story(self):
        for name in ('starfall3.json', 'patrons.json', 'turn.json', 'boat.json', 'tut.json'):
            mod = json.load(open(os.path.join(MODS, name), encoding='utf-8'))
            for t in texts(mod.get('Scenes', mod)):
                if 'Marigold' in t:
                    rest = t
                    for f in FLEET:
                        rest = rest.replace(f, '')
                    self.assertNotIn('Marigold', rest, (name, t[:120]))

    def test_the_once_line_only_when_renamed(self):
        line = {'Text': 'Her fleet papers still say Marigold.', 'If': {'renamed': 1}}
        st = {'Ship': {'Name': 'Marigold', 'Cargo': {}}, 'Flags': []}
        self.assertFalse(game.shows(st, line))
        st['Ship']['Name'] = 'Tin Whistle'
        self.assertTrue(game.shows(st, line))
        sc = json.load(open(os.path.join(MODS, 'starfall3.json'), encoding='utf-8'))['Scenes']['sf3-5']['Text']
        self.assertEqual(sum(1 for t in sc if isinstance(t, dict) and t.get('Text') == line['Text']), 1)


if __name__ == '__main__':
    unittest.main()

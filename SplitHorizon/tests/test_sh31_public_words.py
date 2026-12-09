"""SH-31 (owner 18:15 via Doc): the credits and the README name no other game, and the player never reads "netrunner"
(the word is "decker"). Seat names in our own notes (code comments, data _about fields) do not change."""
import json
import os
import re
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
OTHERS = re.compile(r'Fallout|Wasteland|Neuromancer|Shadowrun|Cyberpunk', re.I)
NETRUNNER = re.compile(r'net-?runner', re.I)


def player_strings(obj, key=''):
    """Every string a player can read in a data file: all of them except the authors' own notes (_about, Src, Notes, Differs: no code shows them)."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if not str(k).startswith('_') and k not in ('Src', 'Source', 'Notes', 'Differs'):
                yield from player_strings(v, k)
    elif isinstance(obj, list):
        for v in obj:
            yield from player_strings(v, key)
    elif isinstance(obj, str):
        yield obj


class PublicWords(unittest.TestCase):
    def test_the_credits(self):
        from splithorizon import window
        text = ' '.join(t for t, _ in window.App.CREDITS)
        self.assertFalse(OTHERS.search(text), text)
        self.assertFalse(NETRUNNER.search(text), text)

    def test_the_readme(self):
        with open(os.path.join(ROOT, 'README.md'), encoding='utf-8') as h:
            text = h.read()
        self.assertFalse(OTHERS.search(text))
        self.assertFalse(NETRUNNER.search(text))

    def test_no_data_line_a_player_reads_says_netrunner(self):
        bad = []
        for dirpath, _, names in os.walk(os.path.join(ROOT, 'data')):
            for n in names:
                if n.endswith('.json'):
                    with open(os.path.join(dirpath, n), encoding='utf-8') as h:
                        try:
                            obj = json.load(h)
                        except ValueError:
                            continue
                    bad += ['%s: %s' % (n, s[:80]) for s in player_strings(obj) if NETRUNNER.search(s)]
        self.assertEqual(bad, [])


if __name__ == '__main__':
    unittest.main()

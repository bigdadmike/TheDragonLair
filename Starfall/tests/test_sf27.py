"""SF-27 (Gandor 10:31, a HIGH bug): no line a player can read carries our own notes (seat names, "the campaign",
MINE, [CHECK]). Gandor asked Dexter for the wider check; this is the game's own guard on what it prints."""
import json
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import game, sector  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')
BAD = re.compile(r'\b(Shakespeare|Gandor|Dexter|NetRunner|Netrunner|Doc)\b|the campaign|\bMINE\b|\[CHECK\]')


class NoMakersNotes(unittest.TestCase):
    def test_every_world_line_and_note_a_player_reads(self):
        st = game.load(FIX)
        for s in st['Sector']['Systems']:
            for key in ('Line', 'Note'):
                self.assertIsNone(BAD.search(s.get(key) or ''), '%s %s: %s' % (s['Name'], key, s.get(key)))

    def test_fresh_sector_too(self):
        for s in sector.generate()['Systems']:
            for key in ('Line', 'Note'):
                self.assertIsNone(BAD.search(s.get(key) or ''), '%s %s' % (s['Name'], key))


if __name__ == '__main__':
    unittest.main()

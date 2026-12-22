"""r2: a person whose name starts with "Auto" froze the game at the first save (the shared kit looked for a free name for ever)."""
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from altered import career, game, saves  # noqa: E402


class AutoNames(unittest.TestCase):
    def test_automaton_saves_and_comes_back(self):
        for name in ('Automaton', 'Auto', 'AUTOLYCUS', 'autoautoautoauto', 'Vex'):
            folder = tempfile.mkdtemp()
            self.addCleanup(shutil.rmtree, folder, True)
            shelf = saves.Shelf(folder)
            for _ in range(2):                                      # two of them never share a file
                c = career.new(7)
                for v in ('go', 'thick', 'game', name, 'street', 'keep', 'splicer'):
                    self.assertTrue(career.answer(c, v), v)
                st = game.new(c)
                shelf.keep(shelf.new_slot(name), st, st['Out'])
            again = saves.Shelf(folder)
            self.assertEqual(len(again.lives()), 2, name)
            for slot, label, _ in again.lives():
                self.assertTrue(label.startswith(name), label)
                self.assertEqual(again.go_on(slot)[0]['C']['Name'], name)


if __name__ == '__main__':
    unittest.main()

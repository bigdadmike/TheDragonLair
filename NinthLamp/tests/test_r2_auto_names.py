"""r2: a hero whose name starts with "Auto" froze the game at the first save (the shared kit looked for a free name for ever)."""
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from ninthlamp import saves, world  # noqa: E402


class AutoNames(unittest.TestCase):
    def test_automaton_saves_and_comes_back(self):
        for name in ('Automaton', 'Auto', 'AUTOLYCUS', 'autoautoautoautoauto', 'Anna'):
            folder = tempfile.mkdtemp()
            self.addCleanup(shutil.rmtree, folder, True)
            shelf = saves.Shelf(folder)
            for _ in range(2):                                      # two of them never share a file
                w = world.World(seed=3)
                w.party[0]['Name'] = name
                shelf.autokeep(w)
                shelf.keep(w)
            again = saves.Shelf(folder)
            self.assertEqual(len(again.companies()), 2, name)
            for company, label, _ in again.companies():
                self.assertTrue(label.startswith(name), label)
                self.assertEqual(again.carry_on(company)[0].party[0]['Name'], name)
                self.assertEqual(again.open_kept(again.carry_on(company)[0])[0].party[0]['Name'], name)


if __name__ == '__main__':
    unittest.main()

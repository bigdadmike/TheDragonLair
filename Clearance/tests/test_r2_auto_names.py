"""r2: a hero whose name starts with "Auto" froze the game at the first save (the shared kit looked for a free name for ever)."""
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from clearance import saves  # noqa: E402
from clearance.world import World  # noqa: E402


class AutoNames(unittest.TestCase):
    def test_automaton_saves_and_comes_back(self):
        for name in ('Automaton', 'Auto', 'AUTOLYCUS', 'autoautoautoautoauto', 'Anna'):
            folder = tempfile.mkdtemp()
            self.addCleanup(shutil.rmtree, folder, True)
            shelf = saves.Shelf(folder)
            for _ in range(2):                                      # two of them never share a file
                w = World(3)
                for c in ('ring', 'style thick', 'dice sunny', 'name ' + name):
                    w.act(c)
                shelf.autokeep(w)
                shelf.keep(w)
            again = saves.Shelf(folder)
            self.assertEqual(len(again.campaigns()), 2, name)
            for campaign, label, _ in again.campaigns():
                self.assertTrue(label.startswith(name), label)
                self.assertEqual(saves.who(again.carry_on(campaign)[0]), name)
                self.assertEqual(saves.who(again.open_kept(again.carry_on(campaign)[0])[0]), name)


if __name__ == '__main__':
    unittest.main()

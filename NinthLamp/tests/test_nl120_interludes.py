"""NL-120 / NL-123 (NetRunner 12-15): interludes 1, 8 and 9 are in the game, in their places, and roll as their teller."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ninthlamp import world  # noqa: E402


class Interludes(unittest.TestCase):
    def test_each_plays_between_its_chapters(self):
        for before, il, after in (('ch01', 'in01', 'ch02'), ('ch10', 'in08', 'ch11'), ('ch11', 'in09', 'ch12')):
            self.assertEqual(world.World(chapter=before, seed=3).next_chapter_id(), il)
            self.assertEqual(world.World(chapter=il, seed=3).next_chapter_id(), after)

    def test_the_roll_is_the_tellers(self):
        self.assertEqual(world.World(chapter='in01', seed=3).teller_name(), 'Gwilym')
        w = world.World(chapter='in08', seed=3)
        self.assertEqual(w.teller_name(), 'Oswin')
        w.flags.append('struck-oswin')
        self.assertEqual(w.teller_name(), 'The lamplighter')
        self.assertEqual(w.best('Luck')[0]['Name'], 'The lamplighter')
        self.assertEqual(world.World(chapter='in09', seed=3).teller_name(), 'The king')


if __name__ == '__main__':
    unittest.main()

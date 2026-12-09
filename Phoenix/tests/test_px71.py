"""PX-71 (Gandor desk 12-09): P-4, Day three, Parts 14 to 18, to the end of the book's adventure (story\\P-4_parts-14-on_table.md; words stand-ins for PX-72)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from phoenix import game  # noqa: E402
from tests.test_px43_p2_first_sitting import start_at  # noqa: E402
from tests.test_flow import bot  # noqa: E402


class DayThree(unittest.TestCase):
    def test_the_whole_game_ends_at_level_6_with_her_words(self):
        for seed in range(6):
            st, seen, n = bot(seed)
            self.assertEqual(st['Screen'], 'end', seed)
            self.assertTrue(all(h['Level'] == 6 for h in st['Crew']), seed)
            self.assertTrue({'riven-sky-way', 'riven-sky-hint'} & set(st['Flags']), seed)
            self.assertIn('Day three. We heard her. She is in the Iron Spire, and she does not know what she is.', st['Journal'])
            self.assertIn('Day three. We slept. We still hear it when it is quiet.', st['Journal'])

    def test_the_channel_has_its_own_flags(self):
        fd = game.data('parts')['Fights']['p17-channel']
        self.assertEqual(fd['Integrity']['FewerFlag'], 'lost-p16-listening')
        self.assertEqual(fd['Integrity']['FailFlag'], 'channel-broken')
        st = start_at('p17')
        st['Flags'].append('integrity-60')              # P-3's flag does not reach P-4's channel
        st['FightNext'] = {'Id': 'p17-channel', 'First': False}
        game.fight_start(st)
        self.assertEqual(st['Fight']['Integrity'], 70)
        st = start_at('p17')
        st['Flags'].append('lost-p16-listening')
        st['FightNext'] = {'Id': 'p17-channel', 'First': False}
        game.fight_start(st)
        self.assertEqual(st['Fight']['Integrity'], 60)

    def test_a_broken_channel_gives_three_words(self):
        st = start_at('p18')
        st['Flags'].append('channel-broken')
        game.part9(st)
        self.assertIn('riven-sky-hint', st['Flags'])
        self.assertTrue(any('the north stair' in l for l in st['Out']))


if __name__ == '__main__':
    unittest.main()

"""PX-61 (Gandor desk 12-09): P-3, Vault 43, Parts 10 to 13 (story\\P-3_parts-10-on_table.md; words are stand-ins for PX-62)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from phoenix import game  # noqa: E402
from tests.test_px43_p2_first_sitting import start_at  # noqa: E402
from tests.test_flow import bot  # noqa: E402


class VaultFortyThree(unittest.TestCase):
    def test_the_whole_game_reaches_level_5_and_greta(self):
        for seed in range(8):
            st, seen, n = bot(seed)
            self.assertEqual(st['Screen'], 'end', seed)
            self.assertIn('heard-greta', st['Flags'])
            self.assertTrue(all(h['Level'] == 6 for h in st['Crew']))   # PX-71: the game now ends after P-4
            self.assertIn('Day two. Vault 43. We went down, and we came back up.', st['Journal'])

    def test_the_card_makes_face_easier(self):
        st = start_at('p10')
        st['Approach'] = 'face'
        self.assertEqual(game.dc_of(st, game.part(st)), 15)
        st['Flags'].append('gridcorp-card')
        self.assertEqual(game.dc_of(st, game.part(st)), 13)

    def test_the_prism_costs_a_strain_and_lowers_the_dc(self):
        st = start_at('p11')
        before = st['Crew'][0]['Strain']
        game.act(st, 'app:prism')
        self.assertIn('prism-showed-the-path', st['Flags'])
        self.assertEqual(game.dc_of(st, game.part(st)), 13)
        self.assertTrue(st['Crew'][0]['Strain'] == before + 1 or st['Crew'][0]['Strain'] == 0)

    def test_the_landing_is_offered_after_the_descent(self):
        st = start_at('p11')
        game.act(st, 'app:descend')
        while st['Screen'] == 'assign':
            game.act(st, game.options(st)[0][1])
        labels = [l for l, _ in game.options(st)]
        self.assertTrue(labels[0].startswith('Rest here'))

    def test_the_stabilizer_falls_and_can_be_held(self):
        st = start_at('p12')
        game.act(st, 'app:fight')
        game.act(st, 'fight:start')
        while st['Screen'] == 'cut':
            game.act(st, 'cut:skip')
        f = st['Fight']
        self.assertEqual(f['Integrity'], 70)
        self.assertTrue(any(c == 'hold' for _, c in game.options(st)))
        start = f['Integrity']
        for _ in range(8):
            if f['Over'] or st['Screen'] != 'fight':
                break
            game.act(st, 'hold')
        self.assertNotEqual(f['Integrity'], start)

    def test_seal_dc_rises_when_the_stabilizer_failed(self):
        st = start_at('p13')
        st['Approach'] = 'seal'
        self.assertEqual(game.dc_of(st, game.part(st)), 16)
        st['Flags'].append('stabilizer-failing')
        self.assertEqual(game.dc_of(st, game.part(st)), 18)
        st['Approach'] = 'data'
        self.assertEqual(game.dc_of(st, game.part(st)), 14)


if __name__ == '__main__':
    unittest.main()

"""PX-52 (Gandor desk 12-09): P-2's second sitting, Parts 7 to 9 (Gandor's P-2 table, Shakespeare's words, Dexter's data and art)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from phoenix import game  # noqa: E402
from tests.test_px43_p2_first_sitting import start_at  # noqa: E402
from tests.test_flow import bot  # noqa: E402


def finish_fight(st, prefer=('seal', 'atk:')):
    for _ in range(400):
        if st['Screen'] != 'fight':
            return
        o = game.options(st)
        if st['Fight']['Over']:
            game.act(st, 'fend')
            return
        cmd = next((c for p in prefer for _, c in o if c.startswith(p)), o[0][1])
        game.act(st, cmd)


class SecondSitting(unittest.TestCase):
    def test_the_whole_day_plays_to_level_4(self):
        for seed in range(12):
            st, seen, n = bot(seed)
            self.assertEqual(st['Screen'], 'end', seed)
            self.assertTrue(all(h.get('Level') == 6 for h in st['Crew']), seed)   # PX-61: P-3 ends at 5; PX-71: P-4 at 6
            self.assertIn('vault43-coordinates', st['Flags'])
            self.assertTrue({'cs8', 'cs9'} <= set(st['Memories']))

    def test_turrets_join_on_half_and_fewer(self):
        st = start_at('p7')
        game.do(st, {'turrets': 2, 'fight': 'p7-gate'})
        game.fight_start(st)
        self.assertEqual(sum(1 for f in st['Fight']['Foes'] if f['Name'].startswith('turret')), 2)

    def test_the_seal_needs_three_or_the_resistance_codes(self):
        st = start_at('p7')
        st['Flags'].append('sq-resistance')
        game.do(st, {'fight': 'p7-gate'})
        game.fight_start(st)
        self.assertTrue(st['Fight']['SealOpen'])
        st2 = start_at('p7')
        game.do(st2, {'fight': 'p7-gate'})
        game.fight_start(st2)
        self.assertFalse(st2['Fight']['SealOpen'])
        self.assertTrue(any(c == 'seal' for _, c in game.options(st2)) or not [h for h in st2['Crew'] if not h['Down']])
        finish_fight(st2)
        self.assertIn('vault42-open', st2['Flags'])

    def test_part8_never_skips_the_rest_and_has_two_waves(self):
        st = start_at('p8')
        game.act(st, 'app:ambush')
        self.assertIn('[ROLL]', ' '.join(st['Out']))
        labels = [l for l, _ in game.options(st)]
        self.assertTrue(labels[0].startswith('Rest here'))
        self.assertTrue(any('Go on without resting' in l for l in labels))
        game.act(st, 'alcove:rest')
        game.act(st, 'fight:start')
        while st['Screen'] == 'cut':
            game.act(st, 'cut:skip')
        self.assertEqual(len(st['Fight']['Foes']), 3)
        finish_fight(st, prefer=('atk:',))
        self.assertTrue(st['Screen'] in ('outcome', 'fight'))

    def test_part9_no_roll_loot_and_level(self):
        st = start_at('p9')
        self.assertEqual(game.options(st)[0][1], 'camp:go')
        game.act(st, 'camp:go')
        while st['Screen'] == 'cut':
            game.act(st, 'cut:skip')
        self.assertTrue(all(h['Level'] == 4 for h in st['Crew']))
        self.assertEqual(len([c for c in st['Carry'] if 'Prism' in c or 'Relic' in c or 'Shard' in c]), 3)


if __name__ == '__main__':
    unittest.main()

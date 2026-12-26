"""PX-74 (Shakespeare desk 12-09): P-4's words (PX-72) in the game: Parts 14-18, CS13-CS15, the clock lines, the ending."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from phoenix import game  # noqa: E402
from tests.test_px43_p2_first_sitting import start_at  # noqa: E402


class P4Words(unittest.TestCase):
    def test_the_cutscenes_are_there(self):
        cuts = game.data('cutscenes')['Cuts']
        for c in ('cs13', 'cs14', 'cs15'):
            self.assertIn(c, cuts)
        self.assertFalse(cuts['cs15']['Skippable'])

    def test_cs14_by_flag_and_cs15_by_ending(self):
        st = start_at('p17')
        self.assertTrue(game.cut_text(st, game.cut_frames(st, 'cs14')[1]['Text']).startswith('GRETA (static): "Hello.'))
        st['Flags'].append('lost-p16-listening')
        self.assertIn('the line was', game.cut_frames(st, 'cs14')[1]['Text'])
        st['Flags'].append('riven-sky-way')
        self.assertTrue(any('remember dying' in f['Text'] for f in game.cut_frames(st, 'cs15')))
        self.assertFalse(any('the north stair...' in f['Text'] for f in game.cut_frames(st, 'cs15')))

    def test_parts_read_shakespeare_s_words_and_skill_lines(self):
        P = {p['Id']: p for p in game.data('parts')['Parts']}
        self.assertTrue(P['p14']['Text'][0].startswith('The shaft is longer going up.'))
        for pid in ('p14', 'p15'):
            self.assertEqual(sorted(P[pid]['SkillLines']), sorted(P[pid]['Checks']))
        self.assertEqual(len(P['p18']['ClockLines']['Abyss']), 2)


if __name__ == '__main__':
    unittest.main()

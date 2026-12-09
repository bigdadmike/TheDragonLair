"""SH-24 (board, 12-08): the Face's stall button says its DC, its odds and the crew's bonus BEFORE the roll (Gandor GM-SH2 #6),
from the same parts as the roll (party.stall_check)."""
import re
import unittest

import test_party
from splithorizon import console, crewlife, dice, moves, party


class StallSaysItsOdds(unittest.TestCase):
    def test_button_odds_are_the_rolls(self):
        game, _ = test_party._start('face')
        test_party._take(game)
        st, content, run = game['State'], game['Content'], game['Run']
        face = party.holder(st, content, 'face')
        stall = next(m for m in moves.moves(game)['Moves'] if m['Command'] == 'stall')
        parts, dc = party.stall_check(st, content, run, face)
        m = re.search(r'\(DC (\d+), (\d+)%', stall['Label'])
        self.assertTrue(m, stall['Label'])
        self.assertEqual((int(m.group(1)), int(m.group(2))), (dc, dice.odds(parts, dc)))
        self.assertNotIn("'s contacts", ' '.join(n for _, n in parts) if face['You'] else '', 'you talk: "your contacts"')

    def test_a_crew_face_names_her_contacts(self):
        game, _ = test_party._start('decker')
        st, content = game['State'], game['Content']
        st['Credits'] = 5000
        console.command(game, 'hire odile')
        face = party.holder(st, content, 'face')
        if face is None:
            self.skipTest('no crew Face seated on this seed')
        crewlife.sheet(st, content, face['Id'])['Skills']['contacts'] = 2
        test_party._take(game)
        if game['Run'] is None:
            self.skipTest('no run on this seed')
        stall = next((m for m in party.street_moves(st, content, game['Run']) if m['Command'] == 'stall'), None)
        self.assertIsNotNone(stall)
        self.assertIn("%s's contacts +%d" % (face['Name'], crewlife.bonus(st, content, face['Id'], 'talk')), stall['Label'])


if __name__ == '__main__':
    unittest.main()

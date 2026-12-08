"""SH2-20: the dice tray reads the [ROLL] lines the game prints; it rolls nothing (the drawing is checked on screen)."""
import os
import unittest

from splithorizon import dicetray

HERE = os.path.dirname(os.path.abspath(__file__))


class Faces(unittest.TestCase):
    def test_a_check_of_yours(self):
        got = dicetray.faces(['[ROLL] Scan n2 for traps: d20 14 +2 TideGauge strength 2 = 16 vs DC 12. FOUND.'])
        self.assertEqual(got, [('Scan n2 for traps', 14, 16, 12, True, True)])

    def test_theirs_and_whose_side_it_went(self):
        rival, mugger, guard = dicetray.faces(['[ROLL] A rival on the same job tonight: d20 9 = 9 vs DC 15. clear.',
                                               '[ROLL] A mugger on the ferry: d20 17 = 17 vs your guard DC 12. THEY GOT YOU.',
                                               '[ROLL] g1 shoots at Vex: d20 1 (natural 1) +4 = 5 vs AC 13. MISS.'])
        self.assertEqual((rival[4], rival[5]), (False, True), 'their miss is good for you')
        self.assertEqual((mugger[4], mugger[5], mugger[3]), (False, False, 12), 'their hit is bad for you')
        self.assertEqual((guard[1], guard[4], guard[5]), (1, False, True))

    def test_naturals_decide_whatever_the_total(self):
        twenty, one = dicetray.faces(['[ROLL] You talk (Negotiation): d20 20 (natural 20) = 20 vs DC 25. SUCCESS.',
                                      '[ROLL] You talk (Negotiation): d20 1 (natural 1) +30 = 31 vs DC 10. FAILED.'])
        self.assertTrue(twenty[5])
        self.assertFalse(one[5])

    def test_not_a_d20_is_not_a_die(self):
        self.assertEqual(dicetray.faces(['[ROLL] RustKey vs Riptide: 3 guesses = base 4, -1 strength', 'plain text', '[ROLL] Rent: 120 cr.']), [])

    def test_names_fit_under_a_die(self):
        self.assertEqual(dicetray.short('RustKey vs Clay Tile'), 'RustKey')
        self.assertEqual(dicetray.short('A rival on the same job tonight'), 'A rival')
        self.assertLessEqual(len(dicetray.short('Disarm the tripwire on n4')), 13)

    def test_settings_pick_the_colours_and_unknown_names_fall_back(self):
        body, ink, crit = dicetray.colours({'dice_set': 'Magenta', 'dice_crit': 'Cyan'})
        self.assertEqual((body, crit), (dicetray.DICE['Magenta'][0], dicetray.CRITS['Cyan']))
        self.assertEqual(dicetray.colours({'dice_set': 'nope'})[0], dicetray.DICE[dicetray.DEFAULT_DICE][0])

    def test_the_two_sounds_are_there(self):
        for name in ('dice', 'crit'):
            self.assertTrue(os.path.isfile(os.path.join(HERE, '..', 'data', 'sound', name + '.wav')), name)


if __name__ == '__main__':
    unittest.main()

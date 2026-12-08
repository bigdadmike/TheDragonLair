"""NetRunner for Gandor 2026-12-02 10:00 (#1, "THE ODDS COUNT A POWER"): the fight button's race uses each fighter's best
attack INCLUDING a power with uses left, for as many rounds as the uses last, then the best weapon; the words name the
power when it is the best ("You jab 55% for 1d6, 3 left"). And G5 s8: a psion whose only power is paid in uses still
has Mind-jab for her psi points."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from ashfall import chargen, dice, fight, game, rng, rules  # noqa: E402


def first_fight(origin, role, seed):
    rng.init(seed)
    ch = chargen.quick(origin, role, 'vault', 'Dex', 'p1')
    st, _ = game.new_game(ch, seed=seed, tutor=False, start='tut:hounds')
    return st, st['Party'][0], game.options(st)[0][0]


class TheButton(unittest.TestCase):
    def test_a_psion_jabs_on_the_button(self):
        st, ch, label = first_fight('machine', 'psion', 11)
        foe = fight.foes_of(st, [('rusthound-whelp', 1)])[0]
        pct = dice.odds([(rules.amod(ch, 'WIS'), 'WIS')], foe['Ac'])
        self.assertIn('You jab %d%% for 1d6, %d left.' % (pct, int(ch['Psi'])), label)

    def test_a_role_with_no_power_reads_as_before(self):
        for role, words in (('tinker', 'You hit 60% for 1d8.'), ('warden', 'You hit 65% for 1d8.'), ('speaker', 'You hit 60% for 1d4.')):
            self.assertIn(words, first_fight('changed', role, 11)[2], role)

    def test_a_power_weaker_than_the_weapon_is_not_named(self):
        st, ch, _ = first_fight('machine', 'psion', 11)
        foe = fight.foes_of(st, [('rusthound-whelp', 1)])[0]
        ch['Psi'] = 3
        real = rules.MIND_JAB
        try:
            rules.MIND_JAB = dict(real, Dice='1d1')
            label = game.options(st)[0][0]
        finally:
            rules.MIND_JAB = real
        self.assertIn('You hit ', label)
        self.assertNotIn('jab', label)

    def test_no_psi_left_no_jab(self):
        st, ch, _ = first_fight('machine', 'psion', 11)
        ch['Psi'] = 0
        self.assertIsNone(fight.best_power(ch, {'Ac': 12, 'Wis': 0}))
        self.assertIn('You hit ', game.options(st)[0][0])


class TheRace(unittest.TestCase):
    def test_the_power_for_its_rounds_then_the_weapon(self):
        st, ch, _ = first_fight('machine', 'psion', 11)
        foe = {'Ac': 12, 'Wis': 0}
        p = fight.best_power(ch, foe)
        _, weapon = fight._weapon_per(ch, 12)
        self.assertGreater(p['Per'], weapon)
        hp = 3 * p['Per'] + 2 * weapon
        self.assertAlmostEqual(fight.rounds_to_win([ch], foe, hp), 5.0, places=6, msg='three jabs, then two swings')
        self.assertAlmostEqual(fight.rounds_to_win([ch], foe, 2 * p['Per']), 2.0, places=6)
        ch['Psi'] = 0
        self.assertAlmostEqual(fight.rounds_to_win([ch], foe, 2 * weapon), 2.0, places=6, msg='no psi: the weapon from the start')

    def test_nobody_can_hurt_them(self):
        st, ch, _ = first_fight('machine', 'psion', 11)
        ch['Psi'] = 0
        real = rules.attacks
        try:
            rules.attacks = lambda c: []
            self.assertEqual(fight.rounds_to_win([ch], {'Ac': 12, 'Wis': 0}, 10), 99)
        finally:
            rules.attacks = real

    def test_a_save_power_lands_for_half_on_a_save(self):
        ch = {'Level': 1, 'Abilities': {}, 'Role': 'x'}
        real = rules.powers, rules.amod
        try:
            rules.powers = lambda c: [{'Name': 'Boom', 'Dice': '2d6', 'Save': 'DEX', 'Abil': 'CON', 'Left': 2}]
            rules.amod = lambda c, a: 0
            p = fight.best_power(ch, {'Ac': 30, 'Wis': 0})
        finally:
            rules.powers, rules.amod = real
        dc = 8 + rules.prof(1)
        fails = 100 - dice.odds([(0, 'nerve')], dc)
        self.assertEqual((p['Pct'], p['Left'], p['Save']), (fails, 2, True))
        self.assertAlmostEqual(p['Per'], 7.0 * (fails + (100 - fails) / 2.0) / 100.0)


class TheNumbers(unittest.TestCase):
    def test_an_attack_power_is_its_chance_times_its_dice_and_a_heal_is_never_an_attack(self):
        ch = {'Level': 1, 'Abilities': {}, 'Role': 'x'}
        real = rules.powers, rules.amod
        try:
            rules.amod = lambda c, a: 0
            rules.powers = lambda c: [{'Name': 'Zap', 'Dice': '2d6', 'Abil': 'WIS', 'Left': 3, 'NoProf': True},
                                      {'Name': 'Mend', 'Dice': '4d6', 'Heal': '4d6', 'Abil': 'WIS', 'Left': 3}]
            p = fight.best_power(ch, {'Ac': 15, 'Wis': 0})
        finally:
            rules.powers, rules.amod = real
        pct = dice.odds([(0, 'WIS')], 15)
        self.assertEqual(p['Name'], 'Zap', 'a healing power never counts as damage')
        self.assertAlmostEqual(p['Per'], pct / 100.0 * 7.0)


class PsiAlwaysHasAUse(unittest.TestCase):
    def test_a_psion_with_a_power_paid_in_uses_still_jabs(self):
        st, ch, label = first_fight('changed', 'psion', 11)
        names = [p['Name'] for p in rules.powers(ch)]
        self.assertIn('Spore cloud', names)
        self.assertIn('Mind-jab', names, 'G5 s8: no psi point without a use')
        self.assertIn('You jab', label)

    def test_a_non_psion_never_jabs(self):
        st, ch, _ = first_fight('changed', 'tinker', 11)
        self.assertNotIn('Mind-jab', [p['Name'] for p in rules.powers(ch)])


if __name__ == '__main__':
    unittest.main()

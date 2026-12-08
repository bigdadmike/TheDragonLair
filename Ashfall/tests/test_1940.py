"""1.9.40 (BACKLOG-Ashfall #10): the companions' dice can wait for your click too."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from ashfall import chargen, fight, game, rng, settings  # noqa: E402


class CompanionDice(unittest.TestCase):
    def test_off_by_default_and_named(self):
        self.assertFalse(settings.DEFAULTS['RollForCompanions'])
        self.assertIn('RollForCompanions', settings.LABELS)

    def test_the_bots_pick_rolls_no_dice(self):
        """The window asks the bot what it will do before showing the die: asking must not use the game's dice."""
        rng.init(3)
        st, _ = game.new_game(chargen.quick('pure', 'warden', 'vault', 'Rook'), seed=3, tutor=False, start='hollow:board')
        st['Party'].append(game.make_companion(st, {'Id': 'tamsin', 'Name': 'Tamsin', 'Origin': 'pure', 'Role': 'rover', 'Background': 'scavver'}))
        fight.new_fight(st, [('rusthound', 2)])
        fight.start_turns(st)
        before = rng.state()
        for _ in range(3):
            fight.bot_command(st)
        self.assertEqual(rng.state(), before)


if __name__ == '__main__':
    unittest.main()

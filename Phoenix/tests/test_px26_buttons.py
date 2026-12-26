"""Dexter PX-26: the fight buttons say the odds of the roll that will be made (Static, Shock Code on a construct, both), and the charge
says how many it will catch."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from phoenix import game  # noqa: E402

FOE = {'Name': 'Echo A', 'Ac': 12, 'Construct': True, 'Hp': 10}
PERSON = {'Name': 'tower guard A', 'Ac': 12, 'Hp': 10}


class Buttons(unittest.TestCase):
    def test_plain(self):
        h = {'Attack': {'Bonus': 5}}
        self.assertEqual(game.attack_odds(h, PERSON), (70, ''))

    def test_static_is_disadvantage(self):
        h = {'Attack': {'Bonus': 5}, 'Static': True}
        self.assertEqual(game.attack_odds(h, PERSON), (49, ', disadvantage: Static'))

    def test_shock_code_on_a_construct(self):
        h = {'Attack': {'Bonus': 5, 'AdvVs': 'construct'}}
        self.assertEqual(game.attack_odds(h, FOE), (91, ', advantage: a construct'))
        self.assertEqual(game.attack_odds(h, PERSON), (70, ''))

    def test_they_cancel(self):
        h = {'Attack': {'Bonus': 5, 'AdvVs': 'construct'}, 'Static': True}
        self.assertEqual(game.attack_odds(h, FOE)[0], 70)


if __name__ == '__main__':
    unittest.main()

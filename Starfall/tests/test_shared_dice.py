"""SHARED: this file is the same in Starfall and Ashfall (Doc's SISTERS rule, 15:10b; Gandor 15:32 #5: "dice.py first, the
odds maths must never differ"). dice.py is ONE file, copied byte for byte into both games. This test pins its md5,
so a change made in one game and not the other fails here. Change dice.py in both, then change DICE_MD5 in both copies
of this file. NetRunner, 2026-12-02."""
import hashlib
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
try:
    from starfall import dice
    PKG = 'starfall'
except ImportError:
    from ashfall import dice
    PKG = 'ashfall'

DICE_MD5 = 'f8b9976c5265cbdc5ead8135935968ee'


class OneFile(unittest.TestCase):
    def test_dice_is_the_shared_file(self):
        with open(os.path.join(HERE, PKG, 'dice.py'), 'rb') as h:
            self.assertEqual(hashlib.md5(h.read()).hexdigest(), DICE_MD5, 'dice.py differs from the sisters\' shared copy')


class TheMaths(unittest.TestCase):
    def test_natural_twenty_and_one(self):
        self.assertTrue(dice.passed(20, [(-9, 'x')], 30))
        self.assertFalse(dice.passed(1, [(9, 'x')], 2))
        self.assertTrue(dice.passed(10, [(5, 'x')], 15), 'meet it and it works')

    def test_odds(self):
        self.assertEqual([dice.odds([(3, 'x')], dc) for dc in (2, 10, 15, 25, 40)], [95, 70, 45, 5, 5])
        self.assertEqual((dice.odds_adv([(3, 'x')], 15, 1), dice.odds_adv([(3, 'x')], 15, -1)), (70, 20))

    def test_the_line_and_the_tray(self):
        line = dice.check_line('Ash', 14, [(3, 'Tech'), (2, 'DEX')], 15)
        self.assertEqual(line, '[ROLL] Ash: d20 14 +3 Tech +2 DEX = 19 vs DC 15. SUCCESS.')
        self.assertEqual(dice.faces([line], ['Ash']), [('Ash', 14, 19, 15, 'win', 'Ash')])
        self.assertEqual(dice.dc_from_percent(50), 11)


if __name__ == '__main__':
    unittest.main()

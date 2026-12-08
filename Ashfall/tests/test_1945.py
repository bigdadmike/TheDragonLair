"""1.9.45 (acting Gandor 12-02): the psion's d8 and 1d6 Mind-jab; power cells kept back from trades like ammo."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from ashfall import barter, chargen, game, rng, rules  # noqa: E402


class Rulings1945(unittest.TestCase):
    def test_psion_is_d8_and_jabs_1d6(self):
        self.assertEqual(next(r for r in rules.content()['Roles'] if r['Id'] == 'psion')['HitDie'], 8)
        self.assertEqual(rules.MIND_JAB['Dice'], '1d6')

    def test_cells_go_with_ammo_after_cheaper_goods(self):
        rng.init(5)
        st, _ = game.new_game(chargen.quick('pure', 'warden', 'vault', 'Rook'), seed=5, tutor=False, start='hollow:board')
        inv = st['Party'][0]['Inventory']
        for k in list(inv):
            if rules.item(k) and rules.item(k)['Kind'] == 'goods':
                inv.pop(k)
        inv.update({'Power cell': 1, 'Scrap': 4, 'Jerky': 2, 'Water': 3})
        taken = barter._pay(st, 3)
        self.assertNotIn('Power cell', taken)


if __name__ == '__main__':
    unittest.main()

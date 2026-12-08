"""1.9.41 (owner 12-02, yes and yes): a nudge after two beatings in a row; stores take ammo and water last."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from ashfall import barter, chargen, fight, game, rng  # noqa: E402


def party():
    rng.init(5)
    st, _ = game.new_game(chargen.quick('pure', 'rover', 'vault', 'Rook'), seed=5, tutor=False, start='hollow:board')
    return st


def lose(st):
    fight.new_fight(st, [('rusthound', 2)])
    fight.start_turns(st)
    st['FightNext'] = {'Win': 'hollow:board', 'Lose': 'hollow:clinic', 'Flee': 'hollow:board', 'Talk': 'hollow:board'}
    for c in st['Party']:
        c['Hp']['cur'] = 0
    return game._fight_end(st)


class LossNudge(unittest.TestCase):
    def test_second_loss_in_a_row_says_rest_first_and_a_win_resets(self):
        st = party()
        one = '\n'.join(lose(st))
        self.assertNotIn('beatings in a row', one)
        two = '\n'.join(lose(st))
        self.assertIn('Two beatings in a row. Rest first', two)
        self.assertIn('you are level 1', two)
        self.assertIn('Three beatings', '\n'.join(lose(st)))
        st['LostRun'] = 0
        self.assertNotIn('beatings in a row', '\n'.join(lose(st)))


class AmmoKept(unittest.TestCase):
    def test_store_takes_other_goods_before_ammo_and_ammo_before_water(self):
        st = party()
        inv = st['Party'][0]['Inventory']
        for k in list(inv):
            if k in ('Ammo', 'Water', 'Scrap', 'Jerky', 'Ration bar', 'Trade goods'):
                inv.pop(k)
        inv.update({'Ammo': 20, 'Water': 5, 'Scrap': 3})
        taken = barter._pay(st, 3)
        self.assertNotIn('Ammo', taken)
        self.assertNotIn('Water', taken)
        inv.update({'Ammo': 20, 'Water': 5, 'Scrap': 3})
        taken = barter._pay(st, 1000)                # more than all of it: ammo goes before any water
        order = list(taken)
        self.assertLess(order.index('Scrap'), order.index('Ammo'))
        self.assertLess(order.index('Ammo'), order.index('Water'))


if __name__ == '__main__':
    unittest.main()

"""SF-13 (acting Gandor 12-02): the paper falls at the end of its day; a failed run at a picket line costs more than the toll."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import core, game, rng, ship, travel  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


class PaperAtTheEndOfItsDay(unittest.TestCase):
    def test_not_on_the_due_day_but_the_morning_after(self):
        st = game.load(FIX)
        st['Out'] = []
        st['Marks'] = 50000
        bal = st['Ship']['Balance']
        st['Day'] = st['Due']
        ship.month_end(st)
        self.assertEqual(st['Ship']['Balance'], bal)
        st['Day'] = st['Due'] + 1
        ship.month_end(st)
        self.assertLess(st['Ship']['Balance'], bal)


class PicketRun(unittest.TestCase):
    def run_failed(self, marks, cargo, ok=False):
        st = game.load(FIX)
        st['Out'] = []
        st['Marks'] = marks
        st['Ship']['Cargo'] = dict(cargo)
        st['Event'] = 'picket'
        old = core.check
        core.check = lambda *a, **k: ok
        try:
            travel.event_act(st, 'ev:runline')
        finally:
            core.check = old
        return st

    def test_fail_with_money_pays_the_toll_and_takes_hull(self):
        rng.init(3)
        st = self.run_failed(5000, {'ore': 2})
        rng.init(3)
        clean = self.run_failed(5000, {'ore': 2}, ok=True)
        self.assertEqual(clean['Marks'] - st['Marks'], 2000)
        self.assertLess(st['Ship']['Hp'], clean['Ship']['Hp'])
        self.assertIn('toll is taken anyway', ' '.join(st['Out']))

    def test_fail_without_money_loses_a_lot(self):
        rng.init(3)
        st = self.run_failed(500, {'ore': 2, 'provisions': 5})
        self.assertEqual(st['Ship']['Cargo']['provisions'], 4)
        rng.init(3)
        clean = self.run_failed(500, {'ore': 2, 'provisions': 5}, ok=True)
        self.assertEqual(st['Marks'], clean['Marks'])


if __name__ == '__main__':
    unittest.main()

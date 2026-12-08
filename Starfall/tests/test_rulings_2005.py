"""Gandor RULINGS 20:05, built by NetRunner (SF-rulings-2005): 1a the overhaul fund from day 168; 1b support is the default
on escort, picket and raid; 4 a patrol's wreck is returned for a tenth (standing +1) or cut (law -2, standing -3)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import commissions, game, rng, salvage, sector, ship, shipfight  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


def fresh():
    st = game.load(FIX)
    st['Out'], st['Screen'], st['Sub'] = [], 'port', ''
    st.pop('Pending', None)
    return st


class Overhaul(unittest.TestCase):
    def test_none_before_day_168(self):
        st = fresh()
        st['Day'] = 167
        self.assertEqual(ship.cycle_cost(st)[2], 0)
        st['Day'] = 168
        self.assertGreater(ship.cycle_cost(st)[2], 0)


class Support(unittest.TestCase):
    def test_default_on_fighting_commissions(self):
        st = fresh()
        for d in range(16, 60, 4):
            st['Day'] = d
            st.pop('Offers', None)
            for t in commissions.offers(st, sector.here(st)):
                self.assertEqual(t['Support'], t['Kind'] != 'courier', t['Kind'])


class PatrolWreck(unittest.TestCase):
    def beaten(self):
        st = fresh()
        foe = shipfight.make_foe('cutter', 'CH')
        shipfight.start(st, [foe], why='patrol')
        foe['Hull'], foe['Dead'] = 0, True
        shipfight._end(st, 'won')
        return st, foe

    def test_return_or_cut(self):
        st, foe = self.beaten()
        self.assertEqual(st['Wreck']['Owner'], 'CH')
        cmds = [c for _, c in game.options(st)]
        self.assertEqual(cmds[:2], ['wreck:return', 'salvage'])
        mk, rep = st['Marks'], st['Rep'].get('CH', 0)
        game.command(st, 'wreck:return')
        self.assertEqual(st['Marks'], mk + foe['Prize'] * 100 * 10 // 100)
        self.assertEqual(st['Rep']['CH'], rep + 1)
        self.assertNotIn('Wreck', st)

    def test_cutting_a_states_ship(self):
        st, foe = self.beaten()
        rep = st['Rep'].get('CH', 0)
        moved = []
        from starfall import law
        orig, law.move = law.move, lambda state, n, why: moved.append(n)
        orig_r, rng.randint = rng.randint, lambda a, b: 1
        try:
            salvage.cut(st)
        finally:
            law.move, rng.randint = orig, orig_r
        self.assertEqual(moved, [-2])
        self.assertEqual(st['Rep']['CH'], rep - 3)

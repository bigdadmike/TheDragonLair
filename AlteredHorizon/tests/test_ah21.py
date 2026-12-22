"""AH-21 (Gandor AH-20, 2026-12-08 18:12): restores need a source. (1) HUNTED (heat 8+), a lost sweep fight is a restore,
not the cell. (2) From tier 3, a fixer's run has Black ICE on the shortest way to the objective. NetRunner."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from altered import career, dice, game, netrun, rng, system  # noqa: E402


def person(seed=7, style='thick'):
    c = career.new(seed)
    for v in ['go', style, 'game', 'Nix', 'street', 'keep', 'runner']:
        assert career.answer(c, v), v
    return c


def template(tier, ice_on_way=True):
    nodes = [{'Id': 'n1', 'Kind': 'Gateway'}, {'Id': 'n2', 'Kind': 'Junction', 'IceId': 'bar-2' if ice_on_way else ''},
             {'Id': 'n3', 'Kind': 'Store', 'Objective': True}, {'Id': 'n4', 'Kind': 'Side', 'IceId': 'atk-2'}]
    return {'Id': 't', 'Name': 'T', 'Tier': tier, 'Entry': 'n1', 'Nodes': nodes,
            'Links': [{'A': 'n1', 'B': 'n2'}, {'A': 'n2', 'B': 'n3'}, {'A': 'n1', 'B': 'n4'}]}


def black_on_way(live):
    return [n['Id'] for n in live['Nodes'] if n['Id'] in ('n2', 'n3') and n['Ice'] and n['Ice']['Type'] == 'Black']


class BlackIceTests(unittest.TestCase):
    def test_tier_2_is_left_alone(self):
        live = system.new_instance(template(2), netrun.ice_catalog())
        self.assertEqual(netrun.black_on_the_path(live, 2), '')
        self.assertEqual(black_on_way(live), [])

    def test_tier_3_turns_the_ice_on_the_way_black(self):
        live = system.new_instance(template(3), netrun.ice_catalog())
        self.assertEqual(netrun.black_on_the_path(live, 3), 'n2')
        self.assertEqual(system.node(live, 'n2')['Ice']['Id'], 'blk-1')
        self.assertEqual(system.node(live, 'n4')['Ice']['Id'], 'atk-2')          # off the way: untouched

    def test_no_ice_on_the_way_puts_it_before_the_objective(self):
        live = system.new_instance(template(4, ice_on_way=False), netrun.ice_catalog())
        self.assertEqual(netrun.black_on_the_path(live, 4), 'n2')
        self.assertEqual(system.node(live, 'n2')['Ice']['Id'], 'blk-2')

    def test_tier_5_is_the_hardest_and_once_is_enough(self):
        live = system.new_instance(template(5), netrun.ice_catalog())
        netrun.black_on_the_path(live, 5)
        self.assertEqual(system.node(live, 'n2')['Ice']['Id'], 'blk-3')
        self.assertEqual(netrun.black_on_the_path(live, 5), '')

    def test_the_template_is_not_changed(self):
        t = template(3)
        live = system.new_instance(t, netrun.ice_catalog())
        netrun.black_on_the_path(live, 3)
        self.assertEqual(t['Nodes'][1]['IceId'], 'bar-2')


class HuntedFightTests(unittest.TestCase):
    def sweep(self, heat):
        st = game.new(person())
        d = game.here(st)
        st['Heat'][d['Power']] = heat
        was = dice.passed
        dice.passed = lambda *a, **k: False
        try:
            out = []
            game.spend(st, 1, out)
        finally:
            dice.passed = was
        return st

    def test_hunted_lost_fight_is_a_restore_not_the_cell(self):
        st = self.sweep(9)
        self.assertTrue(st.get('Fight'), 'a failed sweep starts a fight')
        self.assertFalse(hasattr(game, 'cell'))                       # GEM-707: Gandor took the cell out


if __name__ == '__main__':
    unittest.main()

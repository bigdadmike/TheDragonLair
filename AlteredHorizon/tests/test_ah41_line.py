"""AH-41 (Gandor desk 12-09, RULINGS-H3b s1): the Line goes on. From the second city the Gate offers every city you hold and, once a bill
has been paid where you stand, ONE new city; a flat 150; the new one is never a city you hold; 'gate' stays H2's door."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from altered import city, game  # noqa: E402
from test_ah07_gate import at_gate  # noqa: E402


def go(st, cmd):
    st['At'] = city.gate_id(st['City'])
    st['Creds'] = max(st['Creds'], 600)
    st['Watch'] = 0
    game.command(st, cmd)
    return st


class TheLine(unittest.TestCase):
    def test_first_city_offers_one_door_as_before(self):
        st = at_gate()
        cmds = [c for _, c in game.options(st) if c.startswith('gate')]
        self.assertEqual(cmds, ['gate'])

    def test_a_third_city_after_a_bill(self):
        st = go(at_gate(), 'gate')
        first, second = list(st['Elsewhere'])[0], st['City']['Name']
        st['At'] = city.gate_id(st['City'])
        cmds = [c for _, c in game.options(st) if c.startswith('gate')]
        self.assertEqual(cmds, ['gate'], 'no new city before a bill is paid here')
        st['PaidHere'] = 1
        cmds = [c for _, c in game.options(st) if c.startswith('gate')]
        self.assertEqual(cmds, ['gate', 'gate:new'])
        go(st, 'gate:new')
        third = st['City']['Name']
        self.assertNotIn(third, (first, second))
        self.assertEqual(st['Cities'], 3)
        self.assertEqual(st['Creds'], 600 - game.TICKET)
        st['At'] = city.gate_id(st['City'])
        names = [c for _, c in game.options(st) if c.startswith('gate')]
        self.assertEqual(len(names), 2, names)                     # back to either held city; no new one yet
        go(st, 'gate:%s' % first)
        self.assertEqual(st['City']['Name'], first)

    def test_heat_and_seen_wait_in_a_held_city(self):
        st = go(at_gate(), 'gate')
        second = st['City']['Name']
        st['Heat']['the Dock Unions'] = 4
        st['Seen'].append(3)
        st['PaidHere'] = 1
        go(st, 'gate:new')
        st['PaidHere'] = 1
        go(st, 'gate:%s' % second)
        self.assertEqual(st['City']['Name'], second)
        self.assertIn(3, st['Seen'])
        self.assertGreaterEqual(st['Heat'].get('the Dock Unions', 0), 1)

    def test_the_new_city_is_never_held(self):
        for seed in range(40):
            st = go(at_gate(seed=seed), 'gate')
            for _ in range(4):
                st['PaidHere'] = 1
                held = set(st['Elsewhere']) | {st['City']['Name']}
                go(st, 'gate:new')
                self.assertNotIn(st['City']['Name'], held, seed)


if __name__ == '__main__':
    unittest.main()

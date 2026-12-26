"""AH-44 (Shakespeare desk 12-09): a far city (the third on) says one of Shakespeare's three arrival lines (AH-42), picked by its seed;
the first and second cities do not."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from altered import city, game  # noqa: E402
from test_ah07_gate import at_gate  # noqa: E402


def go(st, cmd):
    st['At'] = city.gate_id(st['City'])
    st['Creds'] = max(st['Creds'], 600)
    st['Watch'] = 0
    st['Out'] = []
    game.command(st, cmd)
    return st


def far_said(st):
    lines = [f.replace('{city}', st['City']['Name']) for f in game.FAR_ARRIVAL]
    return [l for l in st['Out'] if l in lines]


class FarCity(unittest.TestCase):
    def test_the_third_city_says_a_far_line_and_the_second_does_not(self):
        st = go(at_gate(), 'gate')
        self.assertFalse(far_said(st))
        st['PaidHere'] = 1
        go(st, 'gate:new')
        said = far_said(st)
        self.assertEqual(len(said), 1, st['Out'])
        self.assertIn(st['City']['Name'], said[0])
        self.assertNotIn('{city}', said[0])

    def test_the_gate_s_doors_say_back_and_not_yet_then_new(self):
        st = go(at_gate(), 'gate')
        st['At'] = city.gate_id(st['City'])
        labels = [l for l, c in game.options(st) if c.startswith('gate')]
        self.assertEqual(len(labels), 1)
        self.assertIn('your face is still on file there', labels[0])
        self.assertIn('once you have paid your way here', labels[0])
        st['PaidHere'] = 1
        labels = [l for l, c in game.options(st) if c.startswith('gate')]
        self.assertEqual(len(labels), 2)
        self.assertNotIn('once you have paid', labels[0])
        self.assertIn('departures board', labels[1])


if __name__ == '__main__':
    unittest.main()

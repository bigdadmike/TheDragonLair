"""AH-07 step d (RULINGS-H2 s2; NetRunner 12-09): the Gate and the second city. A ticket on the Line, 150 creds and the night; a copy
held each crossing; the bill +10 a week per copy past two; heat stays in its city and cools a night while you are gone; every city has
the Gate, in a district the Transit Authority runs (Gandor 11:29: with none, the last district becomes theirs)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from altered import city, game  # noqa: E402
from test_h2 import fresh  # noqa: E402


def at_gate(seed=7, creds=600):
    st = fresh(seed)
    st['Creds'] = creds
    st['At'] = city.gate_id(st['City'])
    return st


class TheGate(unittest.TestCase):
    def test_every_city_has_one_gate(self):
        for seed in range(200):
            c = city.generate(seed)
            self.assertEqual(sum(1 for d in c['Districts'] if d.get('Gate')), 1, seed)
            self.assertIn('the Line', city.arrive(c['Districts'][city.gate_id(c)]))
            self.assertEqual(c['Districts'][city.gate_id(c)]['Power'], city.GATE_HOLDER, 'RULED 11:29: the TA runs the Gate district')

    def test_the_other_citys_gate_is_a_home(self):          # Gandor 11:58: danger 1-2 where a crosser sleeps
        for seed in range(300):
            b = city.other_city(city.generate(seed))
            self.assertIn(b['Districts'][city.gate_id(b)]['Danger'], (1, 2), seed)

    def test_the_other_city_is_another_and_the_same_every_time(self):
        a = city.generate(9)
        b1, b2 = city.other_city(a), city.other_city(a)
        self.assertNotEqual(a['Name'], b1['Name'])
        self.assertEqual(b1, b2)

    def test_no_ticket_no_door(self):
        st = at_gate(creds=100)
        self.assertNotIn('gate', [c for _, c in game.options(st)])
        st['Creds'] = 150
        self.assertIn('gate', [c for _, c in game.options(st)])
        st['At'] = next(d['Id'] for d in st['City']['Districts'] if not d.get('Gate'))
        self.assertNotIn('gate', [c for _, c in game.options(st)])

    def test_a_crossing(self):
        st = at_gate()
        first, night = st['City']['Name'], st['Night']
        st['Heat']['the Dock Unions'] = 5
        game.command(st, 'gate')
        self.assertNotEqual(st['City']['Name'], first)
        self.assertEqual(st['Night'], night + 1)
        self.assertEqual(st['Creds'], 600 - game.TICKET)
        self.assertEqual(st['Copies'], 1)
        self.assertEqual(st['Heat'], {}, 'heat does not cross')
        self.assertEqual(st['At'], city.gate_id(st['City']))
        kept = st['Elsewhere'][first]['Heat']['the Dock Unions']
        for _ in range(2):
            game.new_night(st, [])
        self.assertEqual(st['Elsewhere'][first]['Heat']['the Dock Unions'], kept - 2, 'it cools a point a night while you are gone')

    def test_back_again_finds_the_city_as_you_left_it(self):
        st = at_gate()
        first = st['City']
        game.command(st, 'gate')
        st['Creds'] = 600
        st['At'] = city.gate_id(st['City'])
        game.command(st, 'gate')
        self.assertIs(st['City'], first)
        self.assertEqual(st['Copies'], 2)

    def test_the_bill_rises_past_two_copies(self):
        st = fresh(7)
        for copies, bill in ((0, 250), (2, 250), (3, 260), (5, 280), (8, 310)):
            st['Copies'] = copies
            self.assertEqual(game.bill_now(st), bill)


if __name__ == '__main__':
    unittest.main()

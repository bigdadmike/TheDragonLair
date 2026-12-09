"""SF-70 (Gandor 12-09 12:08; NetRunner): (a) a repossession asks the LESSER of RepoPay and the balance left on the paper;
(b) the marks never go below zero: an unpaid charge goes onto the paper as arrears. Found on SF-60's voyage (seed 952219, day 310:
2,100 owed, the Trust asked 24,000, marks -13,646)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import core, game, ship  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


def fresh(marks):
    st = game.load(FIX)
    st['Out'] = []
    st['Marks'] = marks
    return st


def missed_twice(st):
    st['Ship']['Missed'] = 2
    st['Flags'] += ['first-payment']
    st['Day'] = st['Due'] + 1
    st['Cycle'] = st['Day'] + 100                       # no cycle costs in the way


class Repossession(unittest.TestCase):
    def test_a_near_paid_ship_is_asked_only_what_is_owed(self):
        st = fresh(3000)
        missed_twice(st)
        st['Ship']['Balance'] = 2100
        was = ship.payment_due
        ship.payment_due = lambda s: 99999               # the payment itself cannot be met
        try:
            ship.month_end(st)
        finally:
            ship.payment_due = was
        text = ' '.join(st['Out'])
        self.assertIn('Three in a row', text)
        self.assertNotIn('24,000', text)
        self.assertEqual(st['Ship']['Balance'], 0, text)
        self.assertEqual(st['Marks'], 3000 - int(2100 * 1.05), text)

    def test_the_full_ask_stays_when_more_is_owed(self):
        st = fresh(30000)
        missed_twice(st)
        ship.payment_due, was = (lambda s: 99999), ship.payment_due
        try:
            ship.month_end(st)
        finally:
            ship.payment_due = was
        self.assertIn('You pay %s on the spot' % core.mk(core.data()['Paper']['RepoPay']), ' '.join(st['Out']))


class NeverBelowZero(unittest.TestCase):
    def test_a_cycle_you_cannot_pay_goes_onto_the_paper(self):
        st = fresh(100)
        bal = st['Ship']['Balance']
        st['Day'] = st['Cycle']
        st['Due'] = st['Day'] + 30                       # no payment in the way
        w, life, over = ship.cycle_cost(st)
        ship.month_end(st)
        self.assertEqual(st['Marks'], 0)
        self.assertEqual(st['Ship']['Balance'], bal + (w + life + over - 100))
        self.assertTrue(any('The Trust puts it on the paper' in l for l in st['Out']))

    def test_the_command_guard_stops_any_charge_at_zero(self):
        st = fresh(0)
        st['Marks'] = -500
        bal = st['Ship']['Balance']
        game.command(st, 'nothing-legal')
        self.assertEqual(st['Marks'], 0)
        self.assertEqual(st['Ship']['Balance'], bal + 500)


if __name__ == '__main__':
    unittest.main()

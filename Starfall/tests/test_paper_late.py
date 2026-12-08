"""NetRunner for Gandor 2026-12-02 09:36: the late paper is not a bug, but the line must say why it was paid late.
"THE PAPER fell due on day 56 while you were in the Long. Paid on landing: 8,000." In port, taken that morning, as now."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import core, game, sector, ship, travel  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


def fresh(marks=500000):
    st = game.load(FIX)
    st['Out'] = []
    st['Marks'] = marks
    return st


def paper_lines(st):
    return [l for l in st['Out'] if 'PAPER' in l]


class LatePaper(unittest.TestCase):
    def test_landing_a_week_after_its_day_says_it_fell_due_in_the_long(self):
        st = fresh()
        due, pay, bal = st['Due'], ship.payment_due(st), st['Ship']['Balance']
        st['Day'] = due + 7
        ship.month_end(st, landing=True)
        self.assertEqual(paper_lines(st), ['THE PAPER fell due on day %d while you were in the Long. Paid at %s: %s. %s still owing.' % (
            due, sector.here(st)['Name'], core.mk(pay), core.mk(bal - pay))])
        self.assertEqual(st['Ship']['Balance'], bal - pay, 'paid, and no five percent: not a bug (Gandor)')

    def test_landing_the_morning_after_is_the_ordinary_line(self):
        st = fresh()
        st['Day'] = st['Due'] + 1
        ship.month_end(st, landing=True)
        self.assertTrue(paper_lines(st)[0].startswith('THE PAPER. Paid the Greyline Trust'))

    def test_in_port_it_is_the_ordinary_line_whatever_the_day(self):
        st = fresh()
        st['Day'] = st['Due'] + 7                    # a week waited in port
        ship.month_end(st)
        self.assertTrue(paper_lines(st)[0].startswith('THE PAPER. Paid the Greyline Trust'))

    def test_two_payments_fallen_in_one_long_trip_say_their_own_days(self):
        st = fresh()
        due, every = st['Due'], core.data()['Paper']['Every']
        st['Day'] = due + every + 3
        ship.month_end(st, landing=True)
        lines = paper_lines(st)
        self.assertEqual(len(lines), 2)
        self.assertIn('fell due on day %d ' % due, lines[0])
        self.assertIn('fell due on day %d ' % (due + every), lines[1])

    def test_landing_without_the_money_is_still_the_missed_line(self):
        st = fresh(marks=0)
        st['Day'] = st['Due'] + 7
        ship.month_end(st, landing=True)
        self.assertTrue(paper_lines(st)[0].startswith('THE PAPER. You cannot make the payment'))

    def test_settling_what_the_landing_announced_passes_landing(self):
        st = fresh()
        st['Day'] = st['Due'] + 7
        st['Owed'] = {'Landed': st['Day']}                 # Gandor 09:57: announced on landing, settled on leaving
        ship.settle(st)
        self.assertIn('while you were in the Long', paper_lines(st)[0])
        self.assertNotIn('Owed', st)


if __name__ == '__main__':
    unittest.main()

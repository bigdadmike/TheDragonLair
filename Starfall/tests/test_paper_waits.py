"""NetRunner for Gandor 2026-12-02 09:57 (HIGH): "on landing, the cycle and the paper are ANNOUNCED, not taken: 'The
Trust's office expects 8,000 before you lift.' They are SETTLED when the captain leaves port (lifts, or waits a day past
the landing day), whichever comes first. The port screen shows the line in the paper's colour until it is paid.
Sitting in port past a due day still settles that morning, as now. The late-paper line stays word for word." """
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import core, game, sector, ship, travel, trade  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


def landed_late(marks, cargo=None, days_after=3):
    """Saltmere, down on the pad days_after the paper's day, with the cycle due as well."""
    st = game.load(FIX)
    st['Out'] = []
    st['Marks'] = marks
    if cargo:
        st['Ship']['Cargo'] = dict(cargo)
    st['Day'] = st['Due'] + days_after
    st['Screen'] = 'port'
    travel.land(st)
    return st


def paid(st):
    return [l for l in st['Out'] if 'PAPER' in l]


class AnnouncedOnLanding(unittest.TestCase):
    def test_nothing_is_taken_on_the_pad_and_the_captain_is_told(self):
        st = landed_late(20000)
        marks_after_fees = st['Marks']
        bal = st['Ship']['Balance']
        self.assertEqual(paid(st), [], 'no PAPER line on landing')
        self.assertIn("The Trust's office expects %s before you lift." % core.mk(ship.payment_due(st)), st['Out'])     # 18:00 1c: the grace's half
        self.assertTrue(any(l.startswith("The crew's cycle is due before you lift: wages ") for l in st['Out']))
        self.assertEqual(st['Ship']['Balance'], bal)
        self.assertIn('Owed', st)
        head = game.view(st)['Text']
        self.assertTrue(any(l.startswith('Before you lift: the Trust expects %s' % core.mk(ship.payment_due(st))) for l in head), head)
        self.assertEqual(dict(game.ribbon(st))['Paper due'], 'day %d' % (st['Day'] - 3), 'the paper\'s day stands on the ribbon (red: past) until it is paid')
        self.assertEqual(st['Marks'], marks_after_fees)

    def test_a_full_hold_and_little_cash_sells_first_and_pays(self):
        st = landed_late(2000, cargo={'provisions': 8})
        self.assertEqual(paid(st), [])
        here = sector.here(st)
        st['Out'] = []
        while st['Ship']['Cargo'].get('provisions'):
            trade.sell(st, here, 'provisions', st['Ship']['Cargo']['provisions'])
        self.assertGreater(st['Marks'], 8000 + 6000, 'the goods are cash now')
        bal, due = st['Ship']['Balance'], ship.payment_due(st)
        st['Out'] = []
        dest = next(i for i in sector.reach(st, st['Ship']['Span']) if i != st['At'])
        travel.depart(st, dest)
        lines = paid(st)
        self.assertTrue(lines and lines[0].startswith('THE PAPER fell due on day'), lines)
        self.assertIn('while you were in the Long. Paid as you lifted from %s:' % here['Name'], lines[0], 'the late line, word for word (Doc 10:57)')
        self.assertEqual(st['Ship']['Balance'], bal - due)
        self.assertNotIn('Owed', st)

    def test_lifting_without_the_money_misses(self):
        st = landed_late(9000)
        st['Marks'] = 100
        st['PaperFalls'] = ship.GRACE                 # past the Trust's grace (18:00 1c): a first miss raises the balance
        st['Out'] = []
        dest = next(i for i in sector.reach(st, st['Ship']['Span']) if i != st['At'])
        bal = st['Ship']['Balance']
        travel.depart(st, dest)
        self.assertTrue(any(l.startswith('THE PAPER. You cannot make the payment') for l in st['Out']))
        self.assertGreater(st['Ship']['Balance'], bal)

    def test_a_day_waited_settles_it(self):
        st = landed_late(20000)
        st['Out'] = []
        day = st['Day']
        game.command(st, 'wait:1')
        self.assertEqual(st['Day'], day + 1)
        self.assertTrue(paid(st), st['Out'])
        self.assertNotIn('Owed', st)

    def test_a_week_waited_settles_it_and_says_it_fell_due_in_the_long(self):
        st = landed_late(20000)
        st['Out'] = []
        game.command(st, 'wait')                          # 'Wait a week in port.'
        self.assertIn('while you were in the Long', ' '.join(paid(st)))
        self.assertNotIn('Owed', st)

    def test_landing_with_nothing_due_says_nothing(self):
        st = game.load(FIX)
        st['Out'] = []
        st['Marks'] = 20000
        st['Day'] = st['Due'] - 5
        st['Cycle'] = st['Day'] + 3
        travel.land(st)
        self.assertNotIn('Owed', st)
        self.assertFalse([l for l in st['Out'] if 'before you lift' in l])


    def test_two_cycles_fallen_in_one_trip_are_announced_as_what_will_be_taken(self):
        st = game.load(FIX)
        st['Out'] = []
        st['Marks'] = 50000
        st['Day'] = st['Cycle'] + core.data()['Paper']['Every'] + 2
        cycle, pay = ship.owed(st)
        one = sum(ship.cycle_cost(st))
        self.assertEqual(cycle, 2 * one)
        before = st['Marks']
        st['Owed'] = {'Landed': st['Day']}
        ship.settle(st)
        self.assertEqual(before - st['Marks'], cycle + pay, 'what was announced is what is taken')

    def test_the_first_payments_scene_comes_first_then_she_lifts(self):
        st = landed_late(20000, days_after=3)
        st['Flags'] = [f for f in st['Flags'] if f not in ('first-payment', 'first-missed')]
        dest = next(i for i in sector.reach(st, st['Ship']['Span']) if i != st['At'])
        st['Out'] = []
        game.command(st, 'sub:chart')
        game.command(st, 'go:%s' % dest)
        self.assertEqual(st['Screen'], 'scene', 'the Trust scene, in port')
        self.assertEqual(st.get('GoAfter'), dest)
        for _ in range(12):
            if st['Screen'] != 'scene':
                break
            game.command(st, game.view(st)['Options'][0]['Cmd'])
        self.assertNotIn('GoAfter', st)
        self.assertNotEqual(st['Screen'], 'scene')
        self.assertTrue(st['At'] == dest or st['Screen'] in ('arrive', 'port', 'fight'), (st['At'], st['Screen']))


if __name__ == '__main__':
    unittest.main()

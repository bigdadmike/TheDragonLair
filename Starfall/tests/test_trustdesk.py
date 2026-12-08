"""Gandor RULINGS 18:00 item 3 (owner 17:48), built by NetRunner: REFINANCING at a Trust office (a hub). Up to 15% of her
unmortgaged value (Admin STANDARD; a miss, 10%), a 5% fee, the payment up by a fiftieth of the draw; once every 168
days, never while a payment is missed."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import game, rng, sector, ship, trustdesk  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


def at(name='Anchorhold'):
    st = game.load(FIX)
    st['At'] = next(s['Id'] for s in st['Sector']['Systems'] if s['Name'] == name)
    st['Out'], st['Screen'], st['Sub'] = [], 'port', ''
    st.pop('Pending', None)
    return st


def with_roll(n, fn):
    orig = rng.randint
    rng.randint = lambda a, b: n
    try:
        fn()
    finally:
        rng.randint = orig


class Refinance(unittest.TestCase):
    def test_offered_at_a_hub_with_its_numbers(self):
        st = at()
        o = dict((c, t) for t, c in game.options(st))
        self.assertIn('refi', o)
        u = ship.price_used(st['Ship']['Hull']) - st['Ship']['Balance']
        self.assertIn('{:,} mk'.format(u * 15 // 100), o['refi'])

    def test_not_at_a_farm(self):
        st = at('Kettle')
        self.assertNotIn('refi', [c for _, c in game.options(st)])

    def test_a_pass_draws_fifteen(self):
        st = at()
        u, bal, pay, mk = trustdesk.unmortgaged(st), st['Ship']['Balance'], st['Ship']['Payment'], st['Marks']
        with_roll(20, lambda: game.command(st, 'refi'))
        draw = u * 15 // 100
        self.assertEqual(st['Ship']['Balance'], bal + draw)
        self.assertEqual(st['Marks'], mk + draw - draw * 5 // 100)
        self.assertEqual(st['Ship']['Payment'], pay + draw // 50)

    def test_a_miss_draws_ten(self):
        st = at()
        u, bal = trustdesk.unmortgaged(st), st['Ship']['Balance']
        with_roll(2, lambda: game.command(st, 'refi'))
        self.assertEqual(st['Ship']['Balance'], bal + u * 10 // 100)

    def test_once_in_168_days_and_never_while_missed(self):
        st = at()
        with_roll(20, lambda: game.command(st, 'refi'))
        self.assertNotIn('refi', [c for _, c in game.options(st)])
        self.assertIn('once every 168 days', trustdesk.why_not(st, sector.here(st)))
        st['Day'] += 168
        self.assertEqual(trustdesk.why_not(st, sector.here(st)), '')
        st['Ship']['Missed'] = 1
        self.assertEqual(trustdesk.why_not(st, sector.here(st)), 'not while a payment is missed')

"""Gandor RULINGS 18:00 item 2 (owner 17:48), built by NetRunner (v1, commissions): the terms on the table. Three tries,
Broker or Persuade against DC 12 (+2 a try after the first); a pass moves a term one step, a fail by 5 costs a try, a
natural 1 worsens the term and the client may walk (1 in 3). Each contract states 1-2 hard parts, +15% each met. The
commission board is at every port with a board."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import commissions, game, negotiate, rng, sector  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


def at(name='Anchorhold'):
    st = game.load(FIX)
    st['At'] = next(s['Id'] for s in st['Sector']['Systems'] if s['Name'] == name)
    st['Out'], st['Screen'], st['Sub'] = [], 'port', ''
    st.pop('Pending', None)
    st['Difficulty'] = 'thick'
    return st


class rolls:
    def __init__(self, *seq):
        self.seq = list(seq)

    def __enter__(self):
        self.orig = rng.randint
        rng.randint = lambda a, b: self.seq.pop(0) if self.seq else self.orig(a, b)

    def __exit__(self, *a):
        rng.randint = self.orig


def first_offer(st):
    offers = commissions.offers(st, sector.here(st))
    return offers, negotiate.ensure(offers[0])


class Table(unittest.TestCase):
    def test_every_port_with_a_board_has_the_hall(self):
        st = at('Kettle')
        self.assertIn('sub:hall', [c for _, c in game.options(st)])

    def test_the_terms_and_their_odds(self):
        st = at()
        offers, t = first_offer(st)
        game.command(st, 'sub:hall')
        game.command(st, 'sub:job:0')
        cmds = [c for _, c in game.options(st)]
        self.assertEqual(cmds[0], 'sign:0')
        for term in ('pay', 'advance', 'salvage', 'deadline', 'allowance'):
            self.assertIn('push:0:%s' % term, cmds)
        self.assertTrue(any('THE HARD PART' in l for l in game.view(st)['Text']))
        self.assertTrue(1 <= len(t['Hard']) <= 2)

    def test_a_pass_moves_one_step_and_the_dc_rises(self):
        st = at()
        offers, t = first_offer(st)
        pay = t['Pay']
        with rolls(20):
            negotiate.push(st, offers, t, 'pay')
        self.assertEqual(t['Pay'], int(pay * 1.1))
        self.assertEqual(t['Tries'], 2)
        self.assertEqual(negotiate.dc(t), 14)
        with rolls(20):
            negotiate.push(st, offers, t, 'advance')
        self.assertEqual(t['Advance'], 25)

    def test_fail_by_five_costs_a_try(self):
        st = at()
        offers, t = first_offer(st)
        with rolls(2):
            negotiate.push(st, offers, t, 'pay')
        self.assertEqual(t['Tries'], 1)

    def test_a_natural_one_worsens_and_may_walk(self):
        st = at()
        offers, t = first_offer(st)
        pay = t['Pay']
        with rolls(1, 2):                       # the 1, then the walk roll (1 in 3): stays
            negotiate.push(st, offers, t, 'pay')
        self.assertEqual(t['Pay'], int(pay * 0.9))
        self.assertTrue(t['Wary'])
        self.assertIn(t, offers)
        with rolls(1, 1):                       # the walk
            negotiate.push(st, offers, t, 'salvage')
        self.assertNotIn(t, offers)

    def test_signing_pays_the_advance_and_the_allowance(self):
        st = at()
        offers, t = first_offer(st)
        if t['Kind'] == 'courier':
            st['Ship']['Cargo'] = {}
        t['Advance'], t['Allowance'] = 50, True
        mk = st['Marks']
        commissions.sign(st, t)
        self.assertEqual(st['Marks'], mk + t['Pay'] // 2 + negotiate.allowance(t))
        self.assertEqual(st['Job']['Paid'], t['Pay'] // 2)


class HardParts(unittest.TestCase):
    def test_each_met_pays_fifteen_percent_and_the_advance_is_off(self):
        st = at()
        offers, t = first_offer(st)
        t['Hard'], t['Advance'] = ['time', 'losses'], 50
        st['Ship']['Cargo'] = {}
        commissions.sign(st, t)
        job = st['Job']
        mk = st['Marks']
        st['Ship']['Hp'] = st['Ship']['MaxHp']
        commissions._close(st, True)
        self.assertEqual(st['Marks'] - mk, job['Pay'] - job['Pay'] // 2 + 2 * (job['Pay'] * 15 // 100))

    def test_late_and_battered_is_no_bonus(self):
        st = at()
        offers, t = first_offer(st)
        t['Hard'] = ['time', 'losses']
        st['Ship']['Cargo'] = {}
        commissions.sign(st, t)
        job = st['Job']
        st['Day'] = job['By'] + 1
        st['Ship']['Hp'] = 1
        mk = st['Marks']
        commissions._close(st, True)
        self.assertEqual(st['Marks'] - mk, job['Pay'])
        self.assertTrue(any(l.startswith('Not met:') for l in st['Out']))

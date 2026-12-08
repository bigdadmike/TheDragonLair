"""Gandor RULINGS 19:00, built by NetRunner (SF-rulings-1900): (1) no rival crew works her pair before day 56; (3) a job
past one span pays 950 a day for each span past the first; (4) a hit through the shields takes a system on 17+, and I am
a master is no longer -2 to checks; Selwood's base is 20% (+10 if poor); Shakespeare's grace tokens."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import career, core, game, jobs, rivals, rng, sector, ship, systems  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


def fresh():
    st = game.load(FIX)
    st['Out'], st['Screen'], st['Sub'] = [], 'port', ''
    st.pop('Pending', None)
    return st


class ThePair(unittest.TestCase):
    def test_no_crew_on_her_pair_before_day_56(self):
        st = fresh()
        a, b = st['At'], next(i for i in sector.reach(st, 1) if i != st['At'])
        orig = rivals.worth_a_rival
        rivals.worth_a_rival = lambda state, s, d: True
        try:
            for _ in range(10):
                rivals.worked(st, a, b, 'provisions')
            self.assertEqual(rivals.on_pair(st, a, b), [], 'day 16: hers alone')
            st['Day'] = 56
            rivals.worked(st, a, b, 'provisions')
            self.assertTrue(rivals.on_pair(st, a, b), 'day 56: a crew may come')
        finally:
            rivals.worth_a_rival = orig


class HerWay(unittest.TestCase):
    def test_past_one_span_pays_by_the_span(self):
        st = fresh()
        st['Ship']['Span'] = 2
        seen = False
        for d in range(16, 40):
            st['Day'] = d
            for j in jobs.board(st, sector.here(st)):
                spans = sector.distance(st, st['At'], j['Place'])
                p = jobs.PRICE[j['Verb']] * (3 if sector.get(st, j['Place'])['Danger'] >= 3 else 2) // 2 * (2 if jobs.VERBS[j['Verb']].get('Illegal') else 1)
                self.assertEqual(j['Pay'], (p + 950 * 7 * max(0, spans - 1)) // 50 * 50, j)
                seen = seen or spans > 1
        self.assertTrue(seen, 'a two-span drive sees a job two spans out')


class Master(unittest.TestCase):
    def test_no_minus_two(self):
        st = fresh()
        st['Difficulty'] = 'master'
        st['Out'] = []
        rng.init(3)
        core.check(st, 'Admin', 12, 'a form')
        self.assertNotIn('master setting', ' '.join(st['Out']))
        self.assertEqual(career.STYLES['master'][1], 0)
        self.assertIn('one save', career.STYLES['master'][2])


class TheHit(unittest.TestCase):
    def test_sixteen_misses_seventeen_hits(self):
        for roll, hurt in ((16, False), (17, True)):
            st = fresh()
            seq = [roll, 2]
            orig = rng.randint
            rng.randint = lambda a, b: seq.pop(0)
            try:
                systems.hit(st)
            finally:
                rng.randint = orig
            self.assertEqual(bool(systems.damaged(st['Ship'])), hurt, roll)


class GraceWords(unittest.TestCase):
    def test_shakespeares_tokens_and_the_ship_at_the_first_payment(self):
        st = fresh()
        st['Difficulty'] = 'thick'
        self.assertEqual(ship.plan_words(st), ' The first three payments are 4,000 mk each. The full payment starts after.')
        self.assertIn('the Trust will wait', ship.grace_line(st))
        st['Day'] = st['Due'] + 1
        ship.announce(st)
        self.assertIn('%s> The log has the first payment at 4,000 mk. The log has the Trust waiting.' % st['Ship']['Name'], st['Out'])

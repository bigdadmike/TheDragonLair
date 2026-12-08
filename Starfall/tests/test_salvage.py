"""Gandor RULINGS 18:20 item 2 (owner 18:09), built by NetRunner (v1): the wreck of a fight won against lawful prey, one
try: 1 day, Sensors STANDARD then Mechanic or Engineer STANDARD; a d6 of spares, cargo, fuel, ship parts, or her log
and a lot of salvage."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import game, rng, salvage, shipfight, specialty, travel  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


def won(why='pirates'):
    st = game.load(FIX)
    st['Out'], st['Screen'], st['Sub'] = [], 'port', ''
    st.pop('Pending', None)
    foe = shipfight.make_foe('raider', 'LL')
    shipfight.start(st, [foe], why=why)
    foe['Hull'], foe['Dead'] = 0, True
    shipfight._end(st, 'won')
    return st


class rolls:
    def __init__(self, *seq):
        self.seq = list(seq)

    def __enter__(self):
        self.orig = rng.randint
        rng.randint = lambda a, b: self.seq.pop(0) if self.seq else min(b, max(a, 10))

    def __exit__(self, *a):
        rng.randint = self.orig


class TheWreck(unittest.TestCase):
    def test_a_pirate_beaten_leaves_a_wreck_and_a_button(self):
        st = won()
        self.assertIn('Wreck', st)
        self.assertEqual([c for _, c in game.options(st)][0], 'salvage')
        self.assertTrue(any('drifts, dark' in l for l in st['Out']))

    def test_a_patrol_is_not_hers(self):
        st = won('patrol')                       # Gandor 20:05 4: a state's wreck, with an owner (tests/test_rulings_2005.py)
        self.assertTrue(st['Wreck'].get('Owner'))

    def test_one_try_and_a_day(self):
        st = won()
        day = st['Day']
        with rolls(20, 20, 1, 4):               # Sensors, cut, d6 = 1: spares 1d6 = 4
            game.command(st, 'salvage')
        self.assertEqual(st['Day'], day + 1)
        self.assertNotIn('Wreck', st)
        self.assertNotIn('salvage', [c for _, c in game.options(st)])

    def test_the_yields(self):
        for d6, check in ((1, lambda st, s0: st['Ship']['Spares'] == s0['spares'] + 4),
                          (3, lambda st, s0: sum(st['Ship']['Cargo'].values()) == s0['cargo'] + 1),
                          (4, lambda st, s0: st['Ship']['Fuel'] == min(st['Ship']['MaxFuel'], s0['fuel'] + 1)),
                          (5, lambda st, s0: 'shipparts' in [l['Id'] for l in specialty.lots(st)]),
                          (6, lambda st, s0: 'salvage' in [l['Id'] for l in specialty.lots(st)])):
            st = won()
            st['Ship']['Cargo'] = {}
            s0 = {'spares': int(st['Ship'].get('Spares', 0)), 'cargo': 0, 'fuel': st['Ship']['Fuel']}
            with rolls(20, 20, d6, 4):
                salvage.cut(st)
            self.assertTrue(check(st, s0), (d6, st['Out']))

    def test_a_miss_finds_nothing(self):
        st = won()
        with rolls(1):
            salvage.cut(st)
        self.assertIn('The sensors find nothing but cold metal.', st['Out'])

    def test_lifting_leaves_it(self):
        st = won()
        dest = next(i for i in travel.sector.reach(st, st['Ship']['Span']) if i != st['At'])
        travel.depart(st, dest)
        self.assertNotIn('Wreck', st)

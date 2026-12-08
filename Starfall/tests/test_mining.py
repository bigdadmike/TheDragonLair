"""Gandor RULINGS 18:20 item 1 and 19:00 (owner 18:09), built by NetRunner: MINING. The drill and refinery (a tier-1 ship
node, 15,000, 14 days; a lot of the hold), every portless rock and half the mine ports' belts, 2 days a try and a quarter
span of fuel, Pilot STANDARD once a rock, Engineer STANDARD for 1d3 lots (+1 per 5 over), a natural 1 a collapse,
2d6 lots a rock, a Charter permit (500, Admin EASY), and at danger 3+ a claim-jumper on 1 in 6."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import game, mining, rng, sector, tech, trade  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


def at_rock(charter=False, danger=None):
    st = game.load(FIX)
    st['Out'], st['Screen'], st['Sub'] = [], 'port', ''
    st.pop('Pending', None)
    rocks = [s for s in st['Sector']['Systems'] if not s.get('Pattern') and (s.get('Faction') == 'CH') == charter]
    s = rocks[0]
    if danger is not None:
        s['Danger'] = danger
    st['At'] = s['Id']
    tech.book(st)['Done'].append('drill')
    st['Ship']['Cargo'], st['Ship']['Fuel'] = {}, 4
    return st, s


class rolls:
    def __init__(self, *seq):
        self.seq = list(seq)

    def __enter__(self):
        self.orig = rng.randint
        rng.randint = lambda a, b: self.seq.pop(0) if self.seq else min(b, max(a, 10))

    def __exit__(self, *a):
        rng.randint = self.orig


class TheGear(unittest.TestCase):
    def test_a_tier_one_ship_node_that_takes_a_lot(self):
        n = tech.node('drill')
        self.assertEqual((n['Branch'], n['Tier'], n['Cost'], n['Days']), ('ship', 1, 15000, 14))
        st, s = at_rock()
        holds = st['Ship']['Holds']
        tech.book(st)['Fit'].append('drill')
        yard = next(x for x in st['Sector']['Systems'] if x.get('Yard'))
        tech.fit(st, yard)
        self.assertEqual(st['Ship']['Holds'], holds - 1)

    def test_no_gear_no_button(self):
        st, s = at_rock()
        tech.book(st)['Done'].remove('drill')
        self.assertNotIn('mine', [c for _, c in game.options(st)])


class ATry(unittest.TestCase):
    def test_close_once_then_cut_1d3_plus_one_per_five(self):  # (the 1 in 100 old thing rolls after the cut: the 2 here)
        st, s = at_rock()
        self.assertIn('mine', [c for _, c in game.options(st)])
        day = st['Day']
        with rolls(6, 6, 20, 15, 50, 2):        # the rock 2d6 = 12; Pilot 20 closes; Engineer 15; no old thing (50); 1d3 = 2
            game.command(st, 'mine')
        self.assertEqual(st['Day'], day + 2)
        r = st['Rocks'][s['Id']]
        self.assertTrue(r['Closed'])
        eng = trade.best(st, 'Engineer')
        from starfall import core
        total = 15 + sum(a for a, _ in core.skill_parts(eng, 'Engineer'))
        want = 2 + max(0, (total - 12) // 5)
        self.assertEqual(st['Ship']['Cargo'].get('ore'), want)
        self.assertEqual(r['Left'], 12 - want)
        with rolls(15, 50, 1):                   # closed already: only the Engineer rolls
            game.command(st, 'mine')
        self.assertGreater(st['Ship']['Cargo']['ore'], want)

    def test_a_natural_20_is_rare_metals_and_1_in_100_an_old_thing(self):
        from starfall import specialty
        st, s = at_rock()
        with rolls(6, 6, 20, 20):
            game.command(st, 'mine')
        self.assertEqual([l['Id'] for l in specialty.lots(st)], ['raremetals'])
        with rolls(15, 1):
            game.command(st, 'mine')
        self.assertEqual([l['Id'] for l in specialty.lots(st)], ['raremetals', 'relics'])

    def test_a_full_hold_has_no_button(self):
        st, s = at_rock()
        st['Ship']['Cargo'] = {'ore': st['Ship']['Holds']}
        self.assertNotIn('mine', [c for _, c in game.options(st)])

    def test_a_quarter_span_a_try(self):
        st, s = at_rock()
        fuel = st['Ship']['Fuel']
        for _ in range(4):
            with rolls(6, 6, 20, 2, 1):
                game.command(st, 'mine')
        self.assertEqual(st['Ship']['Fuel'], fuel - 1)

    def test_a_natural_one_collapses(self):
        st, s = at_rock()
        hp = st['Ship']['Hp']
        with rolls(6, 6, 20, 1, 1, 4):          # close, then a 1: the slab, the hull (d2 = 1), 4 hull
            game.command(st, 'mine')
        self.assertEqual(st['Ship']['Hp'], hp - 4)
        self.assertTrue(any('The rock splits.' in l for l in st['Out']))

    def test_a_rock_runs_out(self):
        st, s = at_rock()
        st['Ship']['Holds'] = 40
        with rolls(1, 1, 20, 15, 50, 3):        # a rock of 2: the first good cut takes it all
            game.command(st, 'mine')
        self.assertEqual(st['Rocks'][s['Id']]['Left'], 0)
        self.assertNotIn('mine', [c for _, c in game.options(st)])


class TheCharter(unittest.TestCase):
    def test_a_charter_rock_wants_a_permit(self):
        st, s = at_rock()
        s['Faction'] = 'CH'                     # a Charter rock, for the test
        self.assertIn('No permit', dict((c, t) for t, c in game.options(st))['mine'])
        from starfall import law
        before = law.law(st) if hasattr(law, 'law') else None
        moved = []
        orig = law.move
        law.move = lambda state, n, why: moved.append((n, why))
        try:
            with rolls(6, 6, 20, 2, 1):         # ... the Charter's 1 in 6 comes up 1
                game.command(st, 'mine')
        finally:
            law.move = orig
        self.assertEqual(moved, [(-1, 'mining a Charter rock without a permit')])
        st['Marks'] = 10000
        with rolls(15):
            mining.permit(st)
        self.assertTrue(mining.permitted(st, s))
        self.assertNotIn('No permit', dict((c, t) for t, c in game.options(st))['mine'])


class Jumpers(unittest.TestCase):
    def test_danger_three_one_in_six(self):
        st, s = at_rock(danger=3)
        with rolls(6, 6, 20, 2, 1):             # ... the claim-jumper's 1 in 6 comes up 1
            game.command(st, 'mine')
        self.assertEqual(st['Screen'], 'fight')
        self.assertTrue(any('Our claim' in l for l in st['Out']))

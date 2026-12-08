"""NetRunner (2026-12-02): Gandor GM-DESIGN s22, THE EXCHANGE OF THE TAIL (a port of SH2's exchange.py, ruled 16:54 #10).
Six houses; blocks of 1,000 mk at a 1% fee; every 28 days a settlement (drift, noise, a shock) and a dividend; moves by a
hash of the seed and the day, never the dice; reading the floor tells you the next shock one time in three."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import core, exchange, game, rng, trade  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


def floor(name='Anchorhold', marks=20000):
    st = game.load(FIX)
    st['Out'], st['Sub'], st['Marks'] = [], '', marks
    st['At'] = next(s['Id'] for s in st['Sector']['Systems'] if s['Name'] == name)
    return st


def go(st, cmd):
    st['Out'] = []
    game.command(st, cmd)
    return st['Out']


class Where(unittest.TestCase):
    def test_floors(self):
        st = floor()
        n = {s['Name']: s for s in st['Sector']['Systems']}
        for name in ('Anchorhold', 'Saltmere', 'Vellum', 'Redoubt', 'Ostrel Hub', 'Causeway'):
            self.assertTrue(exchange.floor_here(n[name]), name)
        for name in ('Kettle', 'Slag', 'Scuttle'):
            self.assertFalse(exchange.floor_here(n[name]), name)
        self.assertIn('sub:exchange', [c for _, c in game.options(st)])


class Blocks(unittest.TestCase):
    def test_buy_and_sell_a_block(self):
        st = floor()
        go(st, 'sub:exchange')
        go(st, 'ex:buy:TR')
        self.assertEqual(st['Marks'], 20000 - 1010)
        self.assertEqual(exchange.worth(st, 'TR'), 1000)
        out = go(st, 'ex:sell:TR')
        self.assertEqual(st['Marks'], 20000 - 1010 + 990)
        self.assertEqual(exchange.worth(st, 'TR'), 0)
        self.assertTrue(any('-20 mk on what it cost you' in l for l in out), out)

    def test_no_marks_no_block(self):
        st = floor(marks=900)
        go(st, 'sub:exchange')
        self.assertFalse([c for _, c in game.options(st) if c.startswith('ex:buy')])


class Settling(unittest.TestCase):
    def test_every_28_days_by_the_hash_not_the_dice(self):
        st = floor()
        exchange.ensure(st)
        rng.init(5)
        before = rng.state()['Draws']
        st['Day'] = 29
        exchange.settle(st)
        self.assertEqual(rng.state()['Draws'], before)
        self.assertEqual(st['Exchange']['Next'], 57)
        moved = [h['Id'] for h in exchange.houses() if st['Exchange']['Prices'][h['Id']] != 100.0]
        self.assertEqual(len(moved), 6)
        p = dict(st['Exchange']['Prices'])
        exchange.settle(st)
        self.assertEqual(st['Exchange']['Prices'], p, 'once a settlement')

    def test_the_same_seed_the_same_market(self):
        a, b = floor(), floor()
        for st in (a, b):
            exchange.ensure(st)
            st['Day'] = 200
            exchange.settle(st)
        self.assertEqual(a['Exchange']['Prices'], b['Exchange']['Prices'])

    def test_a_dividend_in_marks(self):
        st = floor()
        go(st, 'sub:exchange')
        go(st, 'ex:buy:TR')
        m = st['Marks']
        st['Day'] = 29
        out = exchange.settle(st)
        self.assertGreater(st['Marks'], m)
        self.assertTrue(any('pays its dividend' in l for l in out))

    def test_the_years_by_the_sim(self):
        """s22.3's medians, a year's hold of each house over 2,000 seeds, within 3 points."""
        want = {'TR': 10.6, 'OS': 7.9, 'CV': 12.3, 'DO': 13.3, 'HC': 12.1, 'CA': 9.6}
        for h in exchange.houses():
            r = []
            for seed in range(2000):
                st = {'Seed': seed}
                price, cash = 100.0, 0.0
                for k in range(13):
                    price *= 1 + exchange.move(st, h, 29 + 28 * k)[0] / 100.0
                    cash += price * h['Dividend'] / 100.0
                r.append(price + cash - 100)
            r.sort()
            self.assertLess(abs(r[1000] - want[h["Id"]]), 3, (h["Id"], r[1000]))

    def test_a_ticker_runs_in_the_log_when_you_hold(self):
        st = floor()
        go(st, 'sub:exchange')
        go(st, 'ex:buy:CA')
        st['Out'] = []
        st['Day'] = 28
        trade.tick(st, 1)
        st['Day'] = 29
        trade.tick(st, 1)
        self.assertTrue(any('Compact Arms Board' in l for l in st['Out']), st['Out'])


class Reading(unittest.TestCase):
    def test_once_a_cycle_and_true_when_it_speaks(self):
        st = floor()
        go(st, 'sub:exchange')
        real = core.check
        core.check = lambda *a, **k: True
        try:
            found = None
            for seed in range(40):
                st2 = floor()
                st2['Seed'] = seed
                go(st2, 'sub:exchange')
                go(st2, 'ex:read')
                tip = st2['Exchange'].get('Tip')
                if tip and tip[1]:
                    found = (st2, tip)
                    break
        finally:
            core.check = real
        self.assertIsNotNone(found)
        st2, tip = found
        self.assertNotIn('ex:read', [c for _, c in game.options(st2)], 'once a cycle')
        h = exchange.house(tip[1])
        shock = exchange.move(st2, h, tip[0])[1]
        self.assertEqual(tip[2], 'up' if shock > 0 else 'down')


if __name__ == '__main__':
    unittest.main()

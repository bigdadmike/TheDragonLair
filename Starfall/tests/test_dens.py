"""NetRunner (2026-12-02): Gandor GM-DESIGN s23, Starfall's dens on the shared engine: where they are, the house limit,
the bets with their odds, cheating and being caught, Mister Selwood's loan and his goons, Cotter's pawn shop."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import den, dens, game, law, rng, travel  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


def at(name):
    st = game.load(FIX)
    st['Out'], st['Sub'] = [], ''
    sid = next(s['Id'] for s in st['Sector']['Systems'] if s['Name'] == name)
    st['At'] = sid
    st['Pc']['Items'] = ['Deck knife', 'Cargo hook']
    return st


class Dice:
    def __init__(self, *rolls):
        self.rolls = list(rolls)

    def __enter__(self):
        self.real = rng.randint
        rng.randint = lambda a, b: self.rolls.pop(0) if self.rolls else 10

    def __exit__(self, *a):
        rng.randint = self.real


def go(st, cmd):
    st['Out'] = []
    game.command(st, cmd)
    return st['Out']


class Where(unittest.TestCase):
    def test_the_three_keepers(self):
        want = {'Scuttle': 'free', 'Lowlane': 'lowlane', 'Kindling': 'lowlane', 'Blacktide': 'haven', 'Saltmere': None, 'Anchorhold': None}
        for name, did in want.items():
            st = at(name)
            here = next(s for s in st['Sector']['Systems'] if s['Name'] == name)
            self.assertEqual(dens.den_at(here), did, name)

    def test_the_port_button(self):
        st = at('Scuttle')
        self.assertIn(("Go down to the den. (Maud Pennal's tables)", 'sub:den'), game.options(st))
        st = at('Saltmere')
        self.assertFalse([c for _, c in game.options(st) if c == 'sub:den'])


class Tables(unittest.TestCase):
    def test_the_wall_and_the_limit(self):
        st = at('Blacktide')
        go(st, 'sub:den')
        body = game.body(st)
        self.assertIn('THE ODDS ON THE WALL: dice, even money, 47% to win; the wheel, 5 to 1, 15% to win.', body)
        self.assertIn('Your standing here: a new face. The house limit: 500 mk a bet.', body)
        stakes = [c for _, c in game.options(st) if c.startswith('den:dice:')]
        self.assertEqual(stakes, ['den:dice:100', 'den:dice:500'])

    def test_a_win_pays_and_a_loss_takes(self):
        st = at('Blacktide')
        go(st, 'sub:den')
        m = st['Marks']
        with Dice(18):
            go(st, 'den:wheel:100')
        self.assertEqual(st['Marks'], m + 500)
        with Dice(3):
            go(st, 'den:dice:500')
        self.assertEqual(st['Marks'], m)

    def test_over_the_limit_is_refused(self):
        st = at('Blacktide')
        go(st, 'sub:den')
        m = st['Marks']
        out = go(st, 'den:dice:2000')
        self.assertEqual(st['Marks'], m)
        st['Out'] = []
        here = next(s for s in st['Sector']['Systems'] if s['Id'] == st['At'])
        dens.act(st, here, ['den', 'dice', '2000'])                  # past the buttons: the table itself says no
        self.assertEqual(st['Marks'], m)
        self.assertIn('Dunstan Halse> "That\'s the house limit. It goes up when the house knows you better."', st['Out'])

    def test_nights_raise_the_standing_once_a_day(self):
        st = at('Blacktide')
        for day in range(5):
            go(st, 'sub:den')
            go(st, 'sub:')
            go(st, 'sub:den')
            go(st, 'sub:')
            st['Day'] += 1
        self.assertEqual(den.ensure(st)['Nights']['haven'], 5)
        self.assertEqual(dens.limit(st, 'haven'), 2000)


class Palming(unittest.TestCase):
    def test_a_clean_palm_is_five_on_the_die(self):
        st = at('Blacktide')
        go(st, 'sub:den')
        go(st, 'den:palm')
        self.assertTrue(any('if the palm works' in t for t, _ in game.options(st)))
        with Dice(20, 13):
            out = go(st, 'den:wheel:100')
        self.assertTrue(any('+5 a palmed edge' in l for l in out), out)

    def test_caught_at_a_haven_no_law(self):
        st = at('Blacktide')
        go(st, 'sub:den')
        go(st, 'den:palm')
        m, lw = st['Marks'], law.law(st)
        with Dice(1):
            go(st, 'den:dice:500')
        self.assertEqual(st['Marks'], m - 1000)
        self.assertEqual(law.law(st), lw, 'a haven never reports you')
        self.assertTrue(den.is_out(st, 'haven', st['Day']))
        self.assertEqual(game.options(st), [('Back up to the port.', 'sub:')])

    def test_caught_in_the_low_lanes_costs_law(self):
        st = at('Kindling')
        go(st, 'sub:den')
        go(st, 'den:palm')
        lw = law.law(st)
        with Dice(1):
            go(st, 'den:dice:100')
        self.assertEqual(law.law(st), lw - 1)


class Selwood(unittest.TestCase):
    def test_borrow_and_pay(self):
        st = at('Scuttle')
        go(st, 'sub:den')
        m = st['Marks']
        go(st, 'den:borrow:10000')
        self.assertEqual(st['Marks'], m + 10000)
        go(st, 'den:pay:5000')
        self.assertEqual((st['Marks'], den.shark(st)['Owed']), (m + 5000, 5000))
        out = go(st, 'den:pay:5000')
        self.assertIsNone(den.shark(st))
        self.assertTrue(any('Square' in l for l in out))

    def test_a_missed_period_and_the_goons_at_the_next_exit(self):
        st = at('Scuttle')
        go(st, 'sub:den')
        go(st, 'den:borrow:5000')
        st['Day'] += 30
        here = next(s for s in st['Sector']['Systems'] if s['Id'] == st['At'])
        dens.on_land(st, here)
        self.assertTrue(den.shark(st)['Goons'])
        st['Screen'] = 'arrive'
        travel._event(st, here, here)
        self.assertEqual(st['Screen'], 'boarding')
        self.assertTrue(any("Mister Selwood sends his regards" in l for l in st['Out']))
        self.assertFalse(den.shark(st)['Goons'], 'once')

    def test_a_sold_debt_costs_law_in_wake_space(self):
        st = at('Scuttle')
        go(st, 'sub:den')
        go(st, 'den:borrow:5000')
        den.shark(st)['Sold'] = True
        lw = law.law(st)
        here = next(s for s in st['Sector']['Systems'] if s['Id'] == st['At'])
        dens.on_land(st, here)
        self.assertEqual(law.law(st), lw - 1)


    def test_waiting_in_port_runs_his_calendar(self):
        st = at('Scuttle')
        go(st, 'sub:den')
        go(st, 'den:borrow:5000')
        go(st, 'sub:')
        for _ in range(4):
            out = go(st, 'wait')
            if st['Screen'] == 'portcard':                # Gandor 18:15 4: a port card may come up while she waits (NetRunner)
                go(st, [c for _, c in game.options(st)][-1])
        self.assertEqual(den.shark(st)['Owed'], 5500)
        self.assertTrue(any('unsigned' in l for l in out), out)


    def test_a_day_in_port_runs_it_too(self):
        st = at('Scuttle')
        go(st, 'sub:den')
        go(st, 'den:borrow:5000')
        go(st, 'sub:')
        st['Day'] = 43
        go(st, 'wait:1')
        self.assertEqual(den.shark(st)['Owed'], 5500)

    def test_the_goons_come_at_the_exit_even_without_a_landing_since(self):
        st = at('Scuttle')
        go(st, 'sub:den')
        go(st, 'den:borrow:5000')
        st['Day'] += 30
        here = next(s for s in st['Sector']['Systems'] if s['Id'] == st['At'])
        st['Screen'] = 'arrive'
        travel._event(st, here, here)
        self.assertEqual(st['Screen'], 'boarding')


class Cotter(unittest.TestCase):
    def test_pawn_and_buy_back(self):
        st = at('Blacktide')
        go(st, 'sub:den')
        m = st['Marks']
        go(st, 'den:pawn:1')
        self.assertEqual((st['Marks'], st['Pc']['Items']), (m + 30, ['Deck knife']))
        go(st, 'den:redeem:0')
        self.assertEqual((st['Marks'], st['Pc']['Items']), (m - 6, ['Deck knife', 'Cargo hook']))

    def test_late_it_goes_on_the_shelf(self):
        st = at('Blacktide')
        go(st, 'sub:den')
        go(st, 'den:pawn:1')
        st['Day'] += 29
        here = next(s for s in st['Sector']['Systems'] if s['Id'] == st['At'])
        dens.on_land(st, here)
        self.assertIn(("Buy the Cargo hook off Cotter's shelf. (60 mk)", 'den:shelf:0'), game.options(st))


if __name__ == '__main__':
    unittest.main()

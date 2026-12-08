"""SHARED: this file is the same in Starfall and Ashfall (SISTERS; Gandor GM-DESIGN s23.6: one den engine under both
games' tests). den.py is ONE file in both games; this test pins its md5 and checks the engine with Starfall's s23
numbers written here (each game's own numbers live in its data). Change den.py in both, then DEN_MD5 in both copies of
this file. NetRunner 2026-12-02."""
import hashlib
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
try:
    from starfall import den, rng
    PKG = 'starfall'
except ImportError:
    from ashfall import den, rng
    PKG = 'ashfall'

DEN_MD5 = 'c9c21627a9f32b28ab157e6f55c556c6'
R = {'Games': {'dice': {'Name': 'dice', 'Need': 12, 'Tie': 11, 'TieNeed': 11, 'Pays': 1},
               'wheel': {'Name': 'wheel', 'Need': 18, 'Pays': 5}},
     'Limits': [500, 2000, 5000, None], 'Cheat': {'Dc': 15, 'Add': 5, 'CaughtBy': 5, 'OutDays': 28},
     'Shark': {'Max': 25000, 'Rate': 10, 'Period': 28}, 'Pawn': {'Pays': 50, 'Back': 60, 'Days': 28}}


class Dice:
    def __init__(self, *rolls):
        self.rolls = list(rolls)

    def __enter__(self):
        self.real = rng.randint
        rng.randint = lambda a, b: self.rolls.pop(0)

    def __exit__(self, *a):
        rng.randint = self.real


class OneFile(unittest.TestCase):
    def test_den_is_the_shared_file(self):
        with open(os.path.join(HERE, PKG, 'den.py'), 'rb') as h:
            self.assertEqual(hashlib.md5(h.read()).hexdigest(), DEN_MD5, 'den.py differs from the sisters\' shared copy')


class TheOdds(unittest.TestCase):
    def test_dice_and_the_wheel(self):
        self.assertEqual(den.win_chance(R, 'dice'), 47.5, 'the house wins 52.5%: five in a hundred kept')
        self.assertEqual(den.win_chance(R, 'wheel'), 15.0, '5 to 1 at 15%: the house keeps ten')
        self.assertEqual(den.win_chance(R, 'wheel', cheat=True), 40.0, 'a palmed edge: +25 points')
        self.assertEqual(den.win_chance(R, 'dice', cheat=True), 73.75)

    def test_the_house_limit(self):
        self.assertEqual([den.house_limit(R, n) for n in range(5)], [500, 2000, 5000, None, None])


class TheBets(unittest.TestCase):
    def test_a_win_a_loss_and_the_ledger(self):
        st = {}
        with Dice(12):
            self.assertEqual(den.bet(st, R, 'dice', 100)[0], 100)
        with Dice(10):
            self.assertEqual(den.bet(st, R, 'dice', 100)[0], -100)
        with Dice(18):
            self.assertEqual(den.bet(st, R, 'wheel', 100)[0], 500)
        self.assertEqual(st['Den']['Ledger'], {'Bets': 3, 'Won': 600, 'Lost': 100})

    def test_the_dice_tie(self):
        st = {}
        with Dice(11, 11):
            delta, lines = den.bet(st, R, 'dice', 100)
        self.assertEqual(delta, 100)
        self.assertTrue(any('A tie' in l for l in lines))
        with Dice(11, 10):
            self.assertEqual(den.bet(st, R, 'dice', 100)[0], -100)

    def test_a_palmed_edge(self):
        st = {}
        with Dice(13):
            self.assertEqual(den.bet(st, R, 'wheel', 100, edge=5)[0], 500)
        with Dice(6, 11):
            self.assertEqual(den.bet(st, R, 'dice', 100, edge=5)[0], 100, '6 + 5 is the tie')


class Cheating(unittest.TestCase):
    def test_clean_none_and_caught(self):
        st = {}
        with Dice(15):
            self.assertEqual(den.cheat(st, R, 'Cass', [(0, 'Deceive')])[0], 'clean')
        with Dice(11):
            self.assertEqual(den.cheat(st, R, 'Cass', [(0, 'Deceive')])[0], 'none', 'missed by 4')
        with Dice(10):
            self.assertEqual(den.cheat(st, R, 'Cass', [(0, 'Deceive')])[0], 'caught', 'missed by 5')

    def test_caught_costs_twice_and_shuts_the_door(self):
        st = {}
        self.assertEqual(den.caught(st, R, 'free', 500, 40), -1000)
        self.assertTrue(den.is_out(st, 'free', 67))
        self.assertFalse(den.is_out(st, 'free', 68))
        self.assertFalse(den.is_out(st, 'haven', 50))


class TheShark(unittest.TestCase):
    def test_borrow_to_the_ceiling(self):
        st = {}
        self.assertEqual(den.borrow(st, R, 20000, 10), 20000)
        self.assertEqual(den.borrow(st, R, 20000, 12), 5000)
        self.assertEqual(den.can_borrow(st, R), 0)

    def test_ten_percent_a_period_and_a_payment_keeps_him_happy(self):
        st = {}
        den.borrow(st, R, 10000, 10)
        den.pay(st, 500)
        self.assertEqual(den.shark_days(st, R, 37), [])
        self.assertEqual(den.shark_days(st, R, 38), ['interest:950'])
        self.assertEqual(den.shark(st)['Owed'], 10450)

    def test_a_missed_period_sends_the_goons_and_two_sell_the_debt(self):
        st = {}
        den.borrow(st, R, 10000, 10)
        self.assertEqual(den.shark_days(st, R, 38), ['interest:1000', 'missed:1'])
        self.assertTrue(den.shark(st)['Goons'])
        self.assertEqual(den.shark_days(st, R, 70), ['interest:1100', 'missed:2'])
        self.assertTrue(den.shark(st)['Sold'])

    def test_paid_off_is_square(self):
        st = {}
        den.borrow(st, R, 1000, 10)
        self.assertEqual(den.pay(st, 5000), 1000)
        self.assertIsNone(den.shark(st))


class ThePawnShop(unittest.TestCase):
    def test_half_then_sixty_inside_the_days(self):
        st = {}
        self.assertEqual(den.pawn(st, R, 'knife', 100, 'haven', 10), 50)
        self.assertEqual(den.redeem_price(R, st['Den']['Pawn'][0]), 60)
        self.assertEqual(den.redeem(st, R, 0, 38), ('knife', 60))

    def test_late_it_goes_on_the_shelf_at_full(self):
        st = {}
        den.pawn(st, R, 'knife', 100, 'haven', 10)
        self.assertEqual(den.redeem(st, R, 0, 39), (None, 0))
        self.assertEqual(den.forfeit(st, 39), ['knife'])
        self.assertEqual(den.buy_off_shelf(st, 'haven', 0), ('knife', 100))
        self.assertEqual(den.buy_off_shelf(st, 'haven', 0), (None, 0))


if __name__ == '__main__':
    unittest.main()

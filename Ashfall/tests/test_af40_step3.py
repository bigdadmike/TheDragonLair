"""AF-40 step 3 (Dexter, 12-09): the shops, the bill and the pay read seams.effects(). G1 numbers: a store on a dark Glowline
makes a quarter less; a burned Knot is 1 bv a week on the bill; each Comer place cuts work pay 10 % (50 % at most).
No Seams on the state: nothing changes."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from ashfall import barter, bill, chargen, game, rng, seams


def party():
    rng.init(5)
    st, _ = game.new_game(chargen.quick('pure', 'warden', 'pit', 'Pat'), seed=5, tutor=False)
    return st


def dark(st, line='the Long Burn', clock=4):
    s = seams.ensure(st)
    s['Open'].append({'Id': 'seam1', 'Knot': 'knot-seams', 'Town': '', 'Line': line, 'Place': 'Hinge', 'Clock': clock, 'Opened': 1, 'Name': 'x'})


class Step3(unittest.TestCase):
    def test_nothing_without_seams(self):
        st = party()
        self.assertEqual(seams.pay(st, 40), 40)
        self.assertEqual(seams.store_pct(st, 'seams', game.knots()), 100)

    def test_pay_cut(self):
        st = party()
        s = seams.ensure(st)
        s['Comers'] = [{'Seam': 'a', 'Place': 'Hinge', 'Week': 1}]
        self.assertEqual(seams.pay(st, 40), 36)
        s['Comers'] = s['Comers'] * 7
        self.assertEqual(seams.pay(st, 40), 20)                     # 50 % at most

    def test_store_on_a_dark_line(self):
        st = party()
        barter.open_shop(st, 'hollow-market')
        item = 'Memory globe'                                      # 120 bv: a cut shows
        before = barter.price_sell(st, item)
        dark(st, clock=3)
        st['Module'] = 'seams'
        self.assertEqual(barter.price_sell(st, item), before)          # clock 3: not dark yet
        dark(st, clock=4)
        self.assertLess(barter.price_sell(st, item), before)
        self.assertEqual(seams.store_pct(st, 'seams', game.knots()), 75)
        self.assertEqual(seams.store_pct(st, 'hollow', game.knots()), 100)   # off the line

    def test_burned_knot_on_the_bill(self):
        st = party()
        base = bill.a_week(st)
        seams.ensure(st)['Burned'] = ['knot-seams', 'knot-north']
        self.assertEqual(bill.a_week(st), base + 2)

    def test_bounty_pay_cut(self):
        st = party()
        seams.ensure(st)['Comers'] = [{'Seam': 'a', 'Place': 'Hinge', 'Week': 1}] * 2
        st['Bounty'] = {'Pay': 50, 'Xp': 0, 'Foes': [], 'Title': 't'}
        lines = game.effects(st, {'bountypay': True})
        self.assertTrue(any('counts out 40 scrap' in l for l in lines), lines)


if __name__ == '__main__':
    unittest.main()

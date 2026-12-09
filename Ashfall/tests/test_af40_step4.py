"""AF-40 step 4 (Dexter, 12-09): at the hub of a Seam's region the three closings show, each with its price (S17 3, G1).
Burn the Knot: shut for good, 1 bv a week after. The Comer's price: 40 bv, and the button says what it would take (no change).
Hold it open: work in that region pays half again, the clock runs. The words are stand-ins for Shakespeare."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from ashfall import barter, bill, chargen, game, rng, seams


def at_hinge(clock=3, rich=True):
    rng.init(11)
    st, _ = game.new_game(chargen.quick('pure', 'speaker', 'pit', 'Pat'), seed=11, tutor=False)
    seams.ensure(st)['Open'].append({'Id': 'seam1', 'Knot': 'knot-seams', 'Town': '', 'Line': 'the Long Burn', 'Place': 'Hinge',
                                     'Clock': clock, 'Opened': 9, 'Name': 'the Knot at Hinge'})
    game.goto(st, 'seams:seams-hub')
    if rich:
        chargen.add_item(st['Party'][0], 'Memory globe', 1)
    return st


def seam_replies(st):
    return [(l, c) for l, c in game.options(st) if c.startswith('seam ')]


class Step4(unittest.TestCase):
    def test_three_buttons_at_the_hub_only(self):
        st = at_hinge()
        self.assertEqual([c.split()[1] for _, c in seam_replies(st)], ['line', 'price', 'hold'])
        self.assertIn('It would take', [l for l, c in seam_replies(st) if 'price' in c][0])
        game.goto(st, 'north:north-hub')
        self.assertEqual(seam_replies(st), [])                         # Cold Reach's Knot has no Seam open

    def test_short_of_the_price(self):
        st = at_hinge(rich=False)
        self.assertIn('seam short seam1', [c for _, c in seam_replies(st)])
        self.assertEqual(game.command(st, 'seam price seam1'), ['You do not carry enough.'])
        self.assertEqual(len(st['Seams']['Open']), 1)

    def test_burn(self):
        st = at_hinge()
        base = bill.a_week(st)
        out = game.command(st, 'seam line seam1')
        self.assertTrue(any(l.startswith('The Knot at Hinge burns out for good') for l in out), out)
        self.assertEqual(st['Seams']['Burned'], ['knot-seams'])
        self.assertEqual(bill.a_week(st), base + 1)
        self.assertEqual(seam_replies(st), [])

    def test_price(self):
        st = at_hinge()
        w = barter.wealth(st)
        out = game.command(st, 'seam price seam1')
        self.assertTrue(out[0].startswith('You hand over'), out)
        self.assertLessEqual(barter.wealth(st), w - seams.COMER_PRICE_BV)
        self.assertEqual(st['Seams']['Open'], [])
        self.assertEqual(st['Seams']['Burned'], [])

    def test_hold(self):
        st = at_hinge()
        game.command(st, 'seam hold seam1')
        self.assertEqual([c.split()[1] for _, c in seam_replies(st)], ['line', 'price'])   # held: two left
        self.assertEqual(seams.pay(st, 40, 'seams', game.knots()), 60)
        self.assertEqual(seams.pay(st, 40, 'north', game.knots()), 40)


    def test_comer_place_has_no_board_or_keeper(self):           # S17 2 at 6: no board, no keeper
        st = at_hinge()
        labels = lambda: [l for l, _ in game.options(st)]
        self.assertTrue(any(l.startswith('AROUND TOWN') for l in labels()))
        seams.ensure(st)['Comers'] = [{'Seam': 'seam1', 'Place': 'Hinge', 'Week': 16}]
        self.assertFalse(any(l.startswith('AROUND TOWN') or 'relic trader' in l for l in labels()))
        self.assertIn('(No board here now. A Comer holds Hinge, and nobody keeps it.)', labels())
        game.goto(st, 'north:north-hub')
        self.assertTrue(any(l.startswith('AROUND TOWN') for l in labels()))


if __name__ == '__main__':
    unittest.main()

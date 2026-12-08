"""NetRunner N21 (2026-12-02): the PremiumWeek hook. The Premium voucher (con-09): "insurance +1: one week of
Brightwater premium, paid" (Dexter's row: world.py billing day, one week's premium is not taken)."""
import unittest

from helpers import ROOT  # noqa: F401
from splithorizon import console, gear, world


def start(carry=(), cover='basic', credits=5000):
    game, _ = console.start('michael', 7, role='decker')
    k = 0
    while console.prompt(game) == 'choice' and k < 20:
        console.command(game, '1')
        k += 1
    state = game['State']
    state['Credits'] = credits
    state['Insurance'] = cover
    for item_id in carry:
        gear.have(state)[item_id] = gear.count(state, item_id) + 1
    return game


def say(game, line):
    return [str(l) for l in console.command(game, line)]


def to_billing(game):
    """Rests until the next billing day; returns everything said on the way."""
    out = []
    for _ in range(40):
        while console.prompt(game) == 'choice':          # an event on the way: the first answer
            out += say(game, '1')
        out += say(game, 'rest')
        if int(game['State']['Day']) % 7 == 0:
            return out
    raise AssertionError('no billing day in forty rests')


class Voucher(unittest.TestCase):
    def test_sold_with_the_hook(self):
        game = start()
        c = game['Content']
        self.assertIn('PremiumWeek', gear.book(c)['HooksBuilt'])
        self.assertTrue(gear.for_you(c, gear.item(c, 'con-09')))
        gear.book(c)['HooksBuilt'].remove('PremiumWeek')
        self.assertFalse(gear.ready(c, gear.item(c, 'con-09')))

    def test_handed_in_the_next_billing_day_takes_nothing_and_the_one_after_does(self):
        game = start(['con-09'])
        state = game['State']
        self.assertEqual(say(game, 'gear use con-09'), ['You hand in the Premium voucher. It is gone.', 'Brightwater will not take your premium on the next billing day.'])
        self.assertNotIn('con-09', gear.have(state))
        self.assertIn('  premium vouchers handed in: 1 billing day paid', say(game, 'gear'))
        due, credits = world.premium(state), int(state['Credits'])
        said = to_billing(game)
        self.assertIn('Billing day. A Premium voucher pays this week\'s %d for your basic cover.' % due, said)
        self.assertFalse([l for l in said if l.startswith('Billing day. Brightwater took')])
        self.assertEqual(state.get('GearPremiumWeeks'), 0)
        self.assertEqual(state['Insurance'], 'basic')
        spent_on_rent = credits - int(state['Credits'])
        credits = int(state['Credits'])
        said = to_billing(game)
        self.assertIn('Billing day. Brightwater took %d for your basic cover.' % world.premium(state), said, 'the week after, as ever')
        self.assertGreaterEqual(spent_on_rent, 0)

    def test_two_vouchers_two_weeks(self):
        game = start(['con-09', 'con-09'])
        say(game, 'gear use con-09')
        self.assertEqual(say(game, 'gear use con-09')[1], 'Brightwater will not take your premium on the next billing day or the 1 after it.')
        self.assertEqual(game['State']['GearPremiumWeeks'], 2)
        to_billing(game)
        self.assertEqual(game['State']['GearPremiumWeeks'], 1)

    def test_no_cover_no_premium_to_pay_kept(self):
        game = start(['con-09'], cover='none')
        self.assertEqual(say(game, 'gear use con-09'), ['! you have no Brightwater cover, so there is no premium for the Premium voucher to pay. Kept.'])
        self.assertEqual(gear.count(game['State'], 'con-09'), 1)

    def test_a_voucher_does_not_save_cover_you_cancel(self):
        game = start(['con-09'])
        say(game, 'gear use con-09')
        say(game, 'insure none')
        said = to_billing(game)
        self.assertFalse([l for l in said if 'voucher' in l], 'no premium due: the voucher waits')
        self.assertEqual(game['State']['GearPremiumWeeks'], 1)


if __name__ == '__main__':
    unittest.main()

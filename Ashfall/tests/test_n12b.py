"""NetRunner N12b (2026-11-30): the weekly bill (Gandor G5 section 1). Every seven days 3 bv for each who eats, paid
at the next settlement's gate from the packs in order; unpaid, the party is Hungry (-1 on every d20 test); two in a row
and the newest companion goes back to the Hollow and the board is shut. Nothing is taken without asking but Water,
Jerky, Ration bars, Scrap and Ammo."""
import json, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ashfall import bill, chargen, dice, fight, game, rng, rules


def table(seed=11, origin='changed', role='tinker'):
    rng.init(seed)
    ch = chargen.quick(origin, role, 'vault', 'Dex', 'p1')
    st, _ = game.new_game(ch, seed=seed, tutor=False, start='hollow:tavern')
    return st, ch


def pack(ch, **things):
    ch['Inventory'] = {k.replace('_', ' '): v for k, v in things.items()}


class TheBill(unittest.TestCase):
    def setUp(self):
        self.st, self.ch = table()
        self.assertEqual(self.st['Bill'], {'Due': 8, 'Owed': 0.0, 'Missed': 0}, 'a new game has its bill from day 1')

    def gate(self):
        return game.goto(self.st, 'hollow:square')

    def test_the_clock(self):
        st = self.st
        self.assertEqual(bill.book(st), {'Due': 8, 'Owed': 0.0, 'Missed': 0})
        self.assertEqual(bill.status(st), 'bill in 7 days: ~3 bv')
        st['Day'] = 7
        self.assertEqual(bill.status(st), 'bill in 1 day: ~3 bv')
        st['Day'] = 8
        self.assertEqual(bill.status(st), 'bill due at the next gate: ~3 bv')
        for day, due in ((1, 8), (7, 8), (8, 15), (9, 15), (14, 15), (15, 22), (40, 43)):
            self.assertEqual(bill.book({'Day': day})['Due'], due, 'a save from before the bill: the next of day 8, 15, 22 after today (day %d)' % day)

    def test_three_a_head_for_those_who_eat(self):
        st, ch = self.st, self.ch
        self.assertEqual(bill.a_week(st), 3)
        friend = chargen.quick('pure', 'rover', 'caravan', 'Ash', 'p2')
        tin = chargen.quick('machine', 'tinker', 'vault', 'Tin', 'p3')
        st['Party'] += [friend, tin]
        self.assertEqual(bill.a_week(st), 6, 'a machine pays nothing here')
        friend['Dead'] = True
        self.assertEqual(bill.a_week(st), 3)

    def test_nothing_before_the_day_and_paid_at_the_gate_on_it(self):
        st, ch = self.st, self.ch
        pack(ch, Water=2, Jerky=1, Scrap=5)
        st['Day'] = 7
        self.assertFalse([l for l in self.gate() if 'BILL' in l])
        self.assertEqual(ch['Inventory'], {'Water': 2, 'Jerky': 1, 'Scrap': 5})
        st['Day'] = 8
        lines = self.gate()
        self.assertIn('THE BILL: 3 bv for a week of water and food (1 who eat).', lines)
        self.assertIn('TIP: The Hollow feeds nobody for free. Seven days is a week here too.', lines)
        self.assertIn('Paid from the packs: 2 Water, 1 Jerky.', lines)
        self.assertEqual(ch['Inventory'], {'Scrap': 5}, 'Water first, then Jerky; the scrap is not touched')
        self.assertEqual(st['Bill'], {'Due': 15, 'Owed': 0.0, 'Missed': 0})
        self.assertFalse([l for l in self.gate() if 'BILL' in l or 'Paid' in l], 'once')
        self.assertNotIn('Hungry', ch)

    def test_the_order_and_ammo_at_half(self):
        st, ch = self.st, self.ch
        pack(ch, Ration_bar=1, Scrap=1, Ammo=4, Memory_globe=1, Stim=1)
        st['Day'] = 8
        lines = self.gate()
        self.assertIn('Paid from the packs: 1 Ration bar, 1 Scrap.', lines)
        self.assertEqual(ch['Inventory'], {'Ammo': 4, 'Memory globe': 1, 'Stim': 1}, 'a ration bar is 2 and scrap 1: paid, and nothing more is taken')
        st['Day'] = 15
        lines = self.gate()
        self.assertIn('Paid from the packs: 4 Ammo.', lines)
        self.assertEqual(st['Bill']['Owed'], 1.0, 'four rounds are 2 bv')
        self.assertEqual(ch['Inventory'], {'Memory globe': 1, 'Stim': 1}, 'the globe and the stim are never taken without asking')
        self.assertEqual(ch.get('Hungry'), 1)

    def test_a_bill_that_fell_on_the_road_and_two_weeks_away(self):
        st, ch = self.st, self.ch
        pack(ch, Scrap=20)
        st['Day'] = 17                                        # days 8 and 15 both passed on the road
        lines = self.gate()
        self.assertIn('THE BILL: 6 bv for 2 weeks of water and food (1 who eat).', lines)
        self.assertEqual((ch['Inventory']['Scrap'], st['Bill']['Due']), (14, 22))

    def test_unpaid_is_hungry_on_every_d20_until_paid_anywhere(self):
        st, ch = self.st, self.ch
        pack(ch, Water=1)
        before = (dice.total(0, rules.skill_parts(ch, 'Tech')), dice.total(0, rules.attacks(ch)[0]['Parts']))
        st['Day'] = 8
        lines = self.gate()
        self.assertIn('Still owed: 2 bv. The party is HUNGRY: -1 on every d20 test until it is paid, at any settlement.', lines)
        self.assertEqual((st['Bill']['Owed'], st['Bill']['Missed'], ch.get('Hungry')), (2.0, 1, 1))
        self.assertEqual(bill.status(st), 'bill unpaid: 2 bv')
        self.assertIn((-1, 'Hungry'), rules.skill_parts(ch, 'Tech'))
        self.assertEqual((dice.total(0, rules.skill_parts(ch, 'Tech')), dice.total(0, rules.attacks(ch)[0]['Parts'])), (before[0] - 1, before[1] - 1))
        ok, said = rules.check(st, ch, 'STR', 10)
        self.assertIn('-1 Hungry', said[0], 'an ability check too')
        ok, said = rules.save_throw(st, ch, 'CON', 10)
        self.assertIn('-1 Hungry', said[0], 'and a save')
        pack(ch, Scrap=5)
        lines = self.gate()                                   # the same day, any settlement: it is paid as soon as the packs can
        self.assertIn('The bill is paid. Nobody is hungry now.', lines)
        self.assertEqual((st['Bill']['Owed'], st['Bill']['Missed'], ch.get('Hungry'), ch['Inventory']), (0.0, 0, None, {'Scrap': 3}))
        self.assertNotIn((-1, 'Hungry'), rules.skill_parts(ch, 'Tech'))

    def test_a_machine_is_never_hungry(self):
        st, ch = self.st, self.ch
        tin = chargen.quick('machine', 'tinker', 'vault', 'Tin', 'p3')
        st['Party'].append(tin)
        pack(ch)
        tin['Inventory'] = {}
        st['Day'] = 8
        self.gate()
        self.assertEqual((ch.get('Hungry'), tin.get('Hungry')), (1, None))

    def test_two_missed_in_a_row_and_the_newest_walks_and_the_board_shuts(self):
        st, ch = self.st, self.ch
        old = chargen.quick('pure', 'rover', 'caravan', 'Ash', 'p2')
        new = chargen.quick('pure', 'warden', 'caravan', 'Bryn', 'p3')
        st['Party'] += [old, new]
        for c in st['Party']:
            c['Inventory'] = {}
        st['Day'] = 8
        lines = self.gate()
        self.assertEqual((st['Bill']['Missed'], len(st['Party'])), (1, 3), 'one missed: hungry, nobody leaves')
        self.assertFalse(bill.board_shut(st))
        self.assertTrue(any(c == 'gm around' for _, c in game.options(st)))
        st['Day'] = 15
        lines = self.gate()
        self.assertIn('BRYN> I did not sign on to starve.', lines)
        self.assertIn('Bryn goes back to the Hollow to wait for better days.', lines)
        self.assertEqual([c['Id'] for c in st['Party']], ['p1', 'p2'], 'the newest, never the one who leads')
        self.assertIn('p3', game.roster(st), 'she can be called back')
        self.assertNotIn('Hungry', new)
        self.assertEqual(st['Bill']['Owed'], 9.0 + 9.0)
        self.assertTrue(bill.board_shut(st))
        labels = dict((c, l) for l, c in game.options(st))
        self.assertNotIn('gm around', labels)
        self.assertEqual(labels['bill'], '(The town\'s board is shut to you until the bill is paid: 18 bv.)')
        ch['Inventory'] = {'Scrap': 30}
        lines = self.gate()
        self.assertFalse(bill.board_shut(st))
        self.assertTrue(any(c == 'gm around' for _, c in game.options(st)))
        self.assertEqual(st['Bill']['Missed'], 0)

    def test_the_one_who_leads_never_walks(self):
        st, ch = self.st, self.ch
        ch['Inventory'] = {}
        for day in (8, 15, 22):
            st['Day'] = day
            lines = self.gate()
        self.assertEqual((len(st['Party']), st['Bill']['Missed']), (1, 3))
        self.assertFalse([l for l in lines if 'starve' in l])
        self.assertIn('The town\'s board is shut to you until the bill is paid.', lines)

    def test_coming_back_to_the_gate_the_same_week_is_not_a_second_miss(self):
        st, ch = self.st, self.ch
        friend = chargen.quick('pure', 'rover', 'caravan', 'Ash', 'p2')
        st['Party'].append(friend)
        for c in st['Party']:
            c['Inventory'] = {}
        st['Day'] = 8
        self.gate()
        self.gate()
        self.gate()
        self.assertEqual((st['Bill']['Missed'], len(st['Party'])), (1, 2))

    def test_the_player_may_name_a_thing_to_pay_with(self):
        st, ch = self.st, self.ch
        pack(ch, Stim=1, Rope=1, Memory_globe=1)
        ch['Equipped']['weapon'] = 'Pipe pistol'
        ch['Inventory']['Pipe pistol'] = 1
        self.assertEqual(bill.can_pay_with(st), [], 'nothing is owed: nothing to offer')
        st['Day'] = 8
        self.gate()
        names = [(i, v) for i, v, _ in bill.can_pay_with(st)]
        self.assertEqual(names, [('Rope', 2.0), ('Stim', rules.item('Stim')['Bv'] / 2.0), ('Memory globe', 120.0)], 'cheapest first; goods at their value, the rest at half; not what is wielded')
        labels = dict((c, l) for l, c in game.options(st))
        self.assertEqual(labels['paybill Rope'], 'Pay the bill with Rope (2 bv against 3 owed; no change given)')
        self.assertEqual(game.command(st, 'paybill Rope'), ['Dex hands over the rope: 2 bv against the bill.', 'Still owed: 1 bv.'])
        self.assertEqual(ch.get('Hungry'), 1)
        out = game.command(st, 'paybill Stim')
        self.assertEqual(out[-1], 'The bill is paid. Nobody is hungry now.')
        self.assertEqual((ch['Inventory'].get('Memory globe'), ch.get('Hungry'), st['Bill']['Owed']), (1, None, 0.0))
        self.assertEqual(game.command(st, 'paybill Memory_globe'), ['Nothing is owed.'])
        self.assertFalse([c for _, c in game.options(st) if c.startswith('paybill')])

    def test_it_is_only_paid_at_a_settlement(self):
        st, ch = self.st, self.ch
        pack(ch, Scrap=9)
        st['Day'] = 9
        game.goto(st, 'hollow:tavern')
        self.assertEqual((ch['Inventory'], st.get('Bill', {}).get('Owed', 0.0)), ({'Scrap': 9}, 0.0), 'the tavern is not the square')
        self.assertFalse(game.at_settlement(st))
        game.goto(st, 'hollow:square')
        self.assertTrue(game.at_settlement(st))
        self.assertEqual(ch['Inventory'], {'Scrap': 6})

    def test_it_saves_as_it_is_and_the_bar_says_it(self):
        st, ch = self.st, self.ch
        pack(ch)
        st['Day'] = 8
        self.gate()
        again = json.loads(json.dumps(st['Bill']))
        self.assertEqual(again, st['Bill'])
        self.assertEqual(game.command(st, 'bill'), ['Bill unpaid: 3 bv.'])


if __name__ == '__main__':
    unittest.main()

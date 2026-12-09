"""Gandor RULINGS 18:00 (TOO HARD, SF-45: merc 9 of 20 ships lost, trader 7) and 18:15 1, built by NetRunner (SF-too-hard):
1a a power or shields hit lasts to the end of the fight, then DAMAGED and mending, OK at the next port;
1c the Trust's grace: a new captain's first three payments are half, and in them a miss raises the balance only on the
   second miss in a row;
5  the three styles: For the story foes one step lower and payments -25%; I am a master foes one step higher (inside the
   cap) and no grace;
and a bug the new dice path showed: a specialty lot could be bought into room that freight already had."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import game, sector, ship, shipfight, specialty, systems, trade, travel  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


def fresh(style='thick'):
    st = game.load(FIX)
    st['Out'], st['Screen'], st['Sub'] = [], 'port', ''
    st['Difficulty'] = style
    st.pop('PaperFalls', None)
    systems.ensure(st['Ship'])
    return st


def fight_over(st, hits):
    """A fight in which these systems were hit, then its end."""
    shipfight.start(st, [shipfight.make_foe('raider', 'LL')], why='test')
    for n, lv in hits.items():
        st['Ship']['Systems'][n] = lv
        systems._refit(st, n)
    shipfight._end(st, 'won')


class PowerAndShieldsComeBack(unittest.TestCase):
    def test_a_down_power_plant_is_mending_after_the_fight_and_the_guns_fire(self):
        st = fresh()
        shipfight.start(st, [shipfight.make_foe('raider', 'LL')], why='test')
        st['Ship']['Systems']['power'] = systems.DOWN
        self.assertIsNone(systems.turret_mod(st['Ship']), 'in the fight: no power, no guns')
        self.assertFalse(systems.shields_live(st['Ship']))
        shipfight._end(st, 'won')
        self.assertEqual(systems.level(st['Ship'], 'power'), systems.DAMAGED)
        self.assertTrue(systems.mending(st['Ship'], 'power'))
        self.assertIsNotNone(systems.turret_mod(st['Ship']), 'after it: the guns have power again')
        self.assertTrue(systems.shields_live(st['Ship']))
        self.assertTrue(any('Power comes back up' in l for l in st['Out']), st['Out'])
        self.assertIn('mending', systems.lines(st['Ship']))

    def test_shields_soak_comes_back_and_the_yard_does_not_bill_it(self):
        st = fresh()
        soak = st['Ship']['Soak']
        fight_over(st, {'shields': systems.DOWN})
        self.assertEqual(st['Ship']['Soak'], soak)
        self.assertEqual(systems.yard_bill(st['Ship']), 0)
        self.assertEqual(systems.broken(st['Ship']), [])

    def test_the_next_port_mends_it_free(self):
        st = fresh()
        fight_over(st, {'power': systems.DOWN, 'shields': systems.DAMAGED})
        marks = st['Marks']
        st['Out'] = []
        self.assertTrue(sector.here(st)['Pattern'])
        travel.land(st)
        self.assertEqual(systems.damaged(st['Ship']), [])
        self.assertEqual(st['Ship']['Mend'], [])
        self.assertTrue(any('OK again' in l for l in st['Out']), st['Out'])
        self.assertLessEqual(marks - st['Marks'], 1000, 'only the berth; the mending is free')

    def test_hit_again_before_a_port_is_a_real_hit(self):
        st = fresh()
        fight_over(st, {'power': systems.DAMAGED})
        rolls = iter([20, 3])                                   # a d20 of 20 takes a system; the d8 is 3: power
        orig = systems.rng.randint
        systems.rng.randint = lambda a, b: next(rolls)
        try:
            line = systems.hit(st)
        finally:
            systems.rng.randint = orig
        self.assertIn('Power DOWN', line)
        self.assertFalse(systems.mending(st['Ship'], 'power'))
        self.assertIsNone(systems.turret_mod(st['Ship']))

    def test_other_systems_still_wait_for_a_yard(self):
        st = fresh()
        fight_over(st, {'drive': systems.DAMAGED})
        self.assertEqual(systems.broken(st['Ship']), ['drive'])
        self.assertFalse(systems.mending(st['Ship'], 'drive'))


class TheTrustsGrace(unittest.TestCase):
    def fall(self, st, marks):
        st['Marks'] = marks
        st['Day'] = st['Due'] + 1
        st['Cycle'] = max(st['Cycle'], st['Day'] + 1)     # SF-70: the paper alone (a cycle at 0 marks now goes onto the paper as arrears)
        st['Out'] = []
        ship.month_end(st)

    def test_first_three_are_half_then_full(self):
        st = fresh()
        full = st['Ship']['Payment']
        paid = []
        for _ in range(4):
            bal = st['Ship']['Balance']
            self.fall(st, 100000)
            paid.append(bal - st['Ship']['Balance'])
        self.assertEqual(paid, [full // 2] * 3 + [full])

    def test_in_the_grace_the_rise_waits_for_a_second_miss_in_a_row(self):
        st = fresh()
        bal = st['Ship']['Balance']
        self.fall(st, 0)
        self.assertEqual(st['Ship']['Balance'], bal, 'the first miss: no rise')
        self.assertTrue(any("The Trust's grace" in l for l in st['Out']), st['Out'])
        self.fall(st, 0)
        self.assertEqual(st['Ship']['Balance'], int(bal * 1.05), 'the second in a row: five percent')

    def test_past_the_grace_a_first_miss_rises(self):
        st = fresh()
        st['PaperFalls'] = ship.GRACE
        bal = st['Ship']['Balance']
        self.fall(st, 0)
        self.assertEqual(st['Ship']['Balance'], int(bal * 1.05))

    def test_styles(self):
        full = fresh()['Ship']['Payment']
        self.assertEqual([ship.payment_due(fresh('story'), n) for n in (0, 3)], [full // 2 * 3 // 4, full * 3 // 4])
        self.assertEqual([ship.payment_due(fresh('master'), n) for n in (0, 3)], [full, full])
        self.assertFalse(ship.grace(fresh('master')))
        self.assertIn("grace", ship.pay_words(fresh()))

    def test_the_counter_says_it(self):
        st = game.new_game(5)
        for c in ('style:thick', 'dice:game', 'ready:0', 'ship:Marigold', 'tail:charted'):
            game.command(st, c)
        text = ' '.join(game.view(st)['Text'])
        self.assertIn('The first three payments are 4,000 mk each. The full payment starts after.', text)     # Shakespeare's {payplan} (19:00)


class StyleSteps(unittest.TestCase):
    def test_story_one_lower_master_one_higher_inside_the_cap(self):
        st = fresh()
        st['Day'] = 100                              # day band 2
        thick = shipfight.band(st)
        st['Difficulty'] = 'story'
        self.assertEqual(shipfight.band(st), max(0, thick - 1))
        st['Difficulty'] = 'master'
        self.assertEqual(shipfight.band(st), min(thick + 1, shipfight.day_band(st) + 1))
        st['Day'] = 1
        self.assertLessEqual(shipfight.band(st), 1, 'never past the day band + 1')


class SpecialtyRoom(unittest.TestCase):
    def test_settlers_room_counts(self):
        st = fresh()
        st['Marks'] = 10 ** 6
        found = [(sy, gid) for sy in st['Sector']['Systems'] for gid in specialty.table() if specialty.at_source(sy, gid)]
        if not found:
            self.skipTest('no specialty source on this chart')
        here, gid = found[0]
        st['At'] = here['Id']
        st['Ship']['Cargo'], st['Ship']['Sealed'] = {}, 0
        specialty.lots(st)[:] = []
        self.assertTrue(specialty.can_buy(st, here, gid), 'room, and the money: it can be bought')
        st['Ship']['Settlers'] = 10 * st['Ship']['Holds']          # settlers fill the hold (ten to a lot)
        self.assertLess(trade.free_holds(st), 1)
        self.assertEqual(specialty.can_buy(st, here, gid), 0, 'no room: the settlers have it')

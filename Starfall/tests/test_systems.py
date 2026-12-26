"""NetRunner (2026-12-02): GM-DESIGN s13 v1, the ship's eight systems. A hit through the shields may take a system down a
state (OK, DAMAGED, DOWN); repairs in flight with spares; the yard puts everything back; the workbench makes spares."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import core, game, jobs, rng, shipfight, systems, trade, travel  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


def fresh():
    st = game.load(FIX)
    st['Out'] = []
    st['Sub'] = ''
    st['Ship']['Cargo'] = {}
    st['Marks'] = 100000
    st['Flags'].append('first-payment')
    rng.init(4)
    return st


def set_level(st, name, lv):
    systems.ensure(st['Ship'])
    st['Ship']['Systems'][name] = lv
    systems._refit(st, name)


class TheSystems(unittest.TestCase):
    def test_eight_and_all_ok_to_start(self):
        st = fresh()
        self.assertEqual(sorted(systems.ensure(st['Ship'])), sorted(['hull', 'drive', 'power', 'sensors', 'turrets', 'shields', 'cargo', 'life']))
        self.assertEqual(systems.damaged(st['Ship']), [])
        self.assertIn('  Systems: all OK. Spares 0.', game.body(dict(st, Sub='sheet')) or [systems.lines(st['Ship'])])

    def test_a_damaged_drive_takes_a_span_and_gives_it_back(self):
        st = fresh()
        st['Ship']['Span'] = 2
        set_level(st, 'drive', systems.DAMAGED)
        self.assertEqual(st['Ship']['Span'], 1)
        set_level(st, 'drive', systems.DOWN)
        self.assertEqual(st['Ship']['Span'], 1, 'down is no worse for the span (a tow is not built)')
        set_level(st, 'drive', systems.OK)
        self.assertEqual(st['Ship']['Span'], 2)
        st['Ship']['Span'] = 1
        set_level(st, 'drive', systems.DAMAGED)
        self.assertEqual(st['Ship']['Span'], 1, 'never below one')

    def test_shields_half_then_none(self):
        st = fresh()
        st['Ship']['Soak'] = 5
        set_level(st, 'shields', systems.DAMAGED)
        self.assertEqual(st['Ship']['Soak'], 2)
        set_level(st, 'shields', systems.DOWN)
        self.assertEqual(st['Ship']['Soak'], 0)
        set_level(st, 'shields', systems.OK)
        self.assertEqual(st['Ship']['Soak'], 5)

    def test_cargo_shuts_two_free_lots_and_never_strands_cargo(self):
        st = fresh()
        holds = st['Ship']['Holds']
        set_level(st, 'cargo', systems.DAMAGED)
        self.assertEqual(st['Ship']['Holds'], holds - 2)
        set_level(st, 'cargo', systems.OK)
        st['Ship']['Cargo'] = {'ore': holds - 1}
        set_level(st, 'cargo', systems.DAMAGED)
        self.assertEqual(trade.free_holds(st), 0, 'one free lot: one shut')
        set_level(st, 'cargo', systems.OK)
        self.assertEqual(st['Ship']['Holds'], holds)

    def test_turrets(self):
        st = fresh()
        self.assertEqual(systems.turret_mod(st['Ship']), 0)
        set_level(st, 'turrets', systems.DAMAGED)
        self.assertEqual(systems.turret_mod(st['Ship']), -2)
        set_level(st, 'turrets', systems.DOWN)
        self.assertIsNone(systems.turret_mod(st['Ship']))


class TheHit(unittest.TestCase):
    def test_fifteen_or_more_on_a_d20_and_a_d8_for_which(self):
        st = fresh()
        got = {}
        for seed in range(1000):
            rng.init(seed)
            s = fresh()
            rng.init(seed)
            line = systems.hit(s)
            bad = systems.damaged(s['Ship'])
            self.assertEqual(bool(line), bool(bad))
            for n in bad:
                got[n] = got.get(n, 0) + 1
        self.assertEqual(set(got), set(systems.NAMES), 'every system can be hit')
        self.assertTrue(160 <= sum(got.values()) <= 240, '17+ on a d20 (Gandor 19:00) is 20 in 100: %d of 1000' % sum(got.values()))

    def test_in_a_fight_and_not_in_the_tutorial(self):
        hits = 0
        for seed in range(40):
            st = fresh()
            rng.init(seed)
            st['Ship']['Soak'] = 0
            shipfight.start(st, [shipfight.make_foe('wake', 'RW')])
            game.command(st, 'fire')
            hits += len(systems.damaged(st['Ship']))
        self.assertGreater(hits, 0)
        for seed in range(40):
            st = fresh()
            rng.init(seed)
            st['Ship']['Soak'] = 0
            shipfight.start(st, [shipfight.make_foe('wake', 'RW')], then={'Guard': True})
            game.command(st, 'fire')
            self.assertEqual(systems.damaged(st['Ship']), [], 'the guarded tutorial fight never breaks the ship')

    def test_damaged_turrets_take_two(self):
        st = fresh()
        set_level(st, 'turrets', systems.DAMAGED)
        shipfight.start(st, [shipfight.make_foe('raider', 'LL')])
        game.command(st, 'fire')
        self.assertTrue(any('turret 1 at' in l and '-2 turrets damaged' in l for l in st['Out']), st['Out'][:6])

    def test_down_turrets_do_not_fire(self):
        st = fresh()
        set_level(st, 'turrets', systems.DOWN)
        shipfight.start(st, [shipfight.make_foe('raider', 'LL')])
        game.command(st, 'fire')
        self.assertIn('  The turrets are down. Nothing fires.', st['Out'])
        self.assertFalse(any('turret 1 at' in l for l in st['Out']))


class Repairs(unittest.TestCase):
    def test_in_flight_down_comes_up_one_with_a_spare(self):
        ok = 0
        for seed in range(30):
            st = fresh()
            set_level(st, 'drive', systems.DOWN)
            st['Ship']['Spares'] = 3
            rng.init(seed)
            systems.fly(st, 7)
            lv = systems.level(st['Ship'], 'drive')
            self.assertIn(lv, (systems.OK, systems.DAMAGED, systems.DOWN))
            if lv == systems.DAMAGED:
                ok += 1
                self.assertTrue(any(l.startswith('Drive, up one. One spare used.') for l in st['Out']))
            self.assertLessEqual(st['Ship']['Spares'], 3)
        self.assertGreater(ok, 0)

    def test_fail_by_five_spends_the_spare(self):
        st = fresh()
        set_level(st, 'drive', systems.DOWN)
        st['Ship']['Spares'] = 2
        real_parts, real_roll = core.skill_parts, rng.randint
        core.skill_parts = lambda *a, **k: []
        rolls = iter([7, 8])
        rng.randint = lambda a, b: next(rolls)
        try:
            systems.fly(st, 2)
        finally:
            core.skill_parts, rng.randint = real_parts, real_roll
        self.assertEqual(st['Ship']['Spares'], 1, 'a 7 against 12 is a fail by five: spent; an 8 is a plain miss: kept')
        self.assertIn('Drive, no change. The spare is spent. 1 aboard.', st['Out'])

    def test_no_spares_no_repair_and_damaged_waits_for_a_yard(self):
        st = fresh()
        set_level(st, 'drive', systems.DOWN)
        systems.fly(st, 7)
        self.assertEqual(systems.level(st['Ship'], 'drive'), systems.DOWN)
        st = fresh()
        set_level(st, 'sensors', systems.DAMAGED)
        st['Ship']['Spares'] = 5
        systems.fly(st, 7)
        self.assertEqual((systems.level(st['Ship'], 'sensors'), st['Ship']['Spares']), (systems.DAMAGED, 5), 'a damaged system is not rolled in flight')

    def test_a_span_runs_the_repairs(self):
        st = fresh()
        set_level(st, 'sensors', systems.DOWN)
        st['Ship']['Spares'] = 6
        st['Ship']['Fuel'] = 5
        rng.init(2)
        calls = []
        real = systems.fly
        systems.fly = lambda s, d: calls.append(d)
        try:
            travel.depart(st, 'S04')
        finally:
            systems.fly = real
        self.assertEqual(len(calls), 1)
        self.assertGreaterEqual(calls[0], 7)

    def test_the_yard(self):
        st = fresh()
        set_level(st, 'drive', systems.DAMAGED)
        set_level(st, 'shields', systems.DOWN)
        game.command(st, 'sub:yard')
        self.assertNotIn('sysrepair', [c for _, c in game.options(st)], 'Saltmere has no yard: no systems work here')
        game.sector.here(st)['Yard'] = True
        opt = [t for t, c in game.options(st) if c == 'sysrepair']
        self.assertEqual(opt, ["Repair the ship's systems: drive, shields. (2 days, 5,000 mk)"])
        marks, day = st['Marks'], st['Day']
        game.command(st, 'sysrepair')
        self.assertEqual(systems.damaged(st['Ship']), [])
        self.assertEqual((st['Marks'], st['Day']), (marks - 5000, day + 2))
        self.assertIn("Everything back to OK. The yard's bill is in the log.", st['Out'])


class VersionTwo(unittest.TestCase):
    """Gandor 15:07: STANDARD 12; the bench in flight; HULL, POWER, SENSORS."""
    def test_standard_is_twelve(self):
        self.assertEqual((systems.EASY, systems.STANDARD), (8, 12))

    def test_with_a_bench_a_damaged_system_comes_back_in_flight(self):
        st = fresh()
        st['Ship']['Bench'] = True
        set_level(st, 'sensors', systems.DAMAGED)
        st['Ship']['Spares'] = 1
        real = core.skill_parts
        core.skill_parts = lambda *a, **k: [(5, 'x')]
        try:
            rng.init(1)
            systems.fly(st, 7)
        finally:
            core.skill_parts = real
        self.assertEqual((systems.level(st['Ship'], 'sensors'), st['Ship']['Spares']), (systems.OK, 0))

    def test_a_weak_frame_and_a_breach(self):
        st = fresh()
        hp = st['Ship']['Hp']
        self.assertEqual(systems.frame(st), [])
        set_level(st, 'hull', systems.DAMAGED)
        self.assertEqual(systems.frame(st), ['  The weak frame gives: 1 more.'])
        self.assertEqual(st['Ship']['Hp'], hp - 1)
        set_level(st, 'hull', systems.DOWN)
        st['Ship']['Cargo'] = {'ore': 3}
        lost = hurt = 0
        for seed in range(40):
            rng.init(seed)
            before = (sum(st['Ship']['Cargo'].values()), sum(c.get('Hurt', 0) for c in st['Ship']['Crew']))
            said = systems.frame(st)
            self.assertEqual(said[0], '  The breach gives: 2 more.')
            lost += before[0] - sum(st['Ship']['Cargo'].values())
            hurt += sum(c.get('Hurt', 0) for c in st['Ship']['Crew']) - before[1]
            st['Ship']['Cargo'] = {'ore': 3}
        self.assertGreater(lost, 0)
        self.assertGreater(hurt, 0)

    def test_the_frame_gives_in_a_fight(self):
        seen = False
        for seed in range(20):
            st = fresh()
            set_level(st, 'hull', systems.DAMAGED)
            st['Ship']['Soak'] = 0
            rng.init(seed)
            shipfight.start(st, [shipfight.make_foe('wake', 'RW')])
            game.command(st, 'evade')
            seen = seen or '  The weak frame gives: 1 more.' in st['Out']
        self.assertTrue(seen)

    def test_the_yard_sees_to_the_hurt(self):
        st = fresh()
        c = st['Ship']['Crew'][0]
        level = c['Level']
        c['Level'] -= 1
        c['Hurt'] = 1
        set_level(st, 'hull', systems.DOWN)
        systems.yard(st)
        self.assertEqual((c['Level'], c.get('Hurt')), (level, None))

    def test_power(self):
        st = fresh()
        set_level(st, 'power', systems.DAMAGED)
        self.assertIsNone(systems.turret_mod(st['Ship']), 'no power to the turrets')
        self.assertTrue(systems.shields_live(st['Ship']))
        set_level(st, 'power', systems.DOWN)
        self.assertFalse(systems.shields_live(st['Ship']))
        shipfight.start(st, [shipfight.make_foe('raider', 'LL')])
        st['Ship']['Soak'] = 5
        self.assertEqual(shipfight._hit_me(st, 4), 0, 'no soak with the power down')
        self.assertEqual(game.options(st)[0][0], 'Hold the range. (The turrets have no power: nothing fires.)')
        self.assertFalse([l for l, _ in game.options(st) if 'and fire' in l], 'no button promises a shot')
        set_level(st, 'power', systems.OK)
        self.assertTrue([l for l, c in game.options(st) if c in ('close', 'open') and 'range and fire' in l])
        set_level(st, 'power', systems.DOWN)
        game.command(st, 'fire')
        self.assertIn('  No power to the turrets. Nothing fires.', st['Out'])

    def test_sensors(self):
        st = fresh()
        set_level(st, 'sensors', systems.DAMAGED)
        rng.init(3)
        core.check(st, 'Sensors', 12, 'a look')
        self.assertTrue(any('-2 sensors damaged' in l for l in st['Out']), st['Out'])
        set_level(st, 'sensors', systems.DOWN)
        self.assertEqual(systems.sensors_mod(st['Ship']), -4)


class VersionThree(unittest.TestCase):
    """Gandor 15:32: LIFE SUPPORT and the tow."""
    def test_stale_air_halves_the_cabins(self):
        st = fresh()
        set_level(st, 'life', systems.DAMAGED)
        self.assertEqual(systems.boarding(st['Ship'], 2, 1), (2, 1, 2, 'The cabin air is stale and the passengers say so. Half fare for the cabins.'))
        set_level(st, 'life', systems.DOWN)
        self.assertEqual(systems.boarding(st['Ship'], 2, 1)[:3], (0, 0, 1))
        self.assertEqual(systems.boarding(st['Ship'], 0, 0), (0, 0, 1, ''), 'nobody asked: nothing to say')
        self.assertEqual(systems.boarding(st['Ship'], 0, 2)[:2], (0, 0), 'the sleepers will not go on ice either')

    def test_stale_air_only_after_the_third_day(self):
        real_parts, real_roll = core.skill_parts, rng.randint
        core.skill_parts = lambda *a, **k: []
        rng.randint = lambda a, b: 12
        try:
            st = fresh()
            set_level(st, 'life', systems.DAMAGED)
            set_level(st, 'sensors', systems.DOWN)
            st['Ship']['Spares'] = 1
            systems.fly(st, 1)
            self.assertEqual(systems.level(st['Ship'], 'sensors'), systems.DAMAGED, 'day one: 12 against 12, the air is still good')
        finally:
            core.skill_parts, rng.randint = real_parts, real_roll

    def test_a_departure_with_the_air_down_carries_nobody(self):
        st = fresh()
        st['Booked'], st['BookedIce'] = 1, 1
        set_level(st, 'life', systems.DOWN)
        st['Ship']['Fuel'] = 5
        rng.init(2)
        travel.depart(st, 'S04')
        self.assertEqual(st['Fares'], 0)
        self.assertIn('Nobody will board a ship with the life support down.', st['Out'])

    def test_stale_air_at_the_arrival_and_late_in_the_span(self):
        st = fresh()
        set_level(st, 'life', systems.DAMAGED)
        st['Screen'] = 'arrive'
        rng.init(3)
        core.check(st, 'Admin', 10, 'papers')
        self.assertTrue(any('-1 stale air' in l for l in st['Out']), st['Out'])
        st['Screen'] = 'port'
        st['Out'] = []
        core.check(st, 'Admin', 10, 'papers')
        self.assertFalse(any('stale air' in l for l in st['Out']), 'in port the air is the port\'s')
        set_level(st, 'life', systems.DOWN)
        self.assertEqual(systems.life_mod(st['Ship']), -2)

    def test_a_down_drive_does_not_lift_and_a_tug_takes_her_to_a_yard(self):
        st = fresh()
        set_level(st, 'drive', systems.DOWN)
        st['Ship']['Fuel'] = 5
        self.assertEqual(travel.can_go(st, 'S04'), 'The drive is down. She will not lift until it is mended: a yard, the spares, or a tug.')
        game.command(st, 'sub:yard')
        yard = systems.nearest_yard(st)
        here = game.sector.here(st)
        if here['Yard']:
            self.assertNotIn('tow', [c for _, c in game.options(st)])
            here['Yard'] = False
            yard = systems.nearest_yard(st)
        self.assertIn('tow', [c for _, c in game.options(st)])
        marks, day, cargo = st['Marks'], st['Day'], dict(st['Ship']['Cargo'])
        game.command(st, 'tow')
        bill = game.shipmod.price_used(st['Ship']['Hull']) * 5 // 100
        self.assertEqual((st['At'], st['Day'], st['Marks'], st['Ship']['Cargo']), (yard['Id'], day + 5, marks - bill, cargo))
        self.assertTrue(st['Out'][-1].startswith('A tug takes %s in tow to %s.' % (st['Ship']['Name'], yard['Name'])))


class TheBench(unittest.TestCase):
    def test_give_a_lot_then_make_spares(self):
        st = fresh()
        holds = st['Ship']['Holds']
        game.command(st, 'sub:yard')
        game.command(st, 'bench')
        self.assertEqual((st['Ship']['Holds'], st['Ship']['Bench']), (holds - 1, True))
        self.assertNotIn('bench', [c for _, c in game.options(st)])
        self.assertNotIn('spares', [c for _, c in game.options(st)], 'no machinery, nothing to make')
        full = fresh()
        full['Ship']['Cargo'] = {'ore': trade.free_holds(full)}
        systems.give_bench(full)
        self.assertFalse(full['Ship'].get('Bench'), 'a full hold has no lot to give')
        st['Ship']['Cargo'] = {'machinery': 2}
        real = core.check
        core.check = lambda *a, **k: True
        try:
            game.command(st, 'spares')
        finally:
            core.check = real
        self.assertEqual((st['Ship']['Spares'], st['Ship']['Cargo']), (6, {'machinery': 1}))
        self.assertIn('Six spares, from one lot of machinery and an afternoon.', st['Out'])
        core.check = lambda *a, **k: False
        try:
            game.command(st, 'spares')
        finally:
            core.check = real
        self.assertEqual((st['Ship']['Spares'], st['Ship']['Cargo']), (6, {'machinery': 1}), 'a miss wastes the afternoon, not the lot')


class ShipParts(unittest.TestCase):
    def setUp(self):
        self.st = fresh()
        self.st['Ship']['Bench'] = True
        self.st['Ship']['Cargo'] = {'machinery': 1}
        game.specialty.lots(self.st).append({'Id': 'salvage', 'Day': 10, 'Paid': 2500, 'Short': False})
        game.command(self.st, 'sub:yard')
        self._check = core.check

    def tearDown(self):
        core.check = self._check

    def test_salvage_and_machinery_make_parts(self):
        st = self.st
        self.assertIn('parts', [c for _, c in game.options(st)])
        core.check = lambda *a, **k: True
        day = st['Day']
        game.command(st, 'parts')
        self.assertEqual([l['Id'] for l in game.specialty.lots(st)], ['shipparts'])
        self.assertEqual((st['Ship']['Cargo'], st['Day']), ({}, day + 1))
        self.assertIn('Salvage and machinery in, one lot of ship parts out. Prew inspects the welds and says nothing, which is approval.', st['Out'])
        self.assertNotIn('parts', [c for _, c in game.options(st)])

    def test_a_miss_wastes_the_day_and_prew_only_if_aboard(self):
        st = self.st
        core.check = lambda *a, **k: False
        day = st['Day']
        game.command(st, 'parts')
        self.assertEqual(([l['Id'] for l in game.specialty.lots(st)], st['Ship']['Cargo'], st['Day']), (['salvage'], {'machinery': 1}, day + 1))
        st['Ship']['Crew'] = [c for c in st['Ship']['Crew'] if 'Prew' not in c['Name']]
        core.check = lambda *a, **k: True
        game.command(st, 'parts')
        self.assertIn('Salvage and machinery in, one lot of ship parts out.', st['Out'])

    def test_no_bench_no_parts(self):
        st = self.st
        st['Ship']['Bench'] = False
        self.assertFalse(systems.can_make_parts(st))


class AJobWaitsForRoom(unittest.TestCase):
    def test_a_fetch_with_no_room_waits(self):
        st = fresh()
        st['Ship']['Cargo'] = {'ore': trade.free_holds(st)}
        st['Gigs'] = [{'Verb': 'fetch', 'Place': st['At'], 'From': 'S04', 'Phase': 'out', 'Lots': 2, 'Object': 'a crate', 'Due': 999, 'Pay': 100, 'Comp': ''}]
        st['Out'] = []
        jobs.on_land(st)
        self.assertEqual(st['Gigs'][0]['Phase'], 'out')
        self.assertGreaterEqual(trade.free_holds(st), 0)


if __name__ == '__main__':
    unittest.main()

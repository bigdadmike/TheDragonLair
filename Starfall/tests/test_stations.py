"""NetRunner (2026-12-02): Gandor GM-DESIGN s21.2. Crew stations named on screen; the engineer's power (guns, shields,
drive) and damage control; sensors lock and jam; the captain's Tactics once a fight; called shots at her drive, turrets
and shields. Orders are 'set:' buttons and do not end the round. And a ship that strikes her colours is out of the fight."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import game, rng, shipfight, systems  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


def fight(gunner=True, engineer=True, band='close'):
    st = game.load(FIX)
    st['Out'], st['Screen'] = [], 'port'
    crew = st['Ship']['Crew']
    if not engineer:
        st['Ship']['Crew'] = [c for c in crew if c['Skill'] != 'Engineer']
    if gunner:
        st['Ship']['Crew'].append({'Name': 'Wes Garza', 'Role': 'Gunner', 'Skill': 'Gunnery', 'Level': 2, 'Pay': 600})
    systems.ensure(st['Ship'])
    rng.init(9)
    e = shipfight.make_foe('raider', 'LL')
    shipfight.start(st, [e], why='test', band=band)
    return st, e


class Dice:
    """rng.randint returns these, in order, then 10s."""
    def __init__(self, *rolls):
        self.rolls = list(rolls)

    def __enter__(self):
        self.real = rng.randint
        rng.randint = lambda a, b: self.rolls.pop(0) if self.rolls else min(b, max(a, 10))
        return self

    def __exit__(self, *a):
        rng.randint = self.real


def go(st, cmd):
    st['Out'] = []
    game.command(st, cmd)
    return st['Out']


class TheScreen(unittest.TestCase):
    def test_every_station_is_named(self):
        st, e = fight()
        line = shipfight.body(st)[-1]
        self.assertEqual(line, 'STATIONS: helm Cass Harrow; guns Wes Garza (1 laser); engineer Elke Prew (power to the guns); '
                               'sensors Cass Harrow; captain Cass Harrow (Tactics ready).')

    def test_an_order_does_not_end_the_round_or_roll(self):
        st, e = fight()
        rng.init(3)
        for cmd in ('set:power:shields', 'set:sensors:lock', 'set:aim:drive', 'set:tactics'):
            go(st, cmd)
        self.assertEqual((st['Fight']['Round'], rng.state()['Draws']), (1, 0))
        o = shipfight.orders(st)
        self.assertEqual((o['power'], o['sensors'], o['aim'], o['tactics']), ('shields', 'lock', 'drive', True))

    def test_no_engineer_no_engineer_orders(self):
        st, e = fight(engineer=False)
        self.assertFalse([c for _, c in shipfight.options(st) if c.startswith('set:power') or c.startswith('set:fix')])
        self.assertNotIn('engineer', shipfight.stations(st))

    def test_the_fire_button_counts_the_aim(self):
        st, e = fight()
        plain = shipfight.gun_odds(st, e)
        go(st, 'set:aim:drive')
        self.assertEqual(plain - shipfight.gun_odds(st, e), 20)
        self.assertIn('aimed at her drive', shipfight.options(st)[0][0])


class Power(unittest.TestCase):
    def test_power_to_the_shields_soaks_one_more_and_the_guns_are_quiet(self):
        st, e = fight()
        go(st, 'set:power:shields')
        self.assertTrue(shipfight.options(st)[0][0].startswith('Hold the range. (The power is on the shields'))
        with Dice(10, 10, 10):
            out = go(st, 'fire')
        self.assertEqual(st['Fight']['Brace'], 3, 'the brace 2, and 1 more')
        self.assertFalse(any('turret 1 at' in l for l in out))
        self.assertIn('  The power is on the shields. The turrets do not fire.', out)

    def test_power_to_the_drive_is_two_more_defence(self):
        st, e = fight()
        go(st, 'set:power:drive')
        with Dice(5, 5):
            go(st, 'fire')
        self.assertEqual(st['Fight']['Evade'], 2)

    def test_back_to_the_guns(self):
        st, e = fight()
        go(st, 'set:power:drive')
        go(st, 'set:power:guns')
        with Dice(15, 1):
            out = go(st, 'fire')
        self.assertTrue(any('Wes Garza, turret 1 at' in l for l in out))


class DamageControl(unittest.TestCase):
    def run_fix(self, roll):
        st, e = fight()
        st['Ship']['Systems']['turrets'] = systems.DAMAGED
        go(st, 'set:fix:turrets')
        with Dice(roll, 1, 1):
            out = go(st, 'fire')
        return st, out

    def test_a_pass_mends_it(self):
        st, out = self.run_fix(15)
        self.assertEqual(systems.level(st['Ship'], 'turrets'), systems.OK)
        self.assertIn('Elke Prew is in the crawlway with a light between the teeth. Turrets: OK.', out)
        self.assertIsNone(shipfight.orders(st)['fix'], 'one try an order')

    def test_a_miss_leaves_it(self):
        st, out = self.run_fix(3)
        self.assertEqual(systems.level(st['Ship'], 'turrets'), systems.DAMAGED)

    def test_a_one_makes_it_worse(self):
        st, out = self.run_fix(1)
        self.assertEqual(systems.level(st['Ship'], 'turrets'), systems.DOWN)

    def test_only_a_damaged_system_is_offered(self):
        st, e = fight()
        st['Ship']['Systems']['drive'] = systems.DOWN
        st['Ship']['Systems']['sensors'] = systems.DAMAGED
        fixes = [c for _, c in shipfight.options(st) if c.startswith('set:fix:')]
        self.assertEqual(fixes, ['set:fix:sensors'])


class SensorsAndCaptain(unittest.TestCase):
    def test_a_lock_is_two_on_the_shot(self):
        st, e = fight()
        go(st, 'set:sensors:lock')
        with Dice(20, 10, 1):
            out = go(st, 'fire')
        self.assertTrue(any('turret 1 at' in l and '+2 sensor lock' in l for l in out), out)

    def test_a_failed_lock_gives_nothing(self):
        st, e = fight()
        go(st, 'set:sensors:lock')
        with Dice(2, 10, 1):
            out = go(st, 'fire')
        self.assertFalse(any('sensor lock' in l for l in out))

    def test_a_jam_is_two_off_their_guns(self):
        st, e = fight()
        go(st, 'set:sensors:jam')
        with Dice(20, 1, 10):
            out = go(st, 'fire')
        self.assertTrue(any(l.startswith('[ROLL] %s, turret 1' % e['Ship']) and '-2 jammed' in l for l in out), out)

    def test_tactics_fires_twice_once_a_fight(self):
        st, e = fight()
        go(st, 'set:tactics')
        with Dice(20, 1, 1, 1):
            out = go(st, 'fire')
        self.assertEqual(sum(1 for l in out if 'Wes Garza, turret 1 at' in l), 2)
        self.assertTrue(st['Fight']['TacticsUsed'])
        self.assertNotIn('set:tactics', [c for _, c in shipfight.options(st)])

    def test_tactics_failed_is_still_spent(self):
        st, e = fight()
        go(st, 'set:tactics')
        with Dice(1, 1, 1):
            out = go(st, 'fire')
        self.assertEqual(sum(1 for l in out if 'Wes Garza, turret 1 at' in l), 1)
        self.assertTrue(st['Fight']['TacticsUsed'])


class CalledShots(unittest.TestCase):
    def shoot(self, st, aim, times=1):
        go(st, 'set:aim:' + aim)
        for _ in range(times):
            with Dice(20, 1, 1, 1, 1):
                go(st, 'fire')

    def test_her_shields_halve_then_fall(self):
        st, e = fight()
        e['Hull'] = e['MaxHull'] = 200
        soak = e['Soak']
        self.shoot(st, 'shields')
        self.assertEqual((e['Sys']['shields'], e['Soak']), (1, soak - soak // 2))
        self.shoot(st, 'shields')
        self.assertEqual((e['Sys']['shields'], e['Soak']), (2, 0))

    def test_her_turrets_damaged_then_silent(self):
        st, e = fight()
        e['Hull'] = e['MaxHull'] = 200
        self.shoot(st, 'turrets')
        with Dice(1, 15):
            out = go(st, 'fire')
        self.assertTrue(any('-2 her turrets damaged' in l for l in out), out)
        go(st, 'set:aim:turrets')
        with Dice(20, 1):
            go(st, 'fire')
        self.assertEqual(e['Sys']['turrets'], 2)
        with Dice(1, 20, 20):
            out = go(st, 'fire')
        self.assertFalse(any(l.startswith('[ROLL] %s, turret' % e['Ship']) for l in out))
        go(st, 'set:aim:none')
        self.assertNotIn('set:aim:turrets', [c for _, c in shipfight.options(st)], 'nothing left to aim at')
        self.assertIn('set:aim:drive', [c for _, c in shipfight.options(st)])

    def test_her_drive_shot_out_ends_it(self):
        st, e = fight()
        e['Hull'] = e['MaxHull'] = 200
        marks = st['Marks']
        self.shoot(st, 'drive', 2)
        self.assertIsNone(st['Fight'])
        self.assertEqual(st['LastFight'], 'won')
        self.assertGreater(st['Marks'], marks, 'her prize')

    def test_a_miss_says_so(self):
        st, e = fight()
        go(st, 'set:aim:drive')
        with Dice(2, 1):
            out = go(st, 'fire')
        self.assertIn('Wes Garza takes the hard shot, and misses it.', out)
        self.assertTrue(any('Wes Garza, turret 1 at' in l and '-4 aimed at her drive' in l for l in out), out)


class StruckColours(unittest.TestCase):
    def test_a_crippled_ship_that_strikes_is_out_of_the_fight(self):
        st, e = fight()
        e['Hull'], e['MaxHull'] = 10, 40
        with Dice(15, 3, 3):
            out = go(st, 'fire')
        self.assertTrue(any('strikes her colours' in l for l in out), out)
        self.assertGreater(e['Hull'], 0)
        self.assertIsNone(st['Fight'], 'she struck her colours: the fight is over')
        self.assertEqual(st['LastFight'], 'won')


if __name__ == '__main__':
    unittest.main()

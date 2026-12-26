"""NetRunner (2026-12-02): Gandor GM-DESIGN s21.2's TURRET LOADS (numbers ruled 16:54 item 3) and the fight's base (item 4).
Laser = today's grade; missile rack 2,000 fitted, missiles 400, 6 a load, 3d6, shot down on her gunner's 11+; sandcaster
3,000 fitted, canisters 100, 10 a load, +2 soak a round on order. The EVEN foe is your best minus 1; a captain alone has
the turret's fire control at Gunnery 1."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import game, loads, rng, shipfight, systems  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


def yard(marks=20000, turrets=2):
    st = game.load(FIX)
    st['Out'], st['Sub'], st['Screen'] = [], 'yard', 'port'
    st['At'] = next(s['Id'] for s in st['Sector']['Systems'] if s['Name'] == 'Anchorhold')
    st['Marks'] = marks
    st['Ship']['Turrets'] = turrets
    systems.ensure(st['Ship'])
    return st


def go(st, cmd):
    st['Out'] = []
    game.command(st, cmd)
    return st['Out']


class Dice:
    def __init__(self, *rolls):
        self.rolls = list(rolls)

    def __enter__(self):
        self.real = rng.randint
        rng.randint = lambda a, b: self.rolls.pop(0) if self.rolls else min(b, max(a, 3))

    def __exit__(self, *a):
        rng.randint = self.real


class AtTheYard(unittest.TestCase):
    def test_fit_and_stock(self):
        st = yard()
        go(st, 'load:0:missile')
        go(st, 'load:missiles:6')
        go(st, 'load:1:sand')
        go(st, 'load:canisters:10')
        self.assertEqual(st['Ship']['Loads'], ['missile', 'sand'])
        self.assertEqual((st['Ship']['Missiles'], st['Ship']['Canisters']), (6, 10))
        self.assertEqual(st['Marks'], 20000 - 2000 - 2400 - 3000 - 1000)

    def test_no_more_than_a_load(self):
        st = yard()
        go(st, 'load:0:missile')
        self.assertIn('load:missiles:6', [c for _, c in game.options(st)])
        go(st, 'load:missiles:6')
        self.assertFalse([c for _, c in game.options(st) if c.startswith('load:missiles')])
        here = next(s for s in st['Sector']['Systems'] if s['Id'] == st['At'])
        loads.act(st, here, ['load', 'missiles', '99'])               # past the buttons: the rack holds six
        self.assertEqual(st['Ship']['Missiles'], 6)

    def test_back_to_a_laser_is_free_and_empties_the_rack(self):
        st = yard()
        go(st, 'load:0:missile')
        go(st, 'load:missiles:6')
        self.assertEqual(st['Ship']['Missiles'], 6)
        m = st['Marks']
        go(st, 'load:0:laser')
        self.assertEqual((st['Ship']['Loads'][0], st['Ship']['Missiles'], st['Marks']), ('laser', 0, m))

    def test_only_at_a_yard(self):
        st = yard()
        st['At'] = next(s['Id'] for s in st['Sector']['Systems'] if s['Name'] == 'Kettle')
        self.assertFalse(loads.yard_options(st, next(s for s in st['Sector']['Systems'] if s['Name'] == 'Kettle')))

    def test_an_old_save_is_all_lasers(self):
        st = yard(turrets=3)
        self.assertEqual(loads.ensure(st['Ship']), ['laser', 'laser', 'laser'])


class InAFight(unittest.TestCase):
    def fight(self, kinds, missiles=6, canisters=10):
        st = yard(turrets=len(kinds))
        st['Ship']['Loads'] = list(kinds)
        st['Ship']['Missiles'], st['Ship']['Canisters'] = missiles, canisters
        st['Sub'] = ''
        e = shipfight.make_foe('raider', 'LL')
        e['Hull'] = e['MaxHull'] = 300
        shipfight.start(st, [e], why='test', band='medium')
        return st, e

    def test_a_missile_hits_for_3d6(self):
        st, e = self.fight(['missile'])
        with Dice(5, 20, 6, 6, 6, 1):                    # her gunner 5: not shot down; ours 20; 3d6 = 18
            out = go(st, 'fire')
        self.assertIn('The missile reaches her. The whole board lights.', out)
        self.assertEqual(e['Hull'], 300 - 18, 'a natural 20 goes past the shield')
        self.assertEqual(st['Ship']['Missiles'], 5)

    def test_her_gunner_can_shoot_it_down(self):
        st, e = self.fight(['missile'])
        with Dice(11, 1):
            out = go(st, 'fire')
        self.assertTrue(any('A small bright flower' in l for l in out))
        self.assertEqual((e['Hull'], st['Ship']['Missiles']), (300, 5))

    def test_an_empty_rack_does_nothing(self):
        st, e = self.fight(['missile'], missiles=0)
        with Dice(1):
            out = go(st, 'fire')
        self.assertIn('The missile rack is empty.', out)
        self.assertFalse(any('turret 1 at' in l for l in out))

    def test_the_sandcaster_on_order(self):
        st, e = self.fight(['laser', 'sand'])
        self.assertIn('set:sand', [c for _, c in shipfight.options(st)])
        go(st, 'set:sand')
        with Dice(1, 1):
            out = go(st, 'fire')
        self.assertEqual(st['Ship']['Canisters'], 9)
        self.assertEqual(st['Fight']['Brace'], 2 + loads.SAND_SOAK)
        self.assertEqual(sum(1 for l in out if 'turret' in l and ' at ' in l and (l.startswith('[ROLL] Cass') or l.startswith('[ROLL] the fire control'))), 1, 'the caster does not shoot')   # STATIONS: Cass at the helm, the guns on fire control
        self.assertFalse(shipfight.orders(st)['sand'], 'one round an order')

    def test_no_canisters_no_cloud(self):
        st, e = self.fight(['sand'], canisters=0)
        self.assertNotIn('set:sand', [c for _, c in shipfight.options(st)])


class TheBase(unittest.TestCase):
    def test_the_even_foe_is_your_best_minus_one(self):
        st = yard()
        st['Ship']['Crew'].append({'Name': 'Wes Garza', 'Role': 'Gunner', 'Skill': 'Gunnery', 'Level': 3, 'Pay': 600})
        e = shipfight.even_foe(st)
        self.assertEqual((e['Gunnery'], e['Pilot']), (2, max(0, shipfight.helm(st) - 1)))

    def test_a_captain_alone_has_fire_control_at_one(self):
        st = yard()
        st['Ship']['Crew'] = []
        self.assertEqual(shipfight.gun_rank(st), (1, 'fire control'))   # STATIONS 3: the empty gun station's program
        st = yard()
        self.assertEqual(shipfight.gun_rank(st), (1, 'fire control'), 'STATIONS: an untrained hand (-3) does not take the guns from the Gunnery 1 program')


if __name__ == '__main__':
    unittest.main()

"""SF-18 (Doc, BACKLOG-Starfall #11): ship quirks from data/ships.json Quirks, the Marigold's own and a used hull's one."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import core, game, quirks, rng, ship, specialty, travel  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


def fresh():
    st = game.load(FIX)
    st['Out'] = []
    return st


def by_tag(tag):
    return next(i for i, s in quirks.slots().items() if s['Tag'] == tag)


class TheSlots(unittest.TestCase):
    def test_twenty_slots_each_with_words(self):
        s = quirks.slots()
        self.assertEqual(len(s), 20)
        for q in s.values():
            self.assertTrue(q['Name'] and q['Text'] and q['Effect'], q['Id'])

    def test_an_older_save_gets_the_marigolds_own_once(self):
        st = fresh()
        st['Ship'].pop('Quirks', None)
        quirks.ensure(st)
        self.assertEqual(st['Ship']['Quirks'], core.by_file('ships.json')['Quirks']['TheMarigoldsOwn'])
        quirks.ensure(st)
        self.assertEqual(len(st['Ship']['Quirks']), 3)
        self.assertIn('HER QUIRKS:', '\n'.join(ship.sheet(st)))


class WhatTheyDo(unittest.TestCase):
    def test_good_bones_and_extra_mount_change_her_build(self):
        sh = ship.new_ship('tern', 'Test', 0, 0)
        hp, tur, ag = sh['MaxHp'], sh['Turrets'], sh['Agility']
        quirks.give(sh, by_tag('good-bones'))
        quirks.give(sh, by_tag('extra-mount'))
        quirks.give(sh, by_tag('good-bones'))                    # never twice
        self.assertEqual((sh['MaxHp'], sh['Turrets'], sh['Agility']), (hp + 3, tur + 1, ag - 1))

    def test_thirsty_burns_a_span_more_every_five(self):
        st = fresh()
        st['Ship']['Quirks'] = [by_tag('thirsty')]
        st['Ship']['Fuel'], st['Ship']['FuelFrac'] = 4, 0.0
        for _ in range(5):
            quirks.fuel_after_span(st)
        self.assertEqual(st['Ship']['Fuel'], 3)

    def test_sips_saves_a_span_every_five(self):
        st = fresh()
        st['Ship']['Quirks'] = [by_tag('sips-fuel')]
        st['Ship']['Fuel'], st['Ship']['FuelFrac'] = 2, 0.0
        for _ in range(5):
            quirks.fuel_after_span(st)
        self.assertEqual(st['Ship']['Fuel'], 3)

    def test_sips_keeps_its_saving_when_the_tanks_are_full(self):
        st = fresh()
        st['Ship']['Quirks'] = [by_tag('sips-fuel')]
        st['Ship']['Fuel'] = st['Ship']['MaxFuel']
        st['Ship']['FuelFrac'] = 0.0
        for _ in range(7):
            quirks.fuel_after_span(st)
        self.assertEqual(st['Ship']['FuelFrac'], -1.0)
        st['Ship']['Fuel'] -= 2
        quirks.fuel_after_span(st)
        self.assertEqual(st['Ship']['Fuel'], st['Ship']['MaxFuel'] - 1)

    def test_old_charts_plus_two_in_their_groups_worlds(self):
        st = fresh()
        st['Ship']['Quirks'] = [by_tag('old-charts')]
        st['Ship']['ChartsGroup'] = 'HA'
        self.assertEqual(quirks.plot_mod(st, {'Faction': 'HA'})[0][0], 2)
        self.assertEqual(quirks.plot_mod(st, {'Faction': 'VA'})[0][0], -1)

    def test_galley_and_seals_set_life_support(self):
        st = fresh()
        st['Ship']['Quirks'] = []
        base = ship.cycle_cost(st)[1]
        st['Ship']['Quirks'] = [by_tag('leaky-seals')]
        self.assertEqual(ship.cycle_cost(st)[1], base * 180 // 150)

    def test_tired_frame_repairs_cheaper(self):
        st = fresh()
        here = {'Name': 'Nowhere'}
        st['Ship']['Quirks'] = []
        full = ship.repair_price(here, st)
        st['Ship']['Quirks'] = [by_tag('tired-frame')]
        self.assertEqual(ship.repair_price(here, st), full * 2 // 3)

    def test_false_bulkhead_eases_customs(self):
        wins = {}
        for q in ([], [by_tag('false-bulkhead')]):
            n = 0
            for seed in range(60):
                st = fresh()
                st['At'] = next(s['Id'] for s in st['Sector']['Systems'] if s['Name'] == 'Tessal')
                st['Ship']['Quirks'] = list(q)
                st['Ship']['Spec'] = [{'Id': 'contraband', 'Day': st['Day'], 'Paid': 1, 'Short': False}]
                rng.init(seed)
                specialty.on_land(st)
                n += bool(specialty.lots(st))
            wins[bool(q)] = n
        self.assertGreater(wins[True], wins[False])

    def test_only_quirks_in_play_are_drawn_or_shown(self):
        for _ in range(30):
            sh = ship.new_ship('tern', 'Test', 0, 0)
            sh['Quirks'] = []
            got = quirks.used(sh)
            self.assertIn(got[0]['Tag'], quirks.WIRED)
        st = fresh()
        st['Ship']['Quirks'] = list(core.by_file('ships.json')['Quirks']['TheMarigoldsOwn'])
        text = '\n'.join(quirks.lines(st['Ship']))
        self.assertIn('Old Charts', text)
        self.assertNotIn('Stubborn', text)
        self.assertNotIn('not in play', text)

    def test_a_used_hull_comes_with_one_quirk(self):
        sh = ship.new_ship('tern', 'Test', 0, 0)
        sh['Quirks'] = []
        got = quirks.used(sh)
        self.assertEqual(len(got), 1)
        self.assertEqual(len(sh['Quirks']), 1)

    def test_cold_start_can_cost_a_day(self):
        lost = 0
        for seed in range(20):
            st = fresh()
            st['Ship']['Quirks'] = [by_tag('cold-start')]
            st['Ship']['Fuel'] = st['Ship']['MaxFuel']
            st['Ship']['Crew'] = [c for c in st['Ship']['Crew'] if c['Role'] != 'Engineer']
            target = next(iter(travel.sector.reach(st, st['Ship']['Span'])))
            rng.init(seed)
            day = st['Day']
            travel.depart(st, target)
            if 'will not wake' in '\n'.join(st['Out']):
                lost += 1
                self.assertGreaterEqual(st['Day'] - day, travel.DAYS + 1)
        self.assertGreater(lost, 0)


if __name__ == '__main__':
    unittest.main()

"""SF-20 (Doc, BACKLOG-Starfall #11): gear and kits as items (Dexter X5, data/gear.json): tools in checks, weapons and armour
in a boarding fight, the career kit's things, the outfitter."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import boarding, core, game, gear, sector  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


def fresh():
    st = game.load(FIX)
    st['Out'] = []
    st['Pc']['Items'] = []
    return st


class Gear(unittest.TestCase):
    def test_forty_things_and_eight_kits_all_real(self):
        self.assertEqual(len(gear.data()['Gear']), 40)
        for c in core.data()['Careers']:
            kit = gear.kit_for(c['Id'])
            self.assertTrue(kit, c['Id'])
            for i in kit:
                self.assertIsNotNone(gear.item(i), i)

    def test_a_tool_adds_to_the_captains_check(self):
        st = fresh()
        before = sum(a for a, _ in core.skill_parts(st['Pc'], 'Sensors'))
        st['Pc']['Items'] = ['Hand scanner']
        parts = core.skill_parts(st['Pc'], 'Sensors')
        self.assertEqual(sum(a for a, _ in parts), before + 1)
        self.assertIn((1, 'hand scanner'), parts)

    def test_a_scoped_tool_waits(self):
        st = fresh()
        before = sum(a for a, _ in core.skill_parts(st['Pc'], 'Admin'))
        st['Pc']['Items'] = ['Sealed papers']
        self.assertEqual(sum(a for a, _ in core.skill_parts(st['Pc'], 'Admin')), before)

    def test_armour_and_a_gun_in_the_boarding_fight(self):
        st = fresh()
        pc = st['Pc']
        plain = boarding._captain(pc)
        pc['Items'] = ['Marine half-plate', 'Carbine', 'Riot shield']
        armed = boarding._captain(pc)
        dex = core.mod(pc['Abilities']['DEX'])
        self.assertEqual(armed['Defence'], max(plain['Defence'], 15 + min(dex, 2)) + 2)
        self.assertEqual(armed['GunDice'], '1d10')
        self.assertIsNone(plain['GunDice'])

    def test_the_outfitter_keeps_the_law_and_the_size(self):
        st = fresh()
        for s in st['Sector']['Systems']:
            sh = gear.shelf(st, s)
            if not s['Pattern']:
                self.assertEqual(sh, [])
                continue
            if s['Pattern'] != 'haven':
                for g in sh:
                    self.assertGreater(int(g['LawLimit']), int(s['Law']), (s['Name'], g['Id']))

    def test_buy_and_sell_at_half(self):
        st = fresh()
        here = next(s for s in st['Sector']['Systems'] if gear.shelf(st, s))
        st['At'] = here['Id']
        g = gear.shelf(st, here)[0]
        m = st['Marks'] = 50000
        self.assertTrue(gear.buy(st, g['Id']))
        self.assertTrue(gear.sell(st, g['Id']))
        self.assertEqual(st['Marks'], m - g['Price'] + g['Price'] // 2)

    def test_an_older_save_with_the_kit_gets_its_things_once(self):
        st = fresh()
        del st['Pc']['Items']
        kit = core.data()['Creation']['Kits'][st['Pc']['Career']]
        st['Pc']['Gear'] = [kit]
        gear.ensure(st)
        self.assertEqual(st['Pc']['Items'], gear.kit_for(st['Pc']['Career']))
        gear.ensure(st)
        self.assertEqual(st['Pc']['Items'], gear.kit_for(st['Pc']['Career']))


if __name__ == '__main__':
    unittest.main()

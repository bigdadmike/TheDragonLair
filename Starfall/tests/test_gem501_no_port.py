"""GEM-501 (NetRunner, from Duet's 0.15.6 review M-04, F-01, C2): a world with no port always has a way on. With the
drive DOWN, or with dry tanks where there is no gas giant, "Send a distress call" runs the tug that already exists."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import game, sector, systems  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


def at(sys_id, drive=None, fuel=None):
    s = game.load(FIX)
    s['At'], s['Screen'], s['Sub'] = sys_id, 'port', ''
    s.pop('Fight', None)
    systems.ensure(s['Ship'])
    if drive is not None:
        s['Ship']['Systems']['drive'] = drive
    if fuel is not None:
        s['Ship']['Fuel'] = fuel
    return s


def cmds(s):
    return [o['Cmd'] for o in game.view(s)['Options']]


class NoPort(unittest.TestCase):
    def setUp(self):
        self.bare = [x for x in game.load(FIX)['Sector']['Systems'] if not x['Port']]

    def test_there_are_five_and_the_review_named_them(self):
        names = sorted(x['Name'] for x in self.bare)
        self.assertEqual(len(names), 5, names)
        for n in ('Sorrow', "Widow's Lane"):
            self.assertIn(n, names)

    def test_every_bare_world_has_a_way_on_in_both_states(self):
        for x in self.bare:
            for what, kw in (('drive down', {'drive': systems.DOWN}), ('dry tanks', {'fuel': 0}), ('both', {'drive': systems.DOWN, 'fuel': 0})):
                s = at(x['Id'], **kw)
                c = cmds(s)
                if what == 'dry tanks' and sector.here(s)['Gas']:
                    self.assertIn('skim', c, (x['Name'], what))          # she can skim her way out
                    self.assertNotIn('tow', c)
                    continue
                self.assertIn('tow', c, (x['Name'], what, c))
                day, marks, owing = s['Day'], s['Marks'], s['Ship']['Balance']
                game.command(s, 'tow')
                here = sector.here(s)
                self.assertTrue(here['Pattern'] and here['Yard'], (x['Name'], what, here['Name']))   # she reaches a yard
                self.assertEqual(s['Day'], day + 5)
                self.assertTrue(s['Marks'] < marks or s['Ship']['Balance'] > owing)                   # and somebody paid the tug
                self.assertEqual(s['LandDay'], s['Day'])
                self.assertTrue(any('distress call' in l for l in s['Out']), s['Out'])

    def test_no_call_when_she_can_fly(self):
        for x in self.bare:
            self.assertNotIn('tow', cmds(at(x['Id'], drive=systems.OK, fuel=3)), x['Name'])

    def test_a_port_is_as_before(self):
        s = game.load(FIX)
        s['Sub'] = ''
        s['Ship']['Fuel'] = 0
        self.assertEqual(systems.stranded(s), '')
        self.assertNotIn('tow', cmds(s))                         # dry tanks at a port: buy fuel, no tug from the main screen

    def test_the_sheet_warns_about_a_damaged_drive(self):
        s = at(self.bare[0]['Id'], drive=systems.DAMAGED)
        self.assertIn('she will not lift', systems.lines(s['Ship']))
        self.assertNotIn('she will not lift', systems.lines(at(self.bare[0]['Id'], drive=systems.OK)['Ship']))


if __name__ == '__main__':
    unittest.main()

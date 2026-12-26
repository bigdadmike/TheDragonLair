"""SF-36 (Doc; Gandor GM-DESIGN s2 and s3): the tech tree, and outposts as ruled."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import game, outposts, rng, sector, tech, trade  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


def at(name, marks=500000):
    st = game.load(FIX)
    st['Out'], st['Marks'], st['Sub'], st['Screen'] = [], marks, '', 'port'
    st['At'] = next(s['Id'] for s in st['Sector']['Systems'] if s['Name'] == name)
    st['Seen'] = [s['Id'] for s in st['Sector']['Systems']]
    st['ChartroomDay'] = st['Day']                                   # SF-67: the chart room has had its say today
    return st


def cmds(st):
    return [o['Cmd'] for o in game.view(st)['Options']]


class TheTechTree(unittest.TestCase):
    def test_research_starts_only_at_a_research_world(self):
        self.assertNotIn('sub:tech', cmds(at('Anchorhold')))
        st = at('Orrery')
        self.assertIn('sub:tech', cmds(st))
        game.command(st, 'sub:tech')
        c = cmds(st)
        self.assertIn('tech:start:racks', c)
        self.assertNotIn('tech:start:mast', c)                      # tier 2 needs a tier 1 of its branch
        self.assertNotIn('tech:start:second', c)                    # not built yet

    def test_a_ship_node_is_done_then_fitted_at_a_yard_or_hub(self):
        st = at('Orrery')
        holds = st['Ship']['Holds']
        game.command(st, 'sub:tech')
        game.command(st, 'tech:start:racks')
        self.assertEqual(st['Tech']['Project']['Ready'], st['Day'] + tech.days(st, tech.node('racks')))
        self.assertEqual(st['Marks'], 500000 - 15000)
        st['Day'] = st['Tech']['Project']['Ready']
        tech.tick(st)
        self.assertIn('racks', st['Tech']['Fit'])
        self.assertFalse(tech.has(st, 'racks'))
        tech.fit(st, sector.get(st, next(s['Id'] for s in st['Sector']['Systems'] if s['Name'] == 'Anchorhold')))
        self.assertEqual(st['Ship']['Holds'], holds + 1)
        self.assertTrue(tech.has(st, 'racks'))

    def test_computers_and_a_scientist_speed_it_never_below_half(self):
        st = at('Orrery')
        n = tech.node('drive')
        self.assertEqual(tech.days(st, n), n['Days'] * (100 - 10 * max(0, __import__('starfall').core.rank(trade.best(st, 'Computers'), 'Computers'))) // 100)
        st['Pc']['Skills']['Computers'] = 9
        st['Ship']['Crew'].append({'Name': 'X', 'Role': 'Scientist', 'Skill': 'Computers', 'Level': 2, 'Pay': 1000})
        self.assertEqual(tech.days(st, n), n['Days'] // 2)

    def test_the_dish_is_researched_only_at_orrery(self):
        st = at('Pale')
        st['Tech'] = {'Done': ['cold', 'battery'], 'Fit': [], 'Project': None}
        self.assertFalse(tech.here_ok(st, sector.here(st), tech.node('dish')))
        st = at('Orrery')
        self.assertTrue(tech.here_ok(st, sector.here(st), tech.node('dish')))


class OutpostsAsRuled(unittest.TestCase):
    def _claim(self, st, sid):
        game.command(st, 'sub:claim')
        game.command(st, 'op:claim:' + sid)
        game.command(st, 'op:name:Test')

    def test_no_claim_on_a_hub_law_4_the_shoal_or_sorrow(self):
        st = at('Anchorhold')
        ids = [s['Id'] for s in outposts.claimable(st)]
        for s in st['Sector']['Systems']:
            if s.get('Seat') or s['Law'] >= 4 or s['Id'] in ('S40', 'S13'):
                self.assertNotIn(s['Id'], ids)
        self.assertIn('S30', ids)

    def test_ore_a_week_per_ten_upkeep_and_the_pad_sells(self):
        st = at('Anchorhold')
        self._claim(st, 'S30')
        o = st['Outpost']
        o['Settlers'] = 40
        rng.init(1)
        st['Day'] += 28
        sector.get(st, 'S30')['Danger'] = 0                         # no raids in this test
        outposts.tick(st)
        self.assertEqual(o['Pile'], 16)
        self.assertEqual(o['Owed'], 40 * outposts.UPKEEP)
        o['Level'] = 2
        st['Day'] += 7
        outposts.tick(st)
        self.assertEqual(o['Pile'], 16 + 4 - 2)
        marks = st['Marks']
        outposts.settle(st)
        self.assertEqual(st['Marks'], marks + 2 * trade.good('ore')['Base'] * 70 // 100 - 40 * outposts.UPKEEP)

    def test_a_level_needs_its_research(self):
        st = at('Anchorhold')
        self._claim(st, 'S30')
        st['At'] = 'S30'
        st['Outpost']['Landed'] = True
        st['Outpost']['TributeAsked'] = True
        game.command(st, 'sub:outpost')
        self.assertNotIn('op:level', cmds(st))
        st['Tech'] = {'Done': ['pad'], 'Fit': [], 'Project': None}
        game.command(st, 'sub:outpost')
        self.assertIn('op:level', cmds(st))
        game.command(st, 'op:level')
        self.assertEqual(st['Outpost']['Level'], 2)

    def test_guns_cut_raids_to_a_quarter(self):
        hit = {}
        for lvl in (1, 3):
            n = 0
            for seed in range(400):
                st = at('Anchorhold')
                self._claim(st, 'S30')
                st['Outpost'].update({'Settlers': 50, 'Pile': 5, 'Level': lvl, 'Since': st['Day']})
                rng.init(seed)
                st['Day'] += 7
                outposts.tick(st)
                n += bool(st['Outpost'].get('Raided'))
            hit[lvl] = n
        self.assertGreater(hit[1], 2 * hit[3])

    def test_the_lowlane_ask_tribute_once(self):
        st = at('Anchorhold')
        self._claim(st, 'S30')
        st['At'] = 'S30'
        st['Outpost']['Landed'] = True
        game.command(st, 'sub:outpost')
        self.assertIn('op:tribute:pay', cmds(st))
        game.command(st, 'op:tribute:pay')
        self.assertTrue(st['Outpost']['Tribute'])
        game.command(st, 'sub:outpost')
        self.assertNotIn('op:tribute:pay', cmds(st))


if __name__ == '__main__':
    unittest.main()

"""system.py - ported by meaning from the reference's Test-SH.System.ps1 (27 checks) and Test-SH.SystemCheck.ps1 (13)."""
import copy
import unittest

from helpers import DATA
from splithorizon import content, system

ICE = [{'Id': 'bar-1', 'Name': 'Clay Tile', 'Type': 'Barrier', 'Tier': 1, 'Strength': 2, 'Damage': 0, 'Protocol': 'logic'},
       {'Id': 'atk-1', 'Name': 'Chisel', 'Type': 'Attack', 'Tier': 1, 'Strength': 2, 'Damage': 1}]


def template():
    return {'Id': 'sys-t', 'Name': 'Test', 'Tier': 1, 'Entry': 'n1',
            'Nodes': [{'Id': 'n1', 'Kind': 'Gateway', 'IceId': '', 'Loot': 0, 'Objective': False},
                      {'Id': 'n2', 'Kind': 'Junction', 'IceId': 'bar-1', 'Loot': 0, 'Objective': False},
                      {'Id': 'n3', 'Kind': 'DataStore', 'IceId': 'atk-1', 'Loot': 80, 'Objective': True},
                      {'Id': 'n4', 'Kind': 'DataStore', 'IceId': '', 'Loot': 40, 'Objective': False}],
            'Links': [{'A': 'n1', 'B': 'n2'}, {'A': 'n2', 'B': 'n3'}, {'A': 'n2', 'B': 'n4'}]}


class InstanceTests(unittest.TestCase):
    def setUp(self):
        self.live = system.new_instance(template(), ICE)

    def test_the_copy_has_the_template(self):
        live = self.live
        self.assertEqual((live['Id'], live['Entry'], live['Tier'], len(live['Nodes']), len(live['Links'])), ('sys-t', 'n1', 1, 4, 3))

    def test_the_entry_is_known_and_the_rest_is_dark(self):
        n1, n2 = system.node(self.live, 'n1'), system.node(self.live, 'n2')
        self.assertEqual((n1['Revealed'], n1['Visited'], n1['Ice'], n1['Access'], n1['Looted']), (True, True, None, 0, False))
        self.assertEqual((n2['Revealed'], n2['Visited']), (False, False))

    def test_ice_is_a_live_copy(self):
        ice = system.node(self.live, 'n2')['Ice']
        self.assertEqual(ice, {'Id': 'bar-1', 'Name': 'Clay Tile', 'Type': 'Barrier', 'Strength': 2, 'Damage': 0, 'Protocol': 'logic', 'Broken': False, 'Bypassed': False})
        n3 = system.node(self.live, 'n3')
        self.assertEqual((n3['Loot'], n3['Objective'], n3['Ice']['Damage'], n3['Ice']['Protocol']), (80, True, 1, ''))
        ice['Broken'] = True
        ice['Strength'] = 0
        fresh = system.new_instance(template(), ICE)
        self.assertEqual((system.node(fresh, 'n2')['Ice']['Broken'], system.node(fresh, 'n2')['Ice']['Strength']), (False, 2))
        self.assertEqual(ICE[0]['Strength'], 2)
        self.assertNotIn('Broken', ICE[0])

    def test_a_modules_own_ice_keeps_its_name_and_protocol(self):
        t = template()
        t['Nodes'][1].update({'IceName': 'Confetti', 'IceProtocol': 'phantom'})
        ice = system.node(system.new_instance(t, ICE), 'n2')['Ice']
        self.assertEqual((ice['Name'], ice['Protocol'], ice['Type'], ice['Id']), ('Confetti', 'phantom', 'Barrier', 'bar-1'))

    def test_neighbors(self):
        self.assertEqual(system.neighbors(self.live, 'n2'), ['n1', 'n3', 'n4'])
        self.assertEqual(system.neighbors(self.live, 'n1'), ['n2'])
        self.assertEqual(system.neighbors(self.live, 'n4'), ['n2'])

    def test_errors(self):
        with self.assertRaisesRegex(system.SystemError_, 'Unknown node: n9'):
            system.node(self.live, 'n9')
        with self.assertRaisesRegex(system.SystemError_, 'Unknown node: n9'):
            system.neighbors(self.live, 'n9')
        bad = template()
        bad['Nodes'][1]['IceId'] = 'blk-9'
        with self.assertRaisesRegex(system.SystemError_, 'Unknown ICE: blk-9'):
            system.new_instance(bad, ICE)


class CheckTests(unittest.TestCase):
    def test_a_good_template(self):
        self.assertEqual(system.check_template(template(), ICE), [])

    def one(self, change):
        t = template()
        change(t)
        return system.check_template(t, ICE)

    def test_each_fault(self):
        self.assertEqual(self.one(lambda t: t['Nodes'][1].update(Kind='Lobby')), ['node n2: unknown Kind Lobby'])
        self.assertEqual(self.one(lambda t: t['Nodes'][1].update(IceId='blk-9')), ['node n2: unknown ICE blk-9'])
        self.assertEqual(self.one(lambda t: t['Nodes'][2].update(Objective=False)), ['template: no objective node'])
        self.assertEqual(self.one(lambda t: t.update(Entry='n0')), ['template: Entry is not a node: n0'])
        self.assertEqual(self.one(lambda t: t['Links'].pop()), ['node n4: not reachable from Entry'])
        self.assertEqual(self.one(lambda t: t['Links'].append({'A': 'n4', 'B': 'n7'})), ['link: unknown node n7'])
        duplicate = self.one(lambda t: t['Nodes'].append(dict(t['Nodes'][3])))
        self.assertEqual(duplicate, ['node: duplicate Id n4'])

    def test_not_a_template(self):
        self.assertEqual(system.check_template(None, ICE), ['template: is null'])
        self.assertEqual(system.check_template({'Id': 'x', 'Tier': 1}, ICE), ['template: missing Name', 'template: missing Entry', 'template: missing Nodes', 'template: missing Links'])

    def test_an_empty_catalog_makes_every_ice_unknown(self):
        self.assertEqual(system.check_template(template(), []), ['node n2: unknown ICE bar-1', 'node n3: unknown ICE atk-1'])

    def test_five_faults_give_five_problems(self):
        def wreck(t):
            t['Nodes'][0]['Kind'] = 'Lobby'
            t['Nodes'][1]['IceId'] = 'blk-9'
            t['Nodes'][2]['Objective'] = False
            t['Links'].pop()
            t['Links'].append({'A': 'n1', 'B': 'n8'})
        self.assertEqual(len(self.one(wreck)), 5)

    def test_reachable(self):
        t = template()
        t['Nodes'].append({'Id': 'island', 'Kind': 'DataStore', 'IceId': '', 'Loot': 0, 'Objective': False})
        self.assertEqual(system.reachable(t), ['n1', 'n2', 'n3', 'n4'])

    def test_checking_changes_nothing(self):
        t = template()
        before = copy.deepcopy(t)
        system.check_template(t, ICE)
        system.new_instance(t, ICE)
        self.assertEqual(t, before)

    def test_the_games_own_systems_are_good(self):
        game = content.load_content(DATA)
        self.assertEqual(len(game['Systems']), 6)
        for t in game['Systems']:
            self.assertEqual(system.check_template(t, game['Ice']), [], t['Id'])
            system.new_instance(t, game['Ice'])


if __name__ == '__main__':
    unittest.main()

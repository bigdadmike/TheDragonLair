"""SF-32 (Doc; owner 13:38 "player bases"): outposts v1 - claim, settlers, the pile, the depot. Numbers are stand-ins."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import game, outposts, sector, trade  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


def at_hub():
    st = game.load(FIX)
    st['Out'] = []
    st['Marks'] = 200000
    st['At'] = next(s['Id'] for s in st['Sector']['Systems'] if s['Name'] == 'Anchorhold')
    st['Seen'] = list(set(st['Seen'] + ['S30', 'S29', 'S40']))
    st['Ship']['Cargo'] = {}
    st['Sub'] = ''
    st['Screen'] = 'port'
    return st


def claim(st):
    game.command(st, 'sub:claim')
    game.command(st, 'op:claim:S30')
    game.command(st, 'op:name:Fair Warning')


def cmds(st):
    return [o['Cmd'] for o in game.view(st)['Options']]


class Outposts(unittest.TestCase):
    def test_claim_at_a_hub_only_charted_no_port_rocks_not_the_shoal(self):
        st = at_hub()
        self.assertIn('sub:claim', cmds(st))
        game.command(st, 'sub:claim')
        c = cmds(st)
        self.assertIn('op:claim:S30', c)
        self.assertNotIn('op:claim:S40', c)
        game.command(st, 'op:claim:S30')
        self.assertEqual(st['Sub'], 'claimname')                       # Shakespeare O1: name it
        game.command(st, 'op:name:Gritty Hope')                        # typed
        self.assertEqual(st['Outpost']['Rock'], 'Gritty Hope')
        self.assertEqual(st['Outpost']['At'], 'S30')
        self.assertEqual(st['Outpost']['Good'], 'ore')
        self.assertEqual(st['Marks'], 200000 - outposts.CLAIM_PRICE)
        self.assertNotIn('sub:claim', cmds(st))                          # one outpost

    def test_a_wet_world_farms(self):
        self.assertEqual(outposts.good_for('S29'), 'provisions')

    def test_settlers_take_hold_room_and_land_at_the_outpost(self):
        st = at_hub()
        claim(st)
        free = trade.free_holds(st)
        settle = next(c for c in cmds(st) if c.startswith('op:settle:'))
        n = int(settle.split(':')[2])
        game.command(st, settle)
        self.assertEqual(st['Ship']['Settlers'], n)
        self.assertEqual(trade.free_holds(st), free - n // outposts.PER_LOT)
        st['At'] = 'S30'
        game.command(st, 'sub:outpost')
        game.command(st, 'op:land')
        self.assertEqual((st['Outpost']['Settlers'], st['Ship']['Settlers']), (n, 0))
        self.assertEqual(st['Sub'], 'firstland')                       # Shakespeare O2, the first time
        self.assertIn('"It\'s ours."', '\n'.join(game.view(st)['Text']))

    def test_it_makes_a_lot_a_week_per_ten_and_you_haul_it_free(self):
        st = at_hub()
        claim(st)
        sector.get(st, 'S30')['Danger'] = 0                 # SF-36: raids are a week's 4% x danger; none here
        st['Outpost']['Settlers'] = 40
        st['Day'] += 14
        outposts.tick(st)
        self.assertEqual(st['Outpost']['Pile'], 8)
        st['Day'] += 70
        outposts.tick(st)
        self.assertEqual(st['Outpost']['Pile'], outposts.PILE_CAP)
        st['At'] = 'S30'
        st['Marks'] = 0
        game.command(st, 'sub:outpost')
        game.command(st, [c for c in cmds(st) if c.startswith('op:load:')][0])
        self.assertEqual(st['Ship']['Cargo']['ore'], min(outposts.PILE_CAP, st['Ship']['Holds']))
        self.assertEqual(st['Marks'], 0)

    def test_the_depot_holds_cargo_off_the_ship(self):
        st = at_hub()
        claim(st)
        st['At'] = 'S30'
        st['Ship']['Cargo'] = {'machinery': 3}
        game.command(st, 'sub:outpost')
        game.command(st, 'op:store:machinery:3')
        self.assertEqual((st['Ship']['Cargo'], st['Outpost']['Depot']), ({}, {'machinery': 3}))
        st['Ship']['Cargo'] = {'ore': 7}
        game.command(st, 'op:fetch:machinery:1')
        self.assertEqual((st['Ship']['Cargo'], st['Outpost']['Depot']['machinery']), ({'ore': 7, 'machinery': 1}, 2))


if __name__ == '__main__':
    unittest.main()

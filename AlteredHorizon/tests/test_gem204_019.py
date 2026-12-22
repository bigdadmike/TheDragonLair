"""0.1.9 (Clock, GM_Ruling_GEM-204 and altered_horizon_018_CLOCK_v1.json): every normal run starts in Port Halloran, with an
opt-in random start city; Carrier parts are additive and cancel (NetRunner's 0.1.8.2, approved), net clamped to [-2, +2]."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'tests'))

import altered
from altered import city, echoes, game
from test_h2 import person


class TheStartCity(unittest.TestCase):
    def test_every_normal_run_starts_in_port_halloran(self):
        for seed in range(60):
            st = game.new(person(seed))
            self.assertEqual(st['City']['Name'], 'Port Halloran', seed)
            self.assertEqual(st['FirstCity'], 'Port Halloran', seed)
            self.assertIn('You step off the night train into Port Halloran.', st['Out'])

    def test_random_city_is_opt_in(self):
        names = set()
        for seed in range(60):
            c = person(seed)
            c['RandomCity'] = True
            st = game.new(c)
            self.assertEqual(st['City']['Name'], city.generate(c['Seed'])['Name'])
            names.add(st['City']['Name'])
        self.assertGreater(len(names), 3)
        game.RANDOM_CITY = True
        try:
            self.assertEqual(game.new(person(5))['City']['Name'], city.generate(person(5)['Seed'])['Name'])
        finally:
            game.RANDOM_CITY = False

    def test_no_city_across_the_line_is_port_halloran(self):
        for seed in range(40):
            st = game.new(person(seed))
            for k in range(3):
                st['At'], st['Watch'], st['PaidHere'], st['Creds'] = city.gate_id(st['City']), 0, 1, 2000
                game.command(st, 'gate' if k == 0 else 'gate:new')
                self.assertNotEqual(st['City']['Name'], 'Port Halloran', (seed, k))


class TheCarrierParts(unittest.TestCase):
    def test_net_carrier_part_stays_in_the_clamp(self):
        st = {'City': {'Carriers': {'A': ['p'], 'B': ['p'], 'C': ['p']}}, 'CarrierStanding': {}}
        for a in range(-5, 6):
            for b in range(-5, 6):
                st['CarrierStanding'] = {'A': a, 'B': b, 'C': 5}
                net = sum(m for m, _ in echoes.carrier_parts_for(st, 'p', 'talk'))
                self.assertTrue(-2 <= net <= 2, (a, b, net))


class TheVersion(unittest.TestCase):
    def test_version_is_019(self):
        self.assertIn(altered.VERSION, ('0.1.9', '0.1.10', '0.1.11', '0.1.12', '0.1.13'))


if __name__ == '__main__':
    unittest.main()

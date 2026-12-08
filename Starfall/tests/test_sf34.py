"""SF-34 (Doc; owner 13:40): a NEW TAIL from a seed. The static set stays put; the rest is placed by the seed."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import game, sector  # noqa: E402


def ids(tail):
    return {s['Id']: s for s in tail}


class ANewTail(unittest.TestCase):
    def test_same_seed_same_tail_other_seed_other_tail(self):
        a, b, c = sector.random_tail(41), sector.random_tail(41), sector.random_tail(42)
        self.assertEqual([s['Hex'] for s in a], [s['Hex'] for s in b])
        self.assertNotEqual([s['Hex'] for s in a], [s['Hex'] for s in c])

    def test_many_seeds_are_whole_and_playable(self):
        chart = ids(sector.chart_data()['Systems'])
        for seed in range(1, 41):
            t = ids(sector.random_tail(seed))
            self.assertEqual(len(t), 40)
            self.assertEqual(len({tuple(s['Hex']) for s in t.values()}), 40, seed)
            for sid in sector.STATIC:
                self.assertEqual(t[sid]['Hex'], chart[sid]['Hex'], (seed, sid))
            self.assertTrue(sector._connected(list(t.values())), seed)
            for e in sector.EDGE:
                self.assertFalse(t[e]['Reaches']['1'], (seed, e))
                self.assertTrue(t[e]['Reaches']['2'], (seed, e))
            self.assertTrue(sector._keep(list(t.values())), seed)
            for a, b in (('S03', 'S04'), ('S01', 'S03'), ('S01', 'S04'), ('S01', 'S37')):           # the tutorial's three ports
                self.assertIn(t[b]['Name'], t[a]['Reaches']['1'], (seed, a, b))

    def test_a_game_launched_on_a_seed_keeps_it_and_saves(self):
        st = game.new_game(7)
        for cmd in ('ready:0', 'ship:Marigold'):
            game.command(st, cmd)
        tail = [o['Cmd'] for o in game.view(st)['Options'] if o['Cmd'].startswith('tail:') and o['Cmd'] != 'tail:charted'][0]
        game.command(st, tail)
        self.assertEqual(st['Sector']['Tail'], int(tail.split(':')[1]))
        self.assertEqual(st['Ship']['Name'], 'Marigold')
        self.assertEqual(sector.here(st)['Name'], 'Anchorhold')
        chart = ids(sector.chart_data()['Systems'])
        moved = [s for s in st['Sector']['Systems'] if s['Id'] not in sector.STATIC and
                 (s['X'], s['Y']) != (chart[s['Id']]['Hex'][0] + (0.5 if chart[s['Id']]['Hex'][1] % 2 else 0.0), chart[s['Id']]['Hex'][1])]
        self.assertGreater(len(moved), 10)


if __name__ == '__main__':
    unittest.main()

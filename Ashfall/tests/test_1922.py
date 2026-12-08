"""1.9.22: icons, the tile world (owner 2026-12-01 22:55: sheets, backpack, stores, world map, Phantasy Star as the guide)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from ashfall import chargen, game, mapview, pixel, rng, rules  # noqa: E402


class Icons(unittest.TestCase):
    def test_every_item_has_an_icon(self):
        for it in rules.content()['Items']:
            self.assertIn(pixel.icon_kind(it['Id'], it), pixel.ICONS, it['Id'])

    def test_grids_are_square(self):
        for k, rows in pixel.ICONS.items():
            self.assertEqual(len(rows), 8, k)
            self.assertTrue(all(len(r) == 8 for r in rows), k)
        self.assertEqual(pixel.icon_kind('Pipe rifle', rules.item('Pipe rifle')), 'gun')
        self.assertEqual(pixel.icon_kind('Water', rules.item('Water')), 'water')


class World(unittest.TestCase):
    def setUp(self):
        rng.init(4)
        ch = chargen.quick('pure', 'warden', 'caravan', 'Tess')
        self.st, _ = game.new_game(ch, seed=4, tutor=False, start='hollow:board')

    def test_grid_shape_and_fog(self):
        g = mapview.terrain_grid(self.st)
        self.assertEqual((len(g), len(g[0])), (mapview.ROWS, mapview.COLS))
        kinds = [k for row in g for k, h in row]
        self.assertIn('fog', kinds)                            # most of the world is still dark
        self.assertTrue(set(kinds) <= set(mapview.TERRAIN))
        self.assertTrue(all((k == 'fog') == (h is None) for row in g for k, h in row))

    def test_unknown_land_stays_dark(self):
        g = mapview.terrain_grid(self.st)
        mp = mapview.load()
        kn = mapview.known(self.st, mp)
        for p in mp['Places']:
            if p['Id'] not in kn and all(((p['X'] - q['X']) / 120.0) ** 2 + ((p['Y'] - q['Y']) / 85.0) ** 2 >= 1 for q in mp['Places'] if q['Id'] in kn):
                self.assertEqual(g[int(p['Y'] // mapview.TILE)][int(p['X'] // mapview.TILE)][0], 'fog', p['Id'])

    def test_line(self):
        self.assertEqual(mapview._line((0, 0), (3, 0)), [(0, 0), (1, 0), (2, 0), (3, 0)])
        self.assertEqual(mapview._line((0, 0), (2, 2))[-1], (2, 2))


if __name__ == '__main__':
    unittest.main()

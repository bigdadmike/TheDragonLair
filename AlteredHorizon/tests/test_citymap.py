"""citymap: the same seed gives the same picture; no two districts overlap; every district and route is drawn."""
import unittest
from altered import city, citymap


class CityMap(unittest.TestCase):
    def test_same_seed_same_picture(self):
        c = city.generate(7)
        self.assertEqual(citymap.ops(c), citymap.ops(city.generate(7)))
        self.assertNotEqual(citymap.ops(c), citymap.ops(city.generate(8)))

    def test_no_two_districts_overlap(self):
        for seed in range(1, 101):
            v = list(citymap.layout(city.generate(seed)).values())
            for i, a in enumerate(v):
                for b in v[i + 1:]:
                    self.assertFalse(abs(a[0] - b[0]) < 104 and abs(a[1] - b[1]) < 84, seed)

    def test_every_name_and_kind_is_drawn(self):
        c = city.generate(3)
        words = [r[3] for r in citymap.ops(c) if r[0] == 'text']
        for d in c['Districts']:
            self.assertIn(d['Name'], words)
            self.assertIn(d['Power'], words)
        for kind in city.SECOND:
            self.assertTrue(citymap.tile_ops(kind, 100, 100, 26, '#6fd3ff'))

    def test_every_power_has_a_colour(self):
        self.assertEqual(set(citymap.POWER_COLOUR), set(city.POWERS))


if __name__ == '__main__':
    unittest.main()

"""rng.py - ported by meaning from the reference's Test-SH.Rng.ps1 (24 checks) plus the side stream and the day seed."""
import unittest

from helpers import ROOT  # noqa: F401  (puts the package on the path)
from splithorizon import rng


class RngTests(unittest.TestCase):
    def draws(self, seed, count, low=1, high=1000):
        rng.init(seed)
        return [rng.randint(low, high) for _ in range(count)]

    def test_same_seed_same_numbers(self):
        self.assertEqual(self.draws(42, 20), self.draws(42, 20))

    def test_different_seed_different_numbers(self):
        self.assertNotEqual(self.draws(42, 20), self.draws(43, 20))

    def test_range_is_respected_and_both_ends_appear(self):
        rolls = self.draws(7, 2000, 1, 6)
        self.assertTrue(all(1 <= r <= 6 for r in rolls))
        self.assertIn(1, rolls)
        self.assertIn(6, rolls)

    def test_range_across_zero(self):
        self.assertTrue(all(-3 <= r <= 3 for r in self.draws(7, 500, -3, 3)))

    def test_minimum_equal_to_maximum(self):
        rng.init(1)
        self.assertEqual(rng.randint(5, 5), 5)

    def test_maximum_below_minimum_raises(self):
        rng.init(1)
        with self.assertRaises(rng.RngError):
            rng.randint(5, 4)

    def test_not_initialized_raises(self):
        rng._main = None
        with self.assertRaises(rng.RngError):
            rng.randint(1, 2)

    def test_chance_edges_use_no_draw(self):
        rng.init(3)
        before = rng.state()['Draws']
        self.assertFalse(any(rng.chance(0) for _ in range(50)))
        self.assertTrue(all(rng.chance(100) for _ in range(50)))
        self.assertFalse(rng.chance(-5))
        self.assertEqual(rng.state()['Draws'], before)

    def test_chance_25_lands_near_a_quarter(self):
        rng.init(11)
        hits = sum(1 for _ in range(2000) if rng.chance(25))
        self.assertTrue(400 <= hits <= 600, hits)

    def test_choice(self):
        rng.init(5)
        self.assertTrue(all(rng.choice(['only']) == 'only' for _ in range(50)))
        self.assertTrue(all(rng.choice(['a', 'b', 'c']) in ('a', 'b', 'c') for _ in range(300)))
        with self.assertRaises(rng.RngError):
            rng.choice([])

    def test_weighted(self):
        rng.init(9)
        items = [{'N': 'A', 'W': 0}, {'N': 'B', 'W': 1}, {'N': 'C', 'W': 3}]
        picks = [rng.weighted(items, 'W')['N'] for _ in range(2000)]
        self.assertNotIn('A', picks)
        self.assertTrue(set(picks) <= {'B', 'C'})
        self.assertGreater(picks.count('C'), picks.count('B') * 2)
        with self.assertRaises(rng.RngError):
            rng.weighted([{'W': 0}, {'W': -1}], 'W')

    def test_shuffled(self):
        rng.init(13)
        source = list(range(8))
        results = [rng.shuffled(source) for _ in range(5)]
        self.assertTrue(all(len(r) == 8 and sorted(r) == source for r in results))
        self.assertEqual(source, list(range(8)))
        self.assertTrue(any(r != source for r in results))
        self.assertEqual(rng.shuffled([]), [])
        self.assertEqual(rng.shuffled(['x']), ['x'])

    def test_one_call_is_one_draw(self):
        rng.init(21)
        rng.randint(1, 6); rng.chance(50); rng.choice([1, 2, 3]); rng.weighted([{'W': 2}, {'W': 1}], 'W')
        self.assertEqual(rng.state(), {'Seed': 21, 'Draws': 4})
        rng.shuffled(range(8))
        self.assertEqual(rng.state()['Draws'], 11)
        self.assertEqual(rng.seed(), 21)

    def test_restore_continues_the_sequence(self):
        rng.init(99)
        for _ in range(37):
            rng.randint(1, 100)
        saved = rng.state()
        expected = [rng.randint(1, 100000) for _ in range(20)]
        rng.init(saved['Seed'], saved['Draws'])
        self.assertEqual([rng.randint(1, 100000) for _ in range(20)], expected)
        with self.assertRaises(rng.RngError):
            rng.init(1, -1)

    def test_side_stream_never_moves_the_main_one(self):
        rng.init(77)
        rng.randint(1, 10)
        expected = self.draws(77, 6)[1:]
        rng.init(77)
        rng.randint(1, 10)
        rng.push(555)
        self.assertTrue(rng.is_pushed())
        self.assertEqual(rng.state(), {'Seed': 555, 'Draws': 0})
        side = [rng.randint(1, 1000) for _ in range(9)]
        self.assertEqual(rng.pop(), 9)
        self.assertFalse(rng.is_pushed())
        self.assertEqual(rng.state(), {'Seed': 77, 'Draws': 1})
        self.assertEqual([rng.randint(1, 1000) for _ in range(5)], expected)
        rng.push(555)
        self.assertEqual([rng.randint(1, 1000) for _ in range(9)], side)
        with self.assertRaises(rng.RngError):
            rng.push(1)
        rng.pop()
        with self.assertRaises(rng.RngError):
            rng.pop()

    def test_day_seed(self):
        self.assertEqual(rng.day_seed(5, 40), rng.day_seed(5, 40))
        seeds = {rng.day_seed(5, day) for day in range(1, 400)}
        self.assertEqual(len(seeds), 399)
        self.assertNotEqual(rng.day_seed(5, 40), rng.day_seed(6, 40))
        self.assertTrue(all(0 <= rng.day_seed(s, d) < 2147483647 for s in (0, 1, 2147483646, -9) for d in (0, 1, 99999)))


class PinnedTests(unittest.TestCase):
    def test_the_numbers_of_two_seeds_are_the_same_on_every_python(self):
        """Seeds are shared between players. These ten were read on Python 3.13 and must be the same everywhere."""
        rng.init(1)
        self.assertEqual([rng.randint(1, 1000) for _ in range(5)], [135, 570, 848, 803, 764])
        rng.init(424)
        self.assertEqual([rng.randint(1, 1000) for _ in range(5)], [562, 465, 802, 685, 718])


if __name__ == '__main__':
    unittest.main()

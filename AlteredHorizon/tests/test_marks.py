"""Dexter's marks: every mark the game can give draws, the flames follow the heat words, the tiles grow with danger."""
import os
import sys
import unittest

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'view'))
import pygame  # noqa: E402

from altered import game  # noqa: E402
import marks  # noqa: E402
import tiles  # noqa: E402


class Marks(unittest.TestCase):
    def setUp(self):
        pygame.init()
        self.s = pygame.Surface((400, 100))
        self.f = pygame.font.Font(None, 16)

    def test_every_mark_draws_and_differs_from_an_empty_beat(self):
        def shot(mark, now=False):
            self.s.fill((0, 0, 0))
            marks.beat(self.s, 4, 4, 104, 'the take', mark, now, self.f, 0.3)
            return pygame.image.tostring(self.s, 'RGB')
        seen = {shot('')}
        for m in ('clean', 'loud', 'hurt', 'short', 'forgiven', 'a new mark'):
            b = shot(m)
            self.assertNotIn(b, seen, m)
            seen.add(b)
        self.assertNotIn(shot('', True), seen)

    def test_flames_step_at_the_heat_words(self):
        self.assertEqual([marks.lit(n) for n in (0, 1, 3, 5, 8, 10, 14)], [0, 1, 2, 3, 4, 5, 5])
        words = [game.heat_word(n) for n in range(0, 11)]
        for a in range(10):                                       # a new word never comes with fewer flames
            if words[a] != words[a + 1]:
                self.assertGreater(marks.lit(a + 1), marks.lit(a))

    def test_tiles_grow_with_danger_and_fog_draws(self):
        self.assertLess(tiles.size(1), tiles.size(5))
        marks.fog(self.s, 50, 50, 20, 1.0)
        marks.heat(self.s, 10, 10, 6, 0.5)
        tiles.district(self.s, 'Glass Grid', 200, 80, (112, 120, 160), 5, 3, 0.0, False)


if __name__ == '__main__':
    unittest.main()

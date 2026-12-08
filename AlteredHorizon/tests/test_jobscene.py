"""Dexter's job scene: it draws from plain data for every beat and mark, the same job is the same street, she moves on."""
import os
import sys
import unittest

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'view'))
import pygame  # noqa: E402

import jobscene  # noqa: E402
from altered import looks  # noqa: E402


class Scene(unittest.TestCase):
    def setUp(self):
        pygame.init()
        self.s = pygame.Surface((700, 480))
        self.r = pygame.Rect(16, 56, 660, 420)
        self.look = looks.default_look({'Edge': 'runner'})

    def shot(self, beat, marks, seed='a job', t=0.4):
        self.s.fill((0, 0, 0))
        jobscene.draw(self.s, self.r, self.look, beat, marks, (200, 90, 90), seed, t)
        return pygame.image.tostring(self.s, 'RGB')

    def test_every_beat_and_mark_draws_and_differs(self):
        seen = set()
        for beat, marks in ((0, []), (1, ['clean']), (1, ['loud']), (1, ['hurt']), (2, ['clean', 'short']), (2, ['forgiven', 'clean']),
                            (3, ['clean', 'clean', 'clean']), (3, ['loud', 'hurt', 'a new mark'])):
            seen.add(self.shot(beat, marks))
        self.assertEqual(len(seen), 8)

    def test_the_same_job_is_the_same_street_and_nothing_leaves_the_rect(self):
        self.assertEqual(self.shot(0, []), self.shot(0, []))
        self.assertNotEqual(self.shot(0, [], seed='one'), self.shot(0, [], seed='two'))
        self.shot(1, ['loud'])
        for x, y in ((2, 2), (690, 470), (8, 200), (680, 200), (300, 50), (300, 478)):
            self.assertEqual(tuple(self.s.get_at((x, y)))[:3], (0, 0, 0), (x, y))

    def test_she_moves_left_to_right(self):
        xs = [x for x, _ in jobscene.spots(self.r)]
        self.assertEqual(xs, sorted(xs))
        self.assertTrue(all(self.r.x + 32 <= x <= self.r.right - 20 for x in xs))


if __name__ == '__main__':
    unittest.main()

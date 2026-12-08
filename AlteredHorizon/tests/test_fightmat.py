"""Dexter's fight mat (H3): it draws from plain data, nobody stands on anybody, the cards come back for clicks."""
import os
import sys
import unittest

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'view'))
import pygame  # noqa: E402

import fightmat  # noqa: E402
from altered import looks  # noqa: E402

WAYS = ('force', 'shoot or dodge', 'jam', 'stare down', 'out-think', 'talk down')


class Mat(unittest.TestCase):
    def setUp(self):
        pygame.init()
        self.s = pygame.Surface((700, 480))
        self.f = pygame.font.Font(None, 16)
        self.r = pygame.Rect(16, 56, 660, 420)

    def person(self, i, way='', res='', hurt=0):
        return {'Look': looks.default_look({'Edge': ('runner', 'fixer')[i % 2]}), 'Name': 'P%d' % i, 'Hurt': hurt, 'HurtMax': 3, 'Way': way, 'Result': res}

    def test_spots_do_not_overlap_and_stay_on_the_mat(self):
        for n in range(1, 7):
            for foes in (False, True):
                p = fightmat.spots(self.r, n, foes)
                for i in range(n):
                    self.assertTrue(self.r.x + 24 < p[i][0] < self.r.right - 24 and self.r.y + 72 < p[i][1] < self.r.bottom - 44, (n, foes, p[i]))
                    for k in range(i):
                        self.assertTrue(abs(p[i][0] - p[k][0]) >= 40 or abs(p[i][1] - p[k][1]) >= 40, (n, foes, i, k))
        mine, theirs = fightmat.spots(self.r, 6), fightmat.spots(self.r, 6, True)
        self.assertLess(max(x for x, _ in mine) + 60, min(x for x, _ in theirs))

    def test_every_way_and_result_draws_and_three_cards_come_back(self):
        seen = set()
        for i, w in enumerate(WAYS + ('a new way',)):
            for res in ('', 'pass', 'miss'):
                self.s.fill((0, 0, 0))
                cards = fightmat.draw(self.s, self.r, [self.person(0, w, res), self.person(1, hurt=3)], 2, 4,
                                      [(x, x) for x in WAYS[:3]], self.f, 0.4, picked=WAYS[0])
                self.assertEqual(len(cards), 3)
                self.assertTrue(all(self.r.contains(c) for c in cards))
                seen.add(pygame.image.tostring(self.s, 'RGB'))
        self.assertEqual(len(seen), 21)

    def test_empty_and_big_fights_draw(self):
        fightmat.draw(self.s, self.r, [], 0, 0, [], self.f)
        fightmat.draw(self.s, self.r, [self.person(i) for i in range(6)], 6, 6, [(x, x) for x in WAYS[:3]], self.f, 1.0)


if __name__ == '__main__':
    unittest.main()

"""0.1.15: Up, Down and Enter worked on every page of making a person and did nothing in the city. Now they choose there too."""
import os
import sys
import unittest

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..'), os.path.join(HERE, '..', 'view')]
try:
    import pygame
except ImportError:
    pygame = None
import test_0111_leave_home as T  # noqa: E402
from altered import game  # noqa: E402


@unittest.skipIf(pygame is None, 'no pygame here')
class Arrows(unittest.TestCase):
    def setUp(self):
        import play
        pygame.init()
        self.v = play.View(pygame.Surface((play.W, play.H)))
        self.v.st = T.at(3, seed=5)

    def key(self, k):
        self.v.key(pygame.event.Event(pygame.KEYDOWN, key=k, unicode=''))

    def test_enter_does_nothing_until_the_arrows_choose(self):
        before = (self.v.st['Screen'], self.v.st['Night'])
        self.key(pygame.K_RETURN)
        self.assertEqual((self.v.st['Screen'], self.v.st['Night']), before)

    def test_down_and_enter_is_the_first_option_and_up_the_last(self):
        self.key(pygame.K_DOWN)
        self.assertEqual(self.v.at, 0)
        self.key(pygame.K_UP)
        opts = game.options(self.v.st)
        self.assertEqual(self.v.at, max(i for i, (_, c) in enumerate(opts) if c != 'no'))
        self.key(pygame.K_DOWN)
        self.key(pygame.K_RETURN)
        self.assertEqual(self.v.st['Screen'], 'job')          # it opens on the board: the first option is the first job
        self.assertIsNone(self.v.at)

    def test_what_cannot_be_picked_is_stepped_over_and_the_choice_is_in_view(self):
        for cmd in ('board', 'back', 'move', 'back', 'room'):
            game.command(self.v.st, cmd)
            opts = game.options(self.v.st)
            for _ in range(2 * len(opts)):
                self.key(pygame.K_DOWN)
                self.assertNotEqual(opts[self.v.at][1], 'no')
                self.assertIn(self.v.at, self.v.fit_options(opts)['shown'])
            self.v.paint()
            self.v.at = None

    def test_the_journal_keeps_its_arrows(self):
        self.key(pygame.K_j)
        self.key(pygame.K_UP)
        self.assertIsNone(self.v.at)

    def test_what_was_just_said_is_large_when_it_fits(self):
        import play
        self.v.said = ['A word. ' * 40] * 3
        f, step, lines = self.v.said_page()
        self.assertIs(f, self.v.font)
        self.v.said = ['A word. ' * 40] * 14
        f, step, lines = self.v.said_page()
        self.assertIs(f, self.v.small)
        self.assertLess(126 + step * len(lines), play.H - 95)


if __name__ == '__main__':
    unittest.main()

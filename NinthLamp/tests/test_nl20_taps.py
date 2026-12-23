"""NL-20 (Doc 12-08): the start screens answer a click or a tap; a tablet has no Enter key."""
import os
import sys
import unittest

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'view'))
import pygame  # noqa: E402
import play  # noqa: E402


def tap(v, what):
    v.draw_setup()
    rect = next(r for r, a in v.setup_rects if a[0] == what[0] and (len(what) < 2 or a[1] == what[1]))
    play.handle_click(v, rect.center)


class Taps(unittest.TestCase):
    def test_welcome_style_dice_seats_by_taps(self):
        pygame.init()
        v = play.View(pygame.display.set_mode((play.W, play.H)), play.world.World())
        v.setup = play.looks.new_setup()
        self.assertEqual(v.setup['Step'], 'welcome')
        tap(v, ('key', pygame.K_RETURN))
        self.assertEqual(v.setup['Step'], 'style')
        tap(v, ('pick', 1))
        self.assertEqual(v.setup['Step'], 'dice')
        tap(v, ('pick', 0))
        self.assertEqual(v.setup['Step'], 'seats')
        tap(v, ('seat', 2))
        self.assertEqual(v.setup['Seat'], 2)
        for _ in range(4):                       # the Next row, four heroes: the road starts
            if v.setup is None:
                break
            rows = len(play.looks.seat_rows(v.setup['Seats'][v.setup['Seat']]))
            tap(v, ('row', rows))
        self.assertIsNone(v.setup, 'set out on the road by taps alone')


if __name__ == '__main__':
    unittest.main()

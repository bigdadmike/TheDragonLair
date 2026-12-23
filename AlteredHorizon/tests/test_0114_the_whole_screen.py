"""0.1.14: the game fills the screen with its writing set at the real size, the journal reads back to the first night, and the number pad counts."""
import os
import sys
import tempfile
import unittest

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..', 'view'), os.path.join(HERE, '..')]

try:
    import pygame
except ImportError:
    pygame = None

if pygame:
    import bigscreen
    import play


def life(view):
    def key(k, u=''):
        view.key(pygame.event.Event(pygame.KEYDOWN, key=k, unicode=u))
    for _ in range(3):
        key(pygame.K_RETURN)
    key(pygame.K_v, 'V')
    for _ in range(4):
        key(pygame.K_RETURN)
    view.begin()
    return key


@unittest.skipUnless(pygame, 'pygame is not here')
class TheWholeScreen(unittest.TestCase):
    def setUp(self):
        pygame.init()
        pygame.display.set_mode((1040, 760))
        bigscreen.put_in()

    def test_a_sky_drawn_row_by_row_has_no_gaps(self):
        for k in (0.8, 1.0, 1.25, 1.4211, 1.9):
            c = bigscreen.Canvas((60, 50), k)
            c.fill((255, 0, 0))
            for y in range(50):
                pygame.draw.line(c, (0, 0, 255), (0, y), (60, y))
            seen = {tuple(c.s.get_at((5, y)))[:3] for y in range(c.s.get_height())}
            self.assertEqual(seen, {(0, 0, 255)}, k)

    def test_a_plain_surface_is_drawn_on_as_before(self):
        s = pygame.Surface((40, 40))
        pygame.draw.rect(s, (9, 200, 9), (10, 10, 5, 5))
        self.assertEqual(tuple(s.get_at((14, 14)))[:3], (9, 200, 9))
        self.assertEqual(tuple(s.get_at((15, 15)))[:3], (0, 0, 0))

    def test_the_writing_is_set_at_the_real_size(self):
        c = bigscreen.Canvas((1040, 760), 2.0)
        w = c.face(24).render('Port Halloran', True, (255, 255, 255))
        plain = pygame.font.Font(None, 24).size('Port Halloran')
        self.assertGreater(w.picture.get_height(), 1.7 * plain[1])
        self.assertLess(abs(w.get_width() - plain[0]), 0.1 * plain[0])

    def test_every_size_shows_the_whole_page_and_clicks_land(self):
        for size in ((1920, 1080), (1366, 768), (1536, 864), (2560, 1440), (800, 600)):
            real = pygame.display.set_mode(size)
            w = bigscreen.Window.__new__(bigscreen.Window)
            w.page, w.keep, w.back, w.real = (1040, 760), '', (0, 0, 0), real
            canvas = w.fit()
            self.assertLessEqual(canvas.s.get_width(), size[0] + 1)
            self.assertLessEqual(canvas.s.get_height(), size[1] + 1)
            for spot in ((0, 0), (520, 380), (1039, 759)):
                on = (w.at[0] + (spot[0] + 0.5) * canvas.k, w.at[1] + (spot[1] + 0.5) * canvas.k)
                self.assertEqual(w.spot(on), spot, size)

    def test_f11_is_kept(self):
        with tempfile.TemporaryDirectory() as folder:
            keep = os.path.join(folder, 'saves', 'window.txt')
            w = bigscreen.Window((1040, 760), keep)
            self.assertTrue(w.full, 'the whole screen, to begin with')
            w.change()
            self.assertFalse(bigscreen.Window((1040, 760), keep).full)
            w.change()
            self.assertTrue(bigscreen.Window((1040, 760), keep).full)

    def test_every_page_of_a_life_draws_on_it(self):
        v = play.View(bigscreen.Canvas((1040, 760), 1.4211), 7)
        v.paint()
        key = life(v)
        for k in (pygame.K_1, pygame.K_1, pygame.K_1, pygame.K_1):
            v.paint()
            key(k, '1')
        for k in (pygame.K_j, pygame.K_l, pygame.K_h):
            key(k)
            v.paint()
            key(pygame.K_ESCAPE)


@unittest.skipUnless(pygame, 'pygame is not here')
class TheJournalAndThePad(unittest.TestCase):
    def setUp(self):
        pygame.init()
        self.v = play.View(pygame.display.set_mode((1040, 760)), 7)
        self.key = life(self.v)

    def test_the_journal_reads_back_to_the_first_night(self):
        v = self.v
        v.st['Journal'] = ['%d. Night %d, dusk. A line.' % (n, n) for n in range(1, 101)]
        said = []
        real, v.small = v.small, None

        class Ear(object):
            def __getattr__(self, name):
                return getattr(real, name)

            def render(self, text, *a):
                said.append(text)
                return real.render(text, *a)
        v.small = Ear()

        def shown():
            del said[:]
            v.paint()
            return [t for t in said if 'A line.' in t]
        self.key(pygame.K_j)
        self.assertTrue(shown()[-1].startswith('100.'))
        self.key(pygame.K_UP)
        self.assertTrue(shown()[-1].startswith('99.'))
        self.key(pygame.K_HOME)
        self.assertTrue(shown()[0].startswith('1. '))
        self.assertEqual(len(shown()), v.JOURNAL_ROWS)
        self.key(pygame.K_PAGEDOWN)
        self.assertFalse(shown()[0].startswith('1. '))
        v.scroll(-1)
        self.key(pygame.K_END)
        self.assertTrue(shown()[-1].startswith('100.'))

    def test_the_number_pad_is_the_same_keys(self):
        self.key(pygame.K_KP1, '1')
        self.assertEqual(self.v.st['Screen'], 'board')


if __name__ == '__main__':
    unittest.main()

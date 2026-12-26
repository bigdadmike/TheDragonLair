"""0.4.16 (Duet, by hand): the full-size card says all that it has to say. What a miss costs was the line that did not fit; and the small menu listens to the arrows."""
import os
import random
import sys
import unittest

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..'), os.path.join(HERE, '..', 'view'), HERE]
try:
    import pygame
    import play
except ImportError:
    pygame = None
from clearance import sheet  # noqa: E402
from clearance.world import World  # noqa: E402
from test_0412_in_a_fight_too import team  # noqa: E402


@unittest.skipIf(pygame is None, 'no pygame')
class WholeCards(unittest.TestCase):
    def setUp(self):
        pygame.init()
        self.s = pygame.display.set_mode((1920, 1080))

    def look(self, v):
        """Every card on the desk, drawn; the words that did not all stand on it."""
        cut, orig = {}, play.View.best_fit

        def fit(text, fonts, width, height, most):
            f, rows = orig(v, text, fonts, width, height, most)
            cut[text] = len(rows) < len(v.wrap(text, f, width))
            return f, rows
        v.best_fit = fit
        cards = v.cards()
        for v.sel_idx in range(len(cards)):
            v._draw_full_card_reader(cards)
        v.sel_idx = 0
        del v.best_fit
        return [t for t, c in cut.items() if c]

    def test_the_classes(self):
        w = World(5)
        v = play.View(self.s, w)
        for c in ('begin',):
            w.act([k for _, k in w.options()][0])
        for _ in range(6):
            if w.screen == 'class':
                break
            w.act([k for _, k in w.options()][0]) if w.screen != 'name' else w.act('name Ann Bell')
        self.assertEqual(w.screen, 'class')
        for v.size in (0, 1, 2):
            self.assertEqual(self.look(v), [])

    def test_the_cards_of_a_campaign(self):
        names = [c['Name'] for c in sheet.book()['Classes']]
        for s in range(6):
            r = random.Random(s)
            w = team(names[s % len(names)], 0, seed=s + 50)
            v = play.View(self.s, w)
            v.size = s % 3
            for _ in range(160):
                o = [k for _, k in w.options()]
                if not o or w.screen == 'welcome':
                    break
                self.assertEqual(self.look(v), [])
                k = r.choice(o)
                w.act(o[0] if 'end' in k or k in ('home', 'quit') else k)

    def test_the_menu_listens_to_the_arrows(self):
        w = team('Hygienist', 0, seed=4)
        v = play.View(self.s, w)
        v.shelf = v.shelf or object()
        v.menu, v.menu_at, hit = True, 0, []
        v.menu_items = lambda: [('Carry on', 'Esc', lambda: hit.append(0)), ('Save here', 'F5', lambda: hit.append(1)), ('Leave', '3', lambda: hit.append(2))]
        for k in (pygame.K_DOWN, pygame.K_DOWN, pygame.K_UP, pygame.K_RETURN, pygame.K_UP, pygame.K_UP, pygame.K_RETURN):
            v.menu_key(pygame.event.Event(pygame.KEYDOWN, key=k, unicode='', mod=0))
        self.assertEqual(hit, [1, 2])


if __name__ == '__main__':
    unittest.main()

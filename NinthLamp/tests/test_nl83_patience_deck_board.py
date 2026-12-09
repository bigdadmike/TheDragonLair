"""NL-83 (Dexter 12-09): chapter 6's deck fight (K16 s4) draws on the painted deck of the Patience: sea both sides, the stern lamp
an ORDINARY lamp painted on the board (the frame does not draw a great lamp over it), full 7 x 7, no inset."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'view'))
from ninthlamp import world, fight as fight_mod  # noqa: E402

try:
    os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
    import pygame  # noqa: E402
    import play  # noqa: E402
except ImportError:
    pygame = None

DECK = ["~#####~", "~#.L.#~", "~#...#~", "~#E.E#~", "~#...#~", "~#P.P#~", "~#####~"]   # the scribe's ch06 FIGHT patience-deck


@unittest.skipIf(pygame is None, 'needs pygame')
class DeckBoard(unittest.TestCase):
    def test_the_deck(self):
        pygame.init()
        scr = pygame.display.set_mode((play.W, play.H))
        w = world.World(chapter='ch05', seed=11)
        w.fight = fight_mod.Fight(w.party, DECK, bearer='', fourth=False, foes=['a drowned sailor', 'a second sailor'])
        w.scene = {'Stage': 'fight', 'Id': 'ch06:s07'}
        v = play.View(scr, w)
        seen = []
        real = v.board_picture
        v.board_picture = lambda name: seen.append(name) or real(name)
        v.draw_fight()
        self.assertEqual(seen, ['patience-deck-board.png'])
        self.assertEqual(real('patience-deck-board.png').get_size(), (532, 532))
        ox, oy, cs = v.fight_geom
        self.assertEqual(((play.W - cs * 7) // 2, 30), (ox, oy))


if __name__ == '__main__':
    unittest.main()

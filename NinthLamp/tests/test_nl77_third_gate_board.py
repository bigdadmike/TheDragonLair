"""NL-77 (Dexter 12-09): chapter 5's Third Gate fights on its painted gatehouse roof (K15 s4): third-gate-board.png while the lamp
is lit, third-gate-board-wrapped.png once the clerks have wrapped it. Full 7 x 7, no inset. Sevengates has its town picture."""
import json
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


class TownPicture(unittest.TestCase):
    def test_sevengates_has_its_picture(self):
        d = json.load(open(os.path.join(HERE, 'data', 'story', 'ch05-map.json'), encoding='utf-8'))
        m = d['Maps']['sevengates']
        self.assertEqual(m['Picture'], 'sevengates.png')
        path = os.path.join(HERE, 'data', 'story', 'sevengates.png')
        self.assertTrue(os.path.exists(path))
        if pygame:
            self.assertEqual(pygame.image.load(path).get_size(), (len(m['Rows'][0]) * 16, len(m['Rows']) * 16))


@unittest.skipIf(pygame is None, 'needs pygame')
class ThirdGateBoard(unittest.TestCase):
    def test_lit_then_wrapped(self):
        pygame.init()
        scr = pygame.display.set_mode((play.W, play.H))
        w = world.World(chapter='ch05', seed=11)
        rows = fight_mod.parse_rows(world._load('ch05-the-ninth-lamp.md'), 'third-gate')
        w.fight = fight_mod.DefendFight(w.party, rows, allies=False, bearer=w.party[-1]['Name'])
        w.scene = {'Stage': 'fight', 'Id': 'ch05:s10', 'Defend': True}
        v = play.View(scr, w)
        seen = []
        real = v.board_picture
        v.board_picture = lambda name: seen.append(name) or real(name)
        v.draw_fight()
        w.fight.wrapped, w.fight.lamp_lit = True, False
        v.draw_fight()
        self.assertEqual(seen, ['third-gate-board.png', 'third-gate-board-wrapped.png'])
        self.assertEqual(real('third-gate-board.png').get_size(), (532, 532))
        ox, oy, cs = v.fight_geom
        self.assertEqual(((play.W - cs * 7) // 2, 30), (ox, oy))


if __name__ == '__main__':
    unittest.main()

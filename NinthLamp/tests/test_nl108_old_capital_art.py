"""NL-108 (Dexter 12-14): chapters 9 and 10 have their art. The old capital walks on a painted map (drawn from its own Rows by
art\\remaster_maps.py), chapter 9's square and chapter 10's stair fight on painted boards, full 7 x 7, no inset; the square's
broken paving (~) is not water and does not glint."""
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

STORY = os.path.join(HERE, 'data', 'story')


class OldCapitalData(unittest.TestCase):
    def test_both_chapters_name_the_picture_and_it_is_there(self):
        for ch in ('ch09', 'ch10'):
            with open(os.path.join(STORY, ch + '-map.json'), encoding='utf-8') as fh:
                m = json.load(fh)['Maps']['oldcapital']
            self.assertEqual(m['Picture'], 'oldcapital.png')
            self.assertTrue(os.path.exists(os.path.join(STORY, m['Picture'])))
        for name in ('sixth-door-board.png', 'sixth-door-board-lights.json', 'oldest-lamp-square-board.png'):
            self.assertTrue(os.path.exists(os.path.join(STORY, name)), name)


@unittest.skipIf(pygame is None, 'needs pygame')
class OldCapitalArt(unittest.TestCase):
    def setUp(self):
        pygame.init()
        self.scr = pygame.display.set_mode((play.W, play.H))

    def test_the_map_is_16_px_a_step_of_its_rows(self):
        with open(os.path.join(STORY, 'ch09-map.json'), encoding='utf-8') as fh:
            rows = json.load(fh)['Maps']['oldcapital']['Rows']
        pic = pygame.image.load(os.path.join(STORY, 'oldcapital.png'))
        self.assertEqual(pic.get_size(), (len(rows[0]) * 16, len(rows) * 16))

    def _board(self, chapter, key, cls):
        w = world.World(chapter=chapter, seed=11)
        rows = fight_mod.parse_rows(world._load('%s-the-ninth-lamp.md' % chapter), key)
        w.fight = cls(w.party, rows, bearer='')
        w.scene = {'Stage': 'fight', 'Id': chapter + ':s05'}
        v = play.View(self.scr, w)
        seen, glints = [], []
        real = v.board_picture
        v.board_picture = lambda name: seen.append(name) or real(name)
        v.glints = lambda *a, **k: glints.append(a)
        v.draw_fight()
        ox, oy, cs = v.fight_geom
        self.assertEqual(((play.W - cs * 7) // 2, 30), (ox, oy))          # full board, no inset
        return seen, glints, real

    def test_the_stair(self):
        seen, glints, real = self._board('ch10', 'sixth-door', fight_mod.DoorFight)
        self.assertEqual(seen, ['sixth-door-board.png'])
        self.assertEqual(real('sixth-door-board.png').get_size(), (532, 532))

    def test_the_square_and_its_broken_paving_is_not_water(self):
        seen, glints, real = self._board('ch09', 'first-lamp-square', fight_mod.SquareFight)
        self.assertEqual(seen, ['oldest-lamp-square-board.png'])
        self.assertEqual(real('oldest-lamp-square-board.png').get_size(), (532, 532))
        self.assertEqual(glints, [])


if __name__ == '__main__':
    unittest.main()

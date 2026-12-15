"""NL-119 (Dexter 12-14): chapters 11, 12 and 13 have places of their own: the Patience and Wickmere at dusk (11), the Arrears (12),
inside the oldest lamp (13). Every scene that moves the party sets it down on ground it can stand on, every place has its picture
at 16 pixels a tile, and a light with no post lights its map without drawing a lamp."""
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from ninthlamp import world  # noqa: E402

STORY = os.path.join(HERE, 'data', 'story')
PLACES = {'ch11': ('patience', 'aldersford', 'wickmere'), 'ch12': ('arrears',), 'ch13': ('oldestlamp',)}


def png_size(path):
    with open(path, 'rb') as fh:
        h = fh.read(24)
    return int.from_bytes(h[16:20], 'big'), int.from_bytes(h[20:24], 'big')


class Places(unittest.TestCase):
    def test_each_place_has_its_picture_at_sixteen_a_tile(self):
        for ch, names in PLACES.items():
            m = json.load(open(os.path.join(STORY, ch + '-map.json'), encoding='utf-8'))
            for n in names:
                mm = m['Maps'][n]
                self.assertIn('Picture', mm, (ch, n))
                self.assertEqual(png_size(os.path.join(STORY, mm['Picture'])), (len(mm['Rows'][0]) * 16, len(mm['Rows']) * 16), (ch, n))
                self.assertFalse(set(''.join(mm['Rows'])) - set(m['Legend']), (ch, n))

    def test_every_scene_move_lands_on_ground_you_can_stand_on(self):
        for ch in PLACES:
            w = world.World(chapter=ch, seed=3)
            for sid, to in w.data['SceneMaps'].items():
                if sid.startswith('_'):
                    continue
                self.assertIn(sid, w.scenes, sid)
                w.scene_start(sid)
                self.assertEqual((w.map_id, w.x, w.y), (to['Map'], to['At'][0], to['At'][1]), sid)
                self.assertTrue(w.legend(w.ch(w.x, w.y)).get('Walk'), sid)

    def test_the_arrears_and_the_patience_are_lit_and_draw_no_lamp(self):
        for ch, n in (('ch11', 'patience'), ('ch12', 'arrears')):
            w = world.World(chapter=ch, seed=3)
            w.map_id = n
            mm = w.m()
            self.assertTrue(all(l.get('Sprite') is False for l in mm['Lamps']))
            W, H = len(mm['Rows'][0]), len(mm['Rows'])
            self.assertEqual(len(w.lit_set(n)), W * H)

    def test_the_chapters_start_where_they_are_told(self):
        self.assertEqual(world.World(chapter='ch11', seed=3).map_id, 'patience')
        self.assertEqual(world.World(chapter='ch13', seed=3).map_id, 'oldestlamp')



try:
    os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
    import pygame  # noqa: E402
    sys.path.insert(0, os.path.join(HERE, 'view'))
    sys.path.insert(0, os.path.join(HERE, 'tests'))
    import play  # noqa: E402
    import test_ch12  # noqa: E402
except ImportError:
    pygame = None


@unittest.skipIf(pygame is None, 'needs pygame')
class ArrearsBoard(unittest.TestCase):
    def test_the_arrears_fight_draws_on_its_own_board_with_its_shelves(self):
        pygame.init()
        scr = pygame.display.set_mode((play.W, play.H))
        w = test_ch12.Chapter12('test_the_arrears_as_ruled')._fight()
        v = play.View(scr, w)
        seen = []
        keep = v.board_picture
        v.board_picture = lambda name: (seen.append(name), keep(name))[1]
        v.draw_fight()
        self.assertEqual(seen, ['arrears-shelves-board.png'])
        self.assertEqual(png_size(os.path.join(STORY, 'arrears-shelves-board.png')), (532, 532))
        up, over = play.shelf_sprite(True, 0, 76), play.shelf_sprite(False, 0, 76)
        self.assertEqual(up.get_width(), 76); self.assertGreater(up.get_height(), 76); self.assertEqual(over.get_height(), 76)
        for k in list(w.fight.shelves)[:3]:
            w.fight.shelves[k] = False
        v.draw_fight()                                             # tipped shelves still draw, on the same board
        self.assertEqual(seen[-1], 'arrears-shelves-board.png')



class PeopleInThePlaces(unittest.TestCase):
    def test_the_people_stand_where_you_can_reach_them_and_have_a_figure(self):
        import importlib
        os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
        sys.path.insert(0, os.path.join(HERE, 'view'))
        play_ = importlib.import_module('play')
        seen = set()
        for ch, n in (('ch11', 'patience'), ('ch11', 'wickmere'), ('ch12', 'arrears'), ('ch13', 'oldestlamp')):
            m = json.load(open(os.path.join(STORY, ch + '-map.json'), encoding='utf-8'))
            for p in m['Maps'][n].get('People', []):
                x, y = p['At']
                self.assertTrue(m['Legend'][m['Maps'][n]['Rows'][y][x]].get('Walk'), (ch, n, p['Id']))
                f, pid = p['Talk'].split(':')
                self.assertIn(pid, json.load(open(os.path.join(STORY, f), encoding='utf-8'))['People'], (ch, pid))
                self.assertIn(pid, play_.NPC_LOOKS, pid)
                seen.add(pid)
        self.assertEqual(seen, {'captain', 'oswin', 'king', 'ysmay'})


if __name__ == '__main__':
    unittest.main()

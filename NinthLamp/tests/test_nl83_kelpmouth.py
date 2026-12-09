"""NL-83 (Dexter 12-09): chapter 6 is told in scenes, and Kelpmouth's scenes are told in Kelpmouth: when s03, s04 or s05 opens the
party is set down on the kelpmouth map (ch06-map.json SceneMaps), on walkable ground, with its picture. The chapter still plays to its end."""
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'tests'))
from ninthlamp import world, party  # noqa: E402
from test_ch04 import play  # noqa: E402


class Kelpmouth(unittest.TestCase):
    def test_the_map_and_its_picture(self):
        d = json.load(open(os.path.join(HERE, 'data', 'story', 'ch06-map.json'), encoding='utf-8'))
        m = d['Maps']['kelpmouth']
        self.assertEqual(m['Picture'], 'kelpmouth.png')
        self.assertTrue(os.path.exists(os.path.join(HERE, 'data', 'story', 'kelpmouth.png')))
        for sid, to in d['SceneMaps'].items():
            if sid.startswith('_'):
                continue
            x, y = to['At']
            self.assertTrue(d['Legend'][m['Rows'][y][x]].get('Walk'), (sid, to))

    def test_kelpmouth_scenes_are_told_there(self):
        w = world.World(chapter='ch06', seed=5, heroes=party.ready_party(4))
        self.assertEqual(w.map_id, 'tollbridge')
        w.flags.append('iverson-knocked')                     # interlude 4's fact, as test_ch06's fleet() sets one
        where = {}
        real = w.scene_start

        def spy(sid):
            out = real(sid)
            where.setdefault(sid, w.map_id)
            return out
        w.scene_start = spy
        play(w, plan='fight', steps=3000)
        self.assertTrue(w.over)
        self.assertNotIn('ch06:s01', where)                             # s01 opened in World() on the Start map, the toll bridge
        self.assertEqual(where.get('ch06:s03'), 'kelpmouth')


if __name__ == '__main__':
    unittest.main()

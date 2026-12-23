"""NL-66 (Dexter 12-09): chapter 3's King's Road east is walked: it opens on the road just east of Aldersford (scene 1, the mile-posts),
scene 2 on walking into Averin Cross, scene 9 halfway from the Eleventh to the Twelfth (only after the court, scene 7). The road is lit end
to end (CANON: the reaches meet). The picture is kingsroad.png, 16 px a step."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from ninthlamp import world  # noqa: E402
from tests.test_ch03 import road  # noqa: E402


class KingsRoad(unittest.TestCase):
    def test_it_opens_on_the_road(self):
        w = world.World(chapter='ch03', seed=4)
        self.assertEqual(w.map_id, 'overworld')
        self.assertEqual(w.scene['Id'], 'ch03:s01')

    def test_the_road_is_lit_end_to_end(self):
        w = world.World(chapter='ch03', seed=4)
        rows = w.data['Maps']['overworld']['Rows']
        lit = w.lit_set('overworld')
        road = [(x, y) for y, r in enumerate(rows) for x, c in enumerate(r) if c == '=']
        self.assertTrue(road)
        self.assertEqual([p for p in road if p not in lit], [])

    def test_scene_nine_waits_for_the_court(self):
        w = world.World(chapter='ch03', seed=4)
        w.scene = None
        for d in w.path_to(45, 6):
            w.step(d)
            if w.scene:
                break
        self.assertIn('ch03:s02', w.played, 'Averin Cross is on the way')
        self.assertNotIn('ch03:s09', w.played)

    def test_the_whole_chapter_walks_to_its_end(self):
        w, out, seen = road(6)
        self.assertTrue(w.over, seen[-3:])
        self.assertEqual(seen[:2], ['ch03:s01', 'ch03:s02'])
        self.assertIn('ch03:s12', seen)
        self.assertGreater(w.steps, 35)

    def test_the_picture_is_the_map_size(self):
        from PIL import Image
        m = world.World(chapter='ch03', seed=4).data['Maps']['overworld']
        im = Image.open(os.path.join(HERE, 'data', 'story', m['Picture']))
        self.assertEqual(im.size, (len(m['Rows'][0]) * 16, len(m['Rows']) * 16))


if __name__ == '__main__':
    unittest.main()

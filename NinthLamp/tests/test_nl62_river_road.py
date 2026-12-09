"""NL-62 (Dexter 12-09): chapter 2's river road is walked: out of Aldersford's south lane once the miller has spoken (scene 1), the
turning on the Ninth's last lit step (scene 2), the farm in the bend (scene 3), the bank by the plank walk (scene 6), and back into
Aldersford after the weir (scene 11). The picture is riverroad.png, 16 px a step."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'tests'))
from ninthlamp import world  # noqa: E402
import test_ch02  # noqa: E402


def after_s01(seed=4):
    w = world.World(chapter='ch02', seed=seed)
    out = []
    while w.scene:
        if w.scene['Stage'] == 'pick':
            out += w.pick(0)
        elif w.scene['Stage'] == 'after':
            out += w.go_on()
        else:
            break
    return w, out


class RiverRoad(unittest.TestCase):
    def test_scene_one_hands_on_to_the_road_not_straight_to_scene_two(self):
        w, out = after_s01()
        self.assertIsNone(w.scene)
        self.assertEqual(w.map_id, 'aldersford')
        self.assertNotIn('ch02:s02', w.played)

    def test_the_south_lane_waits_for_the_miller(self):
        w = world.World(chapter='ch02', seed=4)
        w.scene = None                                            # stood in the town before scene 1 has played
        w.played = []
        w.x, w.y = 21, 14
        self.assertEqual(w.step('S'), ["The river road waits for the miller's word. Talk first."])
        w.played = ['ch02:s01']
        w.step('S')
        self.assertEqual((w.map_id, w.x, w.y), ('overworld', 2, 4))

    def test_the_turning_is_the_last_lit_step(self):
        w, _ = after_s01()
        m = w.data['Maps']['overworld']
        t = next(t for t in m['Triggers'] if t['Scene'] == 'ch02:s02')
        (x0, y0), (x1, y1) = t['Area']
        lit = w.lit_set('overworld')
        self.assertIn((x1, y1), lit)
        self.assertNotIn((x1, y1 + 1), lit, 'one step past the turning is dark')

    def test_scene_eleven_waits_for_the_weir(self):
        w, _ = after_s01()
        out = []
        for d in w.path_to(21, 14):
            out += w.step(d)
        w.step('S')
        for d in w.path_to(2, 3):
            out += w.step(d)
        self.assertEqual(w.map_id, 'aldersford')
        self.assertNotIn('ch02:s11', w.played, 'walking home early is only walking home')

    def test_the_whole_road_plays_to_the_end(self):
        w = world.World(chapter='ch02', seed=6)
        out, seen = test_ch02.play(w)
        self.assertTrue(w.over)
        self.assertEqual([s[-3:] for s in seen], ['s%02d' % i for i in range(1, 13)])
        self.assertGreater(w.steps, 60)

    def test_the_picture_is_the_map_size(self):
        from PIL import Image
        w = world.World(chapter='ch02', seed=4)
        m = w.data['Maps']['overworld']
        im = Image.open(os.path.join(HERE, 'data', 'story', m['Picture']))
        self.assertEqual(im.size, (len(m['Rows'][0]) * 16, len(m['Rows']) * 16))


if __name__ == '__main__':
    unittest.main()

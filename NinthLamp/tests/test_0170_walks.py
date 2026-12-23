"""0.17.0, by hand: one click far down the road walked round three scenes and into the town."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ninthlamp import world
from ninthlamp.world import DIRS


def out_on_the_road(seed=4):
    w = world.World(seed=seed)
    w.scene = None
    w.played = type(w.played)(['ch01:s01', 'ch01:s02', 'ch01:s03'])
    w.items.append('hand-lamp')
    w.map_id, w.x, w.y = 'overworld', 8, 16
    return w


def walk(w, x, y):
    for d in w.path_to(x, y):
        w.step(d) if hasattr(w, 'step') else w.move(d)
        if w.scene or w.map_id != 'overworld':
            break


class Road(unittest.TestCase):
    def test_a_click_past_the_edge_of_the_light_meets_every_scene(self):
        for y in (16, 14, 20, 26):
            w = out_on_the_road()
            for sid in ('ch01:s04', 'ch01:s05', 'ch01:s06'):
                walk(w, 63, y)
                self.assertTrue(w.scene and w.scene['Id'] == sid, (y, sid, w.x, w.y))
                w.scene = None

    def test_a_scene_met_already_is_not_told_twice(self):
        w = out_on_the_road()
        w.played += ['ch01:s06']
        w.scene_start('ch01:s05')
        w.pick(2)
        w.go_on()
        self.assertIsNone(w.scene)

    def test_the_way_on_still_keeps_to_the_road(self):
        w = out_on_the_road()
        self.assertEqual(w.way_on()[:2], (38, 16))

    def test_the_ford_says_why(self):
        w = out_on_the_road()
        w.played += ['ch01:s04', 'ch01:s05', 'ch01:s06'] if isinstance(w.played, list) else []
        self.assertEqual(w.path_to(80, 16), [])
        self.assertIn('black water', w.gate_between(80, 16))
        self.assertIsNone(w.gate_between(20, 16))


class Known(unittest.TestCase):
    def test_whoever_an_earlier_chapter_named_is_no_stranger(self):
        self.assertFalse(world.World(chapter='ch01', seed=1).told_before('Bellamy'))
        self.assertTrue(world.World(chapter='ch02', seed=1).told_before('Bellamy'))
        self.assertFalse(world.World(chapter='ch05', seed=1).told_before('Ferrand'))


class LeftShut(unittest.TestCase):
    def test_the_dead_walk_though_the_sixth_door_stayed_shut(self):
        w = world.World(chapter='ch11', seed=1)
        w.count_set(12404, 9731, 47, 62)
        w.scene_start('ch11:s01')
        self.assertEqual(w.reckoning(), 62)
        self.assertNotIn('LAMPS STILL LIT', w.count_line())

    def test_a_night_that_nobody_slept(self):
        w = world.World(chapter='ch08', seed=1)
        w.flags.append('seal-left')
        w.scene_start('ch08:s11')
        self.assertFalse(any('Everyone sleeps' in x for x in w.pick(0)))


if __name__ == '__main__':
    unittest.main()

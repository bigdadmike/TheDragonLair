"""0.15.9 (hand-play): the gold arrow. Wherever the story waits for a walk, the map shows where, and it can be walked."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from ninthlamp import world


class TheWayOn(unittest.TestCase):
    def walk(self, ch, scenes):
        w = world.World(chapter=ch, seed=3)
        seen = []
        for _ in range(60):
            if w.scene:
                seen.append(w.scene['Id'])
                w.scene = None
                continue
            at = w.way_on()
            if not at:
                break
            self.assertTrue(w.way_words().startswith('The way '), w.way_words())
            if at[2] and (w.x, w.y) == at[:2]:
                w.step(at[2])
                continue
            for d in w.path_to(*at[:2]):
                w.step(d)
                if w.scene:
                    break
        self.assertEqual(seen, scenes)

    def test_the_arrow_leads_through_every_walked_scene(self):
        self.walk('ch01', ['ch01:s01', 'ch01:s04', 'ch01:s05', 'ch01:s06', 'ch01:s07'])
        self.walk('ch02', ['ch02:s01', 'ch02:s02', 'ch02:s03'])
        self.walk('ch03', ['ch03:s01', 'ch03:s02'])

    def test_aldersford_is_left_by_the_river_road(self):
        w = world.World(chapter='ch02', seed=3)
        self.assertIsNone(w.way_on())                 # a scene is open: nothing to walk to
        w.scene = None
        self.assertEqual(w.way_on(), (21, 14, 'S'))
        self.assertEqual(w.way_words(), 'The way out of here is southeast.')

    def test_a_click_on_the_arrow_keeps_to_the_road(self):
        w = world.World(chapter='ch02', seed=3)
        w.scene, w.map_id, (w.x, w.y) = None, 'overworld', (21, 13)
        w.played += ['ch02:s02', 'ch02:s03', 'ch02:s04', 'ch02:s05']
        x, y, ground = w.x, w.y, ''
        for d in w.way_steps():
            x, y = x + world.DIRS[d][0], y + world.DIRS[d][1]
            ground += w.ch(x, y)
        self.assertEqual((x, w.legend(w.ch(x, y))['Tile']), (43, 'dirt'))
        self.assertEqual(set(ground), {'-'})          # not through the woods, two steps shorter

    def test_no_arrow_where_nobody_walks(self):
        for ch in ('ch04', 'ch07', 'ch12', 'ch13', 'in01', 'in08'):
            w = world.World(chapter=ch, seed=3)
            w.scene = None
            self.assertIsNone(w.way_on(), ch)


if __name__ == '__main__':
    unittest.main()

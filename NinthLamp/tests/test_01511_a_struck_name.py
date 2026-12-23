"""0.15.11: a name that is struck is struck everywhere (NetRunner's review of 0.15.10), and comes back everywhere."""
import copy
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT]
from ninthlamp import party, world  # noqa: E402

GAP = world.GAP


class Struck(unittest.TestCase):
    def test_everywhere_and_back(self):
        for i in range(4):
            w = world.World()
            h = w.party[i]
            name = h['Threads']['person'].split(',', 1)[0].strip()
            h['Threads']['promise'] = 'To come home, and later to teach %s.' % name
            was = copy.deepcopy([x['Threads'] for x in w.party])
            h['YearsGiven'] = 1
            w.flags.append('rod-last=%s' % h['Name'])
            w.struck_name()
            for x in w.party:
                self.assertFalse([t for t in x['Threads'].values() if name in t], x['Name'])
            self.assertEqual(h['Threads']['promise'], 'To come home, and later to teach %s.' % GAP)
            self.assertTrue(h['Threads']['person'].startswith(GAP))
            self.assertEqual(w.struck_name(), [])
            w._effects(['UNSTRIKE'])
            self.assertEqual([x['Threads'] for x in w.party], was)


class Roads(unittest.TestCase):
    def test_a_clicked_walk_keeps_to_the_lane(self):
        """Beside the lane to the mill the four cut through the woods, over the tops of the trees."""
        w = world.World(chapter='ch02')
        w.scene, w.map_id, w.x, w.y, w.played = None, 'overworld', 13, 5, set(w.scenes)
        x, y = w.x, w.y
        steps = w.path_to(18, 13)
        self.assertTrue(steps)
        for d in steps:
            x, y = x + world.DIRS[d][0], y + world.DIRS[d][1]
            self.assertNotEqual(w.legend(w.ch(x, y))['Name'], 'woods', (x, y))
        self.assertEqual((x, y), (18, 13))


if __name__ == '__main__':
    unittest.main()

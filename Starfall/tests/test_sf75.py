"""SF-75 (NetRunner 12-09, Gandor 12:40): a NEWS line waits until the story scene ends."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from starfall import game  # noqa: E402


class NewsWaits(unittest.TestCase):
    def test_held_in_a_scene_and_said_after(self):
        st = {'Screen': 'scene', 'Out': ['NEWS: GLUT textiles at Kindling', '1 day spent.', 'At the start of day three hundred...']}
        game.hold_news(st)
        self.assertEqual(st['Out'], ['1 day spent.', 'At the start of day three hundred...'])
        self.assertEqual(st['NewsHeld'], ['NEWS: GLUT textiles at Kindling'])
        st['Out'] = ['more of the scene']
        game.hold_news(st)
        self.assertEqual(st['NewsHeld'], ['NEWS: GLUT textiles at Kindling'])
        st['Screen'], st['Out'] = 'port', ['KINDLING.']
        game.hold_news(st)
        self.assertEqual(st['Out'], ['KINDLING.', 'NEWS: GLUT textiles at Kindling'])
        self.assertNotIn('NewsHeld', st)

    def test_outside_a_scene_nothing_moves(self):
        st = {'Screen': 'port', 'Out': ['NEWS: RAID on Saltmere', 'SALTMERE.']}
        game.hold_news(st)
        self.assertEqual(st['Out'], ['NEWS: RAID on Saltmere', 'SALTMERE.'])


if __name__ == '__main__':
    unittest.main()

"""NL 0.4.1 + NetRunner: the mouse in the lamp house (Doc 16:56: "please try it by mouse").
A click on a door goes through it. A clicked walk keeps off ground that opens a scene nobody clicked."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ninthlamp import rules, world  # noqa: E402
from test_lamp_house import to_scene9  # noqa: E402


def walk(w, tx, ty):
    """The clicked walk, as view/play.py makes it: the whole path once, then a step at a time until something happens."""
    steps = w.path_to(tx, ty)
    for d in steps:
        at = (w.map_id, w.x, w.y)
        w.step(d)
        if w.scene or w.map_id != at[0] or (w.x, w.y) == at[1:]:
            break
    return steps


class Mouse(unittest.TestCase):
    def setUp(self):
        self.w = world.World(seed=3)
        to_scene9(self.w)

    def tearDown(self):
        rules.STYLE = 'thick'

    def test_one_click_on_the_house_door_goes_in_and_does_not_start_the_ring(self):
        w = self.w
        self.assertEqual((w.map_id, w.scene), ('aldersford', None))
        walk(w, *w.HOUSE_DOOR)
        self.assertEqual(w.map_id, 'lamphouse-watch')
        self.assertNotIn('ch01:s10', w.played)

    def test_a_click_on_the_green_still_starts_the_ring(self):
        w = self.w
        self.assertTrue(w.scene_ground(12, 6))
        walk(w, 12, 6)
        self.assertEqual(w.scene['Id'], 'ch01:s10')

    def test_ground_is_plain_once_its_scene_has_played(self):
        w = self.w
        w.played.add('ch01:s10') if isinstance(w.played, set) else w.played.append('ch01:s10')
        self.assertFalse(w.scene_ground(12, 6))

    def test_every_door_and_stair_by_one_click(self):
        w = self.w
        walk(w, *w.HOUSE_DOOR)
        for click, room in (((17, 9), 'lamphouse-loft'), ((3, 9), 'lamphouse-watch'), ((9, 0), 'lamphouse-wick'), ((9, 12), 'lamphouse-watch'),
                            ((9, 12), 'aldersford')):
            walk(w, *click)
            self.assertEqual((w.map_id, w.scene), (room, None), click)
        self.assertNotIn('ch01:s10', w.played)                  # out of the house door she stands off the green

    def test_a_walk_across_the_room_does_not_open_the_day_book(self):
        w = self.w
        walk(w, *w.HOUSE_DOOR)
        walk(w, 2, 5)                                           # the hearth, far side
        walk(w, 16, 3)                                          # the corner past the day-book (13, 4)
        self.assertEqual(((w.x, w.y), w.scene), ((16, 3), None))
        walk(w, 13, 4)                                          # a click on the book itself opens it
        self.assertEqual(w.scene['Id'], 'ch01:s09a')

    def test_a_shut_door_says_its_words(self):
        w = self.w
        walk(w, *w.HOUSE_DOOR)
        walk(w, 9, 0)
        walk(w, 4, 3)
        walk(w, 13, 7)                                          # the trapdoor: its scene, she is beside it
        self.assertEqual(w.scene['Id'], 'ch01:s09b')
        for _ in range(20):
            if not w.scene:
                break
            w.pick(len(w.replies()) - 1) if w.scene['Stage'] == 'pick' else w.go_on()
        self.assertIsNone(w.scene)
        steps = w.path_to(13, 7)
        self.assertEqual(len(steps), 1)
        self.assertIn('bolted', ' '.join(w.step(steps[0])))


if __name__ == '__main__':
    unittest.main()

"""Click to move (owner 12-07 15:29-15:37, the painted-map feel; Doc 15:35/15:43 "the map-walk with click to move";
NetRunner): a click walks the party there by the same steps the arrow keys make. Rules in WIP NL-click-to-move NOTES."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from ninthlamp import world  # noqa: E402


def town():
    w = world.World(seed=3)
    w.scene = None                      # past the opening scene, standing in Wickmere Cross
    return w


def walk(w, steps):
    for d in steps:
        w.step(d)
        if w.scene or w.talking:
            break


class Path(unittest.TestCase):
    def test_a_click_is_the_shortest_walk(self):
        w = town()
        w.x, w.y = 12, 9
        steps = w.path_to(18, 13)
        self.assertEqual(len(steps), 6 + 4)
        walk(w, steps)
        self.assertEqual((w.x, w.y), (18, 13))

    def test_walls_are_walked_round(self):
        w = town()
        w.x, w.y = 4, 4
        steps = w.path_to(4, 9)                       # the lamp house is in the way (5 rows straight down): round it
        self.assertGreater(len(steps), 5)
        walk(w, steps)
        self.assertEqual((w.x, w.y), (4, 9))

    def test_no_way_and_already_there(self):
        w = town()
        self.assertEqual(w.path_to(w.x, w.y), [])
        self.assertEqual(w.path_to(99, 99), [])

    def test_a_click_on_a_person_stops_beside_them(self):
        w = town()
        w.x, w.y = 14, 9
        who = w.people()[0][0]
        steps = w.path_to(*who['At'])
        walk(w, steps)
        self.assertFalse(w.talking)                   # the walk never bumps into them: the window starts the talk
        self.assertEqual(abs(w.x - who['At'][0]) + abs(w.y - who['At'][1]), 1)
        self.assertEqual(w.path_to(*who['At']), [])   # already beside them

    def test_a_blocked_tile_walks_to_the_tile_beside_it(self):
        w = town()
        w.x, w.y = 12, 9
        steps = w.path_to(3, 10)                      # a wall of the south-west house
        walk(w, steps)
        self.assertEqual(abs(w.x - 3) + abs(w.y - 10), 1)

    def test_no_walk_in_a_scene_or_a_talk(self):
        w = world.World(seed=3)                       # the opening scene is up
        self.assertEqual(w.path_to(12, 9), [])
        w = town()
        w.talking = 'oswin'
        self.assertEqual(w.path_to(12, 9), [])

    def test_a_way_in_is_only_ever_the_last_step(self):
        w = town()
        while w.map_id != 'overworld':                # out of the east gate onto the King's Road
            w.step('E')
            if w.scene:
                w.scene = None
        m = w.m()
        doors = [(x, y) for y, row in enumerate(m['Rows']) for x, c in enumerate(row)
                 if w.legend(c).get('Enter') and w.legend(c).get('Walk') and w.place_at(x, y)]
        self.assertTrue(doors)
        for x, y in doors:
            self.assertFalse(w.can_stand(x, y))
        far = (min(w.x + 12, w.size()[0] - 1), w.y)
        steps = w.path_to(*far)
        at = (w.x, w.y)
        for d in steps:
            at = (at[0] + world.DIRS[d][0], at[1] + world.DIRS[d][1])
            self.assertNotIn(at, doors)


try:
    os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
    os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
    import pygame
    sys.path.insert(0, os.path.join(HERE, '..', 'view'))
    import play
except Exception:                                     # no pygame here: the window tests skip
    pygame = play = None


@unittest.skipIf(play is None, 'no pygame')
class Window(unittest.TestCase):
    def setUp(self):
        pygame.init()
        self.v = play.View(pygame.display.set_mode((play.W, play.H)), town())
        self.w = self.v.w

    def tearDown(self):
        pygame.quit()

    def pos(self, x, y):
        cx, cy = self.v.cam()
        return ((x - cx) * play.TS + 5, (y - cy) * play.TS + 5)

    def click(self, x, y):
        play.handle(self.v, self.w, pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=self.pos(x, y)))

    def run_walk(self, frames=400):
        for _ in range(frames):
            self.v.walk_tick()
            if not self.v.route:
                break

    def test_a_click_walks_there_a_step_at_a_time(self):
        self.w.x, self.w.y = 12, 9
        self.click(16, 9)
        self.assertEqual(len(self.v.route), 4)
        for _ in range(play.WALK_EVERY):
            self.v.walk_tick()
        self.assertEqual((self.w.x, self.w.y), (13, 9))          # one step every WALK_EVERY frames
        self.run_walk()
        self.assertEqual((self.w.x, self.w.y), (16, 9))
        self.assertIsNone(self.v.route_to)

    def test_a_key_stops_the_walk(self):
        self.w.x, self.w.y = 12, 9
        self.click(18, 9)
        play.handle(self.v, self.w, pygame.event.Event(pygame.KEYDOWN, key=pygame.K_j, unicode='j'))
        self.assertEqual(self.v.route, [])

    def test_click_a_person_walks_up_and_talks(self):
        self.w.x, self.w.y = 14, 9
        who = self.w.people()[0][0]
        self.click(*who['At'])
        self.run_walk()
        self.assertEqual(self.w.talking, 'oswin')

    def test_click_a_reply_picks_it(self):
        w = world.World(seed=3)
        v = play.View(pygame.display.set_mode((play.W, play.H)), w)
        v.draw()
        self.assertEqual(len(v.reply_rects), len(w.replies()))
        rect, i = v.reply_rects[0]
        play.handle(v, w, pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center))
        self.assertEqual(w.scene['Stage'], 'after')
        play.handle(v, w, pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(5, 5)))       # anywhere: go on
        self.assertTrue(w.scene is None or w.scene['Stage'] != 'after' or w.scene['Id'] != 'ch01:s01')

    def test_a_click_on_the_tile_beside_her_is_the_arrow_key(self):
        self.w.x, self.w.y = 2, 4
        self.click(1, 5)                                          # diagonal: a real walk, two steps
        self.assertEqual(len(self.v.route), 2)
        self.v.stop_walk()
        self.w.x, self.w.y = 2, 5
        self.click(3, 5)                                          # a wall beside her: one step that says Blocked
        self.run_walk()
        self.assertEqual((self.w.x, self.w.y), (2, 5))
        self.assertTrue(any(m.startswith('Blocked') for m in self.v.msgs))

    def test_a_click_on_her_own_tile_at_the_edge_leaves_the_map(self):
        self.w.x, self.w.y = 21, 8                                # the east end of the road through Wickmere Cross
        self.click(21, 8)
        self.run_walk()
        self.assertEqual(self.w.map_id, 'overworld')

    def test_a_click_on_the_panel_does_nothing(self):
        play.handle(self.v, self.w, pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(50, play.ROWS * play.TS + 20)))
        self.assertEqual(self.v.route, [])


if __name__ == '__main__':
    unittest.main()

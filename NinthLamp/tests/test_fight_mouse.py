"""The fight by mouse (Doc 12-07 16:02: "NetRunner: the fight board by mouse"; owner 15:29, the painted-map party feel):
every click on the board is one of the keys' orders. NetRunner. Rules in WIP NL-fight-by-mouse NOTES."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from ninthlamp import world  # noqa: E402


def to_the_fight(seed=3):
    """Chapter 1 played by itself (first reply, walking east, the way --shots does) up to the ring on the green."""
    w = world.World(seed=seed)
    for _ in range(600):
        if w.scene and w.scene['Stage'] == 'fight':
            return w
        if w.scene:
            w.pick(0) if w.scene['Stage'] == 'pick' else w.go_on()
            continue
        if w.talking:
            w.ask('BYE')
        if w.map_id == 'wickmere':
            d = 'E' if w.y == 8 else ('S' if w.y < 8 else 'N')
        elif w.map_id == 'overworld':
            d = 'E'
        else:
            d = 'E' if w.x < 10 else ('N' if w.y > 6 else 'E')
        w.step(d)
    raise AssertionError('never reached the fight')


class ThePath(unittest.TestCase):
    def setUp(self):
        self.w = to_the_fight()
        self.f = self.w.fight
        while not self.f.hero_turn():
            self.f.end_turn()

    def test_a_path_is_the_keys_steps_round_what_is_in_the_way(self):
        f = self.f
        t = f.tok(f.current())
        free = [(x, y) for y in range(len(f.rows)) for x in range(len(f.rows[0])) if f.walkable(x, y) and not f.b.at(x, y)]
        goal = max(free, key=lambda p: abs(p[0] - t['X']) + abs(p[1] - t['Y']))
        steps = f.path(*goal)
        self.assertTrue(steps)
        at = (t['X'], t['Y'])
        for dx, dy in steps:
            self.assertEqual(max(abs(dx), abs(dy)), 1)            # 0.15.8: at a slant too, and past a friend
            at = f._landing(at[0], at[1], dx, dy)[:2]
            self.assertTrue(f.walkable(*at) and not f.b.at(*at))
        self.assertEqual(at, goal)

    def test_no_path_onto_a_token_a_wall_or_off_the_board(self):
        f = self.f
        foe = f.standing('foe')[0]
        self.assertEqual(f.path(f.tok(foe)['X'], f.tok(foe)['Y']), [])
        self.assertEqual(f.path(-1, 0), [])
        self.assertEqual(f.path(99, 99), [])


try:
    os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
    os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
    import pygame
    sys.path.insert(0, os.path.join(HERE, '..', 'view'))
    import play
except Exception:
    pygame = play = None


@unittest.skipIf(play is None, 'no pygame')
class TheMouse(unittest.TestCase):
    def setUp(self):
        pygame.init()
        self.w = to_the_fight()
        self.v = play.View(pygame.display.set_mode((play.W, play.H)), self.w)
        self.f = self.w.fight
        while not self.f.hero_turn():
            self.w.fight_do('end')
        self.v.draw()

    def tearDown(self):
        pygame.quit()

    def click(self, pos):
        play.handle(self.v, self.w, pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos))
        if self.w.fight and not self.w.fight.over:
            self.v.draw()

    def square(self, x, y):
        ox, oy, cs = self.v.fight_geom
        return (ox + x * cs + cs // 2, oy + y * cs + cs // 2)

    def test_click_an_empty_square_and_she_walks_there(self):
        f = self.f
        t = f.tok(f.current())
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            to = (t['X'] + dx, t['Y'] + dy)
            if f.walkable(*to) and not f.b.at(*to):
                break
        self.click(self.square(*to))
        self.assertEqual((t['X'], t['Y']), to)
        self.assertEqual(f.moved, f.cost(*to))

    def test_a_far_click_spends_the_movement_and_stops(self):
        f = self.f
        t = f.tok(f.current())
        free = [(x, y) for y in range(len(f.rows)) for x in range(len(f.rows[0])) if f.walkable(x, y) and not f.b.at(x, y)]
        far = max(free, key=lambda p: len(f.path(*p)))
        self.click(self.square(*far))
        self.assertLessEqual(f.moved, play.fight_speed())
        self.assertTrue(f.hero_turn())

    def test_click_her_own_square_ends_the_turn(self):
        f = self.f
        was = f.current()
        t = f.tok(was)
        self.click(self.square(t['X'], t['Y']))
        self.assertTrue(self.w.fight is None or self.w.fight.over or f.current() != was or f.round > 1)

    def test_click_a_foe_out_of_reach_says_so_and_a_foe_in_reach_is_struck(self):
        f = self.f
        me = f.tok(f.current())
        far = [k for k in f.standing('foe') if k not in f.targets() and not f.walk_up(k)]      # 0.15.9: one she can walk up to, she walks up to
        if far:
            e = f.tok(far[0])
            self.click(self.square(e['X'], e['Y']))
            self.assertTrue(any('out of reach' in m for m in self.v.msgs))
            self.assertFalse(f.acted)
        for _ in range(40):                                        # play on by mouse until somebody is in reach
            if not self.w.fight or self.w.fight.over:
                break
            f = self.w.fight
            if not f.hero_turn():
                break
            ts = f.targets()
            if ts and not f.acted:
                e = f.tok(ts[0])
                hp = e['Hp']
                n = len(self.v.msgs)
                self.click(self.square(e['X'], e['Y']))
                self.assertTrue(any('[ROLL]' in m for m in self.v.msgs[n:]) or e['Hp'] < hp)
                return
            me = f.tok(f.current())
            self.click(self.square(me['X'], me['Y']))              # nothing in reach: end the turn
        self.skipTest('no foe came into reach on this seed')

    def test_the_orders_under_the_board_are_buttons(self):
        cmds = [c for _, c in self.v.fight_buttons]
        self.assertIn('end', cmds)
        ox, oy, cs = self.v.fight_geom
        for r, _ in self.v.fight_buttons:                           # none runs off the board's box (found by looking at a shot)
            self.assertLessEqual(r.right, ox + cs * 7 + 16)
        rect = next(r for r, c in self.v.fight_buttons if c == 'end')
        was = self.f.current()
        self.click(rect.center)
        self.assertTrue(self.w.fight is None or self.w.fight.over or self.f.current() != was or self.f.round > 1)

    def test_the_whole_fight_by_mouse_ends(self):
        for n in range(400):
            f = self.w.fight
            if not self.w.scene or self.w.scene['Stage'] != 'fight' or not f or f.over:
                break
            if not f.hero_turn():
                self.w.fight_do('end')
                continue
            me = f.tok(f.current())
            ts = f.targets()
            if ts and not f.acted:
                e = f.tok(ts[0])
                self.click(self.square(e['X'], e['Y']))
            else:
                self.click(self.square(me['X'], me['Y']))
        self.assertTrue(not self.w.scene or self.w.scene['Stage'] != 'fight')

    def test_the_price_is_picked_by_a_click(self):
        w = self.w
        w.auto('lamp')                                            # the fight, by itself, lighting the lamp
        for _ in range(30):
            if w.scene and w.scene['Stage'] == 'choose':
                break
            if w.scene:
                w.pick(0) if w.scene['Stage'] == 'pick' else w.go_on()
        if not (w.scene and w.scene['Stage'] == 'choose'):
            self.skipTest('the price was not asked on this seed')
        self.v.draw()
        self.assertEqual(len(self.v.price_rects), min(9, len(w.price_choices())))
        rect, i = self.v.price_rects[-1]
        self.click(rect.center)
        self.assertNotEqual(w.scene and w.scene.get('Stage'), 'choose')


if __name__ == '__main__':
    unittest.main()

"""0.15.8 (Duet, from playing 0.15.7 by hand): a wall is a wall for bows and for the dead, Enter alone sets out, and Crystal's places stand behind the table."""
import os
import unittest

import test_0156_tabletop as t56                                     # its view, fight and fights
from test_0156_tabletop import setUpModule, view                     # noqa: F401
import pygame
import play
import stand
from ninthlamp import fight as F
from ninthlamp import looks, world

ROOT = os.path.dirname(t56.HERE)


def key(v, k, ch=''):
    play.handle(v, v.w, pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode=ch, scancode=0))


def boards():
    for ch, sid, fid in t56.fights():
        w = t56.fight(ch, sid, fid)
        if w:
            yield fid, w


def walled():
    """A plain fight with one wall across it: column 3, the way round below."""
    w = t56.fight('ch01', 'ch01:s10', 'aldersford-green')
    f = w.fight
    n, m = len(f.rows[0]), len(f.rows)
    f.rows = [''.join('#' if x == 3 and y < m - 2 else '.' for x in range(n)) for y in range(m)]
    for i, t in enumerate(f.b.tokens.values()):
        t['X'], t['Y'] = i % n, m - 1 - i // n
    return w, f


class Sight(unittest.TestCase):
    def test_a_wall_hides_and_open_ground_does_not(self):
        w, f = walled()
        self.assertFalse(f.sees((1, 1), (5, 1)))
        self.assertTrue(f.sees((1, 1), (2, 1)))
        self.assertTrue(f.sees((2, 1), (3, 2)))                  # side by side, always
        self.assertTrue(f.sees((4, 0), (6, 3)))
        m = len(f.rows)
        self.assertTrue(f.sees((1, m - 1), (5, m - 1)))          # below the wall

    def test_sight_is_the_same_both_ways(self):
        """Nobody hides behind a corner and shoots out of it."""
        for fid, w in boards():
            f = w.fight
            free = [(x, y) for y in range(len(f.rows)) for x in range(len(f.rows[0])) if f.walkable(x, y)][::7]
            odd = [(a, b) for a in free for b in free if a < b and f.sees(a, b) != f.sees(b, a)]
            self.assertEqual(odd, [], fid)

    def test_only_walls_hide(self):
        for fid, w in boards():
            f = w.fight
            if any(c in r for r in f.rows for c in f.HIDES):
                continue
            free = [(x, y) for y in range(len(f.rows)) for x in range(len(f.rows[0])) if f.walkable(x, y)][::5]
            self.assertTrue(all(f.sees(a, b) for a in free for b in free), fid)

    def test_a_bow_does_not_shoot_through_a_wall_and_says_why(self):
        w, f = walled()
        bow = next(k for k in f.standing('party') if f.tok(k)['Attack'][4] > 5)
        for _ in range(12):
            if f.current() == bow:
                break
            f.turn = (f.turn + 1) % len(f.order) if hasattr(f, 'turn') else w.fight_do('end')
        self.assertEqual(f.current(), bow)
        foe = f.standing('foe')[0]
        for k in f.standing('foe'):
            f.tok(k)['X'], f.tok(k)['Y'] = 5, f.standing('foe').index(k)
        f.tok(bow)['X'], f.tok(bow)['Y'] = 1, 1
        self.assertIn(foe, f.near_enough())
        self.assertNotIn(foe, f.targets())
        self.assertEqual(f.attack(), ['No clear way to hit anyone: there is a wall between.'])
        self.assertFalse(f.acted)                                 # the turn is not spent on it


class GoingRound(unittest.TestCase):
    def test_a_foe_behind_a_wall_comes_round_it(self):
        w, f = walled()
        foes, party = f.standing('foe'), f.standing('party')
        for i, k in enumerate(party):
            f.tok(k)['X'], f.tok(k)['Y'] = 1, i
        for k in foes[1:]:
            f.tok(k)['Down'] = True
        e = f.tok(foes[0])
        e['X'], e['Y'] = 5, 1
        goal = (1, 1)
        self.assertTrue(f._walled_off(e, goal))
        been = []
        for _ in range(12):
            f._go_round(e, goal, 3)
            been.append((e['X'], e['Y']))
            self.assertTrue(f.walkable(e['X'], e['Y']))
            if F.board_mod.Board.distance((e['X'], e['Y']), goal) <= 1:
                break
        self.assertTrue(F.board_mod.Board.distance((e['X'], e['Y']), goal) <= 1, been)

    def test_no_foe_is_sent_round_where_the_straight_way_works(self):
        """The boards with open ground play exactly as they did, so no number of Gandor's moves."""
        w, f = walled()
        f.rows = ['.' * len(r) for r in f.rows]
        e = f.tok(f.standing('foe')[0])
        for goal in ((0, 0), (6, 0), (4, 4)):
            self.assertFalse(f._walled_off(e, goal))

    def test_every_foe_on_every_board_can_get_to_everybody(self):
        for fid, w in boards():
            f = w.fight
            for k in f.standing('foe'):
                e = f.tok(k)
                at = (e['X'], e['Y'])
                for h in f.standing('party'):
                    t = f.tok(h)
                    goal = (t['X'], t['Y'])
                    if not f._walled_off(e, goal):
                        continue
                    e['X'], e['Y'] = at
                    f._go_round(e, goal, 200)
                    self.assertTrue(F.board_mod.Board.distance((e['X'], e['Y']), goal) <= 2, (fid, k, h, (e['X'], e['Y'])))
                    e['X'], e['Y'] = at


class KeysAlone(unittest.TestCase):
    def fresh(self):
        v = view(world.World())
        v.setup, v.kept, v.kept_at, v.shelf = looks.new_setup(), [], 0, None
        return v

    def test_enter_alone_sets_out(self):
        v = self.fresh()
        for n in range(1, 12):
            key(v, pygame.K_RETURN, '\r')
            if v.setup is None:
                break
        self.assertEqual(n, 7)                                    # welcome, the road, the dice, four heroes; it was 59
        self.assertEqual([h['Name'] for h in v.w.party], ['Galen', 'Elspet', 'Celyn', 'Idwal'])

    def test_the_keypad_and_space_do_the_same(self):
        for k in (pygame.K_KP_ENTER, pygame.K_SPACE):
            v = self.fresh()
            for _ in range(7):
                key(v, k)
            self.assertIsNone(v.setup)

    def test_a_number_picks_and_goes_on_and_esc_goes_back(self):
        v = self.fresh()
        key(v, pygame.K_RETURN, '\r')
        key(v, pygame.K_1, '1')
        self.assertEqual((v.setup['Style'], v.setup['Step']), (looks.STYLES[0][0], 'dice'))
        key(v, pygame.K_2, '2')
        self.assertEqual((v.setup['Dice'], v.setup['Step']), (looks.DICE[1][0], 'seats'))
        key(v, pygame.K_RETURN, '\r')
        self.assertEqual(v.setup['Seat'], 1)
        for want in (('seats', 0), ('dice', 0), ('style', 0), ('welcome', 0)):
            key(v, pygame.K_ESCAPE, '\x1b')
            self.assertEqual((v.setup['Step'], v.setup['Seat']), want)

    def test_a_hero_can_still_be_made_yours(self):
        v = self.fresh()
        for _ in range(3):
            key(v, pygame.K_RETURN, '\r')
        key(v, pygame.K_DOWN)                                     # from the last row round to the name
        self.assertEqual(v.setup['Row'], 0)
        for _ in range(5):
            key(v, pygame.K_BACKSPACE, '\x08')
        for c in 'Bryn':
            key(v, ord(c.lower()), c)
        self.assertEqual(v.setup['Seats'][0]['Name'], 'Bryn')
        v.draw()
        key(v, pygame.K_UP)
        key(v, pygame.K_RETURN, '\r')
        self.assertEqual(v.setup['Seat'], 1)


class SpaceAfterABlow(unittest.TestCase):
    def ready(self):
        w = t56.fight('ch01', 'ch01:s10', 'aldersford-green')
        v, f = view(w), w.fight
        for i, k in enumerate(f.standing('foe')):                # far away and very tough, so only the company's turns matter
            f.tok(k)['Hp'] = f.tok(k)['Max'] = 500
        f.order = [k for k in f.order if k in f.standing('party')] + f.standing('foe')
        f.turn = 0
        for k in f.standing('party'):
            f.tok(k)['Attack'] = tuple(f.tok(k)['Attack'][:4]) + (30,)
        f._begin_turn()
        return w, v, f

    def test_the_next_heros_turn_is_not_thrown_away(self):
        w, v, f = self.ready()
        first, second, third = f.order[:3]
        key(v, pygame.K_a, 'a')
        self.assertEqual(f.current(), second)                     # a blow ends the turn by itself
        key(v, pygame.K_SPACE)
        self.assertEqual(f.current(), second)
        self.assertIn("It is %s's turn now" % second, v.msgs[-1])
        key(v, pygame.K_SPACE)                                    # meant this time
        self.assertEqual(f.current(), third)
        key(v, pygame.K_SPACE)                                    # nobody struck: once is enough
        self.assertNotEqual(f.current(), third)

    def test_a_step_first_and_space_ends_at_once(self):
        w, v, f = self.ready()
        second, third = f.order[1:3]
        key(v, pygame.K_a, 'a')
        f.moved = 1
        key(v, pygame.K_SPACE)
        self.assertEqual(f.current(), third)

    def test_the_button_does_the_same(self):
        w, v, f = self.ready()
        second = f.order[1]
        key(v, pygame.K_a, 'a')
        v.draw()
        r = next(r for r, cmd in v.fight_buttons if cmd == 'end')
        v.click_fight(r.center)
        self.assertEqual(f.current(), second)


class HowFar(unittest.TestCase):
    def test_the_dots_are_the_squares_the_arrow_keys_reach(self):
        for fid, w in boards():
            f = w.fight
            if not f.hero_turn():
                continue
            t = f.tok(f.current())
            near = f.reach()
            for y in range(len(f.rows)):
                for x in range(len(f.rows[0])):
                    n = f.far(x, y)
                    self.assertEqual((x, y) in near, n is not None and n <= F.SPEED - f.moved, (fid, x, y, n))
            if near:
                to = max(near, key=lambda q: (f.far(*q), q))
                for dx, dy in f.path(*to):
                    F.Fight.step(f, dx, dy)
                self.assertEqual((t['X'], t['Y']), to)

    def test_a_click_too_far_moves_nobody_and_says_so(self):
        w = t56.fight('ch01', 'ch01:s10', 'aldersford-green')
        v, f = view(w), w.fight
        while not f.hero_turn():
            f._advance()
        f.moved = F.SPEED - 1
        t = f.tok(f.current())
        at = (t['X'], t['Y'])
        far = next((x, y) for y in range(7) for x in range(7) if f.far(x, y) and f.far(x, y) > 2)
        v.draw()
        ox, oy, cs = v.fight_geom
        v.click_fight((ox + far[0] * cs + cs // 2, oy + far[1] * cs + cs // 2))
        self.assertEqual((t['X'], t['Y']), at)
        self.assertIn('Too far for %s this turn' % t['Name'], v.msgs[-1])


class Walking(unittest.TestCase):
    def open_field(self):
        w = t56.fight('ch01', 'ch01:s10', 'aldersford-green')
        f = w.fight
        f.rows = ['.' * 7 for _ in f.rows]
        while not f.hero_turn():
            f._advance()
        f.moved = 0
        for i, k in enumerate(f.standing('foe')):
            f.tok(k)['X'], f.tok(k)['Y'] = 6, i
        me = f.current()
        rest = [k for k in f.standing('party') if k != me]
        for i, k in enumerate(rest):
            f.tok(k)['X'], f.tok(k)['Y'] = 0, 4 + i
        t = f.tok(me)
        t['X'], t['Y'] = 1, 1
        return w, f, t, rest

    def test_at_a_slant_as_the_dead_do(self):
        w, f, t, rest = self.open_field()
        self.assertEqual(f.far(3, 3), 2)
        for d in f.path(3, 3):
            self.assertEqual(f.step(*d), [])
        self.assertEqual((t['X'], t['Y'], f.moved), (3, 3, 2))

    def test_through_a_friend_and_never_onto_one(self):
        w, f, t, rest = self.open_field()
        a, b = f.tok(rest[0]), f.tok(rest[1])
        a['X'], a['Y'], b['X'], b['Y'] = 2, 1, 3, 1
        self.assertEqual(f.step(1, 0), [])
        self.assertEqual((t['X'], t['Y'], f.moved), (4, 1, 3))   # past two friends: three squares
        self.assertNotIn((2, 1), f.reach())

    def test_never_through_a_foe_or_a_wall(self):
        w, f, t, rest = self.open_field()
        e = f.tok(f.standing('foe')[0])
        e['X'], e['Y'] = 2, 1
        self.assertIn('cannot go that way', f.step(1, 0)[0])
        a = f.tok(rest[0])
        a['X'], a['Y'] = 0, 1
        self.assertIn('cannot go that way', f.step(-1, 0)[0])    # a friend, and behind them the edge of the board
        self.assertEqual((t['X'], t['Y'], f.moved), (1, 1, 0))

    def test_no_room_left_for_the_far_side(self):
        w, f, t, rest = self.open_field()
        a = f.tok(rest[0])
        a['X'], a['Y'] = 2, 1
        f.moved = F.SPEED - 1
        self.assertIn('no movement left', f.step(1, 0)[0])


class Places(unittest.TestCase):
    def test_crystals_seven_are_in_and_named(self):
        for n in ('the-schoolmaster-with-the-slate', 'the-woman-in-the-wedding-dress', 'ysmay-ch09'):
            self.assertTrue(os.path.isfile(os.path.join(ROOT, 'art', 'standees', 'standee_%s.png' % n)), n)
        for n in ('wickmere', 'aldersford', 'patience', 'oldestlamp'):
            self.assertTrue(os.path.isfile(os.path.join(stand.BACKDROPS, 'backdrop_%s.jpg' % n)), n)
        self.assertNotEqual(stand.of_person('ysmay', 'ch06'), stand.of_person('ysmay', 'ch09'))

    def test_the_lamp_is_dark_in_the_picture_until_it_is_lit(self):
        def head(pic, lit):
            s = stand.backdrop(pic, 792, 216, lit)
            return sum(s.get_at((396, 72))[:3])
        self.assertTrue(head('aldersford.png', True) > head('aldersford.png', False) + 250)
        self.assertEqual(head('patience.png', True), head('patience.png', False))      # no lit one painted: the same picture
        w = world.World(chapter='ch01', seed=5)
        ninth = w.m('aldersford')['Lamps'][0]
        self.assertFalse(w.lamp_lit(ninth))
        self.assertTrue(world.World(chapter='ch02', seed=5).lamp_lit(world.World(chapter='ch02', seed=5).m('aldersford')['Lamps'][0]))


if __name__ == '__main__':
    unittest.main()

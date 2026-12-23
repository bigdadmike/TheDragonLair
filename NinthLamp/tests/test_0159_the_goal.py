"""0.15.9 (hand-play): the board shows where its goal is, the first turn is not lost to a key, and who left is not lying there."""
import os
import sys
import unittest

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..'), os.path.join(HERE, '..', 'view'), HERE]
import pygame
import play
import stand
import test_0156_tabletop as t56


def view(w):
    pygame.init()
    v = play.View(pygame.display.set_mode((play.W, play.H)), w)
    v.setup = None
    return v


class TheGoal(unittest.TestCase):
    def test_the_squares_the_goal_speaks_of(self):
        w = t56.fight('ch02', 'ch02:s09', 'drowned-weir')
        f = w.fight
        self.assertEqual(set(f.goal_squares()), set(f.bank_squares()))
        for k in f.standing('party'):
            self.assertFalse(f.at_bank(k))
        g = t56.fight('ch08', 'ch08:s06', 'coldbrook-ford').fight
        self.assertTrue(g.goal_squares() and all(y <= 1 for _, y in g.goal_squares()))
        d = t56.fight('ch06', 'ch06:s07', 'patience-deck').fight
        for x, y in d.goal_squares():
            t = d.tok(d.standing('party')[0])
            t['X'], t['Y'] = x, y
            self.assertTrue(d.at_door(d.standing('party')[0]))

    def test_a_wrapped_lamp_changes_the_goal(self):
        f = t56.fight('ch05', 'ch05:s10', 'third-gate').fight
        self.assertEqual(f.goal_squares(), [])
        f.wrapped, f.lamp_lit = True, False
        self.assertIn('WRAPPED', f.goal())
        self.assertIn('(L)', f.goal())
        self.assertTrue(all(max(abs(x - f.lamp[0]), abs(y - f.lamp[1])) == 1 for x, y in f.goal_squares()))

    def test_the_first_turn_is_not_lost_to_enter(self):
        w = t56.fight('ch02', 'ch02:s09', 'drowned-weir')
        v = view(w)
        who = w.fight.current()
        key = lambda k: play.handle(v, w, pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode='', scancode=0))
        key(pygame.K_RETURN)
        self.assertEqual((w.fight.current(), w.fight.round), (who, 1))
        self.assertIn('Space again to end it', v.msgs[-1] if isinstance(v.msgs[-1], str) else str(v.msgs[-1]))
        key(pygame.K_SPACE)
        self.assertNotEqual(w.fight.current(), who)

    def test_the_rivers_dead_have_three_faces(self):
        f = t56.fight('ch02', 'ch02:s09', 'drowned-weir').fight
        looks = [str(play.foe_look(k)) for k in f.b.tokens if f.b.tokens[k]['Side'] == 'foe']
        self.assertEqual(len(set(looks)), 3)

    def test_who_remembered_and_left_is_not_lying_there(self):
        w = t56.fight('ch05', 'ch05:s10', 'third-gate')
        v = view(w)
        k = next(k for k, t in w.fight.b.tokens.items() if t['Side'] == 'foe' and 'owed dead' in k)
        seen, was = [], play.View.token_piece
        play.View.token_piece = lambda self, k, t, *a: (seen.append(k), was(self, k, t, *a))[1]
        try:
            v.draw()
            self.assertIn(k, seen)
            w.fight.tok(k)['Down'] = True             # it left: down, with every hit point
            del seen[:]
            v.draw()
            self.assertNotIn(k, seen)
            w.fight.tok(k)['Hp'] = 0                  # struck down: it lies there
            v.draw()
            self.assertIn(k, seen)
        finally:
            play.View.token_piece = was


if __name__ == '__main__':
    unittest.main()

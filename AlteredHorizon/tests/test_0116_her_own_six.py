"""0.1.16: who rolls their own dice rolls their own six numbers too. The game rolled them, whatever she had answered."""
import os
import unittest

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
import pygame  # noqa: E402

from altered import career, game  # noqa: E402
from view import play as view  # noqa: E402


def at_the_numbers(dice):
    c = career.new(11)
    for v in ['go', 'thick', dice, 'Moss', 'street']:
        assert career.answer(c, v), v
    return c


class HerOwnSix(unittest.TestCase):
    def test_what_can_be_typed(self):
        for typed, want in (('2 5 5 3', (13, [2, 3, 5, 5])), ('2553', (13, [2, 3, 5, 5])), ('1,1,1,1', (3, [1, 1, 1, 1])), ('14', (14, [])), ('3', (3, [])),
                            ('18', (18, [])), ('19', None), ('2', None), ('2 7 1 1', None), ('255', None), ('2 5 5', None), ('x', None), ('', None)):
            self.assertEqual(career.four_dice(typed), want, typed)

    def test_they_go_on_her_sheet(self):
        c = at_the_numbers('mine')
        for typed in ('6 6 6 1', '14', '1111', '3 4 5 6', '9'):
            self.assertTrue(career.answer(c, typed))
        self.assertFalse(career.answer(c, '99'))
        self.assertTrue(career.answer(c, ''))                # nothing typed: the game rolls this one
        self.assertFalse(career.own_numbers(c))
        theirs = career.ability_rolls(c['Seed'])[5][0]
        self.assertTrue(career.answer(c, 'keep'))
        want = dict(zip(career.ABILITIES, (18, 14, 3, 15, 9, theirs)))
        for a, n in career.ROOTS['street'][1].items():
            want[a] += n
        self.assertEqual(c['Scores'], want)
        self.assertNotIn('Rolled', c)
        career.answer(c, 'runner')
        game.new(c)                                          # and she can step off the train

    def test_typed_wrong_can_be_typed_again(self):
        c = at_the_numbers('mine')
        for _ in range(6):
            career.answer(c, '10')
        self.assertIn('again', [v for _, v in career.prompt(c)[1]])
        career.answer(c, 'again')
        self.assertTrue(career.own_numbers(c))

    def test_the_games_dice_are_as_they_were(self):
        c = at_the_numbers('game')
        self.assertFalse(career.own_numbers(c))
        self.assertEqual([v for _, v in career.prompt(c)[1]], ['keep'])
        mine = at_the_numbers('mine')
        career.answer(c, 'keep')
        career.answer(mine, 'keep')                          # she may leave them all to the game
        self.assertEqual(c['Scores'], mine['Scores'])

    def test_the_window_asks_for_them(self):
        pygame.init(); pygame.display.set_mode((view.W, view.H))
        v = view.View(pygame.Surface((view.W, view.H)), 11)
        v.c = at_the_numbers('mine')
        press = lambda k, u='': (v.key(pygame.event.Event(pygame.KEYDOWN, key=k, unicode=u)), v.draw())
        v.draw()
        for ch in '6431':
            press(getattr(pygame, 'K_' + ch), ch)
        press(pygame.K_RETURN, '\r')
        self.assertEqual(v.c['Rolled'], [(13, [1, 3, 4, 6])])
        press(pygame.K_9, '9')
        press(pygame.K_9, '9')
        press(pygame.K_RETURN, '\r')
        self.assertIn('You typed 99', v.notice)
        for n in ('5', '5', '2', '1', 'ok'):                 # tapped, die by die
            rect = next(r for r, what in v.hot if what == ('six', n))
            v.click(rect.center)
            v.draw()
        self.assertEqual(len(v.c['Rolled']), 2)
        for _ in range(4):
            press(pygame.K_RETURN, '\r')
        self.assertFalse(career.own_numbers(v.c))


if __name__ == '__main__':
    unittest.main()

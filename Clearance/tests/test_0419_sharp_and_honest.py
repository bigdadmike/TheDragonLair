"""0.4.19: a window that Windows does not blow up, and a card folder that says what its cards are for."""
import os
import sys
import unittest

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (ROOT, os.path.join(ROOT, 'view'), os.path.join(ROOT, 'tests')):
    if p not in sys.path:
        sys.path.insert(0, p)

import play  # noqa: E402
import window  # noqa: E402
from clearance import world  # noqa: E402
from test_0417_expansion import _to_debrief  # noqa: E402


class Sharp(unittest.TestCase):
    def test_anywhere_but_windows_it_does_nothing(self):
        if os.name != 'nt':
            self.assertEqual(window.sharp(), 1.0)

    def test_the_window_fits_at_every_zoom(self):
        size = (play.W, play.H)
        for desk, zoom in (((1920, 1080), 1.5), ((1920, 1200), 1.25), ((2560, 1440), 1.5), ((3840, 2160), 2.0), ((3840, 2160), 3.0), ((1366, 768), 1.0)):
            w, h = window.opening(size, desk, zoom)
            self.assertLessEqual(w, desk[0])
            self.assertLessEqual(h, desk[1] - 80 * zoom)
            self.assertGreater(h, desk[1] * .7)
        self.assertEqual(window.opening(size, (1920, 1080)), window.opening(size, (1920, 1080), 1.0))


class Folder(unittest.TestCase):
    def test_opening_the_folder_says_when_a_fight_deals_them(self):
        w = _to_debrief()
        said = w.act('cards')
        self.assertIn(world.DEALT, said)
        w.act('cards close')
        w = _to_debrief(stars=5)
        self.assertTrue(w.pending_commendation_stars(w.team[0]))
        self.assertIn(world.DEALT, w.act('commend'))


class Story(unittest.TestCase):
    def test_a_card_that_says_nothing_leaves_the_story_where_it_is(self):
        import pygame
        pygame.init()
        v = play.View(pygame.display.set_mode((play.W, play.H)), world.World(3))
        for cmd in ('ring', 'style thick', 'dice sunny', 'name Ada Crisp', 'class Courier'):
            v.do(cmd)
        v.draw()
        at = v.top
        self.assertGreater(at, 0)
        o = [c for _, c in v.w.options() if c.startswith('score ') and c != 'score auto']
        n = len(v.said)
        v.do(o[0])
        v.draw()
        self.assertEqual((len(v.said), v.top), (n, at))


class Again(unittest.TestCase):
    def test_a_card_that_may_be_tried_twice_has_two_ways_to_fail(self):
        n = 0
        for m in world.MISSIONS:
            for sc in world.data(m)['Scenes'].values():
                for ch in sc.get('Choices', []):
                    if ch.get('Tries', 1) > 1:
                        n += 1
                        self.assertGreaterEqual(1 + len(ch.get('Fails', [])), ch['Tries'], ch['Text'])
        self.assertGreater(n, 1)


class Said(unittest.TestCase):
    def test_two_dice_have_a_reason(self):
        w = _to_debrief()
        w.act('next')
        w.goto('s1')
        n = 0
        for v in w.team:
            for sk in ('Persuasion', 'Etiquette', 'Stealth', 'Queueing', 'Athletics'):
                self.assertEqual(bool(w._two_why(v, sk)), bool(w._skill_adv(v, sk)))
                n += bool(w._two_why(v, sk))
        self.assertGreater(n, 0)
        for c in w.card_options():
            if 'better of two dice' in c['detail']:
                self.assertRegex(c['detail'], 'better of two dice: [A-Za-z]')

    def test_a_pleased_club_has_a_line_for_every_mission(self):
        A = world.data('asks')
        L = [A['Done']] + A['Dones']
        self.assertEqual(len(set(L)), len(world.MISSIONS))
        for x in L:
            self.assertIn('works twice this mission', x)
            self.assertRegex(x, 'smile')

    def test_only_your_own_new_cards_are_announced(self):
        w = _to_debrief(cls='Courier', mi=2)
        out = '\n'.join(w.act('next'))
        self.assertEqual(out.count('cards unlocked:'), 1)
        self.assertIn('New Courier cards unlocked:', out)

    def test_a_vote_is_neither_good_nor_bad(self):
        import pygame
        pygame.init()
        v = play.View(pygame.display.set_mode((play.W, play.H)), world.World(3))
        v.said = ['[ROLL] Ida Brisket votes: d20 18 (a hand goes up on 13 or more): YES.']
        self.assertEqual(v.story_rows(900)[0][0][1], play.INK)


if __name__ == '__main__':
    unittest.main()

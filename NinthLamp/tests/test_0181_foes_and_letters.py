"""0.18.1: the foes from chapter 5 on (Gandor 12-23 06:21), and the game's own letters (Oracle 06:21, Webz)."""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'view'))
import pygame  # noqa: E402

import letters  # noqa: E402
import play  # noqa: E402
from ninthlamp import fight as F, rules, world  # noqa: E402

LATE = ('CLERK', 'GATE_DEAD', 'DROWNED', 'RING_DEAD', 'HOUSE_DEAD', 'GUARD', 'SOLDIER', 'LIVERY', 'CROFT_GUARD', 'DOOR_GUARD')
EARLY = ('FOE', 'GUARDIAN', 'RAT')


class TheFoes(unittest.TestCase):
    def tearDown(self):
        rules.STYLE = 'thick'

    def test_one_to_four_and_story_are_as_they_were(self):
        for style in ('story', 'thick', 'master'):
            rules.STYLE = style
            for k in EARLY + (LATE if style == 'story' else ()):
                v = getattr(F, k)
                self.assertEqual((F.full(v), F.atk(v), F.dmg(v)), (v['Was'] if style == 'story' else v['Hp'], v['Atk'], v['Dmg']), (style, k))

    def test_from_five_on_they_are_harder_not_only_longer(self):
        for style in ('thick', 'master'):
            rules.STYLE = style
            for k in LATE:
                v = getattr(F, k)
                self.assertGreaterEqual(F.full(v), int(round(1.4 * v['Hp'])), k)
                self.assertGreater(F.atk(v), v['Atk'], k)
                self.assertGreaterEqual(F.dmg(v)[2] - v['Dmg'][2], 2, k)

    def test_the_numbers(self):
        for style, want in (('thick', [16, 93, 42, 109, 28, 64]), ('master', [16, 93, 36, 109, 28, 64])):
            rules.STYLE = style
            self.assertEqual([F.full(getattr(F, k)) for k in ('GATE_DEAD', 'DOOR_GUARD', 'RING_DEAD', 'GUARD', 'SOLDIER', 'DROWNED')], want)

    def test_what_is_said_of_a_blow_has_it_in(self):
        """The number in the log is the number that was rolled with."""
        w = world.World(chapter='ch08', seed=3)
        w.scene = {'Id': next(iter(w.scenes)), 'Stage': 'pick', 'Said': []}
        w._start_fight({'Fight': 'coldbrook-ford'}, False, [], pour=False)
        f, n, said = w.fight, 0, []
        while w.fight is f and not f.over and n < 80:
            n += 1
            said += [str(x) for x in w.fight_do('attack' if f.hero_turn() and f.targets() else 'end') or []]
        t = ' '.join(said)
        self.assertIn('+6 attack', t)
        self.assertNotIn('+4 attack', t)


class TheLetters(unittest.TestCase):
    def test_no_window_uses_the_built_in_ones(self):
        here = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'view')
        for f in os.listdir(here):
            if f.endswith('.py') and f not in ('mock.py', 'letters.py'):
                with open(os.path.join(here, f), encoding='utf-8') as h:
                    self.assertIsNone(re.search(r'Font\(None|SysFont|get_default_font', h.read()), f)

    def test_they_and_their_license_are_in_the_game(self):
        self.assertTrue(os.path.exists(letters.PATH))
        with open(os.path.join(os.path.dirname(letters.PATH), 'LiberationSans-LICENSE.txt'), encoding='utf-8') as h:
            self.assertIn('SIL OPEN FONT LICENSE', h.read())

    def test_a_line_and_the_longest_page_measure_what_they_measured_here(self):
        """The same on the PC, in the browser, and on the next library: these numbers were taken with pygame 2.6.1 and with pygame-ce 2.5.8."""
        pygame.init()
        t = 'The warden of the ninth lamp puts one hand on the rail and looks down into the dark.'
        self.assertEqual([letters.font(s).size(t)[0] for s in (26, 21, 19, 30)], [678, 587, 531, 815])
        rows = {}
        for sid in ROWS:
            w = world.World(chapter=sid[:4], seed=2)
            v = play.View(pygame.display.set_mode((play.W, play.H)), w)
            w.scene_start(sid)
            v.scene_at = None
            v.draw()
            rows[sid] = len(v.scene_rows()[0])
        self.assertEqual(rows, ROWS)


ROWS = {'ch12:s04': 12, 'ch12:s08': 14, 'ch12:s10': 16, 'ch13:s07': 20}

if __name__ == '__main__':
    unittest.main()

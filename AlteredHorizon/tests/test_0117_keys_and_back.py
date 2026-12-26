"""0.1.17: from the first page to the first night with the keyboard alone (Oracle, 22 December), and Esc goes back a page."""
import os
import sys
import unittest

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
HERE = os.path.dirname(os.path.abspath(__file__))
for p in ('..', os.path.join('..', 'view')):
    sys.path.insert(0, os.path.join(HERE, p))

import pygame  # noqa: E402

import play  # noqa: E402
from altered import career  # noqa: E402


class KeysAndBack(unittest.TestCase):
    def setUp(self):
        pygame.init()
        self.v = play.View(pygame.display.set_mode((play.W, play.H)), 7)

    def press(self, *keys):
        for k in keys:
            code = getattr(pygame, 'K_' + k) if len(k) > 1 else pygame.key.key_code(k.lower())
            self.v.key(pygame.event.Event(pygame.KEYDOWN, key=code, unicode=k if len(k) == 1 else ''))
            self.v.draw()

    def test_the_first_night_by_keys_alone(self):
        self.press('RETURN', '1', '2', 'V', 'e', 'x', 'RETURN', 'DOWN', 'RETURN')
        self.press('2', '5', '5', '3', 'RETURN', *['RETURN'] * 5)
        self.press('RETURN', '3')
        self.assertEqual(self.v.c['Step'], 'skill')
        self.press('RIGHT', 'DOWN', 'RETURN', 'LEFT', 'RETURN')
        self.assertEqual(len(self.v.c['Known']), 2)
        self.assertEqual(self.v.c['Step'], 'look')
        self.press('RIGHT', *['DOWN'] * (len(self.v.look_rows()) - 1))
        self.press('RETURN')
        self.assertIsNotNone(self.v.st)
        self.assertEqual(self.v.st['C']['Name'], 'Vex')
        self.press('DOWN', 'RETURN')
        self.assertTrue(self.v.msgs)

    def test_esc_goes_back_a_page_and_loses_nothing_before_it(self):
        self.press('RETURN', '1', '1', 'V', 'e', 'x', 'RETURN', '1')
        self.assertEqual(self.v.c['Step'], 'roll')
        numbers = career.six_numbers(self.v.c)
        self.press('ESCAPE')
        self.assertEqual((self.v.c['Step'], self.v.c['Name'], self.v.c.get('Root')), ('root', 'Vex', career.new(7).get('Root')))
        self.press('2')
        self.assertEqual(career.six_numbers(self.v.c), numbers)          # going back is no way to roll again
        self.press(*['ESCAPE'] * 5)
        self.assertEqual(self.v.c, career.new(7))
        self.assertFalse(self.v.steps)

    def test_back_from_the_look_and_by_the_button(self):
        self.press('RETURN', '1', '1', 'V', 'RETURN', '1', 'RETURN', '1', 'RETURN', 'RETURN')
        self.assertEqual(self.v.c['Step'], 'look')
        spot = next(r for r, what in self.v.hot if what == ('step', 'back'))
        self.v.click(spot.center)
        self.assertEqual((self.v.c['Step'], len(self.v.c['Known'])), ('skill', 1))
        self.assertNotIn('Look', {k: 1 for k, x in self.v.c.items() if x and k == 'Look'})
        self.press('RETURN')
        self.assertEqual(self.v.c['Step'], 'look')

    def test_the_die_says_what_it_takes(self):
        self.press('RETURN', '1', '2', 'V', 'RETURN', '1', *['RETURN'] * 7)
        self.press('1', 'RETURN', 'RETURN')
        self.v.begin()
        said = []
        real = self.v.text
        self.v.text = lambda words, *a, **k: (said.append(words), real(words, *a, **k))[1]
        for parts, dc, words in (([(2, 'Reflex')], 11, '9 or more does it'), ([(0, 'Wits')], 25, 'Only a 20 does it'), ([(9, 'Tech')], 5, '2 or more does it')):
            self.v.ask = {'Cmd': 'x', 'Check': {'Who': 'V', 'What': 'slip, Reflex', 'Parts': parts, 'Dc': dc}}
            self.v.draw()
            self.assertIn(words, said)
            self.assertTrue(all(r.bottom < 750 and r.y > 486 for r, what in self.v.hot if what[0] == 'die'))

    def test_odd_digits_are_not_numbers(self):
        for odd in ('\u00b2', '\u2460', '1\u00b2'):
            self.assertIsNone(career.four_dice(odd))


if __name__ == '__main__':
    unittest.main()

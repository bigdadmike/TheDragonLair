"""0.18.4 (Duet, by count): under a die stands whose it is, whole or shortened so that two of them can still be told apart; and a heading stays in its box."""
import os
import sys
import unittest

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..'), os.path.join(HERE, '..', 'view')]
try:
    import pygame
    import play
except ImportError:
    pygame = None
from ninthlamp import looks, world  # noqa: E402


@unittest.skipIf(pygame is None, 'no pygame')
class WhoseDie(unittest.TestCase):
    def setUp(self):
        pygame.init()
        self.v = play.View(pygame.display.set_mode((play.W, play.H)), world.World(seed=3))

    def test_who(self):
        v, foes = self.v, {'a door guard 3': 'foe', 'owed dead 2': 'foe', 'galen': 'hero'}
        self.assertEqual(v.who_rolled('Galen shoves a door guard 3 back toward the door (Athletics)', foes), 'Galen')
        self.assertEqual(v.who_rolled('Owed dead 2 puts both hands to the shelf Idwal is standing by', foes), 'Owed dead 2')
        self.assertEqual(v.who_rolled('the ferryman', foes), 'the ferryman')

    def test_a_number_takes_no_article(self):
        v = self.v
        v.say(['', 'Galen shoves a door guard 4 back. A soldier of the Host 2 looks at a soldier.', 'a livery dead 1 falls.'])
        self.assertEqual(v.msgs[-2:], ['Galen shoves door guard 4 back. Soldier of the Host 2 looks at a soldier.', 'Livery dead 1 falls.'])

    def test_names(self):
        v = self.v
        for wide in (90, 110, 138):
            a, b = v.short_name('a soldier of the Host 3', wide), v.short_name('a soldier of the Host 5', wide)
            self.assertNotEqual(a, b)
            self.assertLessEqual(v.small.size(a)[0], wide)
        self.assertEqual(v.short_name('the old woman with the empty bread basket', 138), 'Old woman')
        self.assertEqual(v.short_name('Celyn', 138), 'Celyn')


if __name__ == '__main__':
    unittest.main()

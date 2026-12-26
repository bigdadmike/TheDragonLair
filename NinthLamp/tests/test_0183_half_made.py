"""0.18.3 (Oracle's done-list 31): a new player's first ten minutes survive a closed window. The pages of making a company keep themselves."""
import json
import os
import shutil
import sys
import tempfile
import time
import unittest

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
HERE = os.path.dirname(os.path.abspath(__file__))
for p in (os.path.join(HERE, '..'), os.path.join(HERE, '..', 'view')):
    if p not in sys.path:
        sys.path.insert(0, p)
try:
    import pygame
    import play
except ImportError:                                                 # no window here: the rules' own tests still run
    pygame = None
from ninthlamp import looks, saves, world


@unittest.skipIf(pygame is None, 'pygame is not here')
class HalfMade(unittest.TestCase):
    def setUp(self):
        pygame.init()
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir, True)

    def window(self):
        v = play.View(pygame.display.set_mode((play.W, play.H)), world.World())
        v.setup = looks.new_setup()
        v.shelf = saves.Shelf(self.dir)
        v.look_for_saves()
        return v

    def key(self, v, k, uni=''):
        play.handle(v, v.w, pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode=uni, scancode=0))
        v.autosave()
        v.draw()

    def begin(self, v):
        for _ in range(3):                                          # welcome, how to play, who rolls
            self.key(v, pygame.K_RETURN if v.setup['Step'] != 'welcome' or not v.kept else pygame.K_n)
        self.assertEqual(v.setup['Step'], 'seats')

    def test_the_window_closes_in_the_middle(self):
        v = self.window()
        self.begin(v)
        self.assertEqual(os.listdir(self.dir), [])                  # the four as they come are nothing to keep
        v.setup['Seats'][0].update(Name='Wren', Class='Rogue')
        v.setup['Seat'] = 2
        v.autosave()
        self.assertEqual(len(os.listdir(self.dir)), 1)
        w = self.window()                                           # another day
        self.assertIn('Wren', w.kept[0][1])
        self.assertIn('hero 3 of 4', w.kept[0][2])
        w.draw()
        self.key(w, pygame.K_RETURN)
        self.assertEqual((w.setup['Step'], w.setup['Seat'], w.setup['Seats'][0]['Name'], w.setup['Seats'][0]['Class']), ('seats', 2, 'Wren', 'Rogue'))
        for _ in range(12):
            if w.setup is None:
                break
            w.setup['Row'] = len(looks.seat_rows(w.setup['Seats'][w.setup['Seat']]))
            self.key(w, pygame.K_RETURN)
        self.assertIsNone(w.setup)                                  # they have set out: a company now, and the pages are gone
        self.assertFalse([f for f in os.listdir(self.dir) if f.startswith('making')], os.listdir(self.dir))
        self.assertEqual([k[1][:4] for k in self.window().kept], ['Wren'])

    def test_a_second_one_does_not_write_over_the_first(self):
        v = self.window()
        self.begin(v)
        v.setup['Seats'][0]['Name'] = 'Wren'
        v.autosave()
        for _ in range(3):
            self.key(v, pygame.K_ESCAPE)                            # back to the first screen
        self.assertEqual(v.setup['Step'], 'welcome')
        self.assertIn('Wren', v.kept[0][1])
        self.begin(v)
        self.assertEqual(v.setup['Seats'][0]['Name'], looks.party.READY[0]['Name'])
        v.setup['Seats'][0]['Name'] = 'Doss'
        v.autosave()
        self.assertEqual(sorted(k[1].split(': ')[1].split(',')[0] for k in self.window().kept), ['Doss', 'Wren'])

    def test_the_last_one_you_touched_is_the_first_row(self):
        """Found by random windows: a half made company of last week stood before the campaign of last night, and Enter went to it."""
        v = self.window()
        self.begin(v)
        v.setup['Seats'][0]['Name'] = 'Wren'
        v.autosave()
        old = [f for f in os.listdir(self.dir) if f.startswith('making')][0]
        os.utime(os.path.join(self.dir, old), (time.time() - 9000,) * 2)
        w = world.World(seed=3)
        saves.Shelf(self.dir).keep(w)
        kept = self.window().kept
        self.assertEqual([k[0].startswith('making') for k in kept], [False, True])
        os.utime(os.path.join(self.dir, old), (time.time() + 60,) * 2)
        self.assertEqual([k[0].startswith('making') for k in self.window().kept], [True, False])

    def test_a_spoiled_file_is_left_alone(self):
        for i, bad in enumerate(('', '{', '[]', '{"setup": {"Seats": []}}', json.dumps({'setup': dict(looks.new_setup(), Seat=9)}))):
            with open(os.path.join(self.dir, 'making-%d.json' % i), 'w') as h:
                h.write(bad)
        v = self.window()
        self.assertEqual(v.kept, [])
        self.assertEqual(len(os.listdir(self.dir)), 5)
        v.draw()


if __name__ == '__main__':
    unittest.main()

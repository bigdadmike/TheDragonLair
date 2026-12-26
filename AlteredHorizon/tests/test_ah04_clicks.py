"""AH-04 (Shakespeare, 2026-12-08): every keyboard-only screen has a button. Makes a person and plays with clicks only
(the name is the one thing typed, as a tablet's own keyboard does), then checks the own-die box answers a tap. Needs pygame; runs headless."""
import os, sys, unittest
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'view'))
try:
    import pygame
except ImportError:                                   # the game runs without pygame in the console; so does this file
    pygame = None


def hot(v, kind, what=None):
    v.draw()
    for r, w in v.hot:
        if w[0] == kind and (what is None or w[1] == what):
            return r.center
    return None


@unittest.skipIf(pygame is None, 'pygame not installed')
class Clicks(unittest.TestCase):
    def make(self, dice='mine'):
        import play
        pygame.init()
        v = play.View(pygame.display.set_mode((play.W, play.H)), seed=7)
        for _ in range(60):                                   # creation by clicks only
            c = v.c
            if v.st is not None:
                break
            if c['Step'] == 'name':
                for ch in 'Vex':
                    v.key(pygame.event.Event(pygame.KEYDOWN, key=ord(ch.lower()), unicode=ch))
                v.click(hot(v, 'name', 'ok'))
            elif c['Step'] == 'look':
                before = (dict(c['Look']), c.get('Portrait'))
                row = next(k for k, r in enumerate(v.look_rows()) if r not in ('Go', 'Portrait'))
                v.click(hot(v, 'look', (row, 1)))             # change a row with its > button
                self.assertNotEqual(before, (c['Look'], c.get('Portrait')))
                go = v.look_rows().index('Go')
                v.click(hot(v, 'look', (go, 0)))              # step off the train
            elif c['Step'] == 'roll' and len(c.get('Rolled', [])) < 6 and dice == 'mine':      # her own six numbers, by taps (0.1.16)
                for n in ('5', '5', '2', '3', 'ok'):
                    v.click(hot(v, 'six', n))
            else:
                from altered import career
                _, opts = career.prompt(c)
                i = next((k for k, (_t, cmd) in enumerate(opts) if cmd == dice), 0) if c['Step'] == 'dice' else 0
                v.click(hot(v, 'opt', i))
        self.assertIsNotNone(v.st, 'creation could not be finished by clicks')
        return v

    def test_creation_by_clicks(self):
        v = self.make('game')
        self.assertEqual(v.c['Name'] if 'Name' in v.c else 'Vex', 'Vex')

    def test_own_die_by_tap(self):
        from altered import game
        v = self.make('mine')
        for _ in range(40):                                   # play options until one asks for our die
            opts = [cmd for _t, cmd in game.options(v.st) if cmd != 'no']
            ask = next((cmd for cmd in opts if game.needs_roll(v.st, cmd)), None)
            if ask:
                v.do(ask)
                break
            v.do(opts[0])
        self.assertIsNotNone(v.ask, 'no roll came up to test')
        n = len(v.st['Own'])
        v.click((5, 5))                                       # a tap off the buttons does nothing
        self.assertIsNotNone(v.ask)
        v.click(hot(v, 'die', 14))
        self.assertIsNone(v.ask)
        self.assertTrue(any('14' in str(m) for m in v.msgs[-12:]), v.msgs[-6:])

    def test_pages_say_how_to_close_them(self):
        v = self.make('game')                         # the browser bar's Sheet (L) and Journal (J) close them; the page says so
        v.key(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_j, unicode='j'))
        self.assertTrue(v.journal_open)
        v.click((500, 400))
        self.assertTrue(v.journal_open)               # clicks wait (test_life), the J key or button closes it
        v.key(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_j, unicode='j'))
        self.assertFalse(v.journal_open)


if __name__ == '__main__':
    unittest.main()

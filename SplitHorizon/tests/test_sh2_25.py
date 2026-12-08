"""SH2-25: roll my own dice (BACKLOG-SplitHorizon2 #14). A move with odds waits in the tray for a click."""
import os
import tempfile
import unittest

from splithorizon import dicetray, window

try:
    import tkinter
    try:
        tkinter.Tk().destroy()
        DISPLAY = True
    except tkinter.TclError:
        DISPLAY = False
except ImportError:
    tkinter, DISPLAY = None, False


class Labels(unittest.TestCase):
    def test_only_a_move_with_odds_waits(self):
        for label in ('Slip the lock (DC 12, 55%)', 'Fire at g1 (2 AP, 60% to hit)', 'Floor it down the ramp (40%)'):
            self.assertTrue(dicetray.rolls(label), label)
        for label in ('Bribe him', 'Take the job', 'broker: StreetTick, 3% a trade)', '', None):
            self.assertFalse(dicetray.rolls(label), label)


@unittest.skipUnless(DISPLAY, 'SKIPPED: no tkinter or no display here, so the window was NOT opened by this run')
class Waits(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.root = tkinter.Tk()
        self.app = window.App(self.root, tkinter, settings_path=os.path.join(self.folder.name, 'settings.json'), saves_folder=self.folder.name,
                              confirm=lambda q: True, speaker=lambda t: None, stopper=lambda j: None)
        self.app.tutorial_pick = False
        self.app.start()
        self.root.update()
        self.app._leave_splash()
        self.app.new_runner('Kestrel', seed=7)
        self.root.update()

    def tearDown(self):
        try:
            self.root.destroy()
        except tkinter.TclError:
            pass
        self.folder.cleanup()

    def sent(self):
        return self.app.log.get('1.0', 'end').count('> board')

    def test_the_die_waits_then_rolls_or_is_put_down(self):
        app, root = self.app, self.root
        n = self.sent()
        app.do('board', '', 'Try it (DC 12, 55%)')          # off by default: straight through
        root.update()
        self.assertEqual(self.sent(), n + 1)
        app.settings['roll_own'] = True
        app.do('board', '', 'Try it (DC 12, 55%)')
        root.update()
        self.assertEqual(app.waiting_roll, 'board')
        self.assertEqual(self.sent(), n + 1, 'nothing is sent while the die waits')
        texts = [app.dice_tray.cv.itemcget(i, 'text') for i in app.dice_tray.cv.find_all() if app.dice_tray.cv.type(i) == 'text']
        self.assertIn('Kestrel: click the die', texts)
        app.dice_tray.cv.event_generate('<Escape>')        # put it down
        root.update()
        self.assertIsNone(app.waiting_roll)
        self.assertEqual(self.sent(), n + 1)
        app.do('board', '', 'Try it (DC 12, 55%)')
        root.update()
        app.dice_tray.cv.focus_force()
        app.dice_tray.cv.event_generate('<Button-1>', x=52, y=46)
        root.update()
        self.assertIsNone(app.waiting_roll)
        self.assertEqual(self.sent(), n + 2, 'the click sends the move')
        app.do('board', '', 'Take the job')                # no odds: no wait
        root.update()
        self.assertEqual(self.sent(), n + 3)


if __name__ == '__main__':
    unittest.main()

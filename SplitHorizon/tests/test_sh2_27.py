"""SH2-27: Gandor's rulings that were taken and not landed - the studio's Decay 50 and the small Grid (RULINGS 2 C9), and
the city's clock waiting while the reader speaks (RULINGS 2 A2)."""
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


from splithorizon import console, studio  # noqa: E402


class SmallGrid(unittest.TestCase):
    def test_decay_is_fifty_and_a_second_app_in_the_genre_sells_to_half(self):
        game, _ = console.start('Pixel', 21, background='tinker', role='decker')
        r = studio.rules(game['Content'])
        self.assertEqual(r['Store']['Decay'], 50)
        st = studio.ensure(game['State'])
        wk = studio.week(game['State'])
        base = {'Kind': 'app', 'Category': 'Messaging', 'Week': wk, 'Score': 8, 'Fans': 100, 'Cracked': False, 'Price': 4, 'Sold': 0, 'Earned': 0}
        st['Released'] = [dict(base, Name='AshPulse'), dict(base, Name='RainChat', MarketPct=50)]
        studio.week_sales(game['State'], game['Content'])
        one, two = st['Released']
        self.assertGreater(one['Sold'], 0)
        self.assertAlmostEqual(two['Sold'], one['Sold'] // 2, delta=1)


@unittest.skipUnless(DISPLAY, 'SKIPPED: no tkinter or no display here, so the window was NOT opened by this run')
class ClockWaitsForTheReader(unittest.TestCase):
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

    def test_no_hour_passes_while_the_reader_speaks(self):
        import time
        app = self.app
        app.settings['chronos'] = 60
        app.read_var.set(True)
        from splithorizon import chronos, pulse
        self.app.game['State']['Pending'] = []
        self.app.game['State']['PendingEvent'] = None
        self.assertTrue(chronos.can_run(self.app.game))
        hour = pulse.hour(self.app.game['State'])
        app.chronos_last = None
        app._chronos_tick(1000.0)
        app.talk_until = time.time() + 100
        app._chronos_tick(1100.0)                          # a full pace later, but the reader is talking
        self.root.update()
        self.assertEqual(pulse.hour(app.game['State']), hour)
        app.talk_until = 0
        app._chronos_tick(1130.0)                          # the pace runs from when the reader stopped (1100)
        self.assertEqual(pulse.hour(app.game['State']), hour)
        app._chronos_tick(1161.0)
        self.root.update()
        self.assertEqual(pulse.hour(app.game['State']), hour + 1)


if __name__ == '__main__':
    unittest.main()

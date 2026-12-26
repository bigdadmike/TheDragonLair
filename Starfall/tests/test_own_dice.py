"""NetRunner (2026-12-02): the welcome's SECOND question (owner 17:02: "we then also ask if they want to roll their own
dice, or have the system roll them"; Doc 17:08: port Ashfall's). The game asks it after the style; a button that shows
its odds then waits in the dice tray until the die is clicked (or Space), and Esc puts it down. CAPTAIN > Roll changes it."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import game  # noqa: E402

try:
    import tkinter as tk
    _root = getattr(tk, '_default_root', None) or tk.Tk()          # one window for every test file: pictures belong to the first
    _root.withdraw()
except Exception:                        # no display: the window tests are skipped, the game's are not
    _root = None

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


class TheQuestion(unittest.TestCase):
    def test_second_question_after_the_style(self):
        st = game.new_game(5)
        game.command(st, 'style:thick')
        v = game.view(st)
        self.assertEqual([o['Cmd'] for o in v['Options']], ['dice:own', 'dice:game'])
        self.assertTrue(any('roll your own dice' in l for l in v['Text']))
        game.command(st, 'dice:own')
        self.assertTrue(st['OwnDice'])
        self.assertEqual(st['Create']['Step'], 'name')

    def test_skipping_it_means_the_game_rolls(self):
        st = game.new_game(5)
        game.command(st, 'ready:0')
        self.assertFalse(st.get('OwnDice'))
        self.assertEqual(st['Difficulty'], 'thick')


@unittest.skipIf(_root is None, 'no display')
class TheTray(unittest.TestCase):
    def setUp(self):
        from starfall import ui
        self._dog = ui.App._watchdog
        ui.App._watchdog = lambda app, root: None            # no main loop in a test: the hang watchdog must not fire
        self.top = tk.Toplevel(_root)
        try:
            self.app = ui.App(self.top)
        finally:
            ui.App._watchdog = self._dog
        self.app.state = game.load(FIX)
        self.app.state['Out'] = []
        self.app.state['Sub'] = 'trade'
        self.app.show(game.view(self.app.state))

    def tearDown(self):
        self.top.destroy()

    def haggle(self):
        return next(o['Cmd'] for o in self.app.view['Options'] if o['Cmd'].startswith('haggle:'))

    def test_a_roll_waits_for_the_die(self):
        self.app.state['OwnDice'] = True
        cmd = self.haggle()
        self.assertTrue(self.app.rolls_for_me(cmd))
        self.app.do(cmd)
        self.assertEqual(self.app._pending_roll, cmd, 'the die waits')
        self.assertNotIn(cmd.split(':')[1], self.app.state.get('Haggle', {}), 'nothing rolled yet')
        self.app.roll_now()
        self.assertIsNone(self.app._pending_roll)
        self.assertTrue(any(l.startswith('[ROLL]') and 'Broker' in l for l in self.app.state['Out']), self.app.state['Out'])

    def test_esc_puts_it_down(self):
        self.app.state['OwnDice'] = True
        cmd = self.haggle()
        self.app.do(cmd)
        self.app.roll_cancel()
        self.assertIsNone(self.app._pending_roll)
        self.assertNotIn(cmd.split(':')[1], self.app.state.get('Haggle', {}))

    def test_a_plain_button_goes_at_once(self):
        self.app.state['OwnDice'] = True
        self.app.do('sub:')
        self.assertIsNone(getattr(self.app, '_pending_roll', None))
        self.assertEqual(self.app.state['Sub'], '')

    def test_the_game_rolls_when_asked_to(self):
        self.app.state['OwnDice'] = False
        cmd = self.haggle()
        self.app.do(cmd)
        self.assertIsNone(getattr(self.app, '_pending_roll', None))

    def test_captain_tab_changes_it(self):
        self.app.state['OwnDice'] = False
        self.app.toggle_own_dice()
        self.assertTrue(self.app.state['OwnDice'])


if __name__ == '__main__':
    unittest.main()

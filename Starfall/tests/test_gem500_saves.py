"""GEM-500 (NetRunner, from Duet's 0.15.6 review W-01, W-03, C16): Carry on only opens a captain, New keeps the captain
on disk as captain-before.json, and the game saves itself at every landing. These run without a display: where tkinter
is missing, a stand-in lets ui.py be imported so its save rules can be tested (the window itself is not drawn)."""
import os
import shutil
import sys
import tempfile
import types
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import game  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


def _ui():
    try:
        import tkinter  # noqa: F401
    except Exception:
        class _Any:
            def __init__(self, *a, **k):
                pass

            def __getattr__(self, n):
                return _Any()

            def __call__(self, *a, **k):
                return _Any()
        for name in ('tkinter', 'tkinter.font', 'tkinter.messagebox', 'tkinter.ttk', 'tkinter.filedialog', 'tkinter.simpledialog'):
            m = types.ModuleType(name)
            m.__getattr__ = lambda n: _Any
            sys.modules.setdefault(name, m)
    from starfall import ui
    return ui


class Saves(unittest.TestCase):
    def setUp(self):
        self.ui = _ui()
        self.dir = tempfile.mkdtemp()
        self._save, self.ui.SAVE = self.ui.SAVE, os.path.join(self.dir, 'captain.json')

        class App(object):
            pass
        app = App()
        app.notes = []
        app._note = app.notes.append
        app.show = lambda view, fresh=False: None
        for name in ('new', 'save', 'load'):
            setattr(app, name, types.MethodType(getattr(self.ui.App, name), app))
        self.app = app

    def tearDown(self):
        self.ui.SAVE = self._save
        shutil.rmtree(self.dir, ignore_errors=True)

    def names(self):
        return [os.path.basename(p) for p in self.ui.save_files()]

    def test_prefs_is_not_a_save(self):
        for name, text in (('prefs.json', '{"Pictures": true}'), ('notes.json', '{}')):
            with open(os.path.join(self.dir, name), 'w') as fh:
                fh.write(text)
        self.assertEqual(self.names(), [])                       # a new player is not offered Carry on
        game.save(game.load(FIX), self.ui.SAVE)
        os.utime(os.path.join(self.dir, 'prefs.json'), None)     # settings touched after the captain was saved
        self.assertEqual(self.names(), ['captain.json'])
        self.assertEqual(game.load(self.ui.save_files()[0])['Pc']['Name'], game.load(FIX)['Pc']['Name'])

    def test_new_keeps_the_captain_and_one_landing_does_not_lose_her(self):
        old = game.load(FIX)
        old['Difficulty'] = 'master'
        self.app.state = old
        self.app.new()
        self.assertTrue(os.path.exists(self.ui.before_path()))
        self.assertTrue(any(old['Pc']['Name'] in n for n in self.app.notes))
        fresh = game.load(FIX)                                   # stand in for the new captain after creation
        fresh['Pc']['Name'] = 'Bram Okafor'
        fresh['At'], fresh['LandDay'] = 'S02', fresh['Day'] + 3
        fresh['Screen'], fresh['Sub'] = 'port', None
        self.app.state = fresh
        self.assertTrue(self.ui.should_autosave(fresh, self.app._saved_landing, 'go:S02'))
        self.app.save(quiet=True)                                # her first landing writes captain.json
        self.assertEqual(game.load(self.ui.SAVE)['Pc']['Name'], 'Bram Okafor')
        self.assertEqual(game.load(self.ui.before_path())['Pc']['Name'], old['Pc']['Name'])
        self.assertIn('captain-before.json', self.names())       # and F9 lists her
        self.assertIn('The captain before this one', self.ui.card_lines(old, self.ui.before_path())[2])

    def test_opening_the_captain_before_swaps_the_two(self):
        old = game.load(FIX)
        self.app.state = old
        self.app.new()
        other = game.load(FIX)
        other['Pc']['Name'] = 'Bram Okafor'
        game.save(other, self.ui.SAVE)
        self.app.load(self.ui.before_path())
        self.assertEqual(self.app.state['Pc']['Name'], old['Pc']['Name'])
        self.assertEqual(game.load(self.ui.SAVE)['Pc']['Name'], old['Pc']['Name'])
        self.assertEqual(game.load(self.ui.before_path())['Pc']['Name'], 'Bram Okafor')

    def test_new_from_creation_or_the_title_saves_nothing_half_made(self):
        game.save(game.load(FIX), self.ui.SAVE)
        self.app.state = None
        self.app.new()                                           # from the title screen
        self.assertEqual(self.app.state['Screen'], 'create')
        self.app.new()                                           # and again, mid-creation
        self.assertEqual(game.load(self.ui.SAVE)['Pc']['Name'], game.load(FIX)['Pc']['Name'])
        self.assertEqual(game.load(self.ui.before_path())['Pc']['Name'], game.load(FIX)['Pc']['Name'])

    def test_every_landing_saves_once(self):
        s = game.load(FIX)
        s['Screen'], s['Sub'] = 'port', None
        s['LandDay'] = s['Day']
        self.assertTrue(self.ui.should_autosave(s, None, 'go:S05'))                 # a landing nobody has saved
        key = self.ui.landing_key(s)
        self.assertFalse(self.ui.should_autosave(s, key, 'tab:market'))              # same landing, an ordinary click
        self.assertTrue(self.ui.should_autosave(s, key, 'ev:1'))                     # the old rule still holds
        s['Screen'] = 'scene'
        self.assertFalse(self.ui.should_autosave(s, None, 'go:S05'))                 # not while a scene is open
        s['Screen'] = 'port'
        self.assertTrue(self.ui.should_autosave(s, None, 'scene:done'))              # but as soon as she is back in port
        s['Screen'] = 'arrive'
        self.assertTrue(self.ui.should_autosave(s, None, 'go:S05'))                 # just down, before the port opens
        self.assertFalse(self.ui.should_autosave(s, self.ui.landing_key(s), 'x'))
        s['Screen'] = 'port'
        s['Sub'] = 'yard'
        self.assertFalse(self.ui.should_autosave(s, None, 'go:S05'))


if __name__ == '__main__':
    unittest.main()

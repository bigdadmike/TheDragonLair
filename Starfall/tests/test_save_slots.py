"""Doc's queue (owner): Starfall's save slots and a manager, in Ashfall 1.9.32's shape (NetRunner). F5 saves the
captain's own save; GAME > Save as writes a slot of its own (nine; the oldest is written over when all are full); F9
and GAME > Load open the saved captains as cards, newest first. Gandor RULINGS 18:00 5: I am a master has one save."""
import os
import shutil
import sys
import tempfile
import time
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import game  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')

try:
    import tkinter as tk
    _root = tk._default_root or tk.Tk()
    _root.withdraw()
except Exception:
    _root = None


@unittest.skipIf(_root is None, 'no tkinter: ui.py needs it')
class Cards(unittest.TestCase):
    def test_a_card_says_who_where_and_when(self):
        from starfall import ui
        d = game.load(FIX)
        d['Difficulty'] = 'story'
        lines = ui.card_lines(d, ui.SAVE)
        self.assertIn(d['Pc']['Name'], lines[0])
        self.assertIn(d['Ship']['Name'], lines[0])
        self.assertIn('Day %d at Saltmere' % d['Day'], lines[1])
        self.assertIn('For the story', lines[1])
        self.assertTrue(lines[2].startswith("The captain's save"))


@unittest.skipIf(_root is None, 'no display')
class Slots(unittest.TestCase):
    def setUp(self):
        from starfall import ui
        self.ui = ui
        self.dir = tempfile.mkdtemp()
        self._save, ui.SAVE = ui.SAVE, os.path.join(self.dir, 'captain.json')
        self._dog = ui.App._watchdog
        ui.App._watchdog = lambda app, root: None
        self.top = tk.Toplevel(_root)
        try:
            self.app = ui.App(self.top)
        finally:
            ui.App._watchdog = self._dog
        self.app.state = game.load(FIX)
        self.app.state['Difficulty'] = 'thick'
        self.app.show(game.view(self.app.state))

    def tearDown(self):
        self.ui.SAVE = self._save
        self.top.destroy()
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_save_as_fills_slots_then_the_oldest(self):
        for _ in range(self.ui.SLOTS):
            self.app.save_as()
        self.assertEqual(len(self.ui.save_files()), self.ui.SLOTS)
        old = self.ui.slot_path(1)
        os.utime(old, (time.time() - 1000, time.time() - 1000))
        self.app.state['Day'] = 99
        self.app.save_as()
        self.assertEqual(game.load(old)['Day'], 99, 'the oldest slot is the one written over')
        self.assertEqual(len(self.ui.save_files()), self.ui.SLOTS)

    def test_master_has_one_save(self):
        self.app.state['Difficulty'] = 'master'
        self.app.save_as()
        self.assertEqual(self.ui.save_files(), [])
        self.app.save()
        self.assertEqual([os.path.basename(p) for p in self.ui.save_files()], ['captain.json'])

    def test_the_manager_shows_each_newest_first_and_loads(self):
        self.app.save()
        self.app.state['Day'] = 50
        time.sleep(0.01)
        self.app.save_as()
        os.utime(self.ui.slot_path(1), (time.time() + 5, time.time() + 5))
        w = self.app.load_window()
        self.assertEqual([os.path.basename(p) for p in w._cards], ['slot-1.json', 'captain.json'])
        w.destroy()
        self.app.load(self.ui.slot_path(1))
        self.assertEqual(self.app.state['Day'], 50)

    def test_the_title_offers_the_newest_and_the_list(self):
        self.app.save()
        self.app.save_as()
        self.app.title_screen()
        self.assertIn('menu:saves', [o['Cmd'] for o in self.app.view['Options']])

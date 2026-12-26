"""0.15.8 (GEM-724): the game is The Marigold Compact. The old name stays in folder names and as the event in the story."""
import ast
import glob
import os
import re
import tempfile
import unittest

from starfall import game, ui

try:
    import tkinter as tk
    _root = getattr(tk, '_default_root', None) or tk.Tk()
except Exception:
    _root = None

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(f):
    with open(os.path.join(HERE, f), encoding='utf-8') as h:
        return h.read()

OLDFILES = ['Play-Starfall.cmd', 'Play-Starfall-Pygame.cmd', 'starfall.ico']


class Name(unittest.TestCase):
    def test_no_words_in_the_window_say_the_old_name(self):
        for f in glob.glob(os.path.join(HERE, 'starfall', '*.py')):
            tree = ast.parse(read(f))
            docs = {id(n.body[0].value) for n in ast.walk(tree) if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef)) and n.body and isinstance(n.body[0], ast.Expr)}
            said = [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docs]
            old = [s for s in said if re.search(r'S(tarfall|TARFALL)', s)]
            self.assertEqual(old, ['Starfall'] if f.endswith('ui.py') else [], f)          # ui.py: the old folder's name, to bring captains over

    def test_the_title_and_the_end_say_the_new_one(self):
        st = game.new_game(5)
        st['Screen'] = 'over'
        self.assertEqual(game.title(st), 'The Marigold Compact')

    def test_the_installer_and_the_launchers(self):
        s = read('Install-Game.cmd')
        for k in ('PLAY', 'ICON'):
            self.assertTrue(os.path.exists(os.path.join(HERE, re.search(r'set "%s=(.*?)"' % k, s).group(1))))
        self.assertIn('set "GAME=The Marigold Compact"', s)
        self.assertIn('set "OLD1=Starfall"', s)
        self.assertRegex(s, r'; exit 0"\r?\nif errorlevel 1 goto noshortcut')
        self.assertRegex(s, r'goto noshortcut\r?\npowershell .*-File "%~dp0tools\\move-old-name\.ps1"')
        for f in os.listdir(HERE):
            if f.endswith('.cmd'):
                with open(os.path.join(HERE, f), 'rb') as h:
                    b = h.read()
                self.assertEqual(b.count(b'\n'), b.count(b'\r\n'), f)
                if f != 'Install-Game.cmd':
                    self.assertNotRegex(b.decode(), r'S(tarfall|TARFALL)')

    def test_the_installer_moves_and_never_deletes(self):
        """Doc's ruling, Dec 22 20:50: old launcher files and shortcuts go to Downloads\\_Delete, saves are never touched."""
        s, m = read('Install-Game.cmd'), read('tools/move-old-name.ps1')
        for t in (s, m):
            code = '\n'.join(l for l in t.splitlines() if not re.match(r'\s*(rem|#|echo)\b|\s*#', l))
            self.assertNotRegex(code, r'(?i)\b(del|erase|rd|rmdir|Remove-Item|ri|rm|Clear-\w+)\b|\.Delete\(')
        self.assertEqual(re.search(r'set "OLDFILES=(.*?)"', s).group(1).split('|'), OLDFILES)
        self.assertIn("'Downloads\\_Delete\\' + $env:GAME + '_'", m)
        self.assertEqual(m.count('Move-Item'), 1)
        self.assertNotIn('-Force -Destination', m)
        self.assertNotRegex(m, r'Move-Item[^\n]*-Force')                    # a file already there keeps its place, the next one gets a number
        self.assertIn('if ($old -contains $target)', m)                     # another maker's shortcut with the same name stays
        self.assertNotRegex(m, r"(?i)json|captain|\\saves")
        self.assertTrue(m.isascii())

    def test_span_never_jump(self):
        for f in ('data/talents.json', 'data/modules/boat.json'):
            self.assertNotRegex(read(f), r'(?i)\bjump')


@unittest.skipIf(_root is None, 'no display')
class KeysOnly(unittest.TestCase):
    """Oracle, Dec 22: every screen up to the first turn of play can be worked from the keyboard."""
    def test_from_the_title_to_the_counter_with_enter_alone(self):
        dog, cut = ui.App._watchdog, ui.App.play_cut
        ui.App._watchdog, ui.App.play_cut = (lambda a, r: None), (lambda a, *k, **kw: None)
        save, prefs = ui.SAVE, ui.PREFS
        t = tempfile.TemporaryDirectory()
        ui.SAVE, ui.PREFS = os.path.join(t.name, 'captain.json'), os.path.join(t.name, 'prefs.json')
        top = tk.Toplevel(_root)
        try:
            app = ui.App(top)
            app.prefs.update(Sound=False, Reader=False, Cuts=False)
            app._cut = None
            app.title_screen()
            press = lambda k: app._key(type('E', (), dict(keysym=k, char='', widget=top))())
            self.assertEqual(app._lit, 0)
            for _ in range(60):
                press('Return')
                if app.state and app.state['Screen'] != 'create':
                    break
            self.assertEqual(app.state['Screen'], 'scene')
            self.assertIsNone(app._lit)
            press('Down')
            press('Down')
            self.assertEqual(app._lit, 1)
            press('Up')
            press('Up')
            self.assertEqual(app._lit, len(app._opt_boxes) - 1)
        finally:
            ui.App._watchdog, ui.App.play_cut, ui.SAVE, ui.PREFS = dog, cut, save, prefs
            top.destroy()
            t.cleanup()


class OldCaptains(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.old, self.new = os.path.join(t.name, 'old'), os.path.join(t.name, 'new')
        os.makedirs(self.old)
        for f in ('captain.json', 'slot-3.json', 'prefs.json', 'README.txt', 'odd.json'):
            with open(os.path.join(self.old, f), 'w') as h:
                h.write(f)

    def test_they_come_over_once_and_the_old_folder_is_left(self):
        self.assertEqual(ui.bring_saves(self.new, self.old), ['captain.json', 'slot-3.json'])
        self.assertEqual(sorted(os.listdir(self.new)), ['captain.json', 'prefs.json', 'slot-3.json'])
        self.assertEqual(len(os.listdir(self.old)), 5)
        self.assertEqual(ui.bring_saves(self.new, self.old), [])

    def test_no_old_folder_is_no_fuss(self):
        self.assertEqual(ui.bring_saves(self.new, self.old + '-none'), [])


if __name__ == '__main__':
    unittest.main()

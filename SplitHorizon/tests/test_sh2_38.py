"""4.0.0-sh2.38 (GEM-709): a Mage alone is not told about a crew, a Mage who burns out is anybody, and no name ends in a dash."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from splithorizon import console, crew, moves, state as state_module, system, window
from test_party import _start, _take
import test_sh2_37


class AloneTests(unittest.TestCase):
    def _alone(self):
        game, _ = _start('mage', 5)
        _take(game)
        run = game['Run']
        run['Crew'] = [m for m in run['Crew'] if m['Id'] == 'you']
        live = run['System']
        target = system.neighbors(live, run['Position'])[0]
        node = system.node(live, target)
        node['Ley'], live['LeyKnown'] = 2, True
        node['Ice'] = {'Id': 'test', 'Name': 'Test Wall', 'Type': 'Barrier', 'Strength': 3, 'Damage': 0, 'Broken': False, 'Bypassed': False}
        return game, run, target

    def test_the_question_fits_who_is_along(self):
        words = console.start('Con', 3)[0]['Content']['Crew']['BurnWords']
        self.assertNotIn('crew', words['ask_alone'])
        for make, want in ((self._alone, words['ask_alone']), (lambda: test_sh2_37.BurnTests._on_a_crossing(self)[:3], words['ask'])):
            game, run, target = make()
            self.assertEqual(crew.alone(run), want == words['ask_alone'], [m['Id'] for m in run['Crew']])
            m = next(m for m in moves.moves(game)['Moves'] if m['Command'].startswith('burn '))
            self.assertEqual(m['Confirm'], want)
            self.assertEqual(console.command(game, 'burn %s' % target)[0], '! ' + want)
            said = ' '.join(console.command(game, 'burn %s yes' % target))
            self.assertEqual(words['crew'] in said, want == words['ask'])


class AnybodyTests(unittest.TestCase):
    def test_who_burns_out_is_no_she(self):
        game, run, target = AloneTests._alone(self)
        crew.mage(run)['Burnout'] = int(game['Content']['Crew']['BurnoutMax']) - 1
        said = console.command(game, 'burn %s yes' % target)
        line = next(x for x in said if 'goes down in the street' in x)
        self.assertTrue(line.strip().endswith('goes down in the street, and is out for the rest of this job.'), line)
        self.assertFalse([x for x in said if ' She ' in x])


class NameTests(unittest.TestCase):
    def test_no_new_name_ends_in_a_dash(self):
        self.assertFalse([n for n in ('con-', 'Con-', 'nul-', 'settings-', 'a-', '-', '--', 'A' * 19 + '-') if window.valid_handle(n)])
        self.assertTrue(all(window.valid_handle(n) for n in ('con', 'x-1', '-x', 'a', '_', 'A' * 20, 'x_1-2')))

    def test_no_two_names_share_a_file(self):
        names = ['con', 'con_', 'c-on', 'nul', 'settings', 'com1', 'com10', 'bob', 'bob_', '-bob']
        self.assertEqual(len({window.save_path_for('x', n) for n in names if window.valid_handle(n)}), len(names))

    def test_an_older_runner_with_a_dash_still_opens(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'bob-.json')
            game, _ = console.start('bob-', 5, path)
            state_module.save(game['State'], path)
            self.assertEqual([(s['Handle'], bool(s.get('Broken'))) for s in window.list_saves(folder)], [('bob-', False)])
            self.assertEqual(console.start('bob-', 9, path)[0]['State']['Handle'], 'bob-')

    def test_the_refusal_stands_beside_the_name(self):
        try:
            import tkinter
            root = tkinter.Tk()
        except Exception:
            self.skipTest('no screen here')
        try:
            with tempfile.TemporaryDirectory() as folder:
                app = window.App(root, tkinter, saves_folder=folder, confirm=lambda q: True, speaker=lambda t: None, stopper=lambda j: None)
                app.settings['skip_splash'] = True
                app.show_boot()
                root.update()
                app.new_runner('con-')
                root.update()
                self.assertIsNone(app.game)
                self.assertIn('not a - at the end', app.boot_note.cget('text'))
                gap = app.boot_note.winfo_rooty() - app.name.winfo_rooty()
                self.assertTrue(0 < gap < 80, gap)
                self.assertEqual(os.listdir(folder), [])
        finally:
            root.destroy()


if __name__ == '__main__':
    unittest.main()

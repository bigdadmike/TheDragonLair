"""window.py - the deck's window. The plain half (what the window shows, colours, fonts, the splash bag, the saves)
is tested everywhere. The window itself is opened only where tkinter and a display exist; elsewhere those tests are
SKIPPED and say so."""
import os
import tempfile
import unittest

from bot import Bot
from helpers import DATA
from splithorizon import console, journal, rng, state, window

try:
    import tkinter
    try:
        _probe = tkinter.Tk()
        _probe.destroy()
        DISPLAY = True
    except tkinter.TclError:
        DISPLAY = False
except ImportError:
    tkinter, DISPLAY = None, False

NEON, STRINGS = window.load_look()
SPLASH = window.read_json(os.path.join(DATA, 'splash', 'splash.json'))


class LookTests(unittest.TestCase):
    def test_the_look_is_data_and_it_is_there(self):
        self.assertEqual(sorted(NEON['Decks']), ['Deck1', 'Deck2', 'Deck3'])
        self.assertEqual(len(STRINGS['Screens']), 20)
        self.assertEqual(len(SPLASH['Splashes']), 5)
        for record in SPLASH['Splashes']:
            path = os.path.join(DATA, 'splash', record['File'])
            with open(path, 'rb') as handle:
                self.assertEqual(handle.read(8), b'\x89PNG\r\n\x1a\n', record['File'])

    def test_a_palette_for_each_tier_and_one_red_for_all(self):
        tiers = [window.palette(NEON, tier) for tier in (1, 2, 3)]
        for colors in tiers:
            self.assertTrue({'Back', 'Panel', 'Text', 'Dim', 'Accent', 'Accent2', 'Line', 'Alarm', 'Money'} <= set(colors))
            self.assertTrue(all(len(value) == 7 and value.startswith('#') for value in colors.values()))
        from splithorizon import rig                        # THE RIG (owner 09:33): one look; the tier shifts the accent only
        self.assertEqual((tiers[0]['Text'], tiers[0]['Accent'], tiers[1]['Accent'], tiers[2]['Accent']), (rig.PALETTE['Phosphor'],) + tuple(rig.TIER_ACCENT[t] for t in (1, 2, 3)))
        self.assertEqual(tiers[1]['Alarm'], tiers[2]['Alarm'], 'the alarm red is the same on the working decks')
        self.assertEqual(window.palette(NEON, 9), tiers[2])
        self.assertEqual(window.palette(NEON, 0), tiers[0])
        self.assertEqual(window.palette({}, 2)['Alarm'], rig.PALETTE['Red'], 'no file, the same look, never an error')
        self.assertEqual(window.load_look(os.path.join(DATA, 'no-such-folder')), ({}, {}))

    def test_the_deck_is_monospaced_on_every_machine(self):
        self.assertEqual(window.pick_font(['Arial', 'Consolas', 'Cascadia Mono', 'Courier New'], NEON), 'Cascadia Mono')
        self.assertEqual(window.pick_font(['Arial', 'Courier New', 'Consolas'], NEON), 'Consolas')
        self.assertEqual(window.pick_font(['Arial', 'Courier New'], NEON), 'Courier New')
        self.assertEqual(window.pick_font(['Arial', 'Lucida Console', 'DejaVu Sans Mono'], NEON), 'Lucida Console', 'the look file may add a family')
        self.assertEqual(window.pick_font(['Arial', 'DejaVu Sans Mono'], NEON), 'DejaVu Sans Mono')
        self.assertEqual(window.pick_font(['Arial', 'Times'], NEON), 'TkFixedFont', 'never a proportional face')

    def test_the_words_come_from_the_strings_file(self):
        self.assertEqual((window.screen_title(STRINGS, 'vitals'), window.screen_title(STRINGS, 'ledger'), window.screen_title(STRINGS, 'run')), ('BIOMONITOR', 'LEDGER', 'RUN'))
        self.assertEqual(window.screen_title({}, 'vitals'), 'VITALS')
        self.assertEqual(window.common(STRINGS, 'ConfirmQuit', 'x'), 'Jack out of the deck? Your game is saved first.')
        self.assertEqual(window.common({}, 'ConfirmQuit', 'x'), 'x')


class SplashTests(unittest.TestCase):
    def test_the_first_launch_ever_shows_the_start_one(self):
        record, settings = window.next_splash({}, SPLASH)
        self.assertEqual((record['Id'], settings['last_splash'], sorted(settings['splash_bag'])), ('a', 'a', ['b', 'c', 'd', 'e']))

    def test_each_once_before_any_repeats_and_never_twice_in_a_row(self):
        for way in (lambda n: 0, lambda n: n - 1, lambda n: n // 2, lambda n: min(1, n - 1)):
            settings, shown = {}, []
            for _ in range(25):
                record, settings = window.next_splash(settings, SPLASH, pick=way)
                shown.append(record['Id'])
            for start in range(0, 25, 5):
                self.assertEqual(sorted(shown[start:start + 5]), ['a', 'b', 'c', 'd', 'e'], shown)
            self.assertTrue(all(a != b for a, b in zip(shown, shown[1:])), shown)

    def test_a_settings_file_from_another_day(self):
        record, settings = window.next_splash({'splash_bag': ['zz', 'c'], 'last_splash': 'b', 'skip_splash': False}, SPLASH)
        self.assertEqual((record['Id'], settings['splash_bag'], settings['skip_splash']), ('c', [], False))
        self.assertEqual(window.next_splash({}, {}), (None, {}))
        one = {'Splashes': [{'Id': 'x', 'File': 'x.png'}]}
        self.assertEqual([window.next_splash(s, one)[0]['Id'] for s in ({}, {'last_splash': 'x', 'splash_bag': []})], ['x', 'x'], 'with one picture it repeats')

    def test_settings_and_saves_on_disk(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'deep', 'settings.json')
            self.assertEqual(window.load_settings(path), {})
            window.save_settings(path, {'last_splash': 'b'})
            self.assertEqual(window.load_settings(path), {'last_splash': 'b'})
            with open(path, 'w') as handle:
                handle.write('not json')
            self.assertEqual(window.load_settings(path), {}, 'a broken settings file is a fresh one')
            self.assertEqual(window.list_saves(os.path.join(folder, 'none')), [])
            saves = os.path.join(folder, 'deep')
            rng.init(3)
            runner = state.new_state('Kestrel', 3)
            state.save(runner, window.save_path_for(saves, 'Kestrel'))
            with open(os.path.join(saves, 'junk.json'), 'w') as handle:
                handle.write('{"x": 1}')
            found = window.list_saves(saves)
            self.assertEqual([(s['Handle'], s['Day'], s['Level'], os.path.basename(s['Path'])) for s in found], [('Kestrel', 1, 1, 'kestrel.json')])
            rng.init(4)
            state.save(state.new_state('Avocet', 4), window.save_path_for(saves, 'Avocet'))
            os.utime(window.save_path_for(saves, 'Avocet'), (1000, 1000))
            self.assertEqual([s['Handle'] for s in window.list_saves(saves)], ['Kestrel', 'Avocet'], 'the one played last comes first')
            os.utime(window.save_path_for(saves, 'Kestrel'), (500, 500))
            self.assertEqual([s['Handle'] for s in window.list_saves(saves)], ['Avocet', 'Kestrel'])

    def test_names(self):
        self.assertTrue(all(window.valid_handle(n) for n in ('Kestrel', 'a', 'x_1-2', ' padded ', 'A' * 20)))
        self.assertFalse(any(window.valid_handle(n) for n in ('', 'two words', 'a/b', '..', 'A' * 21, 'naive!')))


class FrameModelTests(unittest.TestCase):
    def test_the_ribbon_follows_gandor(self):
        game, _ = console.start('Kestrel', 7)
        groups = window.ribbon_model(game)
        self.assertEqual([g for g, _ in groups], ['RUN', 'DECK', 'CITY', 'RUNNER', 'SYSTEM'])
        self.assertEqual([[label for label, _, _ in row] for _, row in groups][2], ['Shop', 'Stores', 'Dealers', 'Pawn', 'Fence', 'Undertow', 'Noodles', 'Clinic', 'Market', 'Trade', 'Contracts', 'Stash', 'News', 'Modules'])        # Noodles: the bar (the diehard pass)
        self.assertEqual([label for _, row in groups for label, _, on in row if on], ['News', 'Dossier', 'Life', 'Phone', 'Recap', 'Save', 'Help'])       # the Life, Phone and News windows open any time (owner 14:36, 15:03)
        console.command(game, '2')
        on = [label for _, row in window.ribbon_model(game) for label, _, enabled in row if enabled]
        self.assertNotIn('Scan', on); self.assertNotIn('Jack out', on); self.assertIn('Rest', on); self.assertIn('Board', on)
        console.command(game, '1')
        on = [label for _, row in window.ribbon_model(game, ('scan', 'jackout')) for label, _, enabled in row if enabled]
        self.assertEqual(on, ['Lattice', 'Scan', 'Jack out', 'News', 'Dossier', 'Life', 'Phone', 'Recap', 'Help'])
        for _, row in groups:
            for _, command, _ in row:
                if command.startswith('screen:'):
                    self.assertIn(command[7:], window.SCREEN_VERBS)

    def test_status_bar_and_heat(self):
        game, _ = console.start('Kestrel', 7)
        self.assertEqual(window.status_parts(game), [('day 1  |  act 1  |  level 1 Weefle  |  deck tier 1  |  not saved yet  |  08:00  |  billing in 6 days: 350 due', 'Ink')])
        journal.add_heat(game['State'], 4, 't')
        self.assertEqual(window.status_parts(game, '19:24')[1], ('  |  heat 4 of 20', 'Accent'))
        journal.add_heat(game['State'], 7, 't')
        self.assertEqual(window.status_parts(game)[1][1], 'Alarm')

    def test_what_the_reader_says_after_a_move(self):
        game, lines = console.start('Kestrel', 7)
        from splithorizon import moves
        said = window.spoken_turn(lines, moves.moves(game))
        self.assertIn('Pick one, 1 to 2.', said)
        self.assertTrue(said.endswith('You can: one, Ask Synergy what it is. Two, Ignore the window. Check the board.'))
        self.assertNotIn('Type the number', said)
        lines = console.command(game, '2') + console.command(game, 'board')
        said = window.spoken_turn(lines, moves.moves(game))
        self.assertIn('You can: one, Delta Pawn and Loan (tier 1, pays 300, story, ', said)


class ModelTests(unittest.TestCase):
    def setUp(self):
        self.game, _ = console.start('Kestrel', 7)

    def test_the_colour_of_a_line(self):
        cases = {'sYn3rgy> Filed.': 'companion', 'MARROW> Sit. Eat.': 'voice', '---- ACT 1 ----': 'head', '** A knock.': 'head',
                 'TRACED. You pulled the plug with nothing.': 'alarm', 'Moved to n3. Oil Lamp saw you: alarm +3.': 'alarm', 'WHITE LIGHT. A CEILING.': 'alarm',
                 'JOB DONE. Payout 300, data sold for 0.': 'money', 'ACHIEVEMENT  Ghost: x': 'money', 'LEVEL 2: Weefle.': 'money',
                 '> Take the chip.': 'dim', '  day   3  job    +300  =    700   x': 'dim', 'day 2: Tide pumps failed.': 'dim', '(autosaved)': 'dim',
                 '! blocked by Clay Tile': 'refused', '? unknown command: x  (type help)': 'refused', 'You are in n1 (Gateway), access guest. no ICE': 'text',
                 '  1. Delta Pawn and Loan': 'text', '': 'text', 'Heat is now 3.': 'text'}
        for line, tag in cases.items():
            self.assertEqual(window.line_tag(line), tag, line)

    def test_what_is_in_front_and_what_can_be_clicked(self):
        game = self.game
        self.assertEqual((window.program_name(game), window.choice_count(game), window.buttons(game)), ('comm', 2, ['1', '2']))
        console.command(game, '2')
        self.assertEqual((window.program_name(game), window.choice_count(game)), ('board', 0))
        self.assertEqual(window.buttons(game), list(window.BOARD_BUTTONS))
        for word in window.BOARD_BUTTONS:
            probe, _ = console.start('probe', 7)
            console.command(probe, '2')
            self.assertFalse(console.command(probe, word)[0].startswith('? unknown'), word)
        console.command(game, '1')
        self.assertEqual((window.program_name(game), window.buttons(game)), ('run', list(window.RUN_BUTTONS)))
        for word in window.RUN_BUTTONS:
            self.assertFalse(console.command(game, word)[0].startswith('? unknown'), word)
        events = dict(game['Content'], Events=[{'Id': 'ev-t', 'Text': 't', 'Weight': 1, 'Cond': '', 'Choices': [{'Text': 'a'}, {'Text': 'b'}, {'Text': 'c'}]}])
        waiting = console.new_game(state.new_state('ev', 7), events)
        waiting['State']['PendingEvent'] = 'ev-t'
        self.assertEqual((window.choice_count(waiting), window.buttons(waiting)), (3, ['1', '2', '3']))

    def test_the_panel_is_read_from_the_state_and_the_journal(self):
        game = self.game
        s = game['State']
        console.command(game, '2')
        model = window.panel_model(game)
        self.assertEqual((model['Title'], model['Sub']), ('sYn3rgy> board - Kestrel', 'level 1  Weefle   act 1   day 1   deck: tier 1'))
        self.assertEqual((model['Money'], model['Cover'], model['Loaded'], model['Run']), ([('credits', 400)], 'cover none', ['RustKey', 'TideGauge'], None))
        self.assertEqual([(b['Label'], b['Value'], b['Max'], b['Text']) for b in model['Vitals']], [('heat', 0, 20, '0 of 20'), ('humanity', 100, 100, '100'), ('satisfied', 45, 100, '45 getting by')])
        self.assertEqual([(b['Label'], b['Value'], b['Max'], b['Text']) for b in model['Deck']], [('memory', 3, 4, '3 of 4'), ('integrity', 5, 10, '5')])
        self.assertEqual(len(model['Standing']), 8)
        self.assertEqual(model['Standing'][0], {'Name': 'Aurelian Compute', 'Value': 0, 'Rank': 'Unknown', 'Why': ''})
        self.assertTrue(model['Edge'].startswith('day 1: '))
        journal.add_debt(s, 300, 'test'); journal.add_heat(s, 7, 'test')
        journal.add_standing(s, 'commons', 12, 'you carried the late fee yourself')
        model = window.panel_model(game)
        self.assertEqual(model['Money'], [('credits', 400), ('debt', 300)])
        commons = next(row for row in model['Standing'] if row['Name'] == 'The Commons')
        self.assertEqual(commons, {'Name': 'The Commons', 'Value': 12, 'Rank': 'Known', 'Why': 'day 1  +12  you carried the late fee yourself'})
        rival = [row for row in model['Standing'] if row['Why'] and row['Name'] != 'The Commons']
        self.assertEqual(len(rival), 1, 'the rival that paid for it shows its line too')
        journal.add_standing(s, 'washline', 3, 'a'); journal.add_standing(s, 'aurelian', 3, 'b')
        self.assertEqual(len([row for row in window.panel_model(game)['Standing'] if row['Why']]), 2, 'only the two newest lines are shown')

    def test_in_a_run_the_panel_shows_the_run(self):
        game = self.game
        console.command(game, '2'); console.command(game, '1'); console.command(game, 'ls')
        run = window.panel_model(game)['Run']
        self.assertEqual((run['Name'], run['Where']), ('Delta Pawn and Loan', 'n1  Gateway'))
        self.assertEqual([(b['Label'], b['Text'], b['Color']) for b in run['Bars']], [('trace', '2 of 50', 'Accent2'), ('alarm', '0 of 10', 'Alarm'), ('deck', '5 of 5', 'Accent2')])
        game['Run']['TraceMax'], game['Run']['Ticks'] = 40, 30
        self.assertEqual(window.panel_model(game)['Run']['Bars'][0]['Color'], 'Alarm', 'three quarters traced is an alarm')
        game['Run']['Ticks'] = 29
        self.assertEqual(window.panel_model(game)['Run']['Bars'][0]['Color'], 'Accent2')


@unittest.skipUnless(DISPLAY, 'SKIPPED: no tkinter or no display here, so the window was NOT opened by this run')
class WindowTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.root = tkinter.Tk()
        self.asked = []
        self.said, self.stopped = [], []
        self.app = window.App(self.root, tkinter, saves_folder=self.folder.name, confirm=lambda question: self.asked.append(question) or True,
                              speaker=lambda text: self.said.append(text) or len(self.said), stopper=self.stopped.append)
        self.app.tutorial_pick = False                     # these tests play the story; FIRST LIGHT has its own (test_tutorial_module)

    def tearDown(self):
        try:
            self.root.destroy()
        except tkinter.TclError:
            pass
        self.folder.cleanup()

    def log_text(self):
        return self.app.log.get('1.0', 'end')

    def test_splash_boot_new_runner_a_job_and_closing_saves(self):
        app, root = self.app, self.root
        app.start()
        root.update()
        self.assertIsNotNone(app.image, 'a splash picture is up')
        self.assertEqual(window.load_settings(app.settings_path)['last_splash'], 'a')
        app._leave_splash()
        root.update()
        app.new_runner('two words')
        self.assertIn('That name will not do', app.boot_note.cget('text'))
        self.assertIsNone(app.game)
        app.new_runner('Kestrel', seed=7)
        root.update()
        self.assertEqual(app.title_text, 'sYn3rgy> comm - Kestrel')
        self.assertIn('SYSOP.EXE, pid 1, uptime 21,477 days.', self.log_text())
        self.assertEqual([w.cget('text') for w in app.move_buttons()], ['1. Ask sYn3rgy what it is.', '2. Ignore the window. Check the board.'])
        self.assertIn('You can: one, Ask Synergy what it is. Two, Ignore the window.', self.said[-1], 'the scene is read aloud with its choices')
        self.assertNotIn('sYn3rgy', self.said[-1])
        app.send('2')
        app.send('board')
        self.assertEqual(app.prompt.cget('text'), 'board>')
        self.assertIn('board> board', self.log_text(), 'what was typed is echoed')
        labels = [w.move['Label'] for w in app.move_buttons()]
        self.assertTrue(labels[0].startswith('Take job 1: Delta Pawn and Loan'), labels)
        self.assertEqual(labels[-1], 'Rest a day (heat -1, humanity +1)')
        Bot(app.game)                                     # the window and the bot drive the same game object
        root.update()
        app.move_buttons()[0].event_generate('<Button-1>')
        root.update()
        self.assertEqual((app.title_text, app.prompt.cget('text')), ('sYn3rgy> run - Kestrel', 'Kestrel@n1>'), 'a click took the job')
        self.assertTrue(self.stopped, 'acting stops the reader')
        self.assertFalse(app.plates['Board'], 'the board plate is grey in a run')
        self.assertTrue(app.plates['Jack out'])
        self.assertTrue(app.panel.find_all(), 'the panel is drawn')
        app.send('exit')
        self.assertEqual(app.game['State']['Day'], 2)
        app.entry.insert(0, 'ignored'); app._recall(-1)
        self.assertEqual(app.entry.get(), 'exit', 'the up key brings back the last line')
        self.assertEqual(app.log.tag_names('1.0'), ('text',))
        self.assertEqual([str(x) for x in app.log.tk.splitlist(app.log.cget('font'))], [str(x) for x in app.crt(12)], 'the phosphor font at text size 12 (THE RIG)')   # SH-76: Tk's own list split, so '{DejaVu Sans Mono} 12' reads as two
        app.send('rest')
        app.close()
        self.assertEqual(self.asked, ['Jack out of the deck? Your game is saved first.'])
        saved = window.list_saves(self.folder.name)
        self.assertEqual([(s['Handle'], s['Day']) for s in saved], [('Kestrel', 3)], 'closing saved the day of rest')

    def test_a_click_on_a_face_picks_it(self):
        app, root = self.app, self.root
        app.show_boot()
        root.update()
        cv = app.portrait_canvas
        x0, y0, x1, y1 = cv.bbox('face-5')
        cv.event_generate('<Button-1>', x=(x0 + x1) // 2, y=(y0 + y1) // 2)        # the frame on top must not swallow it
        root.update()
        self.assertEqual(app.portrait_pick, 5)

    def test_with_saves_new_game_is_its_own_screen(self):
        app, root = self.app, self.root
        app.settings['skip_splash'] = True
        app.start()
        app.new_runner('Kept', seed=4)
        app.send('save')
        app.show_boot()
        root.update()
        self.assertTrue(app.new_game_button.winfo_exists())
        self.assertFalse(app.portrait_canvas.winfo_exists() if hasattr(app, 'portrait_canvas') else False)
        app.new_game_button.event_generate('<Button-1>')
        root.update()
        self.assertTrue(app.portrait_canvas.winfo_exists(), 'the new-runner page')
        self.assertTrue(app.name.winfo_exists())

    def test_delete_a_runner_and_an_old_save(self):
        app, root = self.app, self.root
        app.settings['skip_splash'] = True
        app.start()
        app.new_runner('Gone', seed=4)
        app.send('save')
        with open(os.path.join(self.folder.name, 'ancient.json'), 'w') as handle:
            handle.write('{"SaveVersion": 1, "Handle": "Ancient"}')
        listed = window.list_saves(self.folder.name, include_broken=True)
        self.assertEqual([(x['Handle'], bool(x.get('Broken'))) for x in listed], [('Gone', False), ('Ancient', True)])
        app.show_boot()
        root.update()
        for saved in listed:
            app.delete_runner(saved)
        self.assertEqual(window.list_saves(self.folder.name, include_broken=True), [])
        self.assertEqual(len(os.listdir(os.path.join(self.folder.name, '_deleted'))), 2, 'moved, not thrown away')
        self.assertEqual(len(self.asked), 2, 'it asks first')

    def test_continue_a_saved_runner_and_quit_by_word(self):
        app, root = self.app, self.root
        app.settings['skip_splash'] = True
        app.start()
        app.new_runner('Osprey', seed=11)
        app.send('2'); app.send('rest'); app.send('save')
        self.assertIn('Saved to ', self.log_text())
        app.show_boot()
        root.update()
        app.new_runner('Osprey')
        self.assertIn('saved already', app.boot_note.cget('text'))
        app.continue_runner(window.save_path_for(self.folder.name, 'Osprey'))
        self.assertIn('Loaded Osprey, day 2.', self.log_text())
        app.send('quit')
        self.assertEqual(self.asked, [], 'typing quit is the answer already')
        with open(os.path.join(self.folder.name, 'broken.json'), 'w') as handle:
            handle.write('{"SaveVersion": 3}')
        self.assertEqual(len(window.list_saves(self.folder.name)), 1, 'a broken save is not offered')

    def test_click_only_through_a_run_with_the_keypad(self):
        app, root = self.app, self.root
        app.settings['skip_splash'] = True
        app.start()
        app.new_runner('Wren', seed=7)
        app.game['State']['Puzzles'] = 'code'          # the keypad is the code handshake's
        click = lambda label: root.update() or next(w for w in app.move_buttons() if getattr(w, 'move', {}).get('Label', '').startswith(label)).event_generate('<Button-1>')
        click('2.'); root.update()
        click('Take job 1:'); root.update()
        click('Run RustKey on n2'); root.update()
        run = app.game['Run']
        self.assertIsNotNone(run['Puzzle'], 'a handshake is open')
        self.assertIn('guesses left', app.strip_title.cget('text'))
        for digit in run['Puzzle']['Code']:
            app.keys[digit].event_generate('<Button-1>'); root.update()
        app.keys['send guess'].event_generate('<Button-1>'); root.update()
        self.assertIsNone(run['Puzzle'])
        self.assertIn('HANDSHAKE ACCEPTED', self.log_text())
        click('Connect to n2'); root.update()
        self.assertEqual(run['Position'], 'n2')
        self.asked.clear()
        click('Jack out'); root.update()
        self.assertEqual(self.asked, ['The objective is not done. Jack out anyway?'])
        self.assertIsNone(app.game['Run'])
        self.assertEqual(app.entry.get(), '', 'nothing was typed')

    def test_ribbon_screens_menus_and_the_reader_switch(self):
        app, root = self.app, self.root
        app.settings['skip_splash'] = True
        app.start()
        app.new_runner('Finch', seed=7)
        self.assertEqual({k for k, v in app.plates.items() if v}, {'Recap', 'Save', 'Help', 'Life', 'Phone', 'News', 'Dossier'}, 'while a scene waits only Save, Help, the recap and the Life, Phone and News windows work')
        app.do('2')
        app.game['State']['Credits'] = 5000
        app.do('screen:shop'); root.update()
        self.assertTrue(any(w.cget('text').startswith('Buy ') for w in app.move_buttons()))
        self.assertEqual(app.move_buttons()[-1].cget('text'), 'Back to the board')
        app.do('screen:insure'); root.update()
        before = len(self.asked)
        app.move_buttons()[0].event_generate('<Button-1>')
        self.assertEqual(app.game['State']['Insurance'], 'basic')
        app.do('board')
        self.assertTrue(app.move_buttons()[0].cget('text').startswith('1  Take job 1'), 'number keys: the button shows its key')
        self.assertEqual(sorted(app.menus), ['City', 'Deck', 'File', 'Help', 'Run', 'Runner', 'Settings', 'View'])
        self.assertTrue(app.plates['Crew'], 'the crew screen is on the ribbon (roadmap phase 1)')
        app.menus['City'].event_generate('<<MenuSelect>>')
        app.show_tab('CITY'); root.update()
        self.assertEqual(app.tab, 'CITY')
        self.assertIn('postcommand', str(app.menus['City'].configure().get('postcommand', '')))
        app.do('screen:skills')
        self.assertEqual(app.tab, 'RUNNER', 'opening a screen shows its tab')
        recap = app.log.get('1.0', 'end')
        app.do('recap')                                   # owner 13:07: the Recap plate opens the recap screen
        self.assertTrue(app.recap_view.winfo_exists())
        app.recap_view.close_bay()
        root.update()
        count = len(self.said)
        app.read_var.set(False); app._read_toggled()
        app.do('feed')
        self.assertEqual(len(self.said), count, 'read aloud off: nothing spoken')
        self.assertFalse(window.load_settings(app.settings_path)['read_aloud'])
        app.read_again()
        self.assertEqual(len(self.said), count + 1, 'F5 reads again even with read aloud off')
        self.assertIn('read aloud: off', app.status_voice.cget('text'))
        journal.add_heat(app.game['State'], 12, 'test'); app.refresh()
        self.assertEqual(app.status_heat.cget('text'), '  |  heat 12 of 20')

    def test_the_boot_screen_picks_a_background(self):
        app = self.app
        app.settings['skip_splash'] = True
        app.start()
        self.assertEqual(app.background, 'wash')
        app.pick_background('tinker')
        self.assertIn('salvage stall', app.background_line.cget('text'))
        app.new_runner('Tinker', seed=7)
        self.assertIn('bg-tinker', app.game['State']['Flags'])

    def test_the_picture_strip_and_the_map_pins(self):
        app, root = self.app, self.root
        app.settings['skip_splash'] = True
        app.start()
        app.new_runner('Pins', seed=7)
        root.update()
        self.assertEqual(window.picture_model(app.game, app.art)['File'], 'capsule.png', 'the first scene shows the capsule hotel')
        app.do('2'); app.do('board'); root.update()
        model = window.picture_model(app.game, app.art)
        self.assertEqual(model['File'], 'meridian.png')
        self.assertEqual(sorted(app.pins), [p['Number'] for p in model['Pins']])
        app.picture.tag_bind('pin-1', '<Button-1>')
        app.do(app.pins[1]); root.update()
        self.assertIsNotNone(app.game['Run'], 'a pin takes the job like its line does')
        self.assertEqual(window.picture_model(app.game, app.art)['File'], 'lattice.png')
        app.picture_var.set(False); app._pictures_toggled()
        self.assertFalse(window.load_settings(app.settings_path)['pictures'])

    def test_every_scene_has_a_picture_on_disk(self):
        art = window.read_json(os.path.join(console.DATA, 'art', 'art.json'), {})
        story_ids = {s['Id'] for s in console.load_content()['Story']}
        self.assertEqual(set(art['Scenes']), story_ids)
        for name in set(art['Scenes'].values()) | {art['Run'], art['Board']}:
            self.assertTrue(os.path.isfile(os.path.join(console.DATA, 'art', name + '.png')), name)

    def test_hardcore_the_clock_runs_and_the_bar_has_a_face(self):
        app, root = self.app, self.root
        app.settings['skip_splash'] = True
        app.start()
        app.new_runner('Hard', seed=7)
        app.do('2'); app.do('board'); app.do('1')
        run = app.game['Run']
        ticks = run['Ticks']
        app.hardcore_var.set(True); app._hardcore_toggled()
        app.last_move -= app.HARDCORE_SECONDS + 1
        app._clock()
        self.assertEqual(run['Ticks'], ticks + 1, 'idle in hardcore: a tick passes by itself')
        self.assertIn('HARDCORE', app.status_voice.cget('text'))
        app._clock()
        self.assertEqual(run['Ticks'], ticks + 1, 'and the clock waits again after a move')
        app.hardcore_var.set(False); app._hardcore_toggled()

    def test_the_log_is_trimmed(self):
        app = self.app
        app.settings['skip_splash'] = True
        app.start()
        app.new_runner('Trim', seed=7)
        app.print_lines(['line %d' % n for n in range(window.LOG_KEEP + 500)])
        kept = int(app.log.index('end-1c').split('.')[0])
        self.assertLessEqual(kept, window.LOG_KEEP + 1)
        self.assertIn('line %d' % (window.LOG_KEEP + 499), app.log.get('1.0', 'end'))
        self.assertNotIn('line 10\n', app.log.get('1.0', 'end'))

    def test_the_face_is_monospaced(self):
        import tkinter.font as tkfont
        face = tkfont.Font(root=self.root, family=self.app.family, size=12)
        self.assertEqual(face.measure('iiiiii'), face.measure('MMMMMM'))


if __name__ == '__main__':
    unittest.main()


class TypedScreenTests(unittest.TestCase):
    """Typing a screen's verb (bar, crew, shop) opens the same screen a ribbon click does."""
    def test_typing_bar_opens_the_noodle_stand(self):
        import tkinter, tempfile
        from splithorizon import window, console
        from bot import Bot
        try:
            root = tkinter.Tk()
        except tkinter.TclError:
            self.skipTest('no display')
        try:
            app = window.App(root, tkinter, saves_folder=tempfile.mkdtemp(), confirm=lambda q: True, speaker=lambda t: None, stopper=lambda j: None)
            game, lines = console.start('Typist', 7)
            Bot(game).answer_pending()
            app.show_deck(game, lines)
            app.send('bar')
            self.assertEqual(app.screen, 'bar')
            app.send('board')
            self.assertEqual(app.screen, '')
        finally:
            root.destroy()


class SoundControlTests(unittest.TestCase):
    """Owner 2026-11-25 14:00: a button that turns the sound off (not the reading), and an ambient volume control."""
    def test_the_sound_button_and_the_ambient_slider(self):
        import tkinter, tempfile
        from splithorizon import window, console, sound
        from bot import Bot
        try:
            root = tkinter.Tk()
        except tkinter.TclError:
            self.skipTest('no display')
        try:
            folder = tempfile.mkdtemp()
            app = window.App(root, tkinter, settings_path=os.path.join(folder, 'settings.json'), saves_folder=folder, confirm=lambda q: True, speaker=lambda t: None, stopper=lambda j: None)
            game, lines = console.start('Listener', 7)
            Bot(game).answer_pending()
            app.show_deck(game, lines)
            reading = bool(app.read_var.get())
            app._sound_button()
            self.assertFalse(app.sound_var.get())
            self.assertIn('OFF', app.status_sound.cget('text'))
            self.assertEqual(bool(app.read_var.get()), reading, 'the reading voice is its own switch')
            app._sound_button()
            app._ambient_changed('40')
            app._ambient_changed('25')                 # a drag: only where it stops is played and saved
            self.assertEqual(app.settings['ambient'], 25)
            app._ambient_settled()
            self.assertEqual(sound._LOOP['Volume'], 25)
        finally:
            root.destroy()

    def test_a_quieter_ambience_is_a_scaled_copy(self):
        import array, wave
        from splithorizon import sound, console
        folder = os.path.join(console.DATA, 'sound')
        quiet = sound.scaled(folder, 'rain', 20)
        self.assertNotEqual(quiet, os.path.join(folder, 'rain.wav'))
        with wave.open(os.path.join(folder, 'rain.wav')) as a, wave.open(quiet) as b:
            loud = max(abs(x) for x in array.array('h', a.readframes(a.getnframes())))
            soft = max(abs(x) for x in array.array('h', b.readframes(b.getnframes())))
        self.assertLessEqual(soft, loud * 21 // 100)


class PiperTests(unittest.TestCase):
    """Owner 2026-11-25 14:00: the Piper female voice (the Card Shop's 'Piper lady')."""
    def test_the_female_voice_is_the_default_and_windows_can_still_be_picked(self):
        import tempfile
        from splithorizon import speech
        folder = tempfile.mkdtemp()
        os.makedirs(os.path.join(folder, 'voices'))
        for name in ('piper.exe', 'piper', 'voices/en-gb-alan-low.onnx', 'voices/en-gb-southern_english_female-low.onnx'):
            open(os.path.join(folder, name), 'w').close()
        labels = [label for label, _ in speech.piper_voices(folder)]
        self.assertIn('Piper: Southern English Female (en-GB)', labels)
        self.assertTrue(speech.piper_model('', folder).endswith('southern_english_female-low.onnx'))
        self.assertIsNone(speech.piper_model('windows', folder))
        self.assertTrue(speech.piper_model('Piper: Alan (en-GB)', folder).endswith('alan-low.onnx'))


class JobDetailsAndTutorialTests(unittest.TestCase):
    """Owner 2026-11-25 14:19: chrome choice buttons, a hover and a details window for jobs, who issues a job and what
    it does to you, City rep for the city's work, a tutorial."""
    def test_details_name_the_client_the_target_and_the_risks(self):
        from splithorizon import briefing, jobs
        from test_crew import board_game
        game = board_game(act=2)
        job = next(j for j in jobs.board(game) if j.get('Generated'))
        model = briefing.details(game, job)
        labels = [label for label, _ in model['Lines']]
        for wanted in ('Issued by', 'Target', 'Pay', 'Standing if done', 'Reputation if done', 'Risks', 'Overall risk'):
            self.assertIn(wanted, labels)
        self.assertIn(model['Risk'], ('low', 'moderate', 'high', 'very high'))
        self.assertTrue(console.command(game, 'details 1')[0].startswith('JOB 1: '))

    def test_a_done_job_pleases_the_client(self):
        from splithorizon import briefing, factions
        from test_crew import board_game
        game = board_game(act=2)
        state = game['State']
        job = {'Name': 'x', 'Faction': 'corvid', 'Tier': 2}
        client = briefing.client_of(job)
        self.assertEqual(client, factions.rival_of('corvid'))
        before = state['Standing'][client]
        briefing.client_paid(state, game['Content'], job)
        self.assertEqual(state['Standing'][client], before + 4)

    def test_the_citys_work_earns_city_rep(self):
        from test_crew import board_game
        game = board_game(act=2)
        console.command(game, 'work')
        self.assertEqual(game['State']['Rep']['City'], 2)

    def test_the_tutorial_coach_speaks_once_at_each_moment(self):
        from bot import Bot
        game, _ = console.start('Learner', 7)
        Bot(game).answer_pending()
        game['State']['Tutor'] = True
        lines = console.command(game, 'board')
        self.assertTrue(any(l.startswith('TUTOR> This is the board') for l in lines), lines)
        self.assertFalse(any(l.startswith('TUTOR> This is the board') for l in console.command(game, 'board')), 'once')
        lines = console.command(game, '1')
        self.assertTrue(any('TRACE is a clock' in l for l in lines), lines)
        self.assertEqual(console.command(game, 'tutorial off'), ['Tutorial off.'])
        self.assertEqual(console.command(game, 'help tutorial')[0], 'TUTORIAL: YOUR FIRST RUN, STEP BY STEP')

    def test_choices_are_chrome_buttons_and_jobs_have_details(self):
        import tkinter, tempfile
        from splithorizon import window
        from test_crew import board_game
        try:
            root = tkinter.Tk()
        except tkinter.TclError:
            self.skipTest('no display')
        try:
            app = window.App(root, tkinter, saves_folder=tempfile.mkdtemp(), confirm=lambda q: True, speaker=lambda t: None, stopper=lambda j: None)
            game = board_game(act=2)
            app.show_deck(game, ['x'])
            root.update()
            buttons = app.move_buttons()
            self.assertEqual((buttons[0].cget('bg').upper(), buttons[0].cget('fg').upper()), (window.CHROME['Face'].upper(), window.CHROME['Ink'].upper()))
            win = app.job_details(1)
            self.assertIsNotNone(win)
            win.destroy()
        finally:
            root.destroy()


class FooterTests(unittest.TestCase):
    """Owner 2026-11-25 15:08: date and time in the footer, and quick-see info like money."""
    def test_the_footer_has_the_date_the_time_and_the_money(self):
        game, _ = console.start('Kestrel', 7)
        shown = {key: text for key, text, _ in window.footer_model(game)}
        self.assertEqual(shown['date'], 'Mon  day 1')
        self.assertEqual(shown['time'], '08:00')
        self.assertEqual(shown['money'], '400 cr')
        self.assertTrue(shown['billing'].startswith('billing Sun: '))
        self.assertIn('owe', shown, 'the deck is owed to Marrow from day 1')
        game['State']['Day'] = 7
        self.assertTrue(dict((k, t) for k, t, _ in window.footer_model(game))['billing'].startswith('BILLING TODAY'))


class ChronosAndSettingsTests(unittest.TestCase):
    """Owner 2026-11-25 15:09: Chronos runs the city's time in the background; and the approved nice-to-haves:
    a settings window, quicksave and slots, a note when a text arrives."""
    def test_chronos_moves_the_clock_delivers_texts_and_turns_the_day(self):
        from splithorizon import chronos, pulse
        from bot import Bot
        game, _ = console.start('Clock', 7)
        Bot(game).answer_pending()
        state = game['State']
        day = state['Day']
        texts = len(state.get('Phone', []))
        for _ in range(16):
            chronos.advance(game)
            if state['PendingEvent'] or state['Pending']:
                Bot(game).answer_pending()
        self.assertEqual(state['Day'], day + 1, 'sixteen hours from 08:00 is midnight')
        for _ in range(14):                                # the new day's texts come through the day
            chronos.advance(game)
            if state['PendingEvent'] or state['Pending']:
                Bot(game).answer_pending()
        self.assertGreater(len(state.get('Phone', [])), texts)

    def test_chronos_waits_for_a_run(self):
        from splithorizon import chronos
        from bot import Bot
        game, _ = console.start('Clock', 7)
        bot = Bot(game)
        bot.answer_pending()
        bot.say(str(bot.pick_job()))
        if game['Run'] is None:
            self.skipTest('no run')
        hour = game['State'].get('Hour', 8)
        self.assertEqual(chronos.advance(game), [])
        self.assertEqual(game['State'].get('Hour', 8), hour)

    def test_quicksave_quickload_and_settings(self):
        import tkinter, tempfile
        try:
            root = tkinter.Tk()
        except tkinter.TclError:
            self.skipTest('no display')
        try:
            folder = tempfile.mkdtemp()
            app = window.App(root, tkinter, settings_path=os.path.join(folder, 'settings.json'), saves_folder=folder, confirm=lambda q: True, speaker=lambda t: None, stopper=lambda j: None)
            app.settings['skip_splash'] = True
            app.new_runner('Quick', seed=7)
            from bot import Bot
            Bot(app.game).answer_pending()
            credits = app.game['State']['Credits']
            self.assertTrue(os.path.isfile(app.quicksave()))
            app.game['State']['Credits'] = 1
            app.quickload()
            self.assertEqual(app.game['State']['Credits'], credits)
            win = app.settings_window()
            self.assertIsNotNone(win)
            win.destroy()
            slot = app.save_slot()
            self.assertTrue(os.path.isfile(slot))
            self.assertGreaterEqual(len(window.list_saves(folder)), 2, 'the copy is a slot on the boot screen')
        finally:
            root.destroy()


class OneVoiceTests(unittest.TestCase):
    """Owner 2026-11-25 15:52: opening Details while the board was read made two voices talk over each other."""
    def test_a_new_reading_stops_the_last_one(self):
        import tkinter, tempfile
        from test_crew import board_game
        try:
            root = tkinter.Tk()
        except tkinter.TclError:
            self.skipTest('no display')
        try:
            stopped, said = [], []
            app = window.App(root, tkinter, saves_folder=tempfile.mkdtemp(), confirm=lambda q: True,
                             speaker=lambda t: said.append(t) or ('job', len(said)), stopper=lambda j: stopped.append(j))
            game = board_game(act=2)
            app.show_deck(game, ['x'])
            app.read_var.set(True)
            app.read(['The board.'])
            first = app.voice_job
            app.job_details(1)
            self.assertIn(first, stopped, 'the board reading was stopped before Details spoke')
            self.assertEqual(len([j for j in [app.voice_job] if j is not None]), 1)
        finally:
            root.destroy()


class OptimizationPassTests(unittest.TestCase):
    """Owner 16:12: the window went Not Responding. The game's work runs off the Tk thread, sound and voice in their own
    process, a freeze leaves a note."""

    def test_folding_a_burst_of_audio_keeps_the_last_loop_and_voice(self):
        from splithorizon import audio
        out = audio._fold([('loop', 'f', 'rain', True, 10), ('effect', 'f', 'click', True), ('loop', 'f', 'rain', True, 30),
                           ('speak', 'one', '', 0), ('speak', 'two', '', 0)])
        self.assertEqual(out[0], ('quiet',))
        self.assertIn(('effect', 'f', 'click', True), out)
        self.assertEqual([m for m in out if m[0] == 'loop'], [('loop', 'f', 'rain', True, 30)])
        self.assertEqual([m for m in out if m[0] == 'speak'], [('speak', 'two', '', 0)])

    def test_the_threaded_window_answers_while_the_game_works(self):
        import threading
        import time as _time
        root = tkinter.Tk()
        try:
            app = window.App(root, tkinter, saves_folder=tempfile.mkdtemp(), confirm=lambda q: True, speaker=lambda t: None, stopper=lambda j: None,
                             threaded=True)
            game, lines = console.start('Worker', 7)
            Bot(game).answer_pending()
            app.show_deck(game, lines)
            real = console.command
            seen = {}

            def slow(g, line):
                seen['thread'] = threading.current_thread().name
                _time.sleep(0.3)
                return real(g, line)
            console.command = slow
            try:
                app.send('board')
                self.assertIsNotNone(app.busy, 'the move is in hand')
                self.assertIsNone(app.send('rest'), 'a second move waits its turn')
                ticks = 0
                end = _time.time() + 5
                while app.busy is not None and _time.time() < end:
                    root.update()
                    ticks += 1
                    _time.sleep(0.01)
            finally:
                console.command = real
            self.assertIsNone(app.busy)
            self.assertTrue(seen['thread'].startswith('SplitHorizonGame'))
            self.assertGreater(ticks, 5, 'Tk kept running while the game worked')
            self.assertIn('board', app.log.get('1.0', 'end'))
            app.worker.shutdown(wait=True)
        finally:
            root.destroy()

    def test_a_failing_move_leaves_a_crash_note_and_the_window(self):
        from splithorizon import diagnostics
        folder = tempfile.mkdtemp()
        root = tkinter.Tk()
        try:
            app = window.App(root, tkinter, saves_folder=folder, confirm=lambda q: True, speaker=lambda t: None, stopper=lambda j: None)
            app.diag = diagnostics.Diagnostics(folder, 'test', app.history)
            game, lines = console.start('Breaker', 7)
            Bot(game).answer_pending()
            app.show_deck(game, lines)
            real = console.command
            console.command = lambda g, line: 1 / 0
            try:
                app.send('board')
            finally:
                console.command = real
            self.assertIn('Something went wrong', app.log.get('1.0', 'end'))
            self.assertTrue(app.diag.written and 'ZeroDivisionError' in open(app.diag.written[0], encoding='utf-8').read())
        finally:
            root.destroy()

    def test_the_watchdog_writes_every_thread_when_the_beat_stops(self):
        from splithorizon import diagnostics
        import time as _time
        d = diagnostics.Diagnostics(tempfile.mkdtemp(), 'test', ['board'])
        d.beat = _time.monotonic() - 10
        d.thread = __import__('threading').Thread(target=d._watch, daemon=True)
        d.thread.start()
        end = _time.time() + 3
        while not d.written and _time.time() < end:
            _time.sleep(0.05)
        d.stop()
        text = open(d.written[0], encoding='utf-8').read()
        self.assertIn('has not answered', text)
        self.assertIn('Last commands: board', text)
        self.assertIn('_watch', text)

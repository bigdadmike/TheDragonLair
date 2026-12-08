"""THE RIG (owner 2026-11-26 09:33): one look - plates, the metal scrollbar, screens inside the frame, bundled fonts."""
import os
import tempfile
import unittest

import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from splithorizon import rig, window

try:
    import tkinter
    tkinter.Tk().destroy()
    TK = True
except Exception:
    TK = False

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data')


class FontTests(unittest.TestCase):
    def test_the_fonts_and_their_licences_ship(self):
        for name in rig.FONT_FILES:
            self.assertTrue(os.path.isfile(os.path.join(DATA, 'fonts', name)), name)
        self.assertTrue(any(f.startswith('OFL') for f in os.listdir(os.path.join(DATA, 'fonts'))))
        self.assertEqual(rig.register_fonts(DATA) if os.name != 'nt' else 0, 0, 'off Windows nothing is loaded, and nothing breaks')


@unittest.skipUnless(TK, 'no display')
class LookTests(unittest.TestCase):
    def setUp(self):
        self.root = tkinter.Tk()

    def tearDown(self):
        self.root.destroy()

    def test_plates_in_every_state(self):
        for state in rig.STATES:
            image = rig.plate(tkinter, self.root, 120, 36, state)
            self.assertEqual((image.width(), image.height()), (120, 36))
        kit = rig.Kit(tkinter, self.root)
        self.assertIs(kit.plate(117, 30), kit.plate(120, 30), 'widths round up to 8: one picture')

    def test_the_scrollbar_drives_a_widget(self):
        text = tkinter.Text(self.root, height=5)
        text.insert('end', '\n'.join(str(i) for i in range(200)))
        bar = rig.RigScrollbar(tkinter, self.root, command=text.yview)
        text.configure(yscrollcommand=bar.set)
        bar.pack(side='right', fill='y')
        text.pack()
        self.root.update()
        bar.command('moveto', 0.5)
        self.root.update()
        self.assertGreater(bar.first, 0.3)

    def test_screens_open_inside_the_frame(self):
        app = window.App(self.root, tkinter, saves_folder=tempfile.mkdtemp(), confirm=lambda q: True, speaker=lambda t: None, stopper=lambda j: None)
        self.assertIsInstance(rig.make_bay(app, 'X'), tkinter.Toplevel, 'no frame yet: a window')
        from test_crew import board_game
        app.show_deck(board_game(act=2), ['x'])
        self.root.update()
        view = app.dossier_window()
        self.assertNotIsInstance(view.win, tkinter.Toplevel)
        self.assertEqual(len(app.bays), 1)
        app.close_top_bay()
        self.root.update()
        self.assertFalse(view.alive())
        app.settings['separate_windows'] = True
        self.assertIsInstance(app.dossier_window().win, tkinter.Toplevel, 'the setting brings windows back')


if __name__ == '__main__':
    unittest.main()


class CatalogueTests(unittest.TestCase):
    def test_every_kind_lists_with_reasons(self):
        from splithorizon import catalogue, console
        from bot import Bot
        game, _ = console.start('cat', 3)
        Bot(game).answer_pending()
        for kind in ('shop', 'parts', 'implants'):
            rows = catalogue.items(game, kind)
            self.assertTrue(rows, kind)
            for row in rows:
                self.assertEqual(row['Buy'], not row['Why'])
        game['State']['Credits'] = 0
        self.assertTrue(all(not r['Buy'] for r in catalogue.items(game, 'shop')))

    @unittest.skipUnless(TK, 'no display')
    def test_buy_from_the_catalogue(self):
        from test_crew import board_game
        root = tkinter.Tk()
        try:
            app = window.App(root, tkinter, saves_folder=tempfile.mkdtemp(), confirm=lambda q: True, speaker=lambda t: None, stopper=lambda j: None)
            game = board_game(act=2)
            game['State']['Credits'] = 5000
            app.show_deck(game, ['x'])
            view = app.catalogue_window('shop')
            root.update()
            first = next(r for r in __import__('splithorizon').catalogue.items(game, 'shop') if r['Buy'])
            view.buy(first['Id'])
            self.assertIn(first['Id'], game['State']['Deck']['Owned'])
        finally:
            root.destroy()


@unittest.skipUnless(TK, 'no display')
class TalkTests(unittest.TestCase):
    def test_a_scene_with_a_face_opens_the_conversation_and_an_answer_closes_it(self):
        root = tkinter.Tk()
        try:
            app = window.App(root, tkinter, saves_folder=tempfile.mkdtemp(), confirm=lambda q: True, speaker=lambda t: None, stopper=lambda j: None)
            app.settings['talk_screen'] = True
            app.settings['skip_splash'] = True
            app.tutorial_pick = False
            app.start()
            app.new_runner('Talker', seed=3)
            root.update()
            for _ in range(30):                      # play until a scene with a face is waiting
                if getattr(app, 'talk_view', None) is not None and app.talk_view.winfo_exists():
                    break
                buttons = app.move_buttons()
                if not buttons:
                    break
                buttons[0].event_generate('<Button-1>')
                root.update()
            if getattr(app, 'talk_view', None) is None:
                self.skipTest('no scene with a face came up on this seed')
            self.assertTrue(app.talk_view.winfo_exists())
            self.assertTrue(app.talk_options)
            pending = app.game['State']['Pending']
            app.talk_options[0].event_generate('<Button-1>')
            root.update()
            if app.game['State']['Pending'] != pending and not app.game['State']['Pending']:
                self.assertFalse(app.talk_view is not None and app.talk_view.winfo_exists(), 'answered: back to the console')
        finally:
            root.destroy()


@unittest.skipUnless(TK, 'no display')
class ManualTests(unittest.TestCase):
    def test_the_manual_opens_on_a_page_and_turns(self):
        from test_crew import board_game
        root = tkinter.Tk()
        try:
            app = window.App(root, tkinter, saves_folder=tempfile.mkdtemp(), confirm=lambda q: True, speaker=lambda t: None, stopper=lambda j: None)
            app.show_deck(board_game(act=2), ['x'])
            app.manual_window('netrunning')
            root.update()
            self.assertEqual(app.manual_page, 'netrunning')
            app.manual_window('difficulty')
            self.assertEqual(app.manual_page, 'difficulty')
        finally:
            root.destroy()


@unittest.skipUnless(TK, 'no display')
class SettingsGroupTests(unittest.TestCase):
    def test_settings_answer_mid_scene_and_the_row_lights_what_is_in_force(self):
        root = tkinter.Tk()
        try:
            app = window.App(root, tkinter, saves_folder=tempfile.mkdtemp(), confirm=lambda q: True, speaker=lambda t: None, stopper=lambda j: None)
            app.tutorial_pick = False
            app.show_boot()
            root.update()
            app.new_runner('Colt', seed=2)
            self.assertNotEqual(app.game['State']['Pending'], '')
            app.send('difficulty hard')
            app.send('puzzles code')
            self.assertEqual((app.game['State']['Difficulty'], app.game['State']['Puzzles']), ('hard', 'code'))
            value = {'v': 'b'}
            row = tkinter.Frame(root)
            plates = app._button_group(row, [('A', 'a', lambda: value.update(v='a')), ('B', 'b', lambda: None)], lambda: value['v'])
            self.assertEqual([p.rig['selected'] for p in plates], [False, True])
            row.place(x=0, y=0)
            root.update()
            plates[0].event_generate('<Button-1>')
            root.update()
            self.assertEqual([p.rig['selected'] for p in plates], [True, False])
        finally:
            root.destroy()


@unittest.skipUnless(TK, 'no display')
class EscapeTests(unittest.TestCase):
    def test_esc_closes_the_top_screen_then_brings_up_the_game_menu_and_puts_it_away(self):
        root = tkinter.Tk()
        try:
            app = window.App(root, tkinter, saves_folder=tempfile.mkdtemp(), confirm=lambda q: True, speaker=lambda t: None, stopper=lambda j: None)
            app.tutorial_pick = False
            app.show_boot()
            root.update()
            app.new_runner('Colt', seed=2)
            app.voice_job = None
            app.manual_window()
            root.update()
            app._escape()
            root.update()
            self.assertFalse([b for b in app.bays if b.winfo_exists()], 'Esc closed the manual')
            app._escape()
            root.update()
            self.assertTrue(app.pause_card.winfo_exists(), 'with nothing open Esc is the game menu')
            app._escape()
            root.update()
            self.assertFalse(app.pause_card.winfo_exists(), 'and Esc again puts it away')
        finally:
            root.destroy()


@unittest.skipUnless(TK, 'no display')
class PhantomClickTests(unittest.TestCase):
    def test_a_bare_call_of_a_plate_binding_presses_nothing(self):
        """CPython names a Tcl command from id(func): a timer left behind by a destroyed widget can fire a recycled name
        bare. A plate's click needs its event, and the rig's timers live on the root."""
        root = tkinter.Tk()
        try:
            app = window.App(root, tkinter, saves_folder=tempfile.mkdtemp(), confirm=lambda q: True, speaker=lambda t: None, stopper=lambda j: None)
            pressed = []
            plate = rig.make_button(app, root, 'X', lambda: pressed.append(1))
            import re
            names = re.findall(r'(\d+<lambda>)', root.tk.call('bind', str(plate), '<Button-1>'))
            self.assertTrue(names)
            root.tk.call(names[-1])
            self.assertEqual(pressed, [], 'no event, no press')
            src = open(os.path.join(os.path.dirname(rig.__file__), 'rig.py')).read()
            self.assertNotIn('self.after(', src)
        finally:
            root.destroy()


class CatalogueIconTests(unittest.TestCase):
    def test_parts_and_implants_get_a_picture_by_what_they_do(self):
        from splithorizon import content as content_module, icons
        content = content_module.load_content(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data'))
        keys = {icons.key_for(content, 'buy %s' % p['Id']) for p in content['Parts']}
        self.assertGreaterEqual(len(keys), 4, keys)
        keys = {icons.key_for(content, 'buy %s' % p['Id']) for p in content['Implants']}
        self.assertGreaterEqual(len(keys), 4, keys)


@unittest.skipUnless(TK, 'no display')
class DimPlateTests(unittest.TestCase):
    def test_a_dim_plate_says_why(self):
        root = tkinter.Tk()
        try:
            app = window.App(root, tkinter, saves_folder=tempfile.mkdtemp(), confirm=lambda q: True, speaker=lambda t: None, stopper=lambda j: None)
            app.tutorial_pick = False
            app.show_boot()
            root.update()
            app.new_runner('Colt', seed=2)
            self.assertIn('Answer first', app._plate_why('board'))
            app.do('2')
            self.assertIn('Only in a run', app._plate_why('scan'))
        finally:
            root.destroy()


class MadeFaceGenderTests(unittest.TestCase):
    def test_a_made_face_follows_the_scene(self):
        self.assertEqual(window._guess_gender('VOLT', ["Auntie Volt's repair counter.", 'VOLT> Sit.']), 'f')
        self.assertEqual(window._guess_gender('Kade', ['Kade leans in. He smiles at his drink.']), 'm')
        self.assertEqual(window._guess_gender('Ash', ['ASH> Hello.', 'sYn3rgy> She is fine.']), '', 'speech is not narration')


@unittest.skipUnless(TK, 'no display')
class AchievementWallTests(unittest.TestCase):
    def test_the_wall_and_the_toast(self):
        root = tkinter.Tk()
        try:
            app = window.App(root, tkinter, saves_folder=tempfile.mkdtemp(), confirm=lambda q: True, speaker=lambda t: None, stopper=lambda j: None)
            app.tutorial_pick = False
            app.show_boot()
            root.update()
            app.new_runner('Colt', seed=2)
            app.do('2')
            app.send('man rustkey')
            root.update()
            self.assertIn('rtfm', app.game['State']['Achievements'])
            self.assertTrue(app.toast_win.winfo_exists(), 'the unlock pops a toast')
            win = app.achievements_window()
            root.update()
            self.assertTrue(win.winfo_exists())
        finally:
            root.destroy()


@unittest.skipUnless(TK, 'no display')
class SettingsToggleTests(unittest.TestCase):
    def test_a_lamp_toggle_flips_the_setting(self):
        root = tkinter.Tk()
        try:
            app = window.App(root, tkinter, saves_folder=tempfile.mkdtemp(), confirm=lambda q: True, speaker=lambda t: None, stopper=lambda j: None)
            app.tutorial_pick = False
            app.show_boot()
            root.update()
            app.new_runner('Colt', seed=2)
            win = app.settings_window()
            root.update()

            def lines(w):
                found = [w] if hasattr(w, 'flip') else []
                for c in w.winfo_children():
                    found += lines(c)
                return found
            toggles = lines(win)
            self.assertGreaterEqual(len(toggles), 10)
            before = app.ticker_var.get()
            ticker = next(t for t in toggles if any(getattr(c, 'cget', None) and c.winfo_class() == 'Label' and c.cget('text') == 'Stock ticker' for c in t.winfo_children()))
            ticker.flip()
            self.assertNotEqual(app.ticker_var.get(), before)
            self.assertEqual(app.settings.get('ticker'), app.ticker_var.get())
        finally:
            root.destroy()


@unittest.skipUnless(TK, 'no display')
class DebriefTests(unittest.TestCase):
    def test_a_run_ends_with_a_debrief_card(self):
        root = tkinter.Tk()
        try:
            app = window.App(root, tkinter, saves_folder=tempfile.mkdtemp(), confirm=lambda q: True, speaker=lambda t: None, stopper=lambda j: None)
            app.tutorial_pick = False
            app.settings['skip_splash'] = True
            app.show_boot()
            root.update()
            app.new_runner('Wren', seed=7)
            app.matrix_var.set(False)
            app.send('2')
            app.send('take 1')
            root.update()
            self.assertIsNotNone(app.game['Run'])
            app.send('jackout')
            root.update()
            import time
            end = time.time() + 2
            while time.time() < end and getattr(app, 'run_card_win', None) is None:
                root.update()
                time.sleep(0.02)
            self.assertTrue(app.run_card_win.winfo_exists(), 'a debrief after the run')
            card = app.run_card(['Jacked out.', 'JOB DONE. Payout 300.', 'MARROW> nice.', '(autosaved)', 'Credits: 700'], (400, 0, 0, 1))
            texts = [w.cget('text') for w in card.winfo_children() if w.winfo_class() == 'Label']
            self.assertIn('RUN COMPLETE', texts)
            self.assertIn('JOB DONE. Payout 300.', texts)
            self.assertNotIn('(autosaved)', texts)
        finally:
            root.destroy()


@unittest.skipUnless(TK, 'no display')
class LevelCardTests(unittest.TestCase):
    def test_level_up_stops_for_a_card(self):
        root = tkinter.Tk()
        try:
            app = window.App(root, tkinter, saves_folder=tempfile.mkdtemp(), confirm=lambda q: True, speaker=lambda t: None, stopper=lambda j: None)
            app.tutorial_pick = False
            app.show_boot()
            root.update()
            app.new_runner('Colt', seed=2)
            app.do('2')
            app.game['State']['SkillPoints'] = 1
            card = app.level_card('LEVEL 2: Script Kid. Deck integrity +1. A skill point.')
            root.update()
            texts = [w.cget('text') for w in card.winfo_children() if w.winfo_class() == 'Label']
            self.assertIn('LEVEL UP', texts)
            self.assertIn('LEVEL 2  -  SCRIPT KID', texts)
        finally:
            root.destroy()


@unittest.skipUnless(TK, 'no display')
class TrainOnTheSheetTests(unittest.TestCase):
    def test_a_point_spent_from_the_dossier(self):
        root = tkinter.Tk()
        try:
            app = window.App(root, tkinter, saves_folder=tempfile.mkdtemp(), confirm=lambda q: True, speaker=lambda t: None, stopper=lambda j: None)
            app.tutorial_pick = False
            app.show_boot()
            root.update()
            app.new_runner('Colt', seed=2)
            app.do('2')
            app.game['State']['SkillPoints'] = 1
            view = app.dossier_window()
            root.update()
            self.assertTrue(view.cv.find_withtag('train-deckcraft') or view.cv.find_withtag('train-%s' % app.game['Content']['Skills'][0]['Id']))
            view._train(app.game['Content']['Skills'][0]['Id'])
            root.update()
            self.assertEqual(app.game['State']['SkillPoints'], 0)
            self.assertFalse([i for i in view.cv.find_all() if any(t.startswith('train-') for t in view.cv.gettags(i))], 'no points, no +')
        finally:
            root.destroy()


@unittest.skipUnless(TK, 'no display')
class LoadFromTheDeckTabTests(unittest.TestCase):
    def test_a_program_card_loads_and_unloads(self):
        root = tkinter.Tk()
        try:
            app = window.App(root, tkinter, saves_folder=tempfile.mkdtemp(), confirm=lambda q: True, speaker=lambda t: None, stopper=lambda j: None)
            app.tutorial_pick = False
            app.show_boot()
            root.update()
            app.new_runner('Colt', seed=2)
            app.do('2')
            view = app.dossier_window()
            view._go('DECK')
            root.update()
            state = app.game['State']
            first = state['Deck']['Loaded'][0]
            view._toggle_program(first, True)
            root.update()
            self.assertNotIn(first, state['Deck']['Loaded'])
            view._toggle_program(first, False)
            root.update()
            self.assertIn(first, state['Deck']['Loaded'])
        finally:
            root.destroy()


@unittest.skipUnless(TK, 'no display')
class CreditsTests(unittest.TestCase):
    def test_the_credits_roll_and_stop_when_closed(self):
        root = tkinter.Tk()
        try:
            app = window.App(root, tkinter, saves_folder=tempfile.mkdtemp(), confirm=lambda q: True, speaker=lambda t: None, stopper=lambda j: None)
            app.tutorial_pick = False
            app.show_boot()
            root.update()
            app.new_runner('Colt', seed=2)
            win = app.about()
            import time
            for _ in range(5):
                root.update()
                time.sleep(0.04)
            cv = win.winfo_children()[-1]
            self.assertTrue(cv.find_withtag('roll'))
            win.close_bay()
            for _ in range(3):
                root.update()
                time.sleep(0.04)
            self.assertFalse(win.winfo_exists())
        finally:
            root.destroy()


@unittest.skipUnless(TK, 'no display')
class AskEscTests(unittest.TestCase):
    def test_esc_on_a_question_is_no_and_nothing_else(self):
        root = tkinter.Tk()
        try:
            app = window.App(root, tkinter, saves_folder=tempfile.mkdtemp(), speaker=lambda t: None, stopper=lambda j: None)
            app.tutorial_pick = False
            app.show_boot()
            root.update()
            app.new_runner('Colt', seed=2)
            app.do('2')
            app.voice_job = None
            app.manual_window()
            root.update()

            def press():
                card = root.focus_get()
                card.event_generate('<KeyPress-Escape>')
            root.after(150, press)
            self.assertFalse(app._rig_ask('Really?'))
            root.update()
            self.assertTrue([b for b in app.bays if b.winfo_exists()], 'the manual under the question is still open')
            self.assertIsNone(getattr(app, 'pause_card', None))
        finally:
            root.destroy()


@unittest.skipUnless(TK, 'no display')
class NumberKeyTests(unittest.TestCase):
    def test_digits_belong_to_the_screen_on_top(self):
        root = tkinter.Tk()
        try:
            app = window.App(root, tkinter, saves_folder=tempfile.mkdtemp(), confirm=lambda q: True, speaker=lambda t: None, stopper=lambda j: None)
            app.tutorial_pick = False
            app.show_boot()
            root.update()
            app.new_runner('Colt', seed=2)
            app.do('2')
            app.manual_window()
            root.update()
            day = app.game['State']['Day']
            self.assertIsNone(app._number_key('8'), 'under a screen, 8 does not rest a day')
            self.assertEqual(app.game['State']['Day'], day)
        finally:
            root.destroy()


@unittest.skipUnless(TK, 'no display')
class CardKeyTests(unittest.TestCase):
    def test_a_key_that_closes_a_card_does_nothing_else(self):
        root = tkinter.Tk()
        try:
            app = window.App(root, tkinter, saves_folder=tempfile.mkdtemp(), confirm=lambda q: True, speaker=lambda t: None, stopper=lambda j: None)
            app.tutorial_pick = False
            app.show_boot()
            root.update()
            app.new_runner('Colt', seed=2)
            app.do('2')
            card = app.run_card(['Jacked out.', 'JOB DONE. Payout 300.'], (400, 0, 0, 1))
            root.update()
            card.focus_force()
            root.update()
            card.event_generate('<KeyPress-1>')
            root.update()
            self.assertFalse(card.winfo_exists())
            self.assertIsNone(app.game['Run'], 'the 1 that closed the card did not also take job 1')
        finally:
            root.destroy()


@unittest.skipUnless(TK, 'no display')
class DeleteForRealTests(unittest.TestCase):
    def test_delete_asks_on_the_rig_when_no_confirm_hook_is_given(self):
        """Michael's PC, 2026-11-26 12:23: the real window has no confirm hook (only the tests pass one), and delete called it
        anyway: a TypeError and nothing deleted. It asks on the rig now."""
        folder = tempfile.mkdtemp()
        root = tkinter.Tk()
        try:
            app = window.App(root, tkinter, saves_folder=folder, speaker=lambda t: None, stopper=lambda j: None)
            app.tutorial_pick = False
            app.show_boot()
            root.update()
            app.new_runner('Colt', seed=2)
            app.do('2')
            app.send('save')
            app.show_boot()
            root.update()
            saved = window.list_saves(folder)[0]

            def yes():
                card = root.focus_get()
                card.event_generate('<KeyPress-Return>')
            root.after(200, yes)
            app.delete_runner(saved)
            root.update()
            self.assertEqual(window.list_saves(folder), [])
            self.assertTrue(os.listdir(os.path.join(folder, '_deleted')))
        finally:
            root.destroy()


class CharacterSheetTests(unittest.TestCase):
    def test_the_sheet_has_both_pages_and_the_runner_on_them(self):
        from splithorizon import sheet, console
        from test_crew import board_game
        game = board_game(act=2)
        console.command(game, 'man rustkey')
        css, page = sheet.build_print(game)
        self.assertEqual(page.count('class="page"'), 2)
        handle = game['State']['Handle'].upper()
        self.assertIn(handle, page)
        self.assertIn('<svg class="face"', page)
        for word in ('ATTRIBUTES', 'SKILLS', 'THE DECK', 'CONDITION', 'LIFE PATH', 'THE STORY SO FAR', 'ACHIEVEMENTS'):
            self.assertIn(word, page)
        self.assertNotIn('&lt;id&gt;', page, 'the sheet shows the state, not command hints')
        from splithorizon import tracker
        live = sheet.build(game)
        for tab in ('Runner', 'Skills', 'Deck', 'Chrome', 'City', 'Story', 'Reference', 'Dice', 'Notes', 'Print'):
            self.assertIn('"%s"]' % tab, live)
        m = tracker.model(game)
        self.assertIn('the manual', [k.lower() for k in m['refs']], 'the manual is in the reference')
        self.assertIn('heat', m['gloss'])
        self.assertNotIn('</script', live.split('<script>')[1][:-len('</script></body></html>\n')], 'the data cannot close the script early')
        folder = tempfile.mkdtemp()
        path = sheet.write(game, folder, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data'))
        self.assertTrue(os.path.isfile(path) and path.endswith('.html'))

    @unittest.skipUnless(TK, 'no display')
    def test_the_window_writes_it(self):
        root = tkinter.Tk()
        try:
            folder = tempfile.mkdtemp()
            app = window.App(root, tkinter, saves_folder=folder, confirm=lambda q: True, speaker=lambda t: None, stopper=lambda j: None)
            app.tutorial_pick = False
            app.show_boot()
            root.update()
            app.new_runner('Colt', seed=2)
            path = app.print_sheet(open_it=False)
            self.assertTrue(os.path.isfile(path))
            self.assertIn('sheets', path)
        finally:
            root.destroy()


@unittest.skipUnless(TK, 'no display')
class ScreenFromABayTests(unittest.TestCase):
    def test_markets_on_the_life_screen_shows_the_markets(self):
        """Owner 12:30: Life > Markets switched the move list under the Life screen, so he only heard it."""
        root = tkinter.Tk()
        try:
            app = window.App(root, tkinter, saves_folder=tempfile.mkdtemp(), confirm=lambda q: True, speaker=lambda t: None, stopper=lambda j: None)
            app.tutorial_pick = False
            app.show_boot()
            root.update()
            app.new_runner('Colt', seed=2)
            app.do('2')
            app.life_window()
            root.update()
            app.do('screen:market')
            root.update()
            self.assertEqual(app.screen, 'market')
            self.assertFalse([b for b in app.bays if b.winfo_exists()], 'the Life screen got out of the way')
        finally:
            root.destroy()


class PointBuyTests(unittest.TestCase):
    """Owner 12:36: all start at 8, 27 points, two points a step once a score is 15."""
    def test_the_costs(self):
        from splithorizon import chrome
        self.assertEqual(chrome.buy_cost(8), 0)
        self.assertEqual(chrome.buy_cost(15), 7)
        self.assertEqual(chrome.buy_cost(16), 9)
        self.assertEqual(chrome.buy_cost(18), 13)
        self.assertEqual(chrome.buy_spent(chrome.buy_default()), 27)
        self.assertFalse(chrome.buy_valid(dict(chrome.buy_default(), BODY=12)), 'one over 27')
        self.assertFalse(chrome.buy_valid(dict({a: 8 for a in chrome.BUY_ATTRS}, BODY=19)))

    def test_a_new_runner_gets_the_bought_scores_plus_the_life_path(self):
        from splithorizon import chrome, console
        scores = {a: 8 for a in chrome.BUY_ATTRS}
        scores.update(LOGIC=16, TECH=15, INTUITION=14)          # 9 + 7 + 6 = 22
        scores['BODY'] = 13                                      # +5 = 27
        game, _ = console.start('Buyer', 3, attributes=scores)
        state, content = game['State'], game['Content']
        self.assertEqual(chrome.attr_base(state, content, 'LOGIC'), 16)
        self.assertEqual(chrome.attr_base(state, content, 'REFLEX'), 8)
        self.assertEqual(state['PointBuy']['BODY'], 13)

    @unittest.skipUnless(TK, 'no display')
    def test_the_picker_on_the_new_runner_screen(self):
        root = tkinter.Tk()
        try:
            app = window.App(root, tkinter, saves_folder=tempfile.mkdtemp(), confirm=lambda q: True, speaker=lambda t: None, stopper=lambda j: None)
            app.show_boot(new=True)
            root.update()
            self.assertEqual(app.attr_buy['LOGIC'], 12)
            app._buy_step('LOGIC', 1)
            self.assertEqual(app.attr_buy['LOGIC'], 12, 'no points left: the step is refused')
            app._buy_step('BODY', -1)
            app._buy_step('LOGIC', 1)
            self.assertEqual((app.attr_buy['BODY'], app.attr_buy['LOGIC']), (10, 13))
            app.tutorial_pick = False
            app.new_runner('Picky', seed=4)
            from splithorizon import chrome
            self.assertEqual(chrome.attr_base(app.game['State'], app.game['Content'], 'LOGIC'), 13)
        finally:
            root.destroy()


@unittest.skipUnless(TK, 'no display')
class LateSplashTests(unittest.TestCase):
    def test_a_late_splash_timer_never_sends_a_game_back_to_the_title(self):
        root = tkinter.Tk()
        try:
            app = window.App(root, tkinter, saves_folder=tempfile.mkdtemp(), confirm=lambda q: True, speaker=lambda t: None, stopper=lambda j: None)
            app.tutorial_pick = False
            app.start()
            root.update()
            app._leave_splash()                     # left before the splash armed itself
            root.update()
            app.new_runner('Kestrel', seed=7)
            import time
            end = time.time() + 1.5                 # the arm timer (600 ms and up) fires in here
            while time.time() < end:
                root.update()
                time.sleep(0.02)
            app.move_buttons()[0].event_generate('<Button-1>')
            root.update()
            self.assertIsNotNone(app.game, 'still in the game')
        finally:
            root.destroy()


@unittest.skipUnless(TK, 'no display')
class ReadTheConversationTests(unittest.TestCase):
    def test_with_the_conversation_up_the_reader_reads_it_not_the_console(self):
        """Owner 12:58: the talk with Volt was up, but the reader read the console behind it."""
        said = []
        root = tkinter.Tk()
        try:
            app = window.App(root, tkinter, saves_folder=tempfile.mkdtemp(), confirm=lambda q: True, speaker=lambda t: said.append(t) or 1, stopper=lambda j: None)
            app.settings['talk_screen'] = True
            app.settings['read_aloud'] = True
            app.show_boot()
            root.update()
            app.tutorial_pick = True
            app.new_runner('Talker', seed=2)
            root.update()
            self.assertTrue(said)
            self.assertIn('Volt', said[-1])
            self.assertNotIn('Side-campaign started', said[-1])
            self.assertNotIn('Wash kid', said[-1])
        finally:
            root.destroy()


@unittest.skipUnless(TK, 'no display')
class PreviouslyTests(unittest.TestCase):
    """Owner 13:07: the recap is the first screen when you come back, about the character, with Play / Pause / Stop."""
    def test_the_sections(self):
        from splithorizon import console, previously
        game, _ = console.start('Recap', 3)
        titles = [s['Title'] for s in previously.sections(game)]
        self.assertEqual(titles, ['WHO YOU ARE NOW', 'THE STORY SO FAR', "THE LAST DAY'S NEWS", 'YOUR MONEY', 'WHAT YOU HOLD AND SELL'])

    def test_it_opens_on_continue_plays_pauses_and_stops(self):
        said = []
        folder = tempfile.mkdtemp()
        root = tkinter.Tk()
        try:
            app = window.App(root, tkinter, saves_folder=folder, confirm=lambda q: True, speaker=lambda t: said.append(t) or 1, stopper=lambda j: None)
            app.tutorial_pick = False
            app.show_boot()
            root.update()
            app.new_runner('Comeback', seed=2)
            app.do('2')
            app.send('save')
            path = window.list_saves(folder)[0]['Path']
            app.show_boot()
            root.update()
            app.continue_runner(path)
            import time
            end = time.time() + 1.5
            while time.time() < end and getattr(app, 'recap_view', None) is None:
                root.update()
                time.sleep(0.02)
            self.assertTrue(app.recap_view.winfo_exists(), 'the recap is the first screen')
            self.assertTrue(app.recap_state['playing'], 'Play is the default')
            self.assertTrue(said[-1].startswith('Who you are now.'))
            app.recap_controls['pause']()
            self.assertFalse(app.recap_state['playing'])
            app.recap_controls['stop']()
            self.assertEqual(app.recap_state['index'], 0)
            app.recap_view.close_bay()
            root.update()
            app.do('recap')
            root.update()
            self.assertTrue(app.recap_view.winfo_exists(), 'the Recap plate opens it')
        finally:
            root.destroy()


@unittest.skipUnless(TK, 'no display')
class ReaderFollowsTheScreenTests(unittest.TestCase):
    def test_a_screen_on_top_is_what_is_read(self):
        """Owner 13:23: read aloud should only read the focused screen."""
        said = []
        root = tkinter.Tk()
        try:
            app = window.App(root, tkinter, saves_folder=tempfile.mkdtemp(), confirm=lambda q: True, speaker=lambda t: said.append(t) or 1, stopper=lambda j: None)
            app.settings['read_aloud'] = True
            app.tutorial_pick = False
            app.show_boot()
            root.update()
            app.new_runner('Ears', seed=2)
            app.do('2')
            app.life_window()
            root.update()
            self.assertEqual(said[-1], 'Life - Ears.' if said[-1].startswith('Life - ') else 'Life.', said[-1])
            app.send('board')                          # something typed behind the Life screen
            root.update()
            self.assertNotIn('Take job', said[-1], 'the board behind the screen is not read')
        finally:
            root.destroy()

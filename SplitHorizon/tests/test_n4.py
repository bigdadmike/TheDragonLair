"""NetRunner N4 (2026-11-30, Doc's 18:12 order): the console says the debrief card's numbers (Gandor 16:49 item 3);
the modules list is grouped by district with who gives the work and the author's pitch, open before closed (Dexter SH2
item 4); switching read aloud on in the window turns the locks to codes."""
import json
import os
import re
import tempfile
import unittest

from helpers import DATA
from bot import Bot
from splithorizon import console, story

CONTENT = console.load_content()


class Recorder(Bot):
    """A bot that keeps the four numbers from before each line it types."""
    def say(self, line):
        before, was_run = console.run_numbers(self.game['State']), self.game['Run'] is not None
        lines = Bot.say(self, line)
        if was_run and self.game['Run'] is None:
            self.ended = (before, console.run_numbers(self.game['State']), lines)
        return lines


class DebriefLineTests(unittest.TestCase):
    def test_the_line_itself(self):
        self.assertEqual(console.debrief_line((100, 10, 2, 1), (400, 70, 3, 1)), 'Debrief: credits +300, XP +60, heat +1.')
        self.assertEqual(console.debrief_line((100, 10, 2, 1), (40, 10, 0, 1)), 'Debrief: credits -60, XP 0, heat -2.')
        self.assertEqual(console.debrief_line((0, 0, 0, 2), (0, 0, 0, 3)), 'Debrief: credits 0, XP 0, heat 0. LEVEL 3!')
        self.assertEqual(console.debrief_line((0, 0, 0, 3), (0, 0, 0, 3)), 'Debrief: credits 0, XP 0, heat 0.', 'no level line unless it rose')

    def test_the_move_that_ends_a_run_says_the_cards_numbers_once_after_credits(self):
        ended = 0
        for seed in (3, 6, 11):
            game, _ = console.start('debrief', seed)
            bot = Recorder(game)
            bot.answer_pending()
            bot.run_job(1)
            if not hasattr(bot, 'ended'):
                continue
            ended += 1
            before, after, lines = bot.ended
            said = [l for l in lines if str(l).startswith('Debrief: ')]
            self.assertEqual(said, [console.debrief_line(before, after)], 'once, and the sums the card does: now less before the move')
            credits = [i for i, l in enumerate(lines) if str(l).startswith('Credits: ')]
            self.assertTrue(credits and lines[credits[-1] + 1] == said[0], 'straight after the Credits line, where the card stops reading')
            self.assertEqual(len([l for l in bot.out if str(l).startswith('Debrief: ')]), 1, 'no other move says it')
        self.assertGreaterEqual(ended, 2, 'the bot finished runs to look at')

    def test_a_move_inside_a_move_says_it_once(self):
        game, _ = console.start('twice', 3)
        whole = console._command_whole
        def ends(g, line):                              # as `party step` does: the bot's own line went through command first
            g['Run'] = None
            return ['Credits: 5', 'Debrief: credits +5, XP 0, heat 0.', '']
        console._command_whole = ends
        try:
            game['Run'] = {'Status': 'active'}
            self.assertEqual(console.command(game, 'party step'), ['Credits: 5', 'Debrief: credits +5, XP 0, heat 0.', ''])
        finally:
            console._command_whole = whole

    def test_a_move_that_ends_no_run_says_nothing(self):
        game, _ = console.start('quiet', 3)
        for line in ('board', 'jobs', 'modules', 'sheet'):
            self.assertFalse([l for l in console.command(game, line) if str(l).startswith('Debrief')], line)


def rows_of(lines):
    return [l for l in lines if re.match(r'^  [a-z]+ ', l)]


class ModuleListTests(unittest.TestCase):
    def setUp(self):
        game, _ = console.start('list', 5)
        self.state = game['State']
        self.game = game

    def test_the_index_file_names_only_real_modules_and_real_districts(self):
        with open(os.path.join(DATA, 'module_index.json'), encoding='utf-8') as handle:
            index = json.load(handle)
        have = {m['Prefix'] for m in CONTENT['Modules']}
        self.assertEqual(set(index['Modules']), have, 'one entry for each module, none for a module that is not there')
        self.assertEqual(len(index['Districts']), 8)
        for prefix, entry in index['Modules'].items():
            self.assertIn(entry['District'], index['Districts'] + [''], prefix)
            self.assertTrue(entry['Src'], '%s says where its line came from' % prefix)
            self.assertLessEqual(len(entry['Pitch']), 160, prefix)
        quests = [m['Prefix'] for m in CONTENT['Modules'] if m.get('Quest') and len(m['Prefix']) == 3 and m['Prefix'][:2] in ('nr', 'lm', 'ws', 'dk', 'cr', 'sf', 'sp', 'dr') and m['Prefix'] != 'crk']
        self.assertEqual(len(quests), 40)
        self.assertTrue(all(index['Modules'][p]['Pitch'] and index['Modules'][p]['District'] for p in quests), 'the forty district quests have both')

    def test_grouped_by_district_in_the_citys_order_campaigns_first(self):
        lines = story.module_list_text(self.state, CONTENT)
        self.assertTrue(all(len(l) <= 100 for l in lines), 'fits the console')
        heads = [l for l in lines if l and not l.startswith(' ')][1:]
        order = ['SIDE-CAMPAIGNS'] + [d.upper() for d in CONTENT['ModuleIndex']['Districts']] + [story.ELSEWHERE.upper()]
        self.assertEqual(heads, [h for h in order if h in heads], 'the headings come in that order')
        self.assertEqual(heads[0], 'SIDE-CAMPAIGNS')
        self.assertEqual(set(heads[1:9]), {d.upper() for d in CONTENT['ModuleIndex']['Districts']}, 'every district has work')
        groups = dict(story.module_groups(self.state, CONTENT))
        self.assertEqual(sorted(r['Prefix'] for r in groups['Neon Row']), ['nra', 'nrb', 'nrc', 'nrd', 'nre'])
        self.assertEqual([r['Prefix'] for r in groups['SIDE-CAMPAIGNS']], [m['Prefix'] for m in CONTENT['Modules'] if not m.get('Quest')
                                                                          and story.module_mark(self.state, m)[1] == 1] +
                         [m['Prefix'] for m in CONTENT['Modules'] if not m.get('Quest') and story.module_mark(self.state, m)[1] == 2])
        self.assertEqual(sum(len(rows) for rows in groups.values()), len(CONTENT['Modules']), 'every module in one group, once')
        self.assertTrue(all(r['Prefix'] in ('kes', 'tly') for r in groups.get(story.ELSEWHERE, [])), 'only the unplaced quests are elsewhere')

    def test_open_before_closed_before_finished_and_the_active_one_leads(self):
        s = self.state
        s['Level'] = 1
        s['ModulesDone'] = ['lma']
        s['Module'] = 'lmd'
        rows = dict(story.module_groups(s, CONTENT))['Lantern Market']
        self.assertEqual([r['Prefix'] for r in rows], ['lmd', 'lmb', 'lmc', 'lme', 'lma'])
        self.assertEqual([r['Mark'] for r in rows], ['ACTIVE', 'open', 'needs level 2', 'needs level 2', 'finished'])
        self.assertEqual([r['Open'] for r in rows], [True, True, False, False, False])
        s['Level'] = 2
        rows = dict(story.module_groups(s, CONTENT))['Lantern Market']
        self.assertEqual([r['Mark'] for r in rows[2:4]], ['needs Known with commons', 'needs act 2'], 'what a closed one needs, as before')
        s['Module'] = ''
        self.assertEqual([r['Prefix'] for r in dict(story.module_groups(s, CONTENT))['Lantern Market']], ['lmb', 'lmd', 'lmc', 'lme', 'lma'])
        self.assertEqual([r['Prefix'] for r in dict(story.module_groups(s, CONTENT))['Neon Row']], ['nra', 'nrb', 'nrc', 'nrd', 'nre'], 'file order among equals')

    def test_who_gives_it_and_the_authors_line_sit_under_the_module(self):
        lines = story.module_list_text(self.state, CONTENT)
        at = next(i for i, l in enumerate(lines) if l.startswith('  nra '))
        self.assertEqual(lines[at], '  nra   The Long Bowl                      level 1+    3 scenes  open')
        self.assertEqual(lines[at + 1], '        From Vendor. Somebody has been paying for your noodles for three days. The Vendor will not')
        self.assertEqual(lines[at + 2], '        say who.')
        at = next(i for i, l in enumerate(lines) if l.startswith('  wf '))
        self.assertEqual(lines[at + 1], '        From Marrow. Starts in the Shelf.', 'a campaign says where it starts; no pitch is made up for it')
        at = next(i for i, l in enumerate(lines) if l.startswith('  lmd '))
        self.assertTrue(lines[at + 1].startswith('        A woman from the Wash'), 'nobody speaks first in lmd: the pitch alone')
        under = [lines[i + 1] for i, l in enumerate(lines[:-1]) if l.startswith('  nr')]
        self.assertTrue(all(l.startswith('        From ') for l in under))

    def test_the_giver_is_the_first_to_speak_and_never_the_companion(self):
        scene = lambda *text: {'Scenes': [{'Text': list(text)}, {'Text': ['LATER> not me']}]}
        self.assertEqual(story.module_giver(scene('The stand is shut.', 'MAMA OZU> Sit.', 'KESSEL> No.')), 'Mama Ozu')
        self.assertEqual(story.module_giver(scene('Nothing is said.')), '')
        self.assertEqual(story.module_giver({'Scenes': []}), '')
        self.assertEqual(story.module_giver(scene('SYSOP> I know this place.', 'TERU> You came.')), 'Teru')
        self.assertEqual(story.module_giver(scene('sYn3rgy> I know this place.', 'TERU> You came.')), 'Teru')
        self.assertEqual(story.module_giver(scene('LANTERN-4> We lost one.')), 'Lantern-4')

    def test_a_district_the_city_does_not_have_is_elsewhere(self):
        index = {'Districts': ['Neon Row'], 'Modules': {'nra': {'District': 'Neon Row'}, 'nrb': {'District': 'Beacon Pier'}}}
        groups = dict(story.module_groups(self.state, dict(CONTENT, ModuleIndex=index)))
        self.assertEqual([r['Prefix'] for r in groups['Neon Row']], ['nra'])
        self.assertIn('nrb', [r['Prefix'] for r in groups[story.ELSEWHERE]])
        self.assertNotIn('Beacon Pier', groups)

    def test_no_index_file_is_one_plain_list(self):
        self.assertEqual(story.read_module_index(os.path.join(DATA, 'no-such-file.json')), {})
        with tempfile.TemporaryDirectory() as folder:
            for text in ('{broken', '[1, 2]', '{"Modules": 3}'):
                path = os.path.join(folder, 'i.json')
                with open(path, 'w', encoding='utf-8') as handle:
                    handle.write(text)
                self.assertEqual(story.read_module_index(path), {}, text)
        bare = dict(CONTENT, ModuleIndex={})
        lines = story.module_list_text(self.state, bare)
        self.assertEqual(len(rows_of(lines)), len(CONTENT['Modules']))
        self.assertEqual([l for l in lines if l and not l.startswith(' ')][1:], ['SIDE-CAMPAIGNS', story.ELSEWHERE.upper()])
        self.assertEqual(story.module_list_text(self.state, {k: v for k, v in CONTENT.items() if k != 'ModuleIndex'}), lines)

    def test_the_windows_list_offers_only_what_can_be_started_in_the_same_order(self):
        from splithorizon import moves
        every = [r for _, rows in story.module_groups(self.state, CONTENT) for r in rows if r['Mark'] == 'open']
        shown = []
        for page in range(1, moves.module_pages(self.game) + 1):       # N20: every open module, on some page
            shown += [m for m in moves._screen_modules(self.game, page)['Moves'] if not m['Command'].startswith('screen:')]
        self.assertEqual([m['Command'] for m in shown], ['start %s' % r['Prefix'] for r in every])
        self.assertIn('Start The Long Bowl (Neon Row, from Vendor)', [m['Label'] for m in shown])
        self.state['Module'] = 'nra'
        self.assertEqual([m['Command'] for m in moves._screen_modules(self.game)['Moves']], ['leave'])


try:
    import tkinter
    from splithorizon import window
    _root = tkinter.Tk()
    _root.destroy()
    HAVE_TK = True
except Exception:                                   # no Tk, or no screen
    HAVE_TK = False


@unittest.skipUnless(HAVE_TK, 'needs Tk and a screen')
class ReadAloudSwitchTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.root = tkinter.Tk()
        self.app = window.App(self.root, tkinter, saves_folder=self.folder.name, confirm=lambda question: True,
                              speaker=lambda text: 1, stopper=lambda *a: None)
        self.app.tutorial_pick = False
        self.app.start(); self.root.update()
        self.app._leave_splash(); self.root.update()
        self.app.new_runner('reader'); self.wait()

    def tearDown(self):
        try:
            self.root.destroy()
        except tkinter.TclError:
            pass
        self.folder.cleanup()

    def wait(self):
        import time
        end = time.time() + 5
        while time.time() < end:
            self.root.update()
            if self.app.busy is None and self.app.game is not None:
                return
            time.sleep(0.01)

    def log(self):
        return self.app.log.get('1.0', 'end')

    def test_switching_it_on_turns_the_locks_to_codes_and_says_how_to_go_back(self):
        app = self.app
        self.assertIsNotNone(app.game)
        app.game['State']['Puzzles'] = 'mixed'
        app.read_var.set(False); app._read_toggled(); self.wait()
        self.assertEqual(app.game['State']['Puzzles'], 'mixed', 'switching it off changes nothing')
        self.assertNotIn('the locks are codes now', self.log())
        app.read_var.set(True); app._read_toggled(); self.wait()
        self.assertEqual(app.game['State']['Puzzles'], 'code')
        self.assertIn('the locks are codes now', self.log())
        self.assertIn('Puzzles: mixed brings the drawn ones back', self.log())

    def test_while_a_move_is_being_worked_out_it_promises_nothing(self):
        app = self.app
        app.game['State']['Puzzles'] = 'mixed'
        app.read_var.set(False); app._read_toggled(); self.wait()
        app.busy = object()
        try:
            app.read_var.set(True); app._read_toggled()
        finally:
            app.busy = None
        self.assertEqual(app.game['State']['Puzzles'], 'mixed')
        self.assertNotIn('the locks are codes now', self.log(), 'it could not send the line, so it does not say it did')

    def test_a_player_who_chose_drawn_locks_with_the_voice_on_keeps_them(self):
        app = self.app
        app.read_var.set(True); app._read_toggled(); self.wait()
        app.send('puzzles mixed'); self.wait()
        self.assertEqual(app.game['State']['Puzzles'], 'mixed', 'the setting is still the player\'s')
        before = self.log().count('the locks are codes now')
        app._status(); self.wait()
        self.assertEqual((app.game['State']['Puzzles'], self.log().count('the locks are codes now')), ('mixed', before), 'only the switch does it')
        app.game['State']['Puzzles'] = 'code'
        app.read_var.set(False); app._read_toggled(); app.read_var.set(True); app._read_toggled(); self.wait()
        self.assertEqual(self.log().count('the locks are codes now'), before, 'already codes: nothing to say')


if __name__ == '__main__':
    unittest.main()

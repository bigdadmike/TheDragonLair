"""NetRunner N20 (2026-12-02): the Modules screen paged like the dealers'. Gandor 2026-12-01 08:13: "the Modules screen
shows twelve and DROPS the rest ... That is not a cap, it is a module the player can never reach. Page it the same way
as Dealers." Before this, a new runner had nineteen open and the window offered twelve."""
import tempfile
import unittest

from helpers import ROOT  # noqa: F401  (puts the game on the path)
from splithorizon import console, moves, story, window
from test_window import DISPLAY, tkinter


def start(role='decker', seed=7):
    game, _ = console.start('michael', seed, role=role)
    k = 0
    while console.prompt(game) == 'choice' and k < 20:
        console.command(game, '1')
        k += 1
    return game


def starts(model):
    return [m['Command'] for m in model['Moves'] if m['Command'].startswith('start ')]


def open_ones(game):
    return ['start %s' % r['Prefix'] for _, rows in story.module_groups(game['State'], game['Content']) for r in rows if r['Mark'] == 'open']


class ThePages(unittest.TestCase):
    def test_a_new_runner_can_reach_every_open_module(self):
        game = start()
        want = open_ones(game)
        self.assertEqual(len(want), 19, 'a new decker on seed 7: nineteen open, seven of them past the old cut')
        self.assertEqual(moves.module_pages(game), 2)
        seen = []
        for n in (1, 2):
            model = moves.moves(game, 'modules:%d' % n)
            seen += starts(model)
            self.assertTrue(model['Title'].endswith(' Page %d of 2.' % n), model['Title'])
            self.assertEqual(model['Moves'][-1]['Command'], 'board')
        self.assertEqual(seen, want, "all of them, once each, in the list's order")
        self.assertEqual(len(starts(moves.moves(game, 'modules:1'))), 12)

    def test_more_and_back_and_the_plain_screen_is_page_one(self):
        game = start()
        turn = lambda n: [(m['Label'], m['Command']) for m in moves.moves(game, 'modules:%d' % n)['Moves'] if m['Command'].startswith('screen:')]
        self.assertEqual(turn(1), [('More (page 2 of 2)', 'screen:modules:2')])
        self.assertEqual(turn(2), [('Back to page 1', 'screen:modules:1')])
        self.assertEqual(moves.moves(game, 'modules'), moves.moves(game, 'modules:1'))
        self.assertEqual(moves.moves(game, 'modules:9'), moves.moves(game, 'modules:2'), 'past the end is the last page')

    def test_in_a_module_it_is_one_line_and_no_pages(self):
        game = start()
        console.command(game, 'start tut')
        self.assertTrue(game['State']['Pending'], 'its first scene is up: the board waits for it')
        model = moves._screen_modules(game)
        self.assertEqual([m['Command'] for m in model['Moves']], ['leave'])
        self.assertEqual(model['Title'], 'Side-campaigns and side quests. One at a time.')

    def test_a_page_seven_onwards_module_really_starts(self):
        game = start()
        last = starts(moves.moves(game, 'modules:2'))[-1]
        out = console.command(game, last)
        self.assertEqual(game['State']['Module'], last.split()[1], out)

    def test_the_dealers_screen_is_as_it_was(self):
        game = start()
        game['State']['Credits'] = 20000
        model = moves.moves(game, 'dealers:2')
        self.assertTrue(model['Title'].startswith('The dealers, by kind. 20000 credits in hand. Page 2 of'))
        self.assertIn(('Back to page 1', 'screen:dealers:1'), [(m['Label'], m['Command']) for m in model['Moves']])

    def test_only_the_paged_screens_take_a_page(self):
        self.assertEqual(moves.PAGED, ('dealers', 'modules'))
        self.assertTrue(window.screen_page('screen:modules:2'))
        self.assertFalse(window.screen_page('screen:shop:2'), 'a screen that is not paged does not turn')
        game = start()
        self.assertEqual(moves.moves(game, 'shop:2'), moves.moves(game), 'and the rules side sends it to the board')


@unittest.skipUnless(DISPLAY, 'SKIPPED: no tkinter or no display here, so the window was NOT opened by this run')
class InTheWindow(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.root = tkinter.Tk()
        self.app = window.App(self.root, tkinter, saves_folder=self.folder.name, confirm=lambda question: True,
                              speaker=lambda text: 1, stopper=lambda *a: None)
        self.app.tutorial_pick = False

    def tearDown(self):
        try:
            self.root.destroy()
        except tkinter.TclError:
            pass
        self.folder.cleanup()

    def test_turn_to_page_two_and_start_one_from_there(self):
        app, root = self.app, self.root
        app.settings['skip_splash'] = True
        app.start()
        app.new_runner('Finch', seed=7)
        app.do('2')
        app.do('screen:modules'); root.update()
        texts = lambda: [w.cget('text') for w in app.move_buttons()]
        self.assertIn('More (page 2 of 2)', texts()[-2])
        log = app.log.get('1.0', 'end')
        app.move_buttons()[-2].event_generate('<Button-1>'); root.update()
        self.assertEqual(app.screen, 'modules:2')
        self.assertEqual(app.log.get('1.0', 'end'), log, 'turning the page prints nothing')
        self.assertIn('Back to page 1', texts()[-2])
        app.move_buttons()[0].event_generate('<Button-1>'); root.update()
        self.assertNotEqual(app.game['State']['Module'], '', 'started a module that used to be past the cut')


if __name__ == '__main__':
    unittest.main()

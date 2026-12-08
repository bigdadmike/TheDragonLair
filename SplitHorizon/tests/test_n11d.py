"""NetRunner N11d (2026-12-01): Gandor's 21:18 ruling on N11b. The Dealers plate sits with the other places that sell
you things, and the dealers screen is paged at twelve and grouped by kind."""
import re
import tempfile
import unittest

from helpers import ROOT  # noqa: F401 (puts the game on the path)
from splithorizon import console, gear, moves, window
from test_window import DISPLAY, tkinter


def start(credits=20000):
    game, _ = console.start('michael', 7, role='decker')
    k = 0
    while console.prompt(game) == 'choice' and k < 20:
        console.command(game, '1')
        k += 1
    game['State']['Credits'] = credits
    return game


def things(model):
    return [m for m in model['Moves'] if not m['Command'].startswith('screen:') and m['Command'] != 'board']


class ThePlate(unittest.TestCase):
    def test_dealers_sits_after_stores(self):
        labels = [label for label, _ in dict(window.RIBBON)['CITY']]
        self.assertEqual(labels[:4], ['Shop', 'Stores', 'Dealers', 'Pawn'])
        self.assertEqual(labels.count('Dealers'), 1)
        self.assertEqual(labels[-1], 'Modules')

    def test_a_page_is_a_screen_the_window_turns_without_a_word(self):
        self.assertTrue(window.screen_page('screen:dealers:2'))
        for not_one in ('screen:dealers', 'screen:job:2', 'screen:nowhere:2', 'screen:dealers:two', 'dealers:2', 'screen:dealers:2:3'):
            self.assertFalse(window.screen_page(not_one), not_one)


class ThePages(unittest.TestCase):
    def test_twelve_to_a_page_and_every_thing_on_exactly_one(self):
        game = start()
        rows = moves._dealer_rows(game)
        self.assertTrue(12 < len(rows) <= 24, 'what a new decker with money is offered is two pages (%d things)' % len(rows))
        pages = moves.dealer_pages(game)
        self.assertEqual(pages, -(-len(rows) // 12))
        seen = []
        for n in range(1, pages + 1):
            model = moves.moves(game, 'dealers:%d' % n)
            page = things(model)
            self.assertEqual(len(page), 12 if n < pages else len(rows) - 12 * (pages - 1))
            self.assertTrue(model['Title'].endswith(' Page %d of %d.' % (n, pages)), model['Title'])
            self.assertEqual(model['Moves'][-1]['Command'], 'board')
            seen += [m['Command'] for m in page]
        self.assertEqual(seen, [m['Command'] for m in rows])
        self.assertEqual(moves.DEALER_PAGE, 12)

    def test_more_and_back(self):
        game = start()
        turn = lambda n: [(m['Label'], m['Command']) for m in moves.moves(game, 'dealers:%d' % n)['Moves'] if m['Command'].startswith('screen:')]
        self.assertEqual(turn(1), [('More (page 2 of 2)', 'screen:dealers:2')])
        self.assertEqual(turn(2), [('Back to page 1', 'screen:dealers:1')])
        keep, count = moves.DEALER_PAGE, len(moves._dealer_rows(game))
        moves.DEALER_PAGE = 5                   # a longer list, the cheap way: the same things at five to a page
        try:
            last = moves.dealer_pages(game)
            self.assertEqual(last, -(-count // 5))
            self.assertGreaterEqual(last, 4)
            self.assertEqual(turn(2), [('More (page 3 of %d)' % last, 'screen:dealers:3'), ('Back to page 1', 'screen:dealers:1')])
            self.assertEqual(turn(3), [('More (page 4 of %d)' % last, 'screen:dealers:4'), ('Back to page 2', 'screen:dealers:2')])
            self.assertEqual(turn(last), [('Back to page %d' % (last - 1), 'screen:dealers:%d' % (last - 1))])
            self.assertEqual(len(things(moves.moves(game, 'dealers:%d' % last))), count - 5 * (last - 1))
        finally:
            moves.DEALER_PAGE = keep

    def test_the_plain_screen_is_page_one_and_a_page_too_far_is_the_last(self):
        game = start()
        pages = moves.dealer_pages(game)
        self.assertEqual(moves.moves(game, 'dealers'), moves.moves(game, 'dealers:1'))
        self.assertEqual(moves.moves(game, 'dealers:99'), moves.moves(game, 'dealers:%d' % pages))
        self.assertEqual(moves.moves(game, 'dealers:0'), moves.moves(game, 'dealers:1'))

    def test_a_short_list_has_one_page_and_says_nothing_of_pages(self):
        game = start(credits=150)
        model = moves.moves(game, 'dealers')
        self.assertEqual(moves.dealer_pages(game), 1)
        self.assertLessEqual(len(things(model)), 12)
        self.assertEqual(model['Title'], 'The dealers, by kind. 150 credits in hand.')
        self.assertFalse([m for m in model['Moves'] if m['Command'].startswith('screen:')])
        broke = start(credits=0)
        self.assertEqual([m['Command'] for m in moves.moves(broke, 'dealers')['Moves']], ['board'])
        self.assertEqual(moves.dealer_pages(broke), 1)


class TheOrder(unittest.TestCase):
    def test_carried_first_then_the_kinds_as_ruled_cheapest_first_within_one(self):
        game = start()
        c = game['Content']
        console.command(game, 'dealer teru buy con-01')
        rows = moves._dealer_rows(game)
        self.assertEqual(rows[0]['Command'], 'gear use con-01', 'what you carry is first')
        self.assertEqual(moves.DEALER_KINDS, ('cyberware', 'wetware', 'skill chips', 'gadgets', 'consumables'))
        buys = [m for m in rows if m['Command'].startswith('dealer ')]
        keys = []
        for m in buys:
            it = gear.item(c, m['Command'].split()[-1])
            kind = moves.DEALER_KINDS.index(it['Kind']) if it['Kind'] in moves.DEALER_KINDS else 5
            keys.append((kind, int(re.search(r', (\d+) cr', m['Label']).group(1)), it['Id']))
        self.assertEqual(keys, sorted(keys))
        self.assertEqual(sorted({k[0] for k in keys}), [0, 1, 2, 3, 4, 5], 'all five ruled kinds, and the one the ruling did not name')
        self.assertEqual(gear.item(c, buys[-1]['Command'].split()[-1])['Kind'], 'weapons and armour', 'a kind the ruling did not name goes last')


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

    def test_turning_the_page_prints_nothing_and_a_buy_keeps_the_page(self):
        app, root = self.app, self.root
        app.settings['skip_splash'] = True
        app.start()
        app.new_runner('Finch', seed=7)
        app.do('2')
        app.game['State']['Credits'] = 20000
        app.do('screen:dealers'); root.update()
        self.assertEqual(app.tab, 'CITY')
        texts = lambda: [w.cget('text') for w in app.move_buttons()]
        count = len(moves._dealer_rows(app.game))
        self.assertEqual(len(texts()), 12 + 2, 'twelve things, More, Back to the board')
        self.assertIn('More (page 2 of 2)', texts()[-2])
        log = app.log.get('1.0', 'end')
        app.move_buttons()[-2].event_generate('<Button-1>'); root.update()
        self.assertEqual(app.screen, 'dealers:2')
        self.assertEqual(app.log.get('1.0', 'end'), log, 'turning the page is not a line in the console')
        self.assertIn('Back to page 1', texts()[-2])
        self.assertEqual(len(texts()), count - 12 + 2)
        self.assertTrue(app.plates['Dealers'])
        lit = lambda tag: [app.ribbon.itemcget(i, 'fill') for i in app.ribbon.find_withtag(tag) if app.ribbon.type(i) == 'text']
        self.assertEqual(lit('plate-screen-dealers'), ['#FFC56A'], 'the Dealers plate stays lit on page two')
        self.assertNotEqual(lit('plate-screen-stores'), ['#FFC56A'])
        credits = int(app.game['State']['Credits'])
        app.move_buttons()[0].event_generate('<Button-1>'); root.update()
        self.assertLess(int(app.game['State']['Credits']), credits, 'bought from page two')
        self.assertEqual(app.screen, 'dealers:2', 'and you are still on page two')
        app.do('screen:dealers:1'); root.update()
        self.assertEqual(app.screen, 'dealers:1')
        app.do('board'); root.update()
        self.assertEqual(app.screen, '')


if __name__ == '__main__':
    unittest.main()

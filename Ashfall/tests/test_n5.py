"""NetRunner N5 (2026-11-30, Doc's 18:12 order). Two things Dexter found in play, and Gandor's Ashfall 3:
the Old World thing keeps its code, its spent guesses and its one study when it is put away; the log says what was
really handed over; the puzzle can be played and followed with no picture, by numbered replies and by ear."""
import os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ashfall import chargen, game, puzzle, rng

ITEM = 'Humming cylinder'
OPEN = 'puzzle Humming_cylinder %s'


def table(seed=11, role='tinker'):
    rng.init(seed)
    ch = chargen.quick('changed', role, 'vault', 'Dex', 'p1')
    st, _ = game.new_game(ch, seed=seed, tutor=False, start='hollow:square')
    chargen.add_item(ch, ITEM, 1)
    return st, ch


def wrong(code):
    """Four marks that are not the code."""
    return [next(s for s in puzzle.SYMBOLS if s != code[0])] + list(code[1:])


class PutAway(unittest.TestCase):
    def test_put_away_and_taken_out_again_it_is_the_same_thing(self):
        st, ch = table()
        first = game.command(st, OPEN % ch['Id'])
        self.assertNotIn('It is as you left it.', first)
        code = list(st['Puzzle']['Code'])
        game.command(st, 'hint')
        game.command(st, 'guess ' + ' '.join(wrong(code)))
        shown = dict(st['Puzzle']['Shown'])
        away = game.command(st, 'giveup')
        self.assertEqual(away[0], 'You put it away for now. It will be as you left it: 5 guesses left.')
        self.assertEqual(game.mode(st), 'story')
        for visit in range(3):
            again = game.command(st, OPEN % ch['Id'])
            p = st['Puzzle']
            self.assertIn('It is as you left it.', again)
            self.assertEqual((p['Code'], p['Shown'], p['Hinted'], p['Picks']), (code, shown, True, []), 'the code, what was learned, the study')
            self.assertEqual(len(p['Guesses']), 1 + visit, 'guesses spent stay spent')
            self.assertEqual(puzzle.studies(p), 1, 'the study is not handed back (N6: a second one costs an hour, see test_n6)')
            self.assertIn(('Study it again: an hour and one water (Tech or Lore, DC 15)', 'hint'), game.options(st))
            game.command(st, 'guess ' + ' '.join(wrong(code)))
            game.command(st, 'pick Gear')
            self.assertEqual(game.command(st, 'giveup')[0], 'You put it away for now. It will be as you left it: %d guess%s left.' % (4 - visit, 'es' if 4 - visit != 1 else ''))
        self.assertEqual(st['PuzzleKept'][ITEM]['Picks'], [], 'a half-made pick is not kept')

    def test_each_thing_keeps_its_own(self):
        st, ch = table()
        chargen.add_item(ch, 'Cold rod with a trigger', 1)
        game.command(st, OPEN % ch['Id'])
        one = list(st['Puzzle']['Code'])
        game.command(st, 'hint'); game.command(st, 'giveup')
        game.command(st, 'puzzle Cold_rod_with_a_trigger %s' % ch['Id'])
        self.assertFalse(st['Puzzle']['Hinted'], 'a thing never tried is new')
        self.assertFalse(st['Puzzle'].get('Back'))
        game.command(st, 'giveup')
        self.assertEqual(sorted(st['PuzzleKept']), ['Cold rod with a trigger', ITEM])
        game.command(st, OPEN % ch['Id'])
        self.assertEqual((st['Puzzle']['Code'], st['Puzzle']['Hinted']), (one, True))
        self.assertEqual(sorted(st['PuzzleKept']), ['Cold rod with a trigger'], 'the one in hand is not also on the shelf')

    def test_whoever_takes_it_out_is_the_one_working_on_it(self):
        st, ch = table()
        friend = chargen.quick('pure', 'rover', 'caravan', 'Ash', 'p2')
        st['Party'].append(friend)
        game.command(st, OPEN % ch['Id'])
        code = list(st['Puzzle']['Code'])
        game.command(st, 'giveup')
        ch['Inventory'].pop(ITEM)
        chargen.add_item(friend, ITEM, 1)
        game.command(st, OPEN % 'p2')
        self.assertEqual((st['Puzzle']['Who'], st['Puzzle']['Code']), ('p2', code))
        game.command(st, 'guess ' + ' '.join(code))
        self.assertNotIn(ITEM, friend['Inventory'])
        self.assertEqual(len(friend['Known']), 1, 'it wakes in the hands that solved it')

    def test_solved_it_is_done_with(self):
        st, ch = table()
        game.command(st, OPEN % ch['Id'])
        game.command(st, 'giveup')
        game.command(st, OPEN % ch['Id'])
        game.command(st, 'guess ' + ' '.join(st['Puzzle']['Code']))
        self.assertEqual(st['Puzzle']['Status'], 'solved')
        self.assertEqual(st.get('PuzzleKept'), {})
        self.assertNotIn(ITEM, ch['Inventory'])

    def test_a_misfire_and_it_waits_for_a_nights_rest_then_it_is_a_new_code(self):
        st, ch = table()
        game.command(st, OPEN % ch['Id'])
        code = list(st['Puzzle']['Code'])
        real = puzzle.rng.randint
        puzzle.rng.randint = lambda lo, hi: 5 if (lo, hi) == (1, 20) else real(lo, hi)      # the quiet misfire
        try:
            for _ in range(puzzle.GUESSES):
                out = game.command(st, 'guess ' + ' '.join(wrong(code)))
        finally:
            puzzle.rng.randint = real
        self.assertIn('You can try again after a rest.', out)
        self.assertEqual((st['Puzzle']['Status'], st['PuzzleRest']), ('failed', {ITEM: st['Day']}))
        self.assertNotIn(ITEM, st.get('PuzzleKept', {}), 'a failed try is not kept')
        self.assertFalse(any(c.startswith('puzzle ') for _, c in game.options(st)), 'not offered the same day')
        self.assertEqual(game.command(st, OPEN % ch['Id']), ['The humming cylinder is still warm from the misfire. Try it again after a night\'s rest.'])
        self.assertEqual(game.mode(st), 'story')
        game.rest(st, long=False)
        self.assertFalse(puzzle.can_open(st, ITEM), 'a short rest is not a night')
        game.rest(st, long=True)
        self.assertTrue(any(c == OPEN % ch['Id'] for _, c in game.options(st)))
        game.command(st, OPEN % ch['Id'])
        self.assertEqual((st['Puzzle']['Guesses'], st['Puzzle']['Hinted'], st['Puzzle'].get('Back')), ([], False, None), 'a fresh try')

    def test_a_thing_that_blows_leaves_nothing_to_wait_for(self):
        st, ch = table()
        game.command(st, OPEN % ch['Id'])
        code = list(st['Puzzle']['Code'])
        real = puzzle.rng.randint
        puzzle.rng.randint = lambda lo, hi: 20 if (lo, hi) == (1, 20) else real(lo, hi)
        try:
            for _ in range(puzzle.GUESSES):
                game.command(st, 'guess ' + ' '.join(wrong(code)))
        finally:
            puzzle.rng.randint = real
        self.assertNotIn(ITEM, ch['Inventory'])
        self.assertEqual(st.get('PuzzleRest', {}), {})

    def test_a_save_keeps_the_places_as_numbers(self):
        st, ch = table()
        game.command(st, OPEN % ch['Id'])
        st['Puzzle']['Shown'] = {2: st['Puzzle']['Code'][2]}
        chargen.add_item(ch, 'Cold rod with a trigger', 1)
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 's.json')
            game.save(st, path)
            mid = game.load(path)
            self.assertEqual(mid['Puzzle']['Shown'], {2: st['Puzzle']['Code'][2]})
            self.assertEqual(puzzle.bot_guess(mid)[2], st['Puzzle']['Code'][2], 'the solver uses what is shown')
            game.command(st, 'giveup')
            game.save(st, path)
            back = game.load(path)
        self.assertEqual(back['PuzzleKept'][ITEM]['Shown'], {2: st['PuzzleKept'][ITEM]['Code'][2]})
        game.command(back, OPEN % ch['Id'])
        self.assertIn('Known: place 3 is the %s.' % back['Puzzle']['Code'][2], puzzle.board(back['Puzzle']))


class ByEar(unittest.TestCase):
    def test_the_board_in_words(self):
        p = {'Item': ITEM, 'Code': ['Gear', 'Bolt', 'Eye', 'Leaf'], 'Shown': {}, 'Picks': [], 'Hinted': False, 'Status': 'on', 'Guesses': []}
        self.assertEqual(puzzle.board(p), ['THE HUMMING CYLINDER wants a code of 4 marks. The marks: Gear, Bolt, Eye, Leaf, Star, Drop. A mark can come more than once.',
                                           'LIT is a right mark in the right place. WARM is a right mark in the wrong place.',
                                           'Known: no place yet.', '6 guesses left.'])
        p['Guesses'] = [{'G': ['Gear', 'Gear', 'Leaf', 'Star'], 'Lit': 1, 'Warm': 1}, {'G': ['Drop'] * 4, 'Lit': 0, 'Warm': 0}]
        p['Shown'] = {'3': 'Leaf', 0: 'Gear'}                      # a place may come back from a save as text
        p['Picks'] = ['Gear', 'Bolt']
        self.assertEqual(puzzle.board(p, intro=False), ['Try 1: Gear, Gear, Leaf, Star. 1 LIT, 1 WARM.', 'Try 2: Drop, Drop, Drop, Drop. 0 LIT, 0 WARM.',
                                                        'Known: place 1 is the Gear, place 4 is the Leaf.', 'Your pick so far: Gear, Bolt. 2 more.', '4 guesses left.'])
        p['Picks'] = ['Gear', 'Bolt', 'Eye', 'Leaf']
        self.assertIn('Your pick so far: Gear, Bolt, Eye, Leaf. That is all 4: try it.', puzzle.board(p))
        p['Guesses'] = p['Guesses'] * 2 + p['Guesses'][:1]
        self.assertEqual(puzzle.board(p)[-1], '1 guess left.')

    def test_opening_it_says_the_whole_board(self):
        st, ch = table()
        lines = game.command(st, OPEN % ch['Id'])
        self.assertEqual(lines[0], 'Dex turns the humming cylinder over. Six marks on its side: Gear, Bolt, Eye, Leaf, Star, Drop. It wants a code of four.')
        self.assertEqual(lines[1:4], ['LIT is a right mark in the right place. WARM is a right mark in the wrong place.', 'Known: no place yet.', '6 guesses left.'])

    def test_every_move_is_a_numbered_reply_and_never_more_than_nine(self):
        st, ch = table()
        game.command(st, OPEN % ch['Id'])
        opts = game.options(st)
        self.assertEqual([c for _, c in opts], ['pick %s' % s for s in puzzle.SYMBOLS] + ['board', 'hint', 'giveup'])
        self.assertEqual(opts[0][0], 'Gear (place 1)')
        game.command(st, 'pick Bolt')
        opts = game.options(st)
        self.assertEqual((opts[0][0], opts[6]), ('Gear (place 2)', ('Take back the Bolt', 'unpick')))
        for s in ('Eye', 'Eye', 'Drop'):
            self.assertLessEqual(len(game.options(st)), 9, 'the window gives number keys to nine replies')
            game.command(st, 'pick %s' % s)
        self.assertEqual(game.options(st), [('Try it: Bolt, Eye, Eye, Drop', 'try'), ('Take back the Drop', 'unpick'), ('Clear the pick and start again', 'clear'),
                                            ('Hear the board again', 'board'), ('Study it first (Tech or Lore, DC 13): may reveal a symbol', 'hint'), ('Give up for now', 'giveup')])

    def test_picking_and_taking_back(self):
        st, ch = table()
        game.command(st, OPEN % ch['Id'])
        self.assertEqual(game.command(st, 'unpick'), ['Nothing is picked yet.'])
        self.assertEqual(game.command(st, 'pick gear'), ['Place 1: Gear. 3 more.'])
        self.assertEqual(game.command(st, 'pick Spoon'), ['? the marks are Gear, Bolt, Eye, Leaf, Star, Drop'])
        self.assertEqual(game.command(st, 'pick'), ['? pick four marks (pick Gear), then try'])
        self.assertEqual(game.command(st, 'pick LEAF'), ['Place 2: Leaf. 2 more.'])
        self.assertEqual(game.command(st, 'unpick'), ['You take back the Leaf. Your pick so far: Gear.'])
        self.assertEqual(game.command(st, 'unpick'), ['You take back the Gear. Nothing is picked now.'])
        self.assertEqual(game.command(st, 'try'), ['Pick 4 symbols.'])
        self.assertEqual(st['Puzzle']['Guesses'], [], 'a short pick costs no guess')
        for s in ('Star', 'Star', 'Drop'):
            game.command(st, 'pick %s' % s)
        self.assertEqual(game.command(st, 'pick Eye'), ['Place 4: Eye. Your pick: Star, Star, Drop, Eye. Try it, or take one back.'])
        self.assertEqual(game.command(st, 'pick Eye'), ['You have picked all 4: Star, Star, Drop, Eye. Try it, or take one back.'])
        self.assertEqual(game.command(st, 'clear'), ['The pick is cleared.'])
        self.assertEqual(st['Puzzle']['Picks'], [])
        self.assertEqual(game.command(st, 'board')[-2:], ['Known: no place yet.', '6 guesses left.'])
        self.assertEqual(game.command(st, 'dance'), ['? pick four marks (pick Gear), then try'])

    def test_a_try_says_the_tries_so_far_and_what_is_known(self):
        st, ch = table()
        game.command(st, OPEN % ch['Id'])
        code = st['Puzzle']['Code']
        st['Puzzle']['Shown'] = {1: code[1]}
        guess = wrong(code)
        for s in guess:
            game.command(st, 'pick %s' % s)
        out = game.command(st, 'try')
        lit, warm = puzzle.score(code, guess)
        self.assertEqual(out, ['You press %s: %d LIT, %d WARM.' % (' '.join(guess), lit, warm), '5 guesses left.',
                               'Try 1: %s. %d LIT, %d WARM.' % (', '.join(guess), lit, warm), 'Known: place 2 is the %s.' % code[1]])
        self.assertEqual(st['Puzzle']['Picks'], [], 'the pick is spent')
        game.command(st, 'pick Gear')
        self.assertEqual(game.command(st, 'try'), ['Pick 4 symbols.'], 'a short pick: that and no more')
        game.command(st, 'unpick')
        self.assertEqual(game.options(st)[0], ('Gear (place 1)', 'pick Gear'))

    def test_played_through_by_numbered_replies_alone(self):
        solved = 0
        for seed in range(20, 32):
            st, ch = table(seed)
            said = game.command(st, OPEN % ch['Id'])
            for _ in range(60):
                if game.mode(st) != 'puzzle':
                    break
                p, opts = st['Puzzle'], dict((c, l) for l, c in game.options(st))
                want = puzzle.bot_guess(st)
                step = 'try' if len(p['Picks']) == puzzle.LENGTH else 'pick %s' % want[len(p['Picks'])]
                self.assertIn(step, opts)
                said += game.command(st, step)
            self.assertNotEqual(game.mode(st), 'puzzle', 'it ends')
            solved += st['Puzzle']['Status'] == 'solved'
            for g in st['Puzzle']['Guesses']:
                self.assertIn('You press %s: %d LIT, %d WARM.' % (' '.join(g['G']), g['Lit'], g['Warm']), said, 'every answer was said in the log')
        self.assertGreaterEqual(solved, 8)

    def test_a_scene_that_hands_you_a_thing_says_the_board_too(self):
        st, ch = table()
        game.modules()['hollow']['Scenes']['n5-test'] = {'Text': ['x'], 'Choices': [{'Text': 'Work it out.', 'Puzzle': {'Item': ITEM, 'Then': 'square'}}]}
        try:                                             # a scene made for the test: a choice is the engine's one door
            game.goto(st, 'hollow:n5-test')
            lines = game.command(st, 'choose 0')
        finally:
            del game.modules()['hollow']['Scenes']['n5-test']
        self.assertEqual(game.mode(st), 'puzzle')
        self.assertIn('LIT is a right mark in the right place. WARM is a right mark in the wrong place.', lines)
        self.assertEqual(lines[-1], '6 guesses left.')
        game.command(st, 'hint'); game.command(st, 'giveup')
        game.modules()['hollow']['Scenes']['n5-test'] = {'Text': ['x'], 'Choices': [{'Text': 'Work it out.', 'Puzzle': {'Item': ITEM, 'Then': 'square'}}]}
        try:
            game.goto(st, 'hollow:n5-test')
            lines = game.command(st, 'choose 0')
        finally:
            del game.modules()['hollow']['Scenes']['n5-test']
        self.assertIn('It is as you left it.', lines)
        self.assertTrue(st['Puzzle']['Hinted'])


class HandedOver(unittest.TestCase):
    def test_the_line_says_what_left_the_packs(self):
        self.assertEqual(game.took_line('Water', 1, 1), '- Water')
        self.assertEqual(game.took_line('Water', 10, 10), '- Water x10')
        self.assertEqual(game.took_line('Water', 10, 2), '- Water x2: all you had (10 asked).')
        self.assertEqual(game.took_line('Water', 10, 1), '- Water x1: all you had (10 asked).')
        self.assertEqual(game.took_line('Water', 10, 0), '- Water: you had none to give (10 asked).')
        self.assertEqual(game.took_line('Rope', 1, 0), '- Rope: you had none to give.')

    def test_the_toll_takes_what_it_says_or_says_what_it_took(self):
        """Gandor G5: the toll is half your water, rounded up, enforced and logged with its count."""
        st, ch = table()
        do = game.modules()['tut']['Scenes']['bridge-paid']['Choices'][0]['Do']
        self.assertEqual(do['take_half'], 'Water', 'the toll is half your water (tut.json)')
        for have, line, left in ((12, '- Water x6', 6), (5, '- Water x3', 2), (2, '- Water', 1), (1, '- Water', 0)):
            ch['Inventory'].pop('Water', None)
            chargen.add_item(ch, 'Water', have)
            self.assertEqual(game.effects(st, {'take_half': 'Water'})[0], line)
            self.assertEqual(ch['Inventory'].get('Water', 0), left)

    def test_two_packs_pay_one_price(self):
        st, ch = table()
        friend = chargen.quick('pure', 'rover', 'caravan', 'Ash', 'p2')
        st['Party'].append(friend)
        ch['Inventory']['Water'], friend['Inventory']['Water'] = 3, 4
        self.assertEqual(game.effects(st, {'take': {'Water': 5}}), ['- Water x5'])
        self.assertEqual((ch['Inventory'].get('Water', 0), friend['Inventory'].get('Water', 0)), (0, 2))
        self.assertEqual(game.effects(st, {'take': {'Water': 5}}), ['- Water x2: all you had (5 asked).'])

    def test_a_choice_can_ask_for_a_count(self):
        st, ch = table()
        friend = chargen.quick('pure', 'rover', 'caravan', 'Ash', 'p2')
        st['Party'].append(friend)
        ch['Inventory']['Water'], friend['Inventory']['Water'] = 3, 4
        self.assertTrue(game.shows(st, {'If': {'item': 'Water'}}))
        self.assertTrue(game.shows(st, {'If': {'item': 'Water', 'count': 7}}), 'the party\'s packs together')
        self.assertFalse(game.shows(st, {'If': {'item': 'Water', 'count': 8}}))
        ch['Inventory'].pop('Water'); friend['Inventory'].pop('Water')
        self.assertFalse(game.shows(st, {'If': {'item': 'Water'}}), 'no count: one is still needed')
        self.assertFalse(game.shows(st, {'If': {'item': 'Water', 'count': 0}}))


if __name__ == '__main__':
    unittest.main()

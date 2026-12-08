"""console.py - the game as typed lines: the first ten minutes, a job from the board to the pay, save and load.
Ported by meaning from the reference's Test-SH.Console.ps1 and Test-SH.Campaign.ps1."""
import os
import subprocess
import sys
import tempfile
import unittest

from bot import Bot
from helpers import ROOT
from splithorizon import console, journal, modules, rng, state

CONTENT = console.load_content()


def new_game(seed=7, handle='tester', save_path=''):
    rng.init(seed)
    s = state.new_state(handle, seed, start_skills=CONTENT['SkillStart'])
    return console.new_game(s, CONTENT, save_path)


class FirstMinutesTests(unittest.TestCase):
    def test_the_game_opens_on_the_first_scene(self):
        game, lines = console.start('tester', 7)
        self.assertTrue(lines[0].startswith('SPLIT HORIZON '))
        self.assertIn('---- ACT 1 ----', lines)
        self.assertEqual(lines[-1], 'Type the number of your choice.')
        self.assertEqual((game['State']['Pending'], console.prompt(game)), ('a1-wake', 'choice'))
        self.assertEqual([p for p in CONTENT['ModuleProblems'] if ' ERROR ' in p], [])

    def test_a_scene_waits_for_its_number(self):
        game, _ = console.start('tester', 7)
        self.assertEqual(console.command(game, 'board'), ['Answer the scene first: type the number of your choice.'])
        self.assertEqual(console.command(game, '9'), ['Choose 1 to 2.'])
        lines = console.command(game, '1')
        self.assertEqual(lines[0], '> ' + CONTENT['Story'][0]['Choices'][0]['Text'])
        self.assertEqual(game['State']['Pending'], 'a1-sysop', 'the choice leads to its Next scene')
        console.command(game, '1')
        self.assertEqual((game['State']['Pending'], game['State']['Scenes'], console.prompt(game)), ('', ['a1-wake', 'a1-sysop'], 'board'))
        self.assertEqual(game['State']['Xp'], 20)

    def test_the_board(self):
        game = new_game()
        bot = Bot(game)
        bot.say('board'); bot.answer_pending()
        lines = console.command(game, 'board')
        self.assertTrue(lines[0].startswith('tester   level 1   day 1   credits 400   heat 0/20   cover none'))
        self.assertEqual(lines[1], 'Deck: memory 3/4, integrity 5. Loaded: brk-1, scn-1')
        jobs = [line for line in lines if line[:5].strip().rstrip('.').isdigit()]
        self.assertEqual(len(jobs), 5, 'two story jobs and three contracts')
        self.assertTrue(jobs[0].endswith('[story]') and 'Delta Pawn and Loan' in jobs[0] and 'pays   300' in jobs[0])
        self.assertEqual(console.command(game, 'board'), lines, 'the board of a day does not change when looked at')
        self.assertEqual(console.command(game, 'take 9'), ['? no such job. Type a number from the board.'])
        self.assertEqual(console.command(game, 'dance'), ['? unknown command: dance  (type help)'])
        self.assertEqual(console.command(game, ''), [])
        self.assertEqual(console.command(game, 'say "x'), ['? Unterminated quote'])


class FirstJobTests(unittest.TestCase):
    def setUp(self):
        self.game = new_game()
        self.bot = Bot(self.game)
        self.bot.say('board'); self.bot.answer_pending()

    def test_jack_in_look_around_and_leave(self):
        game = self.game
        lines = console.command(game, '1')
        self.assertIn('Connecting to Delta Pawn and Loan. Copy the customer ledger.', lines)
        self.assertEqual(console.prompt(game), 'tester@n1')
        self.assertIn('  n2   Junction   ICE ?', lines)
        self.assertEqual(game['Run']['TraceMax'], 50, '40 and 10 for the handshake')
        scan = console.command(game, 'ls')
        self.assertEqual(scan[0], 'TideGauge scanned 1 node(s).')
        self.assertEqual(scan[1], '  n2   Junction   Clay Tile (Barrier 2, logic) ACTIVE')
        self.assertEqual(scan[2], '  trace 2/50  alarm 0/10  deck 5/5')
        self.assertEqual(console.command(game, 'cd n2')[0], '! blocked by Clay Tile')
        self.assertEqual(console.command(game, 'cd n9')[0], '! not linked: n9')
        self.assertEqual(console.command(game, 'connect'), ['? connect to which node: n2'])
        self.assertEqual(console.command(game, 'save'), ['You are jacked in. jackout (or exit) leaves the system; quit and save work from the board.'])
        self.assertEqual(console.command(game, 'frobnicate'), ['? unknown command: frobnicate  (type help; to use a program, type its name)'])
        self.assertEqual(len(console.command(game, 'help')), 17)        # 11, the mage's line, read, jam, use (N13), and the topics line (Scribe's help)
        self.assertEqual(console.command(game, 'man rustkey')[0], 'RUSTKEY(1)')
        self.assertEqual(console.command(game, 'sudo ls'), ['tester is not in the sudoers file. This incident will be reported. (alarm +1)'])
        out = console.command(game, 'exit')
        self.assertEqual(out[0], 'Jacked out.')
        self.assertIn('Out without the objective. No payout.', out)
        self.assertTrue(any(line.startswith('ACHIEVEMENT  ') for line in out), 'sudo')
        self.assertIsNone(game['Run'])
        self.assertEqual((game['State']['Day'], game['State']['Runs'], game['State']['Wins'], game['State']['Credits']), (2, 1, 0, 400))
        self.assertTrue(out[-1].startswith('Type a job number to connect.'), 'back on the board')

    def test_the_handshake_from_the_keyboard(self):
        game = self.game
        console.command(game, 'puzzles code')        # the code handshake on every ICE (this test reads its digits)
        console.command(game, '1')
        opened = console.command(game, 'rustkey')
        self.assertTrue(opened[0].startswith('HANDSHAKE  RustKey against Clay Tile: a code of '), opened[0])
        puzzle = game['Run']['Puzzle']
        self.assertEqual(console.command(game, 'cd n2'), ['Finish the handshake first: %d digits (1-%d), or abort. %d guesses left, known %s.' % (
            puzzle['Length'], puzzle['Symbols'], puzzle['GuessesLeft'], ' '.join(puzzle['Known']))])
        self.assertEqual(console.command(game, '9' * puzzle['Length'])[0], '! digits 1-%d only' % puzzle['Symbols'])
        solved = console.command(game, puzzle['Code'])
        self.assertIn('HANDSHAKE ACCEPTED', solved[0])
        self.assertIsNone(game['Run']['Puzzle'])
        self.assertEqual(console.command(game, 'cd n2')[0], 'Moved to n2.')

    def test_the_first_job_done_pays_and_the_story_moves(self):
        game, bot = self.game, self.bot
        self.assertEqual(bot.run_job(1), 'jackedout')
        s = game['State']
        self.assertIn('JOB DONE. Payout 300.', bot.out)
        self.assertEqual((s['Wins'], s['Runs'], s['Day']), (1, 1, 2))
        self.assertIn('done:sys-pawn', s['Flags'])
        self.assertEqual(s['Pending'], 'a1-first-win', 'the first win brings its scene')
        self.assertEqual(bot.out[-1], 'Type the number of your choice.', 'a scene first; the board waits')
        money = [e for e in s['Journal'] if e['Stat'] == 'credits']
        self.assertEqual((money[-1]['Amount'], money[-1]['Kind'], money[-1]['Text']), (300, 'job', 'Delta Pawn and Loan'))
        self.assertEqual(s['Credits'], 400 + 300 - sum(-e['Amount'] for e in money if e['Amount'] < 0))
        self.assertEqual(s['Standing']['washline'], -4, 'the pawn shop is Washline')
        bot.answer_pending()
        board = console.command(game, 'board')
        self.assertFalse(any('Delta Pawn and Loan' in line for line in board), 'a story job is done once')

    def test_a_contract_can_be_done_again_tomorrow(self):
        game, bot = self.game, self.bot
        self.assertEqual(bot.run_job(3), 'jackedout')
        self.assertEqual([f for f in game['State']['Flags'] if f.startswith('done:')], [], 'only a story job is done for good')
        self.assertEqual(game['State']['Wins'], 1)

    def test_waiting_costs_trace_to_the_end(self):
        game = self.game
        console.command(game, '1')
        self.assertEqual(console.command(game, 'wait'), ['You wait. The clock does not.', '  trace 1/50  alarm 0/10  deck 5/5'])
        out = []
        for _ in range(49):
            out = console.command(game, 'sleep')
        self.assertEqual(out[0], 'You waited one tick too long.')
        self.assertIn('TRACED. You pulled the plug with nothing. The client is not pleased. Heat +4.', out)
        self.assertIsNone(game['Run'])

    def test_tier_three_needs_a_jack_and_a_chase_is_short(self):
        game = self.game
        s = game['State']
        s['Module'] = 'he'; s['OpenEncounters'] = ['he-e13|0', 'he-e02|0']
        s['Scenes'] = s['Scenes'] + [scene['Id'] for scene in modules.get_module(CONTENT, 'he')['Scenes']]      # no he scene interrupts
        board = console.command(game, 'board')
        self.assertTrue(board[3].endswith('[he-e13]  (needs a broadband jack)'), board[3])
        self.assertEqual(console.command(game, '1'), ['! that system needs a broadband jack. See implants.'])
        self.assertIsNone(game['Run'])
        console.command(game, '2')
        self.assertEqual(game['Run']['TraceMax'], 30, 'a chase: 20 and 10 for the handshake')
        console.command(game, 'exit')
        s['Implants'] = ['imp-jack']
        self.assertFalse(any('needs a broadband jack' in line for line in console.command(game, 'board')))
        self.assertIn('Connecting to THE HOUSE EDGE. ' + modules.get_module(CONTENT, 'he')['Encounters'][-2]['Objective'], console.command(game, '1'))

    def test_the_same_seed_and_the_same_keys_are_the_same_game(self):
        def play(seed):
            game = new_game(seed)
            bot = Bot(game)
            bot.say('board'); bot.answer_pending()
            for _ in range(4):
                bot.run_job(1); bot.answer_pending()
                if game['Run'] is not None:
                    break
            return bot.out, state.clone(game['State'])
        first, second, other = play(11), play(11), play(12)
        self.assertEqual(first[0], second[0])
        self.assertEqual(first[1], second[1])
        self.assertNotEqual(first[0], other[0])


class CampaignTests(unittest.TestCase):
    """The bot plays the whole story. It reads handshake codes, so this proves the PATH (every act opens, every
    story job can be reached and finished, each ending plays), not that the game is fair to a person."""

    def play(self, seed, ending=1):
        game, _ = console.start('camp', seed)
        bot = Bot(game, choose=lambda scene_id, count: ending if scene_id == 'a6-vault' else 1)
        return game, bot, bot.campaign()

    def test_a_campaign_reaches_the_ending_on_three_seeds(self):
        for seed in (1, 2, 3):
            game, bot, days = self.play(seed)
            s = game['State']
            self.assertTrue(0 < days <= 40, 'seed %d: %d' % (seed, days))
            self.assertEqual((s['Act'], 'ending' in s['Flags'], 'ending' in s['Achievements']), (6, True, True))
            done = [f for f in s['Flags'] if f.startswith('done:')]
            self.assertEqual(done, ['done:sys-pawn', 'done:sys-freight', 'done:sys-clinic', 'done:sys-exchange', 'done:sys-tessellate', 'done:sys-vault'])
            self.assertEqual((s['Pending'], s['PendingEvent'], game['Run']), ('', '', None))
            self.assertEqual(state.check(s), [])
            self.assertFalse([line for line in bot.out if line.startswith('? ') or 'Traceback' in line], 'the bot never typed nonsense')
            self.assertFalse([line for line in console.wrap(bot.out) if len(line) > 118], 'nothing wider than the screen rule')

    def test_each_of_the_four_endings_plays(self):
        last = set()
        for ending in (1, 2, 3, 4):
            game, bot, days = self.play(5, ending)
            self.assertGreater(days, 0, ending)
            self.assertEqual(game['State']['Scenes'][-2], 'a6-vault')
            last.add(game['State']['Scenes'][-1])
        self.assertEqual(last, {'end-release', 'end-erase', 'end-acquire', 'end-walk'})

    def test_every_number_of_a_whole_campaign_is_in_the_journal(self):
        from test_journal import numbers
        game, _ = console.start('books', 8)
        s = game['State']
        s['Journal'] = []
        start, moved = numbers(s), {}
        keep = journal.KEEP
        journal.KEEP = 100000
        try:
            bot = Bot(game)
            self.assertGreater(bot.campaign(), 0)
        finally:
            journal.KEEP = keep
        for entry in s['Journal']:
            moved[entry['Stat']] = moved.get(entry['Stat'], 0) + entry['Amount']
        end = numbers(s)
        for stat in end:
            self.assertEqual(end[stat] - start[stat], moved.get(stat, 0), stat)
        self.assertGreater(len(s['Journal']), 60)

    def test_a_side_quest_from_start_to_finished(self):
        game, _ = console.start('quest', 6)
        bot = Bot(game)
        bot.answer_pending()
        self.assertEqual(console.command(game, 'start nra')[0], 'Side-campaign started: The Long Bowl.')
        s = game['State']
        self.assertGreaterEqual(bot.campaign(days=12, until=lambda st: 'nra' in st['ModulesDone']), 0)
        self.assertIn('Side-campaign finished: nra.', bot.out)
        self.assertEqual((s['Module'], s['OpenEncounters']), ('', []))
        self.assertTrue(any(line.endswith('finished') and line.strip().startswith('nra') for line in console.command(game, 'modules')))

    def test_the_console_wraps_what_is_too_wide(self):
        long = 'HANDSHAKE  ' + 'word ' * 40
        wrapped = console.wrap(['short', long.strip(), '  indented ' + 'x ' * 70, 'two\nlines'])
        self.assertEqual((wrapped[0], wrapped[-2:]), ('short', ['two', 'lines']))
        self.assertEqual(console.wrap(['', 'a', '']), ['', 'a', ''], 'an empty line stays')
        self.assertTrue(all(len(line) <= 118 for line in wrapped))
        self.assertEqual(' '.join(part.strip() for part in wrapped[1:3]), long.strip())
        self.assertTrue(wrapped[3].startswith('  indented') and wrapped[4].startswith('    x'))

    def test_day_one_has_a_city_line_in_the_feed(self):
        game, _ = console.start('feed', 7)
        feed = console.command(game, '2') and console.command(game, 'feed')
        self.assertEqual(len(feed), 1)
        self.assertTrue(feed[0].startswith('day 1: ') and feed[0][7:] in CONTENT['Feed']['city'], feed)
        console.first_feed(game['State'], CONTENT)
        self.assertEqual(len(game['State']['Feed']), 1, 'once')
        again, _ = console.start('feed', 7)
        self.assertEqual(again['State']['Feed'], game['State']['Feed'])


class SaveTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.folder.name, 'run.json')

    def tearDown(self):
        self.folder.cleanup()

    def test_save_quit_load_and_the_game_goes_on_the_same(self):
        def session(after_job_two):
            game, _ = console.start('saver', 21, self.path if after_job_two == 'reload' else '')
            bot = Bot(game)
            if after_job_two != 'reload':
                bot.answer_pending(); bot.run_job(1); bot.answer_pending()
            return game, bot
        whole, whole_bot = session('straight')
        whole_bot.run_job(1); whole_bot.answer_pending()
        first, first_bot = session('straight')
        first['SavePath'] = self.path
        self.assertEqual(console.command(first, 'save'), ['Saved to %s' % self.path])
        self.assertEqual(console.command(first, 'quit'), ['Disconnected. The deck keeps the lights on.'])
        self.assertTrue(first['Quit'])
        rng.init(999)
        again, again_bot = session('reload')
        self.assertEqual(again['State'], first['State'])
        self.assertEqual(console.command(again, 'board'), console.command(first, 'board'), 'the same board after a load')
        rng.init(999)
        state.load(self.path)
        again['SavePath'] = ''
        again_bot.run_job(1); again_bot.answer_pending()
        after_load = rng.state()
        whole['State']['Rng'] = again['State']['Rng']          # 'whole' never saved, so its state never took the count
        self.assertEqual(again['State'], whole['State'], 'played on after a load = played straight through')
        self.assertGreater(after_load['Draws'], again['State']['Rng']['Draws'])

    def test_a_finished_run_saves_by_itself(self):
        game, _ = console.start('auto', 5, self.path)
        bot = Bot(game)
        bot.answer_pending(); bot.run_job(1)
        self.assertIn('(autosaved)', bot.out)
        self.assertEqual(state.load(self.path)['Runs'], 1)
        game2 = new_game()
        self.assertEqual(console.command(game2, 'save')[0], '? no save file set')

    def test_the_console_runs_as_a_program(self):
        result = subprocess.run([sys.executable, '-B', '-W', 'error', '-m', 'splithorizon', 'pipe', '--seed', '7'], cwd=ROOT,
                                input='2\nboard\n1\nls\nexit\nquit\n', capture_output=True, text=True, timeout=120)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, '')
        self.assertIn('Connecting to Delta Pawn and Loan. Copy the customer ledger.', result.stdout)
        self.assertIn('Disconnected. The deck keeps the lights on.', result.stdout)
        bad = subprocess.run([sys.executable, '-B', '-m', 'splithorizon', 'not a name'], cwd=ROOT, input='', capture_output=True, text=True, timeout=120)
        self.assertEqual((bad.returncode, bad.stdout.strip()), (1, 'Cannot start: Handle is not valid'))


if __name__ == '__main__':
    unittest.main()

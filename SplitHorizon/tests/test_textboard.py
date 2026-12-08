"""The drawn puzzles as text (NetRunner N2, 2026-11-30, from Gandor's 16:02 and 16:49 console findings): a CIRCUIT,
BREACH, WAVE or MINEFIELD can be read and played with no picture; the plain console prints the board and starts a
new runner on code handshakes; puzzles and classic answer anywhere and say when they take effect."""
import os
import re
import subprocess
import sys
import tempfile
import unittest

from helpers import ROOT
from splithorizon import console, puzzles, rng, run as run_module

PROGRAM = {'Id': 'brk-1', 'Name': 'RustKey', 'Strength': 3, 'Protocol': 'brute'}


def make(kind_of_ice, strength=3, seed=4):
    rng.init(seed)
    return puzzles.new(PROGRAM, {'Type': kind_of_ice, 'Strength': strength, 'Name': 'Test ICE', 'Protocol': 'logic'}, 'n2')


def grid_rows(lines):
    """The rows of a printed board: {'A': ['NS', 'ES', ...], ...}, marks stripped."""
    rows = {}
    for line in lines:
        found = re.match(r'^  ([A-H]) [ >] +(.*)$', line)
        if found:
            rows[found.group(1)] = [cell for cell in found.group(2).split() if cell not in ('>', '<')]
    return rows


class BoardTests(unittest.TestCase):
    def test_a_circuit_prints_every_tile_and_where_the_power_goes(self):
        p = make('Barrier')
        lines = puzzles.board(p)
        size = p['Size']
        self.assertEqual(lines[0].split(), [str(n) for n in range(1, size + 1)])
        rows = grid_rows(lines)
        self.assertEqual(sorted(rows), list('ABCDEF'[:size]))
        for r in range(size):
            self.assertEqual(rows['ABCDEF'[r]], [p['Grid'][r][c]['Open'] or '-' for c in range(size)], 'row %d is the grid as it stands' % r)
        source, sink = lines[1 + p['Source']], lines[1 + p['Sink']]
        self.assertEqual(source[:5], '  %s >' % 'ABCDEF'[p['Source']])
        self.assertTrue(sink.endswith('  >'))
        self.assertEqual(len([line for line in lines if line.endswith('  >')]), 1, 'one way out')
        self.assertEqual(len([line for line in lines if line[4:5] == '>']), 1, 'one way in')
        self.assertTrue(all(line.isascii() and len(line) <= 118 for line in lines))
        self.assertEqual(len(lines), 1 + size + 2)
        self.assertEqual(len(puzzles.board(p, legend=False)), 1 + size, 'after the first look the two explaining lines are left out')

    def test_the_way_in_and_the_way_out_are_on_their_own_rows(self):
        p = next(q for q in (make('Barrier', seed=n) for n in range(1, 40)) if q['Source'] != q['Sink'])
        lines = puzzles.board(p)
        self.assertEqual(lines[1 + p['Source']][4], '>')
        self.assertTrue(lines[1 + p['Sink']].endswith('  >'))
        self.assertEqual(lines[1 + p['Sink']][4], ' ')
        self.assertFalse(lines[1 + p['Source']].endswith('  >'))

    def test_a_turned_or_locked_tile_shows(self):
        p = make('Barrier')
        before = grid_rows(puzzles.board(p))['B'][1]
        p['Grid'][1][1]['Open'] = puzzles._rotate(p['Grid'][1][1]['Open'])
        after = grid_rows(puzzles.board(p))['B'][1]
        self.assertEqual(after, p['Grid'][1][1]['Open'])
        self.assertNotEqual(sorted(before), sorted(after)) if len(before) != 4 and before not in ('NS', 'EW') else None
        p['Grid'][1][1]['Locked'] = True
        self.assertEqual(grid_rows(puzzles.board(p))['B'][1], p['Grid'][1][1]['Open'] + '*')
        p['Grid'][0][0]['Open'] = ''
        self.assertEqual(grid_rows(puzzles.board(p))['A'][0], '-', 'a blank tile is a dash, so the columns stay')

    def test_a_breach_prints_the_codes_the_line_and_what_is_used(self):
        p = make('Sentry')
        lines = puzzles.board(p)
        size = p['Size']
        rows = grid_rows(lines)
        self.assertEqual([rows['ABCDEF'[r]] for r in range(size)], p['Grid'])
        self.assertTrue(lines[1].endswith('   <'), 'the first pick is from row A, marked')
        self.assertIn('  Wanted, in order: %s. In the buffer: nothing. -- is used.' % ' '.join(p['Target']), lines)
        self.assertIn('Pick from row A now', lines[-1])
        r, c = p['Path'][0]
        p['Picked'].append([r, c]); p['Buffer'].append(p['Grid'][r][c]); p['Line'] = ('col', c)
        lines = puzzles.board(p)
        self.assertEqual(grid_rows(lines)['A'][c], '--')
        self.assertFalse(any(line.endswith('   <') for line in lines))
        marker = lines[1 + size]
        self.assertEqual((marker.strip(), marker.index('^')), ('^', lines[0].index(str(c + 1))), 'the column to pick from is marked under it')
        self.assertIn('In the buffer: %s.' % p['Grid'][r][c], lines[-2])
        self.assertIn('Pick from column %d now' % (c + 1), lines[-1])

    def test_a_wave_says_which_way_each_dial_is_off(self):
        p = make('Tracer')
        p['Mine'], p['Target'], p['Locked'] = {'f': 3, 'a': 5, 'p': 6}, {'f': 5, 'a': 2, 'p': 1}, []
        lines = puzzles.board(p)
        self.assertEqual(lines[0], '  frequency  3 of 8   theirs is higher   (tune f + or tune f -)')
        self.assertEqual(lines[1], '  amplitude  5 of 5   theirs is lower   (tune a + or tune a -)')
        self.assertEqual(lines[2], '  phase      6 of 7   theirs is 3 steps up   (tune p + or tune p -)', 'round the dial: 6, 7, 0, 1')
        self.assertEqual(lines[3], '  Overlap %d percent.' % puzzles.closeness(p))
        p['Mine'] = {'f': 5, 'a': 2, 'p': 2}
        now = puzzles.board(p)
        self.assertTrue('on theirs' in now[0] and 'on theirs' in now[1] and 'theirs is 1 step down' in now[2], now)
        p['Mine']['p'], p['Target']['p'] = 0, 4
        self.assertIn('theirs is 4 steps up', puzzles.board(p)[2])
        p['Target']['p'] = 5
        self.assertIn('theirs is 3 steps down', puzzles.board(p)[2])
        p['Locked'] = ['p']
        self.assertIn('on theirs', puzzles.board(p)[2], 'a dial a hint locked is on theirs')

    def test_a_minefield_never_shows_a_switch_you_have_not_hit(self):
        p = make('Attack')
        lines = puzzles.board(p)
        rows, cols = p['Rows'], p['Cols']
        cells = grid_rows(lines)
        self.assertEqual((len(cells), {len(row) for row in cells.values()}), (rows, {cols}))
        opened = {tuple(x) for x in p['Open']}
        for r in range(rows):
            for c in range(cols):
                mark = cells['ABCDEFGH'[r]][c]
                if (r, c) in opened:
                    self.assertEqual(mark, str(puzzles.near(p, r, c)) if puzzles.near(p, r, c) else '.')
                else:
                    self.assertEqual(mark, '#', 'an unprobed cell says nothing, switch or not')
        hidden = p['Mines'][0]
        p['Flags'].append(list(hidden))
        self.assertEqual(grid_rows(puzzles.board(p))['ABCDEFGH'[hidden[0]]][hidden[1]], 'F')
        p['Flags'] = []
        p['Open'].append(list(hidden))
        self.assertEqual(grid_rows(puzzles.board(p))['ABCDEFGH'[hidden[0]]][hidden[1]], 'X', 'one you hit is shown')
        self.assertIn('column 1 to column %d' % cols, puzzles.board(p)[-1])

    def test_the_code_handshake_has_no_board(self):
        self.assertEqual(puzzles.board({'Kind': 'code'}), [])
        self.assertEqual(puzzles.board({}), [])

    def test_b2_is_two_numbers(self):
        self.assertEqual(puzzles.cell_words(['B2']), ['1', '1'])
        self.assertEqual(puzzles.cell_words(['a1']), ['0', '0'])
        self.assertEqual(puzzles.cell_words(['H8']), ['7', '7'])
        for same in (['1', '1'], ['B0'], ['Z2'], ['B22'], ['B'], [], ['f', '+']):
            self.assertEqual(puzzles.cell_words(same), same)


def in_a_run(mode='mixed', text=True, seed=7):
    """A new runner jacked into the pawn shop with the scan done; the Barrier on n2 is next."""
    game, _ = console.start('Probe', seed)
    game['State']['Puzzles'] = mode
    game['TextBoard'] = text
    for _ in range(12):
        if game['Run'] is not None:
            break
        if game['State']['Pending'] or game['State'].get('PendingEvent'):
            console.command(game, '1')
        else:
            console.command(game, '1')
    console.command(game, 'TideGauge')
    return game


class ConsoleTests(unittest.TestCase):
    def test_a_text_player_sees_the_board_when_it_opens_and_after_every_move(self):
        game = in_a_run()
        opened = console.command(game, 'RustKey n2')
        p = game['Run']['Puzzle']
        self.assertEqual(p['Kind'], 'circuit')
        board = puzzles.board(p)
        self.assertEqual(opened[-len(board):], board, 'the board, with its two explaining lines, when it opens')
        target = next((r, c) for r in range(p['Size']) for c in range(p['Size']) if len(p['Grid'][r][c]['Open']) in (1, 3) or p['Grid'][r][c]['Open'] in ('NE', 'ES', 'SW', 'NW'))
        cell = 'ABCDEF'[target[0]] + str(target[1] + 1)
        was = p['Grid'][target[0]][target[1]]['Open']
        moved = console.command(game, 'rot %s' % cell)
        self.assertTrue(moved[0].startswith('CIRCUIT: rotated %s.' % cell), moved[0])
        self.assertNotEqual(p['Grid'][target[0]][target[1]]['Open'], was)
        self.assertEqual(moved[-(p['Size'] + 1):], puzzles.board(p, legend=False), 'after a move: the grid, without the explaining lines')
        self.assertFalse(any(line.startswith('  | ') for line in moved))
        status = console.command(game, 'status')
        self.assertEqual(status[-len(board):], puzzles.board(p))
        self.assertEqual(console.command(game, 'grid'), [puzzles.title(p)] + puzzles.board(p))
        self.assertEqual(console.command(game, 'rot 0 0')[0][:17], 'CIRCUIT: rotated ', 'the numbers still work')

    def test_the_window_gets_no_board_unless_it_asks(self):
        game = in_a_run(text=False)
        opened = console.command(game, 'RustKey n2')
        self.assertFalse(any(re.match(r'^  [A-F] ', line) for line in opened), 'the window draws its own')
        self.assertFalse(any(re.match(r'^  [A-F] ', line) for line in console.command(game, 'rot 0 0')))
        asked = console.command(game, 'grid')
        self.assertEqual(asked, [puzzles.title(game['Run']['Puzzle'])] + puzzles.board(game['Run']['Puzzle']), 'grid answers anyone')

    def test_a_circuit_can_be_solved_from_the_printed_board_alone(self):
        game = in_a_run()
        console.command(game, 'RustKey n2')
        run = game['Run']
        turns = 0
        while run['Puzzle'] is not None and turns < 60:
            turns += 1
            p = run['Puzzle']
            shown = grid_rows(console.command(game, 'grid'))
            want = {(r, c): opening for r, c, opening in p['Route']}
            step = next(((r, c) for (r, c), opening in sorted(want.items()) if shown['ABCDEF'[r]][c].rstrip('*') != opening), None)
            self.assertIsNotNone(step, 'the board shows the route done but the lock is still shut')
            out = console.command(game, 'rot %s%d' % ('ABCDEF'[step[0]], step[1] + 1))
        self.assertIsNone(run['Puzzle'])
        self.assertTrue(any('Clay Tile' in line for line in out), out)
        self.assertEqual(console.command(game, 'cd n2')[0], 'Moved to n2.', 'the Barrier is open')

    def test_grid_with_nothing_drawn_open(self):
        game = in_a_run()
        self.assertEqual(console.command(game, 'grid'), ['No drawn puzzle is open. A code handshake has no board: status shows what is known.'])
        coded = in_a_run(mode='code')
        opened = console.command(coded, 'RustKey n2')
        self.assertEqual(coded['Run']['Puzzle'].get('Kind', 'code'), 'code')
        self.assertFalse(any(re.match(r'^  [A-F] ', line) for line in opened))
        self.assertEqual(console.command(coded, 'grid')[0][:24], 'No drawn puzzle is open.')

    def test_walking_away_names_the_lock_you_walked_away_from(self):
        game = in_a_run()
        console.command(game, 'RustKey n2')
        self.assertTrue(console.command(game, 'abort')[0].startswith('Circuit dropped. RustKey failed against Clay Tile'))
        coded = in_a_run(mode='code')
        console.command(coded, 'RustKey n2')
        self.assertTrue(console.command(coded, 'abort')[0].startswith('Handshake dropped. '))


class SettingTests(unittest.TestCase):
    LATER = ' This run keeps what it started with; the change is from your next run.'

    def test_puzzles_says_when_it_takes_effect(self):
        game, _ = console.start('Probe', 7)
        self.assertEqual(console.command(game, 'puzzles code'), ['Puzzles: every ICE is a code handshake (easiest to play by ear).'])
        game = in_a_run()
        said = console.command(game, 'puzzles code')
        self.assertEqual(said, ['Puzzles: every ICE is a code handshake (easiest to play by ear).' + self.LATER])
        self.assertEqual(game['State']['Puzzles'], 'code')
        console.command(game, 'RustKey n2')
        self.assertEqual(game['Run']['Puzzle']['Kind'], 'circuit', 'and it is true: this run keeps its circuits')
        self.assertTrue(console.command(game, 'puzzles mixed')[0].endswith('Black ICE is a code.' + self.LATER))

    def test_classic_answers_anywhere_and_says_the_same(self):
        game, _ = console.start('Probe', 7)
        self.assertEqual(console.command(game, 'classic'), ['Classic mode OFF: Breakers open the ICE\'s puzzle. classic on brings the dice back.'], 'even while a scene waits')
        self.assertEqual(console.command(game, 'classic on'), ['Classic mode ON: Breakers roll dice (strength and protocol set the odds). classic off brings the puzzles back.'])
        self.assertIs(game['State']['Classic'], True)
        self.assertEqual(console.command(game, 'classic sideways')[0][:15], 'Classic mode ON')
        console.command(game, 'classic off')
        game = in_a_run()
        self.assertEqual(console.command(game, 'classic on'), ['Classic mode ON: Breakers roll dice (strength and protocol set the odds). classic off brings the puzzles back.' + self.LATER])
        self.assertIs(game['State']['Classic'], True)
        console.command(game, 'RustKey n2')
        self.assertIsNotNone(game['Run']['Puzzle'], 'this run still opens its puzzle')

    def test_the_help_names_what_exists(self):
        text = '\n'.join(console.BOARD_HELP)
        self.assertIn('classic on|off', text)
        self.assertIn('puzzles code|mixed', text)
        self.assertNotIn('Breakers open a code handshake', text, 'that stopped being true when the puzzles came')
        with open(os.path.join(ROOT, 'data', 'help', '02_run.md'), encoding='utf-8') as handle:
            page = handle.read()
        self.assertIn('puzzles code', page)
        self.assertIn('from your next run', page)


class PlainConsoleTests(unittest.TestCase):
    def test_a_new_runner_on_the_console_starts_on_codes_and_a_saved_one_keeps_their_own(self):
        game, _ = console.start('Probe', 7)
        self.assertEqual(game['State'].get('Puzzles', 'mixed'), 'mixed')
        lines = console.plain_console(game, True)
        self.assertEqual((game['TextBoard'], game['State']['Puzzles']), (True, 'code'))
        self.assertIn('The console starts you on code handshakes', lines[1])
        other, _ = console.start('Probe', 7)
        other['State']['Puzzles'] = 'mixed'
        self.assertEqual(console.plain_console(other, False), [])
        self.assertEqual((other['TextBoard'], other['State']['Puzzles']), (True, 'mixed'))

    def play(self, keys, save=''):
        args = [sys.executable, '-B', '-W', 'error', '-m', 'splithorizon', 'Probe', '--seed', '7'] + (['--save', save] if save else [])
        return subprocess.run(args, cwd=ROOT, input=keys, capture_output=True, text=True, timeout=180)

    def test_the_console_as_a_program(self):
        first = self.play('1\n1\n1\nTideGauge\nRustKey n2\nabort\nexit\nquit\n')
        self.assertEqual((first.returncode, first.stderr), (0, ''))
        self.assertIn('The console starts you on code handshakes', first.stdout)
        self.assertIn('HANDSHAKE  RustKey against Clay Tile', first.stdout)
        self.assertNotIn('CIRCUIT', first.stdout)
        mixed = self.play('puzzles mixed\n1\n1\n1\nTideGauge\nRustKey n2\nrot B2\nabort\nexit\nquit\n')
        self.assertEqual((mixed.returncode, mixed.stderr), (0, ''))
        self.assertIn('CIRCUIT on n2', mixed.stdout)
        self.assertRegex(mixed.stdout, r'\n  B [ >]  \S+')
        self.assertIn('Circuit dropped.', mixed.stdout)
        with tempfile.TemporaryDirectory() as folder:
            save = os.path.join(folder, 'probe.json')
            self.play('puzzles mixed\n1\n1\nsave\nquit\n', save)
            again = self.play('1\nTideGauge\nRustKey n2\nabort\nexit\nquit\n', save)
            self.assertNotIn('The console starts you on code handshakes', again.stdout, 'a saved runner is not reset')
            self.assertIn('CIRCUIT on n2', again.stdout)


if __name__ == '__main__':
    unittest.main()

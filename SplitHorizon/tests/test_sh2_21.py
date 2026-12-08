"""SH2-21: the log's hover cards (glossary) and the crash pad picture (the window parts by screenshots and the suite)."""
import os
import unittest

from splithorizon import crashpad, glossary

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data')


class Glossary(unittest.TestCase):
    def test_cards_from_every_kind_of_data(self):
        kinds = {v[0] for v in glossary.entries(DATA).values()}
        for k in ('program', 'ice', 'faction', 'district', 'person', 'deck part', 'chrome', 'skill', 'crew', 'rival', 'system', 'goods'):
            self.assertIn(k, kinds)

    def test_links_take_the_longest_name(self):
        found = [n for _, _, n in glossary.links(DATA, 'RustKey vs Clay Tile at Delta Pawn and Loan.')]
        self.assertEqual(found, ['RustKey', 'Clay Tile', 'Delta Pawn and Loan'])

    def test_every_card_says_something(self):
        for name, (kind, title, lines) in glossary.entries(DATA).items():
            self.assertTrue(lines, name)
            self.assertFalse(any('Src' in l or '_about' in l for l in lines), name)

    def test_a_missing_data_folder_is_no_links(self):
        self.assertEqual(glossary.links('/nonexistent', 'RustKey'), [])


class CrashPad(unittest.TestCase):
    def test_same_runner_same_room(self):
        a = crashpad.rows('Kestrel')
        self.assertEqual(a, crashpad.rows('Kestrel'))
        self.assertNotEqual(a, crashpad.rows('Vex'))
        self.assertEqual((len(a), len(a[0])), (crashpad.H, crashpad.W))

    def test_the_sign_is_in_the_colour_given(self):
        self.assertTrue(any('#28E0FF' in row for row in crashpad.rows('Kestrel', '#28E0FF')))


if __name__ == '__main__':
    unittest.main()


class StairsDebrief(unittest.TestCase):
    def test_the_stairs_pause_a_run_without_a_zero_debrief(self):
        """Doc's play as a Gun (SH2-22): when the stairwell fight paused the run, the console printed
        'Debrief: credits 0, XP 0, heat 0.' as if the run had ended. Only the real end has a debrief now."""
        import json
        from splithorizon import console
        log = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sh2_kade_gun_stairs.json')))
        game, _ = console.start('Kade', log['Seed'], background=log['Bg'], role=log['Role'])
        out = []
        for line in log['Lines']:
            out += console.command(game, line)
        debriefs = [l for l in out if str(l).startswith('Debrief')]
        # SH2-28 (cover costs a square a point, the dive free) changes how this recorded game goes after the first
        # move, so the replay no longer reaches the run's end: what it pins is that no pause prints a zero debrief.
        self.assertFalse([d for d in debriefs if 'credits 0, XP 0, heat 0' in d], debriefs)
        self.assertLessEqual(len(debriefs), 1)


class FromTheBacklog(unittest.TestCase):
    """SH2-23: three small items off the backlog."""
    def test_gear_counts_in_words(self):
        from splithorizon import gear
        self.assertEqual(gear.plain('PuzzleHints', 1), 'one symbol shown at every handshake')
        self.assertEqual(gear.plain('StopPct', -3), 'stops 3 percent fewer')
        self.assertNotRegex(gear.plain('DealerTrust', 2), r'[A-Z]')

    def test_the_last_ap_says_the_turn_is_over(self):
        from splithorizon import fight
        f = {'Rules': {'FireAp': 2, 'Ap': 4}, 'Gun': {'Id': 'you', 'Name': 'Kade', 'X': 0, 'Y': 2, 'Hp': 10, 'HpMax': 10, 'Skill': 0, 'Armour': 0},
             'Guards': [{'Id': 'G1', 'X': 9, 'Y': 2, 'Hp': 4}], 'Cover': [], 'Ap': 1, 'Turn': 1, 'Status': 'on'}
        from splithorizon import rng
        rng.init(5)
        out = fight.command(f, 'move 1 2')
        self.assertIn('Out of AP: the turn is over, and the guards shoot back.', out)
        self.assertEqual(f['Turn'], 2)

    def test_the_lattice_is_the_lattice(self):
        src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'splithorizon', 'matrixview.py'), encoding='utf-8').read()
        self.assertNotIn("make_bay(app, 'MATRIX')", src)


class FloorMusic(unittest.TestCase):
    """SH2-24: a fight on the floor has its own loop (music: 'fight'; plain: 'floor')."""
    def test_the_floor_cue(self):
        from splithorizon import sound
        board = {'Jacked': False, 'Alarm': 0, 'TraceShare': 0.0}
        self.assertEqual(sound.cues(board, dict(board, Floor=True), ['x'])[1], 'floor')
        self.assertEqual(sound.cues(board, board, ['x'])[1], 'rain')

    def test_the_files_are_there(self):
        for name in ('fight', 'floor'):
            self.assertTrue(os.path.isfile(os.path.join(DATA, '..', 'data', 'sound', name + '.wav')) or
                            os.path.isfile(os.path.join(DATA, 'sound', name + '.wav')), name)

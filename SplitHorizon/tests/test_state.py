"""state.py - ported by meaning from the reference's Test-SH.State.ps1 (45 checks)."""
import json
import os
import tempfile
import unittest

from helpers import ROOT  # noqa: F401
from splithorizon import rng, state


class NewStateTests(unittest.TestCase):
    def test_a_new_runner(self):
        s = state.new_state('  Neuro ', 1234)
        self.assertEqual((s['SaveVersion'], s['Handle'], s['Credits'], s['Day']), (state.SAVE_VERSION, 'Neuro', 400, 1))
        self.assertEqual(s['Rng'], {'Seed': 1234, 'Draws': 0})
        self.assertEqual((s['Deck']['Chassis'], s['Deck']['MemoryMax'], s['Deck']['Integrity']), ('street', 4, 5))
        self.assertEqual((len(s['Deck']['Owned']), len(s['Deck']['Loaded'])), (3, 2))
        self.assertEqual(s['Flags'], [])
        self.assertEqual(state.check(s), [])

    def test_world_fields_are_there(self):
        s = state.new_state('a', 1)
        for name in ('Level', 'Heat', 'Humanity', 'Standing', 'Market', 'Rivals', 'Feed', 'WorldLog', 'Journal', 'Skills',
                     'SkillPoints', 'Module', 'ModulesDone', 'OpenEncounters', 'Counters', 'Clocks', 'Pending'):
            self.assertIn(name, s)
        self.assertEqual(sorted(s['Standing']), sorted(state.FACTIONS))
        self.assertEqual((s['Humanity'], s['Heat'], s['Level'], s['Act']), (100, 0, 1, 1))

    def test_the_deck_has_its_base_from_the_first_day(self):
        deck = state.new_state('a', 1)['Deck']
        self.assertEqual((deck['BaseMemory'], deck['BaseIntegrity'], deck['BaseTrace'], deck['Parts'], deck['Broken']), (4, 5, 0, [], []))
        self.assertEqual((deck['MemoryMax'], deck['Integrity']), (deck['BaseMemory'], deck['BaseIntegrity']))

    def test_starting_skills(self):
        s = state.new_state('a', 1, start_skills={'intrusion': 1, 'streetwise': 1, 'endurance': 1, 'fencing': 0})
        self.assertEqual(s['Skills'], {'intrusion': 1, 'streetwise': 1, 'endurance': 1})
        self.assertEqual(state.new_state('a', 1)['Skills'], {})

    def test_two_new_runners_share_nothing(self):
        a = state.new_state('a', 1)
        b = state.new_state('b', 1)
        a['Flags'].append('x'); a['Standing']['commons'] = 9; a['Deck']['Parts'].append('p'); a['Unlocked'].append('s')
        self.assertEqual((b['Flags'], b['Standing']['commons'], b['Deck']['Parts'], len(b['Unlocked'])), ([], 0, [], 2))

    def test_handles(self):
        self.assertEqual(state.new_state('x', 1)['Handle'], 'x')
        self.assertEqual(state.new_state('a' * 20, 1)['Handle'], 'a' * 20)
        self.assertEqual(state.new_state('Dead_Letter-9', 1)['Handle'], 'Dead_Letter-9')
        for bad in ('', '   ', 'a' * 21, 'two words', 'semi;colon', 'path\\x', 'dot.dot'):
            with self.assertRaises(state.StateError):
                state.new_state(bad, 1)


class CheckTests(unittest.TestCase):
    def test_not_a_state(self):
        self.assertEqual(len(state.check(None)), 1)
        self.assertEqual(len(state.check('text')), 1)

    def test_missing_fields_are_each_named_and_nothing_else_is_said(self):
        s = state.new_state('a', 1)
        del s['Deck']; del s['Flags']
        problems = state.check(s)
        self.assertEqual(len(problems), 2)
        self.assertTrue(any('Deck' in p for p in problems) and any('Flags' in p for p in problems))
        s = state.new_state('a', 1)
        del s['SaveVersion']
        self.assertEqual(state.check(s), ['state: missing SaveVersion'])

    def test_bad_values(self):
        s = state.new_state('a', 1); s['SaveVersion'] = 99
        self.assertTrue(any('unsupported SaveVersion 99' in p for p in state.check(s)))
        s = state.new_state('a', 1); s['SaveVersion'] = 2
        self.assertTrue(any('unsupported SaveVersion 2' in p for p in state.check(s)), 'a PowerShell save (version 2) is not read')
        s = state.new_state('a', 1); s['Credits'] = -1
        self.assertTrue(any('Credits is negative' in p for p in state.check(s)))

    def test_each_loaded_program_that_is_not_owned_is_reported(self):
        s = state.new_state('a', 1); s['Deck']['Loaded'] = ['brk-1', 'ghost-1', 'ghost-2']
        problems = state.check(s)
        self.assertEqual(len(problems), 2)
        self.assertTrue(any('ghost-1' in p for p in problems) and any('ghost-2' in p for p in problems))


def _write(path, text):
    with open(path, 'w', encoding='utf-8') as handle:
        handle.write(text)


def _read_json(path):
    with open(path, 'r', encoding='utf-8') as handle:
        return json.load(handle)


class SaveLoadTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.folder.name, 'neuro.json')
        rng.init(1)

    def tearDown(self):
        self.folder.cleanup()

    def test_round_trip(self):
        rng.init(77)
        s = state.new_state('Neuro', 77, start_skills={'intrusion': 1})
        s['Flags'] = ['one', 'two']; s['Standing']['commons'] = 12; s['Counters']['wf-nights'] = 3
        s['Journal'].append({'Day': 1, 'Stat': 'heat', 'Amount': 1, 'Value': 1, 'Kind': 'heat', 'Text': 'x', 'Balance': 400})
        state.save(s, self.path)
        self.assertTrue(os.path.isfile(self.path))
        self.assertFalse(os.path.exists(self.path + '.tmp'))
        raw = _read_json(self.path)
        self.assertEqual((raw['SaveVersion'], raw['Handle']), (state.SAVE_VERSION, 'Neuro'))
        loaded = state.load(self.path)
        self.assertEqual(loaded, s)
        self.assertEqual(loaded['Deck']['Owned'], ['brk-1', 'stl-1', 'scn-1'])
        self.assertIsInstance(loaded['Flags'], list)

    def test_a_loaded_game_goes_on_with_the_same_dice(self):
        rng.init(424)
        s = state.new_state('dice', 424)
        for _ in range(37):
            rng.randint(1, 100)
        state.save(s, self.path)
        self.assertEqual(_read_json(self.path)['Rng'], {'Seed': 424, 'Draws': 37})
        expected = [rng.randint(1, 1000) for _ in range(20)]
        rng.init(9)                                  # another program run: the stream is somewhere else entirely
        loaded = state.load(self.path)
        self.assertEqual([rng.randint(1, 1000) for _ in range(20)], expected)
        self.assertEqual(loaded['Rng'], {'Seed': 424, 'Draws': 37})

    def test_no_save_inside_a_side_stream_or_from_another_games_stream(self):
        rng.init(5)
        s = state.new_state('side', 5)
        rng.push(99)
        with self.assertRaises(state.StateError) as caught:
            state.save(s, self.path)
        self.assertEqual(str(caught.exception), 'Cannot save while a side stream is in front')
        rng.pop()
        self.assertFalse(os.path.exists(self.path))
        rng.init(6)
        with self.assertRaises(state.StateError) as caught:
            state.save(s, self.path)
        self.assertIn('is not this game', str(caught.exception))
        self.assertFalse(os.path.exists(self.path))
        rng.init(5)
        state.save(s, self.path)
        self.assertTrue(os.path.isfile(self.path))

    def test_empty_lists_stay_lists(self):
        s = state.new_state('a', 1)
        state.save(s, self.path)
        loaded = state.load(self.path)
        self.assertEqual((loaded['Flags'], loaded['Scenes'], loaded['Deck']['Parts']), ([], [], []))

    def test_save_refuses_a_bad_state_and_leaves_the_old_file(self):
        s = state.new_state('a', 1)
        state.save(s, self.path)
        s['Credits'] = -5
        with self.assertRaises(state.StateError):
            state.save(s, self.path)
        self.assertEqual(state.load(self.path)['Credits'], 400)

    def test_a_second_save_replaces_the_first(self):
        s = state.new_state('a', 1)
        state.save(s, self.path)
        s['Day'] = 9
        state.save(s, self.path)
        self.assertEqual(state.load(self.path)['Day'], 9)

    def test_load_errors(self):
        with self.assertRaisesRegex(state.StateError, 'not found'):
            state.load(os.path.join(self.folder.name, 'nobody.json'))
        _write(self.path, '{ this is not json')
        with self.assertRaisesRegex(state.StateError, 'not valid JSON'):
            state.load(self.path)
        _write(self.path, '{"SaveVersion": 3, "Handle": "x"}')
        with self.assertRaisesRegex(state.StateError, 'not valid: state: missing Credits'):
            state.load(self.path)

    def test_a_save_that_lacks_newer_fields_gets_them(self):
        s = state.new_state('a', 1)
        for name in ('Skills', 'Journal', 'Counters', 'ModulesDone'):
            del s[name]
        del s['Deck']['Broken']; del s['Standing']['authority']
        _write(self.path, json.dumps(s))
        loaded = state.load(self.path)
        self.assertEqual((loaded['Skills'], loaded['Journal'], loaded['Counters'], loaded['ModulesDone'], loaded['Deck']['Broken'], loaded['Standing']['authority']), ({}, [], {}, [], [], 0))

    def test_upgrade_changes_nothing_that_is_there(self):
        s = state.new_state('a', 1); s['Heat'] = 7; s['Deck']['MemoryMax'] = 9
        before = state.clone(s)
        self.assertEqual(state.upgrade(s), before)


if __name__ == '__main__':
    unittest.main()

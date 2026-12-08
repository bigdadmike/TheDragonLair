"""modules.py - the MODULE.md reader and checker. Ported by meaning from the reading and checking halves of the
reference's Test-SH.Module.ps1 and Test-SH.Faction.ps1 (Entry line). Playing a module is story.py's (step 5).

The last class is the gate of port step 2: on four of the authors' real files (snapshots of 2026-11-23 in
tests/fixtures) the checker must print exactly what the PowerShell reference printed."""
import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout

from helpers import DATA, ROOT
from splithorizon import content, modules

GOOD = [
    '# THE TEST PIER - MODULE.md (a made-up module)',
    'Entry: `act >= 1`. Prefix `tp`.',
    '[[NPC Harbour Clerk | Counts crates. | commons]]',
    '',
    '## Chapter 1 - The pier',
    '',
    '### tp-c1-s01  The gate',
    'Trigger: start',
    'Text:',
    '- A gate, a lamp, a clerk.',
    '- SYSOP> I know this pier.',
    '- CLERK> Papers.',
    'Choices:',
    '1. Show papers. -> tp-c1-s02   Effects: credits -50, flag tp-papers, counter tp-steps +1, companion "CLERK> Fine, go, mind the wet."',
    '2. Walk on.   Effects: heat +1, flag tp-walked, rep commons -1, companion "SYSOP> Bold, and loud."',
    '',
    '### tp-c1-s02  The crane',
    'Text:',
    '- The crane hums.',
    'Next: tp-c1-s03',
    '',
    '### tp-c1-s03  The crate',
    'Text:',
    '- A crate with your name on it.',
    'Choices:',
    '1. Open it. Effects: counter tp-steps +2, unflag tp-papers, clock tp-tide 2, feed "A crate was opened on the test pier."',
    '',
    '---',
    '### tp-c1-s04  Counted',
    'Trigger: counter:tp-steps>=3 and notflag:tp-papers',
    'Text:',
    '- The clerk has counted three.',
    '- [if flag:tp-walked] He counted you twice.',
    'Choices:',
    '1. Nod. -> tp-c1-s05',
    '',
    '### tp-c1-s05  The hold',
    'Text:',
    '- The hold is open.',
    '[[ENCOUNTER id: tp-e01 | kind: run | tier: 1 | ICE: Barrier brute, Sentry logic | objective: copy the manifest | fail: flag tp-hold-failed | reward: credits 300, flag tp-hold | note: five nodes]]',
    '',
    '### tp-c1-s06  Either way',
    'Trigger: flag:tp-walked or flag:tp-c1-s04-seen',
    'Text:',
    '- You are past the gate, one way or another.',
    'Choices:',
    '1. Go home. Effects: flag tp-done, xp 10',
    '',
    '### tp-c1-s07  Tide',
    'Trigger: clock:tp-tide:expired',
    'Text:',
    '- The tide is back.',
    'Choices:',
    '1. Watch it.',
    '',
    '### tp-c1-s08  After the hold',
    'Trigger: encounter-done:tp-e01 and day:+1',
    'Text:',
    '- The manifest is yours.',
    'Choices:',
    '1. Read it.',
    '',
    '## Passenger lines',
    '- SYSOP> A line for later.']


def changed(old, new):
    return [line.replace(old, new) for line in GOOD]


def found(lines, pattern):
    problems = modules.check_module(modules.read_module(lines))
    return [p for p in problems if pattern in p]


class EffectTests(unittest.TestCase):
    def test_every_kind_of_effect(self):
        effects, problems = modules.read_effects('credits +400, creditspct -10, heat -2, humanity +3, xp 40, rep commons +1, rep corvid -2, '
                                                 'flag a-b, flag a-c, unflag a-d, counter a-n +1, clock a-t 3, companion "SYSOP> One, two.", '
                                                 'feed "A line, with a comma.", program brk-2, implant imp-jack, passenger KEEPER, market TSL +2')
        self.assertEqual(problems, [])
        self.assertEqual(effects, {'credits': 400, 'creditspct': -10, 'heat': -2, 'humanity': 3, 'xp': 40, 'companion': 'sYn3rgy> One, two.',
                                   'program': 'brk-2', 'implant': 'imp-jack', 'rep': {'commons': 1, 'corvid': -2}, 'counters': {'a-n': 1},
                                   'clocks': {'a-t': 3}, 'flags': ['a-b', 'a-c'], 'unflags': ['a-d'], 'feed': ['A line, with a comma.'],
                                   'later': ['passenger KEEPER', 'market TSL +2']})

    def test_an_empty_list_is_no_effects(self):
        self.assertEqual(modules.read_effects(''), ({}, []))

    def test_what_the_reader_refuses(self):
        cases = {'luck +1': 'not an effect the contract lists', 'credits lots': 'needs one whole number', 'credits 1 2': 'needs one whole number',
                 'credits 1_000': 'needs one whole number', 'rep commons': 'needs a name and a whole number', 'flag': 'needs one name',
                 'flag a b': 'needs one name', 'companion SYSOP> no quotes': 'the line needs double quotes', 'program': 'needs one id',
                 'nothing lost; flag x-y': 'not an effect the contract lists'}
        for text, reason in cases.items():
            effects, problems = modules.read_effects(text)
            self.assertEqual(len(problems), 1, text)
            self.assertIn(reason, problems[0])
            self.assertIn('"%s"' % text, problems[0])

    def test_split_list_keeps_what_is_inside_quotes(self):
        self.assertEqual(modules.split_list('a, "b, c" , ,d', ','), ['a', '"b, c"', 'd'])
        self.assertEqual(modules.split_list('id: x | note: a "b | c" d', '|'), ['id: x', 'note: a "b | c" d'])


class ReadTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module = modules.read_module(GOOD)

    def test_head(self):
        m = self.module
        self.assertEqual((m['Prefix'], m['Title'], m['MinAct'], m['Entry']), ('tp', 'THE TEST PIER', 1, 'act:1'))
        self.assertEqual((len(m['Scenes']), len(m['Encounters']), len(m['Placeholders']), len(m['Passenger']), m['Problems']), (8, 1, 1, 1, []))
        self.assertEqual(m['Placeholders'][0], {'Kind': 'NPC', 'Text': 'Harbour Clerk | Counts crates. | commons', 'Line': 3})

    def test_a_scene(self):
        first = self.module['Scenes'][0]
        self.assertEqual((first['Id'], first['Title'], first['Chapter'], first['Trigger'], first['Module'], first['Line']), ('tp-c1-s01', 'The gate', 1, 'start', 'tp', 7))
        self.assertEqual(first['Text'], ['A gate, a lamp, a clerk.', 'sYn3rgy> I know this pier.', 'CLERK> Papers.'])
        self.assertEqual([(c['Text'], c['Next']) for c in first['Choices']], [('Show papers.', 'tp-c1-s02'), ('Walk on.', '')])
        self.assertEqual(first['Choices'][0]['Effects'], {'credits': -50, 'companion': 'CLERK> Fine, go, mind the wet.', 'counters': {'tp-steps': 1}, 'flags': ['tp-papers']})
        self.assertEqual(first['Choices'][1]['Effects']['companion'], 'sYn3rgy> Bold, and loud.')
        self.assertEqual(self.module['Passenger'], ['sYn3rgy> A line for later.'])

    def test_next_and_line_conditions(self):
        scenes = {s['Id']: s for s in self.module['Scenes']}
        self.assertEqual((scenes['tp-c1-s02']['Next'], scenes['tp-c1-s02']['Choices']), ('tp-c1-s03', []))
        self.assertEqual(scenes['tp-c1-s04']['Text'][1], '[if flag:tp-walked] He counted you twice.')
        self.assertEqual(modules.companion_voice('[if flag:x] SYSOP> Told you.'), '[if flag:x] sYn3rgy> Told you.')

    def test_an_encounter(self):
        e = self.module['Encounters'][0]
        self.assertEqual((e['Id'], e['Kind'], e['Tier'], e['Ice'], e['Objective'], e['Note'], e['Scene']), ('tp-e01', 'run', '1', ['Barrier brute', 'Sentry logic'], 'copy the manifest', 'five nodes', 'tp-c1-s05'))
        self.assertEqual((e['Reward'], e['Fail']), ({'credits': 300, 'flags': ['tp-hold']}, {'flags': ['tp-hold-failed']}))
        scene = self.module['Scenes'][4]
        self.assertEqual((scene['Encounter'], scene['EncounterReuse'], scene['EncounterShift']), ('tp-e01', False, 0))

    def test_a_reuse_marks_its_scene(self):
        lines = GOOD + ['', '### tp-c1-s09  Again', 'Trigger: encounter-failed:tp-e01', 'Text:', '- Again.', 'Choices:', '1. Try.', '[[ENCOUNTER reuse: tp-e01 | tier +1]]']
        module = modules.read_module(lines)
        scene = module['Scenes'][-1]
        self.assertEqual((scene['Encounter'], scene['EncounterReuse'], scene['EncounterShift']), ('tp-e01', True, 1))
        self.assertEqual(modules.errors(modules.check_module(module)), [])

    def test_the_good_module_is_clean_and_survives_json(self):
        self.assertEqual(modules.check_module(self.module), [])
        again = json.loads(json.dumps(self.module))
        self.assertEqual(again, self.module)
        self.assertEqual(modules.check_module(again), [])


class CheckTests(unittest.TestCase):
    def test_each_fault_is_found(self):
        cases = [
            ('tp-c1-s02   Effects: credits -50', 'tp-c1-s99   Effects: credits -50', '-> tp-c1-s99 is not a scene'),
            ('notflag:tp-papers', 'notflag:tp-paperz', 'reads flag tp-paperz'),
            ('flag tp-walked, rep', 'flag walked, rep', 'flag walked is set without the prefix'),
            ('heat +1, flag', 'luck +1, flag', 'effect "luck +1": not an effect'),
            ('credits -50', 'credits lots', 'needs one whole number'),
            ('Trigger: clock:tp-tide:expired', 'Trigger: moon:full', 'trigger "moon:full" is not in the contract'),
            ('encounter-done:tp-e01', 'encounter-done:tp-e09', 'waits for encounter tp-e09'),
            ('### tp-c1-s07  Tide', '### zz-c1-s07  Tide', 'scene zz-c1-s07: the id must be tp-c'),
            ('Trigger: clock:tp-tide:expired', 'Trigger: start', '2 scenes with "Trigger: start"'),
            ('kind: run', 'kind: brawl', 'kind "brawl" is not'),
            ('- The crane hums.', 'The crane hums.', 'line 19: not a line of the scene shape'),
            ('1. Nod. -> tp-c1-s05', '1. Nod.', 'scene tp-c1-s05: no trigger and no scene points at it'),
            ('counter:tp-steps>=3', 'counter:tp-steps=3', 'write the counter trigger as'),
            ('day:+1', 'day:1', 'write the day trigger as'),
            ('notflag:tp-papers', 'rank:commons>=Famous', 'write the rank trigger as'),
            ('[if flag:tp-walked]', '[if moon:full]', 'line condition "moon:full" is not in the trigger grammar'),
            ('- The tide is back.', '- The tide is back — again.', 'a character outside plain ASCII'),
            ('### tp-c1-s07  Tide', '### tp-c1-s02  Tide', 'scene tp-c1-s02: the id is used twice'),
            ('id: tp-e01', 'id: tp-hold', 'encounter tp-hold: the id must be tp-e<nn>'),
            ('flag tp-hold-failed', 'flag hold-failed', 'encounter tp-e01: flag hold-failed is set without the prefix'),
            ('objective: copy the manifest', 'target: copy the manifest', 'encounter field "target" is not in the contract'),
            ('Next: tp-c1-s03', 'Next: tp-c1-s03\nChoices:\n1. Wait.', 'has choices and a Next line'),
        ]
        for old, new, pattern in cases:
            lines = '\n'.join(changed(old, new)).split('\n')
            hits = [p for p in found(lines, pattern) if p.startswith('ERROR')]
            self.assertGreaterEqual(len(hits), 1, 'not found: %s' % pattern)

    def test_five_choices_is_one_too_many(self):
        lines = changed('1. Watch it.', '1. Watch it.\n2. Two.\n3. Three.\n4. Four.\n5. Five.')
        self.assertEqual(len(found('\n'.join(lines).split('\n'), '5 choices; the window has four buttons')), 1)

    def test_notes_do_not_stop_a_module(self):
        long_line = changed('- The crane hums.', '- ' + 'hum ' * 31)
        problems = modules.check_module(modules.read_module(long_line))
        self.assertEqual((len(problems), modules.errors(problems)), (1, []))
        self.assertIn('NOTE scene tp-c1-s02: a line of', problems[0])
        mixed = changed('flag:tp-walked or flag:tp-c1-s04-seen', 'flag:tp-walked and notflag:tp-papers or flag:tp-c1-s04-seen')
        self.assertEqual(found(mixed, '"and" binds before "or"'), ['NOTE scene tp-c1-s06: "and" binds before "or" in a trigger'])
        later = changed('flag tp-done, xp 10', 'flag tp-done, passenger KEEPER')
        self.assertEqual(found(later, 'the engine does not apply it yet'), ['NOTE scene tp-c1-s06: effect "passenger KEEPER" is read but the engine does not apply it yet'])

    def test_a_scene_seen_flag_counts_as_set(self):
        self.assertEqual(found(GOOD, 'reads flag'), [])
        self.assertEqual(len(found(changed('flag:tp-c1-s04-seen', 'flag:tp-c1-s44-seen'), 'reads flag tp-c1-s44-seen')), 1)

    def test_a_main_game_scene_id_is_refused(self):
        problems = modules.check_module(modules.read_module(GOOD), {'tp-c1-s03'})
        self.assertEqual(modules.errors(problems), ['ERROR scene tp-c1-s03: the main game has a scene of that id'])

    def test_a_file_with_no_scenes(self):
        problems = modules.check_module(modules.read_module(['# Nothing', 'Just notes.']))
        self.assertEqual(len(problems), 1)
        self.assertIn('ERROR prefix ""', problems[0])


class EntryTests(unittest.TestCase):
    HEAD = ['# THE GATE - MODULE.md', 'Status: written. Prefix `tg`. %s', '### tg-c1-s01  Gate', 'Trigger: start', 'Text:', '- A gate.', 'Choices:', '1. Go. Effects: flag tg-done']

    def read(self, entry):
        return modules.read_module([line % entry if '%s' in line else line for line in self.HEAD])

    def test_the_ruled_grammar(self):
        self.assertEqual(self.read('Entry: `act>=2 and rank:commons>=Known` (rank gate).')['Entry'], 'act:2 and rank:commons>=Known')
        self.assertEqual(self.read('Entry: act >= 3 (default). Canon as agreed.')['Entry'], 'act:3')
        self.assertEqual(self.read('Entry: `rank:corvid>=Known or rank:washline>=Known`')['Entry'], 'rank:corvid>=Known or rank:washline>=Known')
        self.assertEqual(self.read('Entry: `rank:authority>=Known and flag:audit-scraps`')['Entry'], 'rank:authority>=Known and flag:audit-scraps')

    def test_prose_is_a_note_and_the_act_is_used(self):
        module = self.read('Entry: after the flood, when the board says so.')
        self.assertEqual((module['Entry'], module['MinAct']), ('', 2))
        problems = modules.check_module(module)
        self.assertEqual(len(problems), 1)
        self.assertIn('NOTE the Entry line "after the flood, when the board says so" is not in the grammar', problems[0])
        self.assertIn('act>=2 is used', problems[0])
        self.assertEqual(self.read('Entry: `rank:commons>=Famous`')['Entry'], '')

    def test_no_entry_line_means_act_two(self):
        module = self.read('Nothing about the door.')
        self.assertEqual((module['Entry'], module['EntryRaw'], module['MinAct']), ('', '', 2))
        self.assertEqual(modules.check_module(module), [])


class QuestFileTests(unittest.TestCase):
    FILE = ['# Side quests for the test pier', 'A line of notes about the district. Entry: tier 1-2.', '[[ICE tx-gull | Gull | Sentry | logic | 1 | Watches.]]', '',
            '## tx - The Net  (moves: the Commons)', '### tx-c1-s01  Net', 'Trigger: start', 'Text:', '- A net.', 'Choices:', '1. Mend it. Effects: flag tx-done', '',
            '## ty - The Buoy  (moves: Washline)   [gate: act>=3]', '### ty-c1-s01  Buoy', 'Trigger: start', 'Text:', '- A buoy.', 'Choices:', '1. Ring it. Effects: flag ty-done', '',
            '## tz - The Lamp  (moves: the Authority)   [gate: Known with the Authority]', 'Entry: `rank:authority>=Known`', '### tz-c1-s01  Lamp', 'Trigger: start', 'Text:', '- A lamp.', 'Choices:', '1. Light it. Effects: flag tz-done', '',
            '## What each quest leaves behind', '- tx-done: the net is mended.']

    def test_a_quest_file_splits_into_its_quests(self):
        parts = modules.split_file(self.FILE)
        self.assertEqual([is_quest for _, is_quest in parts], [True, True, True])
        quests = [modules.read_module(lines) for lines, _ in parts]
        self.assertEqual([(q['Prefix'], q['Title'], q['Entry']) for q in quests], [('tx', 'The Net', 'act:1'), ('ty', 'The Buoy', 'act:3'), ('tz', 'The Lamp', 'rank:authority>=Known')])
        self.assertTrue(all(len(q['Placeholders']) == 1 and modules.check_module(q) == [] for q in quests))

    def test_an_ordinary_module_comes_back_whole(self):
        self.assertEqual(modules.split_file(GOOD), [(GOOD, False)])


class LoadTests(unittest.TestCase):
    def test_add_load_and_refuse(self):
        game = content.load_content(DATA)
        good = modules.read_module(GOOD)
        self.assertEqual(modules.add_to_content(game, good), [])
        self.assertEqual(len(modules.add_to_content(game, good)), 1)
        clash = modules.read_module(changed('### tp-c1-s07  Tide', '### tp-c1-s02  Tide'))
        clash['Prefix'] = 'tq'
        before = len(game['Modules'])
        self.assertTrue(modules.errors(modules.add_to_content(game, clash)))
        self.assertEqual(len(game['Modules']), before)
        self.assertIs(modules.get_module(game, 'tp'), good)
        self.assertIsNone(modules.get_module(game, 'zz'))

    def test_the_installed_modules_all_load_clean(self):
        game = content.load_content(DATA)
        problems = modules.load_folder(game, os.path.join(DATA, 'modules'))
        self.assertEqual([p for p in problems if 'ERROR' in p], [])
        prefixes = [m['Prefix'] for m in game['Modules']]
        self.assertGreaterEqual(len(prefixes), 37)
        self.assertEqual(len(prefixes), len(set(prefixes)))
        self.assertIn('wf', prefixes)
        self.assertIn('he', prefixes)
        house = modules.get_module(game, 'he')
        self.assertEqual(house['Entry'], 'act:2 and rank:commons>=Known')
        self.assertEqual(sum(1 for m in game['Modules'] if m['Quest']), len(prefixes) - 3)      # he, wf and tut (the tutorial) are campaigns
        self.assertEqual(modules.load_folder(game, os.path.join(DATA, 'no-such-folder')), [])


class ReferenceTests(unittest.TestCase):
    """The gate of port step 2: the same lines as the PowerShell reference, on the authors' files."""
    FIXTURES = os.path.join(ROOT, 'tests', 'fixtures')

    def report(self, name):
        story_ids = {scene['Id'] for scene in content.load_records(os.path.join(DATA, 'story.json'))}
        lines = []
        for module in modules.read_file(os.path.join(self.FIXTURES, name + '.md')):
            problems = modules.check_module(module, story_ids)
            lines.append(modules.summary(module, problems))
            lines.extend(problems)
        return lines

    def expected(self, name):
        with open(os.path.join(self.FIXTURES, name + '.expected.txt'), 'r', encoding='utf-8-sig') as handle:
            return handle.read().splitlines()

    def test_same_lines_as_the_reference(self):
        for name in ('wf_MODULE', 'rec_MODULE', 'quests_LanternMarket', 'quests_NeonRow'):
            self.assertEqual(self.report(name), self.expected(name), name)

    def test_the_fixtures_cover_clean_and_broken(self):
        self.assertIn('0 ERROR', self.expected('wf_MODULE')[0])
        self.assertGreater(len(self.expected('rec_MODULE')), 200)
        self.assertEqual(len([l for l in self.expected('quests_LanternMarket') if '  -  ' in l]), 5)


class ToolTests(unittest.TestCase):
    def test_the_tool_checks_and_installs(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location('convert_module', os.path.join(ROOT, 'tools', 'convert_module.py'))
        tool = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(tool)
        with tempfile.TemporaryDirectory() as folder:
            good_path = os.path.join(folder, 'good.md')
            bad_path = os.path.join(folder, 'bad.md')
            with open(good_path, 'w', encoding='utf-8') as handle:
                handle.write('\n'.join(GOOD))
            with open(bad_path, 'w', encoding='utf-8') as handle:
                handle.write('\n'.join(changed('kind: run', 'kind: brawl')))
            out = io.StringIO()
            with redirect_stdout(out):
                self.assertEqual(tool.main([good_path]), 0)
                self.assertEqual(tool.main([bad_path, '--install']), 1)
            text = out.getvalue()
            self.assertIn('tp  "THE TEST PIER"  8 scenes, 1 encounters  -  0 ERROR, 0 NOTE', text)
            self.assertIn('Not installed: fix the ERROR lines first.', text)
            self.assertFalse(os.path.exists(os.path.join(DATA, 'modules', 'tp.json')))


if __name__ == '__main__':
    unittest.main()

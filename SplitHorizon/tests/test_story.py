"""story.py - triggers, effects, scenes, events, module play, encounters, the social roll. Ported by meaning from
the reference's Test-SH.Module.ps1 (the playing checks), Test-SH.Encounter.ps1, Test-SH.Faction.ps1 and Test-SH.Skill.ps1."""
import re
import unittest

from helpers import DATA  # noqa: F401
from splithorizon import console, journal, modules, rng, state, story, system, worldlog
from test_journal import Books

CONTENT = console.load_content()
HE = modules.get_module(CONTENT, 'he')


def fresh(seed=3):
    rng.init(seed)
    s = state.new_state('story', seed, start_skills=CONTENT['SkillStart'])
    s['Rivals'] = worldlog.new_rivals(CONTENT)
    return s


class TriggerTests(unittest.TestCase):
    def setUp(self):
        self.s = fresh()

    def test_each_word(self):
        s = self.s
        rival = s['Rivals'][0]['Id']
        cases = [('start', True), ('wins:1', False), ('flatlines:1', False), ('act:1', True), ('act:2', False),
                 ('system-done:sys-pawn', False), ('flag:x', False), ('notflag:x', True), ('encounter-done:e1', False),
                 ('encounter-failed:e1', False), ('counter:c>=0', True), ('counter:c>=1', False), ('clock:k:expired', False),
                 ('day:+0', True), ('day:+3', False), ('rank:commons>=Unknown', True), ('rank:commons>=Known', False),
                 ('rank:nobody>=Known', False), ('rank:commons>=Emperor', False), ('rival-alive:' + rival, True),
                 ('rival-dead:' + rival, False), ('rival-dead:no-such', False), ('nonsense', False), ('flag:sc-1-seen', False)]
        for text, expected in cases:
            self.assertEqual(story.trigger_part(s, text), expected, text)
        s['Wins'], s['Flatlines'], s['Act'], s['Day'] = 1, 1, 2, 4
        s['Flags'] = ['done:sys-pawn', 'x', 'e1-done', 'e2-failed']
        s['Counters']['c'] = 1; s['Clocks']['k'] = 4; s['Scenes'] = ['sc-1']
        s['Rivals'][0]['Alive'] = False
        journal.add_standing(s, 'commons', 10, 'test')
        for text in ('wins:1', 'flatlines:1', 'act:2', 'system-done:sys-pawn', 'flag:x', 'encounter-done:e1', 'encounter-failed:e2',
                     'counter:c>=1', 'clock:k:expired', 'day:+4', 'rank:commons>=Known', 'rival-dead:' + rival, 'flag:sc-1-seen'):
            self.assertTrue(story.trigger_part(s, text), text)
        for text in ('notflag:x', 'rival-alive:' + rival, 'counter:c>=2', 'day:+5', 'rank:commons>=Trusted', 'encounter-done:e2'):
            self.assertFalse(story.trigger_part(s, text), text)

    def test_in_a_module_wins_are_the_modules_own(self):
        s = self.s
        s['Wins'], s['ModuleWins'] = 5, 0
        self.assertTrue(story.trigger_part(s, 'wins:3'))
        self.assertFalse(story.trigger_part(s, 'wins:3', 'he'))
        s['ModuleWins'] = 3
        self.assertTrue(story.trigger_part(s, 'wins:3', 'he'))

    def test_and_before_or(self):
        s = self.s
        s['Flags'] = ['c']
        self.assertTrue(story.trigger(s, 'flag:a and flag:b or flag:c'))
        self.assertFalse(story.trigger(s, 'flag:a and flag:c'))
        self.assertTrue(story.trigger(s, 'flag:c and notflag:a'))
        self.assertFalse(story.trigger(s, ''))
        self.assertFalse(story.trigger(s, '   '))
        self.assertTrue(story.trigger(s, 'flag:a or start'))


class EffectTests(unittest.TestCase):
    def test_every_effect_and_every_number_is_booked(self):
        s = fresh()
        books = Books(self, s)
        effects = {'credits': 150, 'heat': 3, 'humanity': -5, 'xp': 120, 'rep': {'commons': 12, 'no-such-faction': 5},
                   'flags': ['one', 'two', 'one'], 'counters': {'c': 2}, 'clocks': {'k': 3}, 'feed': ['The tide sign reads low.'],
                   'unlock': 'sys-clinic', 'insurance': 'basic', 'premium': 25, 'program': 'utl-1', 'memory': 1,
                   'achievement': 'rtfm', 'companion': 'sYn3rgy> Filed.'}
        lines = books.step(lambda: story.apply_effects(s, CONTENT, effects))
        self.assertEqual(lines[0], 'Credits +150.')
        self.assertIn('Heat 0 -> 3 (+3).', lines)
        self.assertTrue(any(line.startswith('LEVEL 2: ') for line in lines))
        self.assertIn('A new job is on the board.', lines)
        self.assertIn('You now own utl-1.', lines)
        self.assertIn('Deck memory is now 5.', lines)
        self.assertEqual(lines[-1], 'sYn3rgy> Filed.')
        self.assertEqual((s['Credits'], s['Heat'], s['Humanity'], s['Xp'], s['Standing']['commons']), (550, 3, 95, 120, 12))
        self.assertEqual((s['Flags'], s['Counters'], s['Clocks']), (['one', 'two'], {'c': 2}, {'k': 4}))
        self.assertEqual((s['Feed'][-1], s['Insurance'], s['Premium']), ('day 1: The tide sign reads low.', 'basic', 25))
        self.assertIn('sys-clinic', s['Unlocked']); self.assertIn('utl-1', s['Deck']['Owned']); self.assertIn('rtfm', s['Achievements'])
        self.assertEqual(s['Journal'][0]['Text'], 'a choice')
        again = books.step(lambda: story.apply_effects(s, CONTENT, {'credits': -1000, 'creditspct': 50, 'unflags': ['one'], 'counters': {'c': 1},
                                                                    'unlock': 'sys-clinic', 'program': 'utl-1', 'feed': 'one line'}))
        self.assertEqual(again, ['Credits -1000.', 'Credits -0.'], 'what is owned or unlocked already says nothing')
        self.assertEqual((s['Credits'], s['Flags'], s['Counters']['c'], s['Feed'][-1]), (0, ['two'], 3, 'day 1: one line'))
        self.assertEqual(story.apply_effects(s, CONTENT, None), [])
        self.assertEqual(story.apply_effects(s, CONTENT, {}), [])

    def test_a_cut_is_a_share_of_what_you_have(self):
        s = fresh()
        self.assertEqual(story.apply_effects(s, CONTENT, {'creditspct': -25}), ['Credits -100.'])
        self.assertEqual(s['Credits'], 300)

    def test_in_a_module_the_journal_names_it(self):
        s = fresh()
        s['Module'] = 'he'
        story.apply_effects(s, CONTENT, {'credits': 5, 'heat': 1})
        self.assertEqual([e['Text'] for e in s['Journal']], ['side-campaign he', 'side-campaign he'])

    def test_the_companion_goes_quiet_but_people_do_not(self):
        s = fresh()
        s['Companion'] = False
        self.assertEqual(story.apply_effects(s, CONTENT, {'companion': 'sYn3rgy> Filed.'}), [])
        self.assertEqual(story.apply_effects(s, CONTENT, {'companion': 'SYSOP> Filed.'}), [])
        self.assertEqual(story.apply_effects(s, CONTENT, {'companion': 'MARROW> No.'}), ['MARROW> No.'])
        s['Companion'] = True; s['Flags'] = ['sysop-gone']
        self.assertEqual(story.apply_effects(s, CONTENT, {'companion': 'sYn3rgy> Filed.'}), [])


SCENES = [
    {'Id': 't-one', 'Act': 1, 'Trigger': 'flag:go', 'Title': 'One', 'Text': ['A room.', 'sYn3rgy> A room, yes.', '[if flag:wet] It is raining.', '[if notflag:wet] It is dry.'],
     'Choices': [{'Text': 'Left.', 'Next': 't-two', 'Effects': {'flags': ['left'], 'credits': 10}}, {'Text': 'Right.', 'Next': 't-none'}]},
    {'Id': 't-two', 'Act': 1, 'Trigger': '', 'Title': 'Two', 'Text': ['A corridor.'], 'Choices': [], 'Next': 't-three'},
    {'Id': 't-three', 'Act': 1, 'Trigger': '', 'Title': 'Three', 'Text': ['The end of it.'], 'Choices': []},
    {'Id': 't-late', 'Act': 3, 'Trigger': 'start', 'Title': 'Late', 'Text': ['Act three.'], 'Choices': []},
    {'Id': 't-after', 'Act': 1, 'Trigger': 'flag:t-three-seen', 'Title': 'After', 'Text': ['After.'], 'Choices': [{'Text': 'Ok.'}]},
]


class SceneTests(unittest.TestCase):
    def setUp(self):
        self.s = fresh()

    def test_the_first_unseen_scene_whose_trigger_holds(self):
        s = self.s
        self.assertIsNone(story.due_scene(s, SCENES), 'no trigger holds; the act 3 scene waits for act 3')
        s['Flags'] = ['go']
        self.assertEqual(story.due_scene(s, SCENES)['Id'], 't-one')
        s['Scenes'] = ['t-one']
        self.assertIsNone(story.due_scene(s, SCENES), 'an arrow-only scene never plays itself')
        s['Act'] = 3
        self.assertEqual(story.due_scene(s, SCENES)['Id'], 't-late')

    def test_a_scene_prints_waits_and_a_choice_follows_its_arrow(self):
        s = self.s
        s['Flags'] = ['go']
        lines = story.scene_text(s, SCENES[0], SCENES)
        self.assertEqual(lines, ['', '---- ACT 1 ----', 'A room.', 'sYn3rgy> A room, yes.', 'It is dry.', '  1. Left.', '  2. Right.', 'Type the number of your choice.'])
        self.assertEqual((s['Pending'], s['Scenes']), ('t-one', []))
        self.assertEqual(story.resolve_scene_choice(s, CONTENT, SCENES, 3), ['Choose 1 to 2.'])
        self.assertEqual(story.resolve_scene_choice(s, CONTENT, SCENES, 0), ['Choose 1 to 2.'])
        self.assertEqual(s['Pending'], 't-one')
        out = story.resolve_scene_choice(s, CONTENT, SCENES, 1)
        self.assertEqual(out, ['> Left.', 'Credits +10.', '', '---- ACT 1 ----', 'A corridor.', '', '---- ACT 1 ----', 'The end of it.'])
        self.assertEqual((s['Pending'], s['Scenes'], s['Credits']), ('', ['t-one', 't-two', 't-three'], 410))
        self.assertIn('left', s['Flags'])
        self.assertEqual(story.due_scene(s, SCENES)['Id'], 't-after', 'flag:<scene>-seen')

    def test_line_conditions_and_a_quiet_companion(self):
        s = self.s
        s['Flags'] = ['go', 'wet']; s['Companion'] = False
        self.assertEqual(story.scene_text(s, SCENES[0], SCENES)[2:4], ['A room.', 'It is raining.'])

    def test_an_arrow_to_nowhere_and_a_lost_pending_scene(self):
        s = self.s
        s['Pending'] = 't-one'
        self.assertEqual(story.resolve_scene_choice(s, CONTENT, SCENES, 2), ['> Right.'])
        s['Pending'] = 't-gone'
        self.assertEqual(story.resolve_scene_choice(s, CONTENT, SCENES, 1), [])
        self.assertEqual(s['Pending'], '')

    def test_a_module_scene_shows_its_title(self):
        s = self.s
        s['Module'] = 'he'
        lines = story.scene_text(s, HE['Scenes'][0], HE['Scenes'])
        self.assertEqual(lines[1], '---- A dry job ----')
        self.assertEqual(s['Pending'], 'he-c1-s01')

    def test_the_ending_brings_its_achievement(self):
        s = self.s
        scenes = [{'Id': 'e', 'Act': 1, 'Trigger': '', 'Title': 'E', 'Text': ['x'], 'Choices': [{'Text': 'End.', 'Effects': {'flags': ['ending']}}]}]
        s['Pending'] = 'e'
        out = story.resolve_scene_choice(s, CONTENT, scenes, 1)
        self.assertTrue(out[-1].startswith('ACHIEVEMENT  '))
        self.assertIn('ending', s['Achievements'])


class EventTests(unittest.TestCase):
    def test_an_event_waits_for_its_number(self):
        s = fresh()
        game = dict(CONTENT, Events=[{'Id': 'ev-t', 'Text': 'A knock.', 'Weight': 1, 'Cond': '', 'Choices': [
            {'Text': 'Open.', 'Effects': {'heat': 2, 'flags': ['rush-job']}}, {'Text': 'Do not.'}]}])
        self.assertEqual(story.event_text(s, game['Events'][0]), ['', '** A knock.', '  1. Open.', '  2. Do not.', 'Type the number of your choice.'])
        self.assertEqual(s['PendingEvent'], 'ev-t')
        self.assertEqual(story.resolve_event_choice(s, game, 5), ['Choose 1 to 2.'])
        self.assertEqual(story.resolve_event_choice(s, game, 1), ['> Open.', 'Heat 0 -> 2 (+2).'])
        self.assertEqual((s['PendingEvent'], s['Rush'], s['Heat']), ('', True, 2))
        s['PendingEvent'] = 'ev-t'
        self.assertEqual(story.resolve_event_choice(s, game, 2), ['> Do not.'])
        s['PendingEvent'] = 'ev-gone'
        self.assertEqual(story.resolve_event_choice(s, game, 1), [])
        self.assertEqual(s['PendingEvent'], '')


class ModulePlayTests(unittest.TestCase):
    def setUp(self):
        self.s = fresh()

    def test_the_gate(self):
        s = self.s
        self.assertEqual(story.entry_text(HE), 'act 2 and Known with commons')
        self.assertEqual(story.entry_text({'Entry': '', 'MinAct': 3}), 'act 3')
        self.assertEqual(story.start_module(s, CONTENT, 'he'), ['THE HOUSE EDGE is for runners of level 3 and up. You are level 1.'])
        s['Level'] = 3                                   # every module asks for a level (owner 2026-11-25 15:24)
        self.assertEqual(story.start_module(s, CONTENT, 'he'), ['THE HOUSE EDGE is not open to you yet. It needs: act 2 and Known with commons.'])
        s['Act'] = 2
        self.assertFalse(story.entry_open(s, HE), 'the act is not enough')
        journal.add_standing(s, 'commons', 10, 'test')
        self.assertTrue(story.entry_open(s, HE))
        self.assertTrue(story.entry_open(s, {'Entry': '', 'MinAct': 2}))
        self.assertFalse(story.entry_open(s, {'Entry': '', 'MinAct': 3}))
        self.assertEqual(story.start_module(s, CONTENT, 'nope'), ['No side-campaign of that id. Type modules.'])
        s['Day'] = 6; s['ModuleWins'] = 4
        self.assertEqual(story.start_module(s, CONTENT, 'HE'), ['Side-campaign started: THE HOUSE EDGE.'])
        self.assertEqual((s['Module'], s['ModuleDay'], s['ModuleWins']), ('he', 6, 0))
        self.assertEqual(story.start_module(s, CONTENT, 'wf'), ['You are in he. Type leave first.'])

    def test_the_list(self):
        s = self.s
        lines = story.module_list_text(s, CONTENT)
        self.assertEqual(lines[0], 'SIDE-CAMPAIGNS AND SIDE QUESTS   start <id> begins one; leave drops the one you are in.')
        self.assertIn('  he    THE HOUSE EDGE                     level 3+   70 scenes  needs level 3', lines)
        rows = [l for l in lines if re.match(r'^  [a-z]+ ', l)]                 # a module's own line, as it always was
        self.assertEqual(sorted(l.split()[0] for l in rows), sorted(m['Prefix'] for m in CONTENT['Modules']), 'every module once')
        self.assertEqual(lines[1:3], ['', 'SIDE-CAMPAIGNS'], 'the campaigns first, then the quests by district')
        campaigns = len([m for m in CONTENT['Modules'] if not m.get('Quest')])
        self.assertEqual(sorted(l.split()[0] for l in rows[:campaigns]), sorted(m['Prefix'] for m in CONTENT['Modules'] if not m.get('Quest')))
        s['Act'] = 2; s['Level'] = 3; journal.add_standing(s, 'commons', 10, 'test'); s['Module'] = 'he'; s['ModulesDone'] = ['wf']
        lines = story.module_list_text(s, CONTENT)
        self.assertTrue(lines[3].endswith('ACTIVE') and lines[3].strip().startswith('he '), 'the one you are in leads its group')
        self.assertTrue(next(l for l in lines if l.strip().startswith('wf ')).endswith('finished'))
        self.assertEqual(story.module_list_text(s, dict(CONTENT, Modules=[])), ['No side-campaigns are installed.'])

    def test_the_modules_scenes_come_first_and_only_while_it_is_active(self):
        s = self.s
        self.assertEqual(len(story.scene_set(s, CONTENT)), len(CONTENT['Story']))
        s['Module'] = 'he'
        scenes = story.scene_set(s, CONTENT)
        self.assertEqual((scenes[0]['Id'], len(scenes)), ('he-c1-s01', 70 + len(CONTENT['Story'])))
        s['Scenes'] = [scene['Id'] for scene in CONTENT['Story']]
        self.assertEqual(story.due_scene(s, scenes)['Id'], 'he-c1-s01', 'a module scene has act 0')
        s['Module'] = ''
        self.assertIsNone(story.due_scene(s, HE['Scenes']), 'not in the module, not its scene')
        s['Clocks']['he-k'] = 1
        clock = [{'Id': 'he-x1', 'Act': 0, 'Module': 'he', 'Title': 'L', 'Trigger': 'clock:he-k:expired', 'Text': [], 'Choices': []}]
        self.assertIsNone(story.due_scene(s, clock), 'a module never started has no late scene either')

    def test_a_choice_that_sets_the_done_flag_ends_the_module(self):
        s = self.s
        s['Module'] = 'zz'
        scenes = [{'Id': 'zz-c1-end', 'Act': 0, 'Module': 'zz', 'Title': 'End', 'Trigger': '', 'Text': ['x'], 'Choices': [{'Text': 'Go home.', 'Effects': {'flags': ['zz-done']}}]}]
        s['Pending'] = 'zz-c1-end'
        self.assertEqual(story.resolve_scene_choice(s, CONTENT, scenes, 1), ['> Go home.', 'Side-campaign finished: zz.'])
        self.assertEqual((s['Module'], s['ModulesDone']), ('', ['zz']))

    def test_leaving_drops_the_module_whole(self):
        s = self.s
        self.assertEqual(story.leave_module(s), ['You are not in a side-campaign.'])
        s['Module'] = 'he'; s['Pending'] = 'he-c1-s03'
        s['Scenes'] = ['a1-wake', 'he-c1-s01']; s['Flags'] = ['left', 'he-saw-the-hand', 'hex-other']
        s['OpenEncounters'] = ['he-e01|0']; s['Counters'] = {'he-nights': 2, 'c': 1}; s['Clocks'] = {'he-clock': 9, 'k': 3}
        self.assertEqual(story.leave_module(s), ['You left he. Nothing of it is kept; start he begins it again.'])
        self.assertEqual((s['Module'], s['Pending'], s['Scenes'], s['Flags'], s['OpenEncounters'], s['Counters'], s['Clocks']),
                         ('', '', ['a1-wake'], ['left', 'hex-other'], [], {'c': 1}, {'k': 3}))

    def test_the_done_flag_ends_it_and_a_late_scene_may_still_come(self):
        s = self.s
        s['Module'] = 'he'
        self.assertEqual(story.complete_module_if_done(s), [])
        s['Flags'] = ['he-done']
        self.assertEqual(story.complete_module_if_done(s), ['Side-campaign finished: he.'])
        self.assertEqual((s['Module'], s['ModulesDone']), ('', ['he']))
        self.assertEqual(story.complete_module_if_done(s), [])
        self.assertEqual(story.start_module(s, CONTENT, 'he'), ['THE HOUSE EDGE is finished.'])
        late = [{'Id': 'he-x1', 'Act': 0, 'Module': 'he', 'Title': 'L', 'Trigger': 'clock:he-k:expired', 'Text': [], 'Choices': []},
                {'Id': 'he-x2', 'Act': 0, 'Module': 'he', 'Title': 'E', 'Trigger': 'flag:he-done and day:+0', 'Text': [], 'Choices': []},
                {'Id': 'he-x3', 'Act': 0, 'Module': 'he', 'Title': 'N', 'Trigger': 'start', 'Text': [], 'Choices': []}]
        self.assertEqual(story.due_scene(s, [late[2], late[0], late[1]])['Id'], 'he-x2', 'an epilogue on the done flag; an ordinary scene no more')
        s['Clocks']['he-k'] = 1
        self.assertEqual(story.due_scene(s, [late[2], late[0], late[1]])['Id'], 'he-x1')


class EncounterTests(unittest.TestCase):
    def setUp(self):
        self.s = fresh()
        self.s['Module'] = 'he'
        self.ice = CONTENT['Ice']

    def encounter(self, encounter_id):
        return next(e for e in HE['Encounters'] if e['Id'] == encounter_id)

    def test_the_ice_that_stands_in(self):
        resolve = lambda name, tier=1: story.resolve_encounter_ice(name, tier, HE, self.ice)      # noqa: E731
        self.assertEqual(resolve('Oil Lamp'), {'IceId': 'sen-1', 'Name': '', 'Protocol': ''})
        self.assertEqual(resolve('Barrier brute', 2), {'IceId': 'bar-2', 'Name': '', 'Protocol': 'brute'})
        self.assertEqual(resolve('Clay Tile brute'), {'IceId': 'sen-1', 'Name': 'Clay Tile brute', 'Protocol': ''}, 'not a catalog name: shown as written, a Sentry stands in')
        self.assertEqual(resolve('Gavel', 3), {'IceId': 'bar-1', 'Name': 'Gavel', 'Protocol': 'logic'}, 'the module says Barrier, logic, tier 1')
        self.assertEqual(resolve('Precedent'), {'IceId': 'sen-2', 'Name': 'Precedent', 'Protocol': 'logic'})
        self.assertEqual(resolve('Black', 1)['IceId'], 'blk-1', 'the nearest tier there is')
        self.assertEqual(resolve('Black', 4)['IceId'], 'blk-3')
        self.assertEqual(resolve('Tracer sideways', 2), {'IceId': 'trc-2', 'Name': '', 'Protocol': ''})
        self.assertEqual(story.resolve_encounter_ice('Barrier', 1, HE, []), {'IceId': '', 'Name': '', 'Protocol': ''})

    def test_a_run_is_one_node_per_ice_and_the_last_guards_the_objective(self):
        job = story.encounter_job(HE, self.encounter('he-e06'), 0, self.ice)
        self.assertEqual([(n['Id'], n['Kind'], n['IceId'], n['IceName'], n['Objective']) for n in job['Nodes']],
                         [('n1', 'Gateway', '', '', False), ('n2', 'Junction', 'bar-1', 'Gavel', False), ('n3', 'Junction', 'sen-1', '', False), ('n4', 'DataStore', 'sen-2', 'Precedent', True)])
        self.assertEqual(job['Links'], [{'A': 'n1', 'B': 'n2'}, {'A': 'n2', 'B': 'n3'}, {'A': 'n3', 'B': 'n4'}])
        self.assertEqual((job['Id'], job['Name'], job['Tier'], job['Payout'], job['Module'], job['EncounterKind'], job['TraceMax'], job['Entry']),
                         ('he-e06', 'THE HOUSE EDGE', 1, 0, 'he', 'run', 0, 'n1'))
        self.assertEqual(story.encounter_job(HE, self.encounter('he-e06'), 0, self.ice), job, 'no dice in it')
        self.assertEqual(system.check_template(job, self.ice), [])
        live = system.new_instance(job, self.ice)
        self.assertEqual((live['Nodes'][1]['Ice']['Name'], live['Nodes'][1]['Ice']['Protocol']), ('Gavel', 'logic'))

    def test_shift_tier_limits_and_the_kinds(self):
        enc = self.encounter
        self.assertEqual(story.encounter_job(HE, enc('he-e06'), 2, self.ice)['Tier'], 3)
        self.assertEqual(story.encounter_job(HE, enc('he-e13'), 5, self.ice)['Tier'], 4)
        self.assertEqual(story.encounter_job(HE, enc('he-e06'), -5, self.ice)['Tier'], 1)
        chase = story.encounter_job(HE, enc('he-e02'), 0, self.ice)
        self.assertEqual((chase['TraceMax'], [n['IceId'] for n in chase['Nodes']], chase['Nodes'][-1]['Objective']), (20, ['', 'sen-1', 'atk-1', ''], True))
        puzzle = story.encounter_job(HE, enc('he-e04'), 0, self.ice)
        self.assertEqual([(n['Kind'], n['IceId']) for n in puzzle['Nodes']], [('Gateway', ''), ('DataStore', 'bar-1')])
        boss = story.encounter_job(HE, dict(enc('he-e01'), Kind='boss', Ice=['Oil Lamp']), 0, self.ice)
        self.assertEqual([n['IceId'] for n in boss['Nodes']], ['', 'sen-1', 'blk-1'], 'a boss always has Black ICE at the end')
        self.assertTrue(story.encounter_job(HE, dict(enc('he-e01'), Note='a jackless terminal'), 0, self.ice)['Jackless'])
        self.assertFalse(chase['Jackless'])
        long_title = dict(HE, Title='T' * 50)
        self.assertEqual(len(story.encounter_job(long_title, enc('he-e01'), 0, self.ice)['Name']), 34)

    def test_a_scene_puts_its_encounter_on_the_board(self):
        s = self.s
        scene = next(sc for sc in HE['Scenes'] if sc['Id'] == 'he-c1-s05')
        self.assertEqual(story.open_scene_encounter(s, HE['Scenes'][0]), [])
        self.assertEqual(story.open_scene_encounter(s, scene), ['[ On the board now: he-e01. ]'])
        self.assertEqual(story.open_scene_encounter(s, dict(scene, EncounterShift=1)), ['[ On the board now: he-e01. ]'])
        self.assertEqual(s['OpenEncounters'], ['he-e01|1'], 'once on the board, with the newest shift')
        jobs = story.open_encounter_jobs(s, CONTENT)
        self.assertEqual([(j['Id'], j['Tier'], j['Shift']) for j in jobs], [('he-e01', 2, 1)])
        s['Module'] = ''
        self.assertEqual(story.open_encounter_jobs(s, CONTENT), [], 'only the active module')

    def test_a_scene_with_choices_opens_its_encounter_after_the_choice(self):
        s = self.s
        scene = next(sc for sc in HE['Scenes'] if sc['Id'] == 'he-c1-s05')
        printed = story.scene_text(s, scene, HE['Scenes'])
        self.assertFalse(any('On the board now' in line for line in printed))
        self.assertEqual(s['OpenEncounters'], [])
        answered = story.resolve_scene_choice(s, CONTENT, HE['Scenes'], 1)
        self.assertIn('[ On the board now: he-e01. ]', answered)
        self.assertEqual(s['OpenEncounters'], ['he-e01|0'])

    def test_a_reuse_forgets_the_old_result(self):
        s = self.s
        scene = dict(next(sc for sc in HE['Scenes'] if sc['Id'] == 'he-c1-s05'), EncounterReuse=True)
        s['Flags'] = ['he-e01-done', 'keep']; s['Scenes'] = ['he-c1-s05', 'he-c1-s01']
        story.open_scene_encounter(s, scene)
        self.assertEqual((s['Flags'], s['Scenes'], s['OpenEncounters']), (['keep'], ['he-c1-s01'], ['he-e01|0']))

    def test_done_and_failed(self):
        s = self.s
        books = Books(self, s)
        job = story.encounter_job(HE, self.encounter('he-e01'), 0, self.ice)
        s['OpenEncounters'] = ['he-e01|0']
        failed = books.step(lambda: story.complete_encounter(s, CONTENT, job, False))
        self.assertEqual(failed, ['FAILED: tap table nine\'s card feed for one hand', 'Heat 0 -> 1 (+1).', 'It is still on the board.'])
        self.assertEqual((s['OpenEncounters'], s['ModuleWins']), (['he-e01|0'], 0))
        self.assertTrue({'he-e01-failed', 'he-e01-noticed'} <= set(s['Flags']))
        done = books.step(lambda: story.complete_encounter(s, CONTENT, job, True))
        self.assertEqual(done[:2], ['DONE: tap table nine\'s card feed for one hand', 'Credits +200.'])
        self.assertEqual((s['OpenEncounters'], s['ModuleWins'], s['Credits']), ([], 1, 600))
        self.assertIn('he-e01-done', s['Flags']); self.assertNotIn('he-e01-failed', s['Flags'])
        self.assertEqual(story.complete_encounter(s, CONTENT, dict(job, Retry=False), False)[-1], 'Heat 1 -> 2 (+1).', 'a last chance does not come back')
        self.assertEqual(s['OpenEncounters'], [])

    def test_an_encounter_that_sets_the_done_flag_ends_the_module(self):
        s = self.s
        module = dict(HE, Prefix='zz', Encounters=[dict(self.encounter('he-e01'), Id='zz-e01', Reward={'flags': ['zz-done']})])
        game = dict(CONTENT, Modules=[module])
        s['Module'] = 'zz'
        out = story.complete_encounter(s, game, story.encounter_job(module, module['Encounters'][0], 0, self.ice), True)
        self.assertEqual(out[-1], 'Side-campaign finished: zz.')


def first_roll(seed):
    rng.init(seed)
    return rng.randint(1, 20)


class TalkTests(unittest.TestCase):
    def test_the_formula(self):
        s = fresh()
        s['Skills'] = {}
        journal.add_humanity(s, -40, 'test')
        self.assertEqual([story.talk_chance(s, t) for t in (1, 2, 3, 4)], [50, 40, 30, 20])
        journal.add_skill(s, 'negotiation', 4, 'test')
        self.assertEqual(story.talk_chance(s, 1), 70)
        journal.add_humanity(s, 9, 'test')
        self.assertEqual(story.talk_chance(s, 1), 70, 'humanity 69')
        journal.add_humanity(s, 1, 'test')
        self.assertEqual(story.talk_chance(s, 1), 80, 'humanity 70')
        journal.add_heat(s, 9, 'test')
        self.assertEqual(story.talk_chance(s, 1), 80, 'heat 9')
        journal.add_heat(s, 1, 'test')
        self.assertEqual(story.talk_chance(s, 1), 70, 'heat 10')
        journal.add_skill(s, 'negotiation', 6, 'test')
        self.assertEqual((story.talk_chance(s, 1), story.talk_chance(s, 9)), (95, 20), 'the d20: a natural 20 and a natural 1 cap it at 5..95')
        journal.add_skill(s, 'negotiation', -10, 'test'); journal.add_humanity(s, -50, 'test')
        self.assertEqual(story.talk_chance(s, 9), 5)

    def test_a_talk_is_one_shown_roll_then_a_day(self):
        wins, edge = 0, 0
        for seed in list(range(1, 41)) + [next(n for n in range(41, 5000) if first_roll(n) == 9)]:
            s = fresh(seed)
            s['Module'] = 'he'
            job = dict(story.encounter_job(HE, HE['Encounters'][0], 0, CONTENT['Ice']), EncounterKind='social')
            before = rng.state()['Draws']
            lines = story.social_encounter(s, CONTENT, job)
            self.assertEqual(lines[0], 'You go and talk. tap table nine\'s card feed for one hand')
            said = lines[1].split()
            self.assertEqual((said[0], said[1], said[4:7]), ('talks:', 'd20', ['against', 'DC', '11']), 'rank 0, tier 1, humanity 100: d20 + 2 vs DC 11')
            roll = int(said[2].rstrip(','))
            self.assertEqual(rng.state()['Draws'], before + 1, 'one draw from the game\'s dice')
            self.assertEqual(('he-e01-done' in s['Flags']), roll == 20 or (roll != 1 and roll + 2 >= 11))
            self.assertEqual(s['Day'], 2)
            self.assertEqual(s['SkillUsed'].get('negotiation'), 1, 'talking is a use of Negotiation')
            wins += roll + 2 >= 11
            if roll == 9 and 'he-e01-done' in s['Flags']:
                edge = 1
        self.assertTrue(15 <= wins <= 34, wins)
        self.assertEqual(edge, 1, 'meeting the DC exactly wins')


if __name__ == '__main__':
    unittest.main()

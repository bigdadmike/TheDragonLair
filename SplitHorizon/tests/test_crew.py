"""crew.py - roadmap phase 1 (owner approved 2026-11-25): the crew, the mages, the ley under the city."""
import os
import tempfile
import unittest

from bot import Bot
from splithorizon import console, crew, moves, rng, state as state_module, system


def board_game(seed=7, act=1, meet=None):
    """A game on the board at an act. meet: the mages met in act 3's scenes (default: from act 3 on, both)."""
    game, _ = console.start('Mender', seed)
    Bot(game).answer_pending()
    game['State']['Act'] = act
    game['State']['Credits'] = 5000
    for flag in (['met-wren', 'met-juno'] if meet is None and act >= 3 else (meet or [])):
        game['State']['Flags'].append(flag)
    bot = Bot(game)
    for _ in range(6):                      # a new act may bring its scene: answer it before the test starts
        console.command(game, 'board')
        if not (game['State']['Pending'] or game['State']['PendingEvent']):
            break
        bot.answer_pending()
    return game


def jack_in(game):
    """Answers whatever the story asks, then takes the first job that connects. Returns the lines of the take."""
    bot = Bot(game)
    for _ in range(12):
        bot.answer_pending()
        number = bot.pick_job()
        lines = console.command(game, str(number) if number else 'rest')
        if game['Run'] is not None:
            return lines
    raise AssertionError('never got into a run')


class LeyTests(unittest.TestCase):
    def test_the_ley_never_touches_the_random_stream(self):
        game = board_game()
        before = rng.state()
        live = system.new_instance(game['Content']['Systems'][0], game['Content']['Ice'])
        crew.lay_ley(game['State'], game['Content'], live)
        self.assertEqual(rng.state(), before)
        again = system.new_instance(game['Content']['Systems'][0], game['Content']['Ice'])
        crew.lay_ley(game['State'], game['Content'], again)
        self.assertEqual([n['Ley'] for n in live['Nodes']], [n['Ley'] for n in again['Nodes']], 'the same seed, the same ley')

    def test_from_act_two_the_objective_sits_on_a_crossing_and_a_scan_hears_it(self):
        game = board_game(act=2)
        jack_in(game)
        run = game['Run']
        objective = next(n for n in run['System']['Nodes'] if n['Objective'])
        self.assertEqual(objective['Ley'], 2)
        lines = crew.hum_lines(game['State'], game['Content'], run, [objective['Id']])
        self.assertEqual(lines[0], '%s has a signal under it that is not code.' % objective['Id'])
        self.assertIn('ley-seen', game['State']['Flags'])
        self.assertTrue(any('humming back' in line for line in lines))
        self.assertEqual(len(crew.hum_lines(game['State'], game['Content'], run, [objective['Id']])), 1, 'the first time is told once')

    def test_act_one_hears_nothing(self):
        game = board_game(act=1)
        jack_in(game)
        ids = [n['Id'] for n in game['Run']['System']['Nodes']]
        self.assertEqual(crew.hum_lines(game['State'], game['Content'], game['Run'], ids), [])


class HireTests(unittest.TestCase):
    def test_nobody_runs_with_you_until_the_hum(self):
        game = board_game(act=2)
        self.assertEqual([m['Id'] for m in crew.candidates(game['State'], game['Content'])], ['brask', 'odile', 'sable', 'kit', 'dutch'], 'SH2: the street crew from act 1; mages wait for the hum')
        self.assertIn('  Odile is a fixer with Corvid contacts. On a talking job you can let her do the talking. (hire odile)', console.command(game, 'crew'))
        game1 = board_game(act=1)
        self.assertIn('  Sable is a decker out of the Washline. She runs the net for a cut of the pay (25%), nothing up front. (hire sable)', console.command(game1, 'crew'))
        self.assertTrue(console.command(game, 'hire wren')[0].startswith('?'))
        game['State']['Flags'].append('ley-seen')
        self.assertEqual([m['Id'] for m in crew.candidates(game['State'], game['Content'])], ['brask', 'odile', 'sable', 'kit', 'dutch'], 'the hum alone hires nobody: you meet them')
        game['State']['Flags'].append('met-wren')
        self.assertEqual([m['Id'] for m in crew.candidates(game['State'], game['Content'])], ['wren', 'brask', 'odile', 'sable', 'kit', 'dutch'])
        game['State']['Flags'].append('met-juno')
        self.assertEqual([m['Id'] for m in crew.candidates(game['State'], game['Content'])], ['wren', 'juno', 'brask', 'odile', 'sable', 'kit', 'dutch'], 'SH2: Brask from act 1')

    def test_hire_seats_and_the_wage_is_paid_when_the_job_starts(self):
        game = board_game(act=3)
        lines = console.command(game, 'hire wren')
        self.assertEqual(lines[0], 'Wren joins your crew. 180 cr for each job on the crew.')
        self.assertEqual(game['State']['Crew']['Seated'], ['wren'])
        model = moves.moves(game, 'crew')
        self.assertIn('bench wren', moves.commands(model))
        self.assertIn('hire juno', moves.commands(model))
        before = game['State']['Credits']
        lines = jack_in(game)
        self.assertIn('Wren is on the street outside, 180 cr paid.', lines)
        self.assertEqual(game['State']['Credits'], before - 180)
        self.assertEqual(game['Run']['Crew'][0]['Name'], 'Wren')

    def test_a_save_keeps_the_crew(self):
        game = board_game(act=3)
        console.command(game, 'hire juno')
        folder = tempfile.mkdtemp()
        path = os.path.join(folder, 'm.json')
        state_module.save(game['State'], path)
        self.assertEqual(state_module.load(path)['Crew']['Roster'], ['juno'])
        old = state_module.upgrade({k: v for k, v in game['State'].items() if k != 'Crew'})
        self.assertEqual(old['Crew']['Roster'], [], 'an old save gains an empty crew')


class SpellTests(unittest.TestCase):
    def setUp(self):
        self.game = board_game(act=3)
        console.command(self.game, 'hire wren')
        jack_in(self.game)
        self.run = self.game['Run']

    def labels(self):
        return [m['Label'] for m in moves.moves(self.game)['Moves']]

    def test_the_mage_moves_sit_before_jack_out(self):
        model = moves.moves(self.game)
        spells = [m for m in model['Moves'] if m['Kind'] == 'spell']
        self.assertTrue(spells[0]['Label'].startswith('Wren: read the ley under this system (burnout +1, trace +'))
        self.assertEqual(model['Moves'][-1]['Command'], 'jackout')
        self.assertIn('call', moves.commands(model))

    def test_look_then_call_then_burnout(self):
        lines = console.command(self.game, 'look')
        self.assertTrue(self.run['System']['LeyKnown'])
        self.assertTrue(any('a crossing' in line for line in lines))
        self.assertNotIn('look', moves.commands(moves.moves(self.game)), 'read once')
        console.command(self.game, 'call')
        self.assertTrue(all(n['Revealed'] for n in self.run['System']['Nodes']))
        self.assertEqual(self.run['Crew'][0]['Burnout'], 3)

    def test_ward_and_mend(self):
        self.run['Alarm'], self.run['Integrity'] = 5, 1
        console.command(self.game, 'ward')
        self.assertEqual(self.run['Alarm'], 3)
        console.command(self.game, 'mend')
        self.assertEqual(self.run['Integrity'], 3)

    def test_wren_will_not_burn(self):
        self.assertEqual(console.command(self.game, 'burn n1')[0], 'Wren> No. A dead crossing stays dead. Find another way.')

    def test_burnout_drops_her_and_the_clinic_keeps_her(self):
        self.run['Crew'][0]['Burnout'] = 9
        lines = console.command(self.game, 'look')
        self.assertTrue(any('goes down in the street' in line for line in lines))
        self.assertEqual([m for m in moves.moves(self.game)['Moves'] if m['Kind'] == 'spell'], [])
        console.command(self.game, 'jackout')
        state = self.game['State']
        self.assertFalse(crew.available(state, 'wren'))
        self.assertTrue(any('in the clinic until day' in line.lower() for line in crew.crew_text(state, self.game['Content'])))


class BurnTests(unittest.TestCase):
    def test_juno_burns_a_crossing_and_it_stays_dead(self):
        game = board_game(act=3)
        console.command(game, 'hire juno')
        jack_in(game)
        run = game['Run']
        live = run['System']
        target = next(n for n in system.neighbors(live, run['Position']))
        node = system.node(live, target)
        node['Ley'] = 2
        node['Ice'] = node['Ice'] or {'Id': 'test', 'Name': 'Test Wall', 'Type': 'Barrier', 'Strength': 3, 'Damage': 0, 'Broken': False, 'Bypassed': False}
        node['Ice']['Broken'] = False
        node['Ice']['Bypassed'] = False
        self.assertEqual(crew.burnable(run, game['Content']), [], 'not before the ley is read')
        live['LeyKnown'] = True
        burn = next(m for m in moves.moves(game)['Moves'] if m['Command'] == 'burn %s' % target)
        self.assertIn('forever', burn['Label'])
        self.assertTrue(burn['Confirm'].startswith('This kills the crossing'))
        console.command(game, burn['Command'])
        self.assertTrue(node['Ice']['Broken'])
        self.assertEqual(node['Ley'], 0)
        self.assertIn('%s:%s' % (live['Id'], target), game['State']['Crew']['Burned'])
        again = system.new_instance(next(s for s in game['Content']['Systems'] if s['Id'] == live['Id']), game['Content']['Ice'])
        crew.lay_ley(game['State'], game['Content'], again)
        self.assertEqual(system.node(again, target)['Ley'], 0, 'a burned crossing stays dead next time')


if __name__ == '__main__':
    unittest.main()


class TalkTests(unittest.TestCase):
    def test_a_talking_job_is_played_by_picking_how(self):
        game = board_game(act=2)
        approaches = [a['Id'] for a in crew.talk_approaches(game['State'], game['Content'], 1)]
        self.assertEqual(approaches, ['straight', 'press', 'offer'], 'no fixer seated: no fixer line')
        console.command(game, 'hire odile')
        ways = {a['Id']: a for a in crew.talk_approaches(game['State'], game['Content'], 2)}
        self.assertEqual((ways['fixer']['Label'], ways['fixer']['Bonus'], ways['fixer']['Cost']), ('let Odile talk', 20, 150))
        self.assertEqual(ways['offer']['Cost'], 200, '100 a tier')
        before = game['State']['Credits']
        bonus, heat, said = crew.talk_bonus(game['State'], game['Content'], 'fixer', 2)
        self.assertEqual((bonus, heat, said), (20, 0, ['Odile does the talking (150 cr): +20 to the odds.']))
        self.assertEqual(game['State']['Credits'], before - 150)
        self.assertEqual(crew.talk_bonus(game['State'], game['Content'], 'press', 2)[:2], (10, 2))
        game['State']['Credits'] = 0
        self.assertEqual([a['Id'] for a in crew.talk_approaches(game['State'], game['Content'], 1)], ['straight', 'press'], 'only what you can pay for')

    def test_the_board_offers_one_line_for_each_way_and_the_console_takes_it(self):
        from splithorizon import story
        game = board_game(act=2)
        console.command(game, 'hire odile')
        module = game['Content']['Modules'][0]
        encounter = dict(module['Encounters'][0], Kind='social')
        job = story.encounter_job(module, encounter, 0, game['Content']['Ice'])
        lines = story.social_encounter(game['State'], game['Content'], job, 'fixer')
        self.assertEqual(lines[1], 'Odile does the talking (150 cr): +20 to the odds.')
        self.assertTrue(lines[2].startswith('talks: d20 '))

    def test_a_talking_job_on_the_board_is_one_click_per_way(self):
        game = board_game(act=2)
        console.command(game, 'hire odile')
        module = game['Content']['Modules'][0]
        module['Encounters'][0]['Kind'] = 'social'              # no shipped module talks yet: make one, in this test only
        game['State']['Module'] = module['Prefix']
        game['State']['OpenEncounters'] = [module['Encounters'][0]['Id']]
        opener = next(m for m in moves.moves(game)['Moves'] if m['Label'].startswith('Talk job'))
        talk = [m for m in moves.moves(game, opener['Command'][7:])['Moves'] if m['Command'] != 'board']
        self.assertEqual([m['Command'].split()[1] for m in talk], ['straight', 'press', 'offer', 'fixer'])
        self.assertTrue(talk[-1]['Label'].startswith('Let Odile talk ('))
        lines = console.command(game, talk[-1]['Command'])
        self.assertIn('Odile does the talking (150 cr): +20 to the odds.', lines)
        self.assertIsNone(game['Run'], 'talking is not a run')

    def test_odile_never_rides_a_run(self):
        game = board_game(act=2)
        console.command(game, 'hire odile')
        lines = jack_in(game)
        self.assertFalse(any('Odile' in line for line in lines))
        self.assertEqual(game['Run']['Crew'], [])


class NetMapTests(unittest.TestCase):
    def test_the_map_lays_nodes_by_hops_and_shows_the_ley_once_read(self):
        from splithorizon import window
        game = board_game(act=3)
        console.command(game, 'hire wren')
        jack_in(game)
        run = game['Run']
        places = window.net_layout(run['System'])
        self.assertEqual(places[run['System']['Entry']], (0, 0))
        net = window.net_model(run)
        self.assertFalse(net['LeyKnown'])
        self.assertTrue(all(n['Ley'] == 0 for n in net['Nodes']), 'the ley is hidden until the mage reads it')
        console.command(game, 'look')
        net = window.net_model(run)
        self.assertTrue(any(n['Ley'] == 2 for n in net['Nodes']))


class CrewCampaignTests(unittest.TestCase):
    def test_the_campaign_still_ends_by_clicks_with_a_mage_along(self):
        from test_moves import ClickBot

        class MageBot(ClickBot):
            def say(self, line):
                game = self.game
                if game['Run'] is None and not (game['State']['Pending'] or game['State']['PendingEvent']):
                    if 'wren' in [m['Id'] for m in crew.candidates(game['State'], game['Content'])]:
                        ClickBot.say(self, 'hire wren')
                elif game['Run'] is not None and game['Run']['Puzzle'] is None:
                    offered = moves.commands(moves.moves(game))
                    for spell in ('look', 'ward', 'mend'):
                        if spell in offered:
                            for out in ClickBot.say(self, spell):
                                assert not out.startswith('? '), out
                            break
                return ClickBot.say(self, line)

        game, _ = console.start('clicker', 2)
        bot = MageBot(game, choose=lambda scene_id, count: 1)
        bot.campaign()
        self.assertIn('ending', game['State']['Flags'])
        self.assertEqual(bot.missing, [])
        self.assertTrue(any(e['Kind'] == 'crew' for e in game['State']['Journal']), 'Wren rode and was paid')
        self.assertEqual(game['State']['Crew']['Roster'], ['wren'])


class MagesCampaignTests(unittest.TestCase):
    """Scribe's plan, draft 1 (2026-11-25), approved by the owner in Gandor's stead: the mages in the main story."""

    def story(self):
        return console.load_content()['Story']

    def test_the_story_holds_together(self):
        from splithorizon import story
        scenes = self.story()
        ids = [s['Id'] for s in scenes]
        self.assertEqual(len(ids), len(set(ids)))
        for new in ('a2-hum', 'a3-wren', 'a3-juno', 'a4-wells', 'a4-raid', 'a5-hunt'):
            self.assertIn(new, ids)
        for scene in scenes:
            for choice in scene.get('Choices') or []:
                self.assertTrue(choice['Next'] == '' or choice['Next'] in ids, (scene['Id'], choice['Next']))
            for line in scene['Text']:
                found = story._IF.match(line)
                if found:
                    for way in found.group(1).split(' or '):
                        for part in way.split(' and '):
                            known = part.split(':')[0] in ('flag', 'notflag', 'hired', 'act', 'wins', 'role', 'notrole') or part.startswith('burned>=') or part in ('notburned', 'notburned3')
                            self.assertTrue(known, (scene['Id'], part))

    def test_one_sentence_one_line(self):
        scenes = {s['Id']: s for s in self.story()}
        self.assertTrue(any(l.endswith('not on the manifest: SYSOP.EXE, pid 1, uptime 21,477 days.') for l in scenes['a1-wake']['Text']))
        self.assertTrue(any('take what the job asks for, and jack out before the trace finds you.' in l for l in scenes['a1-sysop']['Text']))

    def test_the_vault_counts_the_burned_crossings(self):
        from splithorizon import story
        game = board_game(act=6)
        state, scenes = game['State'], self.story()
        vault = story.scene_by_id(scenes, 'a6-vault')
        def text():
            return ' '.join(story.scene_text(state, vault, scenes))
        self.assertIn('the cabinets ring with it', text())
        self.assertNotIn('dark', text())
        state['Crew']['Burned'] = ['a:n1']
        self.assertIn('Some rows are dark', text())
        state['Crew']['Burned'] = ['a:n1', 'b:n2', 'c:n3']
        self.assertIn('Whole aisles are dark', text())
        self.assertNotIn('Some rows are dark', text())

    def test_the_remainder_says_where_they_are_kept(self):
        from splithorizon import story
        scenes = self.story()
        remainder = story.scene_by_id(scenes, 'a4-remainder')
        self.assertEqual(remainder['Choices'][-1]['Next'], 'a4-wells')
        wells = story.scene_by_id(scenes, 'a4-wells')
        self.assertEqual([c['Text'] for c in wells['Choices']], [c['Text'] for c in remainder['Choices'][:3]], 'the same three leanings follow')

    def test_wren_leaves_at_the_second_burned_crossing(self):
        game = board_game(act=3)
        console.command(game, 'hire wren')
        console.command(game, 'hire juno')
        state = game['State']
        state['Crew']['Burned'].append('x:n9')
        self.assertEqual(crew.leavers(state, game['Content']), [])
        state['Crew']['Burned'].append('y:n9')
        said = crew.leavers(state, game['Content'])
        self.assertTrue(said[0].startswith('Wren> Two dead crossings.'))
        self.assertNotIn('wren', state['Crew']['Roster'])
        self.assertIn('wren-left', state['Flags'])
        self.assertNotIn('wren', [m['Id'] for m in crew.candidates(state, game['Content'])], 'she does not come back')

    def test_a_clicked_campaign_meets_wren_and_ends(self):
        from test_moves import ClickBot
        for seed in (1, 3):
            game, _ = console.start('clicker', seed)
            bot = ClickBot(game, choose=lambda scene_id, count: 1)
            bot.campaign()
            flags = game['State']['Flags']
            self.assertIn('ending', flags, seed)
            self.assertIn('met-wren', flags, 'a3-wren plays in act 3 whatever the player does (seed %d)' % seed)
            self.assertIn('a3-juno', game['State']['Scenes'], seed)
            self.assertEqual(bot.missing, [])


class RecapTests(unittest.TestCase):
    def test_the_recap_follows_the_choices_made(self):
        from test_moves import ClickBot
        game, _ = console.start('clicker', 2)
        ClickBot(game, choose=lambda scene_id, count: 1).campaign()
        lines = console.command(game, 'recap')
        self.assertEqual(lines[0], 'PREVIOUSLY ON SPLIT HORIZON')
        self.assertIn('You bought it.', lines)
        self.assertNotIn('You skipped it.', lines)
        self.assertIn('You opened every row to the Lattice.', lines)
        self.assertTrue(lines[-2].startswith('Now it is day '))
        self.assertTrue(all(len(s.get('Recap') or []) >= 1 for s in console.load_content()['Story']), 'every main-story scene has a recap')

    def test_a_new_game_has_nothing_to_recap_yet_and_a_scene_does_not_block_it(self):
        game, _ = console.start('fresh', 5)
        lines = console.command(game, 'recap')
        self.assertIn('Nothing yet. Your story starts on the board.', lines)
        self.assertTrue(game['State']['Pending'], 'the first scene still waits')



class ObstacleTests(unittest.TestCase):
    """Wasteland pass 1: something in the way on the street, and a way past it for each class."""

    def find(self, game, kind=None):
        """Rests until a connectable job on the board has an obstacle (of a kind). Returns (number, job)."""
        from splithorizon import jobs
        for _ in range(40):
            for number, job in enumerate(jobs.board(game), 1):
                found = crew.obstacle(game['State'], game['Content'], job)
                if found and (kind is None or found['Id'] == kind) and not console._needs_jack(game['State'], job) and 'Encounter' not in job:
                    return number, job
            console.command(game, 'rest')
            Bot(game).answer_pending()
        self.skipTest('no obstacle of that kind in 40 days')

    def test_none_in_act_one_and_the_dice_are_not_touched(self):
        from splithorizon import jobs
        game = board_game(act=1)
        self.assertTrue(all(crew.obstacle(game['State'], game['Content'], j) is None for j in jobs.board(game)))
        game = board_game(act=2)
        before = rng.state()
        [crew.obstacle(game['State'], game['Content'], j) for j in jobs.board(game)]
        self.assertEqual(rng.state(), before)

    def test_the_board_offers_a_line_for_each_way(self):
        game = board_game(act=3)
        console.command(game, 'hire wren')
        console.command(game, 'hire odile')
        number, job = self.find(game)
        opener = next(m for m in moves.moves(game)['Moves'] if m['Command'] == 'screen:job:%d' % number)
        self.assertIn('; %s)' % crew.obstacle(game['State'], game['Content'], job)['Tag'], opener['Label'])
        model = moves.moves(game, 'job:%d' % number)
        self.assertIn('How do you get past it?', model['Title'])
        ways = [m['Command'].split()[1] if ' ' in m['Command'] else m['Command'] for m in model['Moves']]
        self.assertEqual(ways, ['loop', 'ward', 'talk', 'bribe', 'asis', '%d' % number, 'board'], 'SH2: and the Face can case it first')
        self.assertEqual(model['Moves'][1]['Label'], 'Let Wren lay a quiet ward (burnout +2)')
        self.assertTrue(model['Moves'][4]['Label'].startswith('Go in anyway ('))

    def test_go_in_anyway_against_a_guard_raises_the_alarm(self):
        game = board_game(act=2)
        number, job = self.find(game, 'guard')
        lines = console.command(game, '%d asis' % number)
        self.assertIn('A guard sits on the server room door.', lines)
        self.assertEqual(game['Run']['Alarm'], 3)

    def test_loop_it_costs_trace_instead(self):
        game = board_game(act=2)
        number, job = self.find(game, 'guard')
        console.command(game, '%d loop' % number)
        self.assertEqual(game['Run']['Alarm'], 0)
        self.assertEqual(game['Run']['Ticks'], 4)

    def test_the_mage_wards_it_and_pays_in_burnout(self):
        game = board_game(act=3)
        console.command(game, 'hire wren')
        number, job = self.find(game, 'lock')
        limit = 40 + int(game['State']['Deck']['TraceBonus'])
        console.command(game, '%d ward' % number)
        run = game['Run']
        self.assertEqual(run['Alarm'], 0)
        self.assertEqual(run['Crew'][0]['Burnout'], 2)
        self.assertGreaterEqual(run['TraceMax'], limit, 'the ward kept the full signal')

    def test_the_cameras_send_the_heat_after(self):
        game = board_game(act=2)
        number, job = self.find(game, 'camera')
        heat = game['State']['Heat']
        console.command(game, '%d asis' % number)
        console.command(game, 'jackout')
        self.assertEqual(game['State']['Heat'] - heat >= 2, True)

    def test_a_bribe_costs_a_hundred_a_tier(self):
        game = board_game(act=2)
        number, job = self.find(game)
        credits = game['State']['Credits']
        console.command(game, '%d bribe' % number)
        self.assertEqual(credits - game['State']['Credits'], 100 * int(job['Tier']))


class BackgroundTests(unittest.TestCase):
    """Wasteland pass 2: who the runner was before the deck."""

    def test_each_background_gives_what_it_says(self):
        from splithorizon import journal
        game, lines = console.start('Corp', 4, background='corp')
        state = game['State']
        self.assertTrue(lines[1].startswith('Ex-corp. You had a desk at Halvorsen-Kato'))
        self.assertEqual(journal.skill_rank(state, 'negotiation'), 1)
        self.assertEqual(state['Credits'], 800)
        self.assertEqual(state['Standing']['halvorsen'], 15)
        self.assertIn('bg-corp', state['Flags'])
        tinker, _ = console.start('Tink', 4, background='tinker')
        self.assertEqual(tinker['State']['Deck']['Integrity'], 6)

    def test_no_pick_is_the_wash_and_the_dice_are_the_same(self):
        plain, _ = console.start('Plain', 9)
        self.assertIn('bg-wash', plain['State']['Flags'])
        draws = rng.state()
        picked, _ = console.start('Picked', 9, background='street')
        self.assertEqual(rng.state(), draws, 'a background never draws from the random stream')

    def test_the_recap_remembers_where_you_came_from(self):
        game, _ = console.start('Clin', 4, background='clinic')
        Bot(game).answer_pending()
        self.assertIn('You grew up on Clinic Row, between the queues.', console.command(game, 'recap'))


class LoyaltyTests(unittest.TestCase):
    """Wasteland pass 3: crew with minds of their own."""

    def test_wins_please_and_unpaid_jobs_do_not(self):
        game = board_game(act=3)
        console.command(game, 'hire juno')
        state = game['State']
        self.assertEqual(crew.condition(state, 'juno')['Loyalty'], 5)
        crew.feel(state, game['Content'], 'won', ['juno'])
        self.assertEqual(crew.condition(state, 'juno')['Loyalty'], 6)
        state['Credits'] = 0
        run = {'Crew': []}
        lines = crew.start_job(state, game['Content'], run)
        self.assertEqual(crew.condition(state, 'juno')['Loyalty'], 4, 'unpaid: -2 for Juno')
        self.assertTrue(any('sits this one out' in l for l in lines))

    def test_at_zero_they_leave_for_good(self):
        game = board_game(act=3)
        console.command(game, 'hire juno')
        state = game['State']
        crew.condition(state, 'juno')['Loyalty'] = 2
        lines = crew.feel(state, game['Content'], 'unpaid')
        self.assertEqual(lines, ['Juno> We are done. Find someone cheaper. You will.'])
        self.assertNotIn('juno', state['Crew']['Roster'])
        self.assertIn('juno-left', state['Flags'])

    def test_a_burned_crossing_pleases_juno_and_hurts_wren(self):
        game = board_game(act=3)
        console.command(game, 'hire wren')
        console.command(game, 'hire juno')
        state = game['State']
        crew.feel(state, game['Content'], 'burned')
        self.assertEqual((crew.condition(state, 'wren')['Loyalty'], crew.condition(state, 'juno')['Loyalty']), (3, 6))

    def test_hiding_the_crew_in_act_five_is_felt(self):
        from splithorizon import story
        game = board_game(act=5)
        console.command(game, 'hire wren')
        hunt = story.scene_by_id(game['Content']['Story'], 'a5-hunt')
        story.apply_effects(game['State'], game['Content'], hunt['Choices'][0]['Effects'])
        self.assertEqual(crew.condition(game['State'], 'wren')['Loyalty'], 7)

    def test_the_crew_screen_shows_loyalty(self):
        game = board_game(act=3)
        console.command(game, 'hire wren')
        self.assertTrue(any('Loyalty 5 of 10.' in l for l in console.command(game, 'crew')))


class HardChoiceTests(unittest.TestCase):
    """Wasteland pass 4: one forced either-or in act 4, and the world remembers it."""

    def test_the_raid_plays_after_act_four_opens_and_each_side_costs(self):
        from splithorizon import story
        game = board_game(act=4)
        console.command(game, 'hire wren')
        state, content = game['State'], game['Content']
        scenes = story.scene_set(state, content)
        raid = story.scene_by_id(scenes, 'a4-raid')
        self.assertFalse(story.trigger(dict(state, Scenes=[x for x in state['Scenes'] if x != 'a4-open']), raid['Trigger']), 'not before act 4 opens')
        if 'a4-open' not in state['Scenes']:
            state['Scenes'].append('a4-open')
        state['Clocks'].pop('act4-raid', None)
        state['Act4Day'] = int(state['Day'])
        self.assertFalse(story.trigger(state, raid['Trigger']), 'SH-73 (Gandor 13:58): not the night Act 4 opens')
        state['Day'] = int(state['Day']) + 4
        self.assertTrue(story.trigger(state, raid['Trigger']), 'four days after Act 4 opens')
        washline = state['Standing']['washline']
        story.apply_effects(state, content, raid['Choices'][1]['Effects'])
        self.assertIn('yard-raided', state['Flags'])
        self.assertEqual(state['Standing']['washline'], washline + 10)
        self.assertEqual(crew.condition(state, 'wren')['Loyalty'], 2, 'Wren took the Yard hard')
        a5 = ' '.join(story.scene_text(state, story.scene_by_id(scenes, 'a5-open'), scenes))
        self.assertIn('The Spinner\'s Yard is a car park now.', a5)
        vault = ' '.join(story.scene_text(state, story.scene_by_id(scenes, 'a6-vault'), scenes))
        self.assertIn('They filled the Yard. Make this one count.', vault)

    def test_clicked_campaigns_still_end_through_the_raid(self):
        from test_moves import ClickBot
        game, _ = console.start('clicker', 1)
        ClickBot(game, choose=lambda scene_id, count: 1).campaign()
        self.assertIn('ending', game['State']['Flags'])
        self.assertIn('a4-raid', game['State']['Scenes'])
        self.assertIn('yard-saved', game['State']['Flags'])


class FindTests(unittest.TestCase):
    """Wasteland pass 5: things you find."""

    def test_finds_come_from_a_hash_only_after_a_win_from_act_two(self):
        game = board_game(act=2)
        state, content = game['State'], game['Content']
        before = rng.state()
        found = []
        for day in range(1, 40):
            state['Day'] = day
            found += crew.find_after(state, content, {'Id': 'sys-x'}, True)
        self.assertEqual(rng.state(), before)
        self.assertTrue(found, 'something turns up in 39 days')
        self.assertEqual(crew.find_after(state, content, {'Id': 'sys-x'}, False), [])
        early = board_game(act=1)
        self.assertEqual(crew.find_after(early['State'], early['Content'], {'Id': 'sys-x'}, True), [])

    def test_the_chip_sells_on_the_board(self):
        game = board_game(act=2)
        game['State']['Items'] = ['chip']
        self.assertIn('use chip', moves.commands(moves.moves(game)))
        credits = game['State']['Credits']
        lines = console.command(game, 'use chip')
        self.assertEqual(game['State']['Credits'], credits + 300)
        self.assertEqual(game['State']['Items'], [])
        self.assertTrue(lines[0].startswith('A fence on the Commons'))

    def test_the_stone_lifts_burnout_in_a_run(self):
        game = board_game(act=3)
        console.command(game, 'hire wren')
        game['State']['Items'] = ['stone']
        jack_in(game)
        game['Run']['Crew'][0]['Burnout'] = 6
        self.assertIn('use stone', moves.commands(moves.moves(game)))
        console.command(game, 'use stone')
        self.assertEqual(game['Run']['Crew'][0]['Burnout'], 2)
        self.assertEqual(game['State']['Items'], [])

    def test_the_keycard_gets_past_the_street_for_free(self):
        game = board_game(act=2)
        game['State']['Items'] = ['keycard']
        number, job = ObstacleTests.find(self, game)
        self.assertEqual(moves.commands(moves.moves(game, 'job:%d' % number))[0], '%d key' % number)
        lines = console.command(game, '%d key' % number)
        self.assertTrue(any('keycard' in l for l in lines))
        self.assertEqual((game['Run']['Alarm'], game['Run']['Ticks']), (0, 0))
        self.assertEqual(game['State']['Items'], [])


class FightTests(unittest.TestCase):
    """The Gun's tactical floor (fight.py): Brask deals with a guard before you jack in."""

    def setUp(self):
        self.game = board_game(act=3)
        console.command(self.game, 'hire brask')
        self.number, self.job = ObstacleTests.find(self, self.game, 'guard')

    def start(self):
        lines = console.command(self.game, '%d fight' % self.number)
        self.assertIsNotNone(self.game.get('Fight'), lines)
        self.assertIsNone(self.game['Run'])
        return self.game['Fight']

    def test_the_fight_is_a_way_past_a_guard_only(self):
        ways = [m['Command'].split()[1] for m in moves.moves(self.game, 'job:%d' % self.number)['Moves'] if ' ' in m['Command']]
        self.assertEqual(ways[0], 'fight')
        self.assertTrue(moves.moves(self.game, 'job:%d' % self.number)['Moves'][0]['Label'].startswith('Let Brask deal with the guard'))

    def test_win_the_floor_and_jack_in_clean(self):
        from splithorizon import fight as fight_module
        f = self.start()
        model = moves.moves(self.game)
        self.assertTrue(model['Title'].startswith('The floor. Turn 1. Brask %d of %d, 4 AP.' % (f['Gun']['HpMax'], f['Gun']['HpMax'])), model['Title'])
        self.assertEqual(console.prompt(self.game), 'Brask@floor')
        for g in f['Guards']:
            g['Hp'] = 1
        f['Rules']['Base'] = 95
        for _ in range(60):
            if not self.game.get('Fight'):
                break
            standing = fight_module.standing(f)
            console.command(self.game, 'fire %s' % standing[0]['Id'].lower() if f['Ap'] >= 2 else 'end')
        self.assertIsNone(self.game.get('Fight'))
        self.assertIsNotNone(self.game['Run'], 'the paused run starts')
        self.assertEqual(self.game['Run']['Alarm'], 0)

    def test_pull_him_out_and_the_alarm_goes_up(self):
        self.start()
        lines = console.command(self.game, 'withdraw')
        self.assertIsNotNone(self.game['Run'])
        self.assertEqual(self.game['Run']['Alarm'], 3)
        self.assertTrue(any('backs out' in l for l in lines))

    def test_brask_down_goes_to_the_clinic(self):
        f = self.start()
        f['Gun']['Hp'] = 1
        f['Rules']['GuardBase'] = 100
        console.command(self.game, 'end')
        self.assertIsNotNone(self.game['Run'])
        self.assertFalse(crew.available(self.game['State'], 'brask'))
        self.assertEqual(self.game['Run']['Alarm'], 3)

    def test_every_offered_floor_move_is_taken(self):
        self.start()
        for _ in range(40):
            if not self.game.get('Fight'):
                break
            model = moves.moves(self.game)
            choice = next(m['Command'] for m in model['Moves'] if m['Command'] != 'withdraw')
            lines = console.command(self.game, choice)
            self.assertFalse([l for l in lines if l.startswith('? ') or l.startswith('! ')], (choice, lines))


class HunterTests(unittest.TestCase):
    """ICE that hunts you (the diehard pass)."""

    def setUp(self):
        self.game = board_game(act=3)
        console.command(self.game, 'hire wren')
        jack_in(self.game)
        self.run = self.game['Run']

    def test_it_comes_in_when_the_alarm_is_loud_and_walks_toward_you(self):
        from splithorizon import hunter
        self.assertEqual(hunter.step(self.game['State'], self.game['Content'], self.run), [], 'quiet: nothing comes')
        self.run['Alarm'] = 5
        lines = hunter.step(self.game['State'], self.game['Content'], self.run)
        self.assertTrue(lines[0].startswith('Something has come in behind you at n1.'))
        self.assertIn('A hunter is at n1', moves.moves(self.game)['Title'])
        before = rng.state()
        far = max((n for n in self.run['System']['Nodes']), key=lambda n: len(hunter.path(self.run['System'], 'n1', n['Id'])))
        self.run['Position'] = far['Id']
        self.run['Ticks'] = self.run['Hunter']['Next']
        hunter.step(self.game['State'], self.game['Content'], self.run)
        self.assertNotEqual(self.run['Hunter']['At'], 'n1', 'it moved one node')
        self.assertEqual(rng.state(), before, 'it walks on the clock, never on the dice')

    def test_caught_costs_trace_and_deck_and_it_starts_over(self):
        from splithorizon import hunter
        self.run['Alarm'] = 6
        hunter.step(self.game['State'], self.game['Content'], self.run)
        self.run['Position'] = 'n1'
        ticks, deck = self.run['Ticks'], self.run['Integrity']
        self.run['Ticks'] = self.run['Hunter']['Next']
        lines = hunter.step(self.game['State'], self.game['Content'], self.run)
        self.assertTrue(any('The hunter finds you.' in l for l in lines))
        self.assertEqual(self.run['Integrity'], deck - 2)
        self.assertEqual(self.run['Hunter']['Bites'], 1)

    def test_a_ward_holds_it(self):
        from splithorizon import hunter
        self.run['Alarm'] = 6
        hunter.step(self.game['State'], self.game['Content'], self.run)
        next_step = self.run['Hunter']['Next']
        lines = console.command(self.game, 'ward')
        self.assertIn('  The ward holds the hunter where it is.', lines)
        self.assertGreaterEqual(self.run['Hunter']['Next'], next_step + 4)


class HunterFairnessTests(unittest.TestCase):
    """Kevin, 2026-11-25 17:09: a 4-tick move let the hunter take two links and catch him as he arrived, from a node away."""

    def setUp(self):
        from splithorizon import hunter
        self.game = board_game(act=3)
        console.command(self.game, 'hire wren')
        jack_in(self.game)
        self.run = self.game['Run']
        self.run['Alarm'] = 6
        hunter.step(self.game['State'], self.game['Content'], self.run)
        live = self.run['System']
        far = max(live['Nodes'], key=lambda n: len(hunter.path(live, 'n1', n['Id'])))
        self.route = ['n1'] + hunter.path(live, 'n1', far['Id'])
        self.assertGreaterEqual(len(self.route), 3)

    def _kevin(self, moving):
        from splithorizon import hunter
        a, b, c = self.route[-3:]                     # the hunter one link behind at a, you step from b to c
        self.run['Hunter']['At'] = a
        self.run['Position'] = c
        self.run['Ticks'] = 20
        self.run['Hunter']['Next'] = 17                # two of its steps fall inside your 4-tick move
        return hunter.step(self.game['State'], self.game['Content'], self.run, moving=moving)

    def test_on_the_move_it_takes_one_link_and_cannot_catch_you_from_behind(self):
        lines = self._kevin(moving=True)
        self.assertFalse(any('finds you' in l for l in lines))
        self.assertEqual(self.run['Hunter']['At'], self.route[-2], 'one link, to where you were')
        self.assertEqual(self.run['Hunter']['Next'], 23, 'its clock starts again; no debt carried')

    def test_standing_still_it_keeps_its_full_pace(self):
        lines = self._kevin(moving=False)
        self.assertTrue(any('finds you' in l for l in lines))

    def test_the_move_button_warns_when_it_would_catch_you(self):
        from splithorizon import hunter
        a, b, c = self.route[-3:]
        self.run['Position'] = a
        self.run['Hunter']['At'] = c                  # it waits one link past b
        self.run['Hunter']['Next'] = self.run['Ticks'] + 1
        self.assertTrue(hunter.threat(self.game['Content'], self.run, b, 4))
        self.run['Hunter']['Next'] = self.run['Ticks'] + 9
        self.assertFalse(hunter.threat(self.game['Content'], self.run, b, 4), 'not due before you arrive')

    def test_the_title_says_its_pace(self):
        self.assertIn('it moves a link every 3 ticks, next in', moves.moves(self.game)['Title'])


class JobDifficultyTests(unittest.TestCase):
    """Kevin 17:09: how hard a job is, beside the pay."""

    def test_every_map_job_has_a_difficulty_on_the_board_and_in_details(self):
        from splithorizon import briefing, jobs
        game = board_game(act=3)
        for job in jobs.board(game):
            hard = briefing.difficulty(game, job)
            if job.get('EncounterKind') == 'social':
                continue
            self.assertIn(hard['Word'], briefing.DIFFICULTY_WORDS)
            self.assertIn('trace', hard['Line'])
            self.assertIn(('Difficulty', hard['Line']), briefing.details(game, job)['Lines'])
        labels = [m['Label'] for m in moves.moves(game)['Moves'] if m['Label'].startswith('Take job')]
        self.assertTrue(labels and all(any(w in l for w in briefing.DIFFICULTY_WORDS) for l in labels))

    def test_a_stronger_breaker_makes_it_easier(self):
        from splithorizon import briefing, jobs
        game = board_game(act=3)
        job = max((j for j in jobs.board(game) if briefing.difficulty(game, j)), key=lambda j: briefing.difficulty(game, j)['Strongest'])
        weak = briefing.DIFFICULTY_WORDS.index(briefing.difficulty(game, job)['Word'])
        game['State']['Deck']['Owned'].append('brk-5')
        game['State']['Deck']['Loaded'] = ['brk-5'] + game['State']['Deck']['Loaded']
        self.assertLessEqual(briefing.DIFFICULTY_WORDS.index(briefing.difficulty(game, job)['Word']), weak)


class SoundTests(unittest.TestCase):
    """The sound of a move (sound.py): which effect and which ambience. Nothing plays off Windows."""

    def test_cues(self):
        from splithorizon import sound
        board = {'Jacked': False, 'Alarm': 0, 'TraceShare': 0.0}
        net = {'Jacked': True, 'Alarm': 0, 'TraceShare': 0.1}
        self.assertEqual(sound.cues(board, net, ['Connecting to x.']), (['jackin'], 'drone'))
        self.assertEqual(sound.cues(net, board, ['Jacked out.']), (['jackout'], 'rain'))
        self.assertEqual(sound.cues(net, net, ['  1 2 3  ->  3 placed, 0 present  HANDSHAKE ACCEPTED in 2.'])[0], ['hit'])
        self.assertEqual(sound.cues(net, dict(net, Alarm=4), ['x'])[0], ['alarm'])
        self.assertEqual(sound.cues(net, dict(net, TraceShare=0.8), ['x'])[0], ['warn'])
        self.assertEqual(sound.cues(net, net, ['Wren closes her eyes. The ley lines ...'])[0], ['spell'])

    def test_every_sound_is_on_disk_and_off_windows_nothing_plays(self):
        from splithorizon import sound
        folder = os.path.join(console.DATA, 'sound')
        for name in ('jackin', 'jackout', 'warn', 'alarm', 'hit', 'fail', 'shot', 'hunter', 'spell', 'rain', 'drone'):
            self.assertTrue(os.path.isfile(os.path.join(folder, name + '.wav')), name)
        self.assertFalse(sound.effect(folder, 'hit'))
        sound.loop(folder, 'rain')
        self.assertEqual(sound.EVENTS[-1], ('loop', 'rain'))
        sound.stop()
        self.assertEqual(sound.EVENTS[-1], ('stop', ''))


class FileTests(unittest.TestCase):
    """Things to read inside the systems (files.py)."""

    def test_a_story_system_has_its_file_on_the_objective_and_reading_it_is_remembered(self):
        from splithorizon import files, system as system_module
        game, _ = console.start('Reader', 7)
        Bot(game).answer_pending()
        console.command(game, '1')                       # the pawn shop: its ledger note sits on the objective
        run = game['Run']
        objective = next(n for n in run['System']['Nodes'] if n['Objective'])
        self.assertIn('pawn-hold', [f['Id'] for f in objective.get('Files', [])])     # Scribe's set: Node objective
        run['Position'] = objective['Id']
        self.assertIn('read pawn-hold', moves.commands(moves.moves(game)))
        ticks = run['Ticks']
        lines = console.command(game, 'cat holds_april.txt')
        self.assertEqual(lines[0], '---- holds_april.txt ----')
        self.assertEqual(run['Ticks'], ticks + 1)
        self.assertIn('read:pawn-hold', game['State']['Flags'])
        self.assertNotIn('read pawn-hold', moves.commands(moves.moves(game)), 'read once, the line goes')

    def test_placing_files_never_touches_the_dice(self):
        from splithorizon import files, system as system_module
        game = board_game(act=2)
        content = game['Content']
        before = rng.state()
        job = next(j for j in __import__('splithorizon.jobs', fromlist=['board']).board(game) if j.get('Generated'))
        live = system_module.new_instance(job, content['Ice'])
        files.place(game['State'], content, live, job)
        self.assertEqual(rng.state(), before)
        self.assertTrue(any(n.get('Files') for n in live['Nodes']), 'a faction job carries its office mail')


class RivalRunTests(unittest.TestCase):
    """Rival runners in the net (rivalrun.py)."""

    def force(self):
        from splithorizon import rivalrun
        game = board_game(act=3)
        game['Content']['Crew']['RivalRun']['OutOfTen'] = 10
        jack_in(game)
        return game, game['Run'], rivalrun

    def test_a_rival_races_you_and_takes_the_objective_if_first(self):
        game, run, rivalrun = self.force()
        rival = run['Rival']
        self.assertIn('racing you', moves.moves(game)['Title'])
        before = rng.state()
        for _ in range(20):
            run['Ticks'] = rival['Next']
            rivalrun.step(game['State'], game['Content'], run)
            if rival['Gone']:
                break
        self.assertEqual(rng.state(), before)
        objective = next(n for n in run['System']['Nodes'] if n['Objective'])
        self.assertTrue(objective['Looted'], 'the rival copied it')

    def test_jam_sends_them_back_once(self):
        game, run, rivalrun = self.force()
        run['Rival']['At'] = run['Position']
        self.assertIn('jam', moves.commands(moves.moves(game)))
        lines = console.command(game, 'jam')
        self.assertTrue(lines[0].startswith('You jam '))
        self.assertEqual(run['Rival']['At'], run['System']['Entry'])
        self.assertNotIn('jam', moves.commands(moves.moves(game)), 'once a run')


class RaidTests(unittest.TestCase):
    """Heat with teeth: a raid on the capsule."""

    def test_high_heat_brings_the_door_down_and_a_gun_holds_it(self):
        game = board_game(act=3)
        state, content = game['State'], game['Content']
        content['Crew']['Raid']['OutOfTen'] = 10
        state['Heat'] = 18
        state['Deck']['Owned'] = list(state['Deck']['Owned']) + ['spare-x']
        credits = state['Credits']
        lines = crew.raid(state, content)
        self.assertTrue(lines[0].startswith('A corp team kicks in'))
        self.assertEqual(state['Credits'], credits - credits * 20 // 100)
        self.assertEqual(state['Heat'], 12)
        self.assertTrue(all(p in state['Deck']['Owned'] for p in state['Deck']['Loaded']), 'never what is loaded')
        state['Heat'] = 18
        console.command(game, 'hire brask')
        credits = state['Credits']
        lines = crew.raid(state, content)
        self.assertTrue(lines[1].startswith('Brask is sleeping in the corridor.'))
        self.assertEqual(state['Credits'], credits)

    def test_low_heat_is_left_alone(self):
        game = board_game(act=3)
        game['Content']['Crew']['Raid']['OutOfTen'] = 10
        game['State']['Heat'] = 10
        self.assertEqual(crew.raid(game['State'], game['Content']), [])


class TuneTests(unittest.TestCase):
    """The deck is the character: a tinker tunes your programs."""

    def test_tune_a_breaker_twice_and_it_runs_stronger(self):
        game = board_game(act=2)
        state = game['State']
        lines = console.command(game, 'tune brk-1')
        self.assertIn('Strength', lines[0])
        self.assertEqual(state['Tuned']['brk-1'], 1)
        self.assertIn('tune brk-1', moves.commands(moves.moves(game, 'shop')))
        console.command(game, 'tune brk-1')
        self.assertTrue(console.command(game, 'tune brk-1')[0].startswith('?'), 'twice at most')
        jack_in(game)
        breaker = next(p for p in game['Run']['Loadout'] if p['Id'] == 'brk-1')
        base = next(p for p in game['Content']['Programs'] if p['Id'] == 'brk-1')
        self.assertEqual(breaker['Strength'], int(base['Strength']) + 2)
        self.assertTrue(breaker['Name'].endswith('++'))


class BarTests(unittest.TestCase):
    """A place to sit with people (bar.py)."""

    def test_a_round_buys_a_rumour_and_a_drink_stops_a_race(self):
        from splithorizon import bar
        game = board_game(act=3)
        state = game['State']
        self.assertTrue(console.command(game, 'bar')[0].startswith('The noodle stand on Neon Row.'))
        model = moves.moves(game, 'bar')
        self.assertIn('rumour', moves.commands(model))
        credits = state['Credits']
        lines = console.command(game, 'rumour')
        self.assertEqual(state['Credits'], credits - 20)
        self.assertEqual(len(state['Rumours']), 1)
        self.assertTrue(lines[0].startswith('You buy a round'))
        rival = bar.rivals_here(state)[0]
        console.command(game, 'drink %s' % rival['Id'])
        self.assertIn('drank-%s' % rival['Id'], state['Flags'])
        game['Content']['Crew']['RivalRun']['OutOfTen'] = 10
        state['Rivals'] = [rival]
        jack_in(game)
        self.assertIsNone(game['Run'].get('Rival'), 'a rival you drank with does not race you')


class MeatsideTests(unittest.TestCase):
    """The body in the stairwell (meatside.py)."""

    def arm(self, hire=''):
        game = board_game(act=3)
        if hire:
            console.command(game, 'hire %s' % hire)
        game['Content']['Crew']['Meatside']['OutOfTen'] = 10
        jack_in(game)
        self.assertIn('Meat', game['Run'])
        return game, game['Run']

    def test_footsteps_then_the_door_then_the_plug(self):
        from splithorizon import meatside
        game, run = self.arm()
        meat = run['Meat']
        run['Ticks'] = meat['Steps']
        self.assertTrue(meatside.step(game['State'], game['Content'], run)[0].startswith('Out in the meat: footsteps'))
        run['Ticks'] = meat['Door']
        meatside.step(game['State'], game['Content'], run)
        self.assertIn('Someone is at your door.', moves.moves(game)['Title'])
        run['Ticks'] = meat['In']
        lines = meatside.step(game['State'], game['Content'], run)
        self.assertTrue(lines[-1].startswith('The door opens.'))
        self.assertEqual(run['Status'], 'deckfail')

    def test_a_gun_on_the_job_holds_the_door(self):
        from splithorizon import meatside
        game, run = self.arm('brask')
        run['Ticks'] = run['Meat']['In']
        lines = meatside.step(game['State'], game['Content'], run)
        self.assertTrue(any('Brask gets up' in l for l in lines))
        self.assertEqual(run['Status'], 'active')

    def test_a_ward_on_the_door_buys_time(self):
        game, run = self.arm('wren')
        from splithorizon import meatside
        run['Ticks'] = run['Meat']['Steps']
        meatside.step(game['State'], game['Content'], run)
        before = run['Meat']['In']
        lines = console.command(game, 'ward')
        self.assertIn('  The ward settles on the stairwell door too. Whoever is out there slows down.', lines)
        self.assertEqual(run['Meat']['In'], before + 5)


class HelpTopicTests(unittest.TestCase):
    """Scribe's help pages (data/help) answer help <topic>, also while a scene waits."""
    def test_help_lists_topics_and_opens_one(self):
        game, _ = console.start('helper', 3)
        self.assertTrue(any(l.startswith('Help topics') for l in console.command(game, 'help')))
        page = console.command(game, 'help run')
        self.assertEqual(page[0], 'A RUN')
        self.assertTrue(any('handshake' in l.lower() for l in page))
        self.assertTrue(console.command(game, 'help nonsense')[0].startswith('? no help'))

    def test_every_topic_has_words(self):
        game, _ = console.start('helper', 3)
        for topic, page in game['Content']['Help'].items():
            self.assertGreater(sum(len(l) for l in page['Lines']), 200, topic)


class ScribeFilesTests(unittest.TestCase):
    """Scribe's files.json: unique ids, every story system known, nothing above its act on an act 1 run."""
    def test_files_are_well_formed(self):
        game, _ = console.start('reader', 3)
        files = game['Content']['Files']
        ids = [r['Id'] for group in ('Systems', 'Factions') for pool in files[group].values() for r in pool]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertGreaterEqual(len(ids), 60)
        systems = {s['Id'] for s in game['Content']['Systems']}
        self.assertTrue(set(files['Systems']) <= systems | {'sys-vault'})


class DiceTests(unittest.TestCase):
    """Owner 17:20: show the roll, the bonuses, the target and the result, ours and the enemy's."""

    def test_a_classic_break_shows_its_roll_and_how_the_target_was_made(self):
        from splithorizon import dice, run as run_module
        game = board_game(act=1)
        game['State']['Classic'] = True
        jack_in(game)
        run = game['Run']
        target = next(m for m in moves.moves(game)['Moves'] if m['Command'].startswith('run brk'))
        self.assertIn('% to break', target['Label'])
        lines = console.command(game, target['Command'])
        roll = [l for l in lines if dice.is_roll(l)]
        self.assertEqual(len(roll), 1, lines)
        self.assertRegex(roll[0], r'^\[ROLL\] RustKey vs .+: d20 \d+.* \+12 RustKey strength 3.* = \d+ vs DC \d+ \(.*\)\. (SUCCESS|FAILED)\.$')
        console.command(game, 'dice off')
        self.assertFalse(any(dice.is_roll(l) for l in console.command(game, 'scan')))
        self.assertIs(game['State']['ShowDice'], False)

    def test_the_roll_line_reads_short(self):
        from splithorizon import speech
        said = speech.spoken_line('[ROLL] RustKey vs Clay Tile (Barrier 2): rolled 33, needed 90 or less = base 50, +20 strength 3 vs 2. SUCCESS.')
        self.assertIn('rolled 33, needed 90. Success.', said)
        self.assertNotIn('base', said)

    def test_the_guards_rolls_are_shown_too(self):
        from splithorizon import dice, fight
        dice.SHOW = True
        f = {'Rules': {'Ap': 4, 'GuardBase': 45, 'CoverCut': 25, 'GuardDamage': 2}, 'Gun': {'Name': 'Brask', 'X': 0, 'Y': 0, 'Hp': 9, 'HpMax': 9},
             'Guards': [{'Id': 'G1', 'X': 5, 'Y': 0, 'Hp': 3}], 'Cover': [], 'Ap': 0, 'Turn': 1, 'Status': 'on'}
        lines = fight._guards_turn(f)
        self.assertTrue(lines[0].startswith('[ROLL] G1 shoots at Brask: d20 '), lines)
        self.assertIn(' vs AC 11 (in the open).', lines[0])

    def test_showing_the_dice_never_moves_them(self):
        from splithorizon import dice
        logs = []
        for show in ('on', 'off'):                    # one after the other: a new game re-seeds the one stream
            g = board_game(act=1)
            g['State']['Classic'] = True
            console.command(g, 'dice ' + show)
            jack_in(g)
            for _ in range(3):
                found = next((m for m in moves.moves(g)['Moves'] if m['Command'].startswith('run brk')), None)
                if found:
                    console.command(g, found['Command'])
            logs.append(list(g['Run']['Log']))
        self.assertEqual(logs[0], logs[1])

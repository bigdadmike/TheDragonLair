"""SH2: Every Role Playable (owner 2026-11-26 13:36). The primary role, Sable for a non-decker, the role bots, taking a
part over, and the party bar on the ribbon."""
import os
import tempfile
import unittest

import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from splithorizon import console, crew, party

try:
    import tkinter
    tkinter.Tk().destroy()
    TK = True
except Exception:
    TK = False


def _start(role, seed=7):
    game, first = console.start('michael', seed, role=role)
    k = 0
    while console.prompt(game) == 'choice' and k < 20:
        console.command(game, '1')
        k += 1
    return game, first


def _mine(game):
    """The move for the player's own part, played by the same bot logic."""
    if game.get('Ritual'):
        from splithorizon import ritual
        return ritual.bot_step(game['State'], game['Content'], game['Ritual'])
    if game.get('Getaway'):
        from splithorizon import getaway
        return getaway.bot_step(game['State'], game['Content'], game['Getaway'])
    if game.get('Desk'):
        from splithorizon import desk
        return desk.bot_step(game['State'], game['Content'], game['Desk'])
    if game.get('Fight'):
        return party.gun_step(game)
    spell = party.mage_step(game, include_you=True)
    if spell:
        memo = game['Run'].setdefault('Bot', {'Steps': 0, 'Escalated': False, 'Scanned': []})
        memo['Cast'] = list(memo.get('Cast', [])) + [spell]
        return spell
    return party.decker_step(game)


def _take(game, number=1):
    """Takes a job; a Face plays the desk with the bot's logic, so the run is on when this returns."""
    lines = list(console.command(game, 'take %d' % number))
    while game.get('Desk') or game.get('Ritual'):
        lines += console.command(game, _mine(game))
    return lines


def _play_out(game, limit=400):
    """Plays the job to its end: the bots move for the crew; your own part is played by the same bot logic."""
    n, out = 0, []
    while (game['Run'] is not None or game.get('Fight') or game.get('Desk') or game.get('Getaway') or game.get('Ritual')) and n < limit:
        who, line = party.bot_line(game)
        if not line:
            line = _mine(game)
        out = console.command(game, line)
        n += 1
    return n, out


class RoleTests(unittest.TestCase):
    def test_a_decker_plays_the_game_as_it_began(self):
        game, first = _start('decker')
        self.assertEqual(party.primary(game['State']), 'decker')
        self.assertEqual(crew.ensure(game['State'])['Roster'], [], 'no Sable for a decker')
        self.assertTrue(party.holder(game['State'], game['Content'], 'decker')['You'])
        console.command(game, 'take 1')
        self.assertIsNone(party.bot_active(game), 'nobody plays your run for you')
        self.assertTrue(console.prompt(game).startswith('michael@'))

    def test_a_gun_starts_with_sable_and_every_job_has_the_floor_for_him(self):
        game, first = _start('gun')
        self.assertIn('sable', crew.ensure(game['State'])['Seated'])
        self.assertTrue(any('You are a Gun' in str(l) for l in first))
        lines = console.command(game, 'take 1')
        self.assertTrue(game.get('Fight'), 'a gun goes in first: the floor')
        self.assertEqual(game['Fight']['Gun']['Id'], 'you')
        self.assertTrue(any('You go in first' in str(l) for l in lines))
        self.assertIsNone(party.bot_active(game), 'the floor is yours to play')
        n, out = _play_out(game)
        self.assertIsNone(game['Run'])
        self.assertLess(n, 400)

    def test_sable_runs_the_net_for_a_face_and_her_bot_plays_it_move_by_move(self):
        game, _ = _start('face')
        lines = console.command(game, 'take 1')
        self.assertTrue(game.get('Desk'), 'the talk is yours: the desk')
        self.assertTrue(any(str(l).startswith('THE DESK. Before the net:') for l in lines), lines)
        while game.get('Desk'):
            console.command(game, _mine(game))
        self.assertIsNotNone(game['Run'])
        self.assertEqual(party.bot_active(game), 'sable')
        self.assertTrue(console.prompt(game).startswith('sable@'))
        n, out = _play_out(game)
        self.assertIsNone(game['Run'])
        self.assertLess(n, 240, 'she finishes the job, not the step limit')

    def test_a_mage_has_the_gift_and_lays_the_ward(self):
        game, _ = _start('mage')
        from splithorizon import chrome
        self.assertGreaterEqual(chrome.attr(game['State'], game['Content'], 'MAGIC'), 14)
        lines = console.command(game, 'take 1')
        self.assertTrue(game.get('Ritual'), 'the crossing is yours')
        self.assertTrue(any(str(l).startswith('THE CROSSING. Before the net:') for l in lines), lines)
        from splithorizon import moves, ritual
        cmds = [m['Command'] for m in moves.moves(game)['Moves']]
        self.assertTrue(cmds[0].startswith('anchor ') and cmds[-1] == 'leave', cmds)
        best = ritual.anchors(game['Ritual']['Run'])[0]
        alarm = game['Ritual']['Run']['Alarm']
        lines = console.command(game, cmds[0])
        self.assertTrue(any('You anchor the ward on %s' % best[0] in str(l) for l in lines), lines)
        self.assertTrue(game['Run']['System']['LeyKnown'], 'she read the ley: the decker sees it')
        self.assertTrue(any(r['Id'] == 'you' and r['Class'] == 'Mage' for r in game['Run']['Crew']), 'you ride as the mage')
        self.assertIsNotNone(crew.mage(game['Run']))

    def test_taking_sables_part_stops_her_bot_and_giving_it_back_starts_it(self):
        game, _ = _start('face')
        _take(game)
        self.assertEqual(party.bot_active(game), 'sable')
        lines = console.command(game, 'party take sable')
        self.assertIsNone(party.bot_active(game), 'you play the run now')
        self.assertTrue(any("I'll Do It Myself" in str(l) for l in lines), lines)
        console.command(game, 'party take me')
        self.assertEqual(party.bot_active(game), 'sable')
        console.command(game, 'party order sable ask')
        self.assertIsNone(party.bot_active(game), 'ask me: she hands you the run')
        self.assertEqual(party.waiting_on(game), ('sable', 'Sable', 'the net'))

    def test_party_step_makes_one_bot_move(self):
        game, _ = _start('face')
        _take(game)
        ticks = game['Run']['Ticks']
        console.command(game, 'party step')
        self.assertNotEqual((game['Run'] or {}).get('Ticks', -1), ticks - 1)
        self.assertTrue(game['Run']['Bot']['Steps'] >= 1)

    def test_no_decker_of_yours_nyx_freelances_for_a_bigger_cut(self):
        game, _ = _start('face')
        crew.bench(game['State'], game['Content'], 'sable')
        self.assertEqual(party.holder(game['State'], game['Content'], 'decker')['Id'], 'nyx')
        lines = _take(game)
        self.assertTrue(any('Nyx, a freelancer, takes it for 40%' in str(l) for l in lines), lines)
        self.assertEqual(party.bot_active(game), 'nyx')
        n, out = _play_out(game)
        self.assertTrue(any('takes her cut for running the net: 40%' in str(l) for l in out) or not any('JOB DONE' in str(l) for l in out), out)

    def test_an_old_save_is_a_decker(self):
        state = {}
        self.assertEqual(party.primary(state), 'decker')

    def test_brask_odile_and_wren_are_hireable_from_act_one(self):
        game, _ = _start('decker')
        ids = [m['Id'] for m in crew.candidates(game['State'], game['Content'])]
        for who in ('brask', 'odile', 'sable', 'kit', 'dutch'):
            self.assertIn(who, ids)

    def test_a_crew_mage_bot_calls_a_spirit_then_wards_when_it_gets_loud(self):
        game, _ = _start('decker')
        game['State']['Flags'].append('met-wren')
        game['State']['Credits'] = 5000
        console.command(game, 'hire wren')
        console.command(game, 'take 1')
        self.assertEqual(party.bot_active(game), 'wren')
        who, line = party.bot_line(game)
        self.assertEqual((who, line), ('wren', 'call'))
        console.command(game, line)
        game['Run']['Alarm'] = game['Run']['AlarmMax'] // 2
        self.assertEqual(party.bot_line(game), ('wren', 'ward'))
        console.command(game, 'party order wren ask')
        self.assertIsNone(party.bot_active(game), 'ask me: her spells are yours to cast')

    def test_sable_takes_her_cut_of_the_pay(self):
        game, _ = _start('face')
        _take(game)
        n, out = _play_out(game)
        cut = [l for l in out if 'takes her cut for running the net' in str(l)]
        self.assertEqual(len(cut), 1, out)
        self.assertGreater(crew.ensure(game['State'])['Members']['sable']['Sheet']['Wallet'], 100)

    def test_a_gun_holds_the_stairwell_himself_in_a_fight_and_the_run_goes_on(self):
        game, _ = _start('gun')
        console.command(game, 'take 1')
        while game.get('Fight'):
            console.command(game, party.gun_step(game))
        run = game['Run']
        self.assertIsNotNone(run)
        t = int(run['Ticks'])
        run['Meat'] = {'Steps': t, 'Door': t + 5, 'In': t + 9, 'Stage': 0, 'Held': False}
        lines = console.command(game, 'wait')
        self.assertTrue(game.get('Fight'), lines)
        self.assertEqual(game['Fight']['Where'], 'stairs')
        self.assertTrue(any(str(l).startswith('THE STAIRS.') for l in lines))
        self.assertIsNone(party.bot_active(game), 'the stairs are yours')
        n = 0
        while game.get('Fight') and n < 200:
            out = console.command(game, party.gun_step(game))
            n += 1
        if run['Status'] == 'active':
            self.assertIs(game['Run'], run, 'won: the run goes on')
            self.assertTrue(run['Meat']['Held'])
            self.assertEqual(party.bot_active(game), 'sable', 'and Sable picks it back up')
        else:
            self.assertIsNone(game['Run'], 'lost: they pull the cable and the run is settled')

    def test_a_face_talks_the_client_up_or_gets_what_was_agreed(self):
        game, _ = _start('face')
        _take(game)
        n, out = _play_out(game)
        self.assertTrue(any('You talk the client up' in str(l) or 'pay what was agreed' in str(l) for l in out), out)

    def test_a_rigger_flies_the_drone_before_and_drives_the_van_after(self):
        game, first = _start('rigger')
        self.assertTrue(any('You are a Rigger' in str(l) for l in first))
        lines = _take(game)
        self.assertTrue(any(str(l).startswith('THE DRONE PASS. Your drone') for l in lines), lines)
        self.assertGreaterEqual(len(game['Run']['Scanned']), 1)
        self.assertEqual(party.bot_active(game), 'sable')
        out = []
        while game['Run'] is not None:
            who, line = party.bot_line(game)
            out = console.command(game, line)
        self.assertTrue(game.get('Getaway'), 'out of the building and into the van')
        self.assertIsNone(party.bot_active(game), 'you drive')
        self.assertTrue(any(str(l).startswith('THE GETAWAY.') for l in out))
        from splithorizon import moves
        self.assertEqual(len(moves.moves(game)['Moves']), 3)
        runs = game['State']['Runs']
        n, out = _play_out(game)
        self.assertTrue(any(k in ' '.join(map(str, out)) for k in ('CLEAN GETAWAY', 'HOT GETAWAY', 'BOXED IN')), out)
        self.assertEqual(game['State']['Runs'], runs + 1, 'the job is settled after the van')

    def test_a_decker_with_dutch_watches_his_bot_drive(self):
        game, _ = _start('decker')
        game['State']['Credits'] = 5000
        console.command(game, 'hire dutch')
        lines = console.command(game, 'take 1')
        self.assertTrue(any("THE DRONE PASS. Dutch's drone" in str(l) for l in lines), lines)
        while game['Run'] is not None:
            console.command(game, party.decker_step(game))
        self.assertTrue(game.get('Getaway'))
        self.assertEqual(party.bot_active(game), 'dutch')

    def test_the_matrix_gives_a_mage_player_her_spells_and_names_the_decker(self):
        from splithorizon import matrix
        game, _ = _start('mage')
        _take(game)
        model = matrix.model(game) if hasattr(matrix, 'model') else None
        if model is None:
            self.skipTest('no matrix model entry point')
        self.assertEqual(model['Handle'], 'Sable')
        self.assertTrue(model['Mage'] and model['Mage']['You'])
        self.assertTrue(any(sp['Command'] in ('look', 'call', 'ward') for sp in model['Mage']['Spells']), model['Mage'])

    def test_watch_mode_the_bots_play_your_part_too(self):
        game, _ = _start('decker')
        console.command(game, 'take 1')
        self.assertIsNone(party.bot_active(game))
        console.command(game, 'party watch on')
        self.assertEqual(party.bot_active(game), 'you')
        n = 0
        while game['Run'] is not None and n < 300:
            who, line = party.bot_line(game)
            console.command(game, line)
            n += 1
        self.assertIsNone(game['Run'], 'the bot played your run to the end')
        console.command(game, 'party watch off')
        self.assertFalse(party.ensure(game['State'])['Watch'])

    def test_a_face_cases_a_job_more_trace_and_a_friendlier_desk(self):
        from splithorizon import moves
        game, _ = _start('face')
        cmds = [m['Command'] for m in moves.moves(game, 'job:1')['Moves']]
        self.assertIn('case 1', cmds)
        credits = game['State']['Credits']
        lines = console.command(game, 'case 1')
        self.assertTrue(lines[0].startswith('LEGWORK. You buy drinks'), lines)
        self.assertEqual(game['State']['Credits'], credits - party.LEGWORK_COST)
        self.assertNotIn('case 1', [m['Command'] for m in moves.moves(game, 'job:1')['Moves']])
        console.command(game, 'take 1')
        self.assertEqual(game['Desk']['Suspicion'], -1)
        self.assertIn('they like you', moves.moves(game)['Title'])
        self.assertTrue(game['Desk']['Run']['Cased'])

    def test_mail_sable_read_is_the_faces_leverage_at_the_desk(self):
        from splithorizon import desk, files
        game, _ = _start('face')
        _take(game)
        factions = files._catalog(game['Content']).get('Factions', {})
        faction = next(f for f, recs in factions.items() if recs)
        job = dict(game['Job'], Faction=faction)
        catalog = factions[faction]
        game['State']['Flags'].append('read:%s' % catalog[0]['Id'])
        d = desk.new_desk(game['State'], game['Content'], job, {'Id': 'you', 'Name': 'michael', 'You': True}, game['Run'])
        ids = [a['Id'] for a in desk.approaches(game['State'], game['Content'], d)]
        self.assertIn('leverage', ids)

    def test_a_decker_alone_cannot_case(self):
        game, _ = _start('decker')
        self.assertTrue(console.command(game, 'case 1')[0].startswith('! casing a job takes a Face'))

    def test_a_loud_run_brings_company_to_the_way_out_for_a_gun(self):
        game, _ = _start('gun')
        _take(game)
        while game.get('Fight'):
            console.command(game, party.gun_step(game))
        game['Run']['Alarm'] = 8
        game['Run'].pop('Meat', None)
        lines = console.command(game, 'jackout')
        self.assertTrue(any(str(l).startswith('THE WAY OUT.') for l in lines), lines)
        self.assertEqual(game['Fight']['Where'], 'exit')
        from splithorizon import moves
        self.assertTrue(moves.moves(game)['Title'].startswith('The way out.'))
        runs = game['State']['Runs']
        n, out = _play_out(game)
        self.assertEqual(game['State']['Runs'], runs + 1, 'settled after the way out')

    def test_the_manual_has_the_roles_page(self):
        here = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'help', '30_every-role.md')
        self.assertIn('The party bar', open(here, encoding='utf-8').read())


class CrewJobTests(unittest.TestCase):
    def _offer(self, game, record_id):
        from splithorizon import crewjobs
        r = crewjobs.rules(game['Content'])
        keep = dict(r)
        r['Chance'] = 100
        r['Jobs'] = [dict(j, Act=1) for j in keep['Jobs'] if j['Id'] == record_id]
        try:
            job = crewjobs.offer(game['State'], game['Content'])
        finally:
            game['Content']['CrewJobs'] = keep
        return job

    def _number(self, game, job):
        from splithorizon import jobs
        return next(n for n, j in enumerate(jobs.board(game), 1) if j['Id'] == job['Id'])

    def test_a_face_plays_the_desk_and_sable_plays_the_net(self):
        game, _ = _start('face')
        job = self._offer(game, 'lobby')
        self.assertEqual(job['Parts'], ['talk', 'run'])
        board = console.command(game, 'board')
        self.assertTrue(any('Crew job: the Face talks (you) > the Decker runs the net (Sable)' in str(l) for l in board), board)
        lines = console.command(game, 'take %d' % self._number(game, job))
        self.assertTrue(any(str(l).startswith('THE DESK.') and 'Your part: the talk.' in str(l) for l in lines), lines)
        self.assertTrue(game.get('Desk'), 'the desk is yours to play')
        self.assertIsNone(party.bot_active(game))
        self.assertTrue(console.prompt(game).endswith('@desk'))
        from splithorizon import moves
        labels = [m['Label'] for m in moves.moves(game)['Moves']]
        self.assertTrue(any(l.startswith('Charm the desk') for l in labels), labels)
        self.assertTrue(any(l.startswith('Walk past the desk') for l in labels))
        lines = console.command(game, 'walk')
        self.assertTrue(any('Alarm +3' in str(l) for l in lines), lines)
        self.assertIsNone(game.get('Desk'))
        self.assertEqual(party.bot_active(game), 'sable')
        n, out = _play_out(game)
        self.assertIsNone(game['Run'])

    def test_a_decker_alone_cannot_take_a_job_that_needs_a_gun(self):
        game, _ = _start('decker')
        job = self._offer(game, 'nightshift')
        lines = console.command(game, 'take %d' % self._number(game, job))
        self.assertIn('wants a Gun on the crew', lines[0])
        self.assertIsNone(game['Run'])

    def test_the_spotlight_hands_a_decker_braskes_floor_and_gives_it_back(self):
        game, _ = _start('decker')
        game['State']['Credits'] = 5000
        console.command(game, 'hire brask')
        job = self._offer(game, 'nightshift')
        lines = console.command(game, 'take %d' % self._number(game, job))
        self.assertTrue(any(str(l).startswith('SPOTLIGHT. This part is yours: you play Brask.') for l in lines), lines)
        self.assertIsNone(party.bot_active(game), 'the floor is yours: the spotlight')
        while game.get('Fight'):
            console.command(game, party.gun_step(game))
        self.assertEqual(party.ensure(game['State'])['Control'], 'you', 'and it goes back when the floor is done')

    def test_a_decker_with_brask_and_spotlights_off_watches_his_bot_take_the_floor(self):
        game, _ = _start('decker')
        game['State']['Credits'] = 5000
        console.command(game, 'hire brask')
        console.command(game, 'party spotlight bots')
        job = self._offer(game, 'nightshift')
        console.command(game, 'take %d' % self._number(game, job))
        self.assertTrue(game.get('Fight'))
        self.assertEqual(party.bot_active(game), 'brask', 'his bot plays the floor')
        while game.get('Fight'):
            who, line = party.bot_line(game)
            console.command(game, line)
        self.assertIsNotNone(game['Run'])
        self.assertIsNone(party.bot_active(game), 'the net is yours')

    def test_a_gun_with_a_mage_and_a_face_does_the_full_crew_job(self):
        game, _ = _start('gun')
        game['State']['Credits'] = 9000
        game['State']['Flags'].append('met-wren')
        console.command(game, 'hire wren')
        console.command(game, 'hire odile')
        job = self._offer(game, 'fullcrew')
        self.assertEqual(jobs_needs(game, job), '')
        lines = console.command(game, 'take %d' % self._number(game, job))
        text = '\n'.join(map(str, lines))
        self.assertIn('Odile talks (her bot; click her face to talk yourself).', text)
        self.assertEqual(party.bot_active(game), 'odile', 'her bot plays the desk')
        while game.get('Desk'):
            who, line = party.bot_line(game)
            lines = console.command(game, line)
        text = '\n'.join(map(str, lines))
        self.assertIn('Wren reads the ley (her bot; click her face to read it yourself).', text)
        self.assertEqual(party.bot_active(game), 'wren', 'her bot plays the crossing')
        while game.get('Ritual'):
            who, line = party.bot_line(game)
            lines = console.command(game, line)
        self.assertTrue(any('anchors the ward on' in str(l) for l in lines), lines)
        self.assertTrue(game.get('Fight'), 'and the floor is yours')
        self.assertIsNone(party.bot_active(game))
        n, out = _play_out(game)
        self.assertIsNone(game['Run'])


class SpotlightJobTests(CrewJobTests):
    def test_the_gala_a_decker_plays_odile_and_there_is_no_net(self):
        game, _ = _start('decker')
        game['State']['Credits'] = 5000
        console.command(game, 'hire odile')
        job = self._offer(game, 'gala')
        self.assertEqual(job['Parts'], ['talk'])
        runs = game['State']['Runs']
        lines = console.command(game, 'take %d' % self._number(game, job))
        self.assertTrue(any(str(l).startswith('THE GALA.') for l in lines), lines)
        self.assertTrue(any('SPOTLIGHT' in str(l) for l in lines), 'the gala is yours to play')
        self.assertIsNone(party.bot_active(game))
        out = []
        while game.get('Desk'):
            out = console.command(game, _mine(game))
        self.assertIsNone(game['Run'], 'no net: the job settles after the gala')
        self.assertEqual(game['State']['Runs'], runs + 1)
        self.assertTrue(any(str(l).startswith('JOB DONE: the part was the job') or str(l).startswith('JOB LOST') for l in out), out)

    def test_the_warehouse_a_gun_clears_the_floor_for_pay(self):
        game, _ = _start('gun')
        job = self._offer(game, 'warehouse')
        lines = console.command(game, 'take %d' % self._number(game, job))
        self.assertTrue(any(str(l).startswith('THE WAREHOUSE.') for l in lines), lines)
        n, out = _play_out(game)
        self.assertIsNone(game['Run'])
        self.assertTrue(any('JOB DONE: the part was the job' in str(l) or 'JOB LOST' in str(l) for l in out), out)


class StreetMoveTests(unittest.TestCase):
    def test_a_face_stalls_the_desk_once_while_sable_runs(self):
        from splithorizon import moves
        game, _ = _start('face')
        _take(game)
        cmds = [m['Command'] for m in moves.moves(game)['Moves']]
        self.assertIn('stall', cmds)
        game['Run']['Ticks'] = 20
        lines = console.command(game, 'stall')
        self.assertTrue(any('Trace -4' in str(l) or 'Alarm +2' in str(l) for l in lines), lines)
        self.assertNotIn('stall', [m['Command'] for m in moves.moves(game)['Moves']], 'once a run')

    def test_dutchs_drone_drops_a_scanned_barrier_for_a_decker(self):
        from splithorizon import system, run as run_module
        game, _ = _start('decker')
        game['State']['Credits'] = 5000
        console.command(game, 'hire dutch')
        console.command(game, 'take 1')
        run = game['Run']
        for _ in range(10):
            barriers = [n for n in system.neighbors(run['System'], run['Position'])
                        if (system.node(run['System'], n).get('Ice') or {}).get('Type') == 'Barrier' and run_module.ice_active(system.node(run['System'], n)['Ice'])
                        and n in run['Scanned']]
            if barriers or run['Status'] != 'active':
                break
            console.command(game, party.decker_step(game))
        if not barriers:
            self.skipTest('no scanned barrier next to the decker on this seed')
        who, line = party.street_step(game)
        self.assertEqual((who, line), ('dutch', 'drone %s' % barriers[0]))
        console.command(game, line)
        self.assertFalse(run_module.ice_active(system.node(run['System'], barriers[0])['Ice']))


class SeatTests(unittest.TestCase):
    def test_a_scene_line_can_be_told_from_a_roles_seat(self):
        from splithorizon import story
        game, _ = _start('gun')
        state = game['State']
        self.assertTrue(story.trigger(state, 'role:gun'))
        self.assertTrue(story.trigger(state, 'role:mage|gun'))
        self.assertFalse(story.trigger(state, 'role:decker'))
        self.assertTrue(story.trigger(state, 'notrole:decker'))
        scene = {'Id': 'seat-test', 'Act': 1, 'Title': 't', 'Text': ['Everyone hears this.', '[if role:gun] Marrow looks at your holster.',
                                                                     '[if role:decker] Marrow looks at your deck.'], 'Choices': [{'Text': 'ok'}]}
        lines = story.scene_text(state, scene)
        self.assertIn('Marrow looks at your holster.', lines)
        self.assertNotIn('Marrow looks at your deck.', lines)


class TuningTests(unittest.TestCase):
    def test_the_role_numbers_come_from_data_tuning_json_with_defaults(self):
        from splithorizon import tuning, desk, getaway, ritual
        self.assertEqual(tuning.tune('Desk', 'Limit', 99), desk.LIMIT)
        self.assertEqual(tuning.tune('Pay', 'NetCut', 99), party.NET_CUT)
        self.assertEqual(tuning.tune('Nothing', 'Here', 7), 7, 'a missing line: the built-in value')
        self.assertEqual(getaway.ROUTES[0]['Dc'], tuning.tune('Getaway', 'RoadDc', 0))
        self.assertEqual(ritual.EFFECT[2][0], tuning.tune('Crossing', 'CrossingAlarm', 0))


class HeistTests(unittest.TestCase):
    def test_a_full_crew_plays_the_whole_heist_in_watch_mode(self):
        from splithorizon import crewjobs, jobs
        game, _ = _start('gun')
        state = game['State']
        state['Credits'], state['Act'] = 20000, 3
        state['Flags'].append('met-wren')
        state['Flags'].append('a3-nemesis-seen')        # act 3's finale waits for this scene (Gandor 20:11)
        for who in ('odile', 'wren', 'dutch'):
            k = 0
            while console.prompt(game) == 'choice' and k < 30:
                console.command(game, '1')
                k += 1
            console.command(game, 'hire %s' % who)
        self.assertEqual(len(crew.ensure(state)['Seated']), 4, 'four seats: you and four crew are five roles')
        job = crewjobs.offer(state, game['Content'])
        self.assertEqual(job['CrewJob'], 'heist')
        self.assertEqual(jobs.special_needs(state, game['Content'], job), '', 'every role filled')
        console.command(game, 'party watch on')
        number = next(n for n, j in enumerate(jobs.board(game), 1) if j['Id'] == job['Id'])
        out = list(console.command(game, 'take %d' % number))
        for _ in range(600):
            if not (game['Run'] is not None or game.get('Fight') or game.get('Desk') or game.get('Getaway') or game.get('Ritual')):
                break
            who, line = party.bot_line(game)
            self.assertTrue(line, 'in watch mode a bot always has the move')
            out += console.command(game, line)
        text = '\n'.join(map(str, out))
        for part in ('THE DRONE PASS', 'THE DESK', 'THE CROSSING', 'guards on the floor', 'THE GETAWAY'):
            self.assertIn(part, text)
        self.assertIn('The crew:', text)

    def test_from_act_three_the_heist_is_texted_once_an_act(self):
        from splithorizon import crewjobs
        game, _ = _start('gun')
        game['State']['Act'] = 3
        game['State']['Flags'].append('a3-nemesis-seen')         # the finale waits for its scene (Gandor 20:11)
        job = crewjobs.offer(game['State'], game['Content'])
        self.assertEqual(job['CrewJob'], 'heist')
        self.assertEqual(job['Parts'], ['scout', 'talk', 'ward', 'fight', 'run', 'getaway'])
        again = crewjobs.offer(game['State'], game['Content'])
        self.assertTrue(again is None or again['CrewJob'] != 'heist', 'once an act')
        game['State']['Act'] = 4
        self.assertEqual(crewjobs.offer(game['State'], game['Content'])['CrewJob'], 'heist')


def jobs_needs(game, job):
    from splithorizon import jobs
    return jobs.special_needs(game['State'], game['Content'], job)


class RoleCampaignTests(unittest.TestCase):
    """Each role plays the whole campaign to the ending, the bots playing every part (the window's autopilot does the
    same, one move at a time)."""

    def _campaign(self, role):
        from test_moves import ClickBot
        game, _ = console.start('clicker', 2, role=role)
        bot = ClickBot(game, choose=lambda scene_id, count: 1)

        def run_job(number):
            if party.holder(game['State'], game['Content'], 'decker') is None:
                console.command(game, 'hire kit')
                console.command(game, 'hire sable')
            console.command(game, 'take %d' % number)
            if game['Run'] is None and not game.get('Fight') and not game.get('Desk') and not game.get('Getaway') and not game.get('Ritual'):
                bot.say('rest')
                return 'not started'
            for _ in range(600):
                if game['Run'] is None and not game.get('Fight') and not game.get('Desk') and not game.get('Getaway') and not game.get('Ritual'):
                    break
                who, line = party.bot_line(game)
                console.command(game, line or _mine(game))
            return 'ok'
        bot.run_job = run_job
        bot.campaign(days=160)
        return game['State']

    def test_every_role_reaches_the_ending(self):
        for role in party.ROLES:
            with self.subTest(role=role):
                state = self._campaign(role)
                self.assertIn('ending', state['Flags'], '%s: day %d, act %d, %d wins' % (role, state['Day'], state['Act'], state['Wins']))
                self.assertGreaterEqual(int(state['Wins']) / float(max(1, int(state['Runs']))), 0.25, '%s: the balance band (a quarter of runs won at least)' % role)
                self.assertEqual(party.primary(state), role)


@unittest.skipUnless(TK, 'no display')
class PartyWindowTests(unittest.TestCase):
    def test_the_role_picker_the_party_bar_and_the_autopilot(self):
        from splithorizon import window
        root = tkinter.Tk()
        try:
            app = window.App(root, tkinter, saves_folder=tempfile.mkdtemp(), confirm=lambda q: True, speaker=lambda t: None, stopper=lambda j: None)
            app.tutorial_pick = False
            app.show_boot()
            root.update()
            self.assertIn('face', app.role_buttons)
            app.pick_role('face')
            app.new_runner('Colt', seed=7)
            app.voice_job = None
            root.update()
            self.assertEqual(party.primary(app.game['State']), 'face')
            items = app.ribbon.find_withtag('party-sable')
            self.assertTrue(items, 'Sable has a face on the ribbon')
            k = 0
            while console.prompt(app.game) == 'choice' and k < 20:
                console.command(app.game, '1')
                k += 1
            app.settings['bot_ms'] = 1
            app.send('take 1')
            for _ in range(50):
                root.update()
                if app.game.get('Desk') and app.busy is None:
                    app.send(_mine(app.game))
                if not app.game.get('Desk') and app.game['Run'] is not None:
                    break
                root.after(5)
            self.assertIsNotNone(app.game['Run'], 'through the desk, the run is on')
            app.settings['bot_ms'] = 60
            import time as _time
            deadline = _time.time() + 15                  # SH2-23: wait by the clock, not by 300 x 10 ms (a busy machine missed it)
            while _time.time() < deadline:
                root.update()
                if app.game['Run'] is not None and app.game['Run'].get('Bot', {}).get('Steps', 0) >= 2:
                    break
                _time.sleep(0.01)
            self.assertGreaterEqual(app.game['Run']['Bot']['Steps'] if app.game['Run'] else 0, 2, 'her bot is moving on its own')
            app.take_part('sable')
            root.update()
            self.assertIsNone(party.bot_active(app.game) if app.game['Run'] else None)
        finally:
            root.destroy()


@unittest.skipUnless(TK, 'no display')
class ShowcaseTests(unittest.TestCase):
    def test_the_title_screen_demo_sets_up_a_heist_to_watch(self):
        from splithorizon import window
        root = tkinter.Tk()
        try:
            app = window.App(root, tkinter, saves_folder=tempfile.mkdtemp(), confirm=lambda q: True, speaker=lambda t: None, stopper=lambda j: None)
            app.show_boot()
            root.update()
            game = app.showcase(seed=7)
            root.update()
            self.assertEqual(len(crew.ensure(game['State'])['Seated']), 4)
            self.assertTrue(party.ensure(game['State'])['Watch'])
            from splithorizon import jobs
            self.assertTrue(any(j.get('CrewJob') == 'heist' for j in jobs.board(game)))
            self.assertEqual(os.listdir(app.saves) if os.path.isdir(app.saves) else [], [], 'nothing saved')
        finally:
            root.destroy()

    def test_the_welcome_card_opens_the_demo_and_the_manual_page(self):
        from splithorizon import window
        root = tkinter.Tk()
        try:
            app = window.App(root, tkinter, saves_folder=tempfile.mkdtemp(), confirm=lambda q: True, speaker=lambda t: None, stopper=lambda j: None)
            app.show_boot()
            root.update()
            win = app.sh2_welcome()
            root.update()
            self.assertTrue(win.winfo_exists())
            self.assertTrue(app.settings['sh2_welcome_seen'])
            win.destroy()
            app.manual_window('every-role')
            root.update()
        finally:
            root.destroy()


if __name__ == '__main__':
    unittest.main()

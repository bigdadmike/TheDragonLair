"""run.py - the hack. Ported by meaning from the reference's Test-SH.Run.ps1 (75 checks); Tracer and Black ICE,
the runner's health and the six perks had no checks there and have them here.

Map:  n5 (loot 40) - n1 (entry) - n2 (Barrier) - n3 (Attack ICE, objective)
                                   n2 - n4 (Sentry, loot 120)"""
import unittest

from helpers import DATA
from splithorizon import content, rng, run, system

ICE = [{'Id': 'bar-1', 'Name': 'Clay Tile', 'Type': 'Barrier', 'Tier': 1, 'Strength': 2, 'Damage': 0, 'Protocol': 'logic'},
       {'Id': 'sen-1', 'Name': 'Oil Lamp', 'Type': 'Sentry', 'Tier': 1, 'Strength': 2, 'Damage': 0, 'Protocol': 'logic'},
       {'Id': 'atk-1', 'Name': 'Chisel', 'Type': 'Attack', 'Tier': 1, 'Strength': 2, 'Damage': 1, 'Protocol': 'phantom'},
       {'Id': 'trc-1', 'Name': 'Stopwatch', 'Type': 'Tracer', 'Tier': 1, 'Strength': 2, 'Damage': 0, 'Protocol': 'phantom'},
       {'Id': 'blk-1', 'Name': 'Undertow', 'Type': 'Black', 'Tier': 2, 'Strength': 3, 'Damage': 2, 'Protocol': 'logic'},
       {'Id': 'bar-5', 'Name': 'Granite Slab', 'Type': 'Barrier', 'Tier': 3, 'Strength': 5, 'Damage': 0, 'Protocol': 'brute'},
       {'Id': 'bar-7', 'Name': 'Bedrock', 'Type': 'Barrier', 'Tier': 4, 'Strength': 7, 'Damage': 0, 'Protocol': 'brute'}]


def program(pid, category, strength=3, ticks=2, cooldown=0, noise=0, protocol=None):
    record = {'Id': pid, 'Name': pid, 'Category': category, 'Strength': strength, 'Ticks': ticks, 'Cooldown': cooldown, 'Noise': noise}
    if protocol:
        record['Protocol'] = protocol
    return record


def new_run(loadout=(), ice=None, **options):
    ice = ice or {}
    nodes = [{'Id': 'n1', 'Kind': 'Gateway', 'IceId': ice.get('n1', ''), 'Loot': 0, 'Objective': False},
             {'Id': 'n2', 'Kind': 'Junction', 'IceId': ice.get('n2', 'bar-1'), 'Loot': 0, 'Objective': False},
             {'Id': 'n3', 'Kind': 'DataStore', 'IceId': ice.get('n3', 'atk-1'), 'Loot': 0, 'Objective': True},
             {'Id': 'n4', 'Kind': 'DataStore', 'IceId': ice.get('n4', 'sen-1'), 'Loot': 120, 'Objective': False},
             {'Id': 'n5', 'Kind': 'DataStore', 'IceId': ice.get('n5', ''), 'Loot': 40, 'Objective': False}]
    template = {'Id': 'sys-run', 'Name': 'Run Test', 'Tier': 1, 'Entry': 'n1', 'Nodes': nodes,
                'Links': [{'A': 'n1', 'B': 'n2'}, {'A': 'n2', 'B': 'n3'}, {'A': 'n2', 'B': 'n4'}, {'A': 'n1', 'B': 'n5'}]}
    r = run.new_run(system.new_instance(template, ICE), list(loadout), **options)
    r['PuzzleMode'] = 'code'          # these tests are about the code handshake; test_matrix covers the other puzzles
    return r


def node(r, node_id):
    return system.node(r['System'], node_id)


def open_node(r, node_id):
    """Test shortcut: the ICE on a node is broken, as if a Breaker had done it."""
    node(r, node_id)['Ice']['Broken'] = True


class Base(unittest.TestCase):
    def setUp(self):
        rng.init(4242)


class NumbersTests(Base):
    def test_success_chance(self):
        self.assertEqual([run.success_chance(p, i) for p, i in ((2, 2), (4, 2), (9, 1), (1, 9), (3, 2), (1, 2))], [50, 90, 95, 10, 70, 30])

    def test_the_protocol_triangle(self):
        self.assertEqual([run.protocol_edge(a, d) for a, d in (('brute', 'logic'), ('logic', 'phantom'), ('phantom', 'brute'))], [1, 1, 1])
        self.assertEqual([run.protocol_edge(a, d) for a, d in (('logic', 'brute'), ('phantom', 'logic'), ('brute', 'phantom'))], [-1, -1, -1])
        self.assertEqual([run.protocol_edge(a, d) for a, d in (('brute', 'brute'), ('', 'logic'), ('brute', ''), (None, None), ('wibble', 'logic'), ('BRUTE', 'Logic'))], [0, 0, 0, 0, 0, 1])

    def test_the_edge_is_worth_20_points_either_way(self):
        ice = ICE[0]
        self.assertEqual([run.match_chance(program('p', 'Breaker', 2, protocol=p), ice) for p in ('brute', None, 'phantom', 'logic')], [70, 50, 30, 50])
        self.assertEqual(run.match_chance(program('p', 'Breaker', 9, protocol='brute'), ice), 95)
        self.assertEqual(run.match_chance(program('p', 'Breaker', 0, protocol='phantom'), ice), 5)

    def test_action_cost(self):
        r = new_run()
        costs = []
        for alarm in (0, 2, 3, 7, 10):
            r['Alarm'] = alarm
            costs.append(run.action_cost(r, 1))
        self.assertEqual(costs, [1, 1, 2, 3, 4])

    def test_scoring(self):
        self.assertEqual(run.puzzle_score('1234', '1243'), (2, 2))
        self.assertEqual(run.puzzle_score('1123', '1111'), (2, 0))
        self.assertEqual(run.puzzle_score('1234', '4321'), (0, 4))
        self.assertEqual(run.puzzle_score('1122', '2211'), (0, 4))
        self.assertEqual(run.puzzle_score('123', '456'), (0, 0))
        self.assertEqual(run.puzzle_score('123', '123'), (3, 0))
        self.assertEqual(run.puzzle_score('1223', '2112'), (0, 3), 'the code has one 1: the second 1 of the guess counts for nothing')


class StartTests(Base):
    def test_a_new_run(self):
        r = new_run()
        self.assertEqual((r['Status'], r['Position'], r['Ticks'], r['Alarm'], r['TraceMax'], r['Integrity'], r['Health'], r['Loot'], r['Handshake']), ('active', 'n1', 0, 0, 40, 5, 3, 0, False))
        self.assertTrue(node(r, 'n2')['Revealed'] and node(r, 'n5')['Revealed'])
        self.assertFalse(node(r, 'n3')['Revealed'] or node(r, 'n4')['Revealed'])
        self.assertEqual(node(r, 'n1')['Access'], 1)

    def test_options(self):
        self.assertEqual(new_run(trace_max=30, integrity=7)['TraceMax'], 30)
        self.assertEqual(new_run(integrity=7)['IntegrityMax'], 7)
        self.assertEqual((new_run(handshake=True)['TraceMax'], new_run(handshake=True)['Handshake']), (50, True))
        self.assertEqual(new_run(perks=['rush'])['TraceMax'], 30)
        self.assertEqual(new_run(perks=['rush'], trace_max=20)['TraceMax'], 15)
        r = new_run(perks=['cooling', 'buffer'])
        self.assertEqual((r['RerollLeft'], r['BufferLeft']), (1, 1))

    def test_two_runs_share_nothing(self):
        a, b = new_run(), new_run()
        open_node(a, 'n2')
        run.move(a, 'n2')
        self.assertEqual((b['Position'], b['Ticks'], node(b, 'n2')['Ice']['Broken'], b['Log']), ('n1', 0, False, []))


class MoveTests(Base):
    def test_refusals_cost_nothing(self):
        r = new_run()
        self.assertEqual(run.move(r, 'n3')['Reason'], 'not linked: n3')
        self.assertEqual(run.move(r, 'n2')['Reason'], 'blocked by Clay Tile')
        self.assertEqual((r['Ticks'], r['Position']), (0, 'n1'))

    def test_a_move_costs_a_tick_and_shows_what_is_linked(self):
        r = new_run()
        result = run.move(r, 'n5')
        self.assertEqual((result['Ok'], result['Ticks'], result['Text'], r['Position'], r['Ticks']), (True, 1, 'Moved to n5.', 'n5', 1))
        self.assertEqual((node(r, 'n5')['Visited'], node(r, 'n5')['Access']), (True, 1))
        run.move(r, 'n1')
        open_node(r, 'n2')
        self.assertTrue(run.move(r, 'n2')['Ok'])
        self.assertTrue(node(r, 'n3')['Revealed'] and node(r, 'n4')['Revealed'])

    def test_a_sentry_sees_you(self):
        r = new_run()
        open_node(r, 'n2')
        run.move(r, 'n2')
        result = run.move(r, 'n4')
        self.assertEqual((r['Alarm'], result['Text']), (3, 'Moved to n4. Oil Lamp saw you: alarm +3.'))
        r['Alarm'] = 9
        run.move(r, 'n2'); run.move(r, 'n4')
        self.assertEqual(r['Alarm'], 10, 'the alarm stops at its maximum')

    def test_attack_ice_hits_the_deck_and_a_shield_soaks_it(self):
        r = new_run([program('shd', 'Shield', 2, 1)])
        open_node(r, 'n2')
        run.move(r, 'n2')
        result = run.move(r, 'n3')
        self.assertEqual((r['Integrity'], result['Text']), (4, 'Moved to n3. Chisel hit the deck for 1.'))
        run.move(r, 'n2')
        self.assertEqual(run.run_program(r, 'shd')['Text'], 'shd is up: shield 2.')
        run.move(r, 'n3')
        self.assertEqual((r['Integrity'], r['ShieldPoints']), (4, 1))

    def test_integrity_0_ends_the_run(self):
        r = new_run(integrity=1)
        open_node(r, 'n2')
        run.move(r, 'n2')
        run.move(r, 'n3')
        self.assertEqual((r['Status'], r['Integrity'], r['Flatline']), ('deckfail', 0, False))
        self.assertIn('DECK FAILURE', r['Log'][-2])
        for action in (lambda: run.move(r, 'n2'), lambda: run.escalate(r), lambda: run.copy(r), lambda: run.jack_out(r), lambda: run.run_program(r, 'x'), lambda: run.guess(r, '123')):
            self.assertEqual(action()['Reason'], 'run is over')
        self.assertEqual(run.summary(r)['Success'], False)

    def test_a_tracer_jumps_the_trace(self):
        r = new_run(ice={'n5': 'trc-1'})
        result = run.move(r, 'n5')
        self.assertEqual((r['Ticks'], result['Ticks'], result['Text']), (4, 1, 'Moved to n5. Stopwatch is live: the trace jumped 3.'))

    def test_black_ice_hurts_the_runner(self):
        r = new_run(ice={'n5': 'blk-1'})
        result = run.move(r, 'n5')
        self.assertEqual((r['Health'], r['Integrity'], r['Status'], result['Text']), (1, 5, 'active', 'Moved to n5. Undertow went through the deck and into you. Health 1/3.'))
        run.move(r, 'n1')
        run.move(r, 'n5')
        self.assertEqual((r['Health'], r['Status'], r['Flatline'], run.summary(r)['Flatline']), (0, 'deckfail', True, True))

    def test_the_decoy_is_chased_instead(self):
        r = new_run([program('dcy', 'Decoy', 1, 2, 5, 1)], ice={'n5': 'blk-1'})
        first = run.run_program(r, 'dcy')
        self.assertEqual((first['Ok'], r['DecoyCharges'], r['Alarm'], r['Ticks']), (True, 1, 1, 2))
        self.assertEqual(run.run_program(r, 'dcy')['Reason'], 'cooling down: 5 more ticks')
        result = run.move(r, 'n5')
        self.assertEqual((r['Health'], r['DecoyCharges'], result['Text']), (3, 0, 'Moved to n5. Undertow chased the decoy.'))


class ProgramTests(Base):
    def test_refusals_cost_nothing(self):
        r = new_run([program('brk', 'Breaker', 4, 2, 0, 1), program('stl', 'Stealth', 3, 2), program('utl', 'Utility', 1, 0)])
        self.assertEqual(run.run_program(r, 'nope')['Reason'], 'not loaded: nope')
        self.assertEqual(run.run_program(r, 'utl')['Reason'], 'works by itself while loaded')
        self.assertEqual(run.run_program(r, 'brk')['Reason'], 'needs a target node')
        self.assertEqual(run.run_program(r, 'brk', 'n3')['Reason'], 'out of reach: n3')
        self.assertEqual(run.run_program(r, 'brk', 'n5')['Reason'], 'no active ICE there')
        self.assertEqual(run.run_program(r, 'brk', 'n1')['Reason'], 'no active ICE there')
        self.assertEqual(run.run_program(r, 'stl', 'n2')['Reason'], 'stealth only works on a Sentry')
        self.assertEqual((r['Ticks'], r['Alarm'], r['ReadyAt']), (0, 0, {}))
        r['Loadout'].append(program('odd', 'Wibble'))
        self.assertEqual(run.run_program(r, 'odd')['Reason'], 'unknown category: Wibble')

    def test_a_breaker_rolls_adds_noise_and_costs_ticks(self):
        r = new_run([program('brk', 'Breaker', 4, 2, 0, 1)])
        tries = 0
        while not node(r, 'n2')['Ice']['Broken'] and tries < 20:
            result = run.run_program(r, 'brk', 'n2')
            tries += 1
            self.assertEqual(result['Ok'], node(r, 'n2')['Ice']['Broken'])
        self.assertLessEqual(tries, 5)
        self.assertEqual(r['Alarm'], tries)
        self.assertEqual(result['Text'], 'brk broke Clay Tile on n2.')
        self.assertTrue(run.move(r, 'n2')['Ok'])

    def test_the_dice_are_the_stated_chance(self):
        hits = 0
        for _ in range(400):
            r = new_run([program('brk', 'Breaker', 2, 1)])
            hits += 1 if run.run_program(r, 'brk', 'n2')['Ok'] else 0
        self.assertTrue(160 <= hits <= 240, hits)       # equal strength, no protocol: 50 in 100

    def test_a_failed_breaker_against_attack_ice_costs_integrity(self):
        r = new_run([program('weak', 'Breaker', 0, 1, protocol='brute')])
        open_node(r, 'n2')
        run.move(r, 'n2')
        failed = 0
        while r['Status'] == 'active' and failed < 3:
            result = run.run_program(r, 'weak', 'n3')
            if not result['Ok']:
                failed += 1
                self.assertEqual((result['Reason'], result['Text']), ('failed', 'weak failed against Chisel, which hit the deck for 1.'))
        self.assertEqual(r['Integrity'], 5 - failed)

    def test_stealth_bypasses_a_sentry_or_is_noticed(self):
        r = new_run([program('stl', 'Stealth', 9, 2)])
        open_node(r, 'n2')
        run.move(r, 'n2')
        tries = 0
        while not node(r, 'n4')['Ice']['Bypassed'] and tries < 10:
            result = run.run_program(r, 'stl', 'n4')
            tries += 1
        self.assertEqual((result['Text'], r['Alarm']), ('stl slipped past Oil Lamp on n4.', 2 * (tries - 1)))
        before = r['Alarm']
        run.move(r, 'n4')
        self.assertEqual(r['Alarm'], before, 'a bypassed Sentry raises no alarm')
        clumsy = new_run([program('stl', 'Stealth', 0, 2, protocol='phantom')])
        open_node(clumsy, 'n2')
        run.move(clumsy, 'n2')
        noticed = [run.run_program(clumsy, 'stl', 'n4') for _ in range(4)]
        self.assertTrue(any(n['Text'] == 'stl was noticed by Oil Lamp: alarm +2.' and n['Reason'] == 'failed' for n in noticed))

    def test_masking_pushes_the_trace_back_and_never_below_0(self):
        r = new_run([program('msk', 'Masking', 3, 1)])
        run.move(r, 'n5'); run.move(r, 'n1'); run.move(r, 'n5'); run.move(r, 'n1')
        result = run.run_program(r, 'msk')
        self.assertEqual((r['Ticks'], result['Text']), (4 + 1 - 3, 'msk pushed the trace back 3 tick(s).'))
        early = new_run([program('msk', 'Masking', 3, 1)])
        run.move(early, 'n5')
        result = run.run_program(early, 'msk')
        self.assertEqual((early['Ticks'], result['Text']), (0, 'msk pushed the trace back 2 tick(s).'))

    def test_maskings_cooldown_counts_from_the_clock_after_the_push(self):
        # Gandor's ruling 2026-11-23 16:11: Masking 3 / cooldown 5 at tick 10 -> Ticks 7, ready at 12.
        r = new_run([program('msk', 'Masking', 3, 0, 5)])
        r['Ticks'] = 9
        result = run.run_program(r, 'msk')             # base ticks 0 still costs the least an action can: 1
        self.assertEqual((result['Ticks'], r['Ticks'], r['ReadyAt']['msk']), (1, 7, 12))
        r['Ticks'] = 11
        self.assertEqual(run.run_program(r, 'msk')['Reason'], 'cooling down: 1 more ticks')
        r['Ticks'] = 12
        self.assertTrue(run.run_program(r, 'msk')['Ok'])

    def test_scanners(self):
        r = new_run([program('scn', 'Scanner', 2, 2), program('deep', 'Scanner', 4, 2)])
        self.assertEqual(run.run_program(r, 'scn')['Text'], 'scn scanned 2 node(s).')
        self.assertEqual((sorted(r['Scanned']), node(r, 'n3')['Revealed']), (['n2', 'n5'], False))
        self.assertEqual(run.run_program(r, 'deep')['Text'], 'deep scanned 4 node(s).')
        self.assertEqual((sorted(r['Scanned']), node(r, 'n3')['Revealed'], node(r, 'n4')['Revealed']), (['n2', 'n3', 'n4', 'n5'], True, True))


class DataTests(Base):
    def test_copying_needs_user_access_and_escalating_costs_three(self):
        r = new_run()
        run.move(r, 'n5')
        self.assertEqual(run.copy(r)['Reason'], 'needs user access')
        result = run.escalate(r)
        self.assertEqual((result['Ok'], result['Ticks'], result['Text'], node(r, 'n5')['Access']), (True, 3, 'User access on n5.', 2))
        self.assertEqual(run.escalate(r)['Reason'], 'already at user access')
        copied = run.copy(r)
        self.assertEqual((copied['Ok'], copied['Ticks'], copied['Text'], r['Loot'], r['ObjectiveDone']), (True, 2, 'Copied data worth 40 from n5.', 40, False))
        self.assertEqual(run.copy(r)['Reason'], 'already copied')
        run.move(r, 'n1')
        self.assertEqual(run.copy(r)['Reason'], 'nothing to copy here')

    def test_bigger_data_takes_longer_and_a_utility_halves_it(self):
        r = new_run()
        open_node(r, 'n2'); open_node(r, 'n4')
        run.move(r, 'n2'); run.move(r, 'n4'); run.escalate(r)
        self.assertEqual(run.copy(r)['Ticks'], 4)               # 2 + 120 // 50
        with_utility = new_run([program('utl', 'Utility', 1, 0)])
        run.move(with_utility, 'n5'); run.escalate(with_utility)
        self.assertEqual(run.copy(with_utility)['Ticks'], 1)
        odd = new_run([program('utl', 'Utility', 1, 0)])
        node(odd, 'n5')['Loot'] = 60                         # 2 + 60 // 50 = 3 ticks; half of 3 is 2, not 1
        run.move(odd, 'n5'); run.escalate(odd)
        self.assertEqual(run.copy(odd)['Ticks'], 2)

    def test_the_objective_and_the_way_out(self):
        r = new_run()
        open_node(r, 'n2'); open_node(r, 'n3')
        run.move(r, 'n2'); run.move(r, 'n3'); run.escalate(r)
        copied = run.copy(r)
        self.assertEqual((copied['Ticks'], copied['Text'], r['ObjectiveDone']), (4, 'Objective copied from n3.', True))
        out = run.jack_out(r)
        self.assertEqual((out['Ok'], out['Text'], r['Status']), (True, 'Jacked out.', 'jackedout'))
        self.assertEqual(run.summary(r), {'Status': 'jackedout', 'Success': True, 'Ticks': 9, 'Alarm': 0, 'Integrity': 5, 'Loot': 0, 'ObjectiveDone': True, 'Health': 3, 'Flatline': False})
        self.assertEqual(len(r['Log']), 5)
        self.assertTrue(r['Log'][0].startswith('[01] Moved to n2.'))

    def test_out_without_the_objective_is_not_a_success(self):
        r = new_run()
        run.jack_out(r)
        self.assertEqual((run.summary(r)['Status'], run.summary(r)['Success']), ('jackedout', False))

    def test_jacking_out_past_live_attack_ice_takes_one_more_hit(self):
        r = new_run()
        open_node(r, 'n2')
        run.move(r, 'n2'); run.move(r, 'n3')
        out = run.jack_out(r)
        self.assertEqual((r['Integrity'], out['Ok'], out['Text'], r['Status']), (3, True, 'Jacked out. Chisel got one more hit in on the way.', 'jackedout'))
        dying = new_run(integrity=2)
        open_node(dying, 'n2')
        run.move(dying, 'n2'); run.move(dying, 'n3')
        out = run.jack_out(dying)
        self.assertEqual((out['Ok'], out['Reason'], dying['Status']), (False, 'deck failed', 'deckfail'))

    def test_jacking_out_past_live_black_ice_costs_health(self):
        r = new_run(perks=['buffer'], ice={'n5': 'blk-1'})
        run.move(r, 'n5')                                    # the buffer takes the hit on the way in
        out = run.jack_out(r)
        self.assertEqual((r['Health'], out['Ok'], out['Text']), (1, True, 'Jacked out. Undertow got one more hit in on the way.'))
        dying = new_run(ice={'n5': 'blk-1'})
        run.move(dying, 'n5')
        out = run.jack_out(dying)
        self.assertEqual((out['Ok'], out['Reason'], dying['Flatline']), (False, 'deck failed', True))

    def test_the_action_that_fills_the_trace_clock_fails_and_ends_the_run(self):
        r = new_run(trace_max=4)
        run.move(r, 'n5')
        result = run.escalate(r)
        self.assertEqual((result['Ok'], result['Reason'], r['Status'], r['Ticks'], node(r, 'n5')['Access']), (False, 'traced', 'traced', 4, 1))
        self.assertEqual((r['Loot'], run.summary(r)['Success'], run.copy(r)['Reason']), (0, False, 'run is over'))
        self.assertIn('TRACE COMPLETE', r['Log'][-1])


class PerkTests(Base):
    def test_friday_halves_the_alarm_penalty_and_reflex_takes_a_tick_off(self):
        plain, friday, reflex = new_run(), new_run(perks=['friday']), new_run(perks=['reflex'])
        for r in (plain, friday, reflex):
            r['Alarm'] = 6
        self.assertEqual([run.action_cost(r, 1) for r in (plain, friday, reflex)], [3, 2, 2])
        reflex['Alarm'] = 5
        self.assertEqual(run.action_cost(reflex, 1), 2)
        reflex['Alarm'] = 0
        self.assertEqual(run.action_cost(reflex, 1), 1)

    def test_eyes_scan_on_entry(self):
        r = new_run(perks=['eyes'])
        open_node(r, 'n2')
        run.move(r, 'n2')
        self.assertEqual(sorted(r['Scanned']), ['n1', 'n3', 'n4'])

    def test_the_buffer_takes_the_first_black_hit(self):
        r = new_run(perks=['buffer'], ice={'n5': 'blk-1'})
        result = run.move(r, 'n5')
        self.assertEqual((r['Health'], r['BufferLeft'], result['Text']), (3, 0, 'Moved to n5. Undertow reached for you and the neural buffer took it.'))
        run.move(r, 'n1'); run.move(r, 'n5')
        self.assertEqual(r['Health'], 1)

    def test_cooling_gives_one_free_retry(self):
        wins_plain = wins_cool = 0
        for _ in range(300):
            a = new_run([program('brk', 'Breaker', 2, 1)])
            b = new_run([program('brk', 'Breaker', 2, 1)], perks=['cooling'])
            wins_plain += 1 if run.run_program(a, 'brk', 'n2')['Ok'] else 0
            wins_cool += 1 if run.run_program(b, 'brk', 'n2')['Ok'] else 0
            self.assertIn(b['RerollLeft'], (0, 1))
        self.assertGreater(wins_cool, wins_plain + 30)      # 75 in 100 against 50 in 100


class HandshakeTests(Base):
    def breaker(self, protocol='brute', strength=2):
        return program('brk', 'Breaker', strength, 3, 0, 1, protocol)

    def open(self, protocol='brute', strength=2, **options):
        r = new_run([self.breaker(protocol, strength)], handshake=True, **options)
        result = run.run_program(r, 'brk', 'n2')
        return r, result

    def wrong_guess(self, puzzle):
        """A guess that is certainly not the code: every digit one step on."""
        return ''.join(str(int(c) % 6 + 1) for c in puzzle['Code'])

    def test_a_breaker_opens_the_puzzle(self):
        r, result = self.open()
        puzzle = r['Puzzle']
        self.assertTrue(result['Ok'])
        self.assertEqual((result['Ticks'], r['Ticks'], r['Alarm']), (1, 1, 1), 'opening costs one tick, not the program\'s three; the noise is added')
        self.assertEqual((puzzle['Length'], puzzle['GuessesLeft'], puzzle['GuessesMax'], puzzle['Edge'], puzzle['NodeId'], puzzle['Symbols']), (3, 7, 7, 1, 'n2', 6))
        self.assertRegex(puzzle['Code'], r'^[1-6]{3}$')
        shown = [i for i, k in enumerate(puzzle['Known']) if k != '.']
        self.assertEqual(len(shown), 1)
        self.assertEqual(puzzle['Known'][shown[0]], puzzle['Code'][shown[0]])
        self.assertIn('HANDSHAKE  brk against Clay Tile: a code of 3 symbols, each 1-6. 7 guesses, one tick each. Type the digits (like 123) or abort.', result['Text'])
        self.assertIn('Your protocol has the edge', result['Text'])
        self.assertIn('Known so far:', result['Text'])
        self.assertFalse(node(r, 'n2')['Ice']['Broken'])
        self.assertEqual(run.move(r, 'n2')['Reason'], 'blocked by Clay Tile')

    def test_the_match_up_sets_the_guesses(self):
        cases = {('brute', 2): (7, 1), (None, 2): (5, 0), ('phantom', 2): (3, -1), ('logic', 2): (5, 0), (None, 5): (8, 0), (None, 9): (8, 0), ('phantom', 0): (2, -1)}
        for (protocol, strength), (guesses, edge) in cases.items():
            r, result = self.open(protocol, strength)
            self.assertEqual((r['Puzzle']['GuessesLeft'], r['Puzzle']['Edge']), (guesses, edge), (protocol, strength))
        r, result = self.open('phantom', 2)
        self.assertEqual(r['Puzzle']['Known'], '...')
        self.assertIn('Wrong protocol for this ICE: fewer guesses.', result['Text'])
        r, _ = self.open(None, 5)
        self.assertEqual(r['Puzzle']['Known'].count('.'), 2, 'three points of strength to spare shows a symbol too')

    def test_stronger_ice_means_a_longer_code(self):
        r = new_run([self.breaker(None, 7)], ice={'n2': 'bar-7'}, handshake=True)
        run.run_program(r, 'brk', 'n2')
        self.assertEqual((r['Puzzle']['Length'], r['Puzzle']['GuessesLeft']), (5, 9))
        self.assertRegex(r['Puzzle']['Code'], r'^[1-6]{5}$')

    def test_middle_strength_ice_is_four_symbols_and_seven_guesses(self):
        r = new_run([self.breaker(None, 5)], ice={'n2': 'bar-5'}, handshake=True)
        run.run_program(r, 'brk', 'n2')
        self.assertEqual((r['Puzzle']['Length'], r['Puzzle']['GuessesLeft']), (4, 7))

    def test_the_same_seed_gives_the_same_code(self):
        rng.init(99)
        first, _ = self.open()
        rng.init(99)
        second, _ = self.open()
        self.assertEqual((first['Puzzle']['Code'], first['Puzzle']['Known']), (second['Puzzle']['Code'], second['Puzzle']['Known']))

    def test_guesses_that_are_refused_cost_nothing(self):
        r, _ = self.open()
        self.assertEqual(run.guess(r, '12')['Reason'], 'a guess is 3 digits')
        self.assertEqual(run.guess(r, '1234')['Reason'], 'a guess is 3 digits')
        self.assertEqual(run.guess(r, '127')['Reason'], 'digits 1-6 only')
        self.assertEqual(run.guess(r, '10a')['Reason'], 'digits 1-6 only')
        self.assertEqual((r['Ticks'], r['Puzzle']['GuessesLeft']), (1, 7))
        self.assertEqual(run.guess(new_run(), '123')['Reason'], 'no handshake open')

    def test_a_wrong_guess_costs_a_tick_and_reports(self):
        r, _ = self.open()
        puzzle = r['Puzzle']
        wrong = self.wrong_guess(puzzle)
        placed, present = run.puzzle_score(puzzle['Code'], wrong)
        result = run.guess(r, wrong)
        self.assertEqual((result['Ok'], result['Ticks'], r['Ticks'], puzzle['GuessesLeft'], placed), (True, 1, 2, 6, 0))
        self.assertIn('  %s  ->  0 placed, %d present   (6 left, known ' % (' '.join(wrong), present), result['Text'])
        self.assertEqual(len(puzzle['History']), 1)

    def test_a_placed_symbol_becomes_known(self):
        r, _ = self.open('logic')
        puzzle = r['Puzzle']
        self.assertEqual(puzzle['Known'], '...')
        half = puzzle['Code'][0] + self.wrong_guess(puzzle)[1:]
        run.guess(r, half)
        self.assertEqual(puzzle['Known'], puzzle['Code'][0] + '..')

    def test_the_right_code_breaks_the_ice(self):
        r, _ = self.open()
        code = r['Puzzle']['Code']
        run.guess(r, self.wrong_guess(r['Puzzle']))
        result = run.guess(r, code)
        self.assertEqual((result['Ok'], r['Puzzle'], node(r, 'n2')['Ice']['Broken']), (True, None, True))
        self.assertIn('3 placed, 0 present  HANDSHAKE ACCEPTED in 2. brk broke Clay Tile on n2.', result['Text'])
        self.assertTrue(run.move(r, 'n2')['Ok'])

    def test_running_out_refuses_the_handshake_and_tells_the_code(self):
        r, _ = self.open('phantom')
        puzzle = r['Puzzle']
        code, wrong = puzzle['Code'], self.wrong_guess(puzzle)
        results = [run.guess(r, wrong) for _ in range(3)]
        self.assertEqual([x['Ok'] for x in results], [True, True, False])
        self.assertEqual((results[-1]['Reason'], r['Puzzle'], node(r, 'n2')['Ice']['Broken'], r['Ticks']), ('failed', None, False, 4))
        self.assertIn('HANDSHAKE REFUSED. The code was %s. brk failed against Clay Tile.' % code, results[-1]['Text'])

    def test_a_refused_handshake_on_attack_ice_hits_the_deck(self):
        r = new_run([self.breaker('logic', 0)], handshake=True)
        open_node(r, 'n2')
        run.move(r, 'n2')
        run.run_program(r, 'brk', 'n3')
        wrong = self.wrong_guess(r['Puzzle'])
        last = None
        while r['Puzzle'] is not None:
            last = run.guess(r, wrong)
        self.assertEqual(r['Integrity'], 4)
        self.assertIn('which hit the deck for 1.', last['Text'])

    def test_abort_is_a_failed_break(self):
        r, _ = self.open()
        result = run.abort_handshake(r)
        self.assertEqual((result['Ok'], result['Reason'], result['Text'], r['Puzzle'], r['Ticks']), (False, 'failed', 'Handshake dropped. brk failed against Clay Tile.', None, 2))
        self.assertEqual(run.abort_handshake(r)['Reason'], 'no handshake open')

    def test_the_box_fan_gives_two_more_guesses_once(self):
        r, _ = self.open('phantom', perks=['cooling'])
        wrong = self.wrong_guess(r['Puzzle'])
        results = [run.guess(r, wrong) for _ in range(3)]
        self.assertEqual((results[-1]['Ok'], r['Puzzle']['GuessesLeft'], r['RerollLeft']), (True, 2, 0))
        self.assertIn('The box fan kicked in. Two more guesses, free.', results[-1]['Text'])
        more = [run.guess(r, wrong) for _ in range(2)]
        self.assertEqual((more[-1]['Reason'], r['Puzzle']), ('failed', None))

    def test_the_trace_can_run_out_in_the_middle(self):
        r = new_run([self.breaker('logic')], trace_max=-7, handshake=True)     # 3 ticks of clock
        run.run_program(r, 'brk', 'n2')
        wrong = self.wrong_guess(r['Puzzle'])
        first = run.guess(r, wrong)
        second = run.guess(r, wrong)
        self.assertEqual((first['Ok'], second['Reason'], r['Status'], r['Puzzle']), (True, 'traced', 'traced', None))

    def test_without_the_handshake_the_dice_are_used(self):
        r = new_run([self.breaker()])
        run.run_program(r, 'brk', 'n2')
        self.assertIsNone(r['Puzzle'])
        self.assertEqual(r['Ticks'], 3)


class GameDataTests(Base):
    def test_every_system_of_the_game_can_be_run_to_its_objective(self):
        game = content.load_content(DATA)
        for template in game['Systems']:
            live = system.new_instance(template, game['Ice'])
            r = run.new_run(live, [], trace_max=999, integrity=99)
            r['Health'] = 99
            for n in live['Nodes']:
                if n['Ice']:
                    n['Ice']['Broken'] = True
            objective = [n['Id'] for n in live['Nodes'] if n['Objective']][0]
            path, seen, queue = {live['Entry']: [live['Entry']]}, {live['Entry']}, [live['Entry']]
            while queue:
                here = queue.pop(0)
                for near in system.neighbors(live, here):
                    if near not in seen:
                        seen.add(near); queue.append(near); path[near] = path[here] + [near]
            for step in path[objective][1:]:
                self.assertTrue(run.move(r, step)['Ok'], (template['Id'], step))
            self.assertTrue(run.escalate(r)['Ok'])
            self.assertTrue(run.copy(r)['Ok'])
            run.jack_out(r)
            self.assertTrue(run.summary(r)['Success'], template['Id'])


if __name__ == '__main__':
    unittest.main()

"""netdepth.py - traps, scanning for them, auto-breaks, combos and pushback (owner 2026-11-26 00:27-00:32)."""
import unittest

from splithorizon import netdepth, rng, run, system
from test_run import new_run, node, program


def deep(loadout=(), **kw):
    r = new_run(list(loadout), **kw)
    r['Depth'], r['Combo'], r['Mods'] = True, None, {}
    return r


class TrapTests(unittest.TestCase):
    def test_a_blind_tripwire_springs_once(self):
        r = deep()
        r['System']['Nodes'][4]['Trap'] = {'Kind': 'tripwire', 'Level': 1, 'Known': False}   # n5, off the entry, no ICE
        result = run.move(r, 'n5')
        self.assertIn('TRIPWIRE', result['Text'])
        self.assertEqual((r['Alarm'], r['Ticks']), (1, 1 + 3))
        run.move(r, 'n1')
        alarm = r['Alarm']
        run.move(r, 'n5')
        self.assertEqual(r['Alarm'], alarm, 'a sprung wire is gone')

    def test_a_mirror_throws_you_back(self):
        r = deep()
        live = r['System']
        live['Nodes'].append({'Id': 'm9', 'Kind': 'DataStore', 'Loot': 300, 'Objective': False, 'Ice': None, 'Access': 0, 'Revealed': True,
                              'Visited': False, 'Looted': False, 'Trap': {'Kind': 'mirror', 'Level': 2, 'Known': False}})
        live['Links'].append({'A': 'n1', 'B': 'm9'})
        result = run.move(r, 'm9')
        self.assertIn('MIRROR', result['Text'])
        self.assertEqual(r['Position'], 'n1')
        self.assertNotIn('m9', system.neighbors(live, 'n1'))

    def test_a_honeypot_springs_when_copied(self):
        r = deep()
        store = node(r, 'n5')
        store['Loot'] = 120
        store['Trap'] = {'Kind': 'honeypot', 'Level': 1, 'Known': False}
        run.move(r, 'n5')
        run.escalate(r)
        alarm = r['Alarm']
        result = run.copy(r)
        self.assertIn('HONEYPOT', result['Text'])
        self.assertEqual(r['Alarm'], alarm + 5)
        self.assertEqual(r['Loot'], 40, 'two thirds of it was garbage')

    def test_a_scanner_can_find_a_trap_and_a_deeper_look_helps(self):
        found = 0
        for seed in range(40):
            rng.init(seed)
            r = deep([program('scn', 'Scanner', strength=5)])
            node(r, 'n2')['Trap'] = {'Kind': 'tripwire', 'Level': 1, 'Known': False}
            run.run_program(r, 'scn')
            lines = r.pop('Rolls', [])
            self.assertTrue(any('Scan n2 for traps' in l for l in lines))
            found += node(r, 'n2')['Trap']['Known']
        self.assertGreater(found, 25)

    def test_a_known_tripwire_is_disarmed_through_the_minefield(self):
        rng.init(3)
        r = deep([program('brk', 'Breaker', strength=4)], handshake=True)
        r['PuzzleMode'] = 'mixed'
        node(r, 'n5')['Trap'] = {'Kind': 'tripwire', 'Level': 1, 'Known': True}
        self.assertEqual(netdepth.disarm_options(r), [('n5', 1)])
        result = netdepth.disarm(r, 'n5')
        self.assertTrue(result['Ok'])
        self.assertEqual(r['Puzzle']['Kind'], 'mines')
        from splithorizon import puzzles
        for step in puzzles.solve_steps(r['Puzzle']):
            puzzles.act(r, step.split())
        self.assertIsNone(r['Puzzle'])
        self.assertTrue(node(r, 'n5')['Trap']['Gone'])
        self.assertEqual(netdepth.disarm_options(r), [])


class SkillTests(unittest.TestCase):
    def test_ice_below_your_level_folds(self):
        r = deep([program('brk', 'Breaker', strength=1)])
        r['Mods'] = {'Auto': 2}
        result = run.run_program(r, 'brk', 'n2')
        self.assertIn('AUTO-BREAK', result['Text'])
        self.assertTrue(node(r, 'n2')['Ice']['Broken'])
        self.assertNotIn('Rolls', r)

    def test_scan_then_break_is_a_lock_on(self):
        rng.init(1)
        r = deep([program('scn', 'Scanner'), program('brk', 'Breaker')])
        run.run_program(r, 'scn')
        r.pop('Rolls', None)
        result = run.run_program(r, 'brk', 'n2')
        self.assertIn('COMBO LOCK-ON', result['Text'])
        self.assertTrue(any('combo LOCK-ON' in l for l in r.get('Rolls', [])))

    def test_no_combo_off_the_console(self):
        rng.init(1)
        r = new_run([program('scn', 'Scanner'), program('brk', 'Breaker')])
        run.run_program(r, 'scn')
        self.assertNotIn('COMBO', run.run_program(r, 'brk', 'n2')['Text'])


class PushbackTests(unittest.TestCase):
    def test_a_tier_three_board_system_pushes_back_when_loud(self):
        r = deep()
        r['System']['Tier'] = 3
        r['Alarm'], r['Ticks'] = 9, 10
        state = {'Rng': {'Seed': 1}}
        lines = netdepth.pushback(state, {}, r)
        self.assertTrue(lines and lines[0].startswith('PUSHBACK'))
        r['Ticks'] = 30
        netdepth.pushback(state, {}, r)
        self.assertEqual(netdepth.pushback(state, {}, r), [], 'once a run at tier 3')

    def test_quiet_or_small_systems_do_not(self):
        r = deep()
        r['Alarm'], r['Ticks'] = 9, 10
        self.assertEqual(netdepth.pushback({'Rng': {'Seed': 1}}, {}, r), [])
        r['System']['Tier'], r['Alarm'] = 3, 2
        self.assertEqual(netdepth.pushback({'Rng': {'Seed': 1}}, {}, r), [])


if __name__ == '__main__':
    unittest.main()


class DifficultyTests(unittest.TestCase):
    def test_the_four_levels_and_the_command(self):
        from splithorizon import difficulty
        state = {}
        self.assertEqual(difficulty.level(state), 'normal')
        lines = difficulty.command(state, {}, [])
        self.assertEqual(len(lines), 5)
        difficulty.command(state, {}, ['master'])
        self.assertEqual((state['Difficulty'], state['Hardest']), ('master', 'master'))
        difficulty.command(state, {}, ['easy'])
        self.assertEqual((state['Difficulty'], state['Hardest']), ('easy', 'master'))
        self.assertEqual(difficulty.pct({'Difficulty': 'hard'}, 1000, 'PayPct'), 1150)

    def test_a_harder_level_raises_the_dc_and_shortens_the_trace(self):
        from splithorizon import console
        made = {}
        for key in ('easy', 'master'):
            game, _ = console.start('diff', 4, difficulty_level=key)
            from bot import Bot
            bot = Bot(game)
            bot.answer_pending()
            console.command(game, 'board')
            bot.say(str(bot.pick_job() or 1))
            if game['Run'] is None:
                bot.say('1 asis')
            made[key] = game['Run']
        self.assertEqual(made['easy']['DcShift'], -2)
        self.assertEqual(made['master']['DcShift'], 4)
        self.assertGreater(made['easy']['TraceMax'], made['master']['TraceMax'])
        self.assertEqual(made['master']['PushFrom'], 1)


class ContractTests(unittest.TestCase):
    def setUp(self):
        from splithorizon import console
        from bot import Bot
        self.game, _ = console.start('merc', 9)
        Bot(self.game).answer_pending()
        from splithorizon import jobs
        self.board = jobs.board(self.game)
        self.n = next(i for i, j in enumerate(self.board, 1) if j.get('Generated'))
        self.job = self.board[self.n - 1]

    def test_standard_terms_pay_the_posted_pay(self):
        from splithorizon import contracts
        state, content = self.game['State'], self.game['Content']
        total, parts = contracts.points(state, content, self.job)
        self.assertGreaterEqual(total, 5)
        self.assertEqual(contracts.rating(state)[0], 'Green')
        if total == 5:
            self.assertEqual(contracts.pay(state, content, self.job, 1000), 1000)

    def test_presets_custom_terms_and_a_push(self):
        from splithorizon import console, contracts
        state, content = self.game['State'], self.game['Content']
        lines = console.command(self.game, 'terms %d clean' % self.n)
        self.assertEqual(lines[0], 'Terms agreed.')
        self.assertEqual(contracts.terms(state, content, self.job)['Bonus'], 3)
        total, _ = contracts.points(state, content, self.job)
        self.assertTrue(console.command(self.game, 'terms %d base 9 bonus 9' % self.n)[0].startswith('!'))
        console.command(self.game, 'terms %d base %d advance 1' % (self.n, total - 1))
        self.assertEqual(contracts.terms(state, content, self.job)['Advance'], 1)
        pushed = console.command(self.game, 'terms %d push' % self.n)
        self.assertTrue(any('Push' in l for l in pushed))
        self.assertTrue(console.command(self.game, 'terms %d push' % self.n)[0].startswith('!'), 'once a day')

    def test_the_advance_is_paid_and_comes_off(self):
        from splithorizon import contracts
        state, content = self.game['State'], self.game['Content']
        total, _ = contracts.points(state, content, self.job)
        contracts.set_terms(state, content, self.job, ['advance'])
        before = int(state['Credits'])
        lines = contracts.taken(state, content, self.job)
        self.assertTrue(lines and lines[0].startswith('ADVANCE'))
        paid = int(state['Credits']) - before
        self.assertEqual(paid, int(self.job['Payout']) * 20 // 100)
        payout, said = contracts.settle(state, content, self.job, 1000, 0, True)
        self.assertEqual(payout, 1000 - paid)


class LootTests(unittest.TestCase):
    def test_a_drop_lands_in_the_stash_and_can_be_used_or_sold(self):
        from splithorizon import console, loot
        game, _ = console.start('looter', 5)
        state, content = game['State'], game['Content']
        found = []
        for day in range(1, 80):
            state['Day'] = day
            found += loot.drop(state, content, {'Id': 'j%d' % day, 'Name': 'x', 'Tier': 3}, salvage=3)
        self.assertTrue(found)
        self.assertTrue(any('LOOT' in l for l in found))
        stash = state['Stash']
        rarities = {i['Rarity'] for i in stash}
        self.assertGreaterEqual(len(rarities), 2)
        credits = int(state['Credits'])
        self.assertTrue(loot.sell(state, content, ['1'])[0].startswith('Sold'))
        self.assertGreater(int(state['Credits']), credits)
        state['Credits'] = 99999
        n = next((i for i, item in enumerate(state['Stash'], 1) if item['Kind'] in ('program', 'chip', 'plugin', 'part')), None)
        if n:
            self.assertFalse(loot.use(state, content, [str(n)])[0].startswith(('!', '?')))


class CraftCostTests(unittest.TestCase):
    def test_a_project_costs_to_start_and_by_the_day(self):
        from splithorizon import console, studio
        from bot import Bot
        game, _ = console.start('maker', 6)
        Bot(game).answer_pending()
        state, content = game['State'], game['Content']
        state['Credits'] = 1000
        lines = studio.start(state, content, ['program', 'scanner'])
        self.assertIn('start-up', lines[0])
        self.assertLess(int(state['Credits']), 1000)
        before = int(state['Credits'])
        phase = studio.phase(content, state['Studio']['Project'])
        studio.develop(state, content, phase['Choices'][0]['Id'])
        self.assertLess(int(state['Credits']), before)
        state['Credits'] = 0
        self.assertTrue(studio.develop(state, content, studio.phase(content, state['Studio']['Project'])['Choices'][0]['Id'])[0].startswith('!'))


class MilestoneTests(unittest.TestCase):
    def test_the_new_systems_earn_their_achievements(self):
        from splithorizon import console, world
        game, _ = console.start('Mile', 3)
        state, content = game['State'], game['Content']
        state['PuzzleKinds'] = ['circuit', 'breach', 'wave', 'mines', 'code', 'disarm']
        state['ModulesDone'] = list(state['ModulesDone']) + ['tut']
        state['Level'] = 20
        lines = world.milestones(state, content)
        for a in ('puzzle-box', 'defuser', 'first-light', 'top-of-the-board'):
            self.assertIn(a, state['Achievements'])
        self.assertEqual(len([l for l in lines if l.startswith('ACHIEVEMENT')]), 4)
        self.assertEqual(world.milestones(state, content), [], 'once each')
        names = {a['Id'] for a in content['Achievements']}
        self.assertTrue({'puzzle-box', 'defuser', 'first-light', 'legendary', 'master-class', 'top-of-the-board'} <= names)

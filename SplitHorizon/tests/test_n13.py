"""NetRunner N13 (2026-12-01): the RunUse hook, the first of the gear hooks in Gandor's G6 order. Four of Dexter's
one-shots are used from inside a run: the coolant can (con-02), the trace flare (con-05), spare fuses (con-06) and
stay-awake (con-07). Their numbers are in data/gear_ruled.json RunUse; RunUse is in HooksBuilt, so they are sold."""
import json
import os
import re
import unittest

from helpers import ROOT
from splithorizon import console, gear, jobs, moves, run as run_module

FOUR = ('con-02', 'con-05', 'con-06', 'con-07')


def start(carry=(), seed=7):
    game, _ = console.start('michael', seed, role='decker')
    k = 0
    while console.prompt(game) == 'choice' and k < 20:
        console.command(game, '1')
        k += 1
    for item_id in carry:
        gear.have(game['State'])[item_id] = gear.count(game['State'], item_id) + 1
    return game


def take_plain(game):
    """Takes the first board job that is not a crew job. Returns what was said."""
    n = next(i for i, j in enumerate(jobs.board(game), 1) if not j.get('Parts'))
    out = console.command(game, 'take %d' % n)
    assert game['Run'] is not None, out
    return [str(l) for l in out]


def jacked(carry=(), seed=7):
    game = start(carry, seed)
    take_plain(game)
    return game, game['Run']


def say(game, line):
    return [str(l) for l in console.command(game, line)]


class TheData(unittest.TestCase):
    def test_the_numbers_are_dexters_words(self):
        with open(os.path.join(ROOT, 'data', 'gear.json'), encoding='utf-8') as handle:
            table = {i['Id']: i for i in json.load(handle)['Items']}
        with open(os.path.join(ROOT, 'data', 'gear_ruled.json'), encoding='utf-8') as handle:
            ruled = json.load(handle)
        self.assertEqual(sorted(ruled['RunUse']), sorted(FOUR))
        self.assertIn('RunUse', ruled['HooksBuilt'])
        words = {i: next(r['Value'] for r in table[i]['Sh2'] if r['Key'] == 'RunUse') for i in FOUR}
        self.assertEqual(words, {'con-02': 'cooldown -1, every program, this run', 'con-05': 'trace +4, once',
                                 'con-06': 'integrity +1, costs 2 ticks', 'con-07': 'ticks -1 this run, +1 next run'})
        num = lambda text, word: int(re.search(word + r' ([+-]?\d+)', text).group(1))
        self.assertEqual(ruled['RunUse']['con-02']['Cooldown'], num(words['con-02'], 'cooldown'))
        self.assertEqual(ruled['RunUse']['con-05']['Trace'], num(words['con-05'], 'trace'))
        self.assertEqual((ruled['RunUse']['con-06']['Integrity'], ruled['RunUse']['con-06']['Ticks']), (num(words['con-06'], 'integrity'), num(words['con-06'], 'costs')))
        self.assertEqual((ruled['RunUse']['con-07']['ActionTicks'], ruled['RunUse']['con-07']['NextRunActionTicks']), (num(words['con-07'], 'ticks'), 1))
        self.assertEqual([i for i in FOUR if ruled['RunUse'][i].get('OncePerRun')], ['con-02', 'con-05', 'con-07'], 'fuses: as many as you carry')

    def test_they_are_sold_and_the_shop_says_where_to_use_them(self):
        game = start()
        c = game['Content']
        for item_id in FOUR:
            self.assertTrue(gear.for_you(c, gear.item(c, item_id)), item_id)
        game['State']['Credits'] = 1000
        out = say(game, 'dealer thumbs buy con-02')
        self.assertEqual(out[0], 'Thumbs: Coolant can, 75 cr.')
        self.assertTrue(out[-1].endswith('Use it inside a run: use con-02'), out)
        self.assertTrue(say(game, 'dealer teru buy con-01')[-1].endswith('Use it between runs: gear use con-01'), 'the patch is still a between-runs thing')
        text = say(game, 'gear')
        self.assertTrue(any('con-02' in l and '(x1, in a run: use con-02)' in l for l in text), text)
        self.assertTrue(any('con-01' in l and '(x1, gear use con-01)' in l for l in text), text)

    def test_a_hook_not_built_sells_nothing_and_uses_nothing(self):
        game, run = jacked(['con-05'])
        gear.book(game['Content'])['HooksBuilt'] = []
        self.assertFalse(gear.ready(game['Content'], gear.item(game['Content'], 'con-05')))
        self.assertIsNone(gear.run_item(game['State'], game['Content'], 'con-05'))
        self.assertEqual(gear.run_moves(game['State'], game['Content'], run), [])
        limit = run['TraceMax']
        self.assertTrue(say(game, 'use con-05')[0].startswith('? you do not have that.'), 'it falls to the crew items, which do not know it')
        self.assertEqual((run['TraceMax'], gear.count(game['State'], 'con-05')), (limit, 1))


class BetweenRuns(unittest.TestCase):
    def test_on_the_board_it_is_kept_and_you_are_told_where(self):
        game = start(['con-06'])
        self.assertEqual(say(game, 'gear use con-06'), ['! the Spare fuses, loose is used inside a run. Jack in, then: use con-06'])
        self.assertEqual(gear.count(game['State'], 'con-06'), 1)


class TheFlare(unittest.TestCase):
    def test_four_on_the_limit_no_clock_one_a_run(self):
        game, run = jacked(['con-05', 'con-05'])
        limit, ticks = run['TraceMax'], run['Ticks']
        out = say(game, 'use con-05')
        self.assertEqual(out[:2], ['You use the Trace flare. It is gone.', 'Trace limit +4: now %d.' % (limit + 4)])
        self.assertEqual((run['TraceMax'], run['Ticks']), (limit + 4, ticks), 'nothing on the clock')
        self.assertEqual(gear.count(game['State'], 'con-05'), 1)
        self.assertEqual(say(game, 'use trace flare')[0], '! one trace flare a run. It is still working.')
        self.assertEqual((run['TraceMax'], gear.count(game['State'], 'con-05')), (limit + 4, 1), 'refused: kept')

    def test_by_name_and_the_last_one_leaves_the_bag(self):
        game, run = jacked(['con-05'])
        say(game, 'use Trace flare')
        self.assertNotIn('con-05', gear.have(game['State']))
        self.assertTrue(say(game, 'use con-05')[0].startswith('? you do not have that.'))


class TheCan(unittest.TestCase):
    def test_every_cooldown_one_shorter_the_running_ones_too_never_below_none(self):
        game, run = jacked(['con-02', 'con-02'])
        brk, scn = run['Loadout'][0], run['Loadout'][1]
        brk['Cooldown'], scn['Cooldown'] = 3, 0
        run['ReadyAt'][brk['Id']] = run['Ticks'] + 3
        self.assertEqual(run_module.cooldown(run, brk), 3)
        out = say(game, 'use con-02')
        self.assertEqual(out[1], 'Every cooldown is 1 tick shorter for this run.')
        self.assertEqual(run['ReadyAt'][brk['Id']], run['Ticks'] + 2, 'the one already counting')
        self.assertEqual((run_module.cooldown(run, brk), run_module.cooldown(run, scn)), (2, 0))
        self.assertEqual(say(game, 'use con-02')[0], '! one coolant can a run. It is still working.')
        self.assertEqual(gear.count(game['State'], 'con-02'), 1)

    def test_a_program_run_after_it_cools_a_tick_sooner(self):
        game, run = jacked(['con-02'])
        scn = next(p for p in run['Loadout'] if p['Category'] == 'Scanner')
        scn['Cooldown'] = 3
        say(game, 'use con-02')
        say(game, 'scan')
        self.assertEqual(run['ReadyAt'][scn['Id']], run['Ticks'] + 2)


class TheFuses(unittest.TestCase):
    def test_one_integrity_for_two_ticks_never_past_full(self):
        game, run = jacked(['con-06', 'con-06', 'con-06'])
        self.assertEqual(say(game, 'use con-06')[0], '! the deck is at full integrity; there is nothing to mend.')
        self.assertEqual(gear.count(game['State'], 'con-06'), 3, 'refused: kept')
        run['Integrity'] = run['IntegrityMax'] - 2
        ticks = run['Ticks']
        out = say(game, 'use con-06')
        self.assertEqual(out[:2], ['You use the Spare fuses, loose. It is gone.', 'Deck integrity +1: %d of %d.' % (run['IntegrityMax'] - 1, run['IntegrityMax'])])
        self.assertEqual((run['Integrity'], run['Ticks']), (run['IntegrityMax'] - 1, ticks + 2))
        say(game, 'use con-06')
        self.assertEqual((run['Integrity'], run['Ticks'], gear.count(game['State'], 'con-06')), (run['IntegrityMax'], ticks + 4, 1), 'no limit a run but the deck')
        self.assertTrue(say(game, 'use con-06')[0].startswith('! the deck is at full integrity'))

    def test_time_passing_moves_the_system_and_no_time_does_not(self):
        from splithorizon import hunter
        game, run = jacked(['con-06', 'con-05', 'con-02', 'con-07'])
        run['Integrity'] -= 1
        steps, real = [], hunter.step
        hunter.step = lambda *a, **k: steps.append(1) or real(*a, **k)
        try:
            for free in ('con-05', 'con-02', 'con-07'):
                say(game, 'use ' + free)
            self.assertEqual(steps, [], 'a flare, a can and a dose cost no tick: the hunter does not get a step for them')
            out = say(game, 'use con-06')
            self.assertEqual(steps, [1], 'two ticks went by: the system had its turn, as after any timed action')
            self.assertEqual(len([l for l in out if l.startswith('Deck integrity +1')]), 1)
        finally:
            hunter.step = real

    def test_the_two_ticks_are_real_ticks(self):
        game, run = jacked(['con-06'])
        run['Integrity'] -= 1
        run['Ticks'] = run['TraceMax'] - 2
        say(game, 'use con-06')
        self.assertIsNone(game['Run'], 'mending with two ticks left on the trace is the end of the run')
        self.assertNotIn('con-06', gear.have(game['State']), 'and the fuses are spent')


class StayAwake(unittest.TestCase):
    def test_a_tick_off_every_action_never_below_one_and_the_next_run_pays(self):
        game, run = jacked(['con-07', 'con-07'])
        state = game['State']
        self.assertEqual((run_module.action_cost(run, 4), run_module.action_cost(run, 1)), (4, 1))
        out = say(game, 'use con-07')
        self.assertEqual(out[:3], ['You use the Stay-awake. It is gone.', 'Your next run pays for it: every action +1 tick.',
                                   'Every action costs 1 tick less for this run (never less than 1).'])
        self.assertEqual((run_module.action_cost(run, 4), run_module.action_cost(run, 1)), (3, 1))
        self.assertEqual(state['GearCrash'], 1)
        self.assertEqual(say(game, 'use con-07')[0], '! one stay-awake a run. It is still working.')
        ticks = run['Ticks']
        say(game, 'scan')
        scn = next(p for p in run['Loadout'] if p['Category'] == 'Scanner')
        self.assertEqual(run['Ticks'], ticks + int(scn['Ticks']) - 1, 'the scan was a tick cheaper')
        say(game, 'jackout')
        self.assertIsNone(game['Run'])
        self.assertEqual(state['GearCrash'], 1, 'the crash waits for the next run you take')
        self.assertTrue(any('the stay-awake crash is waiting: every action +1 tick on your next run' in l for l in say(game, 'gear')))
        out = take_plain(game)
        run = game['Run']
        self.assertIn('The stay-awake wants paying back: every action costs 1 tick more this run.', out)
        self.assertNotIn('GearCrash', state)
        self.assertEqual((run_module.action_cost(run, 4), run_module.action_cost(run, 1)), (5, 2))
        say(game, 'use con-07')
        self.assertEqual(run_module.action_cost(run, 4), 4, 'a second dose on the crash run: even, and owing again')
        self.assertEqual(state['GearCrash'], 1)

    def test_no_dose_no_crash(self):
        game, run = jacked()
        self.assertNotIn('GearTicks', run)
        self.assertFalse(any('stay-awake' in l for l in say(game, 'jackout') + take_plain(game)))


class TheMoves(unittest.TestCase):
    def test_offered_in_a_run_when_they_would_work(self):
        game, run = jacked(['con-02', 'con-05', 'con-06', 'con-07', 'con-01'])
        offered = {m['Command']: m for m in moves.moves(game)['Moves'] if m['Command'].startswith('use con-')}
        self.assertEqual(sorted(offered), ['use con-02', 'use con-05', 'use con-07'], 'the deck is whole: no fuses; the patch is not a run thing')
        self.assertEqual(offered['use con-05']['Label'], 'Use Trace flare (trace +4: ticks added, once, when used in a run)')
        self.assertEqual(offered['use con-05']['Confirm'], 'It is used up.')
        run['Integrity'] -= 1
        fuses = next(m for m in moves.moves(game)['Moves'] if m['Command'] == 'use con-06')
        self.assertEqual(fuses['Label'], 'Use Spare fuses, loose (integrity +1: use mid-run, costs 2 ticks, trace +2)')
        say(game, 'use con-05')
        self.assertNotIn('use con-05', [m['Command'] for m in moves.moves(game)['Moves']], 'used, and one a run')

    def test_not_on_the_board_and_the_dealers_screen_does_not_offer_to_use_them(self):
        game = start(['con-02'])
        self.assertFalse([m for m in moves.moves(game)['Moves'] if m['Command'].startswith('use con-')])
        self.assertFalse([m for m in moves.moves(game, 'dealers')['Moves'] if m['Command'] == 'gear use con-02'])

    def test_the_help_and_the_other_use(self):
        game, run = jacked()
        self.assertTrue(any(l.startswith('use <item>') for l in console.RUN_HELP))
        self.assertTrue(say(game, 'use keycard')[0].startswith('? you do not have that.'), 'what you found on jobs is still the crew module\'s')
        with open(os.path.join(ROOT, 'data', 'help', '31_gear.md'), encoding='utf-8') as handle:
            self.assertIn('use con-02', handle.read())


if __name__ == '__main__':
    unittest.main()

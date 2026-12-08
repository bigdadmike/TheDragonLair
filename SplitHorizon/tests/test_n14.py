"""NetRunner N14 (2026-12-01): the FirstTicks hook, second of the gear hooks in Gandor's G6 order. The Night-shift
cortex (wet-02, installed) makes the first action of every run a tick cheaper; the Noodle-bar special (con-04, taken
between runs) does it for the next run only."""
import unittest

from helpers import ROOT  # noqa: F401  (puts the game on the path)
from splithorizon import console, gear, jobs, moves, run as run_module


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
    n = next(i for i, j in enumerate(jobs.board(game), 1) if not j.get('Parts'))
    out = console.command(game, 'take %d' % n)
    assert game['Run'] is not None, out
    return [str(l) for l in out]


def say(game, line):
    return [str(l) for l in console.command(game, line)]


SAID = 'Your first action in here costs 1 tick less (never less than 1).'


class TheHook(unittest.TestCase):
    def test_both_are_sold_now(self):
        game = start()
        c = game['Content']
        self.assertIn('FirstTicks', gear.book(c)['HooksBuilt'])
        for item_id in ('wet-02', 'con-04'):
            self.assertTrue(gear.for_you(c, gear.item(c, item_id)), item_id)
        gear.book(c)['HooksBuilt'] = ['RunUse']
        for item_id in ('wet-02', 'con-04'):
            self.assertFalse(gear.ready(c, gear.item(c, item_id)), item_id + ': not without its hook')
        gear.have(game['State'])['wet-02'] = 1
        self.assertEqual(gear.first_ticks(game['State'], c), 0, 'and a cortex put in before the hook does nothing')

    def test_no_gear_no_cut(self):
        game = start()
        out = take_plain(game)
        self.assertNotIn(SAID, out)
        self.assertNotIn('FirstCut', game['Run'])
        self.assertEqual(run_module.action_cost(game['Run'], 4), 4)


class TheCortex(unittest.TestCase):
    def test_the_first_action_of_every_run_and_only_the_first(self):
        game = start(['wet-02'])
        state = game['State']
        self.assertEqual(gear.first_ticks(state, game['Content']), -1)
        self.assertTrue(say(game, 'gear')[-1].endswith('first action of a run -1 tick.'), say(game, 'gear'))
        for _ in range(2):                                   # every run, not one
            out = take_plain(game)
            run = game['Run']
            self.assertIn(SAID, out)
            self.assertEqual((run_module.action_cost(run, 4), run_module.action_cost(run, 2), run_module.action_cost(run, 1)), (3, 1, 1))
            scan = next(m for m in moves.moves(game)['Moves'] if m['Command'] == 'scan')
            scn = next(p for p in run['Loadout'] if p['Category'] == 'Scanner')
            self.assertIn('(trace +%d)' % (int(scn['Ticks']) - 1), scan['Label'], 'the list says the price you will pay')
            say(game, 'scan')
            self.assertEqual(run['Ticks'], int(scn['Ticks']) - 1)
            self.assertEqual(run_module.action_cost(run, 4), 4, 'the second action is full price')
            say(game, 'jackout')
        self.assertEqual(gear.count(state, 'wet-02'), 1, 'installed: not used up')

    def test_a_tick_spent_on_anything_is_the_first_action(self):
        game = start(['wet-02'])
        take_plain(game)
        run = game['Run']
        say(game, 'wait')
        self.assertEqual(run['Ticks'], 1)
        self.assertEqual(run_module.action_cost(run, 4), 4, 'you waited: that was your first action')
        run['Ticks'] = 0                                     # a Masking program can push the clock back to nothing
        self.assertEqual(run_module.action_cost(run, 4), 4, 'the clock at 0 again does not make it the first action again')

    def test_time_put_on_the_clock_without_an_action_of_yours_also_ends_it(self):
        game = start(['wet-02'])
        take_plain(game)
        run = game['Run']
        run['Ticks'] = 3                                     # a mage's spell adds its ticks this way (crew.py)
        self.assertEqual(run_module.action_cost(run, 4), 4)


class TheSpecial(unittest.TestCase):
    def test_taken_on_the_board_for_the_next_run_only(self):
        game = start(['con-04', 'con-04'])
        state = game['State']
        self.assertEqual(say(game, 'gear use con-04'), ['You use the Noodle-bar special. It is gone.', 'The first action of your next run costs 1 tick less (never less than 1).'])
        self.assertEqual((gear.count(state, 'con-04'), state['GearNext']), (1, {'FirstTicks': -1}))
        self.assertEqual(say(game, 'gear use con-04'), ['! one of those is in you already. It lasts until your next run.'])
        self.assertEqual(gear.count(state, 'con-04'), 1, 'refused: kept')
        self.assertIn(SAID, take_plain(game))
        self.assertEqual(run_module.action_cost(game['Run'], 4), 3)
        self.assertNotIn('GearNext', state, 'spent')
        say(game, 'jackout')
        self.assertNotIn(SAID, take_plain(game), 'the next run after that has nothing')
        self.assertEqual(run_module.action_cost(game['Run'], 4), 4)

    def test_in_a_run_it_is_not_a_run_thing(self):
        game = start(['con-04'])
        take_plain(game)
        self.assertFalse([m for m in moves.moves(game)['Moves'] if m['Command'] == 'use con-04'])
        self.assertTrue(say(game, 'use con-04')[0].startswith('? you do not have that.'))
        self.assertEqual(gear.count(game['State'], 'con-04'), 1)

    def test_with_the_cortex_two_off_and_with_a_patch_both_kept(self):
        game = start(['wet-02', 'con-04', 'con-01'])
        state = game['State']
        say(game, 'gear use con-04')
        say(game, 'gear use con-01')
        self.assertEqual(state['GearNext'], {'FirstTicks': -1, 'Integrity': 2})
        text = say(game, 'gear')
        self.assertIn('  a patch is on the deck for your next run', text)
        self.assertTrue(text[-1].endswith('first action of a run -2 ticks.'), text)
        out = take_plain(game)
        self.assertIn('Your first action in here costs 2 ticks less (never less than 1).', out)
        run = game['Run']
        self.assertEqual((run_module.action_cost(run, 4), run_module.action_cost(run, 2)), (2, 1))
        self.assertEqual(run['IntegrityMax'], 5 + 2, 'the patch still counts')

    def test_the_patch_first_then_the_special_and_what_gear_says_of_each(self):
        game = start(['con-04', 'con-01'])
        state = game['State']
        say(game, 'gear use con-01')
        say(game, 'gear use con-04')
        self.assertEqual(state['GearNext'], {'Integrity': 2, 'FirstTicks': -1}, 'the special does not push the patch off')
        game = start(['con-04'])
        say(game, 'gear use con-04')
        text = say(game, 'gear')
        self.assertNotIn('  a patch is on the deck for your next run', text, 'a special is not a patch')
        self.assertTrue(text[-1].endswith('first action of a run -1 tick.'), text)

    def test_the_cortex_is_not_a_thing_you_use_up(self):
        game = start(['wet-02'])
        self.assertEqual(say(game, 'gear use wet-02'), ['! the Night-shift cortex is not a thing you use up. It works while you have it.'])
        self.assertEqual((gear.count(game['State'], 'wet-02'), game['State'].get('GearNext')), (1, None))

    def test_the_stay_awake_crash_and_the_cut_on_one_run(self):
        game = start(['wet-02'])
        game['State']['GearCrash'] = 1
        out = take_plain(game)
        self.assertIn(SAID, out)
        self.assertIn('The stay-awake wants paying back: every action costs 1 tick more this run.', out)
        self.assertEqual(run_module.action_cost(game['Run'], 4), 4, 'first action: one off, one on')
        say(game, 'scan')
        self.assertEqual(run_module.action_cost(game['Run'], 4), 5)


if __name__ == '__main__':
    unittest.main()

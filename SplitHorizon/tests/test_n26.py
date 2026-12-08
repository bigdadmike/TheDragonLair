"""NetRunner N26 (2026-12-02): the Cooldown hook. The Fan that starts first try (gad-05): "cooldown -1: one program of
your choice, always" (Dexter's row: run.py, one program of your choice). The choice: gear tune <program>."""
import unittest

from helpers import ROOT  # noqa: F401
from splithorizon import console, gear, jobs, moves, run as run_module


def start(fan=True):
    game, _ = console.start('michael', 7, role='decker')
    k = 0
    while console.prompt(game) == 'choice' and k < 20:
        console.command(game, '1')
        k += 1
    game['State']['Credits'] = 5000
    if fan:
        gear.have(game['State'])['gad-05'] = 1
    return game


def say(game, line):
    return [str(l) for l in console.command(game, line)]


def take(game):
    n = next(i for i, j in enumerate(jobs.board(game), 1) if not j.get('Parts'))
    console.command(game, 'take %d' % n)
    return game['Run']


def loaded(game, i=0):
    return next(p for p in game['Content']['Programs'] if p['Id'] == game['State']['Deck']['Loaded'][i])


class Fan(unittest.TestCase):
    def test_untuned_it_does_nothing_and_says_so(self):
        game = start()
        self.assertIn('  the fan is not tuned to a program yet: gear tune <program>', say(game, 'gear'))
        run = take(game)
        p = loaded(game)
        self.assertEqual(run_module.cooldown(run, dict(p, Cooldown=3)), 3)

    def test_tuned_one_program_one_tick_and_no_other(self):
        game = start()
        a, b = loaded(game, 0), loaded(game, 1)
        self.assertEqual(say(game, 'gear tune %s' % a['Name']), ['The fan is tuned to %s: its cooldown 1 tick shorter on every run (never below 0).' % a['Name']])
        self.assertIn('  the fan is tuned to %s' % a['Name'], say(game, 'gear'))
        run = take(game)
        self.assertEqual(run_module.cooldown(run, dict(a, Cooldown=3)), 2)
        self.assertEqual(run_module.cooldown(run, dict(b, Cooldown=3)), 3)
        self.assertEqual(run_module.cooldown(run, dict(a, Cooldown=0)), 0, 'never below 0')

    def test_with_a_coolant_can_both(self):
        game = start()
        a = loaded(game)
        say(game, 'gear tune %s' % a['Id'])
        gear.have(game['State'])['con-02'] = 1
        run = take(game)
        say(game, 'use con-02')
        self.assertEqual(run_module.cooldown(run, dict(a, Cooldown=4)), 2)

    def test_every_run_and_the_choice_can_change(self):
        game = start()
        a, b = loaded(game, 0), loaded(game, 1)
        say(game, 'gear tune %s' % a['Id'])
        take(game)
        say(game, 'jackout')
        while console.prompt(game) == 'choice':
            say(game, '1')
        say(game, 'gear tune %s' % b['Id'])
        run = take(game)
        self.assertEqual((run_module.cooldown(run, dict(a, Cooldown=3)), run_module.cooldown(run, dict(b, Cooldown=3))), (3, 2))

    def test_refusals(self):
        game = start()
        self.assertEqual(say(game, 'gear tune'), ['? tune it to which of your programs? gear tune <program>'])
        self.assertEqual(say(game, 'gear tune nothing-of-that-name'), ['? tune it to which of your programs? gear tune <program>'])
        unowned = next(p for p in game['Content']['Programs'] if p['Id'] not in game['State']['Deck']['Owned'])
        self.assertEqual(say(game, 'gear tune %s' % unowned['Id'])[0], '? tune it to which of your programs? gear tune <program>')
        self.assertEqual(say(start(fan=False), 'gear tune %s' % loaded(game)['Id']), ['! nothing you have can be tuned to a program.'])

    def test_the_programs_screen_offers_the_tuning(self):
        game = start()
        state = game['State']
        state['Deck']['Owned'] = list(state['Deck']['Owned']) + ['msk-1']
        state['Deck']['Loaded'] = [state['Deck']['Loaded'][0], 'msk-1']    # MudDrag, cooldown 4: a program the fan can cool
        names = {p['Id']: p for p in game['Content']['Programs']}
        offered = [m for m in moves.moves(game, 'programs')['Moves'] if m['Command'].startswith('gear tune ')]
        cooling = [pid for pid in game['State']['Deck']['Loaded'] if int(names[pid].get('Cooldown', 0)) > 0]
        self.assertEqual([m['Command'] for m in offered], ['gear tune %s' % pid for pid in cooling])
        self.assertEqual(cooling, ['msk-1'])
        if cooling:
            p = names[cooling[0]]
            self.assertEqual(offered[0]['Label'], 'Tune the fan to %s (cooldown %d, then %d)' % (p['Name'], int(p['Cooldown']), int(p['Cooldown']) - 1))
            say(game, offered[0]['Command'])
            self.assertNotIn(offered[0]['Command'], [m['Command'] for m in moves.moves(game, 'programs')['Moves']], 'not offered once it is the one')
        self.assertFalse([m for m in moves.moves(start(fan=False), 'programs')['Moves'] if m['Command'].startswith('gear tune ')])

    def test_not_on_the_shelf_until_a_program_has_a_cooldown(self):
        game = start(fan=False)
        state = game['State']
        self.assertFalse([l for l in say(game, 'dealer thumbs') if l.startswith('  gad-05 ')], 'every starter program cools in 0: the fan would do nothing')
        self.assertEqual(say(game, 'dealer thumbs buy gad-05'), ['! Thumbs does not sell that. dealer thumbs shows the shelf.'])
        self.assertFalse([m for m in moves._dealer_rows(game) if m['Command'].endswith(' gad-05')])
        state['Deck']['Owned'] = list(state['Deck']['Owned']) + ['msk-1']
        self.assertTrue([l for l in say(game, 'dealer thumbs') if l.startswith('  gad-05 ')], 'MudDrag cools in 4: now it is on the shelf')
        self.assertFalse(gear.does_nothing_for(start()['State'], game['Content'], gear.item(game['Content'], 'gad-05')), 'one you already have is yours')

    def test_bought_it_asks_for_the_program(self):
        game = start(fan=False)
        game['State']['Deck']['Owned'] = list(game['State']['Deck']['Owned']) + ['msk-1']
        out = say(game, 'dealer thumbs buy gad-05')
        self.assertIn('Pick the program it cools: gear tune <program>.', out)

    def test_without_the_hook_nothing(self):
        game = start()
        say(game, 'gear tune %s' % loaded(game)['Id'])
        gear.book(game['Content'])['HooksBuilt'].remove('Cooldown')
        run = take(game)
        self.assertEqual(run_module.cooldown(run, dict(loaded(game), Cooldown=3)), 3)


if __name__ == '__main__':
    unittest.main()

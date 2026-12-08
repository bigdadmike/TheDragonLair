"""NetRunner N18 (2026-12-01): the RunPerk hook. Gandor 08:12: "A, THE ROW. wet-03 gives reflex, wet-04 gives buffer,
as SH2 has them; the Reads lines say so (alarm 6; the first Black ICE hit) ... NO STACKING: wetware and the implant of
the same perk are the same perk, one body has one reflex; the shelf says '(you have this)' and does not sell the
second."""
import json
import os
import unittest

from helpers import ROOT
from splithorizon import console, gear, jobs, moves, run as run_module


def start(carry=(), implants=(), seed=7, credits=60000):
    game, _ = console.start('michael', seed, role='decker')
    k = 0
    while console.prompt(game) == 'choice' and k < 20:
        console.command(game, '1')
        k += 1
    state = game['State']
    state['Credits'] = credits
    state['Standing']['brightwater'] = 60
    for item_id in carry:
        gear.have(state)[item_id] = 1
    state['Implants'] = list(state['Implants']) + list(implants)
    return game


def take_plain(game):
    n = next(i for i, j in enumerate(jobs.board(game), 1) if not j.get('Parts'))
    out = console.command(game, 'take %d' % n)
    assert game['Run'] is not None, out
    return game['Run']


def say(game, line):
    return [str(l) for l in console.command(game, line)]


class TheData(unittest.TestCase):
    def test_the_rows_name_the_games_own_perks_and_the_lines_say_what_those_do(self):
        with open(os.path.join(ROOT, 'data', 'gear.json'), encoding='utf-8') as handle:
            table = {i['Id']: i for i in json.load(handle)['Items']}
        rows = {i: next(r for r in table[i]['Sh2'] if r['Key'] == 'RunPerk')['Value'] for i in ('wet-03', 'wet-04')}
        self.assertEqual(rows, {'wet-03': 'reflex', 'wet-04': 'buffer'})
        c = start()['Content']
        self.assertIn('RunPerk', gear.book(c)['HooksBuilt'])
        self.assertEqual(gear.item(c, 'wet-03')['Reads'], 'ticks -1: every action while the alarm is 6 or more')   # Gandor 12-02 10:03 item 3
        self.assertEqual(gear.item(c, 'wet-04')['Reads'], 'the first Black ICE hit of a run does nothing')
        self.assertEqual(gear.book(c)['RunPerk'], {'reflex': 'imp-reflex', 'buffer': 'imp-buffer'})
        ids = [i['Id'] for i in c['Implants']]
        self.assertIn('imp-reflex', ids)
        self.assertIn('imp-buffer', ids)

    def test_sold_with_the_hook_and_nothing_without(self):
        game = start(['wet-03'])
        c = game['Content']
        for item_id in ('wet-03', 'wet-04'):
            self.assertTrue(gear.for_you(c, gear.item(c, item_id)))
        self.assertEqual(gear.run_perks(game['State'], c), ['reflex'])
        gear.book(c)['HooksBuilt'] = [h for h in gear.book(c)['HooksBuilt'] if h != 'RunPerk']
        self.assertFalse(gear.ready(c, gear.item(c, 'wet-03')))
        self.assertEqual(gear.run_perks(game['State'], c), [])
        self.assertNotIn('reflex', take_plain(game)['Perks'])


class InTheRun(unittest.TestCase):
    def test_the_lattice_is_the_games_reflex_from_alarm_six(self):
        plain = take_plain(start())
        self.assertNotIn('reflex', plain['Perks'])
        run = take_plain(start(['wet-03']))
        self.assertEqual(run['Perks'].count('reflex'), 1)
        run['Alarm'] = 5
        self.assertEqual(run_module.action_cost(run, 4), 4 + 5 // 3, 'not at 4 or 5: the row, not Dexter\'s line')
        run['Alarm'] = 6
        plain['Alarm'] = 6
        self.assertEqual(run_module.action_cost(run, 4), run_module.action_cost(plain, 4) - 1)
        with_implant = take_plain(start(implants=['imp-reflex']))
        with_implant['Alarm'] = 6
        self.assertEqual(run_module.action_cost(run, 4), run_module.action_cost(with_implant, 4), 'exactly what the implant gives')

    def test_the_second_heart_is_the_games_buffer_one_black_ice_hit(self):
        self.assertEqual(take_plain(start())['BufferLeft'], 0)
        run = take_plain(start(['wet-04']))
        self.assertEqual((run['Perks'].count('buffer'), run['BufferLeft']), (1, 1))
        health = run['Health']
        self.assertEqual(run_module._health_damage(run, 1), 0)
        self.assertEqual((run['Health'], run['BufferLeft']), (health, 0), 'the first hit does nothing')
        run_module._health_damage(run, 1)
        self.assertEqual(run['Health'], health - 1, 'the second lands')

    def test_wetware_and_its_implant_together_are_one_perk(self):
        for carry, implants in ((['wet-03'], ['imp-reflex']), (['wet-04'], ['imp-buffer']), (['wet-03', 'wet-04'], ['imp-reflex', 'imp-buffer'])):
            run = take_plain(start(carry, implants))
            self.assertEqual([run['Perks'].count(p) for p in ('reflex', 'buffer')], [int('wet-03' in carry), int('wet-04' in carry)])
            self.assertEqual(run['BufferLeft'], int('wet-04' in carry), 'one buffer, not two')
        run = take_plain(start(['wet-03'], ['imp-reflex']))
        only = take_plain(start(implants=['imp-reflex']))
        run['Alarm'] = only['Alarm'] = 9
        self.assertEqual(run_module.action_cost(run, 4), run_module.action_cost(only, 4), 'no second tick off')


class NotSoldTwice(unittest.TestCase):
    def test_the_dealer_does_not_sell_the_wetware_to_a_body_with_the_implant(self):
        game = start(implants=['imp-reflex'])
        state = game['State']
        shelf = say(game, 'dealer ledger')
        self.assertTrue(any(l.startswith('  wet-03 ') and l.endswith('(you have this)') for l in shelf), shelf)
        self.assertFalse(any(l.startswith('  wet-04 ') and 'you have this' in l for l in shelf), 'the other perk is still for sale')
        before = int(state['Credits'])
        self.assertEqual(say(game, 'dealer ledger buy wet-03'), ['! you have this already: one body has one reflex.'])
        self.assertEqual((int(state['Credits']), gear.count(state, 'wet-03')), (before, 0))
        commands = [m['Command'] for m in moves._dealer_rows(game)]
        self.assertFalse([c for c in commands if c.endswith(' wet-03')], 'not offered in the window')
        self.assertTrue([c for c in commands if c.endswith(' wet-04')])
        self.assertFalse(say(game, 'dealer ledger buy wet-04')[0].startswith('!'))

    def test_the_ripperdoc_does_not_sell_the_implant_to_a_body_with_the_wetware(self):
        game = start(['wet-04'])
        state = game['State']
        text = say(game, 'implants')
        name = next(i['Name'] for i in game['Content']['Implants'] if i['Id'] == 'imp-buffer')
        self.assertTrue(any(l.strip().startswith(name) and l.endswith('(you have this)') for l in text), text)
        self.assertEqual(len([l for l in text if l.endswith('(you have this)')]), 1)
        before = (int(state['Credits']), list(state['Implants']), int(state['Day']))
        self.assertEqual(say(game, 'buy imp-buffer'), ['! you have this already, from your wetware. It would do nothing more.'])
        self.assertEqual((int(state['Credits']), list(state['Implants']), int(state['Day'])), before, 'no money, no implant, no day on the table')
        offered = [m['Command'] for m in moves.moves(game, 'implants')['Moves']]
        self.assertNotIn('buy imp-buffer', offered)
        self.assertIn('buy imp-reflex', offered)

    def test_what_you_own_is_shown_as_owned_not_as_a_clash_with_itself(self):
        game = start(['wet-03'])
        self.assertFalse(gear.perk_held(game['State'], game['Content'], gear.item(game['Content'], 'wet-03')))
        self.assertEqual(say(game, 'dealer ledger buy wet-03'), ['! you already have the Eel-nerve lattice.'])
        self.assertFalse(gear.perk_held(game['State'], game['Content'], gear.item(game['Content'], 'cyb-01')), 'a thing with no perk row is never held back')


    def test_two_things_that_give_one_perk_are_one_perk_too(self):
        game = start(['wet-03'])
        c = game['Content']
        twin = dict(gear.item(c, 'wet-03'), Id='wet-99', Name='Test nerve', Slot='test')
        gear.book(c)['Items']['wet-99'] = twin
        self.assertTrue(gear.perk_held(game['State'], c, twin), 'no implant in it at all: the lattice already gives reflex')
        gear.have(game['State'])['wet-99'] = 1
        self.assertEqual(gear.run_perks(game['State'], c), ['reflex'])


if __name__ == '__main__':
    unittest.main()

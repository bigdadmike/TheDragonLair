"""NetRunner N23 (2026-12-02): the FlatlineNoHumanity hook. The Black-box cortex shunt (cyb-10): "flatline +1: a flatline
costs no humanity, once a week" (Dexter's row: once a week; where a flatline takes humanity)."""
import unittest

from helpers import ROOT  # noqa: F401
from splithorizon import console, gear, world


def start(shunt=True, day=8):
    game, _ = console.start('michael', 7, role='decker')
    k = 0
    while console.prompt(game) == 'choice' and k < 20:
        console.command(game, '1')
        k += 1
    state = game['State']
    state['Credits'] = 50000
    state['Day'] = day
    if shunt:
        gear.have(state)['cyb-10'] = 1
    return game


def flatline(game):
    state = game['State']
    before = int(state['Humanity'])
    lines = [str(l) for l in world.clinic(state, game['Content'])]
    return before - int(state['Humanity']), lines


SAID = 'The black-box shunt held. This flatline costs you no humanity. (Once a week.)'


class Shunt(unittest.TestCase):
    def test_without_it_a_flatline_costs_four(self):
        lost, lines = flatline(start(shunt=False))
        self.assertEqual(lost, 4)
        self.assertNotIn(SAID, lines)

    def test_the_first_flatline_of_a_week_costs_nothing_the_second_costs_four(self):
        game = start(day=8)
        lost, lines = flatline(game)
        self.assertEqual(lost, 0)
        self.assertIn(SAID, lines)
        self.assertEqual(int(game['State']['Day']), 10, 'still two days in the clinic')
        lost, lines = flatline(game)
        self.assertEqual(lost, 4, 'day 10 is the same week as day 8')
        self.assertNotIn(SAID, lines)

    def test_a_new_week_and_it_holds_again(self):
        game = start(day=12)
        self.assertEqual(flatline(game)[0], 0)
        self.assertEqual(int(game['State']['Day']), 14)
        self.assertEqual(flatline(game)[0], 0, 'day 14 begins a new week')

    def test_only_the_humanity_the_bill_still_comes(self):
        plain, game = start(shunt=False), start()
        for g in (plain, game):
            g['State']['Insurance'] = 'none'
            flatline(g)
        self.assertEqual(plain['State']['Credits'], game['State']['Credits'])
        self.assertEqual(plain['State']['Flatlines'], game['State']['Flatlines'])

    def test_without_the_hook_nothing(self):
        game = start()
        gear.book(game['Content'])['HooksBuilt'].remove('FlatlineNoHumanity')
        self.assertEqual(flatline(game)[0], 4)

    def test_sold_with_the_hook(self):
        game = start(shunt=False)
        self.assertTrue(gear.for_you(game['Content'], gear.item(game['Content'], 'cyb-10')))


if __name__ == '__main__':
    unittest.main()

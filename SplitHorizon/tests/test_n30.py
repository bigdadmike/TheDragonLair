"""NetRunner N30 (2026-12-02): the Mage's crossing ward holds the hunter (Dexter 12-02 10:16: over 40 warded runs the
hold took 0 times, because the crossing comes before any hunter exists and run['WardHold'] was never read). Now the
hunter that comes in later finds the ward first and is held its ticks, once."""
import unittest

from helpers import ROOT  # noqa: F401
from splithorizon import console, hunter, ritual


def start(act=2):
    game, _ = console.start('michael', 7, role='mage')
    k = 0
    while console.prompt(game) == 'choice' and k < 20:
        console.command(game, '1')
        k += 1
    game['State']['Act'] = act
    console.command(game, 'take 1')
    assert game.get('Ritual'), 'a mage reads the crossing first'
    return game


def anchor(game):
    best = ritual.anchors(game['Ritual']['Run'])[0]
    console.command(game, 'anchor %s' % best[0])
    return best[4]


def call_it_in(game):
    run = game['Run']
    run['Alarm'] = max(5, int(run['Alarm']))
    return [str(l) for l in hunter.step(game['State'], game['Content'], run)]


class TheWardHolds(unittest.TestCase):
    def test_the_hunter_that_comes_later_is_held_by_the_ward(self):
        game = start()
        hold = anchor(game)
        run = game['Run']
        self.assertEqual(run['WardHold'], hold, 'nothing hunts yet: the ward waits')
        ticks = int(run['Ticks'])
        lines = call_it_in(game)
        self.assertTrue(any(l.startswith('Something has come in behind you') for l in lines), lines)
        self.assertIn('It finds the ward first. It is held there %d ticks.' % hold, lines)
        self.assertEqual(run['Hunter']['Next'], ticks + 3 + hold)
        self.assertEqual((run['WardHold'], run['WardSpent']), (0, hold))
        self.assertEqual(hunter.next_in(run), 3 + hold)

    def test_it_holds_once(self):
        game = start()
        hold = anchor(game)
        call_it_in(game)
        run = game['Run']
        run['Ticks'] = int(run['Hunter']['Next'])
        lines = [str(l) for l in hunter.step(game['State'], game['Content'], run)]
        self.assertFalse(any('ward' in l for l in lines), lines)
        self.assertEqual(run['WardSpent'], hold)

    def test_no_ward_no_hold(self):
        game = start()
        console.command(game, 'leave')
        if console.prompt(game) == 'confirm' or game.get('Ritual'):
            console.command(game, 'yes')
        run = game['Run']
        self.assertIsNone(game.get('Ritual'))
        self.assertFalse(run.get('Warded'), 'she let it be')
        ticks = int(run['Ticks'])
        lines = call_it_in(game)
        self.assertFalse(any('ward' in l for l in lines), lines)
        self.assertEqual(run['Hunter']['Next'], ticks + 3)

    def test_a_hunter_already_in_is_held_at_once_and_nothing_is_saved(self):
        game = start()
        run = game['Ritual']['Run']
        run['Hunter'] = {'At': run['System']['Entry'], 'Next': 10, 'Bites': 0}
        hold = anchor(game)
        self.assertEqual(run['Hunter']['Next'], 10 + hold)
        self.assertEqual(int(run.get('WardHold', 0)), 0, 'held already: not a second time later')

    def test_in_act_one_nothing_hunts_and_the_ward_waits(self):
        game = start(act=1)
        hold = anchor(game)
        self.assertEqual(call_it_in(game), [])
        self.assertEqual(game['Run']['WardHold'], hold)


if __name__ == '__main__':
    unittest.main()

"""NetRunner N25 (2026-12-02): the GetawayRetry hook. The Drone leash (gad-03): "crew job +1: a rigger's part may be
attempted twice" (Dexter's row: getaway.py, the rigger's part may be tried twice)."""
import unittest

from helpers import ROOT  # noqa: F401
from splithorizon import console, gear, getaway, rng


def start(leash=True):
    game, _ = console.start('michael', 7, role='rigger')
    k = 0
    while console.prompt(game) == 'choice' and k < 20:
        console.command(game, '1')
        k += 1
    if leash:
        gear.have(game['State'])['gad-03'] = 1
    run = {'Alarm': 8, 'Status': 'done', 'Integrity': 4}
    gw = getaway.new_getaway(game['State'], game['Content'], run, {'Id': 'you', 'Name': 'You', 'You': True})
    return game, gw


def drive(game, gw, roll, route='alleys'):
    real = rng.randint
    rng.randint = lambda a, b: roll
    try:
        return [str(l) for l in getaway.command(game['State'], game['Content'], gw, 'drive %s' % route)]
    finally:
        rng.randint = real


class Leash(unittest.TestCase):
    def test_the_first_miss_is_driven_again_and_costs_nothing(self):
        game, gw = start()
        pursuit = gw['Pursuit']
        lines = drive(game, gw, 1)
        self.assertEqual((gw['Leg'], gw['Pursuit'], gw['Retried']), (1, pursuit, 1))
        self.assertEqual(lines[-1], 'The leash reels the drone back in and it finds you a second line. Leg 1 again: the miss does not count.')
        self.assertIn(', second try', getaway.title(gw))
        drive(game, gw, 20)
        self.assertEqual((gw['Leg'], gw['Pursuit']), (2, max(0, pursuit - 1)), 'the second try is the leg')
        self.assertNotIn('second try', getaway.title(gw))

    def test_once_per_getaway(self):
        game, gw = start()
        pursuit = gw['Pursuit']
        drive(game, gw, 1)
        lines = drive(game, gw, 1)
        self.assertNotIn('leash', ' '.join(lines))
        self.assertEqual((gw['Leg'], gw['Pursuit']), (2, pursuit + 1), 'the second miss counts')
        drive(game, gw, 1)
        self.assertEqual(gw['Pursuit'], pursuit + 2)

    def test_a_hit_does_not_use_it_up(self):
        game, gw = start()
        drive(game, gw, 20)
        self.assertNotIn('Retried', gw)
        drive(game, gw, 1)
        self.assertEqual(gw['Retried'], 2, 'the leash waits for the first miss, on any leg')

    def test_whoever_drives(self):
        game, _ = start()
        gw = getaway.new_getaway(game['State'], game['Content'], {'Alarm': 8, 'Status': 'done'}, {'Id': 'dutch', 'Name': 'Dutch', 'You': False})
        drive(game, gw, 1)
        self.assertEqual(gw['Leg'], 1, "a crew Rigger gets the second line too: it is your van's drone")

    def test_without_it_or_the_hook_a_miss_is_a_miss(self):
        for leash, built in ((False, True), (True, False)):
            game, gw = start(leash)
            if not built:
                gear.book(game['Content'])['HooksBuilt'].remove('GetawayRetry')
            pursuit = gw['Pursuit']
            drive(game, gw, 1)
            self.assertEqual((gw['Leg'], gw['Pursuit']), (2, pursuit + 1))

    def test_the_last_leg_retried_then_the_end(self):
        game, gw = start()
        drive(game, gw, 20)
        drive(game, gw, 20)
        drive(game, gw, 1)
        self.assertEqual((gw['Leg'], gw['Status']), (3, 'on'))
        lines = drive(game, gw, 20)
        self.assertEqual(gw['Status'], 'done')
        self.assertTrue(any(l.startswith('CLEAN GETAWAY') for l in lines), lines)


if __name__ == '__main__':
    unittest.main()

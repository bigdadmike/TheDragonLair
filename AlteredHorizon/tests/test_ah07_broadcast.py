"""AH-07, BROADCAST IT (RULINGS-H2 s4 leverage; NetRunner 12-09): a held echo about a power, aired through the Open Channel in a district
the Channel runs: jobs against that power in this city pay +25 % for seven nights; heat with it +2; one watch; spent, still counted."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from altered import echoes, game  # noqa: E402
from test_h2 import fresh  # noqa: E402


def about(power):
    return next(e['Id'] for e in echoes.data() if e['Power'] == power)


class BroadcastIt(unittest.TestCase):
    def setUp(self):
        self.st = fresh(7)
        self.d = game.here(self.st)
        self.d['Power'] = echoes.CHANNEL                     # stand in a district the Open Channel runs
        self.target = next(p for p in echoes.RIVALS if p != echoes.CHANNEL)

    def airs(self):
        return [(l, c) for l, c in game.options(self.st) if c.startswith('air:')]

    def test_the_door_shows_only_in_the_channels_district_with_something_held(self):
        self.assertFalse(self.airs())
        eid = about(self.target)
        echoes.cache(self.st)[eid] = 'grey'
        self.assertFalse(self.airs(), 'a grey rumour is not aired')
        echoes.cache(self.st)[eid] = 'held'
        self.assertEqual(self.airs()[0][1], 'air:' + eid)
        self.assertIn('+25%', self.airs()[0][0])
        self.d['Power'] = self.target
        self.assertFalse(self.airs(), 'only the Open Channel airs it')

    def test_nothing_about_the_channel_itself(self):
        echoes.cache(self.st)[about(echoes.CHANNEL)] = 'held'
        self.assertFalse(self.airs())

    def test_airing_spends_heats_and_raises_that_powers_pay_for_seven_nights(self):
        eid = about(self.target)
        echoes.cache(self.st)[eid] = 'held'
        other = next(x for x in self.st['City']['Districts'] if x is not self.d)
        other['Power'] = self.target
        before = [j['Pay'] for j in game.board(self.st, other)]
        heat = self.st['Heat'].get(self.target, 0)
        out = game.command(self.st, 'air:' + eid)
        self.assertEqual(echoes.cache(self.st)[eid], 'spent')
        self.assertEqual(self.st['Heat'][self.target], heat + echoes.BROADCAST_HEAT)
        self.assertTrue(any('Open Channel' in l for l in out))
        after = [j['Pay'] for j in game.board(self.st, other)]
        self.assertEqual(after, [int(p * 1.25) for p in before])
        self.st['Night'] += echoes.BROADCAST_NIGHTS
        self.assertFalse(echoes.aired(self.st, self.target))


if __name__ == '__main__':
    unittest.main()

"""AH-07, SELL IT (RULINGS-H2 s4 leverage; Gandor desk 12-09): a held echo about a power, sold once to its rival in a district the rival
runs: 100 creds x the district's danger, heat with the rival -3 (Altered Horizon's reading of "standing +3"), one watch; spent, still counted."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from altered import echoes, game  # noqa: E402
from test_h2 import fresh  # noqa: E402


def about(power):
    return next(e['Id'] for e in echoes.data() if e['Power'] == power)


class SellIt(unittest.TestCase):
    def setUp(self):
        self.st = fresh(7)
        self.d = game.here(self.st)
        self.rival = echoes.RIVALS[self.d['Power']]

    def test_rivals_are_pairs_over_all_eight(self):
        from altered import city
        self.assertEqual(sorted(echoes.RIVALS), sorted(city.POWERS))
        for a, b in echoes.RIVALS.items():
            self.assertEqual(echoes.RIVALS[b], a)
            self.assertNotEqual(a, b)

    def test_the_door_shows_only_with_something_to_sell(self):
        self.assertFalse([c for _, c in game.options(self.st) if c.startswith('sell:')])
        eid = about(self.rival)
        echoes.cache(self.st)[eid] = 'grey'
        self.assertFalse([c for _, c in game.options(self.st) if c.startswith('sell:')], 'a grey rumour is not for sale')
        echoes.cache(self.st)[eid] = 'held'
        sells = [(l, c) for l, c in game.options(self.st) if c.startswith('sell:')]
        self.assertEqual(sells[0][1], 'sell:' + eid)
        self.assertIn('%d creds' % (100 * self.d['Danger']), sells[0][0])

    def test_selling_pays_cools_and_spends(self):
        eid = about(self.rival)
        echoes.cache(self.st)[eid] = 'held'
        self.st['Heat'][self.d['Power']] = 5
        creds, night = self.st['Creds'], self.st['Night']
        out = game.command(self.st, 'sell:' + eid)
        self.assertEqual(self.st['Night'], night, 'one watch, early in the night')
        self.assertEqual(self.st['Creds'] - creds, 100 * self.d['Danger'])
        self.assertEqual(self.st['Heat'][self.d['Power']], 2)
        self.assertEqual(echoes.cache(self.st)[eid], 'spent')
        self.assertIn('They pay %d creds' % (100 * self.d['Danger']), ' '.join(out))
        self.assertFalse([c for _, c in game.options(self.st) if c == 'sell:' + eid])
        self.assertTrue([l for l in echoes.lines(self.st) if l.startswith('SOLD')])


if __name__ == '__main__':
    unittest.main()

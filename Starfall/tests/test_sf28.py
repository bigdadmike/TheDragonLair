"""SF-28 (Gandor GM-E3): Buoys, the card game for the Long - the engine against Gandor's 200,000-game numbers, and the
port's offers (crew once a span with a deck of cards aboard; a passenger once a port call)."""
import collections
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import buoys, game, gear, rng  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


def play(swap_well):
    h = buoys.new_hand(1, 'x')
    if swap_well:
        for _ in range(2):
            gap = h['Buoy'] - buoys.total(h['Mine'])
            if abs(gap) <= 2:
                break
            i = min(range(3), key=lambda k: h['Mine'][k][0]) if gap > 0 else max(range(3), key=lambda k: h['Mine'][k][0])
            buoys.swap(h, i)
    buoys.show(h)
    return h


class Engine(unittest.TestCase):
    def test_gandors_numbers(self):
        rng.init(7)
        n = 20000
        good = [buoys.won(play(True)) for _ in range(n)]
        never = [buoys.won(play(False)) for _ in range(n)]
        self.assertLess(abs(sum(good) / float(n)), 0.04)                 # edge zero between two good players
        self.assertAlmostEqual(sum(never) / float(n), -0.55, delta=0.05)   # never swapping costs about half a stake
        pushes = sum(1 for _ in range(4000) if play(True)['Over'] == 'push') / 4000.0
        self.assertAlmostEqual(pushes, 0.226, delta=0.03)

    def test_the_buoy_and_the_odds(self):
        rng.init(1)
        for _ in range(200):
            h = buoys.new_hand(0, 'x')
            self.assertTrue(9 <= h['Buoy'] <= 21)
            for i in range(3):
                self.assertTrue(0 <= buoys.odds_swap(h, i) <= 100)


class AtThePort(unittest.TestCase):
    def test_crew_needs_the_deck_and_plays_once_a_span(self):
        st = game.load(FIX)
        st['Out'] = []
        here = game.sector.here(st)
        st['Pc']['Items'] = []
        self.assertFalse(any(c.startswith('bdeal:crew') for _, c in game._buoy_offers(st, here)))
        st['Pc']['Items'] = [gear.CARDS]
        crew = [c for _, c in game._buoy_offers(st, here) if c.startswith('bdeal:crew')]
        self.assertTrue(crew)
        game._buoy_act(st, 'bdeal', crew[0].split(':'))
        game._buoy_act(st, 'bshow', ['bshow'])
        self.assertEqual(len([c for _, c in game._buoy_offers(st, here) if c.startswith('bdeal:crew')]), len(crew) - 1)

    def test_a_passenger_once_a_call_and_the_marks_move(self):
        st = game.load(FIX)
        st['Out'] = []
        here = game.sector.here(st)
        st['Marks'] = 10000
        game._buoy_act(st, 'bdeal', ['bdeal', 'pass', '500'])
        game._buoy_act(st, 'bshow', ['bshow'])
        self.assertIn(st['Marks'], (9000, 9500, 10000, 10500, 11000))
        self.assertFalse(any(c.startswith('bdeal:pass') for _, c in game._buoy_offers(st, here)))


if __name__ == '__main__':
    unittest.main()

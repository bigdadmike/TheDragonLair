"""1.9.56 (Gandor GM-E6): Scrap Pile at the Last Lamp - the engine on three d6, the stakes paid, once a day."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from ashfall import barter, chargen, game, rng, scrap  # noqa: E402
from tests.test_n12 import table  # noqa: E402


def play(well):
    g = scrap.new_game(1)
    if well:
        for _ in range(2):
            gap = g['Target'] - sum(g['Mine'])
            if abs(gap) <= 2:
                break
            i = min(range(3), key=lambda k: g['Mine'][k]) if gap > 0 else max(range(3), key=lambda k: g['Mine'][k])
            scrap.reroll(g, i)
    scrap.show(g)
    return scrap.won(g)


class ScrapPile(unittest.TestCase):
    def test_two_good_players_come_out_even_and_never_rerolling_costs(self):
        rng.init(3)
        n = 20000
        self.assertLess(abs(sum(play(True) for _ in range(n)) / float(n)), 0.05)
        self.assertLess(sum(play(False) for _ in range(n)) / float(n), -0.2)

    def test_the_odds_and_the_target(self):
        rng.init(4)
        for _ in range(100):
            g = scrap.new_game()
            self.assertTrue(9 <= g['Target'] <= 19)
            self.assertTrue(all(0 <= scrap.odds(g, i) <= 100 for i in range(3)))

    def test_at_the_tavern_the_stake_moves_and_once_a_day(self):
        st, ch = table('tinker', start='hollow:tavern')
        chargen.add_item(ch, 'Scrap', 20)
        before = barter.wealth(st)
        cmd = next(c for l, c in game.options(st) if 'for 5 bv' in l)
        game.command(st, cmd)
        self.assertEqual(game.mode(st), 'scrap')
        game.command(st, 'scrap show')
        self.assertEqual(game.mode(st), 'story')
        self.assertIn(barter.wealth(st) - before, (-10, -5, 0, 5, 10))
        out = game.command(st, next(c for l, c in game.options(st) if 'for 1 bv' in l))
        self.assertIn('Tomorrow', ' '.join(out))
        self.assertEqual(game.mode(st), 'story')


if __name__ == '__main__':
    unittest.main()

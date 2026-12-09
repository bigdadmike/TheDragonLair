"""Shakespeare 12-08 (scribe/tutorial-kettle-the-uncles-lots.md): at Kettle the uncle's lots can be sold, halved or kept,
and the farm then counts the lots that are free."""
import unittest

from starfall import game, sector, trade


def at_buyer(seed):
    st = game.new_game(seed)
    game.launch(st, 'Marigold')
    g = st['UncleGood']
    for s in st['Sector']['Systems']:
        if trade.buys(s, g):
            st['At'] = s['Id']
            return st
    return None


def pick(st, words):
    sc = game.scene(st)
    live = [c for c in sc['Choices'] if game.shows(st, c)]
    i = [n for n, c in enumerate(live) if words in c['Text']][0]
    game._scene_act(st, 'pick:%d' % i)


class UncleLots(unittest.TestCase):
    def setUp(self):
        self.st = at_buyer(7)
        self.assertIsNotNone(self.st)
        self.g = self.st['UncleGood']
        self.n = self.st['Ship']['Cargo'][self.g]
        game.scene_start(self.st, 'tut:uncle-lots')
        self.assertEqual(self.st['Scene']['Id'], 'uncle-lots')

    def test_three_choices(self):
        self.assertEqual(len(game.scene(self.st)['Choices']), 3)

    def test_sell_all(self):
        pick(self.st, 'Sell the')
        self.assertEqual(self.st['Ship']['Cargo'].get(self.g, 0), 0)
        self.assertEqual(self.st['Scene']['Id'], 'uncle-sold')

    def test_sell_half(self):
        pick(self.st, 'Sell half')
        self.assertEqual(self.st['Ship']['Cargo'].get(self.g, 0), self.n - max(1, self.n // 2))
        self.assertEqual(self.st['Scene']['Id'], 'uncle-half')

    def test_keep_then_fill(self):
        pick(self.st, 'Keep them')
        self.assertEqual(self.st['Ship']['Cargo'][self.g], self.n)
        self.assertEqual(self.st['Scene']['Id'], 'uncle-keep')
        pick(self.st, 'Go on')
        self.assertEqual(self.st['Scene']['Id'], 'farm')
        free = trade.free_holds(self.st)
        said = ('"Full," she says.' if free == 0 else '%s lots free' % game._small(free).capitalize())     # Shakespeare SF-66 line 1: a full hold says Full
        self.assertTrue(any(said in t for t in game.view(self.st)['Text']), game.view(self.st)['Text'])
        live = [c['Text'] for c in game.scene(self.st)['Choices'] if game.shows(self.st, c)]
        if free == 0:
            self.assertFalse(any('Fill her' in t for t in live))       # nothing to buy into: only the walk
        else:
            pick(self.st, 'Fill her')
            self.assertEqual(trade.free_holds(self.st), 0)

    def test_sell_then_all_but_one(self):
        pick(self.st, 'Sell the')
        pick(self.st, 'Go on')
        free = trade.free_holds(self.st)
        self.assertGreater(free, 1)
        pick(self.st, 'All but one')
        self.assertEqual(trade.free_holds(self.st), 1)

if __name__ == '__main__':
    unittest.main()

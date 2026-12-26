"""AH-07, THE LAST THREE (RULINGS-H2 s1; build notes step b; NetRunner 12-08): each of the last three restores before the horizon
strikes one echo from the Cache, the player's pick; it goes back to unheard. Before them and past the horizon, nothing is struck."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from altered import echoes, game  # noqa: E402
from test_h2 import fresh  # noqa: E402


def with_cache(st, n=3):
    ids = [e['Id'] for e in echoes.data()][:n]
    for i, eid in enumerate(ids):
        echoes.cache(st)[eid] = ('held', 'grey', 'broken')[i % 3]
    return ids


class TheLastThree(unittest.TestCase):
    def setUp(self):
        self.st = fresh(7)
        self.st['Horizon'] = 9
        self.ids = with_cache(self.st)

    def restore_at(self, before):
        self.st['Restores'] = before
        out = []
        game.restore(self.st, 0, out, 'Test.')
        return out

    def test_the_last_three_each_ask_for_one(self):
        for before in (6, 7, 8):                         # restores 7, 8, 9 of a horizon of 9
            out = self.restore_at(before)
            self.assertTrue(self.st.get('Strike'), before)
            opts = game.options(self.st)
            self.assertEqual([c for _, c in opts], ['strike:%s' % e for e in echoes.strikable(self.st)])
            self.assertTrue(all(t.startswith('Let it go: ') for t, _ in opts))
            self.assertIn('First choose what the restore takes.', game.command(self.st, 'street'))
            n = len(echoes.cache(self.st))
            gone = opts[-1][1][7:]
            said = game.command(self.st, opts[-1][1])
            self.assertTrue(said[0].startswith('GONE: '))
            self.assertNotIn(gone, echoes.cache(self.st), 'back to unheard')
            self.assertEqual(len(echoes.cache(self.st)), n - 1)
            self.assertFalse(self.st.get('Strike'))
        self.assertEqual(echoes.cache(self.st), {})

    def test_before_the_last_three_and_past_the_horizon_nothing_is_struck(self):
        for before in (0, 5, 9, 12):                     # restores 1, 6, 10 (altered), 13
            self.restore_at(before)
            self.assertFalse(self.st.get('Strike'), before)
        self.assertEqual(len(echoes.cache(self.st)), 3)

    def test_an_empty_cache_only_says_so(self):
        echoes.cache(self.st).clear()
        out = self.restore_at(7)
        self.assertFalse(self.st.get('Strike'))
        self.assertTrue(any('nothing in the Cache' in l for l in out))
        self.assertNotEqual(game.options(self.st)[0][1][:7], 'strike:')

    def test_a_struck_echo_can_be_heard_again(self):
        self.restore_at(7)
        eid = echoes.strikable(self.st)[0]
        game.command(self.st, 'strike:' + eid)
        echoes.cache(self.st)[eid] = 'grey'              # the street brings it again (any of the three ways)
        self.assertIn(eid, echoes.strikable(self.st))


if __name__ == '__main__':
    unittest.main()

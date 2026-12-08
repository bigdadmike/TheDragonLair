"""1.9.50 (Gandor 12-02 10:00, Shakespeare 10:01): the Speaker's word for the whelp - hold out the jerky."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from ashfall import game, rng  # noqa: E402
from tests.test_n12 import table  # noqa: E402


def jerky_reply(st):
    return next(((l, c) for l, c in game.options(st) if 'hold out the jerky' in l), None)


class Jerky(unittest.TestCase):
    def test_shown_only_with_jerky(self):
        st, ch = table('speaker', start='tut:hounds')
        for c in st['Party']:
            c['Inventory'].pop('Jerky', None)
        self.assertIsNone(jerky_reply(st))
        ch['Inventory']['Jerky'] = 2
        self.assertIsNotNone(jerky_reply(st))

    def test_both_ways_spend_one_and_read_right(self):
        seen = set()
        for seed in range(40):
            st, ch = table('speaker', start='tut:hounds')
            ch['Inventory']['Jerky'] = 2
            rng.init(seed)
            _, cmd = jerky_reply(st)
            text = '\n'.join(game.command(st, cmd))
            self.assertEqual(ch['Inventory'].get('Jerky', 0), 1)
            self.assertNotIn('{', text)
            if st['Scene'] == 'hounds-jerky':
                seen.add('pass')
                self.assertIn('the jerky from your fingers', text)
            else:
                seen.add('fail')
                self.assertEqual(st['Scene'], 'hounds-jerky-fail')
                out = game.command(st, game.options(st)[0][1])
                acts = [l for l in out if ' attacks ' in l]
                self.assertTrue(acts and acts[0].startswith('[ROLL] Rust-hound whelp'), 'the whelp first: %s' % acts[:1])
        self.assertEqual(seen, {'pass', 'fail'})


if __name__ == '__main__':
    unittest.main()

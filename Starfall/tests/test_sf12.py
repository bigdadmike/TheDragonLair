"""SF-12 (BACKLOG-Starfall #6): Saltmere's tutorial scene with no provisions aboard does not talk about selling yours."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import game  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


class EmptyHoldAtSaltmere(unittest.TestCase):
    def body(self, lots):
        st = game.load(FIX)
        st['Ship']['Cargo'].pop('provisions', None)
        if lots:
            st['Ship']['Cargo']['provisions'] = lots
        st['Scene'] = {'Module': 'tut', 'Id': 'saltmere'}
        st['Screen'] = 'scene'
        return '\n'.join(game.body(st))

    def test_with_and_without_provisions(self):
        self.assertIn('Our hold, none', self.body(0))                 # Shakespeare's line (12-02), was Doc's stand-in
        self.assertNotIn('first lot', self.body(0))
        self.assertIn('first lot', self.body(3))
        self.assertNotIn('Our hold, none', self.body(3))


if __name__ == '__main__':
    unittest.main()

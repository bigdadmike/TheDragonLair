"""0.4.9 (Gandor, 12-23 00:19): a free card may be tried once more, and then it is gone for that scene."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from clearance import saves
from test_048_a_smile_rolls_again import boot


def at(scene):
    w = boot(1)
    w.goto(scene)
    return w


class Tries(unittest.TestCase):
    def test_twice_and_no_more(self):
        for scene, cid in (('s2', 'thrupp'), ('s3', 'swap')):
            w = at(scene)
            for n in (1, 2):
                self.assertIn('pick ' + cid, [c for _, c in w.options()])
                w.dice.forced = [2, 2]
                out = w.act('pick ' + cid)
                self.assertIn('(You can try that once more.)' if n == 1 else '(That was your last try here.)', out)
            self.assertNotIn('pick ' + cid, [c for _, c in w.options()])
            self.assertTrue([c for _, c in w.options()])                 # there is always another way on

    def test_a_save_remembers(self):
        w = at('s3')
        w.dice.forced = [2, 2]
        w.act('pick swap')
        w = saves._build(saves.state_of(w))[0]
        w.dice.forced = [2, 2]
        w.act('pick swap')
        self.assertNotIn('pick swap', [c for _, c in w.options()])

    def test_a_smile_is_offered_only_for_the_last_one(self):
        w = at('s3')
        w.asks_smiles, w.team[0]['smiles'] = True, 2
        for hold in (False, True):
            w.dice.forced = [2, 2]
            w.act('pick swap')
            self.assertEqual(bool(w.hold), hold)


if __name__ == '__main__':
    unittest.main()

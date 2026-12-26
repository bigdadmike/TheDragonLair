"""SHARED: this file is the same in Starfall and Ashfall (SISTERS; Gandor 15:32 #5: "dice.py first, then rng.py and
tuning.py (already identical)"). rng.py and tuning.py are ONE file in both games; this test pins their md5s. Change one
in both games, then its md5 in both copies of this file. NetRunner 2026-12-02."""
import hashlib
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
try:
    from starfall import rng, tuning
    PKG = 'starfall'
except ImportError:
    from ashfall import rng, tuning
    PKG = 'ashfall'

SHARED_MD5 = {'rng.py': '56d937eb1043d199878996306515f927', 'tuning.py': '6d4da25c053c052a5f591c1c4aa129fa'}


def md5(name):
    with open(os.path.join(HERE, PKG, name), 'rb') as h:
        return hashlib.md5(h.read()).hexdigest()


class OneFile(unittest.TestCase):
    def test_rng_and_tuning_are_the_shared_files(self):
        for name, want in SHARED_MD5.items():
            self.assertEqual(md5(name), want, '%s differs from the sisters\' shared copy' % name)


class OneStream(unittest.TestCase):
    """The same seed gives the same numbers in both games: a save's (Seed, Draws) replays the same way."""
    def test_seed_seven_first_draws(self):
        rng.init(7)
        got = [rng.randint(1, 20) for _ in range(8)]
        self.assertEqual(got, SEVEN)
        self.assertEqual(rng.state(), {'Seed': 7, 'Draws': 8})

    def test_a_save_replays(self):
        rng.init(99)
        [rng.randint(1, 6) for _ in range(5)]
        st = rng.state()
        nxt = rng.randint(1, 1000)
        rng.init(st['Seed'], st['Draws'])
        self.assertEqual(rng.randint(1, 1000), nxt)


class OneTune(unittest.TestCase):
    def test_a_missing_line_is_the_default(self):
        self.assertEqual(tuning.tune('NoSuchGroup-NetRunner', 'NoSuchKey', 31), 31)


SEVEN = [7, 19, 4, 8, 14, 1, 2, 17]

if __name__ == '__main__':
    unittest.main()

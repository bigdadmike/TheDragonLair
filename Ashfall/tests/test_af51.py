"""AF-51 (Pat 12-06): at Tamsin's old camp every look stays until you leave; each is done once."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from ashfall import chargen, game, rng


def make(origin):
    rng.init(7)
    ch = chargen.premade()[0] if hasattr(chargen, 'premade') else None
    return ch


class TamCamp(unittest.TestCase):
    def party(self, origin):
        rng.init(7)
        ch = chargen.quick(origin, 'warden', 'pit', 'Pat')
        st, _ = game.new_game(ch, seed=7, tutor=False)
        st['Flags'] = [f for f in st['Flags'] if not f.startswith('seen:hollow:tam-')]
        game.goto(st, 'hollow:tam-camp')
        return st

    def labels(self, st):
        return [l for l, _ in game.options(st)]

    def pick(self, st, word):
        cmd = next(c for l, c in game.options(st) if word in l)
        return game.command(st, cmd)

    def test_all_three_then_go_on(self):
        st = self.party('beast')
        self.assertEqual(len([l for l in self.labels(st) if 'tents' in l or 'tracks' in l or 'Breathe' in l]), 3)
        self.pick(st, 'tents'); self.pick(st, 'Take the herbs')
        self.assertEqual(st['Scene'], 'tam-camp')
        self.assertNotIn(True, ['tents' in l for l in self.labels(st)])
        self.pick(st, 'Breathe'); self.pick(st, 'oil')
        self.assertEqual(st['Scene'], 'tam-camp')
        self.pick(st, 'tracks'); self.pick(st, 'Study')
        self.assertEqual(st['Scene'], 'tam-camp')
        left = self.labels(st)
        self.assertFalse(any('tents' in l or 'tracks' in l or 'Breathe' in l for l in left), left)
        out = self.pick(st, 'Follow the trail')
        self.assertEqual(st['Scene'], 'tam-trail-pick')
        print('\n'.join(x for x in out if x))

"""NL-99 (Gandor desk 12-09): what a level gives in the frame's fight. SRD 5.2: Extra Attack at 5 for Fighter, Paladin, Ranger, Barbarian,
Monk; a cantrip's dice x2 at 5 (x3 at 11, x4 at 17) for Wizard, Sorcerer, Warlock, Druid. Below 5, one attack as before."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from ninthlamp import fight as F, party, rules, rng  # noqa: E402


def board(level, cls):
    rng.init(7)
    heroes = party.ready_party(4)
    for h in heroes:
        h['Level'] = level
    h = next(x for x in heroes if x['Class'] == cls)
    rows = ['.......', '.......', '...E...', '...P...', '.......', '.......', '.......']
    f = F.Fight([h], rows, foes=['a post'], fourth=False, stats=dict(F.FOE, Hp=500, Ac=1))
    while not f.hero_turn():
        f.end_turn()
    return f


class Levels(unittest.TestCase):
    def test_a_level_5_fighter_swings_twice(self):
        f = board(5, 'Fighter')
        out = f.attack()
        self.assertEqual(sum(1 for l in out if l.startswith('[ROLL]') and 'longsword' in l), 2, out)

    def test_a_level_4_fighter_swings_once(self):
        f = board(4, 'Fighter')
        out = f.attack()
        self.assertEqual(sum(1 for l in out if l.startswith('[ROLL]') and 'longsword' in l), 1, out)

    def test_a_level_5_wizard_rolls_two_dice(self):
        import re
        best = 0
        for seed in range(40):
            rng.init(seed)
            f = board(5, 'Wizard')
            rng.init(seed)
            out = f.attack()
            self.assertEqual(sum(1 for l in out if l.startswith('[ROLL]') and 'fire bolt' in l), 1)
            best = max([best] + [int(m) for l in out for m in re.findall(r'^  (\d+) damage', l)])
        mod = rules.mod(next(h for h in party.ready_party(4) if h['Class'] == 'Wizard')['Abilities']['INT'])
        self.assertGreater(best, 10 + mod, 'two d10 can beat one d10 + the modifier')


if __name__ == '__main__':
    unittest.main()

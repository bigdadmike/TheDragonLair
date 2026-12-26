"""0.10.4 (Gandor, 12-23 12:10): short of Master nobody goes from full health to nothing in one blow. It leaves them at 1, and the telling says so. Not for foes."""
import copy
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..'), HERE]
from phoenix import blows, game, rules  # noqa: E402
import test_090_act3 as T  # noqa: E402


def fight(style, seed, hp=None):
    c = T.there(seed=5, style=style)
    crew = copy.deepcopy(c['crew'])
    foe = rules.foe(12, 'the giant', style)
    foe['dmg'], foe['hp'], foe['hp_max'] = 400, 9999, 9999
    if hp:
        for p in crew:
            p['hp'] = hp
    return rules.Fight(crew, [foe], dice=rules.Dice(seed), difficulty=style)


class NotInOneBlow(unittest.TestCase):
    def test_full_health_is_left_with_one(self):
        for style in ('story', 'thick', 'master'):
            near = down = 0
            for s in range(40):
                f = fight(style, s)
                f.round()
                near += any(x.endswith('is still up, with 1 hit point') for x in f.log)
                down += any(x.endswith(' is down') for x in f.log)
            if style == 'master':
                self.assertEqual(near, 0)
                self.assertGreater(down, 5)
            else:
                self.assertGreater(near, 5)
                self.assertEqual(down, 0)

    def test_one_hit_point_short_is_not_full(self):
        downs = 0
        for s in range(40):
            f = fight('thick', s)
            for p in f.crew:
                p['hp'] = p['hp_max'] - 1
            f.round()
            self.assertFalse(any('is still up' in x for x in f.log))
            downs += any(x.endswith(' is down') for x in f.log)
        self.assertGreater(downs, 5)

    def test_it_is_told(self):
        for s in range(40):
            f = fight('thick', s)
            before = {x['n']: x['hp'] for x in f.foes}
            f.round()
            near = [x for x in f.log if 'is still up' in x]
            if near:
                out = ' '.join(blows.told(f.crew, f.foes, before, list(f.log), lambda k: 0))
                self.assertIn(near[0] + '.', out)
                return
        self.fail('nobody was ever hit')

    def test_the_prelude(self):
        self.assertIn('no single blow', str(game.data('cutscenes')['Welcome']['Difficulty']))


if __name__ == '__main__':
    unittest.main()

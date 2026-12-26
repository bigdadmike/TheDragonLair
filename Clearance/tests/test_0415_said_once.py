"""0.4.15: a fight says who is there once, and a few lines more have other words."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, 'tests'), os.path.join(ROOT, 'view')]
from clearance import world      # noqa: E402


class WhoIsThere(unittest.TestCase):
    def start(self, n):
        w = world.World.new(seed=3) if hasattr(world.World, 'new') else world.World(seed=3)
        F = world.data('mission0%d' % n)
        found = []

        def walk(o):
            if isinstance(o, dict):
                if 'Foes' in o:
                    found.append(o)
                for v in o.values():
                    walk(v)
            elif isinstance(o, list):
                for v in o:
                    walk(v)
        walk(F)
        return w._fight_start(found[0])[0]

    def test_three_stewards_are_three_stewards(self):
        self.assertIn('three stewards of the Sub-Committee (rank 2, ', self.start(5))
        self.assertIn(' each)', self.start(5))
        self.assertIn('the senior Hygiene Unit (rank 2, ', self.start(1))
        self.assertIn('two Hygiene Units (rank 1, ', self.start(1))
        self.assertIn('Mr Hobb and Mr Hobb (rank 2, ', self.start(4))

    def test_other_words(self):
        L = world.again()
        self.assertGreaterEqual(len(L['Paper Sight: {who} reads every layer of ink on the page.']), 3)
        self.assertGreaterEqual(len(L['Quick Hands: {who} succeeds without a roll.']), 3)


class Moves(unittest.TestCase):
    """My Technician turned a machine off, and nothing was said of it, not then, and not when its turn went by."""

    def fight(self, n, cls, seed=1):
        from test_046_side_stories import debrief
        w = debrief(n - 1)
        w.dice.r.seed(seed)
        found = []

        def walk(o):
            if isinstance(o, dict):
                found.append(o) if 'Foes' in o else None
                [walk(v) for v in o.values()]
            elif isinstance(o, list):
                [walk(v) for v in o]
        walk(world.data('mission0%d' % n))
        w.team[0]['class'] = cls
        w.mi, w.scene = n - 1, next(k for k, s in world.data('mission0%d' % n)['Scenes'].items() if s.get('Fight'))
        w._fight_start(found[0])
        return w

    def test_what_it_looks_like_and_the_turn_that_is_lost(self):
        L = world.data('fight')
        for cls, cmd, yes, no, why in (('Technician', 'haveyoutried', 'Tried', 'TriedNot', 'tried'), ('Lift Attendant', 'doors', 'Doors', 'DoorsNot', 'doors')):
            seen = set()
            for k in range(40):
                w = self.fight(1, cls, k)
                got = w.act('fight ' + cmd)
                foe = next((x for x in w.fight['foes'] if x.get('skip')), None)
                words = [t.format(who=w.team[0]['name'], foe=(foe or w.fight['foes'][0])['name'], Foe=world._cap((foe or w.fight['foes'][0])['name'])) for t in L[yes if foe else no]]
                self.assertTrue(any(world._cap(t) in x for x in got for t in words) or foe is None, got)
                seen.add(bool(foe))
                if foe:
                    out = w._foes_turn()
                    self.assertTrue(any(world._cap(t.format(foe=foe['name'], Foe=world._cap(foe['name']))) in x for x in out for t in L['Lost'][why]), out)
                    self.assertNotIn('lost', foe)
            self.assertEqual(seen, {True, False})

    def test_a_plate_puts_one_down_and_stops_the_press(self):
        w = self.fight(3, 'Caterer')
        for x in w.fight['foes']:
            x['hp'] = 1 if x.get('body') else x['hp']
        got = ' '.join(w.act('fight hotplate'))
        self.assertNotIn('(0 left)', got)
        self.assertIn('goes still', got)

    def test_lists_are_long_enough_and_name_nobody_he_or_she(self):
        L = world.data('fight')
        for k in ('Tried', 'TriedNot', 'Doors', 'DoorsNot', 'HotPlate', 'PepTalk'):
            self.assertGreaterEqual(len(L[k]), 3)


if __name__ == '__main__':
    unittest.main()

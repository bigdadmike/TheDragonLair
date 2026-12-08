"""NetRunner (2026-12-02): Ashfall GM-DESIGN s13.1, the backpack. Carry = 10 + STR x 2 loads; over it, speed halved and
Stealth at disadvantage; read aloud as "Your pack: 18 of 26."."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ashfall import chargen, rng, rules  # noqa: E402


def hero():
    rng.init(3)
    return chargen.quick('changed', 'tinker', 'vault', 'Dex', 'p1')


class TheLoads(unittest.TestCase):
    def test_carry_is_ten_and_twice_str(self):
        ch = hero()
        self.assertEqual(rules.carry(ch), 10 + 2 * rules.abilities(ch)['STR'])

    def test_what_a_load_is(self):
        ch = hero()
        ch['Inventory'] = {'Scrap': 20, 'Water': 3, 'Ammo': 20, 'Jerky': 6, 'Stim': 2, 'Machete': 1, 'Rope': 1}
        ch['Equipped'] = {}
        self.assertEqual(rules.loads(ch), 2 + 3 + 1 + 2 + 1 + 1 + 1, '20 scrap is 2; 6 jerky is 2; 2 stims is 1')
        import json
        core = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'core.json'), encoding='utf-8'))
        rings = [i['Id'] for i in core['Items'] if i['Kind'] == 'ring']
        self.assertTrue(rings)
        for r in rings:
            ch['Inventory'] = {r: 1}
            self.assertEqual(rules.loads(ch), 0, 'a ring weighs nothing')

    def test_the_line(self):
        ch = hero()
        self.assertEqual(rules.pack_line(ch), 'Your pack: %d of %d.' % (rules.loads(ch), rules.carry(ch)))


class TooMuch(unittest.TestCase):
    def test_half_speed_and_a_stealth_disadvantage(self):
        ch = hero()
        speed = rules.speed(ch)
        ch['Inventory']['Trade goods'] = rules.carry(ch)
        self.assertTrue(rules.overloaded(ch))
        self.assertEqual(rules.speed(ch), speed // 2)
        self.assertTrue(rules.pack_line(ch).endswith(' Too much: half speed, and no sneaking.'))
        rng.init(1)
        ok, lines = rules.check({}, ch, 'Stealth', 10)
        self.assertIn('disadvantage: the pack is too full', ' '.join(lines))
        ok, lines = rules.check({}, ch, 'Tech', 10)
        self.assertNotIn('the pack is too full', ' '.join(lines))

    def test_exactly_full_is_not_too_much(self):
        ch = hero()
        ch['Inventory'] = {'Trade goods': rules.carry(ch)}
        self.assertFalse(rules.overloaded(ch))


if __name__ == '__main__':
    unittest.main()

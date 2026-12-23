"""K10 section 6 (Gandor's play of 0.4.0; Shakespeare's words): the game asks before a fight while she carries the lamp-oil."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from ninthlamp import world  # noqa: E402


def to_a_fight(w):
    """Walk the chapter by first replies until a fight is about to start or has started."""
    for _ in range(2000):
        if w.over or (w.scene and (w.scene.get('Oil') or w.scene['Stage'] == 'fight')):
            return
        if w.scene and w.scene['Stage'] == 'choose':
            w.choose_price(0)
        elif w.scene and w.scene['Stage'] == 'pick':
            w.pick(0)
        elif w.scene:
            w.go_on()
        elif w.talking:
            w.ask('BYE')
        elif w.map_id == 'wickmere':
            w.step('E' if w.y == 8 else ('S' if w.y < 8 else 'N'))
        else:
            w.step('E')


class Oil(unittest.TestCase):
    def test_asked_when_she_carries_it(self):
        w = world.World(seed=3)
        w.items.append('lamp-oil')
        to_a_fight(w)
        self.assertTrue(w.scene.get('Oil'), w.scene)
        self.assertEqual(w.replies(), ['Pour it.', 'Keep it.'])
        self.assertIsNone(w.reply_check(0))
        out = w.pick(1)
        self.assertIn('stoppered', out[0])
        self.assertEqual(w.scene['Stage'], 'fight')
        self.assertIn('lamp-oil', w.items)                         # kept for the next fight
        self.assertFalse(w.fight.oil)

    def test_poured(self):
        w = world.World(seed=3)
        w.items.append('lamp-oil')
        to_a_fight(w)
        out = w.pick(0)
        self.assertIn('twice its light', out[0])
        self.assertNotIn('lamp-oil', w.items)
        self.assertTrue(w.fight.oil)

    def test_not_asked_without_it(self):
        w = world.World(seed=3)
        to_a_fight(w)
        self.assertFalse(w.scene.get('Oil'))
        self.assertEqual(w.scene['Stage'], 'fight')


if __name__ == '__main__':
    unittest.main()

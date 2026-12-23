"""Dexter's attack frames: the swing is pure numbers (lunge, blade or bolt, flash, shake), and the view queues one a blow."""
import os
import sys
import unittest

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'view'))
sys.argv.append('--shots')                       # play.py reads this to run without a window
import play  # noqa: E402
sys.argv.remove('--shots')


class Swing(unittest.TestCase):
    def test_a_blade_next_to_a_bolt_further_off(self):
        near = [play.swing_frame(i / 20.0, (2, 3), (3, 3), 76, True) for i in range(21)]
        far = [play.swing_frame(i / 20.0, (0, 3), (5, 3), 76, True) for i in range(21)]
        self.assertTrue(any(f['Slash'] for f in near) and not any(f['Bolt'] for f in near))
        self.assertTrue(any(f['Bolt'] for f in far) and not any(f['Slash'] for f in far))
        self.assertGreater(max(f['Lunge'][0] for f in near), 15)              # she leans a good way in
        self.assertLess(max(f['Lunge'][0] for f in far), 10)                  # an archer only draws
        xs = [f['Bolt'][0] for f in far if f['Bolt']]
        self.assertEqual(xs, sorted(xs))                                      # the bolt only flies forward
        self.assertLessEqual(xs[-1], 5 * 76)

    def test_starts_and_ends_at_rest(self):
        for hit in (True, False):
            for b in ((3, 3), (6, 1)):
                for p in (0.0, 1.0):
                    f = play.swing_frame(p, (2, 3), b, 76, hit)
                    self.assertEqual((f['Lunge'], f['Slash'], f['Shake'], f['Whiff']), ((0, 0), None, 0, False), (hit, b, p))
                self.assertEqual(play.swing_frame(1.0, (2, 3), b, 76, hit)['Flash'], 0.0)

    def test_a_hit_flashes_and_a_miss_goes_wide(self):
        hit = [play.swing_frame(i / 20.0, (2, 3), (3, 3), 76, True) for i in range(21)]
        miss = [play.swing_frame(i / 20.0, (2, 3), (3, 3), 76, False) for i in range(21)]
        self.assertTrue(any(f['Flash'] > 0.5 for f in hit) and any(f['Shake'] for f in hit) and not any(f['Whiff'] for f in hit))
        self.assertTrue(any(f['Whiff'] for f in miss) and not any(f['Flash'] or f['Shake'] for f in miss))

    def test_the_roll_line_is_read(self):
        m = play.SWUNG.match('[ROLL] the shepherd, cold hands at Galen: d20 14 +3 attack = 17 vs AC 16. HIT.')
        self.assertEqual(m.groups(), ('the shepherd', 'Galen', 'HIT'))
        m = play.SWUNG.match('[ROLL] Galen, longsword at the schoolmaster with the slate: d20 3 +5 attack = 8 vs AC 12 (advantage out of the dark: 3 and 1). MISS.')
        self.assertEqual(m.groups(), ('Galen', 'the schoolmaster with the slate', 'MISS'))
        self.assertIsNone(play.SWUNG.match('[ROLL] Galen, initiative: d20 12 +1 DEX = 13'))


if __name__ == '__main__':
    unittest.main()

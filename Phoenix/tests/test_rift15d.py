"""NetRunner 12-14 19:40: Doc's citymap blocker and the 19:09-19:20 rulings (R15 add. 7, BAD 11, R16 add. 2 and BAD 3)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from phoenix import city as C, needs as N, missions as M  # noqa: E402


class Rift15d(unittest.TestCase):
    def test_a_new_city_has_the_acts_state_so_asking_writes_nothing(self):
        c = C.new_city(seed=3)
        self.assertIn('needs', c)
        self.assertIn('mission_flags', c)
        keys = set(c)
        C.options(c)
        self.assertEqual(keys, set(c))

    def test_no_street_trouble_on_the_night_at_the_engine(self):
        for seed in range(40):
            c = C.new_city(seed=seed)
            c['night_hd_kept'] = True
            out = []
            C._new_day(c, out)
            self.assertFalse(any(x.startswith('In the night') or x.startswith('On the way home') for x in out), out)

    def test_brannock_tomorrow_is_a_grey_line(self):
        c = C.new_city(seed=3)
        n = N.start(c)
        n['stage']['REASON'] = 1
        n['day']['REASON'] = c['day'] + 1
        c['day'] = N.OPENS + 1
        n['day']['REASON'] = c['day'] + 1
        o = [x for x in N.options(c) if x['label'].startswith('Brannock: tomorrow.')]
        self.assertEqual(len(o), 1)
        self.assertIsNone(o[0]['cmd'])

    def test_the_extra_the_cap_eats_is_banked_and_paid_at_mission_2(self):
        c = C.new_city(seed=3)
        c['standing']['Riftguard'] = 5
        C.move(c, 'Riftguard', 1, 'mission 1')
        self.assertEqual(c['standing']['Riftguard'], 5)
        self.assertEqual(c['banked'], {'Riftguard': 1})
        C.move(c, 'Syndicate', 1, 'a board job', board_job=True)
        self.assertNotIn('Syndicate', c['banked'])
        c['missions']['Riftguard'] = C.SWORN_MISSION
        C.pay_banked(c, 'Riftguard')
        self.assertEqual(c['standing']['Riftguard'], 6)
        self.assertEqual(c['banked'], {})

    def test_a_rivals_mission_says_why_it_is_closed(self):
        c = C.new_city(seed=3)
        c['day'] = N.OPENS
        for f in ('Resistance', 'Zion'):
            c['standing'][f] = M.TRUSTED
        c['lines'] = ['Resistance']
        o = M.options(c)
        self.assertTrue(any(x['cmd'] is None and 'closed to you' in x['label'] for x in o))
        self.assertFalse(any(x['cmd'] == 'mission ZION-1 go' for x in o))

    def test_the_cold_start_has_200_and_zen_takes_only_the_part_over_200(self):
        c = C.new_city(seed=3)
        self.assertEqual(c['credits'], 0)                          # Gandor 19:41: the 200 is the cold start's, not new_city's
        self.assertEqual(C.new_city(seed=3, credits=C.COLD_CREDITS)['credits'], 200)
        j = dict(C.board(c)[0], major=False)
        c['credits'], c['owed'] = 0, 260
        out = C.settle(c, j, 'Full', seen=False)
        took = min(j['pay'], 60)                                   # Gandor 19:51: only the part over 200
        self.assertEqual((c['credits'], c['owed']), (j['pay'] - took, 260 - took))
        self.assertTrue(any('off the top' in x for x in out))


if __name__ == '__main__':
    unittest.main()

"""PX-65 (Shakespeare desk 12-09): each roll in a check round says its skill's line: Pass on a success, Close on a miss by 1 to 3,
Miss otherwise (P-1, P-2 and P-3's words)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from phoenix import game  # noqa: E402
from tests.test_px43_p2_first_sitting import start_at  # noqa: E402


def one_roll(pid, face):
    st = start_at(pid)
    p = game.part(st)
    h = st['Crew'][0]
    sk = p['Checks'][0]
    st['Assign'] = {h['Name']: sk}
    st['Rolls'] = {}
    st['Out'] = []
    game.roll_one(st, h['Name'], face)
    return st, p, h, sk


class SkillLines(unittest.TestCase):
    def test_every_round_part_has_a_line_for_every_skill(self):
        for p in game.data('parts')['Parts']:
            if p['Id'] in ('p1', 'p2', 'p3', 'p4', 'p5', 'p6', 'p7', 'p10', 'p11', 'p13'):
                self.assertEqual(sorted(p['SkillLines']), sorted(p['Checks']), p['Id'])

    def test_pass_close_and_miss(self):
        for pid in ('p4', 'p10'):
            st, p, h, sk = one_roll(pid, 20)
            self.assertIn('  ' + p['SkillLines'][sk]['Pass'].replace('{name}', h['Name']), st['Out'])
            lr = st['LastRoll']
            close_face = lr['Dc'] - (lr['Total'] - 20) - 1
            if 2 <= close_face <= 19:
                st, p, h, sk = one_roll(pid, close_face)
                self.assertFalse(st['LastRoll']['Ok'])
                self.assertIn('  Close, and not enough. ' + p['SkillLines'][sk]['Close'].replace('{name}', h['Name']), st['Out'])
            far = lr['Dc'] - (lr['Total'] - 20) - 6
            if 2 <= far <= 19:
                st, p, h, sk = one_roll(pid, far)
                self.assertIn('  ' + p['SkillLines'][sk]['Miss'].replace('{name}', h['Name']), st['Out'])

    def test_no_raw_name_token(self):
        for pid in ('p1', 'p5', 'p11', 'p13'):
            for face in (2, 10, 20):
                st = one_roll(pid, face)[0]
                self.assertFalse([l for l in st['Out'] if '{name}' in l], pid)


if __name__ == '__main__':
    unittest.main()

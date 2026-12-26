"""SF-19 (Doc, BACKLOG-Starfall #11): achievements (Dexter X5, data/achievements.json): said once, kept with the day."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import achieve, game, ship  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


def fresh():
    st = game.load(FIX)
    st['Out'] = []
    st['Achieved'] = {}
    return st


class Achievements(unittest.TestCase):
    def test_thirty_none_for_losing(self):
        t = achieve.table()
        self.assertEqual(len(t), 30)
        for a in t:
            self.assertNotRegex(a['Text'].lower(), r'\b(lose|lost your|robbed|miss a payment|die)\b')

    def test_said_once_with_the_day(self):
        st = fresh()
        new = achieve.check(st)
        self.assertIn('keys', st['Achieved'])
        self.assertTrue(any('ACHIEVEMENT: The Keys' in l for l in st['Out']))
        st['Out'] = []
        self.assertEqual(achieve.check(st), [])
        self.assertFalse(any('ACHIEVEMENT' in l for l in st['Out']))
        self.assertTrue(new)

    def test_an_older_save_is_told_quietly(self):
        st = fresh()
        del st['Achieved']
        self.assertEqual(achieve.check(st), [])
        self.assertTrue(any('kept now' in l for l in st['Out']))
        self.assertFalse(any('*** ACHIEVEMENT' in l for l in st['Out']))

    def test_a_haggle_won_by_five(self):
        st = fresh()
        achieve.check(st)
        st['Out'] = ['[ROLL] Nettie, haggling over ore: d20 16 +2 Broker = 18 vs DC 12. SUCCESS.']
        achieve.check(st)
        self.assertIn('haggle', st['Achieved'])

    def test_six_payments_in_a_row_and_a_miss_resets_the_run(self):
        st = fresh()
        st['Marks'] = 10 ** 7
        for _ in range(5):
            st['Day'] = st['Due'] + 1
            ship.month_end(st)
        st['Marks'] = -1
        st['Day'] = st['Due'] + 1
        ship.month_end(st)
        self.assertEqual(st['Stats']['PayRun'], 0)
        self.assertEqual(st['Stats']['PayBest'], 5)

    def test_the_later_ones_are_never_earned(self):
        st = fresh()
        for k in achieve.LATER:
            self.assertNotIn(k, achieve._earned(st, ''))

    def test_board_lists_all_earned_first(self):
        st = fresh()
        achieve.check(st)
        rows = achieve.board(st)
        self.assertEqual(len(rows), 30)
        self.assertIsNotNone(rows[0][2])


if __name__ == '__main__':
    unittest.main()

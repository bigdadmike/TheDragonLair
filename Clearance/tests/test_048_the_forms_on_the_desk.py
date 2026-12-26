"""0.4.8: what a debrief offers is all a debrief will take (NetRunner's review of 0.4.7)."""
import os
import sys
import unittest

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
from test_047_secret_orders import debrief  # noqa: E402
from clearance.world import asides, data  # noqa: E402


class OnlyWhatIsOffered(unittest.TestCase):
    def test_no_smiles_out_of_nothing(self):
        w = debrief()
        me = w.team[0]
        w.act('order not')
        while w.report:
            w.act('answer nothing')
        me['smiles'], me['frowns'] = 1, 1
        w.act('mend')
        self.assertEqual((me['smiles'], me['frowns']), (1, 1))
        me['smiles'] = 2
        w.act('mend')
        self.assertEqual((me['smiles'], me['frowns']), (0, 0))

    def test_one_report_a_debrief(self):
        w = debrief()
        w.act('order not')
        while w.report:
            w.act('answer nothing')
        self.assertIn('accuse', [c for _, c in w.options()])
        w.act('accuse')
        first = next(c for _, c in w.options() if c.startswith('accuse ') and c != 'accuse none')
        w.act(first)
        was = [(v['smiles'], v['frowns']) for v in w.team]
        w.act(first)
        w.act('accuse')
        self.assertIsNone(w.report)
        self.assertEqual([(v['smiles'], v['frowns']) for v in w.team], was)

    def test_and_none_in_the_middle_of_a_mission(self):
        w = debrief()
        w.goto('s1')
        w.screen = 'scene'
        was = [(v['smiles'], v['frowns']) for v in w.team]
        for c in ('mend', 'accuse', 'accuse bad 1', 'answer deny'):
            self.assertEqual(w.act(c), ['That form is not on the desk.'])
        self.assertEqual([(v['smiles'], v['frowns']) for v in w.team], was)


class SmallerThings(unittest.TestCase):
    def test_a_teammate_says_something_else_in_each_mission(self):
        w = debrief()
        for v in w.team[1:]:
            said = []
            for w.mi in range(6):
                said.append(w._bark(v))
            self.assertEqual(len(set(said)), 6, v['name'])

    def test_an_odd_job_that_comes_round_has_other_words(self):
        for n in (1, 2, 3):
            w = debrief()
            w.mi = n - 1
            w.mission = data(w.missions[n - 1])
            w.act('order not')
            while w.report:
                w.act('answer nothing')
            told = []
            for time in (1, 2):                                                 # 0.4.11: two scenes each time
                got = w.act('aside J%d' % n)
                for half in ('s1', 's2'):
                    self.assertEqual(w.scene, 'J%d.%s' % (n, half))
                    self.assertEqual(w.here()['Title'].endswith('Again'), time == 2)
                    self.assertEqual([c['Do'] for c in w.choices()], [c['Do'] for c in asides()['J%d' % n]['Scenes']['J%d.%s' % (n, half)]['Choices']])
                    told.append({got[-1]} | {c[k] for c in w.choices() for k in ('Pass', 'Fail')})
                    w.dice.forced = [20]
                    got = w.act('pick ' + w.choices()[0]['Id'])
                self.assertEqual(w.screen, 'debrief')
                w.flags.discard('off-job')
            self.assertFalse(told[0] & told[2] or told[1] & told[3])

    def test_the_smiles_are_counted_in_order(self):
        w = debrief()
        for v in w.team:
            v['level'], v['smiles'], v['feat_used'] = 3, 4, []
        out = w._smile_all(1, 'a test')
        self.assertIn('Clement 5', out[0])
        self.assertIn('Smile Quota', out[1])
        self.assertTrue(out[1].endswith('Smiles: 6.'), out)

    def test_no_quote_marks_inside_quote_marks(self):
        w = debrief()
        w.act('order not')
        while w.report:
            w.act('answer nothing')
        w._said_of = lambda v, kind: ('saying "well done, team" to a wall', False)
        w.act('accuse')
        out = w.act('accuse bad 1')
        self.assertIn("'well done, team'", out[0])

    def test_a_failure_is_not_green(self):
        import pygame
        import play
        pygame.init()
        v = play.View(pygame.display.set_mode((play.W, play.H)))
        lines = ['[ROLL] A, Luck: d20 2 +0 = 2 vs DC 10. FAILED.', '[ROLL] A, Luck: d20 12 +0 = 12 vs DC 10. SUCCESS.', '[ROLL] Was anyone looking? d20 3 (seen on 10 or less): SEEN.',
                 '[ROLL] Was anyone looking? d20 13 (seen on 10 or less): not seen.']
        v.said, v.new_at = lines, 0
        got = {}
        for row, col, _ in v.story_rows(2000)[0]:
            got[row] = col
        self.assertEqual([got[x] for x in lines], [play.BAD_ROLL, play.WELL, play.BAD_ROLL, play.WELL])


if __name__ == '__main__':
    unittest.main()

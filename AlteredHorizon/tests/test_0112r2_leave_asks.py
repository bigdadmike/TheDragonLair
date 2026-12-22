"""Dexter, by hand on 0.1.12 r2: leaving a run with nothing done asks first; and nobody walks a market stall home."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_0111_leave_home import at, game, netrun  # noqa: E402


def running():
    st = at(3)
    netrun.start(st, netrun.offer(st))
    return st


class LeavingAsks(unittest.TestCase):
    def test_no_one_key_throws_the_run_away(self):
        st = running()
        self.assertNotIn('run:out', [c for _, c in netrun.options(st)])
        self.assertEqual(netrun.options(st)[2][1], 'run:leave')
        before = st['Run']['Ticks']
        netrun.command(st, 'run:leave')
        rows = netrun.options(st)
        self.assertEqual([c for _, c in rows], ['run:back', 'run:out'])
        self.assertIn('no other run this week', rows[1][0])
        netrun.command(st, 'run:back')
        self.assertTrue(netrun.running(st))
        self.assertEqual(st['Run']['Ticks'], before)
        self.assertIn('run:leave', [c for _, c in netrun.options(st)])
        netrun.command(st, 'run:leave')
        netrun.command(st, 'run:out')
        self.assertFalse(netrun.running(st))

    def test_with_the_objective_one_key_is_enough(self):
        st = running()
        st['Run']['ObjectiveDone'] = True
        self.assertEqual(netrun.options(st)[2], ('Jack out with the objective.', 'run:out'))


class TheBoardsWords(unittest.TestCase):
    def test_every_job_can_be_said(self):
        for ab, verbs, things in game.KINDS.values():
            for thing in things:
                said = {game.job_words(verbs, v, thing) for v in verbs}
                self.assertGreaterEqual(len(said), 1)
                for v, t in game.NOT_SAID:
                    self.assertNotIn('%s %s' % (v, t), said)

    def test_the_boards_in_a_long_life_and_no_dice_move(self):
        st = at(3)
        for night in range(1, 400):
            st['Night'] = night
            for j in game.board(st):
                self.assertFalse(any('%s %s' % p == j['Text'] for p in game.NOT_SAID), j['Text'])


if __name__ == '__main__':
    unittest.main()

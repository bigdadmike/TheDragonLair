"""Dexter, by hand on 0.1.12: once this week's run is done the board says so, and says when the next one is."""
import copy
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_0111_leave_home import at, game, netrun  # noqa: E402
from altered import fight  # noqa: E402


def rows(st):
    st['Screen'] = 'board'
    return [t for t, _ in game.options(st)]


class OneRunAWeek(unittest.TestCase):
    def test_done_this_week(self):
        st = at(3)
        self.assertFalse(any('one a week' in t for t in rows(st)))
        for night in (1, 6, 7, 8, 13, 14):
            st['Night'] = night
            st['Done'] = [k for k in st['Done'] if not str(k).startswith('run:')] + [netrun.key_for(st)]
            said = [(t, c) for t, c in game.options(st) if 'one a week' in t]
            self.assertEqual(len(said), 1)
            self.assertEqual(said[0][1], 'no')
            back = netrun.next_run_night(st)
            self.assertIn('from night %d.' % back, said[0][0])
            self.assertEqual(back, 8 if night <= 7 else 15)
            self.assertIsNone(netrun.offer(st))
            st['Night'] = back - 1
            self.assertIsNone(netrun.offer(st))
            st['Night'] = back
            self.assertIsNotNone(netrun.offer(st))
            self.assertFalse(any('one a week' in t for t in rows(st)))

    def test_not_where_no_run_is_ever_offered(self):
        st = at(1)
        st['Done'] = [netrun.key_for(st)]
        self.assertFalse(any('one a week' in t for t in rows(st)))


class HuntedSaysTheClinic(unittest.TestCase):
    def test_the_warning_is_what_happens(self):
        st = at(3)
        power = game.here(st)['Power']
        st['Heat'][power], st['Hurt'], st['Creds'] = 9, 0, 859
        said = [t for t in game.near_lines(st) if 'hunting you here' in t]
        self.assertEqual(len(said), 1)
        self.assertNotIn('cell', said[0])
        cut = game.clinic_cut(859)
        self.assertIn('(%d as you stand)' % cut, said[0])
        st['Heat'][power], before = 9, st['Restores'] if 'Restores' in st else 0
        out = fight.start(st, power, 3, 'x', taken_by_power=False)          # as spend() starts it for a hunted player
        st['Hurt'] = 2
        from altered import rng
        for seed in range(200):
            trial = copy.deepcopy(st)
            rng.init(seed)
            out = game.command(trial, game.options(trial)[0][1])
            if trial.get('Fight') is None and trial['Creds'] < 859:
                self.assertEqual(859 - trial['Creds'], cut)
                self.assertTrue(any('restore' in str(t).lower() for t in trial['Out']) or 'restore' in str(out).lower())
                return
        self.fail('no fight was lost in 200')


if __name__ == '__main__':
    unittest.main()

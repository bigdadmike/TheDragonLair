"""0.1.15 (Gandor, 17:59 Dec 22): beside the odds, the board says how many ticks the job takes her and how many the trace has."""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_0111_leave_home as T  # noqa: E402
import test_netrun as N  # noqa: E402
from altered import netrun  # noqa: E402


def offers():
    for danger in (2, 3, 4, 5):
        for seed in range(40):
            st = T.at(danger, seed=seed)
            yield st, N.run_job(st)['Run']


class TheTime(unittest.TestCase):
    def test_every_job_that_can_be_done_says_so(self):
        said = 0
        for st, o in offers():
            ticks, text = netrun.plan_ticks(st, o), netrun.long_odds(st, o)
            found = re.search(r'This way takes about (\d+) ticks\. You have 40\.', text)
            self.assertEqual(bool(found), bool(ticks))
            if found:
                said += 1
                self.assertEqual(int(found.group(1)), ticks)
        self.assertGreater(said, 120)

    def test_worse_odds_take_longer(self):
        for st, o in offers():
            ice, lot, once = netrun._way(o, st)
            if lot:
                more = netrun.plan_ticks(st, o)
                self.assertGreaterEqual(more, once)
                if netrun.board_odds(st, o)[1] <= 50:
                    self.assertGreater(more, once)

    def test_no_breaker_no_promise(self):
        for st, o in offers():
            if netrun.has_to_break(o, st):
                st['Loaded'] = [i for i in netrun.loaded(st) if not i.startswith('brk')]
                self.assertEqual(st['Loaded'], [p['Id'] for p in netrun.loadout(st) if p['Category'] != 'Breaker'])
                if netrun.has_to_break(o, st):
                    self.assertIsNone(netrun.plan_ticks(st, o))
                return

    def test_the_board_takes_nothing_from_the_dice(self):
        from altered import rng
        st, o = next(offers())
        before = rng.state()
        netrun.long_odds(st, o)
        self.assertEqual(rng.state(), before)


if __name__ == '__main__':
    unittest.main()

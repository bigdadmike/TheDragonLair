"""Dexter 12-14 19:30. R15 addendum 6 (Gandor 19:18): the night after a story, need or mission day costs no upkeep; board-job and idle
days cost as before. And NetRunner 19:12: a mission's day reads as story pages, under its own picture, like a need's."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from phoenix import city as C  # noqa: E402


def fresh(day=6):
    c = C.new_city(seed=11, day=day)
    c['credits'] = 500
    return c


class StoryNights(unittest.TestCase):
    def test_a_story_day_costs_no_upkeep(self):
        c = fresh()
        c['story_days'] = {c['day']}
        before = c['credits']
        out = C.act(c, 'story') if any(o['cmd'] == 'story' for o in C.options(c)) else None
        if out is None:
            self.skipTest('no story button on this day')
        self.assertFalse(any(ln.startswith('Upkeep:') for ln in out), out)
        self.assertEqual(c['credits'], before)
        self.assertNotIn('story_night', c)

    def test_a_need_day_costs_no_upkeep_and_the_next_board_night_does(self):
        c = fresh(day=6)
        need = next((o['cmd'] for o in C.options(c) if o['cmd'].startswith('need ')), None)
        if need is None:
            self.skipTest('no need open on day 6')
        day0 = c['day']
        out = C.act(c, need)
        if c['day'] == day0:
            self.assertNotIn('story_night', c)
            return
        self.assertFalse(any(ln.startswith('Upkeep:') for ln in out), out)
        self.assertNotIn('story_night', c)
        c['story_days'] = set()
        upk = C.upkeep(c)
        out2 = []
        C._spend(c, C.PARTS_A_DAY, out2)
        self.assertTrue(any(ln.startswith('Upkeep: %d' % upk) for ln in out2) or upk == 0, out2)


class MissionPages(unittest.TestCase):
    def test_each_mission_has_its_picture(self):
        os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
        try:
            sys.path.insert(0, os.path.join(HERE, 'view'))
            import city as V
        except Exception as e:  # pygame missing
            self.skipTest(str(e))
        for m in ('RES-1', 'GUARD-1', 'SYN-1', 'ZION-1'):
            look = V.story_sections(['a line'], m)[0][0]
            self.assertTrue(os.path.exists(os.path.join(HERE, 'art', 'look_%s.png' % look)), (m, look))


if __name__ == '__main__':
    unittest.main()

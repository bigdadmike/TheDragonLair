"""Shakespeare's AAA pass (STORY, 20:08 item 5): a thaw roll fired at Kettle for sleepers nobody saw board. Walk-up
fares already boarded at the dock (the game's rule); now the lift line says who is aboard (NetRunner)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import game, rng, sector, travel  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


class LiftLine(unittest.TestCase):
    def test_the_lift_line_counts_the_sleepers(self):
        st = game.load(FIX)
        st['Out'], st['Screen'], st['Sub'] = [], 'port', ''
        st.pop('Pending', None)
        st.pop('Owed', None)
        st['Booked'], st['BookedIce'] = 0, 0
        dest = next(i for i in sector.reach(st, st['Ship']['Span']) if i != st['At'])
        orig = rng.randint
        rng.randint = lambda a, b: 0 if a == 0 else orig(a, b)          # nobody walks up to a cabin
        try:
            travel.depart(st, dest)
        finally:
            rng.randint = orig
        line = next(l for l in st['Out'] if ' lifts from ' in l)
        thaw = st.get('Thaw', 0)
        if thaw:
            self.assertIn('%d sleeper' % thaw, line)
        else:
            self.assertNotIn('sleeper', line)

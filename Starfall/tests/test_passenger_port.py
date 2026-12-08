"""Gandor G11 s13 (12-07 19:37, BAD 12) with Shakespeare's lines (20:02): a fare only at the booked port; anywhere else they
stay aboard and the port screen says so; put ashore, no fare and that port's next list is one shorter; late at the right
port, half."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from starfall import captlog, game, rng, sector, travel  # noqa: E402
from test_sf39 import at, far  # noqa: E402


def neighbour_ports(st):
    here = sector.here(st)
    return [i for i in here.get('Links', []) if sector.get(st, i)['Pattern']]


def lift_to(st, target):
    st['Screen'], st['Sub'] = 'port', ''
    st['Out'] = []
    travel.depart(st, target)
    said = list(st['Out'])
    while st.get('Screen') not in ('port',) and st.get('Screen') != 'over':
        opts = game.options(st)
        if not opts:
            break
        game.command(st, opts[0][1])
        said += st['Out']
    st['Out'] = said


class Passenger(unittest.TestCase):
    def setUp(self):
        rng.init(7)

    def test_no_fare_at_the_wrong_port_and_they_stay_aboard(self):
        st = at('Anchorhold')
        ns = neighbour_ports(st)
        self.assertGreaterEqual(len(ns), 2)
        st['Booked'], st['BookedFor'] = 1, ns[0]
        st['Ship']['Crew'] = st['Ship']['Crew'][:1]
        marks = st['Marks']
        lift_to(st, ns[1])
        self.assertEqual(st['At'], ns[1])
        self.assertEqual(st.get('Booked'), 1)
        self.assertEqual(st.get('BookedFor'), ns[0])
        text = game.view(st)['Text']
        self.assertTrue(any('Your passenger is booked for %s. No fare here.' % sector.get(st, ns[0])['Name'] in t for t in text), text)
        self.assertIn('ashore', [c for _, c in game.options(st)])

    def test_put_ashore(self):
        st = at('Anchorhold')
        ns = neighbour_ports(st)
        here = st['At']
        st['Booked'], st['BookedFor'] = 2, far(st, 2) or ns[0]
        self.assertNotIn('ashore', [c for _, c in game.options(st)])   # Doc 12-08: booked here, not aboard yet
        st['BookedAboard'] = True
        game.command(st, 'ashore')
        self.assertFalse(st.get('Booked'))
        self.assertFalse(st.get('BookedFor'))
        self.assertEqual(st['ShortList'][here], 1)
        self.assertTrue(any('Nobody pays anybody' in l for l in st['Out']))
        self.assertNotIn('ashore', [c for _, c in game.options(st)])

    def test_late_at_the_right_port_pays_half(self):
        st = at('Anchorhold')
        ns = neighbour_ports(st)
        st['Ship']['Crew'] = st['Ship']['Crew'][:1]
        st['Booked'], st['BookedFor'], st['BookedLate'] = 1, ns[0], True
        lift_to(st, ns[0])
        self.assertTrue(any('You were paid for the days you kept' in l for l in st['Out']), st['Out'])
        self.assertFalse(st.get('Booked'))


if __name__ == '__main__':
    unittest.main()

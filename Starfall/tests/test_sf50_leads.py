"""SF-50 (Gandor desk 12-09): the Varn and Sarai chains put their place in the captain's log until the place's scene plays."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import captlog, game  # noqa: E402


def fresh():
    st = game.new_game(5)
    game.launch(st, 'Marigold')
    return st


def lead(st, word):
    return [x for x in captlog.leads(st) if word in x[0]]


class ChainLeads(unittest.TestCase):
    def test_varn_points_at_redoubt_until_the_yard(self):
        st = fresh()
        self.assertFalse(lead(st, 'Redoubt'))
        st['Flags'].append('chain-varn')
        l = lead(st, 'Redoubt')
        self.assertEqual(len(l), 1)
        self.assertEqual(l[0][1], captlog._by_name(st, 'Redoubt'))
        self.assertIsNotNone(l[0][1])
        st['Flags'].append('pat-v2')
        self.assertFalse(lead(st, 'Redoubt'))

    def test_sarai_points_at_sorrow_until_it_is_counted(self):
        st = fresh()
        st['Flags'].append('chain-sarai')
        l = lead(st, 'Sorrow')
        self.assertEqual(len(l), 1)
        self.assertIsNotNone(l[0][1])
        st['Flags'].append('pat-s2')
        self.assertFalse(lead(st, 'Sorrow'))

    def test_the_leads_show_in_the_log(self):
        st = fresh()
        st['Flags'] += ['chain-varn', 'chain-sarai']
        titles = [e[1] for e in captlog.entries(st) if e[0] == 'LEADS']
        self.assertTrue(any('Redoubt' in t for t in titles) and any('Sorrow' in t for t in titles))


if __name__ == '__main__':
    unittest.main()

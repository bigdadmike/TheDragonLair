"""GB1 started (Gandor GM-GOLDBOX 17:13; Shakespeare's journal-entries-place-scenes.md), built by NetRunner: the first time
she comes down at one of the ten places, its numbered entry is written; she can read them all again."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import game, journal, sector, travel  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


def land_at(st, name):
    st['At'] = next(s['Id'] for s in st['Sector']['Systems'] if s['Name'] == name)
    st['Out'] = []
    travel.land(st)


class Journal(unittest.TestCase):
    def test_ten_entries_in_shakespeares_words(self):
        e = journal.data()
        self.assertEqual([x['N'] for x in e], list(range(1, 11)))
        self.assertTrue(e[3]['Text'].startswith('Graduation day.'))

    def test_written_once_on_first_landing(self):
        st = game.load(FIX)
        st.pop('Pending', None)
        land_at(st, 'Kettle')
        self.assertIn(2, journal.written(st))
        self.assertTrue(any(l.startswith('JOURNAL 2 is in your log') for l in st['Out']))
        land_at(st, 'Kettle')
        self.assertFalse(any(l.startswith('JOURNAL 2') for l in st['Out']), 'once')
        self.assertEqual(journal.written(st), [2])

    def test_the_shoal_and_the_orrery_match_without_the(self):
        st = game.load(FIX)
        for name, n in (('the Shoal', 6), ('Orrery', 5)):
            sys_ = next((s for s in st['Sector']['Systems'] if s['Name'] == name), None)
            if sys_ is not None:
                self.assertEqual(journal.entry_for(sys_)['N'], n)

    def test_read_it_again_in_port(self):
        st = game.load(FIX)
        st.pop('Pending', None)
        land_at(st, 'Hollowell')                 # not one of the tutorial's ports (Kettle has its own scenes)
        st['Screen'], st['Sub'] = 'port', ''
        self.assertIn('sub:journal', [c for _, c in game.options(st)])
        game.command(st, 'sub:journal')
        text = game.view(st)['Text']
        self.assertIn('JOURNAL 1, HOLLOWELL.', text)
        self.assertTrue(any('1 of 10 written' in l for l in text))

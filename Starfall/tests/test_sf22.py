"""SF-22: Shakespeare's Act II beat 3, the old lien (data/modules/lien.json)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import game, quirks  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


def at(st, name):
    st['At'] = next(s['Id'] for s in st['Sector']['Systems'] if s['Name'] == name)


def fresh(day=90, where='Ostrel Hub'):
    st = game.load(FIX)
    st['Out'] = []
    st['Day'] = day
    st['Ship']['Quirks'] = ['q20']
    at(st, where)
    st['Screen'], st['Sub'] = 'port', ''
    return st


class OldLien(unittest.TestCase):
    def test_fires_once_at_a_hub_from_day_84(self):
        st = fresh(day=80)
        self.assertIsNone(game._lien_fire(st))
        st['Day'] = 84
        self.assertEqual(game._lien_fire(st), 'lien:lien-1')
        self.assertIsNone(game._lien_fire(st))

    def test_not_without_the_quirk_or_the_flag(self):
        st = fresh()
        st['Ship']['Quirks'] = []
        self.assertIsNone(game._lien_fire(st))
        st['Flags'].append('old-lien-known')
        self.assertEqual(game._lien_fire(st), 'lien:lien-1')

    def test_the_copy_to_the_charter_then_anchorhold_on_a_later_day(self):
        st = fresh(where='Anchorhold')
        game.scene_start(st, game._lien_fire(st))
        self.assertEqual(st['Scene']['Id'], 'lien-1')
        game.command(st, 'pick:1')                  # "What claim?"
        self.assertEqual(st['Scene']['Id'], 'lien-2')
        marks = st['Marks']
        game.command(st, 'pick:1')                  # a copy to the Charter
        self.assertIn('lien-to-charter', st['Flags'])
        self.assertEqual(st['Marks'], marks - 200)
        self.assertIsNone(game._lien_fire(st))      # not the same day
        st['Day'] += 1
        self.assertEqual(game._lien_fire(st), 'lien:lien-4')

    def test_the_ship_reads_it(self):
        st = fresh()
        game.scene_start(st, 'lien:lien-3')
        game.command(st, 'pick:1')
        self.assertIn('ship-knows-the-years', st['Flags'])
        self.assertTrue(any('Seven days. It was seven days.' in l for l in st['Out']))
        self.assertFalse(any('{ship}' in l for l in st['Out']))

    def test_the_marigold_shows_her_lien_and_a_yard_never_gives_it(self):
        self.assertIn('An Old Lien', '\n'.join(quirks.lines({'Quirks': ['q20']})))
        from starfall import ship
        for _ in range(40):
            sh = ship.new_ship('tern', 'T', 0, 0)
            sh['Quirks'] = []
            self.assertNotEqual(quirks.used(sh)[0]['Tag'], 'old-lien')


if __name__ == '__main__':
    unittest.main()

"""0.4.14: each class has something of its own in its hand. The name only: the dice, the bonus and the chances are what they were."""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from clearance import sheet              # noqa: E402
from clearance import world as W         # noqa: E402
from test_0412_in_a_fight_too import fight  # noqa: E402


class InHand(unittest.TestCase):
    def test_every_class_has_its_own_and_the_dice_are_the_same(self):
        names = [c['Name'] for c in sheet.book()['Classes']]
        self.assertEqual(sorted(sheet.IN_HAND), sorted(names))
        self.assertEqual(len(set(sheet.IN_HAND.values())), 8)
        for n in names:
            v = sheet.make('A B', n)
            self.assertEqual(v['weapon'], {'name': sheet.IN_HAND[n], 'dmg': [1, 8 if n in ('Hygienist', 'Safety Steward') else 6]})

    def test_it_is_said_on_the_card(self):
        w = fight('Caterer')
        c = next(c for c in w.card_options() if c['cmd'].startswith('fight hit'))
        self.assertIn('the good ladle', c['detail'])

    def test_an_older_save(self):
        w = fight('Archivist')
        j = json.loads(json.dumps(w.to_json()))
        for v in j['team']:
            v['weapon']['name'] = 'a regulation baton' if v['weapon']['dmg'][1] == 8 else 'a heavy clipboard'
        self.assertEqual([v['weapon'] for v in W.World.from_json(j).team], [v['weapon'] for v in w.team])
        j['team'][0]['weapon']['name'] = 'test baton'
        self.assertEqual(W.World.from_json(j).team[0]['weapon']['name'], 'test baton')


if __name__ == '__main__':
    unittest.main()

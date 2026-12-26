"""0.4.9: a blow is told, the last page remembers, nobody frowns at the retired, and a card counts who is standing."""
import json, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from clearance import sheet
from clearance.world import data
from test_048_a_smile_rolls_again import boot


class Lines(unittest.TestCase):
    def test_every_hit_and_miss_has_a_line_and_none_twice_running(self):
        w = boot(3)
        w.goto('s4')
        L, got = data('fight'), []
        for n in range(12):
            w.dice.forced = [2]
            out = w._fight_act('hit 0') if w._hero() else w._foes_turn()
            if not w.fight:
                break
            got += [x for x in out if x.startswith(' ')]
        self.assertTrue(got)
        for a, b in zip(got, got[1:]):
            self.assertNotEqual(a, b)
        for kind in ('Hit', 'Best', 'Miss', 'FoeMiss'):
            for n in range(len(L[kind])):
                w.fight = {'said': {kind: n}}
                t = w._blow(kind, 'Ida Brisket', 'the press', 'a regulation baton')
                self.assertNotIn('{', t)
                self.assertNotIn('a regulation baton', t)
                self.assertTrue(t.startswith(' ') and t[1].isupper() or t[1] == '"', t)

    def test_the_queue_knows_your_quirk(self):
        for q in sheet.book()['Quirks']:
            w = boot(1)
            w.goto('s3')
            w.team[0]['quirk'] = q['Name']
            out = w.act('pick quirk')
            self.assertNotIn('Somehow you are at the front.', out)
            self.assertIn('stamped', w.flags)

    def test_the_debrief_has_three_answers_before_it_has_one_twice(self):
        w = boot(1)
        L = ['a', 'b', 'c']
        for _ in range(5):
            self.assertEqual({w._not_again('x', L) for _ in L}, set(L))

    def test_a_frown_for_everybody_is_one_line_and_not_for_the_retired(self):
        w = boot(1)
        w.team[2]['retired'] = True
        out = w._frown_all(1, 'a reason')
        self.assertEqual(len(out), 1)
        self.assertNotIn(w.team[2]['name'].split(' ')[0], out[0])
        self.assertEqual(w.team[2]['frowns'], 0)

    def test_what_you_did_is_read_out_in_order(self):
        w = boot(1)
        w.flags |= {'thrupp', 'asked-41'}
        w.next_mission()
        w.flags.add('string-fixed')
        self.assertEqual(w.did(), ['asking how many levels there are', "being somebody's luggage", 'making a string longer'])

    def test_a_round_counts_who_is_standing(self):
        w = boot(1)
        for down, words in ((0, 'All 4 of you: Full. 2 or 3: Half.'), (1, 'All 3 of you: Full. 2: Half.'), (2, 'All 2 of you: Full. 1: Half.')):
            w = boot(1)
            w.goto('s2')
            for v in w.team[1:1 + down]:
                v['down'] = True
            self.assertIn(words, next(c['detail'] for c in w.card_options() if c['cmd'] == 'pick stair'))


if __name__ == '__main__':
    unittest.main()

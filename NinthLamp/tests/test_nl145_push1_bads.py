"""NL-145 (NetRunner 12-15 push 1): Gandor's 10:17/10:19 BADs 5, 7, 8, 11, 13 and Dexter's 10:20 in01 lamp."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ninthlamp import world  # noqa: E402


class Push1(unittest.TestCase):
    def test_items_by_their_names(self):
        w = world.World(chapter='ch02', seed=3)
        self.assertEqual(w._effects(['GIVE constance-note']), ["You have Constance's note."])
        self.assertEqual(w._effects(['GIVE the-receivers-slate']), ["You have the Receiver's slate."])
        self.assertEqual(w._effects(['GIVE the-scale']), ['You have the Scale.'])

    def test_the_price_window_shows_no_label(self):
        w = world.World(chapter='ch04', seed=3)
        for c in w.thread_choices(w.party[0]):
            self.assertFalse(c['Text'].startswith(('person:', 'place:', 'promise:')), c['Text'])

    def test_two_dark_lines_at_most_and_never_the_same_family_twice(self):
        w = world.World(chapter='ch02', seed=3)
        w.dark_since_scene, said = 0, []
        for _ in range(6):
            w.since_send = 99
            w.m = lambda *a: {'Dark': {'SendsOneIn': 1}}
            w.lamp_light = lambda x, y: False
            w._post_lit = lambda x, y: False
            w.dark_on = True
            said += w._dark_step()
        self.assertEqual(len(said), 2)
        self.assertFalse(said[0].startswith('The dark sends') and said[1].startswith('The dark sends'))

    def test_relit_counts_every_lamp_lit(self):
        w = world.World.__new__(world.World)
        w.flags = ['count=12404,12420,40,62', 'reckoning=62', 'ending-relit']
        self.assertEqual(w.count_line(), 'THE COUNT: LIVING 12,404. OWED DEAD 12,420. LAMPS STILL LIT 62 of 62.')

    def test_the_ninth_goes_out_in_interlude_one(self):
        w = world.World(chapter='in01', seed=3)
        lamp = w.data['Maps']['aldersford']['Lamps'][0]
        self.assertTrue(w.lamp_lit(lamp))
        w.played.append('in01:s03')
        self.assertFalse(w.lamp_lit(lamp))

    def test_a_fight_block_can_name_its_own_dead(self):
        from ninthlamp import fight
        text = "## FIGHT weir\n\n    Foes named: a drowned ferryman; a girl with a basket; the miller's boy\n    Rows:\n"
        self.assertEqual(fight.parse_foes(text, 'weir'), ['a drowned ferryman', 'a girl with a basket', "the miller's boy"])
        self.assertIsNone(fight.parse_foes('## FIGHT weir\n    Rows:\n', 'weir'))
        rows = ['~~~~~~~', '~E~~~E~', '~.....~', '~.###.~', 'P.....~', 'P~~~~E~', '~~~~~~~']
        w = world.World(chapter='ch02', seed=3)
        f = fight.Fight(w.party, rows, owed=['a drowned ferryman', 'a girl with a basket', "the miller's boy"])
        names = sorted(t['Name'] for t in f.b.tokens.values() if t['Side'] == 'foe')
        self.assertEqual(names, sorted(['a drowned ferryman', 'a girl with a basket', "the miller's boy"]))
        self.assertEqual(f.fourth_name, 'a fourth, out of the dark')


if __name__ == '__main__':
    unittest.main()

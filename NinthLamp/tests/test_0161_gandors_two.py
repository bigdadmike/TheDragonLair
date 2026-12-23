"""0.16.1 (Gandor 12-23 02:29): on Story-heavy the foes keep their old hit points, and the shelves of chapter 12 end when all four stand right."""
import unittest

from ninthlamp import fight as F, party, rules, world
from ninthlamp.world import World


def shelves(style='thick'):
    rules.STYLE = style
    w = World(seed=4, chapter='ch12', heroes=party.ready_party(11), style=style)
    return F.ShelvesFight(w.party, F.parse_rows(world._load('ch12-the-ninth-lamp.md'), 'the-arrears'))


class GandorsTwo(unittest.TestCase):
    def tearDown(self):
        rules.STYLE = 'thick'

    def test_story_keeps_the_old_hit_points(self):
        kinds = [v for v in vars(F).values() if isinstance(v, dict) and 'Was' in v]
        self.assertGreaterEqual(len(kinds), 12)
        for k in kinds:
            self.assertLess(k['Was'], k['Hp'])
            for style, want in (('story', k['Was']), ('thick', k['Hp']), ('master', k['Hp'])):
                rules.STYLE = style
                self.assertEqual(F.full(k), int(round(want * F.late(k)[0])))         # 0.18.1: and from chapter 5 on, more

    def test_the_dead_on_the_slope(self):
        for style, want in (('story', 20), ('thick', 42), ('master', 36)):
            f = shelves(style)
            self.assertEqual({f.tok(k)['Max'] for k in f.standing('foe')}, {want})

    def test_four_in_the_right_places(self):
        f = shelves()
        for k, (x, y) in zip(f.standing('party'), ((1, 3), (5, 3), (1, 5), (5, 5))):
            if f.b.at(x, y):
                f.b.tokens.pop(f.b.at(x, y)) if f.tok(f.b.at(x, y))['Side'] == 'foe' else None
            f.tok(k)['X'], f.tok(k)['Y'] = x, y
        self.assertEqual(f.alone(), [])
        f.turn = f.order.index(f.standing('party')[0])
        f.end_turn()
        self.assertEqual((f.over, f.shelves_up()), ('held', 12))
        self.assertIn('somebody beside every shelf', f.quiet)

    def test_one_shelf_alone_and_it_goes_on(self):
        f = shelves()
        for k, (x, y) in zip(f.standing('party'), ((1, 3), (5, 3), (1, 5), (4, 5))):
            f.tok(k)['X'], f.tok(k)['Y'] = x, y
        self.assertTrue(f.alone())
        f.turn = f.order.index(f.standing('party')[0])
        f.end_turn()
        self.assertFalse(f.over)

    def test_too_few_left_standing_is_not_an_end(self):
        f = shelves()
        for p in list(f.shelves)[:6]:
            f.shelves[p] = False
        for k, (x, y) in zip(f.standing('party'), ((1, 3), (5, 3), (1, 5), (5, 5))):
            f.tok(k)['X'], f.tok(k)['Y'] = x, y
        f.turn = f.order.index(f.standing('party')[0])
        f.end_turn()
        self.assertNotEqual(f.over, 'held')

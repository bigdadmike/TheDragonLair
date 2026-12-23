"""NL-80 (Gandor desk 12-09): interlude 4 (the Receiver) and chapter 6 "The Tithe Fleet" (Shakespeare's scribe files, Gandor K16)."""
import itertools
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'tests'))
from ninthlamp import world, party, fight as fight_mod  # noqa: E402
from test_ch04 import play  # noqa: E402


def fleet(flags=(), items=(), seed=5):
    w = world.World(chapter='ch06', seed=seed, heroes=party.ready_party(4))
    w.flags += list(flags)
    w.items += list(items)
    return w


def deck(flags=(), seed=1):
    w = fleet(flags, seed=seed)
    rows = fight_mod.parse_rows(world._load('ch06-the-ninth-lamp.md'), 'patience-deck')
    ladder = w.party[-1]['Name'] if 'patience-ladder' in flags else None
    return fight_mod.DeckFight(w.party, rows, first='fight-first-turn' in flags, ladder=ladder, allies='company-at-sea' in flags), w


class InterludeFour(unittest.TestCase):
    def test_five_hands_on_to_the_interlude_then_six(self):
        self.assertEqual(world.World(chapter='ch05', seed=3).next_chapter_id(), 'in04')
        self.assertEqual(world.World(chapter='in04', seed=3).next_chapter_id(), 'ch06')

    def test_every_path_ends_with_one_iverson_fact(self):
        for a, b in itertools.product(range(2), range(3)):
            w = world.World(chapter='in04', seed=5)
            play(w, {'in04:s03': a, 'in04:s04': b})
            self.assertTrue(w.over, (a, b))
            self.assertEqual(len([f for f in ('iverson-wrapped', 'iverson-knocked', 'iverson-refused') if f in w.flags]), 1, w.flags)


class ChapterSix(unittest.TestCase):
    def test_the_chapter_plays_to_its_end_on_every_first_reply(self):
        for seed in range(6):
            w = fleet(['iverson-knocked', 'iverson-wrapped', 'iverson-refused'][seed % 3:seed % 3 + 1], seed=seed)
            out, seen = play(w, plan='fight', steps=3000)
            self.assertTrue(w.over, (seed, seen[-3:]))
            self.assertIn('ch06:s07', seen)

    def test_the_tithe_moves_the_count_and_the_rod_halves_it(self):
        w = fleet(['count=12404,10000,46,62'])
        w._effects(['COUNT-SET tithe'])
        self.assertEqual(w.count()[1], 10200)
        w.scene = {'Hero': w.party[1]['Name']}
        w._effects(['GIVE the-counting-rod', 'YEARS-GIVEN 1', 'COUNT-SET tithe-halved'])
        self.assertEqual(w.count()[1], 10100)
        v = fleet(['count=12404,10000,46,62'])
        v._effects(['COUNT-SET tithe-halved'])                  # not watched: half the tithe is still taken
        self.assertEqual(v.count()[1], 10100)
        self.assertEqual(w.party[1].get('YearsGiven'), 1)
        self.assertIn('the-counting-rod', w.items)


class TheDeck(unittest.TestCase):
    def test_four_sailors_two_now_two_from_below(self):
        f, w = deck()
        self.assertEqual(len(f.standing('foe')), 2)
        self.assertEqual(f.tok('a drowned sailor')['Hp'], 64)       # 0.18.1: 46 in 0.16.0, 36 before the class abilities
        while f.round < 2 and not f.over:
            w.fight = f
            w.auto('fight') if f.hero_turn() else None
        self.assertTrue(f.over or len([k for k in f.b.tokens if 'drowned' in k]) == 4)

    def test_the_lamp_is_ordinary(self):
        f, w = deck()
        self.assertTrue(f.lamp_lit)
        self.assertFalse(f.can_light())
        self.assertTrue(f.lit(f.lamp[0], f.lamp[1] + 2))
        self.assertFalse(f.walkable(0, 3))                      # the sea

    def test_the_ladder_hero_comes_up_in_round_two(self):
        f, w = deck(['patience-ladder'])
        late = w.party[-1]['Name']
        self.assertTrue(f.tok(late)['Down'])
        w.fight = f
        for _ in range(200):
            if f.over or f.round >= 2:
                break
            w.auto('fight')
        if not f.over:
            self.assertFalse(f.tok(late).get('Climbing'))

    def test_over_the_side(self):
        f, w = deck()
        k = w.party[0]['Name']
        t = f.tok(k)
        t['X'], t['Y'], t['Hp'], t['Down'] = 2, 3, 0, True
        f._check_end()
        self.assertIn(k, f.overboard)

    def test_the_door_wins(self):
        f, w = deck()
        spots = [(2, 1), (4, 1), (2, 2), (4, 2)]
        for h, (x, y) in zip(w.party, spots):
            f.tok(h['Name'])['X'], f.tok(h['Name'])['Y'] = x, y
        for k in f.standing('foe'):
            f.tok(k)['X'], f.tok(k)['Y'] = 3, 5
        f._round_end()
        self.assertIsNone(f.over)                               # not in round 1: the crew from below are not up yet
        f.round = 2
        f._round_end()
        self.assertEqual(f.over, 'door')

    def test_both_plans_finish(self):
        for plan in ('lamp', 'fight'):
            for seed in range(5):
                f, w = deck(seed=seed)
                w.fight = f
                w.scene = {'Stage': 'fight', 'Deck': True, 'Id': 'ch06:s07'}
                for _ in range(600):
                    if f.over:
                        break
                    w.auto(plan)
                self.assertIn(f.over, ('won', 'door', 'lost'), (plan, seed))


if __name__ == '__main__':
    unittest.main()

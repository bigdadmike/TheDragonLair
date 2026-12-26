"""P-1: the house start, three Parts, every screen offers something, every seed finishes."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from phoenix import game  # noqa: E402


def bot(seed, own=False, pick=0, style='thick'):
    st = game.new_game(seed)
    seen, n = [], 0
    while st['Screen'] != 'end' and n < 1500:          # PX-43: P-2's first sitting plays on after Part 3
        n += 1
        seen.append(st['Screen'])
        o = game.options(st)
        assert o, st['Screen']
        if st['Screen'] == 'style':
            game.act(st, 'style:' + style)
        elif st['Screen'] == 'dice':
            game.act(st, 'dice:' + ('own' if own else 'game'))
        elif st['Screen'] == 'roll':
            game.act(st, 'typed:%d' % (11 + seed % 9))
        elif st['Screen'] in ('own', 'grow'):                                  # 0.8.2: the pages of your own crew: the way on is the first
            game.act(st, o[0][1])
        else:
            game.act(st, o[min(pick, len(o) - 1)][1])
    return st, seen, n


class TheHouseStart(unittest.TestCase):
    def test_cold_open_then_welcome_style_dice_crew(self):
        st, seen, n = bot(1)
        order = []
        for s in seen:
            if s not in order:
                order.append(s)
        self.assertEqual(order[:5], ['cut', 'welcome', 'style', 'dice', 'crew'])

    def test_every_seed_finishes(self):
        for seed in range(40):
            for own in (False, True):
                st, seen, n = bot(seed, own, pick=seed % 3)
                self.assertEqual(st['Screen'], 'end', (seed, own, seen[-5:]))
                self.assertLess(n, 500)

    def test_everyone_chooses_their_check(self):
        st = game.new_game(2)
        for c in ('cut:skip', 'go:style', 'style:thick', 'dice:game', 'crew:iconic', 'cut:skip', 'app:quiet'):
            game.act(st, c)
        names = set()
        while st['Screen'] == 'assign':
            o = game.options(st)
            names.add(o[0][1].split(':')[1].split('|')[0])
            game.act(st, o[0][1])
        self.assertEqual(len(names), 4)
        self.assertEqual(st['Screen'], 'outcome')
        self.assertIn(st['Tier'], game.TIERS)

    def test_tiers(self):
        self.assertEqual([game.tier_of(k, 4) for k in (4, 3, 2, 1, 0)], ['all', 'allbutone', 'half', 'fewer', 'fewer'])

    def test_memories_keep_the_cutscenes(self):
        st, seen, n = bot(3)
        self.assertTrue({'cs0', 'cs1', 'cs2', 'cs4'} <= set(st['Memories']))
        self.assertTrue(any('Project Abyss' in j for j in st['Journal']))


if __name__ == '__main__':
    unittest.main()


class HelpAndTwenty(unittest.TestCase):
    """Gandor's P-1 table: one Help a round (advantage, the helper's slot shares the roll); a natural 20 counts two."""
    def start(self):
        st = game.new_game(4)
        for c in ('cut:skip', 'go:style', 'style:thick', 'dice:game', 'crew:iconic', 'cut:skip', 'app:quiet'):
            game.act(st, c)
        return st

    def test_one_help_a_round(self):
        st = self.start()
        helps = [c for _, c in game.options(st) if c.startswith('help:')]
        self.assertTrue(helps)
        game.act(st, helps[0])
        self.assertFalse([c for _, c in game.options(st) if c.startswith('help:')])
        while st['Screen'] == 'assign':
            game.act(st, game.options(st)[0][1])
        self.assertEqual(len(st['Rolls']), 4)

    def test_a_natural_twenty_counts_two(self):
        st = self.start()
        st['OwnDice'] = True
        for face in (20, 1, 1, 1):
            game.act(st, game.options(st)[0][1])
            game.act(st, 'typed:%d' % face)
        self.assertEqual(st['Tier'], 'half')


class PerApproach(unittest.TestCase):
    def test_deception_only_for_face_in_part_two(self):
        st = game.new_game(5)
        for c in ('cut:skip', 'go:style', 'style:thick', 'dice:game', 'crew:iconic', 'cut:skip'):
            game.act(st, c)
        st['Part'] = 1
        game.goto(st, 'part')
        game.act(st, 'app:quiet')
        self.assertFalse([c for _, c in game.options(st) if c.endswith('|Deception')])
        game.goto(st, 'part')
        game.act(st, 'app:face')
        self.assertTrue([c for _, c in game.options(st) if c.endswith('|Deception')])

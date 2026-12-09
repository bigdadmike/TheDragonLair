"""Gandor's P-1 gate (12-08 16:47), BAD 1-4: each one held by a test. NetRunner, PX-03."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from phoenix import dice, game, rules  # noqa: E402


def to_round(style='thick', own=True, seed=4):
    st = game.new_game(seed)
    for c in ('cut:skip', 'go:style', 'style:' + style, 'dice:' + ('own' if own else 'game'), 'crew:iconic', 'cut:skip', 'app:quiet'):
        game.act(st, c)
    return st


def round_with(faces, style='thick'):
    st = to_round(style)
    for face in faces:
        game.act(st, [c for _, c in game.options(st) if c.startswith('pick:')][0])
        game.act(st, 'typed:%d' % face)
    return st


class Bad1EveryoneOnlyWhenEveryone(unittest.TestCase):
    def test_a_twenty_and_a_miss_is_four_of_four_counts_twice(self):
        st = round_with((20, 20, 20, 1))
        line = [x for x in st['Out'] if x.startswith('THE ROUND')][-1]
        self.assertEqual(line, 'THE ROUND: 4 of 4 (a natural 20 counts twice).')
        self.assertEqual(st['Tier'], 'all')

    def test_twenty_lifts_a_tier_and_says_why(self):
        st = round_with((20, 18, 1, 1))
        line = [x for x in st['Out'] if x.startswith('THE ROUND')][-1]
        self.assertEqual(line, 'THE ROUND: 3 of 4 (a natural 20 counts twice). All but one.')

    def test_all_made_it_is_everyone(self):
        st = round_with((19, 19, 19, 19))
        self.assertEqual([x for x in st['Out'] if x.startswith('THE ROUND')][-1], 'THE ROUND: 4 of 4. Everyone.')


class MaxDice(object):
    def __enter__(self):
        self.d = dice.d
        dice.d = lambda sides: sides
        return self

    def __exit__(self, *a):
        dice.d = self.d


class Bad2NaturalTwentyDoubles(unittest.TestCase):
    def test_crew_twenty_doubles_the_dice(self):
        st = to_round()
        target = {'Name': 'a test dummy', 'Ac': 30}
        with MaxDice():
            dmg, faces = game.hit(st, 'Marcus', target, 0, [1, 8, 3], 'a cut')
        self.assertEqual(dmg, 8 + 8 + 3)
        self.assertEqual(faces, [8, 8])
        self.assertIn('  A natural 20: the damage dice are doubled.', st['Out'])
        self.assertEqual(game.crit_spec(st, [1, 8, 0]), [2, 8, 0])      # Breach Edge and Exploit double too (the sim)
        st['Crit'] = False
        self.assertEqual(game.crit_spec(st, [1, 8, 0]), [1, 8, 0])

    def test_foe_twenty_doubles_the_damage(self):
        st = to_round(own=False)
        n = 0
        while st['Screen'] != 'fight' and n < 400:
            n += 1
            game.act(st, game.options(st)[0][1])
        self.assertEqual(st['Screen'], 'fight')
        foe = game.standing_foes(st)[0]
        for f in game.standing_foes(st)[1:]:
            f['Hp'] = 0
        spec = foe['Dmg']
        with MaxDice():
            game.foes_act(st)
        want = 2 * (spec[0] * spec[1] + spec[2])
        self.assertIn('  A natural 20: %d damage, doubled.' % want, st['Out'])


class Bad3HelpSaysItsOdds(unittest.TestCase):
    def test_help_button_has_p_and_q(self):
        st = to_round(own=False)
        words = [w for w, c in game.options(st) if c.startswith('help:')]
        self.assertTrue(words)
        import re
        m = re.search(r'Help ([^.]+)\. \(\1 rolls with advantage: (\d+)% to make it, up from (\d+)%\.\)', words[0])
        self.assertTrue(m, words[0])
        self.assertGreater(int(m.group(2)), int(m.group(3)))

    def test_master_help_shows_no_odds(self):
        st = to_round('master', own=False)
        words = [w for w, c in game.options(st) if c.startswith('help:')]
        self.assertTrue(words)
        self.assertNotIn('%', ''.join(words))


class Bad4MasterIsDcPlusTwo(unittest.TestCase):
    def test_master_dc(self):
        p = game.data('parts')['Parts'][0]
        st = to_round('master')
        self.assertEqual(game.dc_of(st, p), p['Dc'] + 2)
        self.assertEqual(game.dc_of(st, p) - p['Dc'], rules.DIFFICULTY['master']['dc'])
        st['Style'] = 'thick'
        self.assertEqual(game.dc_of(st, p), p['Dc'])


if __name__ == '__main__':
    unittest.main()


class HelpAfterLines(unittest.TestCase):
    def test_after_line_is_said(self):
        st = to_round()
        h = [c for _, c in game.options(st) if c.startswith('help:')][0]
        by, to = h[5:].split('|')
        game.act(st, h)
        said = []
        while st['Screen'] in ('assign', 'roll'):
            o = game.options(st)
            if st['Screen'] == 'roll':
                game.act(st, 'typed:19')
            else:
                game.act(st, o[0][1])
            said += st['Out']
        self.assertIn("  %s steadies %s's hand. It is enough." % (by, to), said)

"""The fight in Altered Horizon (Gandor RULING H3 s3; NetRunner 12-07). Rules in words: altered/fight.py's header."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from altered import career, dice, fight, game, rng  # noqa: E402


def person(seed=7, style='thick', edge='enforcer', root='street'):
    c = career.new(seed)
    for v in ['go', style, 'game', 'Nix', root, 'keep', edge]:
        assert career.answer(c, v), v
    return c


def city(seed=7, danger=2, **kw):
    st = game.new(person(seed, **kw))
    game.here(st)['Danger'] = danger
    game.here(st)['Mood'] = 'booming'
    return st


def best(st):
    """The careful fighter: the best odds of the three dealt."""
    import re
    o = [(t, c) for t, c in game.options(st) if not c.startswith('fight:off')]
    return max(o, key=lambda tc: int(re.search(r'(\d+)%', tc[0]).group(1)))[1]


class TheNumbers(unittest.TestCase):
    def test_threat(self):
        self.assertEqual([fight.threat_for(t) for t in (1, 2, 3, 4, 5)], [2, 3, 3, 4, 4])          # 2 + half the tier
        self.assertEqual([fight.threat_for(2, n) for n in (1, 2, 3, 4)], [3, 3, 4, 4])            # +1 for each two after the first

    def test_three_ways_dealt_from_six_and_the_dc(self):
        st = city(7, danger=4)
        fight.start(st, 'the Dock Unions', 4, 'Boxed in.')
        f = st['Fight']
        self.assertEqual((f['Threat'], len(f['Dealt']), fight.dc(st)), (4, 3, 14))
        self.assertTrue(all(w in fight.WAYS or tuple(w) in fight.WAYS for w in map(tuple, f['Dealt'])))
        self.assertEqual(len({w for w, _ in f['Dealt']}), 3)
        st['C']['Style'] = 'master'
        self.assertEqual(fight.dc(st), 15)


class ARound(unittest.TestCase):
    def setUp(self):
        self.st = city(7)
        fight.start(self.st, game.here(self.st)['Power'], 2, 'Boxed in.')
        self.power = game.here(self.st)['Power']

    def test_only_the_fight_while_it_is_on_and_odds_on_every_button(self):
        st = self.st
        o = game.options(st)
        self.assertEqual(len(o), 5)                                      # three ways and two ways to break off
        self.assertTrue(all(c.startswith('fight:') for _, c in o))
        for t, _ in o:
            self.assertRegex(t, r'\d+%')
        self.assertEqual(game.command(st, 'board'), [])
        self.assertTrue(fight.on(st))

    def test_a_pass_takes_a_threat_and_a_miss_is_a_hurt(self):
        st = self.st
        cmd = game.options(st)[0][1]
        self.assertEqual(game.needs_roll(st, cmd)['Dc'], 12)
        st['Own'].append(20)
        out = game.command(st, cmd)
        self.assertTrue(any(dice.is_roll(l) for l in out))
        self.assertEqual((st['Fight']['Threat'], st['Hurt'], st['Fight']['Round']), (2, 0, 2))
        st['Own'].append(1)
        game.command(st, game.options(st)[0][1])
        self.assertEqual((st['Fight']['Threat'], st['Hurt']), (2, 1))

    def test_won_and_they_remember(self):
        st = self.st
        for _ in range(3):
            st['Own'].append(20)
            game.command(st, game.options(st)[0][1])
        self.assertFalse(fight.on(st))
        self.assertEqual((st['Heat'][self.power], st['Screen']), (fight.WON_HEAT, 'district'))
        self.assertIn('won', st['Journal'][-1])

    def test_break_off(self):
        st = self.st
        st['Own'].append(1)
        game.command(st, 'fight:off:run')                                # a miss: a hurt, and it goes on
        self.assertTrue(fight.on(st))
        self.assertEqual(st['Hurt'], 1)
        st['Own'].append(20)
        game.command(st, 'fight:off:vanish')
        self.assertFalse(fight.on(st))
        self.assertEqual(st['Heat'][self.power], fight.OFF_HEAT)

    def test_lost_to_a_power_is_the_cell_never_death(self):
        st = self.st
        st['Creds'] = 400
        night = st['Night']
        for _ in range(3):
            st['Own'].append(1)
            game.command(st, game.options(st)[0][1])
        self.assertFalse(fight.on(st))
        self.assertIsNone(st['Over'])
        self.assertEqual((st['Creds'], st['Heat'][self.power], st['Night']), (320, 4, night + 1))       # H1 15: the cell takes a fifth of 400, not half
        self.assertLess(st['Hurt'], game.HURT_MAX)                       # the cell, not the clinic as well

    def test_the_mat_gets_plain_data(self):
        st = self.st
        st['Own'].append(20)
        game.command(st, game.options(st)[0][1])
        m = fight.mat(st)
        self.assertEqual((m['threat'], m['start'], len(m['dealt']), m['people'][0]['Result']), (2, 3, 3, 'pass'))
        self.assertEqual(sorted(m['people'][0]), ['Hurt', 'HurtMax', 'Look', 'Name', 'Result', 'Way'])
        for way, label in m['dealt']:
            self.assertRegex(label, '^%s \\d+%%$' % way.capitalize())          # Dexter 17:24: the card says the way


class TheSweep(unittest.TestCase):
    def test_a_failed_sweep_when_hunted_is_a_fight(self):
        hit = 0
        for seed in range(1, 60):
            st = city(seed)
            st['Heat'][game.here(st)['Power']] = 9                       # hunted
            game.command(st, 'street')                                   # a watch passes: a sweep
            if fight.on(st):
                hit += 1
                self.assertEqual(st['Screen'], 'fight')
                self.assertEqual(st['Fight']['Threat'], fight.threat_for(game.tier(st)))
                n = 0
                while fight.on(st) and n < 40:
                    n += 1
                    game.command(st, best(st))
                self.assertFalse(fight.on(st), seed)
        self.assertGreater(hit, 5)


if __name__ == '__main__':
    unittest.main()

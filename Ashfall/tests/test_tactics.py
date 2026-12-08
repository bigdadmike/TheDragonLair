"""NetRunner (2026-12-02): Ashfall GM-DESIGN s21.2 (Gandor 16:03), the fight's tactics: cover among ruins or rocks (+2 AC
until you move), aiming at the legs (lamed: it cannot follow if you run), the weapon (damage -2) or a machine's core (Tech
DC 12 to see it, then -4, damage x2), help (advantage on a friend's next roll), shove (STR against DEX: prone, the next
hit at advantage) and a rover's overwatch (the first foe to act takes the held shot first)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ashfall import battle, chargen, fight, game, rng, tactics  # noqa: E402


def table(role='rover', terrain='ruins', foes=(('rusthound', 2),), seed=7):
    rng.init(seed)
    ch = chargen.quick('changed', role, 'seed', 'Juno')
    st, _ = game.new_game(ch, seed=seed, tutor=False, start='hollow:board')
    st['Travel'] = {'Terrain': terrain}
    fight.new_fight(st, list(foes))
    f = st['Fight']
    f['Order'] = [st['Party'][0]['Id']] + [x['Id'] for x in f['Foes']]          # the hero first, the foes after
    f['Turn'] = 0
    for x in f['Foes']:
        x['Hp'] = x['Max'] = 60
    return st, st['Party'][0], f


class Dice:
    def __init__(self, *rolls):
        self.rolls = list(rolls)

    def __enter__(self):
        self.real = rng.randint
        rng.randint = lambda a, b: min(b, max(a, self.rolls.pop(0))) if self.rolls else a

    def __exit__(self, *a):
        rng.randint = self.real


def cmds(st):
    return [c for _, c in fight.options(st)]


class Cover(unittest.TestCase):
    def test_only_among_ruins_or_rocks(self):
        st, ch, f = table(terrain='ruins')
        self.assertIn('cover', cmds(st))
        st, ch, f = table(terrain='salt flats')
        self.assertNotIn('cover', cmds(st))

    def test_two_ac_until_you_move(self):
        st, ch, f = table()
        with Dice(0, 1, 0, 1):                            # the foes: a target, a miss; twice
            fight.act(st, 'cover')
        self.assertTrue(ch['Cover'])
        self.assertEqual(tactics.foe_ac_bonus(ch), 2)
        self.assertNotIn('cover', cmds(st))
        f['Turn'] = 0
        x = f['Foes'][0]
        with Dice(1, 1, 0, 1, 0, 1):
            fight.act(st, 'shove %s' % x['Id'])
        self.assertNotIn('Cover', ch, 'a shove is a move')

    def test_a_new_fight_starts_out_of_cover(self):
        st, ch, f = table()
        ch['Cover'] = True
        fight.new_fight(st, [('rusthound', 1)])
        self.assertNotIn('Cover', ch)


class Aim(unittest.TestCase):
    def test_the_legs_and_then_nothing_follows(self):
        st, ch, f = table(foes=(('rusthound', 1),))
        x = f['Foes'][0]
        c = next(c for c in cmds(st) if c.startswith('aim legs'))
        with Dice(20, 4, 1, 0, 1):
            lines = fight.act(st, c)
        self.assertTrue(any('-4 aimed at the legs' in l for l in lines), lines)
        self.assertEqual(x['Status'].get('lamed'), 1)
        f['Turn'] = 0
        self.assertIn('Run for it (every foe is lamed: it cannot follow)', [l for l, _ in fight.options(st)])
        fight.act(st, 'flee')
        self.assertEqual(f['Status'], 'fled')

    def test_the_weapon_cuts_its_damage(self):
        st, ch, f = table(foes=(('rusthound', 1),))
        x = f['Foes'][0]
        c = next(c for c in cmds(st) if c.startswith('aim weapon'))
        ch['Hp']['cur'] = ch['Hp']['max'] = 40
        with Dice(20, 4, 4, 0, 20, 3, 3):                 # our hit (crit dice 4, 4), then its critical hit, less 2
            lines = fight.act(st, c)
        self.assertEqual(ch['Hp']['cur'], 40 - (3 + 3 + 2 - 2), 'its 2d6+2 crit, less 2')
        self.assertEqual(x['Status'].get('disarmed'), 2)
        self.assertTrue(any('bent weapon' in l for l in lines), lines)

    def test_a_machines_core_needs_tech_then_doubles(self):
        st, ch, f = table(foes=(('sentry', 1),))
        self.assertTrue(any(c.startswith('aim core') for c in cmds(st)))
        st2, ch2, f2 = table(foes=(('rusthound', 1),))
        self.assertFalse(any(c.startswith('aim core') for c in cmds(st2)))
        x = f['Foes'][0]
        c = next(c for c in cmds(st) if c.startswith('aim core'))
        with Dice(1, 0, 1):
            lines = fight.act(st, c)
        self.assertTrue(any('cannot find the core' in l for l in lines))
        self.assertEqual(x['Hp'], 60)
        f['Turn'] = 0
        with Dice(20, 20, 2, 2, 0, 1):
            lines = fight.act(st, c)
        self.assertTrue(any(' x2 = ' in l for l in lines), lines)


class ShoveHelpWatch(unittest.TestCase):
    def test_shove_puts_it_down_and_the_next_hit_is_easy(self):
        st, ch, f = table(foes=(('rusthound', 1),))
        x = f['Foes'][0]
        with Dice(20, 1, 0, 1):
            fight.act(st, 'shove %s' % x['Id'])
        self.assertEqual(x['Status'].get('prone'), 1)
        f['Turn'] = 0
        c = next(c for c in cmds(st) if c.startswith('attack'))
        with Dice(3, 15, 1, 0, 1):
            lines = fight.act(st, c)
        self.assertTrue(any('advantage' in l for l in lines), lines)
        self.assertNotIn('prone', x['Status'])

    def test_help_gives_a_friend_advantage(self):
        st, ch, f = table(foes=(('rusthound', 1),))
        mate = dict(ch, Id='mate', Name='Mate', Role='warden')
        st['Party'].append(mate)
        self.assertIn('help mate', cmds(st))
        with Dice(0, 1, 0, 1):
            fight.act(st, 'help mate')
        self.assertTrue(mate.get('Helped'))

    def test_overwatch_is_a_rovers_and_shoots_first(self):
        st, ch, f = table(role='tinker')
        self.assertNotIn('watch', cmds(st))
        st, ch, f = table(foes=(('rusthound', 1),))
        x = f['Foes'][0]
        with Dice(20, 8, 8, 0, 1):
            lines = fight.act(st, 'watch')
        self.assertTrue(any('was waiting' in l for l in lines), lines)
        self.assertLess(x['Hp'], 60)
        self.assertNotIn('Watch', f)


class TheMenu(unittest.TestCase):
    def test_tactics_has_its_own_command(self):
        st, ch, f = table()
        g = battle.group(fight.options(st))
        self.assertIn('Tactics', [n for n, _ in g])
        self.assertNotIn('Other', [n for n, _ in g])


if __name__ == '__main__':
    unittest.main()

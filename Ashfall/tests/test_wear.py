"""NetRunner (2026-12-02): Ashfall GM-DESIGN s13.2, the sister of Starfall's s13. Gear wears: a weapon or armour used in
a fight has a 1 in 20 to drop a step (GOOD, WORN, BROKEN); worn is -1 to hit or AC; broken does nothing. Mend: Tech
(Scavenge for crude gear) against DC 12 with 2 scrap, up a step; a natural 1 breaks it."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ashfall import chargen, dice, game, rng, rules, wear  # noqa: E402


def table(role='tinker', seed=3, start='tut:hounds'):
    rng.init(seed)
    ch = chargen.quick('changed', role, 'vault', 'Dex', 'p1')
    st, _ = game.new_game(ch, seed=seed, tutor=False, start=start)
    return st, st['Party'][0]


class WornAndBroken(unittest.TestCase):
    def test_a_worn_weapon_is_minus_one_and_a_broken_one_does_nothing(self):
        st, c = table()
        w = c['Equipped']['weapon']
        plain = rules.attacks(c)[0]
        c['Wear'] = {w: 'WORN'}
        worn = rules.attacks(c)[0]
        self.assertEqual(worn['Name'], w)
        self.assertEqual(sum(a for a, _ in worn['Parts']), sum(a for a, _ in plain['Parts']) - 1)
        self.assertIn((-1, 'worn'), worn['Parts'])
        c['Wear'] = {w: 'BROKEN'}
        self.assertNotIn(w, [a['Name'] for a in rules.attacks(c)], 'a broken weapon is not offered')

    def test_worn_armour_is_minus_one_ac_and_broken_is_none(self):
        st, c = table()
        a = c['Equipped']['armor']
        ac, _ = rules.armor_class(c)
        c['Wear'] = {a: 'WORN'}
        worn, how = rules.armor_class(c)
        self.assertEqual((worn, how.endswith('- 1 (worn)')), (ac - 1, True))
        c['Wear'] = {a: 'BROKEN'}
        self.assertEqual(rules.armor_class(c)[0], 10 + rules.amod(c, 'DEX') + sum(int(b.get('ac', 0)) for b in rules.bonuses(c)))


class AfterAFight(unittest.TestCase):
    def test_one_in_twenty_a_step(self):
        drops = 0
        for seed in range(400):
            st, c = table()
            rng.init(seed)
            lines = wear.after_fight(st)
            drops += len(lines)
            for l in lines:
                self.assertTrue(l.startswith("%s's " % c['Name']) and ' is worn now.' in l, l)
        self.assertTrue(25 <= drops <= 55, '2 items x 400 fights x 1 in 20 is about 40: %d' % drops)

    def test_a_broken_thing_stays_broken_and_says_so(self):
        st, c = table()
        w = c['Equipped']['weapon']
        c['Wear'] = {w: 'WORN'}
        real = rng.randint
        rng.randint = lambda a, b: 1
        try:
            lines = wear.after_fight(st)
            self.assertIn("%s's %s is broken now. It will do nothing until it is mended." % (c['Name'], w), lines)
            self.assertEqual(wear.cond(c, w), 'BROKEN')
            wear.after_fight(st)
            self.assertEqual(wear.cond(c, w), 'BROKEN')
        finally:
            rng.randint = real

    def test_a_fight_won_runs_it(self):
        st, c = table()
        calls = []
        real = wear.after_fight
        wear.after_fight = lambda s: calls.append(1) or []
        try:
            for _ in range(60):
                cmds = [x for _, x in game.options(st)]
                if not cmds or not st.get('Fight') and calls:
                    break
                game.command(st, cmds[0])
        finally:
            wear.after_fight = real
        self.assertTrue(calls, 'the fight ended and wear was asked')


class Mending(unittest.TestCase):
    def setUp(self):
        self.st, self.c = table()
        self.w = self.c['Equipped']['weapon']
        self.c['Wear'] = {self.w: 'BROKEN'}
        self.c['Inventory']['Scrap'] = 5
        self.real = rules.d20

    def tearDown(self):
        rules.d20 = self.real

    def test_the_button_shows_who_the_skill_the_dc_the_scrap_and_the_odds(self):
        acts = [(l, x) for l, x in game.pack_actions(self.st, self.c) if x.startswith('mend ')]
        self.assertEqual(len(acts), 1)
        label = acts[0][0]
        self.assertTrue(label.startswith('Mend the %s (broken) (' % self.w), label)
        self.assertIn('DC 12, 2 scrap, ', label)
        self.c['Inventory']['Scrap'] = 1
        self.assertFalse([x for _, x in game.pack_actions(self.st, self.c) if x.startswith('mend ')], 'not without 2 scrap')

    def test_a_pass_is_up_a_step_and_costs_two_scrap(self):
        rules.d20 = lambda adv=0: (19, '')
        lines = game.pack(self.st, 'mend', self.w, self.c['Id'])
        self.assertEqual(wear.cond(self.c, self.w), 'WORN')
        self.assertEqual(self.c['Inventory']['Scrap'], 3)
        self.assertIn('The %s is worn again. Two scrap used.' % self.w, lines)
        game.pack(self.st, 'mend', self.w, self.c['Id'])
        self.assertEqual(wear.cond(self.c, self.w), 'GOOD')
        self.assertNotIn(self.w, self.c.get('Wear', {}))

    def test_a_miss_spends_the_scrap_and_a_one_breaks_it(self):
        self.c['Wear'] = {self.w: 'WORN'}
        rules.d20 = lambda adv=0: (2, '')
        game.pack(self.st, 'mend', self.w, self.c['Id'])
        self.assertEqual((wear.cond(self.c, self.w), self.c['Inventory']['Scrap']), ('WORN', 3))
        rules.d20 = lambda adv=0: (1, '')
        lines = game.pack(self.st, 'mend', self.w, self.c['Id'])
        self.assertEqual(wear.cond(self.c, self.w), 'BROKEN')
        self.assertTrue(any('comes apart' in l for l in lines))

    def test_crude_gear_is_scavenge_and_old_world_is_tech(self):
        self.assertEqual(wear.skill_for('Machete'), 'Scavenge')
        self.assertEqual(wear.skill_for('Hum-blade'), 'Tech')

    def test_scrap_from_anyone_in_the_party(self):
        self.c['Inventory'].pop('Scrap')
        self.assertFalse(wear.can_mend(self.st, self.c, self.w))
        mate = dict(self.c, Id='mate', Name='Mate', Inventory={'Scrap': 2}, Wear={})
        self.st['Party'].append(mate)
        self.assertTrue(wear.can_mend(self.st, self.c, self.w))


if __name__ == '__main__':
    unittest.main()

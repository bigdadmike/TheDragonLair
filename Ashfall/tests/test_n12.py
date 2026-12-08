"""NetRunner N12a (2026-11-30, Doc 20:39; Gandor G5 v1.1; Dexter X8): the odds line on every fight button and
"This will go badly"; the Glow said before the step, the rads and their next threshold as a label, "rads unchanged";
Mind-jab for a Psion with no power to spend psi points on."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ashfall import chargen, dice, fight, game, rng, rules


def table(role='tinker', origin='changed', seed=11, start='hollow:square'):
    rng.init(seed)
    ch = chargen.quick(origin, role, 'vault', 'Dex', 'p1')
    st, _ = game.new_game(ch, seed=seed, tutor=False, start=start)
    return st, ch


def scene(sid, **body):
    game.modules()['hollow']['Scenes'][sid] = dict({'Text': ['x'], 'Choices': [{'Text': 'Go.', 'Goto': 'square'}]}, **body)


class Odds(unittest.TestCase):
    def tearDown(self):
        for sid in [s for s in game.modules()['hollow']['Scenes'] if s.startswith('n12-')]:
            del game.modules()['hollow']['Scenes'][sid]

    def test_the_tutorials_first_fight_says_its_odds_sized_to_the_role(self):
        st, ch = table('tinker', start='tut:hounds')
        self.assertEqual([l for l, _ in game.options(st)][0],
                         'Stand your ground and fight.  [FIGHT] 1 rust-hound whelp. You hit 60% for 1d8. It hits you 60% for 1d6. You have 10 HP; it has 8.')
        st, ch = table('warden', start='tut:hounds')
        self.assertEqual([l for l, _ in game.options(st)][0],
                         'Stand your ground and fight.  [FIGHT] 2 rust-hound whelps. You hit 65% for 1d8. Each of them hits you 40% for 1d6. You have 11 HP; they have 8 each. This is close.')

    def test_the_numbers_on_the_button_are_the_fights_own(self):
        for difficulty in ('normal', 'hard', 'master'):
            st, ch = table('tinker', start='tut:hounds')
            st['Difficulty'] = difficulty
            label, cmd = game.options(st)[0]
            game.command(st, cmd)
            foe = st['Fight']['Foes'][0]
            self.assertIn('it has %d.' % foe['Max'], label, difficulty)
            ac, _ = rules.armor_class(ch)
            self.assertIn('It hits you %d%% for %s.' % (dice.odds([(foe['Atk'], 'attack')], ac), foe['Dmg']), label)
            mine = next(l for l, c in fight.options(st) if c.startswith('attack 0 ')) if fight.member(st, fight.current(st)) is ch else None
            if mine:
                pct = label.split('You hit ')[1].split('%')[0]
                self.assertIn(', %s%%)' % pct, mine, 'the same chance the attack button shows')

    def test_this_will_go_badly_when_they_do_over_half_your_hp_a_round(self):
        st, ch = table('tinker')
        ac, _ = rules.armor_class(ch)
        hound = fight.foes_of(st, [['rusthound', 1]])[0]
        each = dice.odds([(hound['Atk'], 'attack')], ac) / 100.0 * fight.dice_average(hound['Dmg'])
        ch['Hp']['cur'] = 999                                        # Doc 1.9.7: "badly" is a race now; with HP to spare you outlast them
        self.assertEqual(fight.preview(st, [['rusthound', 2]])[1], '')          # 12-02: the word's key ('', close, badly)
        ch['Hp']['cur'] = int(each * 2 * 2) - 1
        self.assertEqual(fight.preview(st, [['rusthound', 2]])[1], 'badly')
        scene('n12-f', Choices=[{'Text': 'Fight.', 'Fight': {'Foes': [['rusthound', 2]], 'Win': 'square'}}])
        game.goto(st, 'hollow:n12-f')
        self.assertTrue(game.options(st)[0][0].endswith('they have %d each. This will go badly.' % hound['Hp']))
        self.assertEqual(fight.dice_average('1d6+2'), 5.5)
        self.assertEqual(fight.dice_average('2d6+1d4-1'), 8.5)

    def test_an_ambush_a_party_and_two_kinds_of_foe(self):
        st, ch = table('tinker')
        words, _ = fight.preview(st, [['rusthound', 2]], ambush=True)
        hound = fight.foes_of(st, [['rusthound', 1]])[0]
        self.assertTrue(words.endswith('they have %d each. The ambush has them a quarter down.' % max(1, hound['Hp'] * 3 // 4)), words)
        friend = chargen.quick('pure', 'rover', 'caravan', 'Ash', 'p2')
        st['Party'].append(friend)
        words, _ = fight.preview(st, [['rusthound', 1]])
        self.assertIn('Your party of 2 has %d HP; it has %d.' % (ch['Hp']['cur'] + friend['Hp']['cur'], hound['Hp']), words)
        friend['Hp']['cur'] = 0
        self.assertIn('You have %d HP;' % ch['Hp']['cur'], fight.preview(st, [['rusthound', 1]])[0], 'only those standing')
        words, _ = fight.preview(st, [['rusthound', 2], ['tollboss', 1]])
        boss = fight.foes_of(st, [['tollboss', 1]])[0]
        self.assertTrue(words.startswith('2 rust-hounds, 1 toll boss. You hit '), words)
        self.assertIn(' / ', words)
        self.assertTrue(words.endswith('they have %d each / %d.' % (hound['Hp'], boss['Hp'])), words)
        self.assertIn('They hit you ', words)
        self.assertEqual(fight.preview(st, []), ('', False))
        friend['Hp']['cur'], ch['Hp']['cur'] = friend['Hp']['max'], 0          # the lead is down: the one still standing swings
        best = max(rules.attacks(friend), key=lambda a: dice.odds(a['Parts'], hound['Ac']) * fight.dice_average(a['Dice']))
        self.assertIn('You hit %d%% for %s.' % (dice.odds(best['Parts'], hound['Ac']), best['Dice']), fight.preview(st, [['rusthound', 1]])[0])
        friend['Hp']['cur'] = 0
        self.assertEqual(fight.preview(st, [['rusthound', 1]]), ('', False), 'nobody standing, nothing to say')

    def test_a_bounty_and_a_role_sized_fight_are_previewed_as_they_will_be_fought(self):
        st, ch = table('warden')
        fg = {'Foes': [['rusthound', 3]], 'FoesByRole': {'warden': [['rusthound-whelp', 2]]}, 'Win': 'square'}
        self.assertEqual(game._fight_foes(st, fg), [['rusthound-whelp', 2]])
        self.assertEqual(game._fight_foes(st, {'Foes': [['ashwolf', 1]], 'Win': 'x'}), [['ashwolf', 1]])
        self.assertEqual(game._fight_foes(st, {'Bounty': True, 'Win': 'x'}), [['rusthound', 2]], 'no bounty taken: the old stand-in')
        st['Bounty'] = {'Foes': [['ashwolf', 2]]}
        self.assertEqual(game._fight_foes(st, {'Bounty': True, 'Win': 'x'}), [['ashwolf', 2]])
        scene('n12-b', Choices=[{'Text': 'Fight.', 'Fight': {'Bounty': True, 'Win': 'square'}}])
        game.goto(st, 'hollow:n12-b')
        label, cmd = game.options(st)[0]
        self.assertIn('[FIGHT] 2 ash-wolves. ', label)
        self.assertEqual([fight._plural(n, 2) for n in ('fareman', 'tickmoth', 'pipe scuttler', 'crystalwasp', 'glass')], ['faremen', 'tickmoths', 'pipe scuttlers', 'crystalwasps', 'glasses'])
        self.assertEqual((fight._plural('rust-hound whelp', 1), fight._plural('ox', 2, 'oxen')), ('rust-hound whelp', 'oxen'))
        game.command(st, cmd)
        self.assertEqual([x['Cid'] for x in st['Fight']['Foes']], ['ashwolf', 'ashwolf'])

    def test_every_fight_in_every_module_has_a_line(self):
        st, ch = table('tinker')
        seen = 0
        for mid, m in game.modules().items():
            for sid, s in m['Scenes'].items():
                for c in s.get('Choices', []):
                    if c.get('Fight'):
                        words, badly = fight.preview(st, game._fight_foes(st, c['Fight']), ambush=bool(c['Fight'].get('Ambush')))
                        self.assertTrue(words.endswith('.') and ' You hit ' in words and badly in ('', 'close', 'badly'), '%s:%s' % (mid, sid))
                        seen += 1
        self.assertGreater(seen, 20)


class Glow(unittest.TestCase):
    def tearDown(self):
        for sid in [s for s in game.modules()['hollow']['Scenes'] if s.startswith('n12-')]:
            del game.modules()['hollow']['Scenes'][sid]

    def test_the_glow_is_said_before_the_step(self):
        st, ch = table('rover')
        ch['Rads'] = 8
        scene('n12-hot', Glow=3)
        scene('n12-door', Choices=[{'Text': 'Go in.', 'Goto': 'n12-hot'}, {'Text': 'Go round.', 'Goto': 'square'}, {'Text': 'By name.', 'Goto': 'hollow:n12-hot'}])
        game.goto(st, 'hollow:n12-door')
        labels = [l for l, _ in game.options(st)][:3]
        self.assertEqual(labels[0], 'Go in.  [Glow 3 there: the save is DC 14. Dex has 8 rads.]')
        self.assertEqual(labels[1], 'Go round.')
        self.assertEqual(labels[2], 'By name.  [Glow 3 there: the save is DC 14. Dex has 8 rads.]')

    def test_who_sees_it(self):
        st, ch = table('tinker')
        scene('n12-hot', Glow=1)
        c = {'Text': 'Go in.', 'Goto': 'hollow:n12-hot'}
        bonus = dice.total(0, rules.skill_parts(ch, 'Survival'))
        self.assertEqual(bool(game._glow_ahead(st, c)), bonus >= 0, 'anyone whose Survival makes DC 10 without luck')
        real = rules.skill_parts
        rules.skill_parts = lambda who, skill: [(-1, 'a bad day')] if skill == 'Survival' else real(who, skill)
        try:
            self.assertEqual(game._glow_ahead(st, c), '', 'nobody would spot it')
            ch['Role'] = 'rover'
            self.assertEqual(game._glow_ahead(st, c), '[Glow 1 there: the save is DC 10. Dex has 0 rads.]', 'a Rover always does')
        finally:
            rules.skill_parts = real

    def test_a_machine_is_not_counted_and_other_choices_say_nothing(self):
        st, ch = table('rover')
        tin = chargen.quick('machine', 'tinker', 'vault', 'Tin', 'p2')
        st['Party'].append(tin)
        scene('n12-hot', Glow=2)
        self.assertEqual(game._glow_ahead(st, {'Text': 'x', 'Goto': 'hollow:n12-hot'}), '[Glow 2 there: the save is DC 12. Dex has 0 rads.]')
        for c in ({'Text': 'x', 'Goto': 'road'}, {'Text': 'x', 'Goto': 'back'}, {'Text': 'x', 'Goto': 'hollow:no-such-scene'}, {'Text': 'x'},
                  {'Text': 'x', 'Goto': 'hollow:n12-hot', 'Fight': {'Foes': [], 'Win': 'x'}}, {'Text': 'x', 'Goto': 'hollow:n12-hot', 'Check': {'Skill': 'Stealth'}},
                  {'Text': 'x', 'Goto': 'hollow:square'}):
            self.assertEqual(game._glow_ahead(st, c), '', c)

    def test_the_rads_label(self):
        st, ch = table('tinker')
        for rads, want in ((0, ('rads 0 / sick at 10', '')), (4, ('rads 4 / sick at 10', '')), (5, ('rads 5 / sick at 10', 'amber')), (9, ('rads 9 / sick at 10', 'amber')),
                           (10, ('rads 10 / sick at 20', '')), (12, ('rads 12 / sick at 20', '')), (15, ('rads 15 / sick at 20', 'amber')),
                           (20, ('rads 20 / changed at 30', 'red')), (29, ('rads 29 / changed at 30', 'red'))):
            ch['Rads'] = rads
            self.assertEqual(rules.rads_label(ch), want, rads)
        tin = chargen.quick('machine', 'tinker', 'vault', 'Tin', 'p2')
        self.assertEqual(rules.rads_label(tin), ('', ''))

    def test_a_save_made_says_the_rads_did_not_move(self):
        st, ch = table('tinker')
        ch['Rads'] = 8
        real = rules.save_throw
        rules.save_throw = lambda *a, **k: (True, ['[ROLL] (the test)'])
        try:
            self.assertEqual(rules.expose(st, ch, 3), ['[ROLL] (the test)', 'The Glow slides off Dex (rads unchanged: 8).'])
        finally:
            rules.save_throw = real
        self.assertEqual(ch['Rads'], 8)


class MindJab(unittest.TestCase):
    def psion(self, seed=11):
        for s in range(seed, seed + 40):
            st, ch = table('psion', 'pure', s)
            if not any(b.get('power') for b in rules.bonuses(ch)):
                return st, ch
        self.fail('no seed gave a Psion without a power')

    def test_who_has_it(self):
        st, ch = self.psion()
        self.assertEqual([p['Name'] for p in rules.powers(ch)], ['Mind-jab'])
        self.assertEqual(rules.powers(ch)[0]['Left'], ch['Psi'], 'as many as there are psi points')
        gifted = dict(ch, Mutations=list(ch['Mutations']) + ['m1'])
        self.assertEqual([p['Name'] for p in rules.powers(gifted)][0], 'Mind blast', 'a Psion with a power of their own has that')
        # (and Mind-jab beside it when that power is paid in uses, not psi: G5 s8, NetRunner ASH-fight-words 12-02)
        other, tinker = table('tinker', 'pure')
        self.assertNotIn('Mind-jab', [p['Name'] for p in rules.powers(tinker)])

    def fight(self, st, ch, roll):
        fight.new_fight(st, [['rusthound', 1]])
        st['Fight']['Order'] = [ch['Id'], 'rusthound1']
        st['Fight']['Turn'] = 0
        self.real = rules.d20
        rules.d20 = lambda adv=0: (roll, '')
        return st['Fight']['Foes'][0]

    def test_a_hit_costs_a_psi_point_does_1d6_and_spoils_its_next_attack(self):
        st, ch = self.psion()
        psi = ch['Psi']
        x = self.fight(st, ch, 19)
        try:
            label, cmd = next((l, c) for l, c in fight.options(st) if c.startswith('power Mind-jab'))
            self.assertRegex(label, r'^Mind-jab at %s \(1d6, \d+%%, %d left\)$' % (x['Name'], psi))   # Doc 1.9.6: a power's button says its odds
            hp = x['Hp']
            lines = fight.act(st, cmd)
        finally:
            rules.d20 = self.real
        said = '\n'.join(lines)
        self.assertIn('%+d WIS' % rules.amod(ch, 'WIS') if rules.amod(ch, 'WIS') else 'Mind-jab', said)
        self.assertNotIn('proficiency', lines[0], 'a d20 + WIS, and nothing else')
        self.assertTrue(1 <= hp - x['Hp'] <= 6 or x['Hp'] <= 0)
        self.assertIn('%s reels: -2 on its next attack.' % x['Name'], lines)
        self.assertEqual((ch['Psi'], ch.get('Uses', {})), (psi - 1, {}), 'paid in psi, not in uses')
        self.assertTrue(any('-2 mind-jab' in l for l in lines) or 'jabbed' in x['Status'], 'the hound\'s very next attack carries it')

    def test_the_minus_two_is_for_one_attack(self):
        st, ch = self.psion()
        fight.new_fight(st, [['rusthound', 1]])
        x = st['Fight']['Foes'][0]
        x['Status']['jabbed'] = 2
        first = fight._foe_turn(st, x)
        self.assertIn('-2 mind-jab', first[0])
        self.assertNotIn('jabbed', x['Status'])
        ch['Hp']['cur'] = ch['Hp']['max']
        self.assertNotIn('mind-jab', fight._foe_turn(st, x)[0])

    def test_a_miss_costs_the_point_and_does_nothing_else(self):
        st, ch = self.psion()
        psi = ch['Psi']
        x = self.fight(st, ch, 1)
        try:
            hp = x['Hp']
            lines = fight.act(st, 'power Mind-jab %s' % x['Id'])
        finally:
            rules.d20 = self.real
        self.assertEqual((x['Hp'], ch['Psi']), (hp, psi - 1))
        self.assertFalse([l for l in lines if 'reels' in l])

    def test_no_points_no_jab_and_a_rest_brings_them_back(self):
        st, ch = self.psion()
        ch['Psi'] = 0
        fight.new_fight(st, [['rusthound', 1]])
        st['Fight']['Order'] = [ch['Id'], 'rusthound1']
        st['Fight']['Turn'] = 0
        self.assertFalse([c for _, c in fight.options(st) if c.startswith('power')])
        st['Fight'] = None
        game.rest(st, long=True)
        self.assertEqual(ch['Psi'], ch['Level'] + rules.amod(ch, 'WIS'))
        self.assertEqual(rules.powers(ch)[0]['Left'], ch['Psi'])


if __name__ == '__main__':
    unittest.main()

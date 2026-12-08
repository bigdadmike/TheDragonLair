"""Doc, 1.9.6: from branch-playing a Changed Psion (Sorrel, Elastic body and Ignition thought)."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ashfall import chargen, fight, game, rng, rules


def table(role='psion', origin='changed', seed=11, start='hollow:square', muts=None):
    rng.init(seed)
    ch = chargen.quick(origin, role, 'vault', 'Sorrel', 'you')
    if muts is not None:
        ch['Mutations'] = list(muts)
    st, lines = game.new_game(ch, seed=seed, tutor=False, start=start)
    return st, ch


class TheChanged(unittest.TestCase):
    def test_a_mutation_opens_a_reply_and_says_whose(self):
        st, ch = table(start='tut:chamber', muts=['p17'])
        labels = [l for l, _ in game.options(st)]
        self.assertTrue(any(l.startswith('Work the catch from outside') and '(Sorrel: Elastic body)' in l for l in labels), labels)
        st, ch = table(start='tut:chamber', muts=[])
        self.assertFalse(any('Work the catch' in l for l, _ in game.options(st)))

    def test_advantage_is_in_the_odds_and_named(self):
        st, ch = table(start='tut:ashfield', muts=['p17'])
        label = [l for l, _ in game.options(st) if l.startswith('Creep toward')][0]
        self.assertIn('advantage: Elastic body', label)
        parts = rules.skill_parts(ch, 'Stealth')
        self.assertIn('%d%%' % fight.dice.odds_adv(parts, 12 + rules.difficulty_dc(st), 1), label)

    def test_a_skill_bonus_is_named_for_its_mutation(self):
        st, ch = table(muts=['p33'])
        self.assertIn((3, 'Hoard pouch'), rules.skill_parts(ch, 'Scavenge'))


class Fights(unittest.TestCase):
    def test_an_ambush_lets_you_go_first(self):
        for seed in range(1, 15):
            st, ch = table('warden', 'pure', seed=seed, start='tut:hounds-ambush', muts=[])
            label, cmd = game.options(st)[0]
            game.command(st, cmd)
            if st.get('Fight'):
                self.assertTrue(any(c['Id'] == st['Fight']['Order'][0] for c in st['Party']), seed)

    def test_a_power_button_says_its_odds(self):
        st, ch = table(muts=['m39'])
        fight.new_fight(st, [['rusthound-whelp', 1]], flee_ok=True)
        f = st['Fight']
        f['Order'] = [ch['Id']] + [i for i in f['Order'] if i != ch['Id']]
        f['Turn'] = 0
        labels = [l for l, _ in fight.options(st) if l.startswith('Ignition thought')]
        self.assertTrue(labels and '%,' in labels[0], labels)


class Words(unittest.TestCase):
    def test_numbered_quests_have_names(self):
        self.assertEqual(game.quest_title('hollow-quest-8'), 'A caravan stands outside the quarry gate')
        self.assertNotIn('Quest', game.quest_title('cross-quest-3'))

    def test_a_psions_reply_is_rolled_by_the_psion(self):
        st, ch = table(start='hollow:hq8-rumor', muts=[])
        st['Party'].append(game.make_companion(st, {'Id': 'cog', 'Name': 'Cog', 'Origin': 'machine', 'Role': 'tinker', 'Background': 'vault'}))
        label = [l for l, _ in game.options(st) if l.startswith('Listen to their thoughts')][0]
        self.assertIn('[Sorrel Lore', label)


if __name__ == '__main__':
    unittest.main()


class Muts(unittest.TestCase):
    def test_a_mutation_offers_its_way_on_any_matching_check(self):
        st, ch = table(start='kessler:start', muts=['p22'])
        labels = [(l, c) for l, c in game.options(st) if c.endswith(' mut')]
        self.assertEqual(len(labels), 1, labels)
        self.assertIn('(Sorrel: Chameleon skin)', labels[0][0])
        self.assertIn('Stealth DC 10', labels[0][0])            # the panel's DC 13, three easier
        out = game.command(st, labels[0][1])
        self.assertIn('Chameleon skin', ' '.join(out))

    def test_none_without_a_fitting_mutation_and_none_on_a_force_check_for_a_jumper(self):
        st, ch = table(start='kessler:start', muts=[])
        self.assertFalse([c for _, c in game.options(st) if c.endswith(' mut')])
        st, ch = table(start='tut:chamber', muts=['p6'])
        self.assertFalse([l for l, c in game.options(st) if c.endswith(' mut')], 'Jump it does not open a locker')

    def test_every_mutation_has_a_way_somewhere(self):
        from ashfall import muts
        used = {i for L in muts.WAYS.values() for e in L for i in e[0]}
        self.assertEqual({m['Id'] for m in rules.content()['Mutations']} - used, set())


class Pass3(unittest.TestCase):
    def test_beaten_in_a_region_you_wake_in_that_town(self):
        st, ch = table('rover', 'changed', start='mall:mall-arrive', muts=[])
        st['FightNext'] = {'Lose': 'hollow:clinic', 'Win': 'mall:mall-hub'}
        fight.new_fight(st, [['rusthound-whelp', 1]], flee_ok=True)
        for c in st['Party']:
            c['Hp']['cur'] = 0
        out = game._fight_end(st)
        self.assertEqual((st['Module'], st['Scene']), ('mall', 'mall-inn'), out)
        self.assertIn('You wake in Rivermouth', ' '.join(out))

    def test_a_region_story_is_marked_and_first(self):
        hub = game.modules()['mall']['Scenes']['mall-hub']['Choices']
        self.assertIn("(Rivermouth's story)", hub[0]['Text'])

    def test_quests_named_by_their_adventure_and_region(self):
        self.assertEqual(game.quest_title('adv-voices-static'), 'Voices in the Static')
        self.assertEqual(game.quest_title('mall-main'), 'The Drowned Mall')


class Allies(unittest.TestCase):
    def test_looking_at_the_buttons_never_moves_the_dice(self):
        for start in ('mall:mall-main-brawl', 'tut:hounds', 'kessler:start', 'hollow:square', 'mall:mall-hub'):
            st, ch = table('rover', 'changed', start=start, muts=['p22', 'm5'])
            game.options(st)                          # a town's pulse is set up the first time it is seen (one draw set, once)
            a = rng.state()['Draws']
            game.options(st)
            game.options(st)
            self.assertEqual(rng.state()['Draws'], a, start)

    def test_a_story_ally_fights_and_leaves_and_takes_no_xp(self):
        st, ch = table('warden', 'pure', start='mall:mall-main-brawl', muts=[])
        label, cmd = game.options(st)[0]
        self.assertIn('Nessa Quill fights beside you', label)
        self.assertIn('Your party of 2', label)
        out = game.command(st, cmd)
        self.assertIn('Nessa Quill fights beside you.', out)
        self.assertEqual(len(st['Party']), 2)
        n = 0
        while st.get('Fight') and game.mode(st) == 'fight' and n < 300:
            game.command(st, 'bot')
            n += 1
        self.assertEqual(len(st['Party']), 1, 'the ally goes home after the fight')


class Pass5(unittest.TestCase):
    def test_no_mutation_reply_on_a_roll_that_nearly_always_works(self):
        st, ch = table('speaker', 'changed', start='salt:salt-main-start', muts=['m17'])
        self.assertFalse([l for l, c in game.options(st) if c.endswith(' mut')])

    def test_a_machine_party_has_no_bill(self):
        from ashfall import bill
        st, ch = table('tinker', 'machine', muts=[])
        self.assertEqual(bill.status(st), 'no bill: nobody here eats')

    def test_every_only_label_is_a_real_gate(self):
        import glob, json, re
        for p in glob.glob(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'modules', '*.json')):
            for k, s in json.load(open(p, encoding='utf-8'))['Scenes'].items():
                for c in s.get('Choices', []):
                    self.assertIsNone(re.match(r'\((\w+) only\)', c['Text']), (p, k, c['Text']))

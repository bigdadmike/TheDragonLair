import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ashfall import chargen, game, puzzle, rng, rules, barter, fight


class Content(unittest.TestCase):
    def test_every_target_exists_and_every_scene_has_a_way_on(self):
        mods = game.modules()
        for mid, m in mods.items():
            for sid, s in m['Scenes'].items():
                self.assertTrue(s.get('Choices'), '%s:%s has no replies' % (mid, sid))
                for c in s['Choices']:
                    tg = [c.get('Goto')] + ([c['Check']['Pass'], c['Check']['Fail']] if c.get('Check') else []) + \
                         ([c['Fight'].get(k) for k in ('Win', 'Lose', 'Flee')] if c.get('Fight') else []) + ([c['Puzzle']['Then']] if c.get('Puzzle') else [])
                    if c.get('Travel'):
                        tg.append(c['Travel']['To'])
                    for t in [x for x in tg if x and x not in ('road', 'back')]:
                        mm, ss = (t.split(':') if ':' in t else (mid, t))
                        self.assertIn(ss, mods[mm]['Scenes'], '%s:%s -> %s' % (mid, sid, t))
                    for k in list((c.get('Do') or {}).get('give', {})) + list((c.get('Do') or {}).get('take', {})):
                        self.assertIsNotNone(rules.item(k), k)
                    if c.get('Check'):
                        self.assertIn(c['Check']['Skill'], list(rules.content()['Skills']) + rules.ABIL)
                    for f in (c.get('Fight') or {}).get('Foes', []):
                        self.assertIsNotNone(rules.get('Creatures', f[0]))

    def test_names_are_our_own(self):
        import json, re
        bad = re.compile(r'Gamma World|Fallout|Wasteland|Vault-Tec|Nuka|Pip-?Boy|Cryptic Alliance|Ancients|Rad-?Away|Stimpak|Deathclaw|Brotherhood of Steel|Super Mutant|Radscorpion|Mad Max', re.I)
        root = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data')
        for dirpath, _, files in os.walk(root):
            for f in files:
                if f.endswith(('.json', '.md')):
                    with open(os.path.join(dirpath, f), encoding='utf-8') as h:
                        txt = h.read()
                    self.assertIsNone(bad.search(txt), '%s: %s' % (f, (bad.search(txt) or [''])[0]))

    def test_80_mutations_with_power_and_quirk(self):
        ms = rules.content()['Mutations']
        self.assertEqual(len(ms), 80)
        self.assertEqual(len(set(m['Id'] for m in ms)), 80)
        for m in ms:
            self.assertTrue(m['Power'] and m['Quirk'])


class Creation(unittest.TestCase):
    def setUp(self):
        rng.init(7)

    def test_every_origin_role_background_builds(self):
        c = rules.content()
        for o in c['Origins']:
            for r in c['Roles']:
                for b in c['Backgrounds']:
                    ch = chargen.quick(o['Id'], r['Id'], b['Id'], 'T')
                    self.assertGreaterEqual(ch['Hp']['max'], 1)
                    self.assertTrue(10 <= rules.armor_class(ch)[0] <= 20)
                    self.assertTrue(ch['Equipped'].get('weapon'))

    def test_point_buy_budget(self):
        d = chargen.new_draft(); chargen.set_role(d, 'warden'); chargen.use_point_buy(d)
        self.assertEqual(chargen.cost(d['Base']), 27)
        self.assertTrue(chargen.bump(d, 'STR', 1))          # 16 is over the cap
        self.assertTrue(chargen.bump(d, 'INT', 1))          # over budget
        self.assertEqual(chargen.bump(d, 'STR', -1), '')
        self.assertEqual(chargen.bump(d, 'INT', 1), '')

    def test_old_school_and_reroll(self):
        d = chargen.new_draft(); chargen.set_origin(d, 'changed'); chargen.set_role(d, 'psion'); chargen.set_background(d, 'vault')
        lines = chargen.roll_old_school(d)
        self.assertEqual(len(lines), 6)
        self.assertTrue(all(3 <= v <= 18 for v in d['Base'].values()))
        chargen.roll_mutations(d)
        self.assertEqual(len(d['Mutations']), 2)
        self.assertTrue(chargen.can_reroll(d))
        chargen.reroll(d, d['Mutations'][0])
        self.assertFalse(chargen.can_reroll(d))
        self.assertFalse(chargen.can_reroll(dict(d, Rerolled=False), {'Difficulty': 'master'}))

    def test_problems_block_finish(self):
        d = chargen.new_draft()
        with self.assertRaises(ValueError):
            chargen.finish(d)

    def test_pure_strain_and_machine(self):
        p = chargen.quick('pure', 'speaker', 'caravan', 'Mara')
        self.assertEqual(p['Mutations'], [])
        self.assertTrue(rules.has(p, 'rad_adv'))
        m = chargen.quick('machine', 'tinker', 'scavver', 'Cog')
        self.assertEqual(rules.expose({}, m, 5), ['Cog is a machine: the Glow does nothing.'])


class Systems(unittest.TestCase):
    def setUp(self):
        rng.init(11)

    def test_glow_makes_you_sick_then_mutates(self):
        ch = chargen.quick('changed', 'warden', 'pit', 'Ash')
        st = {'Difficulty': 'master'}
        n0 = len(ch['Mutations'])
        for _ in range(60):
            rules.expose(st, ch, 5)
            if st.get('PendingMutation'):
                break
        self.assertTrue(st.get('PendingMutation'))
        self.assertEqual(ch['Rads'], 15)

    def test_puzzle_solver_cracks_every_code_in_six(self):
        ch = chargen.quick('changed', 'tinker', 'vault', 'T')
        st = {'Party': [ch], 'Difficulty': 'normal'}
        solved = 0
        for i in range(200):
            chargen.add_item(ch, 'Humming cylinder', 1)
            puzzle.new_puzzle(st, ch, 'Humming cylinder')
            while st['Puzzle']['Status'] == 'on':
                puzzle.guess(st, ch, puzzle.bot_guess(st))
            solved += st['Puzzle']['Status'] == 'solved'
        self.assertGreater(solved, 150)        # most, not all: six guesses are tight on purpose

    def test_barter_pays_in_goods(self):
        ch = chargen.quick('pure', 'speaker', 'caravan', 'Mara')
        st = {'Party': [ch], 'Difficulty': 'normal', 'Shop': None}
        barter.open_shop(st, 'hollow-market')
        before = barter.wealth(st)
        out = barter.buy(st, ch, 'Stim')
        self.assertIn('Bought Stim', out[0])
        self.assertLess(barter.wealth(st), before)
        mate = chargen.quick('pure', 'speaker', 'caravan', 'Twin', ident='twin')   # same goods in two packs: the sort once crashed
        st['Party'].append(mate)
        self.assertIn('Bought', barter.buy(st, ch, 'Purge tab')[0])

    def test_full_games_by_bot(self):
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tools'))
        import soak
        c = rules.content()
        for g in range(10):
            st = soak.play(500 + g, c['Origins'][g % 5]['Id'], c['Roles'][g % 5]['Id'], c['Backgrounds'][g % 8]['Id'], 250, ['easy', 'normal', 'hard', 'master'][g % 4])
            self.assertIn('tutorial-done', st['Flags'])

    def test_save_and_load_continue_the_same_dice(self):
        import tempfile
        ch = chargen.quick('changed', 'warden', 'pit', 'Ash')
        st, _ = game.new_game(ch, seed=99, tutor=False)
        path = os.path.join(tempfile.mkdtemp(), 's.json')
        game.save(st, path)
        a = [rng.randint(1, 1000) for _ in range(5)]
        st2 = game.load(path)
        b = [rng.randint(1, 1000) for _ in range(5)]
        self.assertEqual(a, b)


if __name__ == '__main__':
    unittest.main()


class TestGear(unittest.TestCase):
    def test_use_wear_give(self):
        from ashfall import chargen, game, rules
        ch = chargen.quick('pure', 'warden', 'scavver', 'Ash', 'p1')
        st, _ = game.new_game(ch, seed=5, tutor=False)
        you = st['Party'][0]
        chargen.add_item(you, 'Weave vest', 1)
        chargen.add_item(you, 'Purge tab', 1)
        chargen.add_item(you, 'Stim', 1)
        you['Rads'] = 12
        you['Hp']['cur'] = 1
        acts = dict((c, l) for l, c in game.pack_actions(st, you))
        self.assertIn('equip Weave_vest p1', acts)
        self.assertIn('use Purge_tab p1 p1', acts)
        self.assertIn('use Stim p1 p1', acts)
        before, _ = rules.armor_class(you)
        game.command(st, 'equip Weave_vest p1')
        self.assertEqual(you['Equipped']['armor'], 'Weave vest')
        game.command(st, 'use Purge_tab p1 p1')
        self.assertEqual(you['Rads'], 2)
        self.assertNotIn('Purge tab', you['Inventory'])
        game.command(st, 'use Stim p1 p1')
        self.assertGreater(you['Hp']['cur'], 1)
        # nothing to give with no companion
        self.assertFalse([c for l, c in game.pack_actions(st, you) if c.startswith('give')])


class TestTravel(unittest.TestCase):
    def test_a_journey_arrives_and_drinks_water(self):
        rng.init(11)
        ch = chargen.quick('pure', 'rover', 'caravan', 'Ash', 'p1')
        st, _ = game.new_game(ch, seed=11, tutor=False, start='hollow:square')
        game.modules()['hollow']['Scenes']['square']['Choices'].append({'Text': 'test trip', 'Travel': {'To': 'hollow:clinic', 'Days': 3, 'Terrain': 'rail line'}})
        try:
            w0 = ch['Inventory'].get('Water', 0)
            game.command(st, 'choose %d' % (len(game.scene(st)['Choices']) - 1))
            for _ in range(60):
                if st['Scene'] == 'clinic':
                    break
                game.command(st, game.options(st)[0][1] if game.mode(st) != 'fight' else 'bot')
            self.assertEqual(st['Scene'], 'clinic')
            self.assertIsNone(st.get('Travel'))
            self.assertLess(ch['Inventory'].get('Water', 0), w0)
            self.assertGreaterEqual(st['Day'], 3)
        finally:
            game.modules()['hollow']['Scenes']['square']['Choices'].pop()

    def test_rep(self):
        rng.init(3)
        st, _ = game.new_game(chargen.quick('pure', 'rover', 'caravan', 'Ash', 'p1'), seed=3, tutor=False, start='hollow:square')
        game.effects(st, {'rep': {'seedkeepers': 3}})
        self.assertEqual(game.rep_name(game.rep(st, 'seedkeepers')), 'Liked')
        self.assertTrue(game.shows(st, {'If': {'rep': 'seedkeepers', 'min': 3}}))
        self.assertFalse(game.shows(st, {'If': {'rep': 'seedkeepers', 'min': 6}}))


class TestRevive(unittest.TestCase):
    def test_clinic_brings_back(self):
        rng.init(4)
        st, _ = game.new_game(chargen.quick('pure', 'rover', 'caravan', 'Ash', 'p1'), seed=4, tutor=False, start='hollow:square')
        game.effects(st, {'recruit': {'Id': 'tamsin', 'Name': 'Tamsin', 'Origin': 'pure', 'Role': 'rover', 'Background': 'wanderer'}})
        st['Party'][1]['Dead'] = True
        chargen.add_item(st['Party'][0], 'Scrap', 30)
        self.assertTrue(game.shows(st, {'If': {'dead': '1'}}))
        game.effects(st, {'revive': 20})
        self.assertFalse(st['Party'][1].get('Dead'))
        self.assertFalse(game.shows(st, {'If': {'dead': '1'}}))


class TestOldSave(unittest.TestCase):
    def test_push1_save_loads(self):
        import tempfile, json
        rng.init(9)
        st, _ = game.new_game(chargen.quick('pure', 'rover', 'caravan', 'Ash', 'p1'), seed=9, tutor=False, start='hollow:square')
        st['Party'][0]['Inventory']['Rad-Away'] = 2
        st.pop('Rep', None)
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, 's.json')
            game.save(st, p)
            st2 = game.load(p)
        self.assertEqual(st2['Party'][0]['Inventory'].get('Purge tab'), 2)
        self.assertEqual(st2['Rep'], {})
        game.options(st2)


class TestHaggleOnce(unittest.TestCase):
    def test_one_haggle_per_day(self):
        rng.init(5)
        st, _ = game.new_game(chargen.quick('changed', 'speaker', 'caravan', 'Ash', 'p1'), seed=5, tutor=False, start='hollow:square')
        barter.open_shop(st, 'hollow-market')
        d1 = st['Shop']['Deal']
        for _ in range(10):
            barter.open_shop(st, 'hollow-market')
            self.assertEqual(st['Shop']['Deal'], d1)
        game.rest(st)
        barter.open_shop(st, 'hollow-market')
        self.assertIn('hollow-market', st['Haggled'])


class TestArtifacts(unittest.TestCase):
    def test_find_work_out_fire_recharge(self):
        rng.init(21)
        ch = chargen.quick('pure', 'rover', 'caravan', 'Ash', 'p1')
        st, _ = game.new_game(ch, seed=21, tutor=False, start='hollow:square')
        game.effects(st, {'artifact': 2})
        unknown = [k for k in ch['Inventory'] if rules.item(k)['Kind'] == 'unknown']
        self.assertTrue(unknown)
        self.assertTrue(any(c.startswith('puzzle ') for _, c in game.options(st)))
        chargen.add_item(ch, 'Cold rod with a trigger', 1)
        puzzle.new_puzzle(st, ch, 'Cold rod with a trigger')
        st['Puzzle']['Code'] = ['Gear', 'Gear', 'Gear', 'Gear']
        puzzle.guess(st, ch, ['Gear'] * 4)
        self.assertIn('Frost lance', ch['Inventory'])
        st['Puzzle'] = None
        ch['Equipped']['weapon'] = 'Frost lance'
        ch['Charges']['Frost lance'] = 0
        self.assertNotIn('Frost lance', [a['Name'] for a in rules.attacks(ch)])
        chargen.add_item(ch, 'Power cell', 1)
        self.assertIn('recharge Frost_lance p1', [c for _, c in game.pack_actions(st, ch)])
        game.command(st, 'recharge Frost_lance p1')
        self.assertEqual(ch['Charges']['Frost lance'], 8)
        self.assertIn('Frost lance', [a['Name'] for a in rules.attacks(ch)])

    def test_every_unknown_becomes_a_real_item(self):
        for it in rules.content()['Items']:
            if it['Kind'] == 'unknown':
                self.assertIsNotNone(rules.item(it['Becomes']), it['Id'])


class TestBounty(unittest.TestCase):
    def test_take_hunt_and_collect(self):
        rng.init(31)
        ch = chargen.quick('changed', 'warden', 'pit', 'Ash', 'p1')
        st, _ = game.new_game(ch, seed=31, tutor=False, start='hollow:board')
        chargen.add_item(ch, 'Water', 20)
        i = next(n for n, c in enumerate(game.scene(st)['Choices']) if c.get('Bounty'))
        game.command(st, 'choose %d' % i)
        self.assertIn('Bounty', st)
        scrap0 = ch['Inventory'].get('Scrap', 0)
        for _ in range(200):
            if st.get('BountiesDone'):
                break
            m = game.mode(st)
            if m == 'fight':
                game.command(st, 'bot' if False else fight.bot_command(st))
            elif m == 'puzzle':
                game.command(st, 'giveup')
            else:
                opts = game.options(st)
                pick = next((c for l, c in opts if 'finish the job' in l or 'Strike' in l or 'Fight' in l or 'collect' in l), opts[0][1])
                game.command(st, pick)
            if st['Module'] == 'hollow' and st['Scene'] == 'clinic':
                break
        self.assertTrue(st.get('BountiesDone') or st['Scene'] == 'clinic')
        if st.get('BountiesDone'):
            self.assertGreater(ch['Inventory'].get('Scrap', 0), scrap0)


class TestRoster(unittest.TestCase):
    def test_friends_join_and_wait(self):
        rng.init(41)
        st, _ = game.new_game(chargen.quick('pure', 'rover', 'caravan', 'Ash', 'p1'), seed=41, tutor=False, start='hollow:square')
        comps = game.companions()
        self.assertTrue(comps)
        ids = [c['Id'] for c in comps]
        self.assertEqual(len(ids), len(set(ids)))
        st['Flags'].append(comps[0]['Flag'])
        ro = game.roster(st)
        self.assertIn(comps[0]['Id'], ro)
        game.command(st, 'join %s' % comps[0]['Id'])
        self.assertEqual(st['Party'][-1]['Id'], comps[0]['Id'])
        game.command(st, 'leave %s' % comps[0]['Id'])
        self.assertIn(comps[0]['Id'], game.roster(st))
        self.assertEqual(len(st['Party']), 1)

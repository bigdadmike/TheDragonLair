"""0.9.6: the breach's gifts and marks do what their rules say, in the Prelude and in the city, and what is the player's to choose is asked."""
import copy, os, random, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from phoenix import city, dice, game, gifts, moves, own, paths, rounds, rules


def recipe(cls, r):
    pl = r.sample(own.AB, 2)
    return {'Class': cls, 'Origin': 'Human', 'Affinity': 'Low', 'Scores': dict(zip(own.AB, r.sample(own.ARRAY, 6))), 'Plus2': pl[0], 'Plus1': pl[1],
            'Skills': list(own.CLASSES[cls]['skills'][:own.CLASSES[cls]['n']]), 'Name': 'Ada Bell', 'Chair': 0, 'Path': paths.PATHS[cls][0]}


def entry(gift, mark='Toxic', **kw):
    t = game.data('mutations')
    g, k = next(x for x in t['Gifts'] if x['Name'] == gift), next(x for x in t['Marks'] if x['Name'] == mark)
    return dict({'GiftId': g['Id'], 'Gift': gift, 'GiftRule': g['Rule'], 'MarkN': k['N'], 'MarkId': k['Id'], 'Mark': mark, 'MarkRule': k['Rule']}, **kw)


def crew(*entries):
    c = rules.new_crew(level=6)
    for h, e in zip(c, entries):
        if e:
            gifts.again(h, [e])
    return c


def prelude(style='thick', seed=5):
    st = game.new_game(seed)
    st['Style'] = style
    st['Crew'] = [game.make_hero(h) for h in game.data('iconics')['Crew']]
    st['Screen'] = 'part'
    return st


class OnTheSheet(unittest.TestCase):
    def test_enhanced_is_the_same_as_having_been_made_so(self):
        r, n = random.Random(4), 0
        for cls in own.CLASSES:
            for _ in range(25):
                one = recipe(cls, r)
                for level in (3, 6):
                    for ab in own.AB:
                        two = copy.deepcopy(one)
                        two['Scores'][ab] += 1
                        if own.abilities(one, level)[1] != own.abilities(two, level)[1] or max(own.abilities(two, level)[0].values()) > 19:
                            continue
                        a, b = own.sheet(one, level), own.sheet(two, level)
                        x, y = own.hero(one, level), own.hero(two, level)
                        if a['attack']['name'] != b['attack']['name']:
                            continue
                        a['hp'], b['hp'] = a['hp_max'], b['hp_max']
                        x['MaxHp'], y['MaxHp'] = x['Hp'], y['Hp']
                        gifts.grow(a, ab)
                        gifts.grow(x, ab)
                        for z in (a, b):
                            z.pop('own')
                        for z in (x, y):
                            z.pop('Own')
                        self.assertEqual(a, b, (cls, level, ab))
                        self.assertEqual(x, y, (cls, level, ab))
                        n += 1
        self.assertGreater(n, 1500)

    def test_the_books_own_rows_are_never_written_in(self):
        before = copy.deepcopy([rules.sheet(k, 6) for k in rules.ORDER] + [rules.ICONICS[k] for k in rules.ORDER])
        for ab in gifts.AB:
            for level in (3, 6):
                for h in rules.new_crew(level=level):
                    gifts.grow(h, ab)
        self.assertEqual(before, [rules.sheet(k, 6) for k in rules.ORDER] + [rules.ICONICS[k] for k in rules.ORDER])

    def test_breachglass_is_for_light_armor_and_the_breach_knows_you_is_a_point(self):
        base = rules.new_crew(level=6)
        c = crew(*[entry('Hide like breachglass', 'The breach knows you')] * 4)
        self.assertEqual([h['ac'] - b['ac'] for h, b in zip(c, base)], [1, 1, 0, 1])          # Jonah wears more than light
        self.assertEqual([(h['affinity'], h['bp_max'] - b['bp_max']) for h, b in zip(c, base)], [('Moderate', 1), ('High', 1), ('Moderate', 1), ('Moderate', 1)])

    def test_it_is_put_on_once_and_stays_through_a_new_level(self):
        c = crew(entry('Enhanced', 'The breach knows you', Pick='CON'))
        for _ in range(3):
            gifts.settle(c[0])
        self.assertEqual(c[0]['con'], 15)
        gifts.again(c[0], c[0]['mutation_list'])
        n = rules.resheet(c, 7)[0]
        self.assertEqual((n['con'], n['affinity'], len(n['mutation_list'])), (15, 'Moderate', 1))
        st = prelude()
        h = st['Crew'][1]
        h['Mutations'] = [entry('Enhanced', Pick='CON')]
        gifts.settle(h)
        hp = h['MaxHp']
        game.level_them(st, 4)
        plain = prelude()
        game.level_them(plain, 4)
        self.assertEqual(h['Abilities']['CON'], plain['Crew'][1]['Abilities']['CON'] + 1)
        self.assertGreater(h['MaxHp'], hp)


class AtACheck(unittest.TestCase):
    def test_who_rolls_twice(self):
        c = crew(entry('Another limb', 'Disturbing'), entry('A new sense', 'Glowing eyes', Pick='heartbeats-30'), entry('Regeneration', 'Bioluminescence'))
        a, b, d, n = c
        self.assertEqual([gifts.lean(a, s)[0] for s in ('Athletics', 'Persuasion', 'Stealth')], [1, -1, 0])
        self.assertEqual([gifts.lean(b, s)[0] for s in ('Insight', 'Perception', 'Stealth')], [1, 0, 0])
        b['dark'] = True
        self.assertEqual(gifts.lean(b, 'Stealth')[0], -1)
        self.assertEqual(gifts.lean(d, 'Stealth')[0], 0)
        d['hp'] = d['hp_max'] // 2 - 1
        self.assertEqual(gifts.lean(d, 'Stealth')[0], -1)
        self.assertEqual(type(rules.skill_bonus(n, 'Stealth')), int)

    def test_the_odds_on_the_button_are_the_dice(self):
        c = crew(entry('Another limb', 'Disturbing'), entry('Another limb', 'Disturbing'))
        es = rounds.entries(c, ['Persuasion', 'Athletics'])
        self.assertTrue(all(e['skill'] == 'Athletics' for e in es[:2]))
        for help_ in (False, True):
            for skills in (['Persuasion'], ['Athletics']):
                es, dd, out, n = rounds.entries(c, skills), rules.Dice(9), [], 4000
                got = sum(rounds.roll(dd, es, 13, out, help_)[0] == 'FULL' for _ in range(n)) / n
                self.assertAlmostEqual(got, rounds.odds(es, 13, help_)['Full'] / 100.0, delta=.035)
        self.assertTrue(any('advantage, another limb' in x for x in out))
        o = rules.round_odds([rules.skill_bonus(h, 'Persuasion') for h in c], 13)
        plain = rules.round_odds([int(rules.skill_bonus(h, 'Persuasion')) for h in c], 13)
        self.assertAlmostEqual(sum(o.values()), 1)
        self.assertLess(o['clean'] + o['works'], plain['clean'] + plain['works'])

    def test_help_and_a_mark_cancel(self):
        self.assertEqual(rules.net(True, False, 3), 1)
        b = rules.Bonus(3)
        b.lean = -1
        self.assertEqual([rules.net(True, False, b), rules.net(False, False, b), rules.net(False, True, b)], [0, -1, -1])

    def test_the_prelude_says_it_on_the_button_and_rolls_two(self):
        st = prelude()
        h = st['Crew'][0]
        h['Mutations'] = [entry('Another limb', 'Glowing eyes')]
        st['Part'] = next(i for i, p in enumerate(game.data('parts')['Parts']) if p['Id'] == 'p6')
        self.assertEqual(game.lean(st, h, 'Stealth')[0], -1)
        self.assertEqual(game.lean(st, h, 'Stealth', True)[0], 0)
        self.assertIn('at disadvantage (their eyes glow in the dark)', game.twice(st, h, 'Stealth'))
        self.assertLess(game.odds(st, h, 'Stealth', 13), game.odds(st, st['Crew'][0], 'Stealth', 13, True))
        st['Assign'], st['Rolls'], st['Out'] = {h['Name']: 'Stealth'}, {}, []
        game.game_rolls(st, h['Name'])
        self.assertIn('disadvantage, their eyes glow in the dark', st['Out'][-1])
        st['Part'] = 0
        self.assertEqual(game.lean(st, h, 'Stealth')[0], 0)


class InAFight(unittest.TestCase):
    def test_nobody_without_a_gift_fights_otherwise_than_before(self):
        f = lambda: [rules.foe(2, 'a Syndicate enforcer', 'thick') for _ in range(4)]
        a, b = rules.Fight(rules.new_crew(level=6), f(), dice=rules.Dice(3)), rules.Fight(crew(entry('Toxic' and 'Another limb')), f(), dice=rules.Dice(3))
        self.assertEqual(a.run(), b.run())
        self.assertEqual(a.log, b.log)

    def test_regeneration_and_the_blood(self):
        c = crew(entry('Regeneration'), entry('Breachfire blood'))
        c[0]['hp'] = 5
        foes = [dict(rules.foe(3, 'a warped hound', 'thick'), hp=400, atk=60) for _ in range(3)]
        f = rules.Fight(c, foes, dice=rules.Dice(2))
        f.round()
        burned = [x for x in f.log if "blood burns" in x]
        for _ in range(3):
            f.round()
        self.assertLessEqual(len([x for x in f.log if "blood burns" in x]), 1)
        c[0]['hp'] = 0
        rules.after_fight(c)
        self.assertEqual(c[0]['hp'], c[0]['hp_max'])
        rules.long_rest(c[1])
        self.assertNotIn('bled', c[1])

    def test_the_prelude_ends_a_fight_that_the_blood_won(self):
        won = 0
        for seed in range(60):
            st = prelude(seed=seed)
            st['Part'] = next(i for i, p in enumerate(game.data('parts')['Parts']) if p['Id'] == 'p6')
            for h in st['Crew']:
                h['Mutations'] = [entry('Breachfire blood')]
                gifts.settle(h)
            st['FightNext'] = {'Id': 'p6-tunnel'} if 'p6-tunnel' in game.data('parts')['Fights'] else {'Id': next(k for k in game.data('parts')['Fights'] if k.startswith('p6'))}
            game.fight_start(st)
            for x in st['Fight']['Foes']:
                x['Hp'], x['Atk'], x['Name'] = 1, 40, 'warped hound'
            game.foes_act(st)
            if not game.standing_foes(st):
                won += 1
                self.assertTrue(st['Fight']['Over'] and st['Fight']['Won'] or st['Fight'].get('Wave'))
        self.assertGreater(won, 3)


class TheirsToChoose(unittest.TestCase):
    def test_the_prelude_asks_before_it_goes_on(self):
        seen = set()
        for seed in range(80):
            for style in ('story', 'thick'):
                st = prelude(style, seed)
                h = st['Crew'][seed % 4]
                game.mutate(st, h, 1)
                e = h['Mutations'][0]
                self.assertEqual('Marks2' in e, style == 'story')
                game.goto(st, 'part')
                while st['Screen'] == 'gift':
                    o = game.options(st)
                    self.assertGreaterEqual(len(o), 2)
                    seen.add(gifts.wants(h)[0])
                    gifts.asks(h)
                    game.act(st, o[-1][1])
                self.assertIsNone(gifts.wants(h))
                self.assertEqual(st['Screen'], 'cut')                     # and the breach's own cut comes after, with the mark that stayed
                self.assertEqual((st['BreachNow']['Mark'], st['BreachNow']['MarkN']), (e['Mark'], e['MarkN']))
                self.assertTrue(gifts.lines(h))
        self.assertEqual(seen, {'mark', 'ability', 'sense'})

    def test_the_city_asks_first_and_does_nothing_else_until_then(self):
        seen = set()
        for seed in range(60):
            for style in ('story', 'thick'):
                c = city.new_city(seed=seed, difficulty=style)
                h = c['crew'][seed % 4]
                h['strain'] = 19
                x = rules.add_strain(h, c['dice'], 1)[0]
                self.assertTrue(x['mutated'])
                city._breach(c, [])
                n = 0
                while city.changed(c):
                    o = city.options(c)
                    self.assertTrue(o[0]['head'] and all(z['cmd'].startswith('gift ') for z in o[1:]))
                    seen.add(gifts.wants(h)[0])
                    city.act(c, o[-1]['cmd'])
                    n += 1
                    self.assertLess(n, 4)
                self.assertEqual('Marks2' in h['mutation_list'][0], False)
                self.assertTrue(h['mutation_list'][0]['Set'])
                self.assertFalse(any(z['cmd'] and z['cmd'].startswith('gift ') for z in city.options(c)))
        self.assertEqual(seen, {'mark', 'ability', 'sense'})

    def test_an_older_save_gets_what_it_was_promised(self):
        c = city.new_city(seed=3)
        h = c['crew'][1]
        ac = h['ac']
        h['mutations'], h['mutation_list'] = 2, [{'Gift': 'Hide like breachglass', 'GiftRule': '', 'Mark': 'Toxic', 'MarkRule': ''}, {'Gift': 'Enhanced', 'GiftRule': '', 'Mark': 'Disturbing', 'MarkRule': ''}]
        obj = city.to_plain(c)
        d = city.from_plain(obj)
        self.assertEqual(d['crew'][1]['ac'], ac + 1)
        self.assertTrue(all(z['cmd'].startswith('gift ') for z in city.options(d)[1:]))
        self.assertIn('In what?', city.options(d)[0]['label'])
        e = city.from_plain(city.to_plain(d))
        self.assertEqual((e['crew'][1]['ac'], e['log']), (ac + 1, d['log']))

    def test_the_prelude_hands_them_on(self):
        st = prelude()
        st['Crew'][1]['Mutations'] = [entry('Enhanced', 'The breach knows you', Pick='STR'), entry('Hide like breachglass', 'Disturbing')]
        gifts.settle(st['Crew'][1])
        c = city.from_prelude(st)
        h, plain = c['crew'][1], rules.new_character('flavia', 6)
        self.assertEqual((h['str'], h['ac'], h['bp_max']), (plain['str'] + 1, plain['ac'] + 1, plain['bp_max'] + 1))



class Programs(unittest.TestCase):
    """Built and off, until Gandor has said (moves.CITY_RUNS)."""
    def tearDown(self):
        moves.CITY_RUNS = False

    def test_off_nothing_is_run_and_the_new_one_is_said(self):
        self.assertFalse(moves.CITY_RUNS)
        c = rules.new_crew(level=6)
        self.assertTrue(all(type(b) is int for _, _, b in rounds.picks(c, ['Stealth', 'Tech'])))
        got = [rules.gains(a, b) for a, b in zip(c, rules.resheet(c, 7))]
        self.assertIn('one more program: Patch', got[3])
        self.assertFalse(any('program' in x for x in got[:3]))

    def test_on_one_a_round_and_a_run_each(self):
        moves.CITY_RUNS = True
        c, out = rules.new_crew(level=6), []
        for _ in range(5):
            rounds.roll(rules.Dice(1), rounds.entries(c, ['Stealth', 'Investigation']), 14, out)
        self.assertEqual(sum(' runs ' in x for x in out), 3)                  # as many as Nyx has until a rest
        rules.after_fight(c)
        es = rounds.entries(c, ['Stealth'])
        self.assertEqual(sum(bool(getattr(e['bonus'], 'prog', None)) for e in es), 1)
        dd, n = rules.Dice(9), 3000
        got = sum(rounds.roll(dd, rounds.entries(rules.new_crew(level=6), ['Stealth', 'Tech']), 15, [])[0] == 'FULL' for _ in range(n)) / n
        self.assertAlmostEqual(got, rounds.odds(es and rounds.entries(rules.new_crew(level=6), ['Stealth', 'Tech']), 15)['Full'] / 100.0, delta=.035)

    def test_on_a_made_technomancer_is_asked(self):
        moves.CITY_RUNS = True
        c = city.new_city(seed=3)
        r = dict(recipe('Technomancer', random.Random(2)), Programs=['Firewall', 'Scrambler', 'Puppet'])
        c['crew'][3] = rules.new_character('own3', 7, own=r)
        for _ in range(2):
            o = city.options(c)
            self.assertIn('room on the deck', o[0]['label'])
            city.act(c, o[1]['cmd'])
        self.assertIsNone(city.changed(c))
        self.assertEqual(len(moves.programs(c['crew'][3])), 5)
        self.assertEqual(r['Programs'], ['Firewall', 'Scrambler', 'Puppet'])


if __name__ == '__main__':
    unittest.main()

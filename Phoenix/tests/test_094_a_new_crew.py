"""0.9.4: found by making four people from the first page and taking them down into the Prelude by hand."""
import copy, json, os, random, unittest

from phoenix import dice, game, own, rules


def person(**k):
    r = {'Chair': 0, 'Name': 'Otto', 'Skills': ['Acrobatics', 'Stealth', 'Perception', 'Sleight of Hand'], 'Origin': 'Vaultborn', 'Saw': 'x', 'Affinity': 'High', 'Feels': 'y',
         'Class': 'Riftwalker', 'Teacher': 'Mags', 'Fate': 'Missing', 'Power': 'The Syndicate', 'Owe': 'z', 'Thing': 'a token', 'Bond': 'b', 'How': 'array',
         'Scores': {'DEX': 15, 'WIS': 14, 'CON': 13, 'INT': 12, 'CHA': 10, 'STR': 8}, 'Plus2': 'DEX', 'Plus1': 'CON', 'Hue': 'gold'}
    r.update(k)
    from phoenix import paths
    r.setdefault('Path', paths.PATHS[r['Class']][0])               # 0.10.0
    r.setdefault('Flaws', [])
    return r


def pages(n=4, page='last', who=3):
    names = ('Otto', 'Vesna', 'Bettina', 'Samira')
    return {'Page': page, 'Who': who, 'N': n, 'Chairs': list(range(n)), 'Fix': False, 'Why': '',
            'People': {str(i): person(Chair=i, Name=names[i], Hue=own.SEAT[i]) for i in range(n)}}


class Skills(unittest.TestCase):
    def test_every_skill_goes_by_the_books_ability_everywhere(self):
        for s, ab in own.SKILLS.items():
            self.assertEqual(rules.SKILL_ABILITY[s], ab.lower(), s)
            self.assertEqual(game.data('iconics')['SkillAbility'][s], ab, s)

    def test_nobody_leans_on_somebody_with_their_intelligence(self):
        h = {'Skills': {}, 'Abilities': {'STR': 10, 'DEX': 10, 'CON': 10, 'INT': 18, 'WIS': 10, 'CHA': 6}}
        self.assertEqual(game.skill_bonus(h, 'Intimidation')[0], -2)

    def test_every_skill_says_what_it_is_for(self):
        M = own.words()['More']['skills']
        self.assertEqual(set(M['what']), set(own.SKILLS))
        for s, (what, often) in M['what'].items():
            self.assertIn(often, M['often'])
            self.assertTrue(what.endswith('.') and len(what) < 105, s)

    def test_what_nobody_knows_is_said(self):
        o = pages()
        self.assertIn('Tech', own.nobody_knows(o))
        self.assertNotIn('Stealth', own.nobody_knows(o))
        for i, s in enumerate((['Tech', 'Persuasion'], ['Insight', 'Investigation'], ['Athletics', 'Vaultlore'], ['Stealth', 'Perception'])):
            o['People'][str(i)]['Skills'] = s
        self.assertEqual(own.nobody_knows(o), '')
        o['People']['0']['Skills'] = ['Persuasion']
        self.assertIn('trained in Tech, and it is', own.nobody_knows(o))


class Pages(unittest.TestCase):
    def test_a_teacher_who_lives_did_not_die_that_night(self):
        for fate, no in (('Alive', 'died'), ('Missing', 'died'), ('Dead', 'missing')):
            o = pages(page='beside', who=0)
            o['People']['0']['Fate'] = fate
            self.assertFalse([p for p in own.picks(o) if 'teacher' in p and no in p], fate)
            self.assertEqual(len(own.picks(o)), len(set(own.picks(o))))

    def test_a_face_is_the_way_back(self):
        st = {'Screen': 'own', 'Own': pages()}
        own.act(st, 'see|1')
        self.assertEqual((st['Own']['Page'], st['Own']['Who']), ('here', 1))
        self.assertIsNone(own.onward(st['Own']))
        own.act(st, 'next')
        self.assertEqual(st['Own']['Page'], 'last')             # not all nine pages of the third one again

    def test_the_next_one_is_whoever_is_not_made_yet(self):
        st = {'Screen': 'own', 'Own': pages(page='here', who=0)}
        del st['Own']['People']['2']
        own.act(st, 'next')
        self.assertEqual((st['Own']['Page'], st['Own']['Who']), ('where', 2))

    def test_nobody_half_made_is_seen(self):
        st = {'Screen': 'own', 'Own': pages()}
        st['Own']['People']['1']['Name'] = ''
        own.act(st, 'see|1')
        self.assertEqual(st['Own']['Page'], 'last')
        for junk in ('see|9', 'see|x', 'see|-1'):
            own.act(st, junk)
            self.assertEqual(st['Own']['Page'], 'last')


class Mending(unittest.TestCase):
    def st(self, cls='Breach Medic'):
        st = game.new_game(4)
        o = pages()
        o['People']['1'].update({'Class': cls, 'Skills': ['Insight', 'Perception']})
        st['Crew'] = own.crew(o)
        st['Screen'], st['Part'] = 'part', 3
        return st

    def test_a_medic_sees_to_the_worst_hurt_between_two_rooms(self):
        st = self.st()
        self.assertEqual(game.mend_options(st), [])
        st['Crew'][0]['Hp'], st['Crew'][3]['Hp'] = 20, 5
        cmd = game.mend_options(st)[0][1]
        game.act(st, cmd)
        self.assertGreater(st['Crew'][3]['Hp'], 5)
        self.assertEqual(st['Crew'][1]['MedkitLeft'], st['Crew'][1]['Medkit']['Dice'] - 2)
        self.assertEqual(st['Screen'], 'part')
        for _ in range(9):
            left = [c for _, c in game.mend_options(st) if 'kit' in c]
            if not left:
                break
            game.act(st, left[0])
        self.assertTrue(all(h['Hp'] <= h['MaxHp'] for h in st['Crew']))
        self.assertGreaterEqual(st['Crew'][1]['MedkitLeft'], 0)

    def test_the_med_patches_can_be_put_on_and_there_are_two(self):
        st = self.st('Null-Tech')
        st['Crew'][2]['Hp'] = 1
        self.assertEqual(game.mend_options(st), [])
        st['Flags'].append('cache-found')                       # a save from before 0.9.4 has the flag and no count
        for n in (1, 0):
            st['Crew'][2]['Hp'] = 1
            game.act(st, 'mend:patch')
            self.assertEqual(st['Patches'], n)
        st['Crew'][2]['Hp'] = 1
        self.assertEqual(game.mend_options(st), [])
        game.act(st, 'mend:patch')
        self.assertEqual(st['Crew'][2]['Hp'], 1)

    def test_with_your_own_dice_it_asks(self):
        st = self.st()
        st['Crew'][3]['Hp'] = 5
        dice.hand = dice.Hand([])
        try:
            with self.assertRaises(dice.YourRoll) as c:
                game.act(st, 'mend:kit|Vesna')
        finally:
            dice.hand = None
        self.assertEqual((c.exception.ask['N'], c.exception.ask['Sides']), (2, 6))


class Levels(unittest.TestCase):
    def test_from_level_five_there_are_two_blows(self):
        for crew in ('own', 'iconic'):
            st = game.new_game(3)
            o = pages()
            o['People']['0'].update({'Class': 'Breacher', 'Skills': ['Athletics', 'Tech']})
            st['Crew'] = own.crew(o) if crew == 'own' else [game.make_hero(h) for h in game.data('iconics')['Crew']]
            for to, n in ((4, 1), (5, 2)):
                said = game.level_up(st, to)
                self.assertEqual(len(said), 4)
                h = next(x for x in st['Crew'] if x['Name'] in ('Otto', 'Jonah Cross'))
                self.assertEqual(h.get('Blows', 1), n)
                self.assertEqual('two blows a turn' in ' '.join(said), n == 2)
            st['Part'], st['FightNext'] = 16, {'Id': 'p16-listening', 'First': True}
            game.fight_start(st)
            st['Fight']['Turn'] = st['Fight']['Order'].index(h['Name'])
            st['Out'] = []
            game.fight_act(st, 'atk:0')
            self.assertEqual(len([l for l in st['Out'] if l.startswith('[ROLL] %s, ' % h['Name'])]), 2, st['Out'])

    def test_a_level_says_what_it_brought(self):
        st = game.new_game(3)
        st['Crew'] = [game.make_hero(h) for h in game.data('iconics')['Crew']]
        for to in (4, 5, 6):
            for l in game.level_up(st, to):
                self.assertRegex(l, r'^[A-Z][\w ]+: \d+ hit points, from \d+')
        self.assertEqual(game.level_up(st, 6), [])


class Said(unittest.TestCase):
    def test_dice_read_as_words(self):
        dice.seed(1)
        self.assertEqual(str(dice.Faces([3])), '3')
        self.assertEqual('%s' % dice.Faces([3, 4, 6]), '3, 4 and 6')
        self.assertEqual(json.loads(json.dumps(dice.Faces([3, 4]))), [3, 4])

    def test_no_brackets_in_the_whole_prelude(self):
        seen = 0
        for seed in range(6):
            R, st = random.Random(seed), game.new_game(seed)
            for _ in range(900):
                op = [c for _, c in game.options(st) if c not in ('restart', 'tocity')]
                if not op or st['Screen'] == 'end':
                    break
                game.act(st, R.choice(op))
                for l in st['Out']:
                    self.assertNotRegex(l, r'\[\d')
                    seen += 1
        self.assertGreater(seen, 1000)

    def test_a_way_in_has_its_number_and_no_letter(self):
        st = game.new_game(1)
        st['Crew'], st['Screen'] = [game.make_hero(h) for h in game.data('iconics')['Crew']], 'part'
        for i, p in enumerate(game.data('parts')['Parts']):
            st['Part'] = i
            if p.get('Approaches') and not p.get('Downtime') and not p.get('NoRoll'):
                for t, _ in game.options(st):
                    self.assertNotRegex(t, r'^([A-Z]|LOUD): ')


if __name__ == '__main__':
    unittest.main()

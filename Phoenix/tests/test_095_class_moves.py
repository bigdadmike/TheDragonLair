"""0.9.5: the class moves (Gandor 12-23 00:54), a full clock, the breach in a street fight, and the markets."""
import copy, os, random, tempfile, unittest

from phoenix import city, dice, game, market, moves, nights, own, rules
from test_094_a_new_crew import person

NAMES = ('Otto', 'Vesna', 'Bettina', 'Samira')


def made(*classes, level=3, **k):
    out = []
    for i, c in enumerate(classes):
        r = person(Origin='Riftborn', Class=c, Chair=i, Name=NAMES[i], Skills=list(own.CLASSES[c]['skills'][:own.CLASSES[c]['n']]), **k)
        own.place(r, own.ARRAY)
        out.append(r)
    return out


def fight(fid, crew, seed=5, style='thick'):
    st = game.new_game(seed)
    st['Style'], st['Crew'] = style, crew
    st['Part'] = next(i for i, p in enumerate(game.data('parts')['Parts']) if p['Id'] == fid.split('-')[0]) if fid != 'echoes' else 2
    st['Screen'], st['FightNext'] = 'fight', {'Id': fid, 'First': True, 'FoesFirst': False, 'Joins': None}
    game.fight_start(st)
    st['Fight'].pop('Surprise', None)
    st['Out'] = []
    return st


def heroes(*classes, level=3):
    return [game.make_hero(own.hero(r, level)) for r in made(*classes)]


def turn(st, name):
    st['Fight']['Turn'] = st['Fight']['Order'].index(name)
    return game.hero(st, name)


class Loaded(object):
    """The dice of this game, one after another as given; after that they are thrown."""
    def __init__(self, *faces):
        self.faces = list(faces)

    def __enter__(self):
        self.was = dice.d
        dice.d = lambda sides: self.faces.pop(0) if self.faces else self.was(sides)
        return self

    def __exit__(self, *a):
        dice.d = self.was


class Who(unittest.TestCase):
    def test_who_has_what_and_from_when(self):
        four = [game.make_hero(h) for h in game.data('iconics')['Crew']]
        self.assertFalse([h['Name'] for h in four if moves.dodges(h)])
        for h in four:
            h['Level'] = 5
        self.assertEqual([h['Name'] for h in four if moves.dodges(h)], ['Marcus Antonius'])
        self.assertEqual([moves.known(n) for n in range(3, 11)], [3, 3, 4, 4, 5, 5, 6, 6])
        nyx = four[3]
        self.assertEqual(moves.programs(dict(nyx, Level=3)), ('Ghost Loop', 'Lockbreak', 'Firewall'))
        self.assertEqual(moves.programs(four[0]), ())
        r = made('Technomancer')[0]
        self.assertEqual(moves.programs(own.hero(r, 3)), moves.USUAL)
        self.assertEqual(moves.programs(own.sheet(r, 9))[:3], moves.USUAL)
        self.assertEqual(len(set(moves.programs(own.sheet(r, 9)))), 6)

    def test_everybody_with_a_move_has_words_for_it_in_both_places(self):
        for c in own.CLASSES:
            r = made(c)[0]
            a, b = moves.words(own.hero(r, 5)), moves.words(own.sheet(r, 7), city=True)
            self.assertTrue(a and b, c)
            self.assertFalse([x for x in a + b if '%' in x or 'None' in x or len(x) > 150], c)
            new = ('Uncanny', 'Ghost Step', 'Purge', 'field', 'Programs')
            self.assertEqual(any(w in x for w in new for x in a), c in ('Vaultbreaker', 'Riftwalker', 'Null-Tech', 'Technomancer', 'Breach Medic'), c)
        self.assertEqual(set(moves.PROG_WORDS), set(moves.PROGRAMS))


class InThePrelude(unittest.TestCase):
    def test_the_first_blow_of_a_round_does_half_and_the_second_does_not(self):
        crew = heroes('Vaultbreaker', 'Riftblade', 'Breacher', 'Null-Tech', level=5)
        st = fight('p10-security', crew)
        for h in crew[1:]:
            h['Down'] = True
        h = crew[0]
        hp = h['Hp']
        with Loaded(1, 15, 1, 15, 1, 2):                           # who, and the d20; the third misses
            game.foes_act(st)
        took = [x['Dmg'][2] for x in st['Fight']['Foes']]
        self.assertEqual(hp - h['Hp'], took[0] // 2 + took[1])
        self.assertEqual(sum('Uncanny Dodge' in x for x in st['Out']), 1)

    def test_ghost_step_hides_and_the_blow_has_advantage_once(self):
        crew = heroes('Riftwalker', 'Riftblade', 'Breacher', 'Null-Tech')
        crew[0]['Own']['Path'] = 'Metasphere Oracle'             # 0.10.0: a Breachwalker steps out of reach of guns too
        st = fight('p10-security', crew)
        h = turn(st, 'Otto')
        at = st['Fight']['Turn']
        cmds = [c for _, c in game.options(st)]
        self.assertIn('ghost:hide', cmds)
        self.assertNotIn('ghost:away', cmds)                     # they have guns, all of them
        with Loaded(19):
            game.act(st, 'ghost:hide')
        self.assertTrue(h['Unseen'])
        self.assertEqual(st['Fight']['Turn'], at)                 # the turn is still theirs
        self.assertNotIn('ghost:hide', [c for _, c in game.options(st)])
        self.assertIn('advantage: unseen', next(t for t, c in game.options(st) if c.startswith('atk:')))
        game.act(st, 'atk:0')
        self.assertTrue(any('advantage' in x for x in st['Out']))
        self.assertFalse(h.get('Unseen'))

    def test_nobody_picks_somebody_they_cannot_see_or_reach(self):
        crew = heroes('Riftwalker', 'Riftblade', 'Breacher', 'Null-Tech')
        for fid, cmd in (('p10-security', 'ghost:hide'), ('p6-stalkers', 'ghost:away')):
            for seed in range(12):
                st = fight(fid, copy.deepcopy(crew), seed)
                h = turn(st, 'Otto')
                with Loaded(19):
                    game.act(st, cmd)
                st['Out'] = []
                game.foes_act(st)
                self.assertFalse([x for x in st['Out'] if ' at Otto' in x])
                self.assertFalse(h.get('Unseen') or h.get('Away') or h.get('Bonus'))
        for h in crew[1:]:                                       # with nobody else up they find them
            h['Down'] = True
        st = fight('p10-security', crew)
        for h in st['Crew'][1:]:
            h['Down'] = True
        turn(st, 'Otto')
        with Loaded(19):
            game.act(st, 'ghost:hide')
        st['Out'] = []
        game.foes_act(st)
        self.assertTrue([x for x in st['Out'] if ' at Otto' in x])

    def test_the_field_is_raised_and_is_not_free(self):
        crew = heroes('Null-Tech', 'Riftblade', 'Breacher', 'Technomancer')
        st = fight('p5-container', crew)
        hz = game.data('parts')['Fights']['p5-container']['Hazard']
        self.assertEqual(game.shielded(st, crew[1], 9), 9)
        turn(st, 'Otto')
        game.act(st, 'field')
        self.assertEqual((game.fields(crew[0]), st['Fight']['Field']), (1, 'Otto'))
        self.assertEqual(game.shielded(st, crew[1], 9), 4)
        self.assertNotIn('field', [c for _, c in game.options(st)])
        st['Out'] = []
        game.hazard(st, hz)
        self.assertTrue(any('advantage' in x for x in st['Out']))
        crew[0]['Down'] = True
        self.assertEqual(game.shielded(st, crew[1], 9), 9)
        crew[0]['Down'] = False
        for _ in range(2):
            crew[0]['FieldsLeft'] = 0
            st = fight('p5-container', crew)
            turn(st, 'Otto')
            self.assertNotIn('field', [c for _, c in game.options(st)])
        game.long_rest(st)
        self.assertEqual(game.fields(crew[0]), 2)
        crew[0]['Own']['Path'] = 'Saboteur'                      # 0.10.0: a Warden raises it anywhere
        st = fight('p10-security', crew)                          # nothing of the breach in this one
        turn(st, 'Otto')
        self.assertNotIn('field', [c for _, c in game.options(st)])

    def test_firewall_turns_a_near_hit_and_never_a_sure_one(self):
        crew = [game.make_hero(h) for h in game.data('iconics')['Crew']]
        st = fight('p10-security', crew)
        for h in crew[:3]:
            h['Down'] = True
        nyx, foe = crew[3], st['Fight']['Foes'][0]
        for x in st['Fight']['Foes'][1:]:
            x['Hp'] = 0
        need = nyx['Ac'] - foe['Atk']
        for face, hurts, runs in ((need + 1, False, 1), (need + 2, True, 1), (need, False, 0), (need, True, 0)):
            hp, st['Out'] = nyx['Hp'], []
            with Loaded(1, face, 1):
                game.foes_act(st)
            self.assertEqual((nyx['Hp'] < hp, game.runs(nyx)), (hurts, runs), face)
        game.short_rest(st, 'none')
        self.assertEqual(game.runs(nyx), 2)

    def test_scrambler_and_puppet(self):
        crew = heroes('Technomancer', 'Riftblade', 'Breacher', 'Null-Tech')
        crew[0]['Own']['Programs'] = ['Scrambler', 'Puppet', 'Lockbreak']
        st = fight('p10-security', crew)
        turn(st, 'Otto')
        cmd = next(c for _, c in game.options(st) if c.startswith('scram:'))
        with Loaded(1):
            game.act(st, cmd)
        foe = st['Fight']['Foes'][int(cmd.split(':')[1])]
        self.assertTrue(foe.get('Scrambled'))
        st['Out'] = []
        game.foes_act(st)
        self.assertTrue(any('scrambled' in x for x in st['Out']))
        self.assertFalse(foe.get('Scrambled'))
        st['Turrets'] = 1
        crew[0].pop('RunsLeft', None)
        st = fight('p7-gate', crew)
        fd = game.data('parts')['Fights']['p7-gate']
        st['Fight']['Foes'].append(dict(fd['Turrets']['Foe'], Id=9, Name='turret Z', MaxHp=5))
        turn(st, 'Otto')
        self.assertIn('sealrun', [c for _, c in game.options(st)])
        with Loaded(20):
            game.act(st, 'puppet:9')
        self.assertNotIn(9, [x['Id'] for x in game.standing_foes(st)])
        self.assertTrue(any("Otto's turret Z" in x for x in st['Out']))

    def test_a_program_eases_a_check_and_comes_back_when_it_is_not_taken(self):
        crew = [game.make_hero(h) for h in game.data('iconics')['Crew']]
        for mine in (False, True):
            st = game.new_game(5)
            st['Style'], st['Crew'], st['OwnDice'] = 'thick', copy.deepcopy(crew), mine
            st['Part'], st['Screen'] = 1, 'assign'
            st['Approach'], st['Assign'], st['Rolls'], st['Help'], st['Progs'] = 'quiet', {}, {}, None, {}
            cmds = [c for _, c in game.options(st)]
            self.assertIn('prog:Marcus Antonius|Stealth', cmds)
            game.act(st, 'prog:Marcus Antonius|Stealth')
            nyx = game.hero(st, 'Nyx')
            self.assertEqual(game.runs(nyx), 1)
            if mine:
                self.assertTrue(game.helped(st, 'Marcus Antonius'))
                game.act(st, 'unpick')
                self.assertEqual(game.runs(nyx), 2)
                self.assertFalse(game.helped(st, 'Marcus Antonius'))
            else:
                self.assertTrue(any('advantage' in x for x in st['Out']))
                self.assertIn('Marcus Antonius', st['Rolls'])

    def test_purge_between_two_rooms(self):
        crew = heroes('Breach Medic', 'Riftblade', 'Breacher', 'Technomancer')
        st = game.new_game(5)
        st['Style'], st['Crew'], st['Part'], st['Screen'] = 'thick', crew, 1, 'part'
        self.assertFalse([c for _, c in game.options(st) if 'purge' in c])
        crew[2]['Strain'] = 3
        for left in (2, 1):
            game.act(st, 'mend:purge|Otto')
        self.assertEqual(crew[2]['Strain'], 1)
        self.assertFalse([c for _, c in game.options(st) if 'purge' in c])
        game.long_rest(st)
        self.assertEqual(crew[0].get('PurgesLeft'), None)

    def test_the_second_blow_is_asked_for_by_name(self):
        crew = heroes('Riftblade', 'Vaultbreaker', 'Breacher', 'Null-Tech', level=5)
        st = fight('p10-security', crew)
        turn(st, 'Otto')
        dice.hand, asked = dice.Hand([2]), []
        try:
            game.act(st, 'atk:0')
        except dice.YourRoll as y:
            asked.append(y.ask['What'])
        finally:
            dice.hand = None
        self.assertIn('the second blow', asked[0])

    def test_jonahs_charges_come_back_with_a_night(self):
        st = game.new_game(5)
        st['Crew'] = [game.make_hero(h) for h in game.data('iconics')['Crew']]
        st['Crew'][2]['ChargesLeft'] = 0
        game.long_rest(st)
        self.assertEqual(st['Crew'][2].get('ChargesLeft', st['Crew'][2]['Charges']), 3)


class InTheCity(unittest.TestCase):
    def test_a_fight_with_them_is_kinder_than_one_without(self):
        def downs(on):
            was = moves.dodges, moves.programs
            if not on:
                moves.dodges, moves.programs = (lambda h: False), (lambda h: ())
            try:
                n = 0
                for s in range(150):
                    f = rules.Fight(rules.new_crew(level=8), [rules.foe(r, 'a guard') for r in (8, 7, 7)], dice=rules.Dice(s))
                    n += f.run()['downs']
                return n
            finally:
                moves.dodges, moves.programs = was
        self.assertLess(downs(True), downs(False))

    def test_the_breach_breaks_in_where_the_ground_is_thin(self):
        c = city.new_city(seed=3)
        for n, every in ((2, None), (5, 3), (8, 2), (9, 1)):
            c['flux']['the-underveil'] = n
            self.assertEqual(city.breach_in(c, 'the-underveil'), (every,) + city.BREACH if every else None)
        crew = rules.new_crew(level=8)
        f = rules.Fight(crew, [rules.foe(9, 'a guard')] * 2, hazard=(1,) + city.BREACH, dice=rules.Dice(2))
        f.run()
        self.assertGreater(f.breaches, 0)
        self.assertIn('The breach came up', city.breach_said(f))

    def test_the_field_goes_up_by_itself_and_runs_out(self):
        row = [rules.new_character('own%d' % r['Chair'], 6, own=r) for r in made('Null-Tech', 'Riftblade', 'Breacher', 'Technomancer')]
        for left in (2, 1, 0):
            f = rules.Fight(row, [rules.foe(6, 'a guard')] * 3, hazard=(1,) + city.BREACH, dice=rules.Dice(2))
            f.round()
            self.assertEqual((row[0]['fields_left'], f.fielded), (left, 'Otto'))
            for h in row:
                h['hp'] = h['hp_max']
        f = rules.Fight(row, [rules.foe(6, 'a guard')] * 3, hazard=(1,) + city.BREACH, dice=rules.Dice(2), bag={'dampener': {'day': 0}}, day=4)
        f.round()
        self.assertEqual((f.fielded, f.bag['dampener']['day']), ('the dampener', 4))
        rules.long_rest(row[0])
        self.assertNotIn('fields_left', row[0])

    def test_a_round_is_a_round_when_the_last_one_is_down(self):
        st = fight('p16-listening', heroes('Breacher', 'Null-Tech', 'Riftblade', 'Vaultbreaker', level=5))
        last = game.hero(st, st['Fight']['Order'][-1])
        for h in st['Crew']:
            h['Hp'] = h['MaxHp'] = 900
        last['Down'], last['Hp'] = True, 0
        want = st['Fight']['Round'] + 1
        for _ in range(3):
            if st['Fight']['Round'] == want:
                break
            game.fight_act(st, 'atk:%d' % st['Fight']['Foes'][0]['Id'])
        self.assertIn('-- Round %d --' % want, st['Out'])

    def test_two_who_fail_alike_are_not_told_alike(self):
        st = game.new_game(3)
        st['Style'], st['Crew'], st['Screen'] = 'thick', heroes('Breacher', 'Null-Tech', 'Riftblade', 'Vaultbreaker', level=4), 'part'
        st['Part'] = next(i for i, p in enumerate(game.data('parts')['Parts']) if p['Id'] == 'p11')
        st['Rolls'], st['Out'], st['Assign'] = {}, [], {}
        game.act(st, next(c for t, c in game.options(st) if t.startswith('Descend')))
        told = []
        with Loaded(2, 2, 2, 2):
            for h in list(st['Crew'])[:3]:
                game.act(st, next(c for t, c in game.options(st) if t.startswith(h['Name']) and 'rungs are missing' in t))
                told += st['Out']
        self.assertEqual(sum('A rung comes out' in x for x in told), 1, told)

    def test_a_street_fight_says_who_did_what(self):
        c = city.new_city(seed=3)
        c['crew'] = [rules.new_character('own%d' % r['Chair'], 7, own=r) for r in made('Vaultbreaker', 'Breach Medic', 'Technomancer', 'Breacher')]
        said = ''
        for _ in range(12):
            out = []
            nights.fight(c, [7, 6, 6], 'a guard', out, 'the-underveil')
            self.assertTrue(out[-2].startswith('THE FIGHT: '))              # 0.10.3: after its rounds, which are told now
            said += out[-1]
            for h in c['crew']:
                rules.long_rest(h)
        for w in ('dealt the most damage', 'saw it coming', 'Firewall turned', 'back into people'):
            self.assertIn(w, said)

    def test_purge_in_the_morning(self):
        c = city.new_city(seed=3)
        c['crew'] = [rules.new_character('own%d' % r['Chair'], 6, own=r) for r in made('Breach Medic', 'Riftblade', 'Breacher', 'Technomancer')]
        c['crew'][1]['strain'], c['crew'][2]['strain'] = 3, 1
        out = []
        city.purge(c, out)
        self.assertEqual(sum(h['strain'] for h in c['crew']), 1)
        self.assertEqual(len(out), 1)

    def test_a_full_clock_goes_off_and_no_job_sets_it_back(self):
        c = city.new_city(seed=3, clocks={'project-abyss': 6})
        self.assertEqual(city.clock_move(c, 'project-abyss', -1, 'a job'), [])
        self.assertEqual(c['clocks']['project-abyss'], 6)
        out = []
        city._dawn(c, out)
        self.assertIn('project-abyss', c['filled'])
        self.assertTrue(any('PROJECT ABYSS' in x for x in out))

    def test_the_prelude_s_full_clock_has_happened_on_the_first_morning(self):
        st = game.new_game(5)
        st['Style'], st['Crew'] = 'thick', [game.make_hero(h) for h in game.data('iconics')['Crew']]
        for n in (5, 6):
            st['Clocks']['Abyss'] = n
            c = city.from_prelude(st)
            self.assertEqual('project-abyss' in c['filled'], n == 6)
            self.assertEqual(any('PROJECT ABYSS' in x for x in c['log']), n == 6)


class ThePage(unittest.TestCase):
    def test_only_a_technomancer_is_asked_for_programs(self):
        for c in own.CLASSES:
            r = made(c)[0]
            self.assertEqual('programs' in own.pages(r), c == 'Technomancer')
            o = {'Page': 'skills', 'Who': 0, 'N': 4, 'Chairs': [0, 1, 2, 3], 'Fix': False, 'Why': '', 'Mind': 5, 'People': {'0': r}}
            r['Free'], r['Trait'] = None, None
            own.next_(o)
            self.assertEqual(o['Page'], 'programs' if c == 'Technomancer' else 'path')
            st = {'Screen': 'own', 'Own': o}
            own.back(st)
            self.assertEqual(o['Page'], 'skills')

    def test_three_are_picked_and_given_back(self):
        r = made('Technomancer')[0]
        o = {'Page': 'programs', 'Who': 0, 'N': 4, 'Chairs': [0, 1, 2, 3], 'Fix': False, 'Why': '', 'Mind': 5, 'People': {'0': r}}
        st = {'Screen': 'own', 'Own': o}
        for k in moves.PROGRAMS[:4]:
            own.act(st, 'prog|' + k)
        self.assertEqual(r['Programs'], list(moves.PROGRAMS[:3]))
        self.assertTrue(own.done(o))
        own.act(st, 'prog|' + moves.PROGRAMS[0])
        self.assertFalse(own.done(o))
        own.suggest(o)
        self.assertEqual(len(set(r['Programs'])), 3)
        self.assertEqual(set(own.words()['More']['programs']['what']), set(moves.PROGRAMS))
        r['Class'] = 'Riftwalker'
        own.tidy(r)
        self.assertNotIn('Programs', r)


class TheMarket(unittest.TestCase):
    def at(self, where, credits=3000, act=1):
        c = city.new_city(seed=3, credits=credits)
        c['at'] = where
        return c

    def cmds(self, c):
        return [o['cmd'] for o in city.options(c)]

    def test_it_opens_where_the_tables_say_and_takes_no_part_of_the_day(self):
        c = self.at('the-forgotten-plaza')
        self.assertNotIn('market', self.cmds(c))
        c = self.at('the-underveil')
        part, n = c['part'], len(city.options(c))
        for cmd in ('market', 'market leave'):
            city.act(c, cmd)
        self.assertEqual((c['part'], len(city.options(c)), 'market' in c), (part, n, False))
        ids = [x['Id'] for d in ('elysium_drift', 'new_jerusalem', 'havnholm') for x in game.data('city_' + d)['Districts']]
        self.assertFalse([x for x in market.SHOPS if x not in ids])

    def test_buying_costs_what_it_says_and_does_what_it_says(self):
        c = self.at('the-underveil')
        h = c['crew'][3]
        ac = h['ac']
        city.act(c, 'market')
        n = market.cost(c, 'subdermal')
        self.assertIn('%d cr' % n, next(o['label'] for o in city.options(c) if o['cmd'] == 'market buy subdermal'))
        city.act(c, 'market buy subdermal')
        city.act(c, 'market for Nyx')
        self.assertEqual((c['credits'], h['ac']), (3000 - n, ac + 1))
        city.act(c, 'market buy subdermal')
        self.assertIsNone(next(o['cmd'] for o in city.options(c) if o['label'].startswith('Nyx')))
        city.act(c, 'market back')
        city.act(c, 'market buy socket')
        city.act(c, 'market for Jonah Cross')
        before = rules.skill_bonus(c['crew'][2], 'Insight')
        city.act(c, 'market chip Insight')
        self.assertEqual(rules.skill_bonus(c['crew'][2], 'Insight'), before + rules.prof(6))

    def test_it_stays_with_them_at_the_next_level_and_through_a_save(self):
        c = self.at('the-underveil')
        for cmd in ('market', 'market buy subdermal', 'market for Nyx', 'market buy interface', 'market for Nyx', 'market buy dampener', 'market leave'):
            city.act(c, cmd)
        bare = rules.new_character('nyx', 7)
        new = rules.resheet(c['crew'], 7)[3]
        self.assertEqual((new['ac'], new['skills']['Metasphere']), (bare['ac'] + 1, bare['skills']['Metasphere'] + 1))
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, 'c.json')
            city.save_city(c, p)
            b = city.load_city(p)
        self.assertEqual((b['crew'][3]['ac'], b['crew'][3]['gear'], b['bag']), (c['crew'][3]['ac'], c['crew'][3]['gear'], c['bag']))

    def test_there_is_only_so_much_room_in_a_body(self):
        c = self.at('the-underveil')
        h = c['crew'][3]
        city.act(c, 'market')
        for i in range(market.slots(h)):
            city.act(c, 'market buy socket')
            city.act(c, 'market for Nyx')
            city.act(c, 'market chip %s' % market.chips(h)[0])
        self.assertEqual(market.worn(h), market.slots(h))
        city.act(c, 'market buy socket')
        self.assertIsNone(next(o['cmd'] for o in city.options(c) if o['label'].startswith('Nyx')))

    def test_a_vial_once_a_day_and_grenades_three(self):
        c = self.at('the-underveil')
        c['crew'][1]['strain'] = 3
        for cmd in ('market', 'market buy vial', 'market for Flavia Orsini'):
            city.act(c, cmd)
        self.assertEqual(c['crew'][1]['strain'], 2)
        self.assertNotIn('market buy vial', self.cmds(c))
        c = self.at('the-outer-districts')
        city.act(c, 'market')
        for _ in range(3):
            city.act(c, 'market buy grenade')
        self.assertEqual(c['bag']['grenade'], 3)
        self.assertNotIn('market buy grenade', self.cmds(c))
        f = rules.Fight(c['crew'], [rules.foe(6, 'a guard')] * 2, dice=rules.Dice(2), bag=c['bag'])
        f.round()
        self.assertEqual(c['bag']['grenade'], 2)
        self.assertTrue(any('grenade' in x for x in f.log))

    def test_whoever_hates_you_does_not_sell_to_you(self):
        c = self.at('the-underveil')
        c['standing']['Syndicate'] = -9
        self.assertNotIn('market', self.cmds(c))
        self.assertTrue([o for o in city.options(c) if o['label'].startswith('The market: nobody')])

    def test_no_words_have_a_hole_in_them(self):
        for d in market.SHOPS:
            self.assertIn(d, market.SAY['door'])
        for gid, g in market.GOODS.items():
            self.assertIn(gid, market.SAY)


if __name__ == '__main__':
    unittest.main()

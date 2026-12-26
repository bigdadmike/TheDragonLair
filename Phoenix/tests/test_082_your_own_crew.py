"""GEM-715 (0.8.2): make your own crew. The sheets, the pages, the window, the saves, and the way to the city."""
import json
import os
import random
import sys
import tempfile
import unittest

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..'), os.path.join(HERE, '..', 'view')]

import pygame  # noqa: E402

import door  # noqa: E402
import own as ownview  # noqa: E402
import play  # noqa: E402
from phoenix import city, dice, game, nights, own, rules, saves  # noqa: E402

S = lambda *a: dict(zip(own.AB, a))
FOUR = {'marcus': dict(Chair=0, Name='Marcus Antonius', Origin='Human', Affinity='Low', Class='Vaultbreaker', Scores=S(8, 15, 13, 14, 12, 10), Plus2='DEX', Plus1='CON',
                       Skills=['Investigation', 'Perception', 'Stealth', 'Vaultlore'], Free='Tech'),
        'flavia': dict(Chair=1, Name='Flavia Orsini', Origin='Human', Affinity='Moderate', Class='Riftblade', Scores=S(15, 14, 13, 8, 13, 10), Plus2='STR', Plus1='CON',
                       Skills=['Acrobatics', 'Insight'], Free='Stealth'),
        'jonah': dict(Chair=2, Name='Jonah Cross', Origin='Human', Affinity='Low', Class='Breacher', Scores=S(15, 14, 13, 10, 8, 13), Plus2='STR', Plus1='CON',
                      Skills=['Athletics', 'Sleight of Hand'], Free='Persuasion'),
        'nyx': dict(Chair=3, Name='Nyx', Origin='Synthetic', Affinity='Low', Class='Technomancer', Scores=S(8, 14, 13, 15, 12, 10), Plus2='INT', Plus1='DEX', Skills=['Stealth', 'Sleight of Hand'])}


def at_the_door(seed=5, mine=False, style='thick'):
    st = game.new_game(seed)
    st['Style'], st['OwnDice'], st['Screen'] = style, mine, 'crew'
    return st


def making(n=4, seed=5, chairs=(), **k):
    st = at_the_door(seed, **k)
    for c in ['crew:own', 'own:n|%d' % n, 'own:next'] + ['own:chair|%d' % x for x in chairs] + (['own:next'] if n < 4 else []):
        game.act(st, c)
    return st


def to(st, page):
    while st['Own']['Page'] != page:
        game.act(st, 'own:next' if own.done(st['Own']) else 'own:suggest')
    return st['Own'], own.person(st['Own'])


def finish(st):
    while st['Screen'] == 'own':
        game.act(st, 'own:next' if own.done(st['Own']) else 'own:suggest')
    return st


def person(cls, chair=0, **k):
    r = dict(Chair=chair, Name='Ilka Moreau', Origin='Human', Class=cls, Affinity='Low', Skills=list(own.CLASSES[cls]['skills'][:2]), Bond='x', Thing='a coin')
    own.place(r, own.ARRAY)
    from phoenix import paths
    r['Path'] = paths.PATHS[cls][0]                                # 0.10.0
    r.update(k)
    return r


class TheSheets(unittest.TestCase):
    def test_the_book_s_tables_give_the_four_their_own_rows(self):
        """Marcus, Flavia and Jonah to the last number at every level. Nyx too, but for Metasphere from level 5: the book counts proficiency twice.
        And Flavia but for what Gandor counted down for a made Riftblade in 0.8.4 (test_084_deepborn has those)."""
        for k, r in FOUR.items():
            for lv in range(3, 11):
                a, b = rules.sheet(k, lv), own.sheet(r, lv)
                for x in a:
                    if x == 'skills':
                        for s, v in a['skills'].items():
                            if (k, s) != ('nyx', 'Metasphere') or lv < 5:
                                self.assertEqual(b['skills'].get(s), v, (k, lv, s))
                    elif k == 'flavia' and x in ('hp_max', 'ac'):
                        continue
                    elif x == 'attack':
                        for s, v in a['attack'].items():
                            if (k, s) == ('flavia', 'edge'):
                                continue
                            self.assertEqual(b['attack'].get(s), v, (k, lv, s))
                    else:
                        self.assertEqual(b.get(x), a[x], (k, lv, x))

    def test_a_hero_of_the_prelude_is_the_book_s_too(self):
        for h, (k, r) in zip(game.data('iconics')['Crew'], FOUR.items()):
            m = own.hero(r)
            for x in ('Name', 'Abilities', 'Hp', 'Ac', 'Prof', 'Init', 'Affinity', 'Bp', 'Saves', 'Skills'):
                if k == 'flavia' and x in ('Hp', 'Ac'):
                    continue
                self.assertEqual(m[x], h[x], (k, x))
            self.assertEqual((m['Attack']['Bonus'], m.get('Charges'), m.get('Drone'), m.get('NetNative')), (h['Attack']['Bonus'], h.get('Charges'), h.get('Drone'), h.get('NetNative')))

    def test_every_class_and_origin_at_every_level(self):
        for cls in own.CLASSES:
            for o in own.ORIGINS:
                for lv in range(3, 11):
                    r = person(cls, Origin=o, Affinity=own.CAN[o][-1])
                    s, h = own.sheet(r, lv), own.hero(r, lv)
                    self.assertTrue(all(3 <= s[k.lower()] <= 20 for k in own.AB))
                    self.assertEqual((s['hp_max'], s['ac']), (h['Hp'], h['Ac']))
                    c = rules.new_character('own0', lv, own=r)
                    self.assertEqual(c['bp_max'], h['Bp'])
                    json.dumps(c)

    def test_no_score_goes_over_twenty_and_nothing_is_lost(self):
        r = person('Riftwalker', Scores=S(9, 18, 15, 16, 15, 10), Plus2='DEX', Plus1='CON')
        self.assertEqual([own.abilities(r, lv)[0]['DEX'] for lv in (3, 4, 8)], [20, 20, 20])
        self.assertEqual([own.abilities(r, lv)[0]['CON'] for lv in (3, 4, 8)], [16, 18, 20])

    def test_a_made_person_is_worth_the_chair(self):
        """Three fights in a row at level 3: whoever is swapped in, the crew loses within 5 in 100 of what the four lose."""
        def lost(keys, n=250):
            k = 0
            for i in range(n):
                D = rules.Dice(i)
                crew = [rules.new_character('own%d' % j, 3, own=x) if isinstance(x, dict) else rules.new_character(x, 3) for j, x in enumerate(keys)]
                for _ in range(3):
                    k += rules.Fight(crew, [rules.foe(3, 'F%d' % z) for z in range(3)], dice=D).run()['result'] == 'lost'
                    rules.after_fight(crew)
                    rules.crew_short_rest(crew, D)
            return 100.0 * k / n / 3
        base = lost(rules.ORDER)
        for cls, chair in (('Riftwalker', 0), ('Null-Tech', 1), ('Technowarlock', 2), ('Breach Medic', 3)):
            keys = list(rules.ORDER)
            keys[chair] = person(cls, chair, **({'Origin': 'Riftborn', 'Affinity': 'High'} if cls == 'Technowarlock' else {}))
            self.assertLess(abs(lost(keys) - base), 6, cls)


class ThePages(unittest.TestCase):
    def test_two_doors_and_the_four_are_the_first(self):
        st = at_the_door()
        self.assertEqual([c for _, c in game.options(st)], ['crew:iconic', 'crew:own'])
        game.act(st, 'crew:iconic')
        self.assertEqual([h['Name'] for h in st['Crew']], ['Marcus Antonius', 'Flavia Orsini', 'Jonah Cross', 'Nyx'])
        self.assertNotIn('Own', st)

    def test_one_of_yours_and_the_others_keep_their_chairs(self):
        st = finish(making(1, chairs=(2,)))
        self.assertEqual([h['Name'] for h in st['Crew']][:2] + [st['Crew'][3]['Name']], ['Marcus Antonius', 'Flavia Orsini', 'Nyx'])
        self.assertTrue(st['Crew'][2]['Own'])
        self.assertEqual(st['Cut']['Id'], 'cs1')

    def test_every_press_the_page_offers_does_no_harm(self):
        for seed in range(30):
            R, st, n = random.Random(seed), at_the_door(seed, mine=seed % 2 == 0), 0
            while st['Screen'] in ('crew', 'own'):
                o = game.options(st) if st['Screen'] == 'own' else [('', 'crew:own')]
                game.act(st, R.choice(o)[1] if n < 300 and R.random() < .8 else o[0][1])
                if st.get('Own') and R.random() < .1:
                    st = json.loads(json.dumps(st))
                n += 1
                self.assertLess(n, 3000)
            self.assertEqual(len({own.first(h['Name']) for h in st['Crew']}), 4)
            for h in st['Crew']:
                if h.get('Own'):
                    self.assertEqual(own.needs(h['Own']), (0, 0))
                    self.assertIn(h['Own']['Affinity'], own.CAN[h['Own']['Origin']])

    def test_an_origin_can_shut_an_affinity(self):
        st = making()
        o, r = to(st, 'changed')
        game.act(st, 'own:back')
        game.act(st, 'own:pick|Origin|Human')
        game.act(st, 'own:next')
        game.act(st, 'own:pick|Affinity|Low')
        game.act(st, 'own:back')
        game.act(st, 'own:pick|Origin|Riftborn')
        self.assertNotIn('Affinity', r)
        game.act(st, 'own:next')
        game.act(st, 'own:pick|Affinity|Low')
        self.assertNotIn('Affinity', r)

    def test_the_skills_come_out_right_and_can_be_given_back(self):
        st = making()
        to(st, 'taught')
        game.act(st, 'own:pick|Class|Technomancer')
        o, r = to(st, 'skills')
        self.assertIn('Metasphere', own.granted(r))
        self.assertFalse(own.can_skill(r, 'Metasphere'))
        first = [s for s in own.CLASSES['Technomancer']['skills'] if s not in own.granted(r)][:2]
        for s in first:
            game.act(st, 'own:skill|' + s)
        self.assertEqual((r['Skills'], own.needs(r)[0]), (first, 0))
        game.act(st, 'own:skill|' + first[0])
        self.assertEqual(r['Skills'], first[1:])

    def test_a_change_from_the_last_page_comes_back_to_it(self):
        st = making()
        o, r = to(st, 'here')
        game.act(st, 'own:suggest')
        game.act(st, 'own:fix|pockets')
        game.act(st, 'own:text|Thing|A Brass Key.')
        self.assertEqual(r['Thing'], 'a Brass Key')
        game.act(st, 'own:next')
        self.assertEqual(o['Page'], 'here')
        game.act(st, 'own:fix|taught')
        other = next(c for c in ('Riftblade', 'Technowarlock') if c != r['Class'])
        game.act(st, 'own:pick|Class|' + other)
        n = 0
        while o['Page'] != 'here':
            game.act(st, 'own:next' if own.done(o) else 'own:suggest')
            n += 1
        self.assertLess(n, 8)
        self.assertEqual(r['Class'], other)
        self.assertTrue(all(own.done(o, p) for p in own.PAGES))

    def test_two_people_cannot_have_one_name(self):
        st = making(1, chairs=(0,))
        o, r = to(st, 'here')
        for bad in ('Flavia Orsini', 'flavia Smith', 'Nyx', '   '):
            game.act(st, 'own:text|Name|' + bad)
            self.assertFalse(own.done(o), bad)
        game.act(st, 'own:text|Name|Marcus Reed')                    # his chair is empty now: the name is free
        self.assertTrue(own.done(o))

    def test_what_is_typed_cannot_break_a_line(self):
        st = making(1, chairs=(0,))
        to(st, 'pockets')
        game.act(st, 'own:text|Thing|{owner} [ROLL] | 100% <b> of\tit \\ ' + 'x' * 200)
        o, r = to(st, 'here')
        self.assertLessEqual(len(r['Thing']), own.LONG['Thing'])
        self.assertFalse(set('{}[]|<>\\\t') & set(r['Thing']))
        finish(st)
        for cid in game.data('cutscenes')['Cuts']:
            for f in game.data('cutscenes')['Cuts'][cid]['Frames']:
                t = game.cut_text(st, f['Text'])
                self.assertFalse([k for k in ('{pockets}', '{strangest}', '{owner}', '{reader}', '{diver}') if k in t], t)

    def test_your_own_four_dice_and_the_lowest_goes(self):
        st = making(mine=True)
        o, r = to(st, 'scores')
        for four in ('6543', '1666', '2222', '5551', '4444'):
            game.act(st, 'own:typed|' + four)
            self.assertFalse(r.get('Scores'))
        game.act(st, 'own:typed|12')                                  # not four yet
        self.assertEqual(len(r['Dice']), 5)
        game.act(st, 'own:typed|1234')
        self.assertEqual(sorted(r['Scores'].values()), sorted([15, 18, 6, 15, 12, 9]))
        game.act(st, 'own:typed|6666')
        self.assertEqual(len(r['Dice']), 6)
        game.act(st, 'own:array')
        self.assertEqual(sorted(r['Scores'].values()), sorted(own.ARRAY))
        game.act(st, 'own:mine')
        self.assertEqual(max(r['Scores'].values()), 18)

    def test_the_game_s_dice_are_shown_and_rolled_once(self):
        st = making()
        o, r = to(st, 'scores')
        game.act(st, 'own:roll')
        was = json.dumps(r['Dice'])
        game.act(st, 'own:roll')
        self.assertEqual(json.dumps(r['Dice']), was)
        self.assertEqual(sorted(r['Scores'].values()), sorted(own.rolled(x) for x in r['Dice']))
        self.assertEqual(r['Scores'][own.CLASSES[r['Class']]['order'][0]], max(r['Scores'].values()))

    def test_a_suggestion_does_not_touch_the_dice(self):
        st = making()
        was = dice.state()
        finish(st)
        self.assertEqual(dice.state(), was)


    def test_a_suggestion_leaves_what_you_have_said(self):
        for seed in range(20):
            st = making(seed=seed)
            o, r = to(st, 'taught')
            game.act(st, 'own:pick|Class|Null-Tech')
            game.act(st, 'own:suggest')
            self.assertEqual((r['Class'], own.done(o)), ('Null-Tech', True))
            game.act(st, 'own:suggest')                               # all said: another answer
            self.assertNotEqual(r['Class'], 'Null-Tech')


class TheirOwnEvening(unittest.TestCase):
    def crew(self, *who):
        st = finish(making())
        st['Crew'] = [game.make_hero(own.hero(dict(person(c, i), Name=n))) for i, (c, n) in enumerate(zip(who, ('Ilka M', 'Tomas H', 'Sefa A', 'Rook H')))]
        return st

    def fight(self, st, fid='p5-container'):
        st['Part'] = next(i for i, p in enumerate(game.data('parts')['Parts']) if p['Id'] == {'p5-container': 'p5', 'echoes': 'p3'}[fid])
        st['FightNext'] = {'Id': fid, 'First': True, 'FoesFirst': False, 'Joins': None}
        game.fight_start(st)
        st['Out'] = []
        return st

    def turn_of(self, st, name):
        st['Fight']['Turn'] = st['Fight']['Order'].index(name)
        return game.hero(st, name)

    def test_a_medkit_gets_somebody_up_and_runs_out(self):
        st = self.fight(self.crew('Breach Medic', 'Riftblade', 'Breacher', 'Technomancer'))
        h, low = self.turn_of(st, 'Ilka M'), game.hero(st, 'Tomas H')
        low['Hp'], low['Down'] = 0, True
        game.fight_act(st, 'atk:0')
        self.assertGreater(low['Hp'], 0)
        self.assertFalse(low['Down'])
        self.assertTrue(any("Ilka M's medkit, Tomas H" in x for x in st['Out']))
        self.assertEqual(h['MedkitLeft'], 4)
        for _ in range(2):
            self.turn_of(st, 'Ilka M')
            low['Hp'] = 1
            game.fight_act(st, 'atk:0')
        self.assertEqual(h['MedkitLeft'], 0)
        low['Hp'], st['Out'] = 1, []
        self.turn_of(st, 'Ilka M')
        game.medkit(st, h)
        self.assertEqual(st['Out'], [])

    def test_a_rite_says_its_numbers_and_spends_a_breach_point(self):
        st = self.fight(self.crew('Technowarlock', 'Riftblade', 'Breacher', 'Null-Tech'))
        h = self.turn_of(st, 'Ilka M')
        t = next(x for x, c in game.fight_options(st) if c == 'charge')
        self.assertIn('read a rite (two of them, DC 13 Dexterity, 3d6; 1 Breach Point of 2: +2; 4 left today)', t)
        game.fight_act(st, 'charge')
        self.assertEqual((h['BpLeft'], h['ChargesLeft']), (h['Bp'] - 1, 3))

    def test_a_null_tech_takes_the_edge_off_a_surge(self):
        st = self.fight(self.crew('Null-Tech', 'Riftblade', 'Breacher', 'Technomancer'))
        self.assertEqual(game.shielded(st, st['Crew'][1], 7), 7)            # 0.9.5: the field has to be raised (the book)
        st['Fight']['Field'] = st['Crew'][0]['Name']
        self.assertEqual(game.shielded(st, st['Crew'][1], 7), 3)
        self.assertEqual(game.shielded(st, st['Crew'][1], 7, 'Firewall surge'), 7)
        st['Crew'][0]['Down'] = True
        self.assertEqual(game.shielded(st, st['Crew'][1], 7), 7)

    def test_the_drone_goes_by_its_owner_s_name(self):
        for st, who in ((self.crew('Technomancer', 'Riftblade', 'Breacher', 'Null-Tech'), 'Ilka M'), (None, 'Nyx')):
            if st is None:
                st = at_the_door()
                game.act(st, 'crew:iconic')
            self.fight(st)
            self.turn_of(st, who)
            game.fight_act(st, 'atk:0')
            self.assertTrue(any("%s's drone" % who in x for x in st['Out']), st['Out'])

    def test_who_reads_and_who_dives(self):
        st = at_the_door()
        game.act(st, 'crew:iconic')
        self.assertEqual(game.cut_text(st, '{reader} {diver}'), 'Marcus Antonius Nyx')
        st['Part'] = next(i for i, p in enumerate(game.data('parts')['Parts']) if p['Id'] == 'int')
        self.assertTrue(any('sees Marcus, and sighs' in t for t in game.part_text(st)))
        st = self.crew('Riftblade', 'Vaultbreaker', 'Breacher', 'Technomancer')
        st['Crew'][1] = game.make_hero(own.hero(dict(person('Vaultbreaker', 1), Name='Tomas H', Skills=['Investigation', 'Stealth'])))
        st['Part'] = next(i for i, p in enumerate(game.data('parts')['Parts']) if p['Id'] == 'int')
        self.assertTrue(any('sees Tomas, and sighs' in t for t in game.part_text(st)))
        self.assertEqual(game.cut_text(st, '{diver}'), 'Rook H')
        st = self.crew('Riftblade', 'Vaultbreaker', 'Breacher', 'Null-Tech')
        self.assertIn(game.cut_text(st, '{diver}'), [h['Name'] for h in st['Crew']])

    def test_they_grow_as_the_four_do_and_keep_what_they_lived(self):
        st = self.crew('Breach Medic', 'Riftwalker', 'Technowarlock', 'Vaultbreaker')
        st['Crew'][0]['Strain'] = 3
        for lv in (4, 5, 6):
            game.level_up(st, lv)
        for h in st['Crew']:
            self.assertEqual((h['Level'], h['Hp'], h['HitDice']), (6, own.sheet(h['Own'], 6)['hp_max'], 6))
        self.assertEqual(st['Crew'][0]['Strain'], 3)
        self.assertEqual(st['Crew'][1]['Extra']['Dmg'], [2, 6, 0])

    def test_a_marcus_of_your_own_is_not_that_marcus(self):
        st = self.crew('Null-Tech', 'Riftblade', 'Breacher', 'Technomancer')
        st['Crew'][0] = game.make_hero(own.hero(dict(person('Null-Tech'), Name='Marcus Reed')))
        game.level_up(st, 4)
        self.assertEqual(st['Crew'][0]['MaxHp'], own.sheet(person('Null-Tech'), 4)['hp_max'])


class OnToTheCity(unittest.TestCase):
    def carried(self, seed=3):
        st = finish(making(3, seed, chairs=(0, 1, 3)))
        for lv in (4, 5, 6):
            game.level_up(st, lv)
        st['Crew'][0]['Strain'] = 2
        return st, city.from_prelude(st)

    def test_the_same_four_people_arrive(self):
        st, c = self.carried()
        self.assertEqual([h['name'] for h in c['crew']], [h['Name'] for h in st['Crew']])
        self.assertEqual(c['crew'][2]['key'], 'jonah')
        for h in (c['crew'][0], c['crew'][1], c['crew'][3]):
            self.assertEqual((h['level'], h['own']['Name']), (6, h['name']))
        self.assertEqual(c['crew'][0]['strain'], 2)

    def test_a_kept_city_has_them_still_and_they_still_grow(self):
        _, c = self.carried()
        d = city.from_plain(json.loads(json.dumps(city.to_plain(c))))
        a, b = city.to_plain(c), city.to_plain(d)
        a['needs'].pop('shards', 0)                                   # that list joined the one list
        self.assertEqual(json.dumps(a, sort_keys=True), json.dumps(b, sort_keys=True))
        for lv in (7, 8, 9, 10):
            d['crew'][:] = rules.resheet(d['crew'], lv)
        self.assertEqual([h['level'] for h in d['crew']], [10] * 4)
        self.assertEqual(d['crew'][0]['hp_max'], own.sheet(c['crew'][0]['own'], 10)['hp_max'])

    def test_every_class_can_stand_in_a_fight_at_every_level(self):
        for cls in own.CLASSES:
            for lv in range(3, 11):
                crew = [rules.new_character('own%d' % i, lv, own=dict(person(cls, i), Name='Q%d' % i)) for i in range(4)]
                f = rules.Fight(crew, [rules.foe(lv - 1, 'shard construct') for _ in range(3)], hazard=(2, 13, 2, 6), dice=rules.Dice(lv))
                f.run()
                self.assertTrue(f.log and all(' None' not in x for x in f.log))
                self.assertTrue(all(0 <= h['hp'] <= h['hp_max'] for h in crew))

    def test_nobody_is_covered_while_nobody_is_hurt(self):
        _, c = self.carried()
        c['great'] = {'where': 'karnak', 'then': None, 'title': 'x', 'ranks': [6], 'foes': [rules.foe(6, 'x')], 'rnd': 2, 'downs': 0}
        o = nights.stands(c)
        self.assertIsNone(o[2]['cmd'])
        self.assertIn('nobody is hurt', o[2]['label'])
        c['crew'][1]['hp'] -= 1
        self.assertEqual(nights.stands(c)[2]['cmd'], 'act2 stand cover')


class TheWindow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        cls.sc = pygame.display.set_mode((1024, 720))

    def view(self, st):
        v = play.View(self.sc, st)
        v.draw()
        return v

    def press(self, v, key, ch=''):
        v.key(pygame.event.Event(pygame.KEYDOWN, key=key, unicode=ch))
        v.draw()

    def test_every_page_draws_and_every_button_is_on_the_screen(self):
        for seed in range(6):
            st = at_the_door(seed, mine=seed % 2 == 0)
            v, n, R = self.view(st), 0, random.Random(seed)
            v.do('crew:own')
            while st['Screen'] == 'own' and n < 400:
                v.draw()
                for r, _ in v.buttons:
                    self.assertTrue(pygame.Rect(0, 0, 1024, 720).contains(r), r)
                for i, (a, _) in enumerate(v.buttons):
                    for b, _ in v.buttons[i + 1:]:
                        self.assertFalse(a.colliderect(b), (st['Own']['Page'], a, b))
                r, cmd = R.choice(v.buttons)
                v.click(r.center)
                if n > 250:
                    v.do('own:next' if own.done(st['Own']) else 'own:suggest')
                n += 1

    def test_with_the_keys_alone(self):
        st = at_the_door()
        v = self.view(st)
        self.press(v, pygame.K_2, '2')
        self.assertEqual(st['Own']['Page'], 'many')
        self.press(v, pygame.K_1, '1')
        self.press(v, pygame.K_RETURN)
        self.press(v, pygame.K_4, '4')
        self.press(v, pygame.K_RETURN)
        self.assertEqual((st['Own']['Page'], st['Own']['Chairs']), ('where', [3]))
        self.press(v, pygame.K_5, '5')
        self.press(v, pygame.K_TAB)
        for ch in 'Snow. 3 of it, mnl':                              # digits and letters are words while the box is open
            self.press(v, pygame.K_x, ch)
        self.press(v, pygame.K_RETURN)
        r = own.person(st['Own'])
        self.assertEqual((r['Origin'], r['Saw']), ('Riftborn', 'Snow. 3 of it, mnl'))
        self.press(v, pygame.K_r, 'r')
        self.assertEqual(st['Own']['Page'], 'here')
        self.press(v, pygame.K_BACKSPACE)
        self.assertEqual(st['Own']['Page'], 'beside')

    def test_a_die_typed_wrong_comes_back(self):
        st = making(1, chairs=(1,), mine=True)
        o, r = to(st, 'scores')
        v = self.view(st)
        for ch in '65431234':
            self.press(v, pygame.K_x, ch)
        self.press(v, pygame.K_BACKSPACE)
        self.assertEqual((o['Page'], r['Dice'], v.own.dice), ('scores', [[6, 5, 4, 3]], '123'))
        for ch in '6' + '1111' * 4:
            self.press(v, pygame.K_x, ch)
        self.assertTrue(own.done(o))
        self.press(v, pygame.K_BACKSPACE)
        self.assertEqual((len(r['Dice']), v.own.dice, own.done(o)), (5, '111', False))

    def test_what_is_in_the_box_is_said_when_you_go_on(self):
        st = making(1, chairs=(1,))
        o, r = to(st, 'here')
        v = self.view(st)
        v.do('ownv:box')
        v.own.box = 'Ada Stone'
        v.draw()
        v.do('own:next')
        self.assertEqual((r['Name'], o['Page']), ('Ada Stone', 'last'))
        game.act(st, 'own:back')
        v.draw()
        v.do('ownv:box')
        v.own.box = 'Nyx'
        v.do('own:next')
        self.assertEqual(o['Page'], 'here')

    def test_a_crew_half_made_is_kept(self):
        with tempfile.TemporaryDirectory() as d:
            shelf = saves.Shelf(d)
            st = at_the_door()
            v = self.view(st)
            v.keep = door.Keeper(shelf, fresh=True)
            v.do('crew:own')
            v.do('own:n|4')
            v.do('own:next')
            v.do('own:pick|Origin|Synthetic')
            good, bad = shelf.look()
            self.assertEqual(([k.label for k in good], bad), (['making your own crew'], []))
            g, state, _ = shelf.open(good[0].slot, 'prelude')
            w = play.View(self.sc, g)
            w.back(g, state)
            w.draw()
            self.assertEqual(own.person(w.st['Own'])['Origin'], 'Synthetic')
            finish(w.st)
            self.assertEqual(len(w.st['Crew']), 4)

    def test_thirty_faces_and_a_colour_each(self):
        """Dexter, 15:41: five origins in six colours. No two of yours sit in the same one, and it goes with them."""
        for x in own.ORIGINS:
            for h in own.HUES:
                self.assertTrue(os.path.exists(os.path.join(HERE, '..', 'art', 'made_%s_%s.png' % (x.lower().split('-')[0], h))), (x, h))
        st = making(2, chairs=(0, 3))
        to(st, 'here')
        v = self.view(st)
        v.draw()
        self.assertEqual(own.person(st['Own'])['Hue'], 'gold')
        v.do('own:hue|sky')                                          # nobody has it yet
        game.act(st, 'own:suggest')                                  # a name
        game.act(st, 'own:next')
        r = own.person(st['Own'])
        self.assertNotEqual(own.hue(r), 'sky')
        to(st, 'here')
        v.draw()
        self.assertNotIn('own:hue|sky', [c for _, c in v.buttons])
        v.do('own:hue|sky')
        self.assertNotEqual(own.hue(r), 'sky')
        v.do('own:hue|coral')
        finish(st)
        self.assertEqual([tuple(h['Colour']) for h in st['Crew'] if h.get('Own')], [own.HUES['sky'], own.HUES['coral']])
        del r['Hue']                                                 # and a recipe without one still has a face
        v.portrait(dict(st['Crew'][0], Own=r), 72)

    def test_only_what_the_page_offers(self):
        """NetRunner, 16:09."""
        st = making(1, chairs=())
        for bad in ('own:chair|9', 'own:chair|-1', 'own:chair|x', 'own:pick|Origin|Human'):
            game.act(st, bad)
        self.assertEqual((st['Own']['Page'], st['Own']['Chairs']), ('chairs', []))
        game.act(st, 'own:chair|1')
        game.act(st, 'own:next')
        for bad in ('own:pick|Origin|Elf', 'own:pick|Class|Riftblade', 'own:pick|Skills|x', 'own:pick|Name|Bo'):
            game.act(st, bad)
        self.assertEqual({k for k in own.person(st['Own']) if own.person(st['Own'])[k]} - {'Chair', 'Hue'}, set())
        game.act(st, 'own:pick|Origin|Synthetic')
        to(st, 'skills')
        game.act(st, 'own:pick|Trait|Annunaki Blood')
        self.assertIsNone(own.person(st['Own']).get('Trait'))

    def test_a_name_in_small_letters(self):
        st = making(1, chairs=(1,))
        to(st, 'here')
        for typed, said in (('edda vance', 'Edda Vance'), ("mina de la Cruz", "mina de la Cruz"), ('BO', 'BO'), ("o'hara", "O'hara")):
            game.act(st, 'own:text|Name|' + typed)
            self.assertEqual(own.person(st['Own'])['Name'], said)

    def test_typing_over_a_suggestion_takes_its_place(self):
        """Found by hand: "Samira Holt" suggested, "Edda Vance" typed, and she was called Samira HoltEdda Vance."""
        st = making(1, chairs=(1,))
        to(st, 'here')
        game.act(st, 'own:suggest')
        r, v = own.person(st['Own']), self.view(st)
        self.assertIn(r['Name'], own.words()['names'])

        def press(text='', key=0):
            v.key(pygame.event.Event(pygame.KEYDOWN, key=key, unicode=text, mod=0))
        press(key=pygame.K_TAB)
        v.draw()
        for c in 'Edda Vance':
            press(c)
        press(key=pygame.K_RETURN)
        self.assertEqual(r['Name'], 'Edda Vance')
        press(key=pygame.K_TAB)                                      # their own words are theirs to go on with
        press(' ')
        press('B')
        press(key=pygame.K_RETURN)
        self.assertEqual(r['Name'], 'Edda Vance B')
        game.act(st, 'own:name')
        press(key=pygame.K_TAB)
        press(key=pygame.K_BACKSPACE)
        self.assertEqual(v.own.box, '')

    def test_the_sheet_fills_in_and_never_runs_off_the_page(self):
        """Dexter, 15:31. The longest things a player can type, on the last page that shows the sheet."""
        st = making(2, chairs=(0, 2))
        to(st, 'here')
        o, v = st['Own'], self.view(st)
        r = o['People'][str(o['Who'])]
        for k in ('Saw', 'Feels', 'Owe', 'Bond', 'Thing', 'Teacher'):
            r[k] = own.clean('Wwwmm ' * 40, own.LONG.get(k, 70))
        for page in ownview.SHEET:
            o['Page'] = page
            v.draw()
            self.assertLessEqual(v.own.sheet(o, r, 774), 720, page)
        for k in ('Saw', 'Feels', 'Owe', 'Bond', 'Thing', 'Teacher', 'Scores', 'Skills'):
            r.pop(k)
        o['Page'] = 'where'
        v.draw()

    def test_their_pictures_are_theirs(self):
        st = finish(making(2, chairs=(0, 1)))
        v = self.view(st)
        a, b = [pygame.image.tobytes(v.portrait(h, 72), 'RGB') for h in st['Crew'][:2]]
        self.assertNotEqual(a, b)
        self.assertEqual(v.mark_layers(dict(st['Crew'][0], Name='Marcus Reed', Mutations=[{'MarkN': 1, 'MarkId': 'glowing-eyes'}]), 72), [])


if __name__ == '__main__':
    unittest.main()

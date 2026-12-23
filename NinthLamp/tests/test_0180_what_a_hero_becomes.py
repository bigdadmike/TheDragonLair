"""0.18.0: what a hero is asked as they rise, what level 3 gives, and what each people brings (Gandor's and Doc's yes of 12-23 04:40)."""
import json, os, sys, unittest
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'view')]
from ninthlamp import fight, gifts, growth, looks, party, powers, rng, rules, saves, skills, world  # noqa: E402
from test_0160_class_abilities import table  # noqa: E402


def hero(cls='Fighter', species='Dwarf', level=1, **made):
    st = looks.new_setup()
    st['Seats'][0].update(Class=cls, Species=species, Made=made or None)
    return looks.build_party(st, level)[0]


def board(cls, level=3, species='Dwarf', foes=1, hp=60, others=('Fighter', 'Fighter', 'Fighter')):
    """The hero alone at the front of an open board, with a foe or two beside them, and their turn."""
    f, names = table((cls,) + others, level=level, foes=foes, hp=hp)
    h = f.tok(names[0])['Hero']
    h['Species'] = species
    h.pop('Day', None)
    return f, names[0], h


def dice(*typed):
    rules.OWN_D20[:] = typed


def h0(w, i):
    return w.party[i]['MaxHp'] // 2


class Base(unittest.TestCase):
    def tearDown(self):
        rules.OWN_D20[:] = []
        rules.STYLE = 'thick'


class Questions(Base):
    def test_who_is_asked_and_when(self):
        for c in rules.CLASSES:
            at = growth.rises_at(c)
            self.assertEqual(at, {'Fighter': (4, 6, 8, 12), 'Rogue': (4, 8, 10, 12)}.get(c, (4, 8, 12)))
            h = party.build(dict(party.READY[0], Class=c, Species='Dwarf'), 1)
            self.assertEqual(growth.due(h), ['back'] + ['style'] * (c == 'Fighter'))
            h['Level'] = 12
            self.assertEqual([k for k in growth.due(h) if k.isdigit()], [str(n) for n in at])
        self.assertIn('people', growth.due(party.build(dict(party.READY[0], Species='Elf'), 1)))

    def test_what_is_lit_is_right_for_every_class(self):
        """Enter all the way: nobody over 20, the blow gets better at 4, and every answer can be taken."""
        for c in rules.CLASSES:
            for sp in rules.SPECIES:
                h = hero(c, sp)
                by = fight.KIT[c]['Attack'][1]
                a = rules.mod(h['Abilities'][by])
                self.assertEqual(growth.due(h), [])
                for lv in range(2, 13):
                    h['Level'] = lv
                    for k in growth.due(h):
                        p = growth.Page(h, k)
                        self.assertTrue(p.ready(), (c, k))
                        self.assertFalse([p.why_not(i) for i in range(len(p.rows)) if p.on(i) and p.why_not(i)], (c, k))
                    growth.as_lit(h)
                self.assertEqual(growth.due(h), [])
                self.assertLessEqual(max(h['Abilities'].values()), 20)
                self.assertGreater(rules.mod(h['Abilities'][by]), a)

    def test_points_move_and_never_pass_two(self):
        h = hero()
        h['Level'] = 4
        p = growth.Page(h, '4')
        rows = [k for _, k in p.rows]
        p.pts = {}
        self.assertIn('Two points left', p.left())
        for k in ('INT', 'INT'):
            p.press(rows.index(k))
        self.assertEqual((p.pts, p.left()), ({'INT': 2}, ''))
        self.assertIn('came from Intelligence', p.press(rows.index('WIS')))
        self.assertEqual(p.pts, {'INT': 1, 'WIS': 1})
        p.press(rows.index('Alert'))
        self.assertEqual(p.got(), {'Feat': 'Alert'})
        p.press(rows.index('INT'))
        self.assertEqual((p.pick, p.pts), ('', {'INT': 1}))
        self.assertFalse(p.ready())
        p.press(rows.index('INT'))
        was = dict(h['Abilities'])
        growth.put(h, '4', p.got())
        self.assertEqual(h['Abilities']['INT'], was['INT'] + 2)
        self.assertEqual(growth.due(h), [])

    def test_what_does_nothing_for_you_cannot_be_taken_and_says_why(self):
        for c, k in (('Wizard', 'Savage Attacker'), ('Wizard', 'Grappler'), ('Ranger', 'Grappler')):
            h = hero(c)
            h['Level'] = 4
            p = growth.Page(h, '4')
            i = [r for _, r in p.rows].index(k)
            self.assertTrue(p.press(i))
            self.assertNotEqual(p.pick, k)
        h = party.build(dict(party.READY[0]), 1)
        p = growth.Page(h, 'style')
        self.assertIn('sword', p.press([r for _, r in p.rows].index('Archery')))
        self.assertEqual(p.pick, 'Defense')

    def test_skilled_asks_for_three(self):
        h = hero('Rogue')
        h['Level'] = 4
        n = len(h['Skills'])
        growth.put(h, '4', {'Feat': 'Skilled'})
        self.assertEqual(growth.due(h), ['4s'])
        p = growth.Page(h, '4s')
        self.assertEqual(len(p.many), 3)
        self.assertFalse(set(p.many) & set(h['Skills']))
        growth.put(h, '4s', p.got())
        self.assertEqual((len(h['Skills']), growth.due(h)), (n + 3, []))

    def test_a_background_gives_two_skills_and_three_points_and_no_skill_twice(self):
        for c in rules.CLASSES:
            for b, (sk, among, _) in growth.BACKGROUNDS.items():
                h = party.build(dict(party.READY[0], Class=c, Species='Dwarf'), 1)
                p = growth.Page(h, 'back')
                p.press([r for _, r in p.rows].index(b))
                got = p.got()
                self.assertEqual(sum(v for k, v in got.items() if k != 'Name'), 3)
                self.assertTrue(set(got) - {'Name'} <= set(among))
                h = hero(c, back=got)
                self.assertTrue(set(sk) <= set(h['Skills']))
                self.assertEqual(len(set(h['Skills'])), 2 + skills.of(c)[0])

    def test_armour_moves_with_what_it_leans_on(self):
        for c in rules.CLASSES:
            h = hero(c)
            kit = fight.KIT[c]['Ac']
            was = growth.ac(h, kit)
            h['Abilities'] = dict(h['Abilities'], DEX=h['Abilities']['DEX'] + 2)
            self.assertEqual(growth.ac(h, kit) - was, int('DEX' in growth.WORN.get(c, ())), c)
        h = hero('Sorcerer', level=3)
        self.assertEqual(growth.ac(h, 12), 10 + rules.mod(h['Abilities']['DEX']) + rules.mod(h['Abilities']['CHA']))

    def test_a_dwarf_and_a_dragon_have_more_in_them(self):
        a, b = hero('Fighter', 'Dwarf', 5), hero('Fighter', 'Orc', 5)
        self.assertEqual(a['MaxHp'], b['MaxHp'] + 5)
        a = hero('Sorcerer', 'Orc', 3)
        self.assertEqual(a['MaxHp'], rules.max_hp('Sorcerer', 3, a['Abilities']['CON']) + 3)


class Road(Base):
    def test_a_level_asks_and_a_later_answer_is_asked_again_at_night(self):
        w = world.World(seed=2)
        for h in w.party:
            h['Level'] = 3
        out = ' '.join(w._effects(['LEVEL-UP 4']))
        self.assertIn('LEVEL 4', out)
        self.assertIn('Something to choose: Galen, Elspet, Celyn and Idwal.', out)
        self.assertTrue(w.grow_now)
        w.grow_now = False
        out = ' '.join(w._effects(['CAMP']))
        self.assertIn('Something to choose', out)
        self.assertTrue(w.grow_now)
        said = w.grow_as_lit()
        self.assertEqual(len(said), 4)
        self.assertEqual(w.waiting(), [])
        self.assertTrue(all(h['Hp'] == h['MaxHp'] for h in w.party))
        self.assertTrue(any('Grew in' in l for l in w.party[0]['Life']))
        self.assertNotIn('Something to choose', ' '.join(w._effects(['CAMP'])))

    def test_every_level_says_what_it_gives(self):
        w = world.World(seed=2)
        for lv in range(2, 13):
            before = [(h['MaxHp'], h['Level']) for h in w.party]
            out = ' '.join(w._effects(['LEVEL-UP %d' % lv]))
            w.grow_as_lit()
            if lv == 3:
                for word in ('a Champion', 'Improved Critical', 'a Thief', 'an Evoker', 'a cleric of Life'):
                    self.assertIn(word, out)
            if lv in (5, 7, 9, 11):
                self.assertIn('Sneak Attack is %dd6' % ((lv + 1) // 2), out)
            self.assertEqual(out.count('Something to choose'), int(lv in (4, 6, 8, 10, 12)))
        self.assertEqual([len([k for k in h['Made'] if k.isdigit()]) for h in w.party], [4, 3, 4, 3])

    def test_a_company_of_0170_opens_and_is_asked_at_its_next_night(self):
        old = [party.build(s, 5) for s in party.READY]
        for h in old:
            self.assertNotIn('Made', h)
            h['MaxHp'] = h['Hp'] = rules.max_hp(h['Class'], 5, h['Abilities']['CON'])
        w = world.World(chapter='ch06', seed=5, heroes=old)
        w2 = world.World.from_dict(json.loads(json.dumps(w.to_dict())))
        hp = [h['MaxHp'] for h in w2.party]
        self.assertEqual([k for _, k in w2.waiting()], ['back'] * 4)
        w2._effects(['CAMP'])
        self.assertEqual([h['MaxHp'] - n for h, n in zip(w2.party, hp)], [0, 5, 0, 0])         # a dwarf's
        w2.grow_as_lit()
        self.assertEqual([growth.background(h) for h in w2.party], ['Soldier', 'Acolyte', 'Criminal', 'Sage'])
        w3 = saves.world_from(saves.state_of(w2))
        self.assertEqual(w3.party, json.loads(json.dumps(w2.party)))

    def test_the_mound_at_coldbrook(self):
        w = world.World(chapter='ch08', seed=5, heroes=party.ready_party(7))
        w.scene = {'Id': 'ch08:s07', 'Stage': 'pick', 'Said': []}
        self.assertFalse(any('mound first' in r for r in w.replies()))                        # nobody is hurt
        for h, n in zip(w.party, (10, 11, h0(w, 2), h0(w, 3))):
            h['Hp'] = h['MaxHp'] - n if n < h['MaxHp'] else 1
        lost = [h['MaxHp'] - h['Hp'] for h in w.party]
        i = next(i for i, r in enumerate(w.replies()) if 'mound first' in r)
        self.assertEqual(i, 2)
        out = ' '.join(w.pick(i))
        self.assertIn('Half of what was missing is back', out)
        self.assertEqual([h['MaxHp'] - h['Hp'] for h in w.party], [n // 2 for n in lost])
        w.go_on()
        self.assertEqual(w.scene['Id'], 'ch08:s07')
        self.assertFalse(any('mound first' in r for r in w.replies()))
        self.assertNotIn('battlefield grave', ' '.join(w.scene_text()))
        w.flags.remove('rested-on-the-mound')
        w.style = 'master'
        self.assertFalse(any('mound first' in r for r in w.replies()))

    def test_a_human_tries_again_once_a_day(self):
        w = world.World(seed=3)
        w.asks_again = True
        w.party[0]['Skills'] = tuple(rules.SKILLS)
        w.party[0]['Abilities'] = dict.fromkeys(rules.ABILITIES, 20)
        i, r = self.a_check(w)
        dice(1)
        out = w.pick(i)
        self.assertEqual(w.scene['Stage'], 'choose')
        self.assertIn('FAILED', out[0])
        self.assertEqual(len(w.price_choices()), 2)
        dice(20)
        out = w.choose_price(0)
        self.assertIn('SUCCESS', ' '.join(out))
        self.assertFalse(gifts.can_again(w.party[0]))
        w.scene['Stage'] = 'pick'
        dice(1)
        w.pick(i)
        self.assertNotEqual(w.scene['Stage'], 'choose')
        w._effects(['CAMP'])
        self.assertTrue(gifts.can_again(w.party[0]))

    def test_and_may_let_it_stand(self):
        w = world.World(seed=3)
        w.asks_again = True
        w.party[0]['Skills'] = tuple(rules.SKILLS)
        w.party[0]['Abilities'] = dict.fromkeys(rules.ABILITIES, 20)
        i, r = self.a_check(w)
        dice(1)
        w.pick(i)
        out = w.choose_price(1)
        self.assertIn('d20 1 ', ' '.join(out))
        self.assertIn('FAILED', ' '.join(out))
        self.assertTrue(gifts.can_again(w.party[0]))

    def a_check(self, w):
        from ninthlamp import script
        for sid, s in w.scenes.items():
            w.scene = {'Id': sid, 'Stage': 'pick', 'Said': []}
            for i, n in enumerate(w.visible()):
                ck = script.outcome(s['Replies'][n]['Leads'])['Check']
                if ck and ck['Skill'] in rules.SKILLS and not script.outcome(s['Replies'][n]['Leads'])['Fight']:
                    return i, s['Replies'][n]
        self.fail('no check')

    def test_a_halflings_one_and_a_gnomes_two(self):
        w = world.World(seed=3)
        out = []
        dice(1, 14)
        self.assertEqual(w._d20({'Name': 'Celyn', 'Species': 'Halfling'}, out), 14)
        self.assertIn('halfling', out[0])
        w = world.World(chapter='ch04', seed=3)
        for h in w.party:
            h['Species'] = 'Gnome'
        for sid, s in w.scenes.items():
            for i, r in enumerate(s['Replies']):
                if 'Check: Wisdom saving' in r['Leads']:
                    w.scene = {'Id': sid, 'Stage': 'pick', 'Said': []}
                    n = w.visible().index(i)
                    self.assertEqual(len(w.reply_check(n)['Dice']), 8)
                    dice(2, 19, 2, 19, 2, 19, 2, 19)
                    self.assertIn('all of you keep', w.pick(n)[0])
                    return
        self.fail('no save')


class Fights(Base):
    def test_a_champions_nineteen(self):
        f, me, h = board('Fighter')
        dice(19, 1)
        self.assertIn('The dice count twice', ' '.join(f.attack()))
        f, me, h = board('Fighter', level=2)
        dice(19, 1)
        self.assertNotIn('The dice count twice', ' '.join(f.attack()))

    def test_frenzy_once_a_turn(self):
        f, me, h = board('Barbarian', level=5)
        f.use()
        dice(15, 15)
        out = ' '.join(f.attack())
        self.assertEqual((out.count('Frenzy'), out.count('2 Rage')), (1, 2))

    def test_life_gives_three_more(self):
        f, me, h = board('Cleric')
        o = f.order[1]
        f.tok(o)['Hp'] = 1
        self.assertIn('+3 Disciple of Life', ' '.join(f.use(o)))

    def test_a_hunter_and_a_hurt_foe(self):
        f, me, h = board('Ranger')
        dice(15)
        self.assertNotIn('Colossus', ' '.join(f.attack()))
        f, me, h = board('Ranger')
        f.tok('a foe')['Hp'] -= 1
        dice(15)
        self.assertIn('Colossus Slayer', ' '.join(f.attack()))

    def test_sneak_attack_from_five_by_itself_and_once_a_turn(self):
        for lv, n in ((5, 3), (7, 4), (9, 5), (11, 6)):
            self.assertEqual(powers.sneak_dice({'Class': 'Rogue', 'Level': lv}), n)
        f, me, h = board('Rogue', level=5)
        f.tok(f.order[1]).update(X=2, Y=2)
        f.tok('a foe').update(X=1, Y=2)
        self.assertIn('by itself', f.power()['Why'])
        dice(15)
        self.assertIn('Sneak Attack', ' '.join(f.attack()))

    def test_a_bard_twice_with_a_d8_from_five(self):
        f, me, h = board('Bard', level=5)
        a, b = f.order[1:3]
        f.use(a)
        self.assertEqual(f.tok(a)['LentDie'], 8)
        self.assertFalse(f.power()['Why'])
        self.assertNotIn(a, f.power()['Who'])
        f.use(b)
        self.assertIn('twice', f.power()['Why'])
        f, me, h = board('Bard', level=4)
        f.use(f.order[1])
        self.assertTrue(f.power()['Why'])

    def test_cutting_words_only_when_it_can_help_and_once(self):
        f, me, h = board('Bard')
        o = f.tok(f.order[1])
        e = f.tok('a foe')
        f.turn = f.order.index('a foe')
        self.assertEqual(f.cut_short(e, o, o['Ac'] + 8, [(3, 'attack')]), [(3, 'attack')])       # far over: kept
        self.assertEqual(f.cut, [])
        self.assertLess(f.cut_short(e, o, o['Ac'] - 3, [(3, 'attack')])[-1][0], 0)
        self.assertEqual(f.cut, [me])
        self.assertEqual(len(f.cut_short(e, o, o['Ac'] - 3, [(3, 'attack')])), 1)

    def test_an_open_hand_puts_it_down_and_it_gets_up_and_goes_nowhere(self):
        for s in range(40):
            f, me, h = board('Monk')
            rng.init(s)
            f.use()
            dice(15, 15)
            out = ' '.join(f.attack())
            if 'goes down flat' in out:
                break
        e = f.tok('a foe')
        self.assertTrue(e['Prone'])
        k = f.current()
        f.tok(k).update(X=e['X'] + 1, Y=e['Y'])
        dice(2, 18)
        self.assertIn('it is down: 2 and 18', ' '.join(f.attack()))
        for q in f.standing('party'):
            f.tok(q).update(X=6, Y=6 - f.order.index(q))
        at = (e['X'], e['Y'])
        while f.current() != 'a foe' and 'gets up' not in ' '.join(f.end_turn()):
            pass
        self.assertEqual((e['X'], e['Y']), at)
        self.assertNotIn('Prone', e)
        self.assertFalse(f.b.still)

    def test_a_grappler_holds_until_they_leave(self):
        for s in range(40):
            f, me, h = board('Fighter')
            h['Made'] = dict(h['Made'], **{'4': {'Feat': 'Grappler'}})
            rng.init(s)
            dice(18)
            if 'has hold of' in ' '.join(f.attack()):
                break
        e = f.tok('a foe')
        self.assertEqual(e['Held'], me)
        self.assertEqual(f.two_at(me, e), 'held')
        self.assertTrue(f.rooted('a foe'))
        f.tok(me).update(X=6, Y=6)
        self.assertFalse(f.rooted('a foe'))
        self.assertNotIn('Held', e)

    def test_sacred_weapon_once_a_day(self):
        f, me, h = board('Paladin')
        n = max(1, rules.mod(h['Abilities']['CHA']))
        self.assertFalse(f.gift('V')['Why'])
        f.gift_use('V')
        dice(10)
        self.assertIn('%+d Sacred Weapon' % n, ' '.join(f.attack()))
        self.assertTrue(h['Day']['Sacred'])
        f2, me, h2 = board('Paladin')
        h2['Day'] = {'Sacred': 1}
        self.assertIn('today', f2.gift('V')['Why'])
        powers.new_day([h2])
        self.assertFalse(f2.gift('V')['Why'])

    def test_lands_aid_hits_round_about_and_mends_one(self):
        f, me, h = board('Druid', foes=2)
        o = f.order[1]
        f.tok(o)['Hp'] = 1
        hp = [f.tok(k)['Hp'] for k in ('a foe', 'another foe')]
        out = ' '.join(f.gift_use('V'))
        self.assertTrue(all(f.tok(k)['Hp'] < n for k, n in zip(('a foe', 'another foe'), hp)))
        self.assertGreater(f.tok(o)['Hp'], 1)
        self.assertIn('Land\'s Aid for', out)
        self.assertNotEqual(f.current(), me)

    def test_a_thiefs_hands_cost_no_turn(self):
        w = world.World(chapter='ch03', seed=1, heroes=party.ready_party(3))
        w.scene = {'Id': 'ch03:s01', 'Stage': 'pick', 'Said': []}
        w._start_fight({'Fight': 'clerks-road'}, False, [], pour=False)
        f = w.fight
        f.over, f.turn = None, f.order.index('Celyn')
        f.acted, f.moved, f.lamp_lit = False, 0, False
        c = f.tok('Celyn')
        c['X'], c['Y'] = next((x, y) for x in range(7) for y in range(len(f.rows)) if f.walkable(x, y) and not f.b.at(x, y) and max(abs(x - f.lamp[0]), abs(y - f.lamp[1])) == 1)
        dice(2)
        f.light()
        self.assertEqual((f.current(), f.acted), ('Celyn', False))
        dice(2)
        f.light()
        self.assertNotEqual(f.current(), 'Celyn')

    def test_a_fiend_pays_in_advance(self):
        f, me, h = board('Warlock', foes=2)
        f.tok('a foe')['Hp'] = 1
        f.tok('another foe')['Hp'] = 60
        dice(18)
        f.attack('a foe')
        t = f.tok(me)
        n = rules.mod(h['Abilities']['CHA']) + 3
        self.assertEqual(t['Extra'], n)
        hp = t['Hp']
        f._hurt(t, n + 2)
        self.assertEqual((t['Hp'], t['Extra']), (hp - 2, 0))

    def test_a_fire_bolt_that_misses_does_half(self):
        f, me, h = board('Wizard')
        hp = f.tok('a foe')['Hp']
        dice(2)
        self.assertIn('MISS', ' '.join(f.attack()))
        self.assertLess(f.tok('a foe')['Hp'], hp)

    def test_styles_and_feats_on_the_dice(self):
        f, me, h = board('Ranger', level=2)
        h['Made'] = dict(h['Made'], style={'Style': 'Archery'})
        dice(10)
        self.assertIn('+2 Archery', ' '.join(f.attack()))
        f, me, h = board('Fighter', level=1)
        h['Made'] = dict(h['Made'], style={'Style': 'Great Weapon'})
        self.assertGreaterEqual(min(f.weapon_dice(me, 1, 8, 1) for _ in range(200)), 3)
        f, me, h = board('Fighter', level=4)
        plain = sum(f.weapon_dice(me, 1, 8, 1) for _ in range(400))
        h['Made'] = dict(h['Made'], **{'4': {'Feat': 'Savage Attacker'}})
        better = 0
        for _ in range(400):
            f.once.clear()
            better += f.weapon_dice(me, 1, 8, 1)
        self.assertGreater(better, plain + 200)

    def test_alert_is_on_the_roll(self):
        hs = party.ready_party(4)
        hs[0]['Made'] = dict(hs[0]['Made'], **{'4': {'Feat': 'Alert'}})
        f = fight.Fight(hs, ['.......'] * 3 + ['PP.....', 'PP.....', '.....EE', '.......'], fourth=False, foes=['a', 'b'])
        self.assertTrue(any(l.startswith('[ROLL] Galen, initiative') and '+2 alert' in l for l in f.log))

    # ---- the peoples
    def test_breath_takes_a_line_and_leaves_a_blow_to_who_has_two(self):
        f, me, h = board('Fighter', level=5, species='Dragonborn', foes=2)
        f.tok(me).update(X=0, Y=0)
        f.tok('a foe').update(X=1, Y=1)
        f.tok('another foe').update(X=3, Y=3)
        for q in f.order[1:4]:
            f.tok(q).update(X=6, Y=f.order.index(q))
        hp = [f.tok(k)['Hp'] for k in ('a foe', 'another foe')]
        out = ' '.join(f.gift_use('B'))
        self.assertIn('2d10', out)
        self.assertTrue(all(f.tok(k)['Hp'] < n for k, n in zip(('a foe', 'another foe'), hp)))
        self.assertEqual(f.current(), me)
        dice(15, 15)
        self.assertEqual(' '.join(f.attack()).count('longsword'), 1)
        f, me, h = board('Wizard', species='Dragonborn')
        f.gift_use('B')
        self.assertNotEqual(f.current(), me)

    def test_a_goliaths_blow_waits_for_one_that_lands(self):
        f, me, h = board('Fighter', species='Goliath')
        f.gift_use('B')
        dice(2)
        f.attack()
        self.assertFalse((h.get('Day') or {}).get('Giant'))
        f.turn, f.acted = 0, False
        dice(18)
        self.assertIn('Giant\'s Blow', ' '.join(f.attack()))
        self.assertTrue(h['Day']['Giant'])

    def test_a_human_misses_once_less(self):
        f, me, h = board('Fighter', species='Human')
        f.gift_use('B')
        dice(3, 17)
        out = ' '.join(f.attack())
        self.assertIn('once more', out)
        self.assertIn('HIT', out)
        self.assertTrue(h['Day']['Again'])

    def test_a_halfling_an_orc_and_a_tiefling(self):
        f, me, h = board('Fighter', species='Halfling')
        dice(1, 17)
        self.assertIn('HIT', ' '.join(f.attack()))
        f, me, h = board('Fighter', species='Orc')
        t = f.tok(me)
        self.assertIn('stays up', ' '.join(f._hurt(t, 500)))
        self.assertEqual((t['Hp'], t['Down']), (1, False))
        f._hurt(t, 500)
        self.assertTrue(t['Down'])
        f, me, h = board('Fighter', species='Tiefling')
        e = f.tok('a foe')
        hp = e['Hp']
        f.turn = f.order.index('a foe')
        f.tok(me)['Hp'] = 200
        for _ in range(60):
            f.log += f._swing('a foe', 'cold hands', f.tok(me), [(9, 'attack')], (1, 4, 0))
        self.assertLess(e['Hp'], hp)
        self.assertEqual(sum('looks at' in l for l in f.log), 1)

    def test_every_class_and_people_fights_to_the_end_with_the_bot(self):
        """Every road's fight, two companies a level, with everything on: no crash, and nobody is left frozen."""
        fights = (('ch01', 'aldersford-green', 1), ('ch03', 'clerks-road', 3), ('ch05', 'third-gate', 4), ('ch08', 'coldbrook-ford', 7), ('ch10', 'sixth-door', 9), ('ch12', 'the-arrears', 11))
        n = 0
        for ch, fid, lv in fights:
            for a in range(0, 12, 4):
                st = looks.new_setup()
                for j, s in enumerate(st['Seats']):
                    s.update(Class=rules.CLASSES[a + j], Species=rules.SPECIES[(a + j + lv) % 9])
                w = world.World(chapter=ch, seed=a + lv, heroes=looks.build_party(st, lv))
                w.scene = {'Id': '%s:s01' % ch, 'Stage': 'pick', 'Said': []}
                w._start_fight({'Fight': fid}, False, [], pour=False)
                for _ in range(400):
                    if not w.fight or w.fight.over:
                        break
                    w.auto('fight')
                    n += 1
                self.assertTrue(w.fight is None or w.fight.over, (fid, a))
        self.assertGreater(n, 100)


class Window(Base):
    def setUp(self):
        try:
            import pygame, play
        except ImportError:
            self.skipTest('pygame is not installed')
        self.pg, self.play = pygame, play
        pygame.init()

    def view(self, w):
        v = self.play.View(self.pg.display.set_mode((self.play.W, self.play.H)), w)
        return v, lambda k: self.play.handle(v, v.w, self.pg.event.Event(self.pg.KEYDOWN, key=k, mod=0, unicode='', scancode=0))

    def click(self, v, r):
        self.play.handle(v, v.w, self.pg.event.Event(self.pg.MOUSEBUTTONDOWN, button=1, pos=r.center))

    def test_the_pages_open_when_the_night_has_been_read_and_by_g(self):
        pg = self.pg
        w = world.World(seed=2)
        v, key = self.view(w)
        w.scene = {'Id': next(iter(w.scenes)), 'Stage': 'after', 'Said': [], 'Next': None}
        v.say(w._effects(['LEVEL-UP 4']))
        v.draw()
        self.assertIsNone(v.grow)                                  # what the night said is still on the page
        w.scene = None
        v.draw()
        self.assertEqual((v.grow.hero['Name'], v.grow.key), ('Galen', '4'))
        key(pg.K_RETURN)
        self.assertEqual(v.grow.hero['Name'], 'Elspet')
        v.draw()
        i = [k for _, k in v.grow.rows].index('Skilled')
        self.click(v, next(r for r, x in v.grow_rects if x == ('grow', i)))
        self.click(v, next(r for r, x in v.grow_rects if x[0] == 'key'))
        self.assertEqual(v.grow.key, '4s')
        key(pg.K_RETURN)
        self.assertEqual(v.grow.hero['Name'], 'Celyn')
        v.draw()
        self.click(v, next(r for r, x in v.grow_rects if x[0] == 'later'))
        self.assertIsNone(v.grow)
        self.assertIn('It waits', v.msgs[-1])
        v.draw()
        self.assertIsNone(v.grow)                                  # it does not come back by itself
        key(pg.K_g)
        self.assertEqual(v.grow.hero['Name'], 'Celyn')
        key(pg.K_ESCAPE)
        v.open_page(life=3)
        v.draw()
        self.click(v, next(r for r, x in v.page_rects if x == 'grow'))
        self.assertEqual(v.grow.hero['Name'], 'Idwal')
        key(pg.K_RETURN)
        self.assertIsNone(v.grow)                                  # only this one was asked for
        self.assertEqual([h['Name'] for h, _ in w.waiting()], ['Celyn'])

    def test_every_page_fits_for_everybody(self):
        for c in rules.CLASSES:
            for sp in ('Elf', 'Human'):
                h = hero(c, sp)
                h['Level'] = 12
                h['Made'] = {'4': {'Feat': 'Skilled'}}
                v, key = self.view(world.World(seed=2))
                for k in growth.due(h) + ['people']:
                    p = growth.Page(h, k)
                    for p.at in range(len(p.rows)):
                        rects = []
                        r = self.pg.Rect(40, 24, self.play.W - 80, self.play.ROWS * self.play.TS - 48)
                        v.draw_growth(p, r, h, rects, 'Later')
                        self.assertTrue(p.says(p.at))
                    self.assertEqual(len(rects), len(p.rows) + 2)
                    self.assertLess(max(q.bottom for q, x in rects if x[0] == 'grow'), r.bottom - 158, (c, k))
                    self.assertTrue(all(v.small.size(p.why_not(i) or p.right(i))[0] < r.w - 250 for i in range(len(p.rows))))

    def test_a_second_try_with_the_players_own_die(self):
        w = world.World(seed=3, own_dice=True)
        w.party[0]['Skills'] = tuple(rules.SKILLS)
        w.party[0]['Abilities'] = dict.fromkeys(rules.ABILITIES, 20)
        i, _ = Road.a_check(self, w)
        v, key = self.view(w)
        self.play.pick_reply(v, w, i)
        self.play.put_die(v, 1)
        self.assertEqual(w.scene['Stage'], 'choose')
        v.draw()
        key(self.pg.K_1)
        self.assertIsNotNone(v.ask_die)                            # their own die again
        self.play.put_die(v, 20)
        self.assertIsNone(v.ask_die)
        self.assertIn('SUCCESS', ' '.join(v.msgs))

    def test_a_halflings_own_one_is_asked_for_again(self):
        w = world.World(seed=3, own_dice=True)
        w.party[0]['Species'] = 'Halfling'
        w.party[0]['Skills'] = tuple(rules.SKILLS)
        w.party[0]['Abilities'] = dict.fromkeys(rules.ABILITIES, 20)
        i, _ = Road.a_check(self, w)
        v, key = self.view(w)
        self.play.pick_reply(v, w, i)
        self.play.put_die(v, 1)
        self.assertIn('halfling', v.ask_die['Note'])
        v.draw()
        self.play.put_die(v, 1)
        self.assertIsNone(v.ask_die)                               # only once
        self.assertIn('FAILED', ' '.join(v.msgs))

    def test_v_and_b_by_keys_and_by_the_buttons(self):
        pg = self.pg
        w = world.World(chapter='ch03', seed=4, heroes=[hero('Druid', 'Dragonborn', 3)] + party.ready_party(3)[1:])
        w.scene = {'Id': 'ch03:s01', 'Stage': 'pick', 'Said': []}
        w._start_fight({'Fight': 'clerks-road'}, False, [], pour=False)
        f, me = w.fight, w.party[0]['Name']
        v, key = self.view(w)
        f.over, f.turn, f.acted, f.moved = None, f.order.index(me), False, 0
        v.draw()
        self.assertEqual({c for _, c in v.fight_buttons} & {'V', 'B'}, {'V', 'B'})
        key(pg.K_v)
        self.assertIn('Land\'s Aid', ' '.join(v.msgs))
        self.assertEqual(v.choosing_now()['Name'], 'Land\'s Aid')
        v.draw()
        self.click(v, next(r for r, c in v.fight_buttons if c == 'B'))
        self.assertEqual(v.choosing_now()['Name'], 'Breath')
        v.draw()
        key(pg.K_b)
        self.assertTrue(w.party[0]['Day']['Breath'])
        self.assertNotEqual(f.current(), me)


if __name__ == '__main__':
    unittest.main()

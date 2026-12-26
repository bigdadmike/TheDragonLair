"""0.8.1 (GEM-709): what Oracle, Dexter and Gandor found playing Act 2 by hand, and Shakespeare's words for it."""
import json, os, re, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from phoenix import act2, city, missions2, nights, rules
from test_080_act2 import there, again, bed, cmds, past_act_1

BY = act2.T('ByHand')


def label(c, cmd):
    return next(o['label'] for o in city.options(c) if o['cmd'] == cmd)


def at_the_choice(where, first=0):
    """A crew in the middle of a great fight."""
    for seed in range(first, first + 200):
        c = there(seed, credits=5000)
        if where == 'karnak':
            c['act2']['done'] = 4
            act2.level_up(c, 8)
            out = city.act(c, 'act2 A2-5 go')
            while c.get('delve'):
                out += city.act(c, 'delve strain')
        else:
            c['act2']['done'] = 5
            act2.level_up(c, 9)
            city.act(c, 'act2 A2-6 go')
            out = city.act(c, 'act2 means STOLEN')
        if c.get('great'):
            return c, out
    raise AssertionError('no fight got that far')


class TheGreatFight(unittest.TestCase):
    def setUp(self):                                                  # 0.10.0: what the three answers are worth, without anybody's Path
        from phoenix import paths
        paths.ON = False
        self.addCleanup(setattr, paths, 'ON', True)

    def test_two_rounds_are_told_and_then_it_asks_once(self):
        for where in ('karnak', 'skyrail'):
            c, out = at_the_choice(where)
            self.assertTrue('Round 1.' in out and 'Round 2.' in out and 'Round 3.' not in out)
            self.assertIn(BY['fight'][where]['it_stops'], out)
            self.assertEqual(c['great']['rnd'], 2)
            self.assertTrue(out[-1].startswith('You: ') and 'Still standing: ' in out[-1])
            alone = sum(1 for f in c['great']['foes'] if f['hp'] > 0) < 2       # 0.9.2: with one of them left there is nothing to hold off
            self.assertEqual([x.split()[-1] for x in cmds(c)], ['press', 'cover'] if alone else ['press', 'hold', 'cover'])
            day, way = c['day'], 'cover' if alone else 'hold'
            c = again(c)                                                    # it waits in a save
            who = min(c['crew'], key=lambda h: h['hp'] / float(h['hp_max']))['name']
            said = city.act(c, 'act2 stand %s' % way)
            self.assertEqual(said[0], BY['fight'][where][way]['said'].format(name=who))
            self.assertTrue([x for x in said if x.startswith('THE FIGHT: ')])
            self.assertFalse(c.get('great'))
            self.assertEqual(c['act2']['done'], 5 if where == 'karnak' else 6)
            self.assertGreater(c['day'], day)
            if where == 'skyrail':
                self.assertEqual(c['act2']['over'], 'STOLEN')
                self.assertFalse(act2.here(c))

    def test_nothing_else_can_be_done_meanwhile(self):
        c, _ = at_the_choice('karnak')
        before = json.dumps(c['great'])
        city.act(c, 'sleep')
        self.assertEqual(json.dumps(c['great']), before)

    def test_a_street_fight_does_not_ask(self):
        c = there(3)
        nights.fight(c, [4, 4], 'two in gray', [])
        self.assertFalse(c.get('great'))

    def crew(self):
        return rules.resheet(rules.new_crew(), 8)

    def fight(self, stand, n=400):
        lost = 0
        for s in range(n):
            f = rules.Fight(self.crew(), [rules.foe(r, 'x%d' % r, 'master') for r in (8, 7, 6)], dice=rules.Dice(s))
            while not f.over:
                if f.rnd == 2:
                    f.stand, f.covered = stand, min(f.crew, key=lambda h: h['hp'] / h['hp_max'] if h['hp'] > 0 else 9)['name']
                f.round()
            lost += f.over == 'lost'
        return lost

    def test_press_is_two_each_way(self):
        f = rules.Fight(self.crew(), [rules.foe(5, 'x', 'thick')], dice=rules.Dice(1))
        self.assertEqual(f.edge(), 0)
        f.stand = 'press'
        self.assertEqual(f.edge(), 2)

    def test_hold_lets_one_at_them(self):
        for s in range(40):
            f = rules.Fight(self.crew(), [rules.foe(6, n, 'thick') for n in ('a', 'b', 'c')], dice=rules.Dice(s))
            f.stand = 'hold'
            f.round()
            self.assertLessEqual(len([x for x in f.log if re.match(r'^[abc] .*hit', x)]), 1, f.log)

    def test_who_is_covered_is_not_hit_and_gets_a_hit_die_a_round_to_60_percent(self):
        stepped = 0
        for s in range(60):
            crew = self.crew()
            h = crew[1]
            h['hp'] = 3
            f = rules.Fight(crew, [rules.foe(8, 'a', 'thick'), rules.foe(8, 'b', 'thick')], dice=rules.Dice(s))
            f.stand, f.covered = 'cover', h['name']
            hd, hp = h['hd'], h['hp']
            while f.stand == 'cover' and not f.over and any(p['hp'] > 0 for p in crew if p is not h):
                f.round()
                if f.over or not any(p['hp'] > 0 for p in crew if p is not h):
                    break
                self.assertEqual((h['hd'], h['hp']), (hd - 1, min(h['hp_max'], hp + h['hdie'])))
                hd, hp = h['hd'], h['hp']
            if f.stand is None:
                stepped += 1
                self.assertTrue(h['hp'] >= .6 * h['hp_max'] or h['hd'] <= 0)
        self.assertTrue(stepped)

    def test_nobody_left_to_cover_anybody(self):
        c, _ = at_the_choice('karnak')
        for h in c['crew'][1:]:
            h['hp'] = 0
        c['crew'][0]['hp'] = 5
        last = city.options(c)[-1]
        self.assertEqual((last['cmd'], last['label']), (None, BY['fight']['karnak']['cover_alone']))

    def test_holding_the_door_is_the_safe_one_on_master(self):
        """Gandor's table: per 100 lost, 2.1 without a choice and 0.6 holding."""
        self.assertLess(self.fight('hold', 1000), self.fight(None, 1000))


class TheStair(unittest.TestCase):
    def test_help_at_the_stair_like_every_other_check_round(self):
        c = there(6)
        c['act2']['done'] = 4
        self.assertIn('with Help in every round: ', label(c, 'act2 A2-5 help'))
        out = city.act(c, 'act2 A2-5 help')
        self.assertTrue([x for x in out if re.match(r'^\w+.* helps \w+', x)])

    def test_help_goes_on_after_the_choice_on_the_stair(self):
        seen = 0
        for seed in range(80):
            c = there(seed)
            c['act2']['done'] = 4
            city.act(c, 'act2 A2-5 help')
            if c.get('delve') and c['delve']['i'] == 1:
                self.assertTrue(again(c)['delve']['help'])
                out = city.act(c, 'delve strain')
                self.assertTrue([x for x in out if ' helps ' in x])
                seen += 1
        self.assertTrue(seen)

    def test_brannocks_stair_has_it_too(self):
        c = there(1)
        self.assertIn('with Help', act2.stair_help(c, 'GUARD-4'))
        out = []
        act2.delve(c, 'GUARD-4', out, help_=True)
        self.assertTrue([x for x in out if ' helps ' in x])

    def test_the_buttons_say_what_each_hero_has(self):
        for seed in range(80):
            c = there(seed)
            c['act2']['done'] = 4
            city.act(c, 'act2 A2-5 go')
            if c.get('delve'):
                a, b = [o['label'] for o in city.options(c)]
                for h in c['crew']:
                    self.assertIn('%s %d' % (h['name'].split()[0], h['hd']), a)
                    self.assertIn('%s %d' % (h['name'].split()[0], h['strain']), b)
                return
        self.fail()


class TheStory(unittest.TestCase):
    def test_the_means_are_read_before_they_are_chosen(self):
        c = there(2, credits=5000)
        c['act2']['done'] = 5
        self.assertEqual([x for x in cmds(c) if x.startswith('act2')], ['act2 A2-6 go'])
        day = c['day']
        out = city.act(c, 'act2 A2-6 go')
        self.assertIn(act2.W('A2-6')['Scene'][0], out)
        self.assertEqual(c['day'], day)
        self.assertIn('act2 means OWED', cmds(again(c)))
        city.act(c, 'act2 later')
        self.assertEqual((c['day'], c['act2']['ask']), (day, None))
        self.assertIn('sleep', cmds(c))
        city.act(c, 'act2 A2-6 go')
        out = city.act(c, 'act2 means OWED')
        self.assertIn(BY['owed'], out)
        self.assertNotIn(next(w for w in act2.W('A2-6')['Ways'] if w['Id'] == 'BARGAINED')['Result'], out)
        self.assertNotIn(act2.W('A2-6')['Scene'][0], out)                    # said once
        self.assertEqual(c['act2']['over'], 'BARGAINED')

    def test_an_asked_question_keeps_its_place(self):
        c = there(2)
        c['act2']['done'] = 2
        city.act(c, 'act2 A2-3 go')
        before = [o['label'] for o in city.options(c)]
        city.act(c, 'act2 ask %s' % list(act2.W('A2-3')['Talk'])[1])
        after = city.options(c)
        self.assertEqual(len(after), len(before))
        self.assertEqual([o['label'] for i, o in enumerate(after) if i != 1], [x for i, x in enumerate(before) if i != 1])
        self.assertEqual((after[1]['cmd'], after[1]['label']), (None, before[1] + ' (asked)'))

    def test_a_poor_audience_has_its_own_nefertiti(self):
        seen = set()
        for seed in range(80):
            c = there(seed)
            for h in c['crew']:
                h['skills'] = {k: -4 for k in h['skills']} if isinstance(h.get('skills'), dict) else h.get('skills')
            out = city.act(c, 'act2 A2-1 go')
            few, other = BY['nefertiti, fewer'] in out, act2.W('A2-1')['After'] in out
            self.assertNotEqual(few, other)
            seen.add(few)
        self.assertIn(False, seen)

    def test_strain_at_karnak_is_one_sentence(self):
        n = set()
        for seed in range(60):
            c = there(seed)
            c['act2']['done'] = 3
            out = city.act(c, 'act2 A2-4 go')
            hit = [x for x in out if 'off the skyrail' in x or x in [act2.W('A2-4')['Arrive']['strained'].replace('{name}', h['name']) for h in c['crew']]]
            self.assertLessEqual(len(hit), 1, hit)
            n.add(sum('the mutation die' in x for x in out))
        self.assertTrue(n & {2, 3, 4})

    def test_the_free_night_does_not_carry_over(self):
        """Oracle: the night after the ride is the story's, the one after that is the city's."""
        c = past_act_1(4)
        city.act(c, 'act2 door')
        city.act(c, 'act2 leave')
        self.assertFalse(c.get('story_night'))

    def test_late_says_what_is_full(self):
        c = there(4)
        c['day'] = c['act2']['arrived'] + act2.DAYS + 1
        ids = [k['Id'] for k in c['data']['Clocks']]
        for full, words in (([], act2.PLAIN['late']), (ids[:1], BY['some_full']), (ids, BY['all_full'])):
            c['filled'], out = list(full), []
            act2.late(c, out)
            self.assertEqual(out[0], words.format(n=act2.DAYS + 1))
        out = []
        act2.late(c, out)
        self.assertEqual(out, [])

    def test_the_tide_comes_in_once(self):
        for d in there(4)['data']['Districts']:
            c = there(4)
            c['flux'][d['Id']] = 9
            line = city.flux_move(c, d['Id'], 1, 'a test')[0]
            self.assertEqual(line.lower().count('green tide is in'), 1, line)


class TheShutPages(unittest.TestCase):
    def test_shut_before_the_stair_and_opened_after_one_a_day(self):
        c = there(3)
        for i, sid in enumerate(act2.SHUT):
            out = city.shard_found(c, sid)
            self.assertEqual(out, [BY['shut'][sid], '(%s %d of 5.)' % (BY['in_the_journal'], i + 1)])
        c = again(c)
        self.assertEqual(c['shut'], list(act2.SHUT))
        self.assertFalse([x for x in bed(c) if x == BY['opened']])
        c['act2']['done'] = 5
        for left in (2, 1, 0):
            out = bed(c)
            self.assertEqual(out.count(BY['opened']), 1)
            self.assertEqual(len(c['shut']), left)
        self.assertEqual(sorted(c['shards']), sorted(act2.SHUT))
        self.assertNotIn(BY['opened'], bed(c))

    def test_after_the_stair_it_is_read_at_once(self):
        c = there(3)
        c['act2']['done'] = 5
        out = city.shard_found(c, act2.SHUT[1])
        self.assertNotIn(BY['shut'][act2.SHUT[1]], out)
        self.assertFalse(c.get('shut'))

    def test_no_other_shard_waits(self):
        c = there(3)
        other = next(k for k in city._shards() if k not in act2.SHUT) if hasattr(city, '_shards') else None
        if other:
            self.assertNotIn(BY['in_the_journal'], ' '.join(city.shard_found(c, other)))

    def test_synergys_last_mission_does_not_tell_it_first(self):
        x = BY['syn4 before the stair']
        self.assertIn(x['old'], missions2.W('SYN-3')['Turn'])
        for done, said in ((0, x['new']), (5, x['old'])):
            c = there(3, line='Syndicate')
            c['act2']['done'] = done
            out = missions2.act(c, next(o['cmd'] for o in missions2.options(c) if (o['cmd'] or '').startswith('mission SYN-3')))
            self.assertTrue([t for t in out if said in t], out)


class TheWindow(unittest.TestCase):
    """What the player sees while it waits, and with their own dice."""
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
        os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'view'))
        import pygame, city as view
        pygame.init()
        cls.screen, cls.V = pygame.display.set_mode((1024, 720)), view

    def view(self, c):
        return self.V.View(self.screen, c=c)

    def test_a_scene_that_waits_has_its_own_place(self):
        for where, title in (('karnak', 'THE KARNAK STAIR'), ('skyrail', 'THE SKYRAIL')):
            v = self.view(at_the_choice(where)[0])
            self.assertEqual(v.waiting()[1], title)
            self.assertTrue(v.has_art(v.waiting()[0]))
            v.draw()
        c = there(2, credits=5000)
        self.assertIsNone(self.view(c).waiting())
        c['act2']['done'] = 5
        city.act(c, 'act2 A2-6 go')
        self.assertEqual(self.view(c).waiting()[1], 'THE MEANS')

    def test_the_scene_is_read_before_the_first_die(self):
        """Oracle, by hand: the box stood in front of a scene nobody had read."""
        c = there(4)
        c['own_dice'] = True
        v = self.view(c)
        v.do('act2 A2-1 go')
        self.assertTrue(v.roll['reading'])
        self.assertIn(act2.W('A2-1')['Scene'][0] if 'Scene' in act2.W('A2-1') else 'THE AUDIENCE.', v.roll['told'])
        v.draw()
        while v.roll['reading']:
            v.read_on()
        self.assertEqual((v.roll['ask']['die'], v.roll['ask']['dice']), (1, 4))
        self.assertTrue(v.roll['ask']['why'])

    def test_a_line_between_two_dice_is_on_the_box(self):
        c = there(4)
        c['own_dice'] = True
        c['act2']['done'] = 4
        v = self.view(c)
        v.do('act2 A2-5 help')
        while v.roll['reading']:
            v.read_on()
        v.rolled(2)
        v.rolled(14)
        self.assertFalse(v.roll['reading'])
        self.assertIn('It is enough.', v.roll['words'][0])
        self.assertEqual(v.roll['ask']['die'], 3)
        v.draw()

    def test_one_die_too_many_chooses_nothing(self):
        c = there(4)
        c['own_dice'], c['at'] = True, 'the-dust-gate'
        v = self.view(c)
        v.do('hear nj2')
        for n in (12, 13, 14, 15):
            while v.roll and v.roll['reading']:
                v.read_on()
            v.rolled(n)
        self.assertIsNone(v.roll)
        self.assertTrue(v.hold)
        v.draw()

    def test_a_missions_name_is_not_what_is_cut(self):
        c = there(3, line='Syndicate')
        for o in missions2.options(c):
            self.assertIn('it takes the day', o['label'] if 'with Help' not in o['label'] else 'it takes the day')


if __name__ == '__main__':
    unittest.main()

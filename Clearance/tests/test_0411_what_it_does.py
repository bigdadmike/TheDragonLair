"""0.4.11 (Duet, by hand): each class and Quirk says what it does in this game; a bad roll is never green; the right form settles an odd job."""
import json, os, re, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_043_repairs import Case, setUpModule  # noqa: F401
from test_046_side_stories import cmds, debrief
from clearance import sheet
from clearance import world as W


class Words(unittest.TestCase):
    def test_every_class_and_quirk_has_its_words(self):
        for k in sheet.book()['Classes']:
            for lv in (1, 2, 3):
                self.assertTrue(W.does(k['Name'], lv), (k['Name'], lv))
                self.assertIn(W.does(k['Name'], lv).split(':')[0], k['Features'][str(lv)])          # the book's names
        for q in sheet.book()['Quirks']:
            self.assertNotEqual(W.quirk_rule(q['Name']), 'an unregistered talent.')
        self.assertNotRegex(json.dumps(W.data('features')['Classes']) + json.dumps(W.data('features')['Quirks']), r'\bGM\b')

    def test_no_card_or_page_speaks_to_a_gm(self):
        w = W.World(3)
        for c in ('ring', 'style thick', 'dice sunny', 'name Dora Quill'):
            w.act(c)
        self.assertFalse([c for c in w.card_options() if re.search(r'\bGM\b', json.dumps(c))])

    def test_a_uniform_is_not_a_form(self):
        w = debrief(cls='Courier')
        w.scene, w.screen = 's1', 'scene'
        for txt, want in (('Three people in soft grey uniforms.', 0), ('There is a form on the desk.', 1), ('Forms, forms, forms.', 1)):
            w.mission = dict(w.mission, Scenes={'s1': {'Title': 'A room', 'Text': [txt], 'Choices': []}})
            w.team[0]['quirk'] = 'Lucky'
            self.assertEqual(w._skill_adv(w.team[0], 'Etiquette'), want, txt)


class TheRightForm(unittest.TestCase):
    def test_it_settles_an_odd_job(self):
        w = debrief(cls='Archivist')
        me = w.team[0]
        me['level'], me['feat_used'] = 2, []
        w.act('aside J1')
        w.act(cmds(w)[0])
        c = [c for c in cmds(w) if c.endswith('__files')]
        self.assertTrue(c)
        had = me['smiles']
        w.act(c[0])
        self.assertEqual((w.screen, me['smiles']), ('debrief', had + 1))

    def test_no_express_lift_inside_a_story(self):
        w = debrief(cls='Lift Attendant')
        w.team[0]['level'], w.team[0]['feat_used'] = 2, []
        w.act('aside J5')
        self.assertFalse([c for c in cmds(w) if 'express' in c])


class Colours(Case):
    def test_a_bad_roll_is_never_green(self):
        import play
        v = self.view(debrief())
        me = v.w.team[0]['name']
        for ln, bad in (('[ROLL] %s at the press: d20 4 +4 = 8 vs AC 11. MISS.' % me, True), ('[ROLL] %s at the press: d20 14 +4 = 18 vs AC 11. HIT.' % me, False),
                        ('[ROLL] the press at %s: d20 4 +4 = 8 vs AC 11. MISS.' % me, False), ('[ROLL] the press at %s: d20 14 +4 = 18 vs AC 11. HIT.' % me, True),
                        ('[ROLL] The Review (Ida Brisket, 5 Smiles): d20 8 + 0 = 8 vs 10. SUNNY will consider Ida Brisket again another time, and will remember having done so: +1 on the next.', True),
                        ('[ROLL] %s, Forms: d20 4 +4 = 8 vs DC 12. FAILED.' % me, True)):
            v.said, v.new_at = [ln], 0
            rows, _ = v.story_rows(400)
            self.assertEqual({r[1] for r in rows if r[0]}, {play.BAD_ROLL if bad else play.WELL}, ln)
            v.draw()


class Pinned(unittest.TestCase):
    def test_two_jobs_are_one_or_the_other(self):
        w = debrief(3, told=False)
        out = w.act('order not')
        while w.report:
            out += w.act('answer nothing')
        self.assertIn('Pinned by the door: a favour somebody needs, "The Wrong Trolley", and an odd job, either "Seven Letters for Soup" or "Damp Pipe Tally". Neither is an order.', out)


class Misses(unittest.TestCase):
    def test_the_next_miss_says_something_else(self):
        w = debrief(4)
        w.goto('s2')
        ch = next(c for c in w.choices() if c['Id'] == 'move')
        got = []
        for i in range(5):
            w.team[0]['smiles'] = 0
            w.dice.forced = [1] * 3
            got += [x for x in w.act('pick move') if x in [ch['Fail']] + ch['Fails']]
        self.assertEqual(got, [ch['Fail']] + ch['Fails'] + [ch['Fail']])

    def test_in_a_fight_too(self):
        w = debrief(2)
        w.goto('s3')
        A = w.fight['F']['Actions'][0]
        got = []
        for i in range(3):
            w.dice.forced = [1] * 3
            w.fight['tried'] = None                                  # 0.4.13: one try a round, so another round
            w.fight['acted'] = set()
            got += [x for x in w.act('fight act 0') if x in [A['Fail']] + A['Fails']]
        self.assertEqual(got, [A['Fail']] + A['Fails'])


class WhatEachDid(Case):
    def test_counted_and_on_the_last_page(self):
        w = debrief()
        w.act('aside S1')
        w.dice.forced = [20] * 3
        w.act('pick ' + w.choices()[0]['Id'])
        self.assertEqual(sum(v.get('well', 0) for v in w.team), 1)
        w = debrief(1)
        w.goto('s2')
        for v in w.team:
            v['quirk'] = 'Second Opinion'
        w.dice.forced = [20, 20, 1, 1] * 3
        w.act('pick count')
        self.assertEqual(sum(v.get('well', 0) for v in w.team), sum('SUCCESS' in x for x in w.log[-6:]))
        w.goto('s4')
        w.fight['foes'][0]['hp'] = 1
        w.dice.forced = [19]
        w.act('fight hit 0')
        self.assertEqual(w.team[0].get('sat'), 1)
        v = self.view(w)
        v.titled = True
        v.open_end(w)
        self.assertEqual(v.ending['Team'][0]['sat'], 1)
        v.draw()


class AtTheDesk(Case):
    def test_a_class_says_what_it_grows_into_and_a_skill_how_much_it_is_asked_for(self):
        w = W.World(3)
        for c in ('ring', 'style thick', 'dice sunny', 'name Dora Quill'):
            w.act(c)
        v = self.view(w)
        for size in range(len(v.story)):
            v.size = size
            for i, c in enumerate(w.card_options()):
                v.select_card(i, w.card_options())
                v.draw()
                L = w.desk_note(c['cmd'])
                self.assertEqual(len(L), 4)
                self.assertIn(W.does(c['cmd'][6:], 3), L[2])
                self.assertGreater(v.fit, 3)
        for k in sheet.book()['Classes']:
            w.screen, w.form = 'class', dict(w.form, placed={}, skills=[])
            w.act('class ' + k['Name'])
            w.act('score auto')
            for i, c in enumerate(w.card_options()):
                if c['cmd'].startswith('skill'):
                    v.select_card(i, w.card_options())
                    v.draw()
                    L = w.desk_note(c['cmd'])
                    self.assertRegex(L[1], r'^(\d+ cards ask|One card asks|Nobody has)')
                    self.assertIn(c['badge'].split(' ')[-1] + '.', L[2])


class Skills(unittest.TestCase):
    def test_every_skill_a_class_may_choose_is_asked_for(self):
        for k in sheet.book()['Classes']:
            for s in k['Skills']:
                self.assertGreaterEqual(W._asked_for(s), 3, s)                  # Acrobatics, Medicine, Intimidation and Civics were on the form, and on no card
        self.assertEqual((sheet.shown('Religion'), sheet.shown('Arcana'), sheet.shown('Forms')), ('Civics', 'Systems', 'Forms'))

    def test_two_dice_count_when_the_best_is_picked(self):
        w = debrief()
        w.act('aside J5')                                                   # a lift
        a, b = w.team[1], w.team[2]
        for v in w.team:
            v['quirk'], v['class'], v['skills'] = 'Lucky', 'Hygienist', []
            v['scores'] = dict(v['scores'], Int=10)
        b['scores']['Int'] = 14
        self.assertIs(w._actor({'skills': ['Investigation'], 'dc': 13}), b)
        a['scores']['Int'], a['quirk'] = 12, 'Lift Sense'
        self.assertIs(w._actor({'skills': ['Investigation'], 'dc': 13}), a)
        self.assertIs(w._actor({'skills': ['Investigation'], 'dc': 13, 'me': True}), w.team[0])


class Master(unittest.TestCase):
    def test_the_cards_say_two_where_two_are_given(self):
        for style, want, not_ in (('master', r'\+2 Frowns|2 Frowns', r'\+1 Frown|a Frown'), ('thick', r'\+1 Frown|a Frown', r'2 Frowns')):
            w = debrief(3)
            w.style = style
            cards = w.card_options()
            w.act('aside J4')
            w.dice.forced = [20] * 3
            cards += w.act('pick taste_slowly') and w.card_options()
            w.mi, w.mission = 0, W.data('mission01')
            w.flags = set()
            for s in ('s1', 's3'):
                w.goto(s)
                cards += w.card_options()
            said = [c['detail'] for c in cards if 'Frown' in c['detail'] and 'Taken' not in c['title']]
            self.assertGreaterEqual(len(said), 6)
            for d in said:
                self.assertRegex(d, want)
                self.assertNotRegex(d, not_)


class Aim(unittest.TestCase):
    def test_nobody_is_stopped_twice(self):
        w = debrief(0)
        w.goto('s4')
        for v in w.team:
            v['quirk'], v['class'] = 'Machine Whisperer', 'Technician'
        big = max(w.fight['foes'], key=lambda x: x['max'])
        self.assertIs(w._aim(True), big)
        self.assertTrue(any(big['name'] in c['detail'] for c in w.card_options() if c['cmd'] == 'fight quirk'))
        w.act('fight quirk')
        self.assertTrue(big['skip'])
        self.assertIsNot(w._aim(True), big)
        w.dice.forced = [1]
        w.act('fight haveyoutried')
        self.assertEqual(sum(bool(x.get('skip')) for x in w.fight['foes']), 2)


class InTheBunks(unittest.TestCase):
    L = [e for k in ('Mission', 'Between') for e in W.data('echoes')[k]]

    def test_each_can_happen(self):
        can = set()
        for i, m in enumerate(W.MISSIONS):
            for sc in W.data(m)['Scenes'].values():
                for c in sc.get('Choices', []):
                    can |= {'m%d:%s' % (i + 1, c['Do'][k]) for k in ('flag', 'flag2', 'flag_pass', 'flag_pass2') if c['Do'].get(k)}
                    can |= {'m%d:%s' % (i + 1, f) for f in (c.get('Flag') or {}).values()}
        for aid, a in W.asides().items():
            can |= {'%s:%s' % (aid, sc['Reward']['flag']) for sc in a['Scenes'].values() if sc.get('Reward')}
            can |= {'%s:%s' % (aid, c['Id']) for sc in a['Scenes'].values() for c in sc['Choices'] if c['Do'].get('end_job')} | ({aid + ':missed'} if aid[0] == 'J' else set())
        for e in self.L:
            for c in e['If']:
                self.assertIn(c.replace('not ', ''), can)
        told = {c for e in self.L for c in e['If']}
        for aid in ('S1', 'S2', 'S3', 'J1', 'J2', 'J3', 'J4', 'J5'):                  # each way out of each is heard of again; J6 has no night after it
            self.assertFalse({x for x in can if x.startswith(aid + ':')} - told, aid)

    def test_one_about_the_mission_and_one_about_the_rest_each_once(self):
        w = debrief(2)
        w.flags |= {'umbrella', 'keep', 'returned'}
        w.ever |= {'m1:thrupp', 'S1:side01_done_tag', 'J2:missed'}
        words = {e['Text']: e['If'][0] for e in self.L}
        got = []
        for n in range(3):
            got.append([words[x] for x in w.act('next') if x in words])
            w._end()
            w.act('order not')
            while w.report:
                w.act('answer nothing')
        self.assertEqual(got[0], ['m3:umbrella', 'J2:missed'])
        self.assertEqual(got[1][-1], 'S1:side01_done_tag')
        self.assertFalse([x for x in got[1] + got[2] if x.startswith(('m1', 'm3')) or x == 'J2:missed'])

    def test_an_old_job_done_again_is_told_as_it_went_the_last_time(self):
        w = debrief(3)
        w.ever |= {'J1', 'J1:one_leak'}
        w.act('aside J1')
        w.dice.forced = [1] * 3
        w.act(cmds(w)[0])
        w.dice.forced = [1] * 3
        w.act(cmds(w)[0])
        while w.aside():
            w.act('smile no')
        self.assertEqual({x for x in w.ever if x.startswith('J1:')}, {'J1:missed'})


if __name__ == '__main__':
    unittest.main()

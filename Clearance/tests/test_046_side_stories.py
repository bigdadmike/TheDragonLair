"""0.4.6 (Duet): Quill's three side stories and three odd jobs between the missions, SUNNY's word on the second die, and the keys alone from the title
to the first turn of play (Oracle's ruling, 2026-12-22 19:53)."""
import copy, json, os, re, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_043_repairs import Case, ev, play_to, same, setUpModule  # noqa: F401
import pygame
from clearance import rules, saves
from clearance import world as W
from clearance.world import World

K = pygame
DATA = os.path.join(os.path.dirname(W.__file__), 'data', 'side')


def debrief(mi=0, seed=7, own=False, told=True, cls='Hygienist'):
    w = World(seed)
    for c in ('ring', 'style thick', 'dice sunny', 'name Dora Quill', 'class ' + cls, 'score auto', 'skill Athletics', 'skill Perception', 'sign', 'envelope', 'begin'):
        w.act(c)
    w.mi, w.mission = mi, W.data(w.missions[mi])
    w._end()
    w.own_dice = own
    if told:
        w.act('order not')
        if w.report:
            w.act('answer nothing')
    return w


def cmds(w):
    return [c for _, c in w.options()]


class Files(unittest.TestCase):
    def test_quills_files_use_only_keys_the_game_reads(self):
        known = {'check', 'go', 'flag', 'flag_pass', 'flag_pass2', 'end_side', 'smile_pass', 'frown_fail', 'end_job'}
        for f in W.ASIDE_FILES:
            with open(os.path.join(DATA, f + '.json'), encoding='utf-8') as h:
                a = json.load(h)
            for sid, sc in a['Scenes'].items():
                self.assertLessEqual(set(sc), {'Zone', 'Title', 'Text', 'Choices', 'Ending', 'Reward', 'Again', 'TextIf'}, (f, sid))      # Again: 0.4.8, an odd job's second visit
                self.assertLessEqual(set(sc.get('Reward', {})), {'smile', 'flag', 'frown_if_unstealthed'})
                for ch in sc['Choices']:
                    self.assertLessEqual(set(ch['Do']), known, (f, sid))
                    if 'check' in ch['Do']:
                        self.assertTrue(ch['Pass'] and ch['Fail'])
                        self.assertEqual(ch['Do']['check']['dc'], rules.DC_BY_ZONE[a['Scenes']['s1']['Zone']] if a['Id'][0] == 'J' else ch['Do']['check']['dc'])
                    if ch['Do'].get('go'):
                        self.assertIn(ch['Do']['go'], a['Scenes'])

    def test_no_writers_marks_in_a_title(self):
        for a in W.asides().values():
            for sc in a['Scenes'].values():
                self.assertNotRegex(sc['Title'], r'\((Start|Turn)\)|Ending')

    def test_no_scene_shares_a_name_with_a_missions(self):
        mine = {s for a in W.asides().values() for s in a['Scenes']}
        for m in W.MISSIONS:
            self.assertFalse(mine & set(W.data(m)['Scenes']))


class Offers(unittest.TestCase):
    def test_none_before_the_order_is_told(self):
        w = debrief(told=False)
        self.assertEqual(cmds(w), ['order done', 'order not'])

    def test_one_story_and_one_job_to_a_debrief(self):
        w, got = debrief(), []
        for mi in range(6):
            w.mi, w.mission, w.flags = mi, W.data(w.missions[mi]), set()
            w._end()
            w.act('order not')
            if w.report:
                w.act('answer nothing')
            while True:
                a = [c for c in cmds(w) if c.startswith('aside')]
                if not a:
                    break
                got.append(a[0][6:])
                w.act(a[0])
                while w.aside():
                    w.act(cmds(w)[0])
                self.assertEqual(w.screen, 'debrief')
            self.assertIn('next' if mi < 5 else 'end', cmds(w))
        self.assertEqual(got, ['S1', 'J1', 'S2', 'J2', 'S3', 'J3', 'J4', 'J5', 'J6'])              # 0.4.11: six jobs, so that none comes round by itself

    def test_a_story_you_passed_by_comes_round_again(self):
        self.assertIn('aside S1', cmds(debrief(3)))
        w = debrief(3)
        w.ever.add('S1')
        self.assertIn('aside S2', cmds(w))
        w.ever |= {'S2', 'S3'}
        self.assertEqual([c for c in cmds(w) if c.startswith('aside S')], [])

    def test_the_cards_are_the_choices(self):
        for mi in range(6):
            w = debrief(mi)
            self.assertEqual([c['cmd'] for c in w.card_options() if c['playable']], cmds(w))
            for a in [c for c in cmds(w) if c.startswith('aside')]:
                x = copy.deepcopy(w)
                x.act(a)
                while x.aside():
                    self.assertEqual([c['cmd'] for c in x.card_options() if c['playable']], cmds(x))
                    x.act([c for c in cmds(x) if c.startswith('pick')][-1])


class Outcomes(unittest.TestCase):
    def go(self, aid, picks, dice, cls='Hygienist'):
        w = debrief(cls=cls)
        for v in w.team:
            v['quirk'] = 'Second Opinion'                      # no Quirk that touches a die
            v['smiles'] = v['frowns'] = 0
        w.team[0]['class'] = 'Hygienist'
        w.act('aside ' + aid)
        out = []
        for p, d in zip(picks, dice):
            w.dice.forced = [d, d, d] if d else []
            out += w.act('pick ' + p)
        w.dice.forced = []
        return w, out, [v['smiles'] for v in w.team], [v['frowns'] for v in w.team]

    def test_every_road_of_every_story(self):
        roads = {'S1': (('steady_trolley', 'push_quietly'), ('hand_to_receiving', 'slip_to_plumb')),
                 'S2': (('listen_closely', 'join_front_row'), ('retune_pipe', 'unplug_speaker')), 'S3': None}
        s3 = W.asides()['S3']['Scenes']
        roads['S3'] = tuple(tuple(c['Id'] for c in s3['S3.' + s]['Choices']) for s in ('s1', 's2'))
        for aid, (one, two) in roads.items():
            for a in one:
                for b in two:
                    for da in (1, 20):
                        for db in (1, 20):
                            w, out, sm, fr = self.go(aid, (a, b, 'done'), (da, db, 0))
                            end = W.asides()[aid]['Scenes'][next(c['Do']['go'] for c in W.asides()[aid]['Scenes'][aid + '.s2']['Choices'] if c['Id'] == b)]
                            self.assertEqual(w.screen, 'debrief', (aid, a, b))
                            self.assertEqual(sm, [end['Reward']['smile']] * 4)
                            self.assertEqual(sum(fr), 1 if db == 1 and end['Reward'].get('frown_if_unstealthed') else 0, (aid, a, b, da, db))
                            self.assertIn('%s:%s' % (aid, end['Reward']['flag']), w.ever)
                            self.assertIn(aid, w.ever)

    def test_an_odd_job(self):
        """0.4.11: two short scenes. The first check costs nothing and opens a third way; the second is the job."""
        for aid in ('J1', 'J2', 'J3', 'J4', 'J5', 'J6'):
            A = W.asides()[aid]['Scenes']
            for a in A[aid + '.s1']['Choices']:
                for da in (1, 20):
                    w = debrief()
                    w.team[0]['quirk'] = 'Second Opinion'
                    w.act('aside ' + aid)
                    self.assertEqual(len([c for c in w.choices()]), 2)
                    w.dice.forced = [da] * 3
                    self.assertIn(a['Pass' if da == 20 else 'Fail'], w.act('pick ' + a['Id']))
                    self.assertEqual((w.scene, len([c for c in w.choices() if w._ok_if(c)])), (aid + '.s2', 3 if da == 20 else 2), (aid, a['Id'], da))
                for c in A[aid + '.s2']['Choices']:
                    w, out, sm, fr = self.go(aid, (a['Id'], c['Id']), (20, 20))
                    self.assertEqual((w.screen, sm, sum(fr)), ('debrief', [1] * 4, 0))
                    self.assertIn(c['Pass'], out)
                    w, out, sm, fr = self.go(aid, (a['Id'], c['Id']), (20, 1))
                    self.assertEqual((w.screen, sm, sum(fr)), ('debrief', [0] * 4, 1))
                    self.assertIn(c['Fail'], out)
                    self.assertFalse([x for x in cmds(w) if x.startswith('aside J')])

    def test_every_card_says_what_its_roll_is_for(self):
        for aid in ('S1', 'S2', 'S3', 'J1', 'J2', 'J3', 'J4', 'J5', 'J6'):
            w = debrief()
            w.act('aside ' + aid)
            for c in w.card_options():
                self.assertTrue(not c['cmd'].startswith('pick') or 'A miss costs nothing.' in c['detail'], c)
            w.dice.forced = [20] * 3
            w.act('pick ' + w.choices()[0]['Id'])
            for c in [c for c in w.card_options() if c['cmd'].startswith('pick')]:
                self.assertRegex(c['detail'], r'\+\d Smiles? each (if it goes well, \+1 Frown for|however it goes)', c)
            w = debrief()
            w.act('aside ' + aid)
            w.dice.forced = [1] * 3
            w.act('pick ' + w.choices()[0]['Id'])
            self.assertEqual([c['reason'] for c in w.card_options() if not c['playable']], ['Needs a success in the scene before'])

    def test_from_the_fourth_debrief_an_old_job_is_there_as_well(self):
        for mi in range(6):
            w = debrief(mi)
            self.assertEqual([c for c in cmds(w) if c.startswith('aside J')], ['aside J%d' % n for n in (mi + 1, mi - 2) if n > 0])

    def test_a_first_check_that_goes_well_opens_a_third_way_out(self):
        for aid in ('S1', 'S2', 'S3'):
            A = W.asides()[aid]['Scenes']
            for a in A[aid + '.s1']['Choices']:
                w = self.go(aid, (a['Id'],), (1,))[0]
                self.assertEqual(len([c for c in w.choices() if w._ok_if(c)]), 2)
                c = A[aid + '.s2']['Choices'][2]
                for d in (1, 20):
                    w, out, sm, fr = self.go(aid, (a['Id'], c['Id'], 'done'), (20, d, 0))
                    R = A[c['Do']['go']]['Reward']
                    self.assertEqual((w.screen, sm, sum(fr)), ('debrief', [R['smile']] * 4, 0))
                    self.assertIn('%s:%s' % (aid, R['flag']), w.ever)

    def test_the_next_mission_starts_as_ever(self):
        w = self.go('S1', ('push_quietly', 'slip_to_plumb', 'done'), (1, 1, 0))[0]
        w.act('next')
        self.assertEqual((w.mi, w.scene, w.screen), (1, 's1', 'scene'))
        self.assertFalse(w.flags & {'off-side', 'off-job'})
        self.assertIn('S1', w.ever)


class Keeping(Case):
    def test_saved_and_opened_at_every_step(self):
        for aid in ('S1', 'S2', 'S3', 'J1', 'J2', 'J3', 'J4', 'J5', 'J6'):
            w = debrief(int(aid[1]) - 1)
            w.act('aside ' + aid)
            while w.aside():
                x, said = saves.world_from(json.loads(json.dumps(saves.state_of(w))))
                self.assertEqual(json.dumps(x.to_json()), json.dumps(json.loads(json.dumps(w.to_json()))))
                self.assertEqual(cmds(x), cmds(w))
                self.assertIn(w.aside()['Title'], saves.name_of(w))
                self.assertTrue(saves.story(w))
                c = [c for c in cmds(w) if c.startswith('pick')][-1]
                self.assertEqual(w.act(c), x.act(c))

    def test_a_scene_that_is_not_there_is_refused(self):
        w = debrief()
        w.act('aside S1')
        for bad in ('S1.s9', 'S9.s1', 'x'):
            s = json.loads(json.dumps(saves.state_of(w)))
            s['world']['scene'] = bad
            self.assertRaises(saves.SaveRefused, saves.world_from, s)

    def test_the_window_shows_each(self):
        for aid in ('S1', 'S2', 'S3', 'J1', 'J2', 'J3', 'J4', 'J5', 'J6'):
            v = self.view(debrief(int(aid[1]) - 1))
            v.draw()
            v.do('aside ' + aid)
            while v.w.aside():
                v.draw()
                self.assertIn(v.w.aside()['Title'].upper(), v._zone_badge_text())
                self.assertEqual(v.title(), v.w.here()['Title'])
                v.do(cmds(v.w)[0])
            v.draw()


class EndCard(Case):
    def test_the_end_card_names_the_side_stories(self):
        v = self.view(debrief(5))
        v.titled = True
        v.w.ever |= {'S1', 'S3', 'S1:side01_done_plumb', 'm1:stamped'}
        v.open_end(v.w)
        self.assertEqual(v.ending['Favours'], ['The Wrong Trolley', 'The Borrowed Stamp'])
        v.draw()

    def test_help_fits(self):
        v = self.view()
        v.open_help()
        v.draw()
        self.assertLessEqual(v.help_low, 922)


class SecondDie(unittest.TestCase):
    BETTER, YOURS = "SUNNY rolled one too, and SUNNY's was better. You're welcome.", 'SUNNY rolled one too. Yours was better. SUNNY is so proud.'

    def roll(self, given, forced):
        w = debrief(own=True)
        w.act('aside S1')
        w._skill_adv = lambda v, sk: 1
        for v in w.team:
            v['quirk'] = 'Second Opinion'
        w.dice.forced = list(forced)
        return w.act_with('pick steady_trolley', given), w

    def test_sunny_says_whose_was_better(self):
        for given, forced, want in (([4, None], [15], self.BETTER), ([15, None], [4], self.YOURS), ([None, 15], [4], self.YOURS), ([None, 4], [15], self.BETTER)):
            out, w = self.roll(given, forced)
            at = out.index(want)
            self.assertTrue(out[at - 1].startswith('[ROLL]') and '(of ' in out[at - 1])
            self.assertIn(want, w.log)

    def test_and_nothing_when_both_were_yours_or_the_same(self):
        for given, forced in (([4, 15], []), ([None, None], [4, 15]), ([9, None], [9])):
            out, w = self.roll(given, forced)
            self.assertFalse([m for m in out if 'rolled one too' in m])

    def test_and_nothing_when_sunny_rolls_them_all(self):
        w = debrief()
        w.act('aside S1')
        w._skill_adv = lambda v, sk: 1
        self.assertFalse([m for m in w.act('pick steady_trolley') if 'rolled one too' in m])


class Odds(unittest.TestCase):
    def test_the_card_says_what_the_dice_do(self):
        w = debrief()
        w.act('aside S1')
        for v in w.team:
            v['quirk'] = 'Second Opinion'
        for adv in (0, 1):
            w._skill_adv = lambda v, sk: adv
            c = w.card_options()[0]
            says = int(re.search(r'~(\d+)%', c['detail']).group(1))
            self.assertEqual('two dice' in c['detail'], bool(adv))
            n = 0
            for i in range(3000):
                x = World(i)
                x.team, x.scene, x.screen, x.flags = copy.deepcopy(w.team), w.scene, 'scene', set()
                x._skill_adv = lambda v, sk: adv
                n += any('SUCCESS' in m for m in x.act(c['cmd']))
            self.assertAlmostEqual(says, n / 30.0, delta=4)

    def test_sunny_says_it_once_to_a_scene(self):
        w = debrief(own=True)
        w.scene, w.screen = 's2', 'scene'
        for i, want in enumerate((1, 0)):
            w.dice.shared = [('15 (of 15 and 4)', 'you')]
            out = w._sunny_rolled_too(['[ROLL] Ida, Athletics: d20 15 (of 15 and 4) +4 = 19'], 's2')
            self.assertEqual(sum('rolled one too' in m for m in out), want)

    def test_no_title_ends_on_a_small_word(self):
        for a in W.asides().values():
            for sid, sc in a['Scenes'].items():
                w = debrief()
                w.scene, w.screen = sid, 'scene'
                for c in w.card_options():
                    self.assertNotRegex(c['title'], r' (the|a|and|to|into|of|in|before|from)\.\.\.$')


class StillNo(unittest.TestCase):
    def test_a_failed_talk_is_not_told_in_the_same_words_each_time(self):
        w = debrief(4)
        w.goto('s3')
        self.assertEqual(w.screen, 'fight')
        fail, said = w.fight['F']['Talk']['Fail'], []
        for n in range(4):                                          # 0.4.13: one try a round
            w.dice.forced = [1, 1]
            said += w.act('fight talk')
            self.assertNotIn('fight talk', [c for _, c in w.options()])
            w.fight.update(round=w.fight['round'] + 1, acted=set())
        self.assertEqual(said.count(fail), 1)
        self.assertEqual(sum(m in W._STILL_NO for m in said), 3)
        self.assertEqual(len({m for m in said if m in W._STILL_NO}), 3)


class Names(unittest.TestCase):
    def test_a_ring_is_always_the_ring(self):
        for m in W.MISSIONS:
            for sc in W.data(m)['Scenes'].values():
                self.assertNotRegex(sc['Title'], r'\((Damp|Ring|Promenade|Sunroof)')


class Keys(Case):
    """Every screen up to the first turn of play, with no mouse at all."""
    def titled(self):
        v = self.view()
        v.titled = True
        v.open_title()
        v.draw()
        return v

    def press(self, v, k, ch=''):
        v.key(ev(k, ch))
        v.draw()

    def test_enter_alone(self):
        v, n = self.titled(), 0
        while not (v.w.screen == 'scene' and not v.page):
            n += 1
            self.assertLess(n, 60, (v.page, v.w.screen))
            if v.w.screen == 'name' and not v.typed and not v.page:
                for ch in 'Dora':
                    self.press(v, ord(ch.lower()), ch)
            self.press(v, K.K_RETURN, '\r')
        self.assertEqual(v.w.scene, 's1')

    def test_a_number_picks_and_esc_goes_back(self):
        v = self.titled()
        self.press(v, K.K_2, '2')
        for _ in range(3):
            if v.page:
                self.press(v, K.K_RETURN, '\r')
        self.assertFalse(v.page)
        self.press(v, K.K_RETURN, '\r')                       # the bell
        self.press(v, K.K_3, '3')
        self.press(v, K.K_RETURN, '\r')
        self.assertEqual(v.w.style, 'master')
        self.press(v, K.K_ESCAPE)
        self.assertTrue(v.menu)
        self.press(v, K.K_ESCAPE)
        self.assertFalse(v.menu)


if __name__ == '__main__':
    unittest.main()

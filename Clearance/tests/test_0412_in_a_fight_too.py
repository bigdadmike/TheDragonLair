"""0.4.12 (Gandor 12-23 05:26 and 06:21; Duet by hand): what a class and a Quirk give in a scene they give in a fight; a wet floor; three promises of the first level; the game's own letters."""
import json, os, re, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_043_repairs import Case, setUpModule  # noqa: F401
from clearance import rules, sheet
from clearance import world as W

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def team(cls='Archivist', mi=0, seed=3, style='thick'):
    w = W.World(seed)
    for c in ('ring', 'style ' + style, 'dice sunny', 'name Nell Abernathy', 'class ' + cls, 'score auto'):
        w.act(c)
    for k in sheet.klass(cls)['Skills'][:2]:
        w.act('skill ' + k)
    for c in ('sign', 'envelope', 'begin'):
        w.act(c)
    for v in w.team:
        v['quirk'] = 'Forgettable Face'                             # does nothing for a die
    while w.mi < mi:
        w.next_mission()
    return w


def fight(cls='Archivist', mi=0, **k):
    w = team(cls, mi, **k)
    w.goto(next(s for s, sc in w.mission['Scenes'].items() if sc.get('Fight')))
    return w


def cmds(w):
    return [c for _, c in w.options()]


class AsInAScene(unittest.TestCase):
    def test_two_dice_in_a_fight_are_the_two_dice_of_a_scene(self):
        for cls in [c['Name'] for c in sheet.book()['Classes']]:
            for q in [x['Name'] for x in sheet.book()['Quirks']]:
                w = fight(cls, 3)
                me = w.team[0]
                me['quirk'], me['level'] = q, 2
                for sk in sheet.book()['Skills']:
                    want = w._skill_adv(me, sk) or int(cls == 'Technician' and sk == 'Systems')
                    self.assertEqual(w._fight_adv(me, sk), want, (cls, q, sk))

    def test_a_technician_has_one_die_for_arcana(self):
        w = fight('Technician', 5)
        w.team[0]['level'] = 3
        self.assertEqual((w._fight_adv(w.team[0], 'Arcana'), w._fight_adv(w.team[0], 'Systems')), (0, 1))

    def test_an_echo_talks_a_fight_down_with_two_dice(self):
        w = fight()
        w.team[0]['quirk'] = 'Echo'
        w.dice.forced = [2, 19]
        out = w.act('fight talk')
        self.assertIn('d20 19 (of 2 and 19)', ' '.join(out))
        self.assertIsNone(w.fight)

    def test_paper_sight_and_quick_hands_need_no_roll(self):
        w = fight(mi=4)                                             # the stewards hear Forms
        me = w.team[0]
        me['quirk'], me['skills'] = 'Paper Sight', ['Forms', 'History']
        card = next(c for c in w.card_options() if c['cmd'] == 'fight talk')
        self.assertEqual(card['badge'], 'No Roll')
        self.assertIn('without a roll (Paper Sight)', card['detail'])
        n = len(w.dice.log)
        w.act('fight talk')
        self.assertEqual((w.fight, len(w.dice.log), me['quirk_uses']), (None, n, 1))

    def test_lucky_and_cross_reference(self):
        w = fight()
        w.team[0]['quirk'] = 'Lucky'
        w.fight['acted'] = {1, 2, 3}                                # 0.4.13: whoever has the best chance talks; here, you
        w.dice.forced = [1, 20]
        out = ' '.join(w.act('fight talk'))
        self.assertIn('d20 1 ', out)                                # the die that failed is told as well
        self.assertIsNone(w.fight)
        w = fight('Archivist', 1)                                   # Wellness hears Medicine, which goes by Wisdom
        w.team[0]['skills'] = ['Medicine', 'Forms']
        b = sheet.skill_bonus(w.team[0], 'Medicine')
        w.fight['acted'] = {1, 2, 3}
        w.dice.forced = [w._talker()[2] - b - 1]                    # missed by one
        self.assertIn('Cross-Reference', ' '.join(w.act('fight talk')))
        self.assertIsNone(w.fight)

    def test_the_words_say_once_a_mission(self):
        Q = W.data('features')['Quirks']
        for q in ('Machine Whisperer', 'Soothing Voice', 'Small Fire', 'Second Opinion'):
            self.assertIn('once a mission', Q[q], q)
        self.assertIn('never the last', Q['Small Fire'])


class WetFloor(unittest.TestCase):
    def slip(self, w, die=1):
        w.dice.forced = [die]
        out = []
        return w._wet_floor(w.fight['F']['WetFloor'], out), ' '.join(out)

    def test_a_later_fight_has_one(self):
        wet = [n for n in range(1, 7) if any((s.get('Fight') or {}).get('WetFloor') for s in W.data('mission%02d' % n)['Scenes'].values())]
        self.assertEqual(wet, [1, 6])                               # Spotless comes at Mission 6

    def test_whoever_slips_is_easier_to_hit_for_that_round(self):
        w = fight(mi=5)
        for v in w.team:
            v['class'] = 'Technician'
        who, said = self.slip(w)
        self.assertIn(who, w.team)
        self.assertIn('two dice', said)
        self.assertIsNone(self.slip(w, 20)[0])
        w._wet_floor = lambda wf, out: w.team[1]
        w.fight['round'] = 1
        out = ' '.join(w._foes_turn())
        hits = re.findall(r'at (\w+ \w+): d20 \d+ ?(\(of [^)]*\))?', out)
        self.assertTrue(hits)
        for name, two in hits:
            self.assertEqual(bool(two), name == w.team[1]['name'], out)
        w.fight['round'] = 2
        self.assertNotIn('(of', ' '.join(w._foes_turn()))           # every other round, and then they are up again

    def test_who_does_not_slip(self):
        w = fight('Lift Attendant', 5)
        self.assertEqual(self.slip(w)[0], None)
        w = fight(mi=5)
        for v in w.team:
            v['quirk'], v['class'] = 'Damp Lungs', 'Technician'
        self.assertIsNone(self.slip(w)[0])
        for q, c, lv, two in (('Too Calm', 'Courier', 1, True), ('Echo', 'Hygienist', 3, True), ('Echo', 'Hygienist', 2, False)):
            for v in w.team:
                v.update({'quirk': q, 'class': c, 'level': lv})
            w.dice.forced = [1, 20]
            out = []
            self.assertEqual(w._wet_floor(w.fight['F']['WetFloor'], out) is None, two, (q, c, lv))

    def test_the_vest_and_the_floor_cancel_out(self):
        w = fight('Safety Steward', 5)
        w._wet_floor = lambda wf, out: w.team[1]
        for n in range(20):
            w.fight['round'] = 1
            for v in w.team:
                v['hp'], v['down'] = v['max_hp'], False
            for name, two in re.findall(r'at (\w+ \w+): d20 \d+ ?(\(of [^)]*\))?', ' '.join(w._foes_turn())):
                self.assertEqual(bool(two), name not in (w.team[0]['name'], w.team[1]['name']))


class ThreePromises(unittest.TestCase):
    def test_the_clipboard(self):
        w = fight('Safety Steward', 5)
        w.act('fight clipboard')
        self.assertEqual((w.fight['hazard'], w._hero() is w.team[1]), (0, True))      # the sergeant, and it took the turn
        self.assertIn('(of ', ' '.join(w.act('fight hit 0')))
        self.assertNotIn('(of ', ' '.join(w.act('fight hit 1')))
        w.fight['acted'] = set()
        w.fight['hazard'] = None
        self.assertNotIn('fight clipboard', cmds(w))
        self.assertEqual(w.act('fight clipboard'), ['That card is not in your hand.'])
        self.assertIs(w._hero(), w.team[0])

    def test_the_sealed_item(self):
        w = fight('Courier', 5)
        w.team[2]['hp'] = 1
        self.assertIn(w.team[2]['name'], next(c for c in w.card_options() if c['cmd'] == 'fight sealed')['detail'])
        w.act('fight sealed')
        self.assertEqual((w.fight['signed'], w._hero() is w.team[0]), (2, True))      # it takes no turn
        self.assertNotIn('fight sealed', cmds(w))
        for n in range(20):
            w.fight['round'] = 2
            for v in w.team:
                v['hp'], v['down'] = 99, False
            for name, two in re.findall(r'at (\w+ \w+): d20 \d+ ?(\(of [^)]*\))?', ' '.join(w._foes_turn())):
                self.assertEqual(bool(two), name == w.team[2]['name'])

    def test_the_vest_leaves_the_sealed_item_for_the_steward(self):
        w = fight('Courier', 5)
        w.team[1]['class'] = 'Safety Steward'
        self.assertIs(w._sealed_for()[0], w.team[1])

    def test_a_precedent_is_true(self):
        """What it says of a card is what the debrief then does."""
        seen = 0
        for mi in range(6):
            w = team('Archivist', mi)
            for sid, sc in w.mission['Scenes'].items():
                if sc.get('Fight'):
                    continue
                w.goto(sid)
                w.flags.add('moved')                                # Mission 5: the motion is on the table
                for cid, said in w._precedent().items():
                    ch = next(c for c in sc['Choices'] if c['Id'] == cid)
                    d, F = ch['Do'], ch.get('Flag') or {}
                    always = {d[k] for k in ('flag', 'flag2') if d.get(k)}
                    good = always | {d[k] for k in ('flag_pass', 'flag_pass2') if d.get(k)} | ({F['Full']} if F.get('Full') else set())
                    for bad, flags in ((False, good), (True, always | {F[k] for k in ('Half', 'Fewer') if F.get(k)})):
                        lines = [x for x in said if ('badly' in x) == bad]
                        if not lines:
                            continue
                        t = team('Archivist', mi)
                        t.flags |= flags
                        end = ' '.join(t._end())
                        seen += 1
                        if 'Frown' in lines[0]:
                            self.assertIn('SUNNY frowns at everybody', end, (mi, cid, lines))
                        elif 'nobody got' in lines[0]:
                            self.assertNotIn('nothing bad on file', end, (mi, cid, lines))
                        else:
                            self.assertIn('SUNNY smiles at', end, (mi, cid, lines))
        self.assertGreater(seen, 12)

    def test_every_mission_has_a_place_for_it_and_it_is_said_once(self):
        for mi in range(6):
            w = team('Archivist', mi)
            here = []
            for sid, sc in w.mission['Scenes'].items():
                if not sc.get('Fight'):
                    w.goto(sid)
                    w.flags.add('moved')
                    here += [sid] if 'precedent' in cmds(w) else []
            self.assertTrue(here, mi + 1)
        w = team('Archivist', 1)
        w.goto('s3')
        out = w.act('precedent')
        self.assertIn('"Turn the camera back": the last time, SUNNY gave everybody a Smile.', out)
        self.assertNotIn('precedent', cmds(w))
        self.assertIn('Precedent: the last time', next(c for c in w.card_options() if c['cmd'] == 'pick back')['detail'])
        self.assertEqual(w.act('precedent'), ['That card is not in your hand.'])


class ByHand(unittest.TestCase):
    def test_a_fight_does_not_say_one_line_eight_times(self):
        for n in range(1, 7):
            F = next(s['Fight'] for s in W.data('mission%02d' % n)['Scenes'].values() if s.get('Fight'))
            for k in ('Hits', 'Downs'):
                self.assertGreater(len(F[k]), 1)
                for t in F[k]:
                    self.assertIn('{foe}', t)
                    self.assertTrue(k == 'Downs' or '{who}' in t)

    def test_those_on_the_floor_do_not_second_a_motion(self):
        for mi in (1, 3, 4, 5):
            w = fight(mi=mi)
            T = w.fight['F']['Talk']
            w.fight['foes'][0].update(hp=0, down=True)
            w.dice.forced = [20, 20]
            self.assertIn(T['PassFew'], w.act('fight talk'))

    def test_a_pep_talk_says_what_it_took(self):
        w = fight(mi=1)
        for v in w.team:
            v['temp_hp'] = 99
        for n in range(6):
            w.fight['round'] = 2
            out = ' '.join(w._foes_turn())
            self.assertNotIn(' 0 damage', out)
            if 'damage' in out:
                self.assertIn('the Pep Talk takes it all', out)
                return
        self.fail('nobody was hit')

    def test_of_two_alike_the_one_nearly_down_is_not_stopped(self):
        w = fight()
        w.fight['foes'][0].update(hp=0, down=True)
        w.fight['foes'][1]['hp'] = 1
        self.assertIs(w._aim(), w.fight['foes'][2])

    def test_a_club_you_never_answered_is_a_chance_gone_by(self):
        w = team()
        w.goto('end')
        self.assertEqual(w.asks_says(), 'The chance has gone by.')


class Letters(Case):
    LINES = {18: 7, 22: 9, 26: 10}

    def test_no_page_asks_the_pc_for_its_letters(self):
        for n in os.listdir(os.path.join(HERE, 'view')):
            if n.endswith('.py'):
                with open(os.path.join(HERE, 'view', n), encoding='utf-8') as f:
                    src = f.read()
                self.assertNotIn('SysFont', src, n)
                self.assertNotRegex(src, r'Font\(None', n)

    def test_every_letter_of_the_game_is_there(self):
        import letters
        have = set()
        for folder, _, names in os.walk(os.path.join(HERE, 'clearance', 'data')):
            for n in names:
                if n.endswith('.json'):
                    with open(os.path.join(folder, n), encoding='utf-8') as f:
                        have |= set(f.read())
        for b, i in ((False, False), (True, False), (False, True)):
            f = letters.font(20, bold=b, italic=i)
            self.assertFalse([c for c in have if c > ' ' and f.metrics(c)[0] is None])

    def test_the_longest_page_breaks_where_it_did(self):
        """The same lines on every PC and in the browser copy: pygame and pygame-ce give these numbers too."""
        import letters
        v = self.view()
        txt = max((' '.join(s.get('Text', [])) for n in range(1, 7) for s in W.data('mission%02d' % n)['Scenes'].values()), key=len)
        self.assertEqual({n: len(v.wrap(txt, letters.font(n), 820)) for n in self.LINES}, self.LINES)


if __name__ == '__main__':
    unittest.main()

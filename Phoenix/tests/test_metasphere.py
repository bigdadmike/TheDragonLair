"""RIFT-00 step 3 (NetRunner 12-14): the Metasphere as a place, against Chapter 8 (story/04_metasphere-and-gear.md).
Run: python -m unittest tests.test_metasphere  (from the folder above)."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from phoenix import metasphere as M, rules as R


def dive(seed=1, depth='deep', owner='company', crew=None):
    return M.start(M.generate(seed, depth, owner), crew or R.new_crew(), seed=seed)


def cmds(d):
    return [o['cmd'] for o in M.options(d)]


def to(d, kind):
    """Put the divers at the first node of a kind (a test's shortcut; the walk itself is tested below)."""
    nid = next(k for k in d['site']['order'] if d['site']['nodes'][k]['kind'] == kind)
    d['at'] = nid
    d['visited'].append(nid)
    return d['site']['nodes'][nid]


class FixedDice(R.Dice):
    """Every d20 comes up the same face."""
    def __init__(self, face, seed=1):
        R.Dice.__init__(self, seed)
        self.face = face
    def d20(self, adv=False, dis=False, what="d20"):
        self.log.append((what, [self.face], self.face))
        return self.face, [self.face]


class Site(unittest.TestCase):
    def test_same_seed_same_site_and_same_dive(self):
        a, b = M.generate(42, 'fractured'), M.generate(42, 'fractured')
        self.assertEqual(a, b)
        self.assertNotEqual(M.generate(43, 'fractured')['nodes'], a['nodes'])
        j1 = M.journal(M.bot(dive(42, 'fractured')))
        j2 = M.journal(M.bot(dive(42, 'fractured')))
        self.assertEqual(j1, j2)

    def test_the_three_layers_in_order(self):
        s = M.generate(5, 'fractured')
        layers = [s['nodes'][k]['layer'] for k in s['order']]
        self.assertEqual(layers[0], 'surface')
        self.assertIn('deep', layers)
        self.assertEqual(s['nodes'][s['goal']]['kind'], 'gate')
        self.assertEqual(s['want'], 'gate')
        deep = M.generate(5, 'deep')
        self.assertEqual((deep['want'], deep['nodes'][deep['goal']]['kind']), ('file', 'archive'))
        self.assertNotIn('fractured', [n['layer'] for n in deep['nodes'].values()])

    def test_every_node_can_be_reached_and_streams_run_both_ways(self):
        for seed in range(30):
            s = M.generate(seed, 'fractured', 'power')
            seen, q = {s['start']}, [s['start']]
            while q:
                for e in s['nodes'][q.pop()]['exits']:
                    self.assertIn(q and e or e, s['nodes'])
                    self.assertIn(s['nodes'][e]['id'], s['nodes'])
                    if e not in seen:
                        seen.add(e); q.append(e)
            self.assertEqual(seen, set(s['nodes']))
            for k, n in s['nodes'].items():
                for e in n['exits']:
                    self.assertIn(k, s['nodes'][e]['exits'])

    def test_the_firewall_dc_is_the_books(self):
        self.assertEqual(next(n['dc'] for n in M.generate(1, 'deep', 'company')['nodes'].values() if n['kind'] == 'firewall'), 15)
        self.assertEqual(next(n['dc'] for n in M.generate(1, 'deep', 'power')['nodes'].values() if n['kind'] == 'firewall'), 18)
        self.assertEqual(M.GATE_DC, 18)
        self.assertEqual((M.FIND_PUBLIC, M.FIND_HIDDEN, M.SAVE_DC, M.CUT_DC), (10, 15, 13, 13))


class Avatars(unittest.TestCase):
    def test_integrity_is_full_and_is_the_hit_point_maximum(self):
        crew = R.new_crew()
        crew[0]['hp'] = 3                                           # hurt in the body: it does not carry in
        d = dive(crew=crew)
        for a, c in zip(d['avatars'], crew):
            self.assertEqual(a['integrity'], c['hp_max'])
            self.assertEqual(a['integrity_max'], c['hp_max'])

    def test_ac_is_ten_plus_intelligence_plus_the_firewall(self):
        nyx = R.new_character('nyx')
        self.assertEqual(M.avatar(nyx, firewall=1)['ac'], 10 + 3 + 1)
        self.assertEqual(M.avatar(nyx, firewall=3)['ac'], 16)
        self.assertEqual(M.avatar(R.new_character('flavia'))['ac'], 10 - 1 + 1)

    def test_intelligence_is_the_attack(self):
        a = M.avatar(R.new_character('flavia'))                     # STR 17, INT 8: strong in the meat, weak in the net
        self.assertEqual(a['atk'], 2 - 1)
        self.assertEqual(a['dice'], (1, 10))                        # the weapon in the net does what the weapon does
        self.assertEqual(M.avatar(R.new_character('nyx'))['atk'], 2 + 3)

    def test_the_diver_is_whoever_is_best_at_the_metasphere(self):
        d = dive()
        self.assertEqual(M.lead(d)['name'], 'Nyx')
        self.assertEqual(M.lead(d)['meta'], 7)
        self.assertEqual(M.lead(d, 'vault')['name'], 'Marcus Antonius')

    def test_a_game_hero_can_dive(self):
        h = {'Name': 'Nyx', 'Key': 'nyx', 'Class': 'Technomancer', 'Level': 3, 'MaxHp': 21, 'Hp': 9, 'Strain': 1, 'Bp': 2, 'BpLeft': 1,
             'Abilities': {'STR': 8, 'DEX': 15, 'CON': 13, 'INT': 17, 'WIS': 12, 'CHA': 10}, 'Skills': {'Metasphere': 7},
             'Attack': {'Name': 'Shock Code', 'Dice': [1, 8, 0]}}
        ch = M.from_hero(h)
        a = M.avatar(ch)
        self.assertEqual((a['integrity'], a['meta'], a['ac'], ch['strain']), (21, 7, 14, 1))


class Dumped(unittest.TestCase):
    def test_at_zero_integrity_you_are_dumped_feedback_and_strain(self):
        crew = R.new_crew()
        d = dive(crew=crew)
        a = d['avatars'][0]
        out = []
        M._hurt(d, a, 999, out)
        self.assertTrue(a['out'])
        self.assertTrue(1 <= crew[0]['hp_max'] - crew[0]['hp'] <= 6)             # 1d6 psychic to the body
        self.assertTrue(crew[0]['strain'] == 1 or crew[0]['mutations'] == 1)     # and 1 Strain (a rise on a 1)
        self.assertTrue(any('dumped' in l for l in out))
        self.assertIsNone(d['over'])                                               # three are still under
        self.assertNotIn(a, M.standing(d))

    def test_everyone_dumped_ends_the_dive(self):
        d = dive()
        out = []
        for a in d['avatars']:
            M._hurt(d, a, 999, out)
        self.assertEqual(d['over'], 'dumped')
        self.assertEqual(M.options(d), [])
        self.assertEqual(M.act(d, 'out'), [])

    def test_integrity_damage_does_not_hurt_the_body(self):
        crew = R.new_crew()
        d = dive(crew=crew)
        M._hurt(d, d['avatars'][1], 5, [])
        self.assertEqual(crew[1]['hp'], crew[1]['hp_max'])


class TheSurface(unittest.TestCase):
    def test_finding_what_is_public_shows_where_the_streams_go(self):
        d = dive()
        d['dice'] = FixedDice(10)
        self.assertTrue(any('You have not been there' in o['label'] for o in M.options(d)))
        out = M.act(d, 'find')
        self.assertIn('DC 10', out[0])
        self.assertTrue(d['mapped'])
        self.assertFalse(any('somewhere you have not been' in o['label'] for o in M.options(d)))
        self.assertNotIn('find', cmds(d))

    def test_what_is_not_public_is_dc_fifteen_and_goes_round_the_firewall(self):
        d = dive()
        d['dice'] = FixedDice(8)                                    # Nyx +7: 15
        self.assertEqual(next(o for o in M.options(d) if o['cmd'] == 'find deep')['pct'], 65)
        M.act(d, 'find deep')
        sentry = next(k for k, n in d['site']['nodes'].items() if n['kind'] == 'sentry')
        self.assertIn(sentry, d['found'])
        self.assertIn('go %s' % sentry, cmds(d))
        self.assertNotIn('find deep', cmds(d))

    def test_one_try_at_the_hidden_stream(self):
        d = dive()
        d['dice'] = FixedDice(2)
        M.act(d, 'find deep')
        self.assertEqual(d['found'], [])
        self.assertNotIn('find deep', cmds(d))


class TheDeep(unittest.TestCase):
    def test_a_firewall_shuts_the_way_on_but_not_the_way_back(self):
        d = dive()
        d['visited'] = ['n1', 'n2']
        n = to(d, 'firewall')
        go = [c for c in cmds(d) if c.startswith('go ')]
        self.assertEqual(go, ['go n2'])
        d['dice'] = FixedDice(8)                                    # 15 against DC 15
        out = M.act(d, 'break')
        self.assertFalse(n['locked'])
        self.assertIn('SUCCESS', out[0])
        self.assertEqual(len([c for c in cmds(d) if c.startswith('go ')]), 2)

    def test_a_failure_by_five_trips_an_alarm_and_a_near_miss_does_not(self):
        d = dive(); to(d, 'firewall'); d['dice'] = FixedDice(7)     # 14: fails by 1
        M.act(d, 'break')
        self.assertIsNone(d['alarm'])
        d = dive(); to(d, 'firewall'); d['dice'] = FixedDice(3)     # 10: fails by 5
        out = M.act(d, 'break')
        self.assertIsNotNone(d['alarm'])
        self.assertTrue(any('alarm' in l.lower() for l in out))

    def test_an_alarm_brings_a_chase_in_four_actions(self):
        d = dive(); to(d, 'firewall'); d['dice'] = FixedDice(3)
        M.act(d, 'break')
        n = 0
        while not d['chase'] and n < 10:
            M.act(d, 'break')
            n += 1
        self.assertEqual(n, M.ALARM_TURNS - 1)
        self.assertEqual(d['chase']['steps'], M.CHASE_START)
        self.assertEqual(cmds(d), ['flee', 'flee bp', 'turn', 'out'])   # R2 addendum 6: the chase roll offers a Breach Point

    def test_hiding_from_the_sentry_uses_the_metasphere_not_stealth(self):
        d = dive(); n = to(d, 'sentry'); d['dice'] = FixedDice(20)
        o = next(o for o in M.options(d) if o['cmd'] == 'hide')
        self.assertIn('Metasphere DC 15', o['label'])               # 10 + 3 + rank 2
        out = M.act(d, 'hide')
        self.assertTrue(n['passed'])
        self.assertIn('in place of Stealth', out[0])
        self.assertIsNone(d['fight'])

    def test_seen_by_the_sentry_it_is_a_fight(self):
        d = dive(); n = to(d, 'sentry'); d['dice'] = FixedDice(1)
        M.act(d, 'hide')
        self.assertTrue(d['fight'])
        self.assertEqual(d['fight']['foes'][0]['hp'], R.foe(2, 'Sentry')['hp'])
        self.assertEqual(cmds(d), ['fight', 'run', 'out'])

    def test_a_power_keeps_two_sentries_of_a_higher_rank(self):
        d = dive(owner='power'); n = to(d, 'sentry')
        M.act(d, 'attack')
        self.assertEqual([f['rank'] for f in d['fight']['foes']], [3, 3])

    def test_the_file_is_in_the_archive(self):
        d = dive(); to(d, 'archive'); d['dice'] = FixedDice(15)
        out = M.act(d, 'find')
        self.assertTrue(d['got'])
        self.assertIn('DC 15', out[0])
        self.assertNotIn('find', cmds(d))


class TheFractured(unittest.TestCase):
    def test_a_data_storm_is_an_intelligence_save_thirteen_or_two_d_six(self):
        d = dive(depth='fractured'); d['dice'] = FixedDice(1)
        before = [a['integrity'] for a in d['avatars']]
        out = []
        M._storm(d, out)
        lost = [b - a['integrity'] for b, a in zip(before, d['avatars'])]
        self.assertTrue(all(2 <= x <= 12 for x in lost), lost)
        self.assertTrue(all('DC 13' in l for l in out if l.startswith('[ROLL]')))
        d = dive(depth='fractured'); d['dice'] = FixedDice(20)
        before = [a['integrity'] for a in d['avatars']]
        M._storm(d, [])
        self.assertEqual(before, [a['integrity'] for a in d['avatars']])

    def test_a_virus_eats_one_d_six_a_turn_until_it_is_cut_out(self):
        d = dive(depth='fractured')
        a = M.lead(d)
        a['virus'] = True
        self.assertEqual(cmds(d)[0], 'cut')
        d['dice'] = FixedDice(2)                                    # the cut fails (9 against 13)
        i0 = a['integrity']
        M.act(d, 'cut')
        self.assertTrue(1 <= i0 - a['integrity'] <= 6)
        self.assertTrue(a['virus'])
        d['dice'] = FixedDice(10)
        i1 = a['integrity']
        out = M.act(d, 'cut')
        self.assertFalse(a['virus'])
        self.assertTrue(1 <= i1 - a['integrity'] <= 6)              # it bit once more on the way out
        i2 = a['integrity']
        M.act(d, 'find')
        self.assertEqual(a['integrity'], i2)

    def test_the_mirror_has_your_stats(self):
        d = dive(depth='fractured')
        nid = next(k for k, n in d['site']['nodes'].items() if n['kind'] == 'mirror')
        d['at'] = next(e for e in d['site']['nodes'][nid]['exits'])
        d['visited'].append(d['at'])
        d['site']['nodes'][d['at']]['done'] = True
        d['site']['nodes'][d['at']]['passed'] = d['site']['nodes'][d['at']]['cleared'] = True
        M.act(d, 'go %s' % nid)
        m = d['fight']['foes'][0]
        nyx = M.lead(d)
        self.assertEqual((m['ac'], m['atk'], m['hp']), (nyx['ac'], nyx['atk'], nyx['integrity_max']))
        self.assertNotIn('run', cmds(d))                             # you do not outrun your own reflection

    def test_the_gate_is_vaultlore_eighteen_and_a_clue_is_advantage(self):
        d = dive(depth='fractured'); n = to(d, 'gate')
        o = next(o for o in M.options(d) if o['cmd'] == 'open')
        self.assertIn('Vaultlore DC 18', o['label'])
        self.assertEqual(o['pct'], 35)                               # Marcus, Vaultlore +4
        d['intel'] = 1
        o = next(o for o in M.options(d) if o['cmd'] == 'open')
        self.assertIn('advantage', o['label'])
        self.assertEqual(o['pct'], 58)

    def test_going_through_costs_everyone_one_strain(self):
        crew = R.new_crew()
        d = dive(depth='fractured', crew=crew); n = to(d, 'gate'); n['open'] = True
        out = M.act(d, 'through')
        self.assertEqual(d['over'], 'through')
        self.assertTrue(all(c['strain'] == 1 or c['mutations'] == 1 for c in crew))
        self.assertEqual(len([l for l in out if 'mutation die' in l]), 4)


class Chase(unittest.TestCase):
    def _chase(self, face):
        d = dive(); to(d, 'conduit')
        d['dice'] = FixedDice(face)
        M._chase_start(d, [])
        return d

    def test_five_steps_and_you_are_gone(self):
        d = dive(); to(d, 'conduit')
        M._chase_start(d, [])
        class Win(R.Dice):
            n = 0
            def d20(self, adv=False, dis=False, what="d20"):
                Win.n += 1
                f = 15 if Win.n % 2 else 5                           # mine 15, theirs 5, each round
                self.log.append((what, [f], f)); return f, [f]
        d['dice'] = Win(1)
        steps = []
        while d['chase']:
            M.act(d, 'flee'); steps.append(d['chase']['steps'] if d['chase'] else 'gone')
        self.assertEqual(steps, [3, 'gone'])                          # R2 addendum 6 (Gandor 12-14 16:46): gone at FOUR steps, from two
        self.assertEqual(M.CHASE_FAR, 4)
        self.assertIsNone(d['fight'])

    def test_the_chase_roll_takes_a_breach_point(self):
        d = dive(); to(d, 'conduit')
        M._chase_start(d, [])
        cmds = [o['cmd'] for o in M.options(d)]
        self.assertIn('flee', cmds); self.assertIn('flee bp', cmds)
        bp = M.lead(d)['ch']['bp']
        out = M.act(d, 'flee bp')
        self.assertEqual(M.lead(d)['ch']['bp'] if M.standing(d) else bp - 1, bp - 1)
        self.assertTrue(any('With advantage: d20' in l for l in out))
        self.assertIn('Four and you are gone', M.line('chase_start', steps=2)); self.assertTrue(M.line('chase_gone').startswith('Four steps.'))   # the words follow the number

    def test_no_steps_and_they_have_you(self):
        d = dive(); to(d, 'conduit')
        M._chase_start(d, [])
        class Lose(R.Dice):
            n = 0
            def d20(self, adv=False, dis=False, what="d20"):
                Lose.n += 1
                f = 3 if Lose.n % 2 else 18
                self.log.append((what, [f], f)); return f, [f]
        d['dice'] = Lose(1)
        M.act(d, 'flee')
        self.assertEqual(d['chase']['steps'], 1)
        M.act(d, 'flee')
        self.assertIsNone(d['chase'])
        self.assertTrue(d['fight'])

    def test_a_natural_one_drops_a_storm_into_the_chase(self):
        d = dive(); to(d, 'conduit')
        M._chase_start(d, [])
        class One(R.Dice):
            n = 0
            def d20(self, adv=False, dis=False, what="d20"):
                One.n += 1
                f = 1 if One.n == 1 else 12
                self.log.append((what, [f], f)); return f, [f]
        d['dice'] = One(1)
        out = M.act(d, 'flee')
        self.assertTrue(any('data storm' in l for l in out))
        self.assertTrue(any('Intelligence save' in l for l in out))

    def test_the_button_shows_the_contest(self):
        d = dive(); to(d, 'conduit')
        M._chase_start(d, [])
        self.assertEqual(M.options(d)[0]['pct'], M._contest_pct(7, 5))
        self.assertGreater(M._contest_pct(7, 5), 50)
        self.assertEqual(M._contest_pct(5, 5), 50)


class ComingOut(unittest.TestCase):
    def test_coming_out_is_always_offered_and_ends_the_dive(self):
        d = dive()
        self.assertEqual(cmds(d)[-1], 'out')
        M.act(d, 'out')
        self.assertEqual(d['over'], 'out')

    def test_coming_out_of_a_fight_costs_a_swing_from_each(self):
        d = dive(owner='power'); to(d, 'sentry')
        M.act(d, 'attack')
        out = M.act(d, 'out')
        self.assertEqual(len([l for l in out if any(n in l for n in M.words()['SentryNames'])]), 2)        # 0.10.4: told as blows, one line for each of them
        self.assertIn(d['over'], ('out', 'dumped'))


class Odds(unittest.TestCase):
    def test_every_die_has_its_odds_on_the_button(self):
        for seed in range(12):
            d = dive(seed, 'fractured')
            n = 0
            while not d['over'] and n < 120:
                n += 1
                for o in M.options(d):
                    if 'DC ' in o['label'] or o['cmd'] in ('fight', 'flee'):
                        self.assertIsNotNone(o['pct'], o)
                        self.assertTrue(0 <= o['pct'] <= 100)
                M.bot(d, 'loud', limit=1)
                if d['over'] == 'stuck':
                    d['over'] = None

    def test_pct(self):
        self.assertEqual(M.pct(7, 15), 65)
        self.assertEqual(M.pct(7, 10), 90)
        self.assertEqual(M.pct(-1, 18), 10)
        self.assertEqual(M.pct(20, 10), 100)


class Bot(unittest.TestCase):
    def test_bots_finish_and_keep_a_shorthand_journal(self):
        for depth in ('deep', 'fractured'):
            for plan in ('careful', 'loud'):
                ends = set()
                for seed in range(40):
                    d = M.bot(dive(seed, depth), plan)
                    ends.add(d['over'])
                    j = M.journal(d)
                    self.assertTrue(j[0].startswith('t0 IN '))
                    self.assertTrue(j[-1].split(' ', 1)[1].startswith('OVER '), j[-1])
                self.assertTrue(ends <= {'out', 'through', 'dumped', 'stuck'}, ends)

    def test_hiding_pays_at_a_power(self):
        got = {}
        for plan in ('careful', 'loud'):
            dumped = 0
            for seed in range(150):
                d = M.bot(dive(seed, 'deep', 'power'), plan)
                dumped += any(a['out'] for a in d['avatars'])
            got[plan] = dumped
        self.assertLess(got['careful'], got['loud'])


if __name__ == "__main__":
    unittest.main()


class Rulings1434(unittest.TestCase):
    """Gandor 14:34: sentries by option, Breach Points in a dive, the Sleeper's voice behind a flag."""
    def _at(self, d, kind):
        nid = next(k for k, x in d['site']['nodes'].items() if x['kind'] == kind)
        d['at'] = nid; d['visited'].append(nid)
        return d['site']['nodes'][nid]

    def test_sentries_by_option(self):
        s = M.generate(1, 'deep', 'company')
        self.assertEqual((s['sentry']['rank'], s['sentry']['n']), (2, 2))                              # Gandor 15:02
        s = M.generate(1, 'deep', 'company', sentries=(2, 2)); d = M.start(s, R.new_crew(), seed=1)
        n = self._at(d, 'sentry'); M.act(d, 'attack')
        self.assertEqual([f['rank'] for f in d['fight']['foes']], [2, 2])
        s = M.generate(1, 'deep', 'company', sentries=(3, 1)); d = M.start(s, R.new_crew(), seed=1)
        n = self._at(d, 'sentry')
        self.assertIn('DC 16', next(o['label'] for o in M.options(d) if o['cmd'] == 'hide'))        # 10 + 3 + rank
        self.assertEqual((M.generate(1, 'deep', 'power')['sentry']['rank'], M.generate(1, 'deep', 'power')['sentry']['n']), (3, 2))

    def test_bp_gives_advantage_once_a_node(self):
        d = M.start(M.generate(3, 'deep', 'company'), R.new_crew(), seed=3)
        n = self._at(d, 'firewall'); L = M.lead(d); was = L['ch']['bp']
        o = {x['cmd']: x for x in M.options(d)}
        self.assertIn('break bp', o); self.assertGreater(o['break bp']['pct'], o['break']['pct'])
        out = M.act(d, 'break bp')
        self.assertEqual(L['ch']['bp'], was - 1); self.assertTrue(any('advantage:' in l for l in out)); self.assertTrue(n['bp_used'])
        self.assertNotIn('break bp', [x['cmd'] for x in M.options(d)])                              # at most once a node

    def test_bp_overdraw_costs_strain(self):
        d = M.start(M.generate(3, 'deep', 'company'), R.new_crew(), seed=3)
        self._at(d, 'firewall'); L = M.lead(d); L['ch']['bp'] = 0
        self.assertIn('OVERDRAW', next(x['label'] for x in M.options(d) if x['cmd'] == 'break bp'))
        out = M.act(d, 'break bp')
        self.assertEqual(L['ch']['strain'] + L['ch']['mutations'] > 0 or L['ch']['strain'] == 1, True); self.assertEqual(L['ch']['overdrawn'], 1)
        self.assertTrue(any('mutation die' in l for l in out))
        L['ch']['overdrawn'] = R.prof(L['ch']['level'])
        d['at'] = d['site']['start']
        self.assertFalse(any(x['cmd'].endswith(' bp') for x in M.options(d)))                       # nothing left to spend

    def test_gate_is_not_a_metasphere_check(self):
        d = M.start(M.generate(3, 'fractured', 'company'), R.new_crew(), seed=3)
        self._at(d, 'gate')
        self.assertNotIn('open bp', [x['cmd'] for x in M.options(d)])

    def test_voice_only_behind_the_flag_in_a_powers_deep(self):
        for owner, voice, want in (('power', False, False), ('company', True, False), ('power', True, True)):
            d = M.start(M.generate(5, 'fractured', owner, voice=voice), R.new_crew(), seed=5)
            self.assertNotIn('listen', [x['cmd'] for x in M.options(d)])                            # never on the Surface
            self._at(d, 'conduit')
            self.assertEqual('listen' in [x['cmd'] for x in M.options(d)], want, (owner, voice))
        self._at(d, 'gate'); self.assertNotIn('listen', [x['cmd'] for x in M.options(d)])           # nor in the Fractured layer

    def test_voice_one_true_one_false_never_marked(self):
        seen = set()
        for seed in range(40):
            d = M.start(M.generate(seed, 'fractured', 'power', voice=True), R.new_crew(), seed=seed)
            self._at(d, 'conduit'); L = M.lead(d); was = L['ch']['strain'] + 20 * L['ch']['mutations']
            out = M.act(d, 'listen')
            v = d['voice']
            self.assertEqual(sorted(c['true'] for c in v), [False, True]); self.assertNotEqual(v[0]['about'], v[1]['about'])
            self.assertNotEqual(L['ch']['strain'] + 20 * L['ch']['mutations'], was)                 # it cost 1 Strain
            self.assertNotIn('listen', [x['cmd'] for x in M.options(d)])                            # at most once a dive
            text = ' '.join(out + M.journal(d)).lower()
            for w in (' true', 'false', ' lie', 'advantage'): self.assertNotIn(w, text)
            seen.add(v[0]['true'])
        self.assertEqual(seen, {True, False})

    def test_acting_on_the_voice_hides_which_it_was(self):
        hits = {True: 0, False: 0}; tries = {True: 0, False: 0}
        for seed in range(300):
            d = M.start(M.generate(seed, 'fractured', 'power', voice=True), R.new_crew(), seed=seed)
            self._at(d, 'conduit'); M.act(d, 'listen')
            c = next((x for x in d['voice'] if x['about'] == 'open'), None)
            if not c: continue
            self._at(d, 'gate')
            self.assertIn('open voice', [x['cmd'] for x in M.options(d)])
            self.assertIsNone(next(x['pct'] for x in M.options(d) if x['cmd'] == 'open voice'))     # no odds on that button
            out = M.act(d, 'open voice')
            self.assertFalse(any('advantage' in l or ' and ' in l and '[ROLL]' in l for l in out))
            tries[c['true']] += 1; hits[c['true']] += d['site']['nodes'][d['at']]['open']
            self.assertNotIn('open voice', [x['cmd'] for x in M.options(d)])
        self.assertGreater(hits[True] / tries[True], hits[False] / tries[False] + 0.2)

    def test_bots_with_bp_and_voice_finish(self):
        for seed in range(30):
            for kw in ({'bp': True}, {'voice': 'both'}, {'voice': 'one', 'bp': True}, {'voice': 'hear'}):
                d = M.bot(M.start(M.generate(seed, 'fractured', 'power', voice=True), R.new_crew(), seed=seed), 'careful', **kw)
                self.assertIn(d['over'], ('out', 'through', 'dumped'), (seed, kw, d['over']))


class HandPlay1500(unittest.TestCase):
    """Gandor's 15:00 hand-play BADs."""
    def test_unknown_streams_can_be_told_apart(self):
        for seed in range(20):
            d = M.start(M.generate(seed, 'fractured', 'power'), R.new_crew(), seed=seed)
            for nid in d['site']['order']:
                d['at'] = nid
                unknown = [o['label'] for o in M.options(d) if 'You have not been there' in o['label']]
                self.assertEqual(len(unknown), len(set(unknown)), (seed, nid, unknown))
        self.assertEqual(M.generate(4, 'deep')['nodes']['n1']['name'], M.generate(4, 'deep', sentries=(3, 1))['nodes']['n1']['name'])

    def test_sentries_have_names_and_a_count(self):
        d = M.start(M.generate(2, 'deep', 'company'), R.new_crew(), seed=2)
        d['at'] = next(k for k, x in d['site']['nodes'].items() if x['kind'] == 'sentry')
        M.act(d, 'attack')
        names = [f['n'] for f in d['fight']['foes']]; self.assertEqual(len(set(names)), 2); self.assertTrue(set(names) <= set(M.words()['SentryNames']))
        out = M.act(d, 'fight')
        self.assertTrue(out[0].startswith('Round 1. Two sentries stand: %s (' % names[0]), out[0])
        self.assertIn("your best diver's to hit", next(o['label'] for o in M.options(d) if o['cmd'] == 'fight') if d['fight'] else "your best diver's to hit")

    def test_a_sentry_rolls_its_damage(self):
        got = set()
        for seed in range(60):
            d = M.start(M.generate(seed, 'deep', 'company'), R.new_crew(), seed=seed)
            foes = M._sentries(d); self.assertEqual(foes[0]['roll'], (2, 6, foes[0]['dmg'] - 7))
            before = sum(a['integrity'] for a in d['avatars']); M._foes_strike(d, foes[:1], [])
            got.add(before - sum(a['integrity'] for a in d['avatars']))
        self.assertGreater(len(got), 4)

    def test_sheets_by_level(self):
        self.assertEqual(R.new_crew()[3]['skills']['Metasphere'], 7)
        c = R.new_crew(level=6)
        self.assertEqual([x['level'] for x in c], [6] * 4); self.assertEqual(c[3]['skills']['Metasphere'], 9); self.assertEqual(c[0]['hp_max'], 45)
        self.assertEqual(c[0]['hp'], 45); self.assertIsInstance(c[1]['attack']['dice'], tuple); self.assertEqual(c[1]['attack']['attacks'], 2)
        self.assertEqual(R.sheet('nyx', 3), R.ICONICS['nyx'])
        d = M.bot(M.start(M.generate(1, 'fractured', 'power'), c, seed=1), 'careful'); self.assertTrue(d['over'])

    def test_named_nodes_have_their_own_look(self):
        W = M.words()
        for seed in range(10):
            for n in M.generate(seed, 'fractured', 'power')['nodes'].values():
                self.assertEqual(n['look'], [W['NodeLooks'][n['name']]])

    def test_the_fight_button_names_one_still_standing(self):
        d = M.start(M.generate(2, 'deep', 'company'), R.new_crew(), seed=2)
        d['at'] = next(k for k, x in d['site']['nodes'].items() if x['kind'] == 'sentry'); M.act(d, 'attack')
        d['fight']['foes'][0]['hp'] = 0
        self.assertIn(d['fight']['foes'][1]['n'] + ' first', next(o['label'] for o in M.options(d) if o['cmd'] == 'fight'))

    def test_the_dive_says_what_it_is_for(self):
        d = M.start(M.generate(2, 'deep', 'company'), R.new_crew(), seed=2)
        self.assertIn('archive', M.aim(d)); d['got'] = True; self.assertIn('Come out', M.aim(d))
        self.assertIn('gate', M.aim(M.start(M.generate(2, 'fractured', 'company'), R.new_crew(), seed=2)).lower())
        d = M.start(M.generate(2, 'deep', 'company'), R.new_crew(), seed=2)
        d['at'] = d['site']['goal']; d['dice'] = FixedDice(1)
        self.assertIn(M.words()['Lines']['find_file_fail'], M.act(d, 'find'))

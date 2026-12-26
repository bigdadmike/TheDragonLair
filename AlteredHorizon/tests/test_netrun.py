"""The run in Altered Horizon (NetRunner, 12-07), on AH-3: Split Horizon's hacking loop as THE TAKE of a fixer's big job
(Gandor RULING H1 s10), on our d20. Rules in words: altered/netrun.py's header."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from altered import career, dice, game, netrun, rng, run as run_mod, system  # noqa: E402


def person(seed=7, style='thick', edge='splicer', root='street'):
    c = career.new(seed)
    for v in ['go', style, 'game', 'Nix', root, 'keep', edge]:
        assert career.answer(c, v), v
    return c


def city(seed=7, danger=2, mood='booming', **kw):
    """A new game at dusk, standing in a district a fixer will offer a run in (H1 s10: from tier 2)."""
    st = game.new(person(seed, **kw))
    d = game.here(st)
    if danger:
        d['Danger'] = danger
    if mood:
        d['Mood'] = mood
    return st


def run_job(st):
    return next((j for j in game.board(st) if j.get('Run')), None)


def take(st, way_in=None, own=None):
    """Take the fixer's job and do the way in (a typed d20 if given). Returns the job."""
    game.command(st, 'board')
    j = run_job(st)
    game.command(st, 'take:%s' % j['Key'])
    way = st['Job']['In'][0][0]
    if own is not None:
        st['Own'].append(own)
    game.command(st, 'beat:%s:%s' % (way, way_in or 'loud'))
    return st['Job']


def _path(live, a, b):
    came, todo = {a: None}, [a]
    while todo:
        at = todo.pop(0)
        if at == b:
            break
        for nb in system.neighbors(live, at):
            if nb not in came:
                came[nb] = at
                todo.append(nb)
    out = [b]
    while came.get(out[-1]) is not None:
        out.append(came[out[-1]])
    return out[::-1]


def play_run(st, cap=200):
    """A plain runner: scan, break what blocks, walk to the objective, user access, copy, jack out."""
    game.command(st, 'run:start')
    n = 0
    while netrun.running(st) and n < cap:
        n += 1
        run = st['Run']
        live = run['System']
        here = system.node(live, run['Position'])
        cmds = [c for _, c in game.options(st)]
        if run['ObjectiveDone'] or run['Ticks'] > run['TraceMax'] - 8:
            game.command(st, 'run:out')
        elif 'run:copy' in cmds:
            game.command(st, 'run:copy')
        elif 'run:esc' in cmds and here['Objective']:
            game.command(st, 'run:esc')
        else:
            goal = next(x for x in live['Nodes'] if x['Objective'])['Id']
            path = _path(live, run['Position'], goal)
            nxt = path[1] if len(path) > 1 else None
            if nxt and 'run:move:%s' % nxt in cmds:
                game.command(st, 'run:move:%s' % nxt)
            else:
                game.command(st, 'run:prog')
                sub = [c for _, c in game.options(st)]
                use = next((c for c in sub if c.startswith('run:use:brk') and c.endswith(':%s' % nxt)), None) or \
                    next((c for c in sub if c.startswith('run:use:scn')), None) or 'run:back'
                game.command(st, use)
                if use == 'run:back':
                    game.command(st, 'run:out')
    return n


class TheCoreIsSplitHorizons(unittest.TestCase):
    def test_the_percent_and_the_d20_are_the_same_odds(self):
        for chance in range(5, 100, 5):
            self.assertEqual(dice.odds([], netrun.dc_for(chance)), chance)

    def test_beats_is_the_reference_roll_when_left_alone(self):
        rng.init(3)
        self.assertIn(run_mod.beats(50), (True, False))
        self.assertEqual(run_mod.match_chance({'Strength': 3, 'Protocol': 'brute'}, {'Strength': 2, 'Protocol': 'logic'}), 90)

    def test_the_catalogues_are_whole(self):
        self.assertEqual((len(netrun.ice_catalog()), len(netrun.programs())), (19, 20))


class TheOffer(unittest.TestCase):
    def test_one_a_week_from_tier_two_last_on_the_board(self):
        st = city(7, danger=1)
        self.assertIsNone(run_job(st))                                          # tier 1: no fixer offers a run
        st = city(7)
        b = game.board(st)
        self.assertTrue(b[-1].get('Run'))
        self.assertEqual(len([j for j in b if j.get('Run')]), 1)
        j = b[-1]
        self.assertEqual((j['Tier'], j['Run']['System']['Tier'], j['Pay']), (2, 1, 3 * game.pay_for(game.here(st), 2)))   # H4 6: 3 x
        self.assertEqual(system.check_template(j['Run']['System'], netrun.ice_catalog()), [])

    def test_the_boards_head_line_reads_right(self):
        st = city(7)
        game.here(st)['Power'] = 'the Dock Unions'
        self.assertEqual(game.options(st)[0][0], "THE BOARD: the Dock Unions' work tonight.")                # H4 7
        game.here(st)['Power'] = 'the Open Channel'
        self.assertEqual(game.options(st)[0][0], "THE BOARD: the Open Channel's work tonight.")

    def test_the_whole_night_from_dusk(self):
        st = city(7)
        game.command(st, 'street')                                              # a watch gone
        game.command(st, 'board')
        text, cmd = next((t, c) for t, c in game.options(st) if 'fixer' in t)
        self.assertEqual(cmd, 'no')
        self.assertIn('WHY NOT: it needs the whole night', text)
        key = run_job(st)['Key']
        game.command(st, 'take:%s' % key)
        self.assertIsNone(st['Job'])

    def test_the_same_seed_the_same_system_and_the_dice_untouched(self):
        a, b = city(7), city(7)
        self.assertEqual(run_job(a)['Run']['System'], run_job(b)['Run']['System'])
        rng.init(11)
        x = [rng.randint(1, 1000) for _ in range(3)]
        rng.init(11)
        game.board(a)
        netrun.offer(a)
        self.assertEqual([rng.randint(1, 1000) for _ in range(3)], x)

    def test_every_tier_makes_a_good_system(self):
        st = city(7)
        for d in st['City']['Districts']:
            d['Mood'] = 'booming'
            for danger in (2, 3, 4, 5):
                d['Danger'] = danger
                for week in range(8):
                    st['Night'] = 1 + 7 * week
                    t = netrun.offer(st, d)['System']
                    self.assertEqual(system.check_template(t, netrun.ice_catalog()), [], (d['Id'], danger, week))
                    self.assertEqual(t['Tier'], danger - 1)

    def test_long_odds_are_said_on_the_board(self):
        st = city(7, danger=5)
        game.command(st, 'board')
        self.assertTrue(any('long odds' in t for t, _ in game.options(st)))
        st = city(7, danger=2)
        game.command(st, 'board')
        self.assertFalse(any('long odds' in t for t, _ in game.options(st)))


class TheTake(unittest.TestCase):
    def test_the_take_of_a_fixers_job_is_the_run(self):
        st = city(7)
        take(st, own=20)
        self.assertEqual((st['Job']['Beat'], st['Screen']), (1, 'job'))
        o = game.options(st)
        self.assertEqual([c for _, c in o], ['run:start'])
        game.command(st, 'beat:run:loud')                                       # the ordinary take is not offered
        self.assertEqual(st['Job']['Beat'], 1)
        game.command(st, 'run:start')
        self.assertTrue(netrun.running(st))
        for _ in range(30):
            o = game.options(st)
            self.assertLessEqual(len(o), netrun.MAX_SHOWN)
            self.assertTrue(all(c.startswith('run:') or c == 'no' and ('is shut' in t or 'nothing to copy' in t or 'have copied' in t) for t, c in o))
            self.assertEqual(o[2][1], 'run:leave')
            move = next((c for _, c in o if c.startswith('run:move:')), None)
            if not move:
                break
            game.command(st, move)
            if not netrun.running(st):
                break

    def test_a_loud_way_in_and_the_system_is_awake(self):
        st = city(7)
        take(st, way_in='loud', own=1)                                          # a missed way in, paid LOUD
        game.command(st, 'run:start')
        self.assertEqual(st['Run']['Alarm'], netrun.LOUD_ALARM)
        st = city(7)
        take(st, own=20)
        game.command(st, 'run:start')
        self.assertEqual(st['Run']['Alarm'], 0)

    def test_a_hurt_is_minus_one_in_the_run_too(self):
        st = city(7)
        take(st, own=20)
        game.command(st, 'run:start')
        clean = sum(a for a, _ in netrun._parts(st))
        st['Hurt'] = 1
        self.assertEqual(sum(a for a, _ in netrun._parts(st)), clean - 1)

    def test_her_own_twenty_breaks_the_ice_and_a_one_does_not(self):
        for own, want in ((20, True), (1, False)):
            st = city(7)
            take(st, own=20)
            game.command(st, 'run:start')
            run = st['Run']
            target = next(n for n in run['System']['Nodes'] if n['Ice'] and n['Id'] in system.neighbors(run['System'], run['Position']))
            cmd = 'run:use:brk-1:%s' % target['Id']
            self.assertEqual(target['Ice']['Type'], 'Barrier')                    # 0.1.13 r2: it shuts her way, so her hand on it has read it
            ck = game.needs_roll(st, cmd)
            self.assertEqual((ck['What'], ck['Dc']), ('%s on %s, Tech' % (run['Loadout'][0]['Name'], target['Ice']['Name']), netrun.dc_for(run_mod.match_chance(run['Loadout'][0], target['Ice']), st)))
            st['Own'].append(own)
            out = game.command(st, cmd)
            self.assertTrue(any(dice.is_roll(l) for l in out), out)
            self.assertEqual(target['Ice']['Broken'], want)

    def test_the_dc_is_split_horizons_plus_four(self):
        st = city(7)
        take(st, own=20)
        game.command(st, 'run:start')
        for chance in (30, 50, 70, 90):
            self.assertEqual(netrun.dc_for(chance, st), netrun.dc_for(chance) + 4)        # H4 1
        # a trained splicer with Tech +3 is 15 points over Split Horizon's odds; capped at 95
        st['C']['Scores']['Tech'] = 16
        self.assertEqual(dice.odds(netrun._parts(st), netrun.dc_for(50, st)), 65)
        self.assertEqual(dice.odds(netrun._parts(st), netrun.dc_for(90, st)), 95)

    def test_a_flatline_is_a_restore(self):
        st = city(7)
        take(st, own=20)
        game.command(st, 'run:start')
        st['Creds'], st['Hurt'] = 540, 1
        run = st['Run']
        run['Health'] = 0
        run['Status'], run['Flatline'] = 'deckfail', True
        st['RunResult'], st['RunSummary'] = 'blown', run_mod.summary(run)
        st.pop('Run')
        game.run_take(st, 'run:none', st['Out'])
        self.assertIsNone(st['Job'])
        self.assertEqual((st['Creds'], st['Hurt'], st['Restores'], st['Blown']), (540 - 40 - 50, 0, 1, 1))     # H4 3: 40 and a tenth, hurts cleared
        self.assertIn('restores 1', game.status(st))
        self.assertEqual(st['Night'], 2)

    def test_master_and_heat_make_the_ice_harder(self):
        st = city(7)
        take(st, own=20)
        game.command(st, 'run:start')
        base = netrun.dc_for(70, st)
        st['Heat'][st['RunJob']['Power']] = 6
        self.assertEqual(netrun.dc_for(70, st), base + 2)
        st['C']['Style'] = 'master'
        self.assertEqual(netrun.dc_for(70, st), base + 3)

    def test_a_button_that_finishes_the_trace_says_so(self):
        st = city(7)
        take(st, own=20)
        game.command(st, 'run:start')
        self.assertFalse([t for t, _ in game.options(st) if 'THIS FINISHES IT' in t])
        st['Run']['Ticks'] = st['Run']['TraceMax'] - 1
        game.command(st, 'run:prog')
        texts = [t for t, c in game.options(st) if c.startswith('run:use:')]
        self.assertTrue(texts and all('THE TRACE HAS 1 LEFT: THIS FINISHES IT' in t for t in texts), texts)


class WhatItHandsBack(unittest.TestCase):
    def setUp(self):
        self.st = city(7)
        self.job = dict(take(self.st, own=20))
        game.command(self.st, 'run:start')
        self.creds, self.power = self.st['Creds'], self.job['Power']

    def test_passed_is_a_clean_beat_and_the_side_data_sells_with_the_job(self):
        st = self.st
        st['Run']['ObjectiveDone'], st['Run']['Loot'] = True, 70
        game.command(st, 'run:out')
        self.assertEqual((st['Job']['Beat'], st['Job']['Marks'], st['Job']['Loot']), (2, ['clean', 'clean'], 70))
        way = st['Job']['Out'][0][0]
        st['Own'].append(20)
        game.command(st, 'beat:%s:loud' % way)
        self.assertIsNone(st['Job'])
        self.assertEqual(st['Creds'], self.creds + self.job['Pay'] + 70)
        self.assertEqual((st['Night'], st['Watch']), (2, 0))                    # H1 s10: the whole night

    def test_short_is_a_miss_and_half_the_pay(self):
        st = self.st
        st['Run']['Loot'] = 60
        game.command(st, 'run:out')
        self.assertEqual((st['Job']['Misses'], st['Job']['Short'], st['Job']['Marks'][-1]), (1, True, 'short'))
        st['Own'].append(20)
        game.command(st, 'beat:%s:loud' % st['Job']['Out'][0][0])
        self.assertEqual(st['Creds'], self.creds + self.job['Pay'] // 2)

    def test_traced_is_blown_and_heat_as_a_loud_miss(self):
        st = self.st
        st['Run']['Ticks'] = st['Run']['TraceMax'] - 1
        game.command(st, 'run:prog')
        use = next(c for _, c in game.options(st) if c.startswith('run:use:'))
        game.command(st, use)
        self.assertIsNone(st['Job'])
        self.assertEqual(st['Creds'], self.creds)
        self.assertEqual(st['Heat'][self.power], game.loud(self.job))
        self.assertEqual((st['Blown'], st['Night']), (1, 2))

    def test_out_with_nothing_is_blown(self):
        st = self.st
        game.command(st, 'run:out')
        self.assertIsNone(st['Job'])
        self.assertEqual((st['Creds'], st['Blown']), (self.creds, 1))

    def test_one_a_week(self):
        st = self.st
        game.command(st, 'run:out')
        self.assertIsNone(run_job(st))
        st['Night'] = 8
        self.assertIsNotNone(run_job(st))

    def test_the_results_by_name(self):
        self.assertEqual(netrun.result({'Status': 'jackedout', 'ObjectiveDone': True, 'Loot': 0}), 'passed')
        self.assertEqual(netrun.result({'Status': 'jackedout', 'ObjectiveDone': False, 'Loot': 60}), 'short')
        self.assertEqual(netrun.result({'Status': 'jackedout', 'ObjectiveDone': False, 'Loot': 0}), 'blown')
        self.assertEqual(netrun.result({'Status': 'traced', 'ObjectiveDone': True, 'Loot': 60}), 'blown')


class ABotRuns(unittest.TestCase):
    def test_forty_fixers_jobs_to_the_end(self):
        paid = 0
        for seed in range(1, 41):
            st = city(seed)
            creds = st['Creds']
            take(st)
            if st['Job']:
                play_run(st)
                n = 0
                while st['Job'] and n < 5:
                    n += 1
                    game.command(st, 'beat:%s:loud' % st['Job']['Out'][0][0])
            self.assertIsNone(st['Job'], seed)
            self.assertFalse(netrun.running(st))
            self.assertEqual(st['Night'], 2, seed)
            paid += st['Creds'] > creds
        self.assertGreater(paid, 10)

    def test_docs_careful_bot_still_plays(self):
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
        import bot
        for seed in range(6):
            st = bot.play(seed, 14)
            self.assertFalse(netrun.running(st))


if __name__ == '__main__':
    unittest.main()

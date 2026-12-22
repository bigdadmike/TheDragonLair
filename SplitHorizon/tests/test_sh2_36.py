"""4.0.0-sh2.36: the Mage rests, no typed puzzle move stops the console, and nothing pays or grows without end
(GEM-552 and GEM-551; the numbers of GEM-551 points 3 and 4 wait for Gandor)."""
import copy
import json
import os
import random
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from splithorizon import city, console, crew, economy, jobs, journal, moves, puzzles, rivals, state as state_module, story, trade, underworld, world
from test_party import _play_out, _start, _take

STARTERS = ('brk-1', 'stl-1', 'scn-1')


def _answer_all(game):
    for _ in range(40):
        if console.prompt(game) != 'choice':
            return
        console.command(game, '1')


def _take_any(game):
    """The first job on the board that can be taken as you are."""
    for number in range(1, 9):
        _take(game, number)
        if game['Run'] is not None or game.get('Fight') or game.get('Getaway'):
            return


class MageTests(unittest.TestCase):
    def test_a_mage_player_rests_and_plays_ten_jobs(self):
        game, _ = _start('mage', 11)
        state, fell, went_down = game['State'], 0, 0
        for _ in range(10):
            _answer_all(game)
            state['Credits'] = max(int(state['Credits']), 3000)
            state['Heat'] = 0
            _take_any(game)
            _play_out(game)
            went_down += int(crew.condition(state, 'you').get('OutUntil', 0) or 0) > int(state['Day'])
            for _ in range(3):
                _answer_all(game)
                before = int(crew.condition(state, 'you')['Burnout'])
                console.command(game, 'rest')
                after = int(crew.condition(state, 'you')['Burnout'])
                self.assertLessEqual(after, before)
                fell += before - after
        self.assertGreater(fell, 0, 'she cast, and a rest took it down')
        self.assertLessEqual(int(crew.condition(state, 'you')['Burnout']), 3)

    def test_burn_has_an_answer_for_a_mage_player(self):
        game, _ = _start('mage', 5)
        _take(game)
        run = game['Run']
        said = console.command(game, 'burn %s' % run['Position'])
        self.assertTrue(said and said[0].startswith('!'), said)       # sh2.37: she may, on a crossing (tests/test_sh2_37.py)
        self.assertIs(game['Run'], run)

    def test_the_crews_mages_answer_as_before(self):
        game, _ = _start('decker', 5)
        run = {'Crew': [{'Id': 'wren', 'Name': 'Wren', 'Class': 'Mage', 'Burns': False, 'Burnout': 0, 'Down': False}],
               'System': {'Nodes': [], 'Links': []}, 'Position': 'n1'}
        self.assertTrue(crew.cast(game['State'], game['Content'], run, 'burn', 'n1')[0].startswith('Wren> No.'))


class PuzzleTypingTests(unittest.TestCase):
    WORDS = ['9', '1', '0', '-1', '99999999999999999999', '²', '٣', '１', 'B2', 'Z9', 'B10', 'H8', 'A0', 'f', 'a', 'p', 'fa', 'ap', 'fap', '', '+', '-',
             '+-', '++', 'x', '1.5', '1e3', 'b2b2', '%s', '%d', 'n1', 'II', '½']

    def _open(self, kind, seed=100):
        """A run with a puzzle of that kind open: the game's own command, on an ICE turned into the kind it takes."""
        ice_type = {v: k for k, v in puzzles.KIND_FOR.items()}.get(kind, 'Black')
        while True:
            seed += 1
            game, _ = _start('decker', seed)
            _take_any(game)
            run = game['Run']
            node = next((n for n in run['System']['Nodes'] if n['Ice'] is not None and not n['Ice']['Broken']), None) if run else None
            if node is None:
                continue
            for n in run['System']['Nodes']:
                n['Visited'] = n['Revealed'] = True
            node['Ice']['Type'], run['Position'], run['PuzzleMode'] = ice_type, node['Id'], 'mixed'
            console.command(game, 'run brk-1 %s' % node['Id'])
            if game['Run'] is not None and run['Puzzle'] is not None:
                self.assertEqual(run['Puzzle'].get('Kind', 'code'), kind)
                return game

    def test_random_typing_never_stops_the_console(self):
        r = random.Random(36)
        for kind in ('circuit', 'breach', 'wave', 'mines', 'code'):
            typed, opened = 0, 0
            while typed < 400 and opened < 8:
                game = self._open(kind, 100 + 20 * opened)
                opened += 1
                run = game['Run']
                run['TraceMax'] = 9999
                for _ in range(200):
                    if game['Run'] is None or run['Puzzle'] is None:
                        break
                    run['Puzzle']['GuessesLeft'], run['Integrity'] = 50, 50
                    verb = r.choice(['rot', 'pick', 'tune', 'probe', 'flag', 'hint', 'grid', '1111', r.choice(self.WORDS)])
                    line = ' '.join([verb] + [r.choice(self.WORDS) for _ in range(r.randint(0, 3))])
                    said = console.command(game, line)
                    self.assertIsInstance(said, list, line)
                    typed += 1
            self.assertGreaterEqual(typed, 100, kind)

    def test_a_cell_off_the_board_changes_nothing(self):
        game = self._open('mines')
        p = game['Run']['Puzzle']
        for line in ('flag 9 1', 'flag 1 99', 'flag z9', 'flag b10', 'probe 9 1'):
            before = copy.deepcopy(p)
            console.command(game, line)
            self.assertEqual(p, before, line)
        r, c = next((r, c) for r in range(p['Rows']) for c in range(p['Cols']) if [r, c] not in p['Open'] and [r, c] not in p['Flags'])
        console.command(game, 'flag %s%d' % ('ABCDEFGH'[r], c + 1))
        self.assertIn([r, c], p['Flags'], 'a cell on the board still takes a flag')

    def test_a_dial_is_one_letter_and_one_way(self):
        game = self._open('wave')
        p = game['Run']['Puzzle']
        for line in ('tune fa +', 'tune ap -', 'tune f +-', 'tune fap +'):
            before = copy.deepcopy(p)
            console.command(game, line)
            self.assertEqual(p, before, line)


class ClinicTests(unittest.TestCase):
    def _down(self, day):
        game, _ = _start('decker', 3)
        state = game['State']
        state['Day'], state['Credits'] = day, 5000
        return game, state, world.clinic(state, game['Content'])

    def test_a_billing_day_in_the_clinic_bills(self):
        for day in range(1, 15):
            game, state, lines = self._down(day)
            self.assertEqual(int(state['Day']), day + 2)
            crossed = any(d % 7 == 0 for d in (day + 1, day + 2))
            rents = [e for e in state['Journal'] if 'rent' in json.dumps(e).lower()]
            self.assertEqual(bool(rents), crossed, 'day %d: %s' % (day, rents))

    def test_a_flatline_on_a_job_the_day_before_the_rent(self):
        game, _ = _start('decker', 3)
        state = game['State']
        _take(game)
        state['Day'], state['Credits'] = 5, 5000             # the clinic takes days 6 and 7, the job's own day is 8
        run = game['Run']
        run['Status'], run['Flatline'] = 'flatline', True
        summary = {'Status': 'deckfail', 'Flatline': True, 'Success': False, 'Loot': 0, 'Alarm': 0, 'Ticks': 5}
        job, game['Run'] = game['Job'], None
        jobs.complete_job(game, summary, job)
        self.assertEqual(int(state['Day']), 8)
        self.assertTrue(any('rent' in json.dumps(e).lower() for e in state['Journal']))


class StarterTests(unittest.TestCase):
    def setUp(self):
        self.game, _ = _start('decker', 9)
        self.state = self.game['State']
        self.state['Deck']['Owned'] = list(STARTERS) + ['brk-2']
        self.state['Deck']['Loaded'] = []

    def _safe(self):
        for program in STARTERS:
            self.assertIn(program, self.state['Deck']['Owned'])

    def test_goons_raid_collector_and_rival(self):
        state, content = self.state, self.game['Content']
        economy.ensure(state)['Goods'] = []
        for day in range(1, 60):
            state['Day'] = day
            underworld._break_something(state, content)
        self._safe()
        self.assertNotIn('brk-2', state['Deck']['Owned'], 'what you bought can still go')
        state['Deck']['Owned'].append('brk-2')
        economy.repossess(state)
        self._safe()
        self.assertNotIn('brk-2', state['Deck']['Owned'])
        for day in range(60, 200):
            state['Day'], state['Heat'], state['Credits'] = day, 40, 100
            crew.raid(state, content)
        self._safe()
        foe = state['Rivals'][0]
        state['Deck']['Loaded'] = ['stl-1', 'brk-1']
        rivals.settle(state, content, {'Showdown': foe['Id']}, False)
        self._safe()
        self.assertEqual(state['Deck']['Loaded'], ['stl-1', 'brk-1'])

    def test_an_old_save_gets_a_lost_one_back(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'old.json')
            self.state['Deck'].update(Owned=['brk-1', 'brk-2'], Loaded=['brk-2'])
            state_module.save(self.state, path)
            with open(path, encoding='utf-8') as handle:
                old = json.load(handle)
            old.pop('PaidNow'), old.pop('PaidBefore')
            with open(path, 'w', encoding='utf-8') as handle:
                json.dump(old, handle)
            back = state_module.load(path)
        self.assertEqual(sorted(back['Deck']['Owned']), ['brk-1', 'brk-2', 'scn-1', 'stl-1'])
        self.assertEqual(back['Deck']['Loaded'], ['brk-2'])
        self.assertEqual((back['PaidNow'], back['PaidBefore']), ([], []))


class StrengthTests(unittest.TestCase):
    def test_a_program_is_as_strong_on_the_tenth_job_as_on_the_first(self):
        game, _ = _start('decker', 21)
        state, content = game['State'], game['Content']
        state['Skills']['icebreaking'] = 6
        catalog = {p['Id']: int(p['Strength']) for p in content['Programs']}
        seen = []
        for _ in range(10):
            _answer_all(game)
            state['Credits'], state['Heat'] = 5000, 0
            _take_any(game)
            seen.append(tuple((p['Id'], int(p['Strength'])) for p in game['Run']['Loadout']))
            console.command(game, 'jackout')
            _play_out(game)
        self.assertEqual(len(set(seen)), 1, seen)
        self.assertGreater(dict(seen[0])['brk-1'], catalog['brk-1'], 'the bonus is still there')
        self.assertEqual({p['Id']: int(p['Strength']) for p in content['Programs']}, catalog)


class QuestTests(unittest.TestCase):
    def _worth(self, state):
        return (int(state['Credits']), int(state['Xp']), int(state['Humanity']), dict(state['Standing']), sorted(state['Deck']['Owned']), -int(state['Heat']))

    def _round(self, game, prefix, answers, r):
        """Start it, answer what comes, leave it. The answers are what the first round chose."""
        console.command(game, 'start %s' % prefix)
        for _ in range(12):
            if console.prompt(game) != 'choice' or game['State']['Module'] != prefix:
                break
            console.command(game, str(r.randint(1, 2)))
        while console.prompt(game) == 'choice':
            console.command(game, '1')
        if game['State']['Module'] == prefix:
            console.command(game, 'leave')

    def test_no_quest_pays_twice(self):
        """Every module that opens on day 1 or later: the same scenes answered again after leaving give nothing."""
        tried = 0
        for module in console.start('michael', 1)[0]['Content']['Modules']:
            game, _ = _start('decker', 4)
            state, content = game['State'], game['Content']
            state['Level'], prefix = 12, module['Prefix']
            state['Humanity'], state['Heat'] = 60, 5
            for scene in [s for s in module['Scenes'] if s.get('Choices')]:
                for number, choice in enumerate(scene['Choices'], 1):
                    if not choice.get('Effects') or (prefix + '-done') in (choice['Effects'].get('flags') or []):
                        continue
                    state['Module'], state['PendingEvent'] = prefix, ''
                    state['Pending'] = scene['Id']
                    story.resolve_scene_choice(state, content, module['Scenes'], number)
                    state['Pending'] = ''
                    story.leave_module(state)
                    credits, xp, humanity, standing, owned, cool = self._worth(state)
                    for other in range(1, len(scene['Choices']) + 1):
                        if (prefix + '-done') in ((scene['Choices'][other - 1].get('Effects') or {}).get('flags') or []):
                            continue
                        state['Module'], state['Pending'] = prefix, scene['Id']
                        story.resolve_scene_choice(state, content, module['Scenes'], other)
                        state['Pending'] = ''
                        story.leave_module(state)
                    now = self._worth(state)
                    self.assertLessEqual(now[0], credits, scene['Id'])
                    self.assertLessEqual(now[1], xp, scene['Id'])
                    self.assertLessEqual(now[2], humanity, scene['Id'])
                    self.assertLessEqual(now[5], cool, scene['Id'])
                    self.assertEqual(now[4], owned, scene['Id'])
                    self.assertTrue(all(now[3][f] <= standing[f] for f in standing), scene['Id'])
                    tried += 1
                    break
        self.assertGreater(tried, 100)

    def test_the_first_time_pays_in_full(self):
        game, _ = _start('decker', 4)
        state, content = game['State'], game['Content']
        module = next(m for m in content['Modules'] if any((e.get('Reward') or {}).get('credits') for e in m['Encounters']))
        encounter = next(e for e in module['Encounters'] if (e.get('Reward') or {}).get('credits'))
        job = {'Encounter': encounter['Id'], 'Module': module['Prefix'], 'Brief': 'x', 'Shift': 0}
        pays = int(encounter['Reward']['credits'])
        state['Module'] = module['Prefix']
        for expected in (pays, pays):                        # twice in one try: a job the story opens again pays again, as it always did
            before = int(state['Credits'])
            story.complete_encounter(state, content, job, True)
            self.assertEqual(int(state['Credits']) - before, expected)
        state['Module'] = module['Prefix']
        story.leave_module(state)
        state['Module'] = module['Prefix']
        before = int(state['Credits'])
        lines = story.complete_encounter(state, content, job, True)
        self.assertEqual(int(state['Credits']), before)
        self.assertIn('(This paid you the first time. It does not pay twice.)', lines)
        self.assertIn(encounter['Id'] + '-done', state['Flags'], 'the story still goes on')

    def test_leaving_an_old_saves_quest(self):
        game, _ = _start('decker', 4)
        state = game['State']
        state.update(Module='dka', Scenes=['dka-c1-s01'], Flags=['dka-e01-done', 'dka-met'], PaidNow=[], PaidBefore=[])
        story.leave_module(state)
        self.assertEqual(state['PaidBefore'], ['dka-c1-s01', 'dka-e01'])


class NumbersTests(unittest.TestCase):
    def test_the_weekly_book_closes_after_the_first_day(self):
        game, _ = _start('decker', 4)
        state, content = game['State'], game['Content']
        weekly = next(k for k, s in city.stats(content).items() if s['Period'] == 'week')
        daily = next(k for k, s in city.stats(content).items() if s['Period'] == 'day')
        for day in range(1, 22):
            state['Day'], state['Credits'] = day, 1000
            city.ensure(state)['Numbers'] = []
            said = city.play_numbers(state, content, ['10', weekly, 'over'])
            first = day in (1, 8, 15)
            self.assertEqual(len(city.ensure(state)['Numbers']), int(first), 'day %d' % day)
            self.assertEqual(int(state['Credits']), 990 if first else 1000)
            if not first:
                self.assertIn('opens again on day %d' % ((day - 1) // 7 * 7 + 8), said[0])
                self.assertIn('CLOSED', ' '.join(city.numbers_text(state, content)))
            offered = moves.commands(moves.moves(game, 'den'))
            self.assertEqual(any(c.startswith('numbers') and weekly in c for c in offered), first and weekly in ('breakins', 'snuffouts'))
            city.play_numbers(state, content, ['10', daily, 'over'])
            self.assertEqual(len(city.ensure(state)['Numbers']), 1 + int(first))

    def test_a_season_of_tickets_does_not_pay(self):
        """The proof in the review came back 1.82 for each credit. Betting the better side on day 1 now comes back under 1.05."""
        staked = back = 0
        for seed in range(40):
            game, _ = _start('decker', 300 + seed)
            state, content = game['State'], game['Content']
            for week in range(12):
                for day in range(week * 7 + 1, week * 7 + 8):
                    state['Day'] = day
                    for stat_id, s in city.stats(content).items():
                        if s['Period'] != 'week' or not city.book_open(state, content, stat_id):
                            continue
                        side = 'over' if city.so_far(state, content, stat_id) * 2 > city.line(state, content, stat_id) else 'under'
                        ticket = {'Stake': 100, 'Stat': stat_id, 'Pick': side, 'Line': city.line(state, content, stat_id)}
                        staked += 100
                        back += city._settle_numbers(state, content, ticket, city.count(state, content, stat_id, week + 1))
        self.assertGreater(staked, 0)
        self.assertLess(back, staked * 1.05)


class LevelTests(unittest.TestCase):
    def test_the_level_cannot_change_on_a_job(self):
        game, _ = _start('decker', 6)
        state = game['State']
        console.command(game, 'difficulty easy')
        _take(game)
        said = console.command(game, 'difficulty master')
        self.assertTrue(said[0].startswith('!'), said)
        self.assertEqual((state['Difficulty'], state.get('Hardest')), ('easy', 'normal'))
        self.assertIn('Difficulty: Easy', console.command(game, 'difficulty')[0], 'it can still be read')
        for part in ('Fight', 'Desk', 'Ritual', 'Getaway'):
            self.assertTrue(console.on_a_job({part: {'x': 1}}))
        console.command(game, 'jackout')
        _play_out(game)
        _answer_all(game)
        console.command(game, 'difficulty master')
        self.assertEqual(state['Difficulty'], 'master')

    def test_the_pay_is_the_level_it_was_taken_at(self):
        paid = {}
        for level, later in (('easy', 'easy'), ('easy', 'master'), ('master', 'master')):
            game, _ = _start('decker', 6)
            state = game['State']
            console.command(game, 'difficulty ' + level)
            _take(game)
            state['Difficulty'] = later                      # however it got there
            job, game['Run'] = game['Job'], None
            before = sum(int(e.get('Amount', 0)) for e in state['Journal'] if e.get('Kind') == 'job')
            credits = int(state['Credits'])
            jobs.complete_job(game, {'Status': 'jackedout', 'Success': True, 'Loot': 0, 'Alarm': 0, 'Ticks': 9}, job)
            paid[(level, later)] = int(state['Credits']) - credits
            self.assertNotIn('JobLevel', game)
        self.assertEqual(paid[('easy', 'easy')], paid[('easy', 'master')])
        self.assertGreater(paid[('master', 'master')], paid[('easy', 'easy')])


class NobodyLeftTests(unittest.TestCase):
    def test_a_gun_who_walks_at_the_door_ends_the_job_not_the_game(self):
        """Found by the bots: no money for the wage, the Gun quits as the job starts, and the floor had nobody on it."""
        game, _ = _start('decker', 12)
        state = game['State']
        crew.hire(state, game['Content'], 'brask')
        crew.seat(state, game['Content'], 'brask')
        state['Credits'], state['Crew']['Members'].setdefault('brask', crew.condition(state, 'brask'))['Loyalty'] = 0, 0
        day = int(state['Day'])
        job = {'Id': 'crew-x', 'Name': 'Aurelian Shed', 'Tier': 1, 'Faction': 'aurelian', 'Payout': 275, 'Brief': 'Clear it.', 'Entry': 'n1', 'Generated': True,
               'Nodes': [{'Id': 'n1', 'Kind': 'Gateway', 'IceId': '', 'Loot': 0, 'Objective': True}], 'Links': [], 'Parts': ['fight'], 'CrewJob': 'warehouse'}
        said = console._advance_parts(game, self._run(game, job))
        self.assertIn('There is nobody left to go in first. You call it off.', said)
        self.assertIn('Out without the objective. No payout.', said)
        self.assertEqual((game['Run'], game['Fight'], int(state['Day']) > day), (None, None, True))

    def _run(self, game, job):
        from splithorizon import run as run_module, system
        run = run_module.new_run(system.new_instance(job, game['Content']['Ice']), [])
        run['PartsLeft'], run['Crew'] = ['fight'], []
        game['Job'], game['Run'] = job, run
        game['State']['Crew']['Seated'] = []
        return run


class StopTests(unittest.TestCase):
    def _stopped(self, credits_after=None):
        game, _ = _start('face', 8)
        state, content = game['State'], game['Content']
        grey = next(s for s in trade.sites(content) if s['Black'])
        good = next(g for g in trade.goods(content).values() if g.get('Illegal'))
        t = trade.ensure(state)
        t.update(Site=grey['Id'], Stop=None, Cargo={good['Id']: {'Qty': 5, 'Paid': 100}})
        state['Heat'] = 60                                   # the sniffer is all but sure
        before = int(state['Credits'])
        said = ' '.join(trade.sell(state, content, good['Id'], '5'))
        self.assertTrue(t['Stop'], 'stopped')
        self.assertIn('hand back the %d' % t['Stop']['Sold'], said, 'it says so the moment you are stopped')
        self.assertEqual(int(state['Credits']) - before, t['Stop']['Sold'])
        return game, state, content, t, before

    def test_dumping_a_sale_gives_the_money_back(self):
        game, state, content, t, before = self._stopped()
        self.assertIn('hand back the', ' '.join(trade.stop_text(state, content)))
        self.assertIn('Hand the money back', ' '.join(m['Label'] for m in moves.moves(game, 'trade')['Moves']))
        trade.answer(state, content, 'dump')
        self.assertEqual((int(state['Credits']), t['Stop'], int(state['Debt'])), (before, None, 0))

    def test_what_is_spent_goes_on_the_debt(self):
        game, state, content, t, before = self._stopped()
        sold = t['Stop']['Sold']
        state['Credits'] = 10
        trade.answer(state, content, 'dump')
        self.assertEqual((int(state['Credits']), int(state['Debt'])), (0, sold - 10))

    def test_a_failed_answer_takes_the_money(self):
        for how in ('bribe', 'hack', 'talk'):
            for seq in range(200):
                game, state, content, t, before = self._stopped()
                t['Stop']['Seq'] = seq
                state['Credits'] += 20000
                bribe = trade.stop_options(state, content)[how][1]
                said = trade.answer(state, content, how)
                if 'It does not work' in said[-1]:
                    self.assertEqual(int(state['Credits']), before + 20000 - bribe)
                    break
            else:
                self.fail('%s never failed' % how)

    def test_a_stopped_purchase_is_as_it_was(self):
        game, state, content, t, before = self._stopped()
        good = t['Stop']['Good']
        t['Cargo'] = {good: {'Qty': 5, 'Paid': 100}}
        t['Stop'].pop('Sold')
        now = int(state['Credits'])
        trade.answer(state, content, 'dump')
        self.assertEqual((int(state['Credits']), t['Cargo']), (now, {}))


if __name__ == '__main__':
    unittest.main()

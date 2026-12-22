"""H2 s1, THE HORIZON (Gandor RULINGS-H2 s1; build notes AH-01 step a and rulings 1-2; card AH-02, 2026-12-08)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from altered import fight, game, netrun  # noqa: E402
from test_netrun import person  # noqa: E402


def fresh(seed=7):
    return game.new(person(seed))


def lose_fight(st, cell):
    st['Creds'] = 400
    out = fight.start(st, game.here(st)['Power'], 1, 'Test.', taken_by_power=cell)
    for _ in range(3):
        st['Own'].append(1)
        game.command(st, game.options(st)[0][1])
    return out


class Horizon(unittest.TestCase):
    def test_rolled_once_six_plus_d6_shown_within_one_and_the_same_for_a_seed(self):
        seen = set()
        for seed in range(60):
            st = fresh(seed)
            self.assertTrue(7 <= st['Horizon'] <= 12)
            self.assertLessEqual(abs(st['HorizonShown'] - st['Horizon']), 1)
            self.assertEqual((st['Horizon'], st['HorizonShown']), (fresh(seed)['Horizon'], fresh(seed)['HorizonShown']))
            seen.add(st['Horizon'])
        self.assertEqual(seen, set(range(7, 13)))

    def test_the_horizon_does_not_move_the_games_dice(self):
        a, b = fresh(11), fresh(11)
        del b['Horizon']
        self.assertEqual([j['Text'] for j in game.board(a)], [j['Text'] for j in game.board(b)])

    def test_a_clinic_reading_shows_it_exactly_for_100_and_a_watch(self):
        st = fresh()
        st['Creds'], st['Restores'] = 300, 1
        self.assertIn('restores 1 of about %d' % st['HorizonShown'], game.status(st))
        game.command(st, 'room')
        self.assertIn('reading', [c for _, c in game.options(st)])
        watch = st['Watch']
        game.command(st, 'reading')
        self.assertEqual((st['Creds'], st['Watch'], st['HorizonKnown']), (200, watch + 1, True))
        self.assertIn('restores 1 of %d' % st['Horizon'], game.status(st))
        game.command(st, 'room')
        self.assertNotIn('reading', [c for _, c in game.options(st)])

    def test_past_the_horizon_altered_and_the_lattice_plus_one(self):
        st = fresh()
        st['Restores'] = st['Horizon']
        out = []
        game.restore(st, 0, out, 'Test.')
        self.assertTrue(st['Altered'])
        self.assertTrue(any(l.startswith('ALTERED') for l in out))
        self.assertIn((1, 'altered'), netrun._parts(st))
        game.restore(st, 0, out, 'Test.')                   # nothing takes it back, and it says it once
        self.assertEqual(sum(1 for l in out if l.startswith('ALTERED')), 1)


class FightRestores(unittest.TestCase):
    def test_lost_to_a_power_is_the_cell_not_a_restore(self):
        st = fresh()
        lose_fight(st, cell=True)
        self.assertFalse(fight.on(st))
        self.assertEqual(st.get('Restores', 0), 0)

    def test_lost_with_nobody_to_take_you_is_a_restore(self):
        st = fresh()
        night = st['Night']
        lose_fight(st, cell=False)
        self.assertFalse(fight.on(st))
        self.assertEqual((st['Restores'], st['Hurt'], st['Night']), (1, 0, night + 1))
        self.assertEqual(st['Creds'], 400 - 40 - (360 * netrun.CLINIC_TENTH // 100))
        self.assertTrue(any('They restore you' in l for l in st['Out']))


if __name__ == '__main__':
    unittest.main()


class Carriers(unittest.TestCase):
    """H2 s3 (card AH-07): the five Carriers dealt behind the eight powers by the seed."""
    def test_the_deal_keeps_the_table(self):
        from altered import city
        from collections import Counter
        for seed in range(300):
            deal = city.deal_carriers(seed)
            self.assertEqual(sorted(deal), sorted(city.CARRIERS))
            for c, ps in deal.items():
                self.assertTrue(1 <= len(ps) <= 2 and len(set(ps)) == len(ps), (seed, c, ps))
                self.assertTrue(set(ps) <= set(city.POWERS))
            self.assertLess(len(Counter(p for ps in deal.values() for p in ps)), len(city.POWERS), 'at least one power with nobody behind it')

    def test_same_seed_same_deal_and_the_city_carries_it(self):
        from altered import city
        self.assertEqual(city.deal_carriers(42), city.deal_carriers(42))
        st = fresh(42)
        self.assertEqual(st['City']['Carriers'], city.deal_carriers(42))
        held = [p for ps in st['City']['Carriers'].values() for p in ps]
        for p in held:
            self.assertTrue(city.behind(st['City'], p))

    def test_the_gate_is_a_place(self):                  # AH-07 step d (NetRunner 12-09): it crosses now (test_ah07_gate); was 'not yet'
        from altered import city
        d = {'Name': 'Glass Grid', 'Power': 'the Transit Authority', 'Mood': 'booming'}
        self.assertIn('ticket window for the Line', city.arrive(d))
        d['Power'] = 'the Dock Unions'
        self.assertNotIn('Gate', city.arrive(d))


class EchoCache(unittest.TestCase):
    """H2 s4 (card AH-07, first slice): rumours on the street, records and confirm/break on a run, witnesses on clean jobs."""
    def test_the_data_is_shakespeares_72(self):
        from altered import echoes
        es = echoes.data()
        self.assertEqual(len(es), 72)
        self.assertEqual(sum(1 for e in es if e['Grade'] == 'RU'), 18)
        for e in es:
            if e['BrokenBy']:
                self.assertEqual(echoes.by_id(e['BrokenBy'])['Grade'], 'RE')

    def test_the_street_gives_a_grey_rumour_about_the_districts_power(self):
        from altered import echoes
        st = fresh(5)
        game.command(st, 'street')
        grey = [k for k, v in st['Echoes'].items() if v == 'grey']
        self.assertEqual(len(grey), 1)
        self.assertIn(echoes.by_id(grey[0])['Power'], (game.here(st)['Power'], 'world'))
        self.assertTrue(any(l.startswith('ECHO, a rumour') for l in st['Out']))

    def test_a_run_confirms_the_true_and_breaks_the_wrong(self):
        from altered import echoes
        st = fresh(5)
        st['Echoes'] = {'A1': 'grey', 'A5': 'grey', 'D1': 'grey'}            # A1 is wrong (A2 breaks it), A5 is true; D1 is another power's
        out = []
        echoes.run_record(st, 'the Arcology Board', out)
        self.assertEqual((st['Echoes']['A1'], st['Echoes']['A5'], st['Echoes']['D1']), ('broken', 'held', 'grey'))
        self.assertTrue(any(l.startswith('ECHO, a record') for l in out))

    def test_f1_is_true_or_false_by_the_deal(self):
        from altered import city, echoes
        f1 = echoes.by_id('F1')
        for seed in range(40):
            st = fresh(seed)
            self.assertEqual(echoes.wrong(st, f1), bool(city.behind(st['City'], 'the Free Clinics')))

    def test_the_cache_reads_and_costs_no_time(self):
        st = fresh(5)
        game.command(st, 'street')
        game.command(st, 'room')
        self.assertIn('cache', [c for _, c in game.options(st)])
        watch = st['Watch']
        game.command(st, 'cache')
        self.assertEqual(st['Watch'], watch)
        self.assertTrue(st['Out'][0].startswith('THE CACHE: 0 held, 1 grey'))


class EchoWorld(unittest.TestCase):
    def test_a_world_rumour_is_settled_by_any_run(self):
        from altered import echoes
        st = fresh(5)
        st['Echoes'] = {'W1': 'grey', 'W5': 'grey'}
        echoes.run_record(st, 'the Dock Unions', [])
        self.assertEqual((st['Echoes']['W1'], st['Echoes']['W5']), ('broken', 'held'))


class RunCardOdds(unittest.TestCase):
    """AH-10 (Gandor): the fixer's run card on the board says the odds before the night is spent."""
    def test_the_card_says_about_n_percent(self):
        from test_netrun import city, run_job
        st = city(7, danger=3)
        j = run_job(st)
        game.command(st, 'board')
        text = next(t for t, c in game.options(st) if c == 'take:%s' % j['Key'])
        self.assertRegex(text, r'Something in there has to be broken: about \d+% a try with RustKey\.')      # 0.1.11 (Gandor, GEM-695 s4)
        breaker, n = netrun.board_odds(st, j['Run'])
        self.assertEqual((breaker['Name'], n), ('RustKey', int(text.split('about ')[1].split('%')[0])))


class Leverage(unittest.TestCase):
    """AH-07 third pass: one rumour a night; PLAY IT spends a held echo for a talk or bluff beat."""
    def test_one_rumour_a_night(self):
        st = fresh(5)
        game.command(st, 'street')
        game.command(st, 'street')
        self.assertEqual(len(st['Echoes']), 1)

    def test_play_what_you_know(self):
        from altered import echoes
        st = fresh(5)
        game.command(st, 'board')
        j = game.board(st)[0]
        game.command(st, 'take:%s' % j['Key'])
        eid = next(e['Id'] for e in echoes.data() if e['Power'] == j['Power'] and e['Grade'] == 'RE')
        st['Echoes'] = {eid: 'held'}
        lev = [c for t, c in game.options(st) if c.startswith('lever:')]
        if not lev:                                            # this beat has no talk/bluff way: none offered, and that is right
            self.assertTrue(all(w not in ('talk', 'bluff') for w, _ in game.ways(st['Job'], st['Job']['Beat'])))
            return
        beat = st['Job']['Beat']
        game.command(st, lev[0])
        self.assertEqual(st['Echoes'][eid], 'spent')
        self.assertTrue(st['Job'] is None or st['Job']['Beat'] == beat + 1)
        self.assertFalse([c for t, c in game.options(st) if c.startswith('lever:')])

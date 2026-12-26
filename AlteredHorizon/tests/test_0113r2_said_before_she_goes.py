"""0.1.13 r2 (GEM-707): Gandor's three from a life by hand, and Shakespeare's mends."""
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_0111_leave_home import N, game, netrun, shop, system  # noqa: E402
from test_0113_a_key_in_a_run import running  # noqa: E402


class TheRoad(unittest.TestCase):
    def test_a_road_to_a_place_not_seen_says_how_rough_it_is_and_never_a_number(self):
        seen = set()
        for seed in range(80):
            st = N.city(seed)
            d = game.here(st)
            for n in d['Links']:
                if n not in st['Seen']:
                    x = st['City']['Districts'][n]
                    for k in (1, 2, 3, 4, 5):
                        x['Danger'] = k
                        st['Screen'] = 'move'
                        text = next(t for t, c in game.options(st) if c == 'go:%d' % n)
                        want = {1: 'Quiet, they say.', 2: 'Quiet, they say.', 3: 'Rough, they say.'}.get(k, 'People come back from there poorer, they say.')
                        self.assertIn('not seen yet. ' + want, text)
                        self.assertNotIn('danger', text)
                        self.assertNotIn('..', text)
                        seen.add(k)
                    st['Seen'].append(n)
                    self.assertIn('danger 5', next(t for t, c in game.options(st) if c == 'go:%d' % n))
        self.assertEqual(len(seen), 5)


class HerHandOnIt(unittest.TestCase):
    def test_a_barrier_that_shuts_her_way_is_read_and_stays_read(self):
        n = kept = 0
        for seed in range(120):
            st = running(2 + seed % 4, seed, (('brk-1', 'scn-1'), ('brk-3',))[seed % 2])
            run, r = st['Run'], random.Random(seed)
            for _ in range(25):
                if not netrun.running(st):
                    break
                for nid in system.neighbors(run['System'], run['Position']):
                    node = system.node(run['System'], nid)
                    if netrun.run_mod.ice_active(node['Ice']) and node['Ice']['Type'] == 'Barrier':
                        self.assertIn(nid, run['Scanned'])
                        self.assertNotIn(nid, netrun._dark(run))
                        self.assertTrue(all(nid in netrun.aimed(run, p)[0] for p in run['Loadout'] if p['Category'] == 'Breaker'))
                        n += 1
                kept += any(netrun.run_mod.ice_active(x['Ice']) and x['Ice']['Type'] == 'Barrier' and x['Id'] not in system.neighbors(run['System'], run['Position'])
                            and netrun.is_read(run, x) for x in run['System']['Nodes'])
                ways = [c for _, c in netrun.options(st) if c.startswith('run:move:')]
                if not ways:
                    break
                netrun.command(st, r.choice(ways))
        self.assertGreater(min(n, kept), 40)

    def test_it_is_said_once_with_the_name(self):
        said = 0
        for seed in range(60):
            st = running(3, seed)
            run = st['Run']
            for _ in range(8):
                ways = [c for _, c in netrun.options(st) if c.startswith('run:move:')] if netrun.running(st) else []
                if not ways:
                    break
                was = list(run['Scanned'])
                out = [t for t in netrun.command(st, ways[-1]) if 'you have your hand on it' in t]
                self.assertEqual(len(out), len([i for i in run['Scanned'] if i not in was]))
                said += len(out)
        self.assertGreater(said, 5)

    def test_an_older_life_in_the_middle_of_a_run_has_it_at_once(self):
        for seed in range(60):
            st = running(3, seed)
            walls = [i for i in st['Run']['Scanned']]
            st['Run']['Scanned'] = []                                        # as 0.1.13 saved it
            for nid in walls:
                self.assertIn(nid, [u[1] for u in netrun.uses(st)])


class SaidBeforeSheGoes(unittest.TestCase):
    def test_a_loud_way_in_is_on_the_button_that_jacks_in(self):
        for marks, want in ((['loud'], True), (['hurt'], False), (['clean'], False), ([], False)):
            st = game.new(N.person(3))
            job = dict(N.run_job(N.city(7)), Marks=marks)
            self.assertEqual('Everything in there takes longer tonight.' in netrun.jack_in_words(st, job), want)

    def test_a_fixers_run_names_the_power_in_a_sentence_of_its_own(self):
        st = N.city(7)
        st['Watch'] = 0
        job = next(j for j in game.board(st) if j.get('Run'))
        game.command(st, 'take:' + job['Key'])
        self.assertTrue(any(('. It is against %s. Three beats: the way in, the take, the way out.' % job['Power']) in t for t in st['Out']), st['Out'])
        self.assertFalse(any('.. ' in t or ', against' in t for t in st['Out']))

    def test_two_places_with_one_mood_and_the_second_says_too(self):
        n = 0
        for seed in range(200):
            st, out = game.new(N.person(seed)), []
            st['Night'] = 8
            was = [d['Mood'] for d in st['City']['Districts']]
            game.change_moods(st, out)
            out = [out[0].replace('has gone too quiet', 'has gone quiet, and nobody likes it')]      # 0.1.18: said shorter in a list with commas
            now = [d['Mood'] for d, m in zip(st['City']['Districts'], was) if d['Mood'] != m]
            for m in set(now):
                again = shop.words('bill_morning', 'mood_again')[m]
                self.assertEqual(out[0].count(again), now.count(m) - 1)
                self.assertEqual(out[0].replace(again, '').count(shop.words('bill_morning', 'mood')[m]), 1)
                n += now.count(m) > 1
        self.assertGreater(n, 20)


if __name__ == '__main__':
    unittest.main()

"""0.9.3: the deep nets are not one corridor any more. Four shapes, the same three checks from the crowd to the file in each, and a map
that shows two roads where there are two."""
import copy
import os
import sys
import unittest

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')]
from phoenix import metasphere as M, rules as R  # noqa: E402


def obstacles(site, start, found=False):
    """Every road from start to the goal that passes no room twice: how many rooms on it ask for a check (a firewall, a watch, the file)."""
    N, out = site['nodes'], []
    stack = [(start, [start])]
    while stack:
        at, way = stack.pop()
        if at == site['goal']:
            out.append(sum(N[n]['kind'] in ('firewall', 'sentry', 'archive', 'gate') for n in way))
            continue
        for e in N[at]['exits'] + (N[at]['hidden'] if found else []):
            if e not in way:
                stack.append((e, way + [e]))
    return out


class Shapes(unittest.TestCase):
    def site(self, shape, seed='s', depth='deep', owner='company'):
        return M.generate(seed, depth, owner, shape=shape)

    def test_three_checks_to_the_file_whichever_road(self):
        for shape in M.SHAPES:
            for seed in range(12):
                s = self.site(shape, seed)
                self.assertEqual(set(obstacles(s, s['start'])), {3}, shape)
                self.assertEqual(len(obstacles(s, s['start'])), 2 if shape == 'two' else 1)

    def test_the_unlisted_stream_takes_the_place_of_the_first(self):
        for shape in M.SHAPES:
            for seed in range(12):
                s = self.site(shape, seed)
                h, = s['nodes'][s['start']]['hidden']
                self.assertEqual(min(obstacles(s, h)), 2, shape)                    # and the stream itself is a check: three again

    def test_the_old_shape_is_the_old_site(self):
        s = M.generate(5, 'deep', 'company')
        self.assertEqual(s['shape'], 'door')
        self.assertEqual([s['nodes'][n]['kind'] for n in s['order']], ['plaza', 'plaza', 'firewall', 'sentry', 'archive', 'archive', 'conduit'])

    def test_all_four_are_met_and_a_job_keeps_its_own(self):
        got = [M.shape_of('job-%d' % i) for i in range(400)]
        for shape in M.SHAPES:
            self.assertGreater(got.count(shape), 70)
        self.assertEqual(got, [M.shape_of('job-%d' % i) for i in range(400)])

    def test_the_gate_is_under_every_one_of_them(self):
        for shape in M.SHAPES:
            for owner in ('company', 'power'):
                for seed in range(8):
                    d = M.bot(M.start(self.site(shape, seed, 'fractured', owner), R.new_crew(level=7), seed=seed))
                    self.assertNotEqual(d['over'], 'stuck', (shape, owner, seed))

    def test_no_two_rooms_have_one_name(self):
        for shape in M.SHAPES:
            for seed in range(40):
                names = [n['name'] for n in self.site(shape, seed, 'fractured')['nodes'].values()]
                self.assertEqual(len(names), len(set(names)), names)

    def test_the_file_is_not_known_by_its_place_in_the_list(self):
        first = set()
        for seed in range(20):
            s = self.site('rooms', seed)
            se = next(n for n in s['nodes'].values() if n['kind'] == 'sentry')
            first.add([e for e in se['exits'] if s['nodes'][e]['kind'] == 'archive'][0] == s['goal'])
        self.assertEqual(first, {True, False})

    def test_the_public_map_says_which_room(self):
        s = self.site('rooms')
        d = M.start(s, R.new_crew(), seed=1)
        d['at'] = next(k for k, n in s['nodes'].items() if n['kind'] == 'sentry')
        s['nodes'][d['at']]['passed'] = True
        self.assertFalse([o for o in M.options(d) if 'the map has it marked' in o['label']])
        d['mapped'] = True
        self.assertEqual([o['cmd'] for o in M.options(d) if 'the map has it marked' in o['label']], ['go ' + s['goal']])

    def test_the_second_watch_is_not_the_first_one_again(self):
        s = self.site('two')
        d = M.start(s, R.new_crew(level=9), seed=4)
        a, b = [k for k, n in s['nodes'].items() if n['kind'] == 'sentry']
        met = []
        for k in (a, b):
            d['at'] = k
            M.act(d, 'attack')
            met.append([f['n'] for f in d['fight']['foes']])
            while d['fight'] and not d['over']:
                M.act(d, 'fight')
        self.assertFalse(d['over'])
        self.assertFalse(set(met[0]) & set(met[1]), met)

    def test_a_missions_words_are_on_every_watch(self):
        ask = {'names': ['one', 'two', 'three'], 'looks': ['a', 'b', 'c'], 'talk': 'Who goes there?', 'aim': 'the thing', 'asks': []}
        s = M.dress(self.site('two'), ask)
        self.assertEqual([n['look'] for n in s['nodes'].values() if n['kind'] == 'sentry'], [['Who goes there?']] * 2)
        self.assertEqual(s['nodes'][s['goal']]['name'], 'three')


class TheMap(unittest.TestCase):
    def setUp(self):
        try:
            from view import divemap
        except ImportError:
            self.skipTest('pygame is not here')
        self.v = divemap

    def test_every_room_has_room(self):
        for w, h in ((774, 250), (700, 400), (1100, 520)):
            for shape in M.SHAPES:
                for depth in ('deep', 'fractured'):
                    for seed in range(12):
                        s = M.generate(seed, depth, 'company', shape=shape)
                        for at in s['nodes']:
                            show = self.v.in_view({'site': s, 'at': at}, h)
                            self.assertIn(s['nodes'][at]['layer'], show)              # where you are is always in the picture
                            self.assertTrue(all(s['nodes'][e]['layer'] in show for e in s['nodes'][at]['exits']) or h > 300 or at == s['start'], (shape, at))
                            self.rooms(s, self.v.layout(s, (0, 26, w, h - 30), show), show, w, h, (shape, depth, seed))

    def rooms(self, s, pos, show, w, h, why):
        self.assertEqual(set(pos), set(s['nodes']))
        P = [(n, p) for n, p in pos.items() if s['nodes'][n]['layer'] in show]
        for i, (a, (x, y)) in enumerate(P):
            self.assertTrue(20 <= x <= w - 20 and 26 <= y <= h - 20, (why, a, x, y))
            for b, (x2, y2) in P[i + 1:]:
                self.assertGreater((x - x2) ** 2 + (y - y2) ** 2, 33 ** 2, (why, a, b))

    def test_no_stream_runs_through_a_room_it_does_not_go_to(self):
        for shape in M.SHAPES:
            for seed in range(12):
                s = M.generate(seed, 'deep', 'company', shape=shape)
                pos = self.v.layout(s, (0, 26, 774, 220))
                for a, n in s['nodes'].items():
                    for b in n['exits']:
                        (x1, y1), (x2, y2) = pos[a], pos[b]
                        L = float((x2 - x1) ** 2 + (y2 - y1) ** 2)
                        for c, (x, y) in pos.items():
                            if c in (a, b):
                                continue
                            f = max(0, min(1, ((x - x1) * (x2 - x1) + (y - y1) * (y2 - y1)) / L))
                            self.assertGreater((x - x1 - f * (x2 - x1)) ** 2 + (y - y1 - f * (y2 - y1)) ** 2, 12 ** 2, (shape, seed, a, b, c))

    def test_drawing_it_changes_nothing(self):
        import pygame
        pygame.init()
        for shape in M.SHAPES:
            d = M.start(M.generate(3, 'fractured', 'power', shape=shape), R.new_crew(), seed=1)
            d['mapped'] = True
            was = copy.deepcopy({k: v for k, v in d.items() if k != 'dice'})
            self.v.draw(pygame.Surface((700, 400)), (0, 0, 700, 400), d, 1.0)
            self.assertEqual(was, {k: v for k, v in d.items() if k != 'dice'})


class GandorsTwo(unittest.TestCase):
    """His rulings of 23:18: the quiet road of 'two' in a power's net from crew level 6, and a clue where there is no Gate."""
    def ranks(self, shape, owner, level):
        d = M.start(M.generate(4, 'deep', owner, shape=shape), R.new_crew(level=level), seed=1)
        return {n['rank'] for n in d['site']['nodes'].values() if n['kind'] == 'sentry'}, d

    def test_the_quiet_road_is_one_rank_higher_from_six(self):
        self.assertEqual(self.ranks('two', 'power', 5)[0], {3})
        got, d = self.ranks('two', 'power', 6)
        self.assertEqual(got, {4})
        self.assertEqual(d['site']['sentry']['rank'], 3)                        # those an alarm calls are who they were
        self.assertEqual(M._sentries(d, 2, 4)[0]['rank'], 4)
        self.assertEqual(self.ranks('two', 'company', 9)[0], {2})
        for shape in ('door', 'watch', 'rooms'):
            self.assertEqual(self.ranks(shape, 'power', 9)[0], {3})
        M.start(d['site'], R.new_crew(level=9), seed=2)                          # and only once, whoever goes down again
        self.assertEqual({n['rank'] for n in d['site']['nodes'].values() if n['kind'] == 'sentry'}, {4})

    def test_a_clue_helps_one_find_where_there_is_no_gate(self):
        d = M.start(M.generate(4, 'deep', 'company'), R.new_crew(level=3), seed=1)
        find = lambda: next(o for o in M.options(d) if o['cmd'] == 'find')      # noqa: E731
        was = find()
        self.assertNotIn('clue', was['label'])
        d['intel'] = 1
        self.assertIn('+2 from your clue', find()['label'])
        self.assertEqual(find()['pct'], was['pct'] + 10)
        out = M.act(d, 'find')
        bonus = M.lead(d)['meta'] + 2
        self.assertTrue(any('%+d = ' % bonus in x for x in out), out)
        self.assertEqual(M.clue_help(d), 0)
        d['intel'] = 2
        self.assertEqual(M.clue_help(d), 0)                                      # once in a dive

    def test_with_a_gate_the_clue_waits_for_the_gate(self):
        d = M.start(M.generate(4, 'fractured', 'company'), R.new_crew(level=3), seed=1)
        d['intel'] = 1
        self.assertEqual(M.clue_help(d), 0)

    def test_a_dive_kept_by_an_older_build_goes_on(self):
        d = M.start(M.generate(4, 'deep', 'company'), R.new_crew(level=3), seed=1)
        del d['clue_used']
        d['intel'] = 1
        M.act(d, 'find')
        self.assertTrue(d['clue_used'])


if __name__ == '__main__':
    unittest.main()

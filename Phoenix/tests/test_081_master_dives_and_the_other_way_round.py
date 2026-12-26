"""0.8.1: a dive knows which table it is at (Gandor, 12-22 12:29); a side quest knows what a mission did (Shakespeare, 12-22);
a place called The Something reads right in the middle of a line (NetRunner, 12-22 12:22)."""
import os
import random
import re
import unittest

from test_080_act2 import act2, again, city, cmds, metasphere as M, missions2, nights, rules, there


def do(c, qid, way):
    q = next(q for q in c['data']['Quests'] if q['Id'] == qid)
    c['quests'][qid] = q['Choices']['ABC'.index(way)]['Name']


def at(c, did):
    c['at'] = did
    return city.arrive(c)


def dcs(diff):
    """{what: DC} as the buttons say it, for one table."""
    d = M.start(M.generate('dc', 'fractured', 'power', difficulty=diff), rules.new_crew(level=6), seed=1)
    out = {}
    nodes = d['site']['nodes']
    for nid, n in nodes.items():
        d['at'] = nid
        n['passed'] = n['kind'] == 'sentry'
        for o in M.options(d):
            m = re.search(r'DC (\d+)', o['label'])
            if m:
                out[o['cmd'] + (' ' + n['kind'] if o['cmd'] == 'find' else '')] = int(m.group(1))
    M.standing(d)[0]['virus'] = True
    out['cut'] = next(int(re.search(r'DC (\d+)', o['label']).group(1)) for o in M.options(d) if o['cmd'] == 'cut')
    return out


class ADiveKnowsItsTable(unittest.TestCase):
    def test_two_harder_on_master_and_nowhere_else(self):
        story, thick, master = dcs('story'), dcs('thick'), dcs('master')
        self.assertEqual(thick, {'find plaza': 10, 'find deep': 15, 'break': 18, 'find archive': 15, 'open': 18, 'cut': 13})
        self.assertEqual(story, thick)
        self.assertEqual(master, {k: v + 2 for k, v in thick.items()})

    def test_the_roll_is_the_button(self):
        for diff in ('thick', 'master'):
            for seed in range(25):
                d = M.start(M.generate('r%d' % seed, 'fractured', 'power', difficulty=diff), rules.new_crew(level=6), seed=seed)
                r = random.Random(seed)
                for _ in range(40):
                    if d['over']:
                        break
                    o = r.choice([x for x in M.options(d) if x['cmd'] != 'out'] or M.options(d))
                    said = M.act(d, o['cmd'])
                    want = re.search(r'DC (\d+)', o['label'])
                    if want and not d['over']:
                        got = [re.search(r'vs DC (\d+)', x).group(1) for x in said if 'vs DC' in x and 'Intelligence save' not in x]
                        self.assertIn(want.group(1), got, (o, said))
                    for x in said:
                        if 'Intelligence save' in x:
                            self.assertIn('vs DC %d.' % (15 if diff == 'master' else 13), x)

    def test_the_same_seed_is_the_same_place(self):
        a, b = (M.generate('same', 'fractured', 'power', difficulty=x) for x in ('thick', 'master'))
        self.assertEqual([(n['kind'], n['exits']) for n in a['nodes'].values()], [(n['kind'], n['exits']) for n in b['nodes'].values()])

    def test_every_place_that_starts_a_dive_says_the_table(self):
        seen, real = [], M.generate

        def spy(*a, **k):
            seen.append(k.get('difficulty'))
            return real(*a, **k)
        M.generate = spy
        try:
            for diff in ('story', 'thick', 'master'):
                del seen[:]
                c = there(2, 'Resistance', diff)
                missions2._dive(c, 'RES-2', [])
                self.assertEqual(seen, [diff])
        finally:
            M.generate = real
        for f in ('phoenix/city.py', 'phoenix/missions.py', 'phoenix/missions2.py', 'phoenix/act2.py', 'view/city.py'):
            with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), f), encoding='utf-8') as h:
                text = h.read()
            self.assertEqual(text.count('metasphere.generate('), len(re.findall(r'metasphere\.generate\(.*difficulty=(?:city\.)?table\(', text)), f)


class TheOtherWayRound(unittest.TestCase):
    def hear(self, c, qid):
        c['part'] = 1
        c['at'] = next(q for q in c['data']['Quests'] if q['Id'] == qid)['At']
        self.assertIn('hear ' + qid, cmds(c))
        return city.act(c, 'hear ' + qid)

    def test_number_seven_was_put_down(self):
        T = act2.T('AfterAMission', 'nj5 put down')
        c = there(3)
        c['missions']['Zion'] = 3
        missions2.flag(c, 'number-seven-put-down')
        self.assertIn(T['there'], at(c, 'the-scarab-yards'))
        self.assertNotIn('hear nj5', cmds(c))
        c = again(c)
        self.assertNotIn(T['there'], city.arrive(c))                       # once
        self.assertIn(T['says'], ' '.join(city.act(c, 'talk foreman-samir')))

    def test_the_mission_itself_leaves_the_bay_empty(self):
        seen = set()
        for seed in range(12):
            c = there(seed, 'Zion')
            out = city.act(c, 'mission ZION-3 go')
            fewer = any('put down before it could answer' in x for x in out)
            if not nights.now(c):
                self.assertEqual(any(act2.T('AfterAMission', 'nj5 put down', 'there') in x for x in out), fewer, seed)
                self.assertEqual(any(x.startswith('hear nj5') for x in cmds(c)), not fewer, seed)
                seen.add(fewer)
        self.assertEqual(seen, {True, False})

    def test_the_mission_itself_closes_the_blink(self):
        n = 0
        for seed in range(12):
            c = there(seed, 'Riftguard')
            city.act(c, 'mission GUARD-3 go')
            if c['missions']['Riftguard'] == 3 and not nights.now(c):
                n += 1
                self.assertIn(act2.T('AfterAMission', 'nj2 closed', 'there'), at(c, 'the-dust-gate') + c['log'])
                self.assertNotIn('hear nj2', cmds(c))
        self.assertGreater(n, 5)

    def test_number_seven_answered(self):
        c = there(3)
        first = self.hear(there(3), 'nj5')
        c['missions']['Zion'] = 3
        self.assertNotIn(act2.T('AfterAMission', 'nj5 put down', 'there'), at(c, 'the-scarab-yards'))
        out = self.hear(c, 'nj5')
        for x in act2.T('AfterAMission', 'nj5 answered'):
            self.assertIn(x, out)
            self.assertNotIn(x, first)
        self.assertFalse([x for x in out if 'I should still like to know' in x or 'inspection in four days' in x])

    def test_the_blink_was_closed(self):
        T = act2.T('AfterAMission', 'nj2 closed')
        for way in ('', 'A', 'B'):
            c = there(3)
            if way:
                do(c, 'nj2', way)
                q = next(q for q in c['data']['Quests'] if q['Id'] == 'nj2')
                c['after'].setdefault('the-dust-gate', []).append({'Any': q['Choices']['AB'.index(way)]['After'], 'Day': None, 'Night': None})
            c['missions']['Riftguard'] = 3
            out = at(c, 'the-dust-gate')
            self.assertEqual(T['there'] in out, way != 'A', way)
            self.assertFalse([x for x in out if 'hundred seconds' in x])
            self.assertNotIn('hear nj2', cmds(c))
            self.assertEqual(act2.dusk(c), [])
            self.assertEqual(T['says'] in ' '.join(city.act(c, 'talk nasrin')), way != 'A', way)

    def test_the_lower_stair_is_clear(self):
        S = act2.T('AfterAMission', 'nj6 stair clear')
        for way in (1, 2):
            c = there(3, credits=900)
            c['filled'].append('the-lower-stair')
            c['clocks']['the-lower-stair'] = 8
            out = self.hear(c, 'nj6')
            self.assertIn(S['first'], out)
            self.assertFalse([x for x in out if x.startswith("At the Karnak field the diggers' water has been cut")])
            c['sq_band']['nj6'] = 'FULL'
            self.assertFalse([o['label'] for o in city.options(c) if 'a week early' in o['label']])
            out = city.act(c, 'quest nj6 %d' % way)
            self.assertEqual(any(S['A after'] in x for x in out), way == 1)
            self.assertFalse([x for x in out if 'a week early' in x or x == act2.T('Clocks', 'the-lower-stair', 'stopped')], way)
            self.assertNotIn('stair_held', c)

    def test_nothing_changes_before_a_mission(self):
        c = there(3)
        for q in c['data']['Quests']:
            self.assertEqual(act2.quest_scene(c, q), q['Scene'])
            self.assertFalse(act2.gone(c, q['Id']))
        for d in c['data']['Districts']:
            c['at'] = d['Id']
            self.assertEqual(act2.left_behind(c), [])


class TheInTheMiddleOfALine(unittest.TestCase):
    def test_no_place_has_a_capital_the_in_a_line(self):
        bad = set()
        for seed in range(8):
            c = there(seed) if seed % 2 else city.new_city(seed=seed, credits=900)
            names = '|'.join(re.escape(d['Name'][4:]) for d in c['data']['Districts'])
            mid = re.compile(r'[a-z,;] The (?:%s)\b' % names)
            r = random.Random(seed)
            c['closed'][c['data']['Districts'][seed % 7]['Id']] = c['day'] + 1
            for _ in range(160):
                if c['over']:
                    break
                o = [x for x in city.options(c)]
                out = city.act(c, r.choice([x['cmd'] for x in o if x['cmd'] and x['cmd'] != 'act2 leave']))
                bad |= {m.group(0) for t in [x['label'] for x in o] + out for m in mid.finditer(t)}
        self.assertEqual(bad, set())


if __name__ == '__main__':
    unittest.main()

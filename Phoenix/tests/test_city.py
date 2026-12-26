"""RIFT-00 step 2 (NetRunner 12-14): the living city. Gandor's R3/R5/R6/R8 numbers and Shakespeare's Elysium Drift data."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from phoenix import city, nights, rules

D = city.load()


def C(seed=1, **k):
    return city.new_city(D, seed=seed, **k)


def bed(c):
    """A night in which whoever comes goes away again (0.8.0: a night is met; test_080 meets them). These tests are of other things."""
    out = city.act(c, 'sleep')
    while nights.now(c):
        if c['nights'].pop(0)['when'] == 'night' and not nights.now(c):
            city._dawn(c, out)
    return out


class Data(unittest.TestCase):
    def test_shape(self):
        self.assertEqual(len(D['Districts']), 7); self.assertEqual(len(D['People']), 10); self.assertEqual(len(D['Quests']), 6)
        ids = {d['Id'] for d in D['Districts']}
        for d in D['Districts']:
            self.assertTrue(d['Day'] and d['Night'] and d['Links'])
            for l in d['Links']:
                self.assertIn(l, ids); self.assertIn(d['Id'], city.district({'data': D, 'at': l})['Links'])   # two-way
        for p in D['People']: self.assertIn(p['At'], ids)
        for q in D['Quests']:
            self.assertIn(q['At'], ids); self.assertGreaterEqual(len(q['Choices']), 2); self.assertTrue(q['Shard'])
            for ch in q['Choices']:
                for f in ch['Standing']: self.assertIn(f, D['Factions'])
        self.assertEqual(len(D['Fixer']['Lines']), 6)

    def test_every_district_reachable(self):
        c = C()
        for d in D['Districts']:
            c['at'] = D['Start']
            n = 0
            while c['at'] != d['Id'] and n < 10:
                c['at'] = city._toward(c, d['Id']); n += 1
            self.assertEqual(c['at'], d['Id'])


class Standing(unittest.TestCase):
    def test_bands(self):
        want = {-10: 'Hunted', -6: 'Hunted', -5: 'Hostile', -3: 'Hostile', -2: 'Wary', -1: 'Wary', 0: 'Neutral', 1: 'Known', 3: 'Known',
                4: 'Trusted', 5: 'Trusted', 6: 'Sworn', 10: 'Sworn'}
        for n, b in want.items(): self.assertEqual(city.band(n), b)

    def test_prelude_standings(self):
        c = C()
        self.assertEqual(c['standing'], {f: D['StandingAfterPrelude'].get(f, 0) for f in D['Factions']})
        self.assertEqual(c['day'], 4)

    def test_board_cap(self):
        c = C(); f = D['Factions'][0]
        c['standing'][f] = 5
        city.move(c, f, 2, 't', board_job=True); self.assertEqual(c['standing'][f], 5)
        city.move(c, f, 2, 't'); self.assertEqual(c['standing'][f], 5)                    # R12 (Gandor 16:15): nothing passes +5 before the questline's mission 2
        c['missions'][f] = 2
        city.move(c, f, 2, 't'); self.assertEqual(c['standing'][f], 7)                    # ...then a side quest is not capped
        city.move(c, f, 1, 't', board_job=True); self.assertEqual(c['standing'][f], 7)    # and the board does not pull it back
        c['standing']['GridCorp'] = 5; c['missions']['GridCorp'] = 6
        city.move(c, 'GridCorp', 2, 't'); self.assertEqual(c['standing']['GridCorp'], 5)  # GridCorp is never Sworn
        c['standing'][f] = -4
        city.move(c, f, -2, 't', board_job=True); self.assertEqual(c['standing'][f], -5)
        city.move(c, f, -2, 't', board_job=True); self.assertEqual(c['standing'][f], -5)
        city.move(c, f, -1, 't'); self.assertEqual(c['standing'][f], -6)

    def test_limits(self):
        c = C(); f = D['Factions'][0]
        c['missions'][f] = 2; city.move(c, f, 40, 't'); self.assertEqual(c['standing'][f], 10)
        city.move(c, f, -40, 't'); self.assertEqual(c['standing'][f], -10)

    def test_price(self):
        c = C(); f = D['Factions'][0]
        for n, p in ((0, 1.0), (1, 0.95), (4, 0.9), (6, 0.85), (-1, 1.05), (-3, 1.1), (-6, 1.15)):
            c['standing'][f] = n; self.assertEqual(city.price_factor(c, f), p)

    def test_cooling(self):
        c = C(); f = D['Factions'][0]
        c['standing'][f] = -5; c['last_loss'][f] = c['day']
        for _ in range(9): bed(c)
        self.assertEqual(c['standing'][f], -5)
        bed(c); self.assertEqual(c['standing'][f], -4)
        for _ in range(20): bed(c)
        self.assertEqual(c['standing'][f], -2)                                            # stops at Wary
        c['standing'][f] = -7; c['last_loss'][f] = c['day']
        for _ in range(30): bed(c)
        self.assertEqual(c['standing'][f], -7)                                            # never while Hunted
        self.assertTrue(city.amends(c, f, 'a debt paid')); self.assertEqual(c['standing'][f], -5)


class Board(unittest.TestCase):
    def test_same_seed_same_board(self):
        a, b = C(7), C(7)
        self.assertEqual(city.board(a, 9), city.board(b, 9))
        self.assertNotEqual(city.board(a, 9), city.board(a, 10))
        self.assertNotEqual(city.board(a, 9), city.board(C(8), 9))
        self.assertEqual(len(city.board(a)), 3)

    def test_board_numbers(self):
        c = C(3); hit = major = dive = n = 0
        for day in range(1, 401):
            for j in city.board(c, day):
                n += 1; hit += bool(j['hit']); major += j['major']; dive += j['kind'] == 'dive'
                self.assertNotEqual(j['who'], j['hit']); self.assertIn(j['who'], D['Factions'])
                if j['kind'] == 'dive': self.assertIn(j['dive']['owner'], ('company', 'power'))
        self.assertAlmostEqual(hit / n, 0.7, delta=0.05); self.assertAlmostEqual(major / n, 0.25, delta=0.05)
        self.assertAlmostEqual(dive / n, 1 / 3, delta=0.05)

    def test_hostile_does_not_hire(self):
        c = C(3); j = city.board(c)[0]
        self.assertTrue(city.hires(c, j))
        c['standing'][j['who']] = -3
        self.assertFalse(city.hires(c, j))
        c['at'] = 'the-forgotten-plaza'
        self.assertNotIn('take %s' % j['id'], [o['cmd'] for o in city.options(c)])

    def test_settle(self):
        c = C(3); j = dict(city.board(c)[0], who=D['Factions'][0], hit=D['Factions'][1], major=False)
        c['standing'][j['who']] = c['standing'][j['hit']] = 0
        a, b = 0, 0
        c['credits'] = 0                                    # R15 addendum 5: a cold city starts with 200; this test counts the pay
        city.settle(c, j, 'Full', seen=False)
        self.assertEqual((c['standing'][j['who']], c['standing'][j['hit']]), (a + 1, b)); self.assertEqual(c['credits'], j['pay'])
        city.settle(c, j, 'Half')
        self.assertEqual((c['standing'][j['who']], c['standing'][j['hit']]), (a + 2, b - 1)); self.assertEqual(c['credits'], j['pay'] + j['pay'] * 3 // 4)
        city.settle(c, j, 'Fewer')
        self.assertEqual((c['standing'][j['who']], c['standing'][j['hit']]), (a + 2, b - 2))
        city.settle(c, dict(j, major=True), 'Full', loud=True)
        self.assertEqual((c['standing'][j['who']], c['standing'][j['hit']]), (a + 4, b - 4))

    def test_fifth_full_is_influence(self):
        c = C(3); j = dict(city.board(c)[0], hit=None)
        for _ in range(4): city.settle(c, j, 'Full')
        self.assertEqual(c['influence'], 0)
        city.settle(c, j, 'Full'); self.assertEqual(c['influence'], 1)

    def test_odds_on_the_button(self):
        c = C(3); c['at'] = D['Fixer']['At']
        j = next(j for d in range(4, 60) for j in city.board(c, d) if j['kind'] == 'street' and j['hit'])
        c['job'] = j
        o = city.options(c)
        q, l = o[0], o[1]
        self.assertEqual(q['cmd'], 'job quiet'); self.assertEqual(l['cmd'], 'job loud')
        self.assertEqual(sum(q['odds'].values()) in (99, 100, 101), True)
        self.assertGreater(l['pct'], q['pct'])


class Play(unittest.TestCase):
    def test_day_and_night(self):
        c = C()
        self.assertFalse(city.night(c)); self.assertIn(city.district(c)['Day'], c['log'])
        c['part'] = 5; self.assertTrue(city.night(c)); self.assertIn(city.district(c)['Night'], city.arrive(c))
        bed(c); self.assertEqual((c['day'], c['part']), (5, 1))

    def test_a_job_takes_the_day_one_a_day(self):
        c = C(5); c['at'] = 'the-forgotten-plaza'                                          # every envoy is on the Plaza
        take = next(o for o in city.options(c) if o['cmd'].startswith('take '))
        self.assertIn('takes the day', take['label'])
        city.act(c, take['cmd']); self.assertTrue(c['job'])
        cmd = city.options(c)[0]['cmd']
        out = city.act(c, cmd)
        self.assertIsNone(c['job']); self.assertEqual((c['day'], c['part']), (5, 1))       # Gandor 14:55: a board job takes the DAY
        if cmd == 'job quiet': self.assertTrue(any(l.startswith('[ROLL]') for l in out))
        self.assertTrue(any(l.startswith('-- Day 5') for l in out))
        c2 = C(5); c2['at'] = 'the-forgotten-plaza'; c2['part'] = 5
        self.assertTrue(any(o['cmd'].startswith('take ') for o in city.options(c2)))       # late in the day is still one a day
        c2['jobs_done'].append('d4-1')
        self.assertFalse(any(o['cmd'].startswith('take ') for o in city.options(c2)))

    def test_a_factions_jobs_are_posted_where_it_is(self):
        c = C(5)
        for day in range(4, 40):
            c['day'] = day
            for j in city.board(c):
                for d in D['Districts']:
                    c['at'] = d['Id']
                    self.assertEqual('take %s' % j['id'] in [o['cmd'] for o in city.options(c)], j['who'] in d['Present'] and city.hires(c, j), (day, j['who'], d['Id']))
        c['at'] = D['Fixer']['At']; c['day'] = 4
        j = next(x for x in city.board(c) if x['who'] not in ('Syndicate', 'Resistance'))
        wall = next(l for l in city.act(c, 'fixer') if j['text'] in l)
        self.assertIn('Ask for it at', wall)                                                # Zen says where

    def test_level_six_crew(self):
        self.assertEqual([h['level'] for h in C()['crew']], [6] * 4); self.assertEqual([h['level'] for h in C(level=3)['crew']], [3] * 4)

    def test_story_days(self):
        c = C(5, story_days=(4, 6)); c['at'] = D['Fixer']['At']
        self.assertEqual(city.board(c), []); self.assertEqual([o['cmd'] for o in city.options(c)], ['story'])
        was = dict(c['standing']); city.act(c, 'story')
        self.assertEqual(c['day'], 5); self.assertEqual(c['standing'], was); self.assertEqual(len(city.board(c)), 3)

    def test_job_and_end_lines_are_shakespeares(self):
        c = C(5); W = D['Lines']
        for d in range(4, 30):
            for j in city.board(c, d):
                self.assertIn(j['_t'], W['Jobs'][j['kind']])
        j = dict(city.board(c)[0], hit=None)
        for res in ('Full', 'Half', 'Fewer'):
            self.assertIn(city.settle(c, j, res)[0], [city.job_scene(c, j)[res].replace('{missed}', 'One of you')] if city.job_scene(c, j) else W['Ends'][j['kind']][res])      # 0.9.6: a street job has an end of its own

    def test_people_remember(self):
        c = C(); p = D['People'][0]; c['at'] = p['At']; said = D['Lines']['Remember'][p['Id']]
        out = city.act(c, 'talk %s' % p['Id']); self.assertIn(p['First'], out[0])
        for _ in range(3):                                                                  # Doc RIFT-09: once they know you, they keep knowing you
            self.assertEqual(city.act(c, 'talk %s' % p['Id'])[0], '%s: "%s"' % (p['Name'], said['default']))
        city.remember(c, p['Id'], 'You carried her brother home.')
        out = city.act(c, 'talk %s' % p['Id']); self.assertIn('carried her brother', out[0])   # what you did: said once
        self.assertEqual(city.act(c, 'talk %s' % p['Id'])[0], '%s: "%s"' % (p['Name'], said['default']))

    def test_everyone_who_saw_a_choice_remembers_it_in_their_own_words(self):
        said = D['Lines']['Remember']
        for q in D['Quests']:
            for i, ch in enumerate(q['Choices']):
                c = C(); c['at'] = q['At']; city.act(c, 'hear %s' % q['Id']); city.act(c, 'quest %s %d' % (q['Id'], i + 1))
                for pid, mine in said.items():
                    want = city.remember_line(mine, q, ch)
                    self.assertEqual(c['remembers'].get(pid), want, (q['Id'], ch['Name'], pid))
        keys = {k for mine in said.values() for k in mine if k[0] == 'q' and not k.endswith(' any')}
        have = {'%s %s' % (q['Id'], ch['Name']) for q in D['Quests'] for ch in q['Choices']}
        loose = {k for k in keys - have if not any(h.startswith(k) for h in have)}           # a key may be the start of a choice's name
        self.assertEqual(loose, set())                                                      # every line of his is keyed to a real choice

    def test_ignatius_remembers_a_job_against_gridcorp(self):
        c = C(3); j = dict(city.board(c)[0], who='Zion', hit='GridCorp')
        city.settle(c, j, 'Fewer'); self.assertNotIn('ignatius-corbett', c['remembers'])
        city.settle(c, j, 'Half'); self.assertIn('forty-first floor', c['remembers']['ignatius-corbett'])

    def test_quest_changes_the_district(self):
        c = C(); q = D['Quests'][0]; c['at'] = q['At']; ch = q['Choices'][0]
        before = dict(c['standing'])
        self.assertFalse(any(o['cmd'].startswith('quest ') for o in city.options(c)))     # the trouble is heard first
        heard = city.act(c, 'hear %s' % q['Id'])
        self.assertIn(q['Title'].upper(), heard[0]); self.assertTrue(q.get('Scene') or q['Trouble'] in heard[0])   # Shakespeare 19:33: the Scene tells it
        out = city.act(c, 'quest %s 1' % q['Id'])
        for f, v in ch['Standing'].items(): self.assertEqual(c['standing'][f], max(-10, min(10, before[f] + v)))
        self.assertEqual(c['quests'][q['Id']], ch['Name']); self.assertIn(city.QUEST_SHARD[q['Number']], c['shards'])   # Gandor 10:45: the Id
        self.assertFalse(any(o['cmd'].startswith('quest %s' % q['Id']) for o in city.options(c)))
        self.assertEqual(c['credits'], 0); self.assertEqual(len(c['things']), 1); self.assertEqual(c['things'][0]['sells'], 25)   # addendum 2: a thing, no credits
        if ch['After']:
            self.assertEqual(c['influence'], 1)
            self.assertIn('After what you did: %s' % (ch.get('AfterNight' if city.night(c) else 'AfterDay') or ch['After']), city.arrive(c))   # the city shows it (RIFT-18: Shakespeare's line for the day or the night)

    def test_leocadia_remembers_the_bike(self):
        c = C(); q = next(x for x in D['Quests'] if any(ch['Name'] == 'To Leocadia' for ch in x['Choices']))
        n = next(i for i, ch in enumerate(q['Choices']) if ch['Name'] == 'To Leocadia')
        c['at'] = q['At']; city.act(c, 'hear %s' % q['Id']); city.act(c, 'quest %s %d' % (q['Id'], n + 1))
        c['at'] = next(p['At'] for p in D['People'] if p['Id'] == 'leocadia'); c['met'].append('leocadia')
        self.assertEqual(city.act(c, 'talk leocadia')[0], 'Leocadia: "It still runs. I have not told anybody where I keep it. I am telling you I have not told anybody."')

    def test_fixer_line_follows_rank(self):
        c = C(); c['at'] = D['Fixer']['At']
        self.assertIn('A key, a voice, and a reason', city.act(c, 'fixer')[0])      # 0.9.6: the first time, what everybody in there has heard you are after
        self.assertIn(D['Fixer']['Lines'][0], city.act(c, 'fixer')[0])
        c['influence'] = 12
        self.assertEqual(city.rank(c), 3); self.assertIn(D['Fixer']['Lines'][3], city.act(c, 'fixer')[0])
        self.assertEqual([city.rank(dict(c, influence=n)) for n in (0, 2, 3, 7, 12, 18, 25, 40)], [0, 0, 1, 2, 3, 4, 5, 5])

    def test_cannot(self):
        self.assertEqual(city.act(C(), 'go the-moon'), ['You cannot do that here.'])


class Tables(unittest.TestCase):
    """Gandor's RIFT_elysium-drift_tables_v1."""
    def test_pay(self):
        c = C(3); j = dict(city.board(c)[0], hit=None, major=False, who='Zion', kind='street')
        self.assertEqual(j['pay'] % 40, 0)
        j['pay'] = 300
        for res, want in (('Full', 300), ('Half', 225), ('Fewer', 75)):
            c['credits'] = 0; city.settle(c, j, res); self.assertEqual(c['credits'], want)
        c['credits'] = 0; city.settle(c, dict(j, major=True), 'Full'); self.assertEqual(c['credits'], 375)
        c['credits'] = 0; city.settle(c, dict(j, major=True), 'Half'); self.assertEqual(c['credits'], 225)
        for d in range(4, 40):
            for x in city.board(c, d): self.assertEqual(x['pay'], 40 * (5 + x['major']))    # level 6: rank 5, a major one rank 6 (addendum 3: 40 a rank)

    def test_upkeep(self):
        c = C(); c['credits'] = 100
        for f in c['standing']: c['standing'][f] = 0
        bed(c); self.assertEqual(c['credits'], 60)
        bed(c); bed(c); self.assertEqual((c['credits'], c['owed']), (0, 20))
        c['credits'] = 100; c['standing']['Resistance'] = 4
        bed(c); self.assertEqual(c['credits'], 80)                          # Gandor 14:55: at Trusted a safe house halves it
        c['standing']['Resistance'] = 6
        bed(c); self.assertEqual(c['credits'], 80)                          # waived at Sworn

    def test_a_full_for_the_resistance_sets_the_abyss_back_once_in_four_days(self):
        c = C(3); j = dict(city.board(c)[0], who='Resistance', hit=None, kind='street', major=False)
        city.settle(c, j, 'Half'); self.assertEqual(c['clocks']['project-abyss'], 4)
        city.settle(c, j, 'Full'); self.assertEqual(c['clocks']['project-abyss'], 4); self.assertTrue(c['clock_hold']['project-abyss'])   # addendum 5 (Gandor 16:15): it takes nothing off; it STOPS THE NEXT TICK
        city.settle(c, j, 'Full'); self.assertEqual(c['clocks']['project-abyss'], 4)        # once: one tick held, not two
        c['clock_day']['project-abyss'] = c['day'] - city.CLOCK_DAYS + 1
        bed(c); self.assertEqual(c['clocks']['project-abyss'], 4); self.assertFalse(c['clock_hold'].get('project-abyss'))   # the tick that did not come
        c['clock_day']['project-abyss'] = c['day'] - city.CLOCK_DAYS + 1
        bed(c); self.assertEqual(c['clocks']['project-abyss'], 5)             # the next one does
        city.settle(c, dict(j, who='Zion', hit='GridCorp'), 'Full'); self.assertEqual(c['clocks']['project-abyss'], 4)   # a Full AGAINST GridCorp still takes one off
        city.settle(c, dict(j, who='Zion', hit='GridCorp'), 'Full'); self.assertEqual(c['clocks']['project-abyss'], 4)   # one at most in any four days

    def test_only_a_loud_job_passes_minus_five(self):
        c = C(3); j = dict(city.board(c)[0], who='Zion', hit='Syndicate', kind='street', at='the-outer-districts'); c['standing']['Syndicate'] = -5
        city.settle(c, j, 'Half'); self.assertEqual(c['standing']['Syndicate'], -5)
        city.settle(c, j, 'Full', loud=True); self.assertEqual(c['standing']['Syndicate'], -7); self.assertEqual(city.band(-7), 'Hunted')

    def test_home_to_the_bar_and_trouble_on_the_way(self):
        c = C(3); c['at'] = 'the-forgotten-plaza'
        take = next(o['cmd'] for o in city.options(c) if o['cmd'].startswith('take '))
        city.act(c, take); job = c['job']; city.act(c, city.options(c)[0]['cmd'])
        self.assertEqual(c['at'], 'the-forgotten-plaza'); self.assertIsNone(c['night_at'])  # Gandor 16:08 (BAD 5): wakes where the job was GIVEN; the roll was made for the job's district
        n = 0
        for seed in range(300):
            c = C(seed); c['night_at'] = 'the-underveil'; c['at'] = D['Fixer']['At']; ev = city.street_trouble(c)
            n += bool(ev); self.assertTrue(ev is None or ev['at'] == 'the-underveil')
        self.assertAlmostEqual(n / 300, 0.40, delta=0.07)                                   # addendum 4: doubled on the night after a job
        n = sum(bool(city.street_trouble(dict(C(s), night_at='the-upper-spires'))) for s in range(300)); self.assertAlmostEqual(n / 300, 0.10, delta=0.05)   # never under 10 %
        n = sum(bool(city.street_trouble(dict(C(s), night_at=D['Fixer']['At']))) for s in range(100)); self.assertEqual(n, 0)   # the bar stays safe

    def test_a_side_quests_minus_one_stops_at_minus_five(self):
        c = C(); f = D['Factions'][0]; c['standing'][f] = -5
        city.move(c, f, -1, 'quest', floor=True); self.assertEqual(c['standing'][f], -5)
        c['standing'][f] = 5; c['missions'][f] = 2; city.move(c, f, 2, 'quest', floor=True); self.assertEqual(c['standing'][f], 7)     # its +2 is not capped (once mission 2 is done: R12)
        q = next(x for x in D['Quests'] if x['Choices'][0]['Standing'])
        ch = q['Choices'][0]; hurt = next(k for k, v in ch['Standing'].items() if v < 0)
        c = C(); c['standing'][hurt] = -5; c['at'] = q['At']; city.act(c, 'hear %s' % q['Id']); city.act(c, 'quest %s 1' % q['Id'])
        self.assertEqual(c['standing'][hurt], -5)

    def test_lines_for_clocks_trouble_pressure(self):
        c = C(clocks={'the-splinter': 5}); out = city.clock_move(c, 'the-splinter', 1, 't')
        self.assertIn('took half the room with it', out[0])
        c = C(4); c['at'] = 'the-underveil'; c['credits'] = 500; out = []
        while not any('In the night' in l for l in out):
            out = bed(c)
        self.assertTrue(any(l.startswith('In the night. ') and '{' not in l for l in out))

    def test_fluctuation_bands(self):
        self.assertEqual([city.flux_band(n) for n in range(1, 11)], ['calm'] * 3 + ['restless'] * 3 + ['loud'] * 2 + ['breaking', 'the green tide'])
        self.assertEqual([city.hazard_every(n) for n in (2, 5, 7, 9)], [None, 3, 2, 1])
        c = C(); self.assertEqual(c['flux']['the-outer-districts'], 6); self.assertEqual(c['flux']['the-upper-spires'], 2)

    def test_loud_job_and_seal(self):
        c = C(3); j = dict(city.board(c)[0], who='Zion', hit='Syndicate', kind='street', at='the-outer-districts')
        city.settle(c, j, 'Full', loud=True); self.assertEqual(c['flux']['the-outer-districts'], 7)
        city.settle(c, dict(j, who='Riftguard', hit=None), 'Full'); self.assertEqual(c['flux']['the-outer-districts'], 6)
        q = next(x for x in D['Quests'] if x['Choices'][0]['Seals']); c['at'] = q['At']; was = c['flux'][q['At']]
        city.act(c, 'hear %s' % q['Id']); city.act(c, 'quest %s 1' % q['Id']); self.assertEqual(c['flux'][q['At']], was - 2)

    def test_green_tide_closes_a_day_then_seven(self):
        c = C(); P = 'the-forgotten-plaza'; c['at'] = 'the-underveil'
        for f in c['standing']: c['standing'][f] = 0
        out = city.flux_move(c, P, +7, 't')
        self.assertTrue(any('CLOSED' in l for l in out))
        self.assertNotIn('go ' + P, [o['cmd'] for o in city.options(c)])
        bed(c); self.assertIn(P, c['closed'])
        bed(c); self.assertNotIn(P, c['closed']); self.assertEqual(c['flux'][P], 7)
        for _ in range(7): bed(c)
        self.assertEqual(c['flux'][P], 6)
        for _ in range(40): bed(c)
        self.assertEqual(c['flux'][P], 3)                                                   # never below where it started

    def test_clocks(self):
        c = C()
        for f in c['standing']: c['standing'][f] = 0
        self.assertEqual(c['clocks'], {'riftflare-crossroads': 0, 'the-splinter': 0, 'project-abyss': 4})   # R2 addendum 7 (Gandor 12-14 17:10): starts at 4
        for _ in range(4): bed(c)
        self.assertEqual(c['clocks'], {'riftflare-crossroads': 1, 'the-splinter': 1, 'project-abyss': 5})
        j = dict(city.board(c)[0], who='Zion', hit='GridCorp', kind='dive', major=False)
        city.settle(c, j, 'Half'); self.assertEqual(c['clocks']['project-abyss'], 4)
        city.settle(c, j, 'Fewer'); self.assertEqual(c['clocks']['project-abyss'], 4)
        c3 = C()
        for f in c3['standing']: c3['standing'][f] = 0
        for _ in range(7): city.act(c3, 'sleep')
        self.assertEqual(c3['filled'], [])
        city.act(c3, 'sleep'); self.assertEqual(c3['filled'], ['project-abyss'])           # R2 addendum 7: untouched from 4, it fills on the EIGHTH day of the act (from 2 it was the sixteenth)
        c2 = C(clocks={'the-splinter': 5})
        was = c2['flux']['the-outer-districts']
        out = city.clock_move(c2, 'the-splinter', +1, 't')
        self.assertEqual(c2['filled'], ['the-splinter']); self.assertEqual(c2['flux']['the-outer-districts'], min(10, was + 3))
        self.assertEqual(city.delve_dc_shift(c2), 1); self.assertTrue(any('SPLINTER' in l for l in out))
        self.assertEqual(city.clock_move(c2, 'the-splinter', +1, 't'), [])

    def test_street_trouble_rates(self):
        for did, want in (('the-underveil', 0.20), ('the-outer-districts', 0.15), ('the-melted-circuit', 0.0), ('the-upper-spires', 0.05)):
            c = C(4); c['at'] = did; n = 0
            for _ in range(2000):
                c['day'] += 1; n += bool(city.street_trouble(c))
            self.assertAlmostEqual(n / 2000, want, delta=0.025)
        c = C(4); c['at'] = 'the-underveil'; c['flux']['the-underveil'] = 7; ev = None
        while not ev:
            c['day'] += 1; ev = city.street_trouble(c)
        self.assertEqual(ev['what'], 'a stray Hollowback')

    def test_market(self):
        c = C(); c['at'] = 'the-underveil'; self.assertEqual(city.price(c, 200), 150)
        c['at'] = 'the-outer-districts'; self.assertEqual(city.price(c, 200), 180)
        c['at'] = 'the-upper-spires'; c['standing']['GridCorp'] = -3; self.assertEqual(city.price(c, 200, 'GridCorp'), 220)

    def test_third_choice_shows_nothing(self):
        c = C(); q = next(x for x in D['Quests'] if any(not ch['Standing'] for ch in x['Choices']))
        n = next(i for i, ch in enumerate(q['Choices']) if not ch['Standing'])
        c['at'] = q['At']; city.act(c, 'hear %s' % q['Id']); city.act(c, 'quest %s %d' % (q['Id'], n + 1))
        self.assertEqual(c['influence'], 0); self.assertEqual(c['after'], {})


class Hunt(unittest.TestCase):
    def test_no_enemy_no_hunt(self):
        c = C()
        for f in c['standing']: c['standing'][f] = 0
        for _ in range(60): bed(c)
        self.assertEqual(c['hunts'], [])

    def _rate(self, n, days=3000):
        hunts = squads = 0
        c = C(11)
        f = D['Factions'][0]
        for x in c['standing']: c['standing'][x] = 0
        for d in range(days):
            c['standing'][f] = n; c['day'] += 1; c['hunt_quiet'] = 0
            ev = city.hunt_roll(c)
            if ev: hunts += 1; squads += ev['kind'] == 'kill squad'
        return hunts / days, squads / max(1, hunts)

    def test_rates(self):
        h, s = self._rate(-4); self.assertAlmostEqual(h, 0.10, delta=0.02); self.assertEqual(s, 0)
        h, s = self._rate(-7); self.assertAlmostEqual(h, 0.20, delta=0.025); self.assertAlmostEqual(s, 0.5, delta=0.08)

    def test_two_quiet_days(self):
        c = C(11); f = D['Factions'][0]; c['standing'][f] = -8; last = None
        for _ in range(400):
            c['day'] += 1
            if city.hunt_roll(c):
                if last is not None: self.assertGreaterEqual(c['day'] - last, 3)
                last = c['day']
        self.assertIsNotNone(last)

    def test_kill_squad_is_the_crews_rank(self):
        c = C(11); f = D['Factions'][0]; c['standing'][f] = -8
        ev = None
        while not (ev and ev['kind'] == 'kill squad'):
            c['day'] += 1; c['hunt_quiet'] = 0; ev = city.hunt_roll(c)
        self.assertEqual(len(ev['foes']), 3); self.assertEqual([x['rank'] for x in ev['foes']], city.kill_squad_ranks(c['level']))
        self.assertEqual((city.kill_squad_ranks(6), city.kill_squad_ranks(8), city.kill_squad_ranks(10), city.kill_squad_ranks(3)), ([6, 6, 4], [8, 7, 7], [9, 9, 9], [1, 1, 1]))   # R7 addendum 2, R11 addendum 1


class Bot(unittest.TestCase):
    def test_bots_live_sixteen_days(self):
        for style in ('careful', 'loud', 'mercenary'):
            for seed in range(1, 9):
                c = city.bot(C(seed), style, 16)
                self.assertEqual(c['day'], 20, (style, seed)); self.assertTrue(city.journal(c))
                for n in c['standing'].values(): self.assertTrue(-10 <= n <= 10)

    def test_same_seed_same_life(self):
        self.assertEqual(city.journal(city.bot(C(5), 'careful', 16)), city.journal(city.bot(C(5), 'careful', 16)))

    def test_careful_bot_meets_the_city(self):
        c = city.bot(C(2), 'careful', 16)
        self.assertEqual(len(c['met']), 10); self.assertEqual(len(c['quests']), 6)



class Rift14(unittest.TestCase):
    """RIFT-14 (NetRunner 12-14): Gandor's hand-play of 0.5.0 (16:08) and his rulings of 16:15."""
    def test_one_major_a_day_at_most_and_about_one_job_in_four(self):
        tot = maj = 0
        for seed in range(1, 61):
            c = city.new_city(D, seed=seed)
            for day in range(4, 20):
                js = city.board(c, day); self.assertLessEqual(sum(j['major'] for j in js), 1)
                tot += len(js); maj += sum(j['major'] for j in js)
        self.assertTrue(0.20 < maj / tot < 0.30)

    def test_the_wall_says_both_pays_for_a_major(self):
        for seed in range(1, 30):
            c = city.new_city(D, seed=seed); c['at'] = D['Fixer']['At']
            if any(j['major'] for j in city.board(c)):
                out = city.act(c, 'fixer'); j = next(j for j in city.board(c) if j['major'])
                self.assertTrue(any('%d cr (major: %d on a Full)' % (j['pay'], int(j['pay'] * city.MAJOR_BONUS)) in l for l in out)); return
        self.fail('no major job in 29 seeds')

    def test_a_side_quest_is_one_part(self):
        self.assertEqual(city.QUEST_PARTS, 1)

    def test_a_dive_left_before_anything_is_touched_moves_nothing(self):
        c = city.new_city(D, seed=3); j = next(j for d in range(4, 30) for j in city.board(c, d) if j['kind'] == 'dive' and j['hit'])
        c['job'] = dict(j, given_at=c['at']); before = dict(c['standing']); cr = c['credits']; day = c['day']
        out = city.act(c, 'job dive', result='Left')
        self.assertEqual(c['standing'], before); self.assertEqual(c['credits'] - cr, -city.upkeep(c) if c['credits'] != cr else 0)
        self.assertNotIn(j['id'], c['jobs_done']); self.assertIsNone(c['job']); self.assertEqual(c['day'], day + 1)
        self.assertTrue(any('before you had touched anything' in l for l in out))
        from phoenix import metasphere
        dv = metasphere.start(metasphere.generate(j['dive']['seed'], j['dive']['depth'], j['dive']['owner']), c['crew'], seed=1)
        self.assertEqual(city.dive_result(dv), ('Left', False))


class Rift18(unittest.TestCase):
    """RIFT-18 (NetRunner 12-14): Gandor's hand-play BADs 11 and 13: every way of a side quest says its Result and gives the giver's thing."""
    def test_every_choice_has_a_result_and_every_quest_a_thing(self):
        for q in D['Quests']:
            self.assertTrue(q.get('Thing'), q['Title'])
            for ch in q['Choices']:
                self.assertTrue(ch.get('Result'), (q['Title'], ch['Name']))

    def test_the_kind_choice_says_something_and_gives_the_thing(self):
        c = city.new_city(D, seed=23); q = next(x for x in D['Quests'] if x['Id'] == 'q46'); c['at'] = q['At']
        before = dict(c['standing']); infl = c['influence']
        city.act(c, 'hear q46'); out = city.act(c, 'quest q46 3')
        self.assertTrue(any('walks round the bike twice' in l for l in out))
        self.assertTrue(any(l.startswith('For the trouble: One loose page') for l in out))
        self.assertEqual(c['standing'], before); self.assertEqual(c['influence'], infl); self.assertEqual(c['after'].get(q['At'], []), [])
        self.assertEqual(c['things'][-1]['name'], q['Thing'])

    def test_the_city_shows_the_day_line_by_day_and_the_night_line_by_night(self):
        c = city.new_city(D, seed=23); q = next(x for x in D['Quests'] if x['Id'] == 'q46'); c['at'] = q['At']
        city.act(c, 'hear q46'); city.act(c, 'quest q46 1'); ch = q['Choices'][0]
        c['part'] = 1; self.assertIn('After what you did: %s' % ch['AfterDay'], city.arrive(c))
        c['part'] = city.PARTS_A_DAY; self.assertTrue(city.night(c)); self.assertIn('After what you did: %s' % ch['AfterNight'], city.arrive(c))


class Rift18Round(unittest.TestCase):
    """RIFT-18, Gandor's table (17:12): hearing a side quest out rolls its check round, DC 14; the band decides what the ways show."""
    def test_the_band_decides_what_you_see(self):
        seen = {}
        for seed in range(1, 40):
            c = city.new_city(D, seed=seed); q = next(x for x in D['Quests'] if x['Id'] == 'q46'); c['at'] = q['At']
            hd = [h['hd'] for h in c['crew']]
            city.act(c, 'hear q46'); band = c['sq_band']['q46']
            lab = [o['label'] for o in city.options(c) if o['cmd'] and o['cmd'].startswith('quest q46')]
            seen[band] = True
            if band == 'FULL':
                self.assertTrue(all('after:' in l for l in lab)); self.assertEqual([h['hd'] for h in c['crew']], hd)
            elif band == 'HALF':
                self.assertTrue(all('after:' not in l for l in lab) and 'Riftguard +2' in lab[0]); self.assertEqual(sum(hd) - sum(h['hd'] for h in c['crew']), 1)
            else:
                self.assertTrue(all('(' not in l.split(':', 1)[1] for l in lab[:2])); self.assertEqual(c['trouble_twice'], q['At'])
            self.assertEqual(c['part'], 1)                                     # the round costs no Part; the choice pays the one Part
        self.assertIn('FULL', seen); self.assertIn('HALF', seen)

    def test_the_word_for_the_lines(self):
        self.assertEqual([city.flux_word(n) for n in (0, 2, 3, 4, 5, 6, 7, 9, 10)], ['calm', 'calm', 'uneasy', 'uneasy', 'restless', 'restless', 'straining', 'straining', 'the green tide'])


if __name__ == '__main__':
    unittest.main()

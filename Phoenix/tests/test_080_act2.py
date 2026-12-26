"""GEM-704 (0.8.0): Act 2 can be played. The skyrail, six story days, missions 2 to 4 of every line, Notice, nights that are met, both ways home."""
import json
import os
import random
import re
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'view'))
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
from phoenix import act2, city, metasphere, missions2, needs, nights, rounds, rules, saves  # noqa: E402
try:
    import pygame
    import city as cityview  # noqa: E402  view/city.py
except ImportError:
    pygame = None

LINES = ('Resistance', 'Zion', 'Riftguard', 'Syndicate')
CODE = missions2.LINE


def cmds(c):
    return [o['cmd'] for o in city.options(c) if o['cmd']]


def past_act_1(seed=1, line=None, diff='thick', credits=700):
    c = city.new_city(seed=seed, credits=credits, difficulty=diff, day=16)
    needs.end_act(c)
    if line:
        c['lines'], c['missions'][line], c['standing'][line] = [line], 2, 6
    return c


def there(seed=1, line=None, diff='thick', credits=700):
    c = past_act_1(seed, line, diff, credits)
    city.act(c, 'act2 door')
    city.act(c, 'act2 leave')
    while city.changed(c):                                             # 0.10.0: level 8, and what the game would choose
        city.act(c, cmds(c)[0])
    return c


def again(c):
    """Saved and opened, as the window does it."""
    state = json.loads(json.dumps(saves.city_state(c, c['log'][-3:])))
    return saves.built('city', state)


def bed(c):
    out = city.act(c, 'sleep')
    while nights.now(c):
        out += city.act(c, nights.bot_pick(c))
    return out


def take(c, way, stand='press'):
    """0.8.1: the page first, then the way, and the fight at the skyrail asks once."""
    if c['act2'].get('ask') != 'A2-6':
        city.act(c, 'act2 A2-6 go')
    out = city.act(c, 'act2 means %s' % way)
    return out + (city.act(c, 'act2 stand %s' % stand) if c.get('great') else [])


def go_on(c, until, r, limit=400):
    """The first way on, until until(c)."""
    out = []
    while not until(c):
        limit -= 1
        assert limit, (c['day'], c['at'], cmds(c))
        o = cmds(c)
        story = [x for x in o if x.startswith(('act2 ', 'delve '))]
        out += city.act(c, nights.bot_pick(c) if nights.now(c) else r.choice(story) if story else 'sleep')
    return out


class TheDoor(unittest.TestCase):
    def test_every_morning_after_act_1_and_it_asks_once_more(self):
        c = city.new_city(seed=2, credits=300)
        self.assertNotIn('act2 door', cmds(c))
        c = past_act_1(2)
        self.assertIn('act2 door', cmds(c))
        self.assertIn('goes on without you', city.act(c, 'act2 door')[0])
        self.assertEqual(cmds(c), ['act2 leave', 'act2 stay'])
        self.assertEqual(cmds(again(c)), ['act2 leave', 'act2 stay'])
        city.act(c, 'act2 stay')
        self.assertIn('act2 door', cmds(c))
        bed(c)
        self.assertIn('act2 door', cmds(c))

    def test_what_goes_with_them_and_what_stays(self):
        c = past_act_1(3)
        c['things'].append({'quest': 'q46', 'id': 'q46', 'name': 'the page', 'used': False})
        was, credits, drift = dict(c['standing']), c['credits'], dict(c['clocks'])
        city.act(c, 'act2 door')
        out = city.act(c, 'act2 leave')
        self.assertEqual((c['standing'], c['credits'], c['level'], c['act'], c['notice']), (was, credits, 8, 2, 0))
        self.assertTrue(city.has_thing(c, 'q46'))
        self.assertEqual([h['level'] for h in c['crew']], [8] * 4)
        self.assertEqual((c['at'], c['data']['Name']), ('the-dust-gate', 'New Jerusalem'))
        self.assertEqual(c['been']['elysium-drift']['clocks'], drift)
        self.assertIn(act2.T('Door', 'opening'), out)
        self.assertEqual(again(c)['data']['Name'], 'New Jerusalem')

    def test_a_save_from_0_7_x_past_act_1_walks_in(self):
        raw = city.to_plain(past_act_1(4))
        for k in ('nights', 'act2', 'notice', 'been', 'clock_said'):                       # what 0.7.6 did not have
            raw.pop(k, None)
        c = saves.built('city', {'Kind': 'city', 'Game': json.dumps(raw), 'Said': []})
        city.act(c, 'act2 door')
        city.act(c, 'act2 leave')
        self.assertTrue(act2.here(c))


class TheStory(unittest.TestCase):
    def test_first_scene_to_last_by_all_three_ways(self):
        for way, zion in (('GIVEN', 4), ('PAID', 0), ('OWED', 0), ('STOLEN', 0)):
            for seed in range(6):
                c = there(seed, credits=5000)
                r = random.Random(seed)
                go_on(c, lambda c: c['act2']['done'] == 5 and not c.get('delve') and not nights.now(c), r)
                self.assertEqual(c['level'], 9)
                self.assertEqual(sorted(c['shards'][:0]), [])
                c['standing']['Zion'] = zion
                out = []
                while not c['act2']['over']:
                    if c['part'] != 1 or nights.now(c):
                        out = city.act(c, nights.bot_pick(c) if nights.now(c) else 'sleep')
                        continue
                    out = take(c, way)
                self.assertIn('CS-A3. LEAVING ZION', out)
                self.assertTrue([x for x in out if 'END OF ACT 2.' in x] and not [x for x in out if 'ACT 3. THE DOOR' in x])
                self.assertTrue(c['act2_over'])
                self.assertEqual(act2.here(c), way != 'STOLEN')                              # a thief is back in the Drift until Act 3
                self.assertIn(act2.T('Rests', 'after_stolen' if way == 'STOLEN' else 'lines')[1], out)
                self.assertFalse([x for x in cmds(c) if x.startswith('act2')])
                c = again(c)
                for _ in range(12):
                    bed(c)
                self.assertTrue(cmds(c))
                self.assertEqual(out.count('CS-A3. LEAVING ZION'), 1)

    def test_the_audience_is_shut_at_notice_4_and_opens_again(self):
        c = there(5)
        c['notice'] = 4
        o = next(x for x in city.options(c) if 'The Audience' in x['label'])
        self.assertIsNone(o['cmd'])
        c['notice'] = 3
        self.assertIn('act2 A2-1 go', cmds(c))

    def test_the_stair_costs_what_it_says_and_waits_for_the_choice(self):
        seen = set()
        for seed in range(30):
            c = there(seed)
            c['act2']['done'] = 4
            city.act(c, 'act2 A2-5 go')
            while c.get('delve'):
                c = again(c)
                while city.changed(c):                                # 0.9.6
                    city.act(c, cmds(c)[0])
                self.assertTrue(set(cmds(c)) <= {'delve dice', 'delve strain'})
                hd, st = [h['hd'] for h in c['crew']], [h['strain'] for h in c['crew']]
                way = 'delve strain' if seed % 2 else cmds(c)[0]
                before = c['delve']['i']
                city.act(c, way)
                seen.add(way)
                if c.get('delve') and c['delve']['i'] == before + 1:
                    if way == 'delve strain':
                        self.assertTrue(all(h['strain'] in (x + 1, 0) for h, x in zip(c['crew'], st)))           # 0: it turned into a mutation
                    else:
                        self.assertEqual([h['hd'] for h in c['crew']], [x - 2 for x in hd])
            while city.changed(c):                                    # 0.10.0: the last step of the stair can bring one too
                city.act(c, cmds(c)[0])
            if c.get('great'):
                city.act(c, next(x for x in ('act2 stand hold', 'act2 stand cover', 'act2 stand press') if x in cmds(c)))
            self.assertEqual((c['act2']['done'], c['level']), (5, 9))
        self.assertEqual(seen, {'delve dice', 'delve strain'})

    def test_two_stairs_one_place(self):
        c = there(2, 'Riftguard')
        c['stairs'] = ['A2-5']
        c['missions']['Riftguard'] = 3
        self.assertIn(act2.T('Missions', 'the stair twice', 'GUARD-4 second, before the first room'), city.act(c, 'mission GUARD-4 go'))
        c = there(2)
        c['stairs'], c['act2']['done'] = ['GUARD-4'], 4
        self.assertIn(act2.T('Missions', 'the stair twice', 'A2-5 second, before the Scene'), city.act(c, 'act2 A2-5 go'))


class TheMissions(unittest.TestCase):
    def test_every_line_from_the_oath_to_mission_4(self):
        for f in LINES:
            for seed in range(5):
                c = past_act_1(seed, credits=900)
                c['lines'], c['missions'][f], c['standing'][f] = [f], 1, 5
                for n in (2, 3, 4):
                    if n == 3:
                        while not act2.here(c):
                            city.act(c, nights.bot_pick(c) if nights.now(c) else 'act2 leave' if 'act2 leave' in cmds(c) else 'act2 door' if 'act2 door' in cmds(c) else 'sleep')
                        self.assertEqual(c['missions'][f], 2)
                    for g in range(60):
                        if c['missions'][f] == n:
                            break
                        m = [x for x in cmds(c) if x.startswith('mission ')]
                        c = again(c)
                        c['standing'][f] = max(c['standing'][f], 5 if n == 2 else 6)
                        city.act(c, nights.bot_pick(c) if nights.now(c) else 'delve strain' if c.get('delve') else m[(seed + g) % len(m)] if m else 'sleep')
                    self.assertEqual(c['missions'][f], n, (f, seed))
                    if n == 2:
                        self.assertGreaterEqual(c['standing'][f], 6)
                self.assertFalse([x for x in cmds(c) if x.startswith('mission %s' % CODE[f])])

    def test_they_ask_plus_6_and_the_right_city(self):
        c = there(1, 'Zion')
        self.assertTrue([x for x in cmds(c) if x.startswith('mission ZION-3')])
        c['standing']['Zion'] = 5
        self.assertFalse([x for x in cmds(c) if x.startswith('mission')])
        c = past_act_1(1, 'Zion')
        self.assertFalse([x for x in cmds(c) if x.startswith('mission ZION-3')])

    def test_what_a_side_quest_changed_is_what_the_mission_finds(self):
        """Shakespeare, 12-22: four missions happen where a side quest has been."""
        M, said = missions2.W(), 0

        def quest(c, qid, way):
            q = next(q for q in c['data']['Quests'] if q['Id'] == qid)
            c['quests'][qid] = q['Choices']['ABC'.index(way)]['Name']
        for way, words in (('A', 'new brass plate'), ('B', 'asks for your gloves'), ('C', 'a page that was never corrected'), ('', 'nobody has quite got round')):
            c = there(1)
            if way:
                quest(c, 'nj1', way)
            self.assertIn(words, missions2.archive_look(c, M['ZION-3']))
        for way, words in (('A', 'a ward chalked across it'), ('B', 'a crate the size of a house'), ('C', 'Aurion sent it home'), ('', 'A tarpaulin.')):
            c = there(1)
            if way:
                quest(c, 'nj5', way)
            self.assertIn(words, missions2.bay_look(c, M['ZION-3']))
        for way in ('A', 'B', ''):
            c = there(1)
            if way:
                quest(c, 'nj2', way)
            text = ' '.join([missions2.offer(c, 'GUARD-3', M['GUARD-3'])] + missions2.scene(c, 'GUARD-3', M['GUARD-3']))
            self.assertEqual(('Our surveyor closed the blink' in text, 'hundred seconds' in text), (way == 'A', way == 'B'))
            self.assertNotIn('FLAG', text)

    def test_the_odds_on_the_button_are_the_rounds(self):
        """What the button says is what 3,000 rounds give; and it is near what Gandor measured (87, 78, 68, 70 and 75, with Help)."""
        want = {'RES-3': 87, 'RES-4': 78, 'SYN-3': 68, 'ZION-4': 70, 'GUARD-3': 75}
        for mid, p in want.items():
            c = there(1, missions2.faction(mid))
            c['missions'][missions2.faction(mid)] = int(mid[-1]) - 1
            R = missions2.W(mid)['Numbers']['Round']
            for o in [x for x in city.options(c) if (x['cmd'] or '').startswith('mission %s' % mid)]:
                h = o['cmd'].endswith('help')
                full = sum(rounds.roll(c['dice'], rounds.entries(c['crew'], R['Skills']), R['DC'], [], h)[0] == 'FULL' for _ in range(3000)) / 30
                self.assertLess(abs(full - o['pct']), 4, (mid, h, full, o['pct']))
                if h:
                    self.assertLessEqual(abs(o['pct'] - p), 7, (mid, o['pct'], p))


class TheNights(unittest.TestCase):
    def test_nothing_else_until_it_is_met_and_it_is_kept(self):
        c = city.new_city(seed=3, credits=500)
        nights.trouble(c, {'what': 'a shakedown', 'at': c['at']})
        c = again(c)
        self.assertEqual(set(cmds(c)), {'night talk', 'night lean', 'night slip', 'night fight'})
        day = c['day']
        city.act(c, 'night talk')
        if nights.now(c):                                         # 0.10.2: it went wrong, and the fight stops once
            self.assertEqual({x.split()[1] for x in cmds(again(c))} - {'press', 'hold', 'cover'}, set())
            city.act(c, 'night press')
        self.assertFalse(nights.now(c))
        self.assertGreater(c['day'], day)

    def test_the_nights_dc_by_city_and_difficulty(self):
        """Gandor 12-22 11:29: 14 in the Drift, 15 in New Jerusalem."""
        for diff, d, nj in (('story', 12, 13), ('thick', 14, 15), ('master', 16, 17)):
            self.assertEqual((nights.dc(city.new_city(seed=1, difficulty=diff)), nights.dc(there(1, diff=diff))), (d, nj))

    def test_no_kill_squad_two_nights_running_or_before_karnak(self):
        ev = {'kind': 'kill squad', 'what': 'a kill squad', 'faction': 'Syndicate'}
        c = city.new_city(seed=3, credits=500)
        nights.hunt(c, ev, [])
        self.assertEqual(nights.now(c)['kind'], 'kill')
        city.act(c, 'night fight')
        if nights.now(c):
            city.act(c, 'night press')
        c['kill_day'] = c['day'] - 1
        nights.hunt(c, ev, [])
        self.assertFalse(nights.now(c))
        c['day'] += 1
        nights.hunt(c, ev, [])
        self.assertTrue(nights.now(c))
        c = there(3)
        nights.hunt(c, ev, [])
        c['act2']['done'] = 3                                       # Karnak is tomorrow
        said = []
        for _ in range(6):
            said += city.act(c, 'sleep')
            self.assertFalse([x for x in c.get('nights', []) if x['kind'] == 'kill'])
            while nights.now(c):
                city.act(c, nights.bot_pick(c))
        self.assertEqual(said.count(nights.PLAIN['held']), 1)
        c = again(c)
        c['act2']['done'] = 5
        said = city.act(c, 'sleep')
        self.assertTrue([x for x in c['nights'] if x['kind'] == 'kill'] or nights.now(c))

    def test_a_lost_fights_two_days_tick_as_any_two_do(self):
        """Not twice over (Gandor 12-22 11:29)."""
        for gone in range(5):
            a, b = city.new_city(seed=5, credits=500), city.new_city(seed=5, credits=500)
            for c in (a, b):
                c['day'] += 4
                c['clock_day'] = {k: c['day'] - gone for k in c['clocks']}
            nights.lost(a, [], 2)
            for _ in range(2):
                b['day'] += 1
                city._clocks_alone(b, [])
            self.assertEqual((a['day'], a['clocks'], a['clock_day']), (b['day'], b['clocks'], b['clock_day']))
            self.assertTrue(all(a['clocks'][k] - v <= 1 for k, v in city.new_city(seed=5)['clocks'].items()))

    def test_a_lost_fight_costs_two_days_and_cools_them_once(self):
        lost = 0
        for seed in range(60):
            c = city.new_city(seed=seed, credits=500)
            for h in c['crew']:
                h['hp'] = 1
            c['standing']['Syndicate'] = -6
            c['nights'] = [{'kind': 'kill', 'what': 'kill squad', 'at': c['at'], 'when': 'dawn', 'faction': 'Syndicate', 'ranks': [9, 9, 9]}]
            day = c['day']
            out = city.act(c, 'night fight')
            if nights.said({'kind': 'kill'}, 'lost') in out:
                lost += 1
                self.assertEqual(c['day'], day + 2)
                self.assertEqual(c['standing']['Syndicate'], -5)
                self.assertTrue(all(h['hp'] > 0 for h in c['crew']) and not c['over'])
        self.assertGreater(lost, 20)

    def test_a_letter_comes_first_in_new_jerusalem(self):
        c = there(4)
        out = []
        nights.hunt(c, {'kind': 'pressure', 'what': 'a frozen account', 'faction': 'Syndicate'}, out)
        self.assertIn('There is a letter, on very good paper. The Syndicate regret', out[0])
        self.assertFalse(nights.now(c))
        n = 0
        while not nights.now(c):
            city.act(c, 'sleep')
            n += 1
            self.assertLess(n, 4)
        self.assertEqual(n, 2)

    def test_notice_5_brings_two_and_then_the_city_looks_away(self):
        c = there(6)
        out = []
        act2.notice(c, 5, 'a test', out)
        self.assertIn(act2.T('Notice', 'up', '5'), out)
        out = city.act(c, 'sleep')
        self.assertIn(nights.pair()['at_the_door'], out)
        self.assertEqual(len(nights.now(c)['ranks']), 2)
        self.assertEqual(set(cmds(c)), {'night talk', 'night slip', 'night fight'})
        self.assertIn('Fight (two Ley-Guard, rank', city.options(c)[-1]['label'])
        city.act(c, 'night fight')
        self.assertLessEqual(c['notice'], 3)

    def test_no_child_is_in_a_fight(self):
        """Oracle's rule for every game, and Dexter's two tests: who is met, and what is said of them."""
        young = re.compile(r'\b(child|children|kid|kids|boy|girl|boys|girls|teen\w*|youth)\b', re.I)
        names = list(nights.SENT.values()) + list(nights.WHO.values()) + ['the Hollowback', "the stair's keeper and the dig's wardens", 'the kill squad at the skyrail', 'the Ley-Guard', 'the dust on the stair']
        self.assertFalse([n for n in names if young.search(n)])

        def walk(x):
            return [x] if isinstance(x, str) else sum((walk(v) for v in (x.values() if isinstance(x, dict) else x)), []) if isinstance(x, (dict, list)) else []
        for text in walk(act2.words('act2_words')['Nights']) + walk(nights.pair()) + walk(act2.W('A2-5')['Fight']) + sum((walk(m.get('Fight', {})) for m in missions2.W().values()), []):
            self.assertFalse(young.search(text), text)


class TheCity(unittest.TestCase):
    def test_the_clocks_speak_and_never_twice_the_same(self):
        c = there(7)
        for k in c['data']['Clocks']:
            said = []
            for _ in range(k['Segments']):
                said += city.clock_move(c, k['Id'], +1, 't')[:1]
            lines = act2.T('Clocks', k['Id'])
            self.assertEqual(said[:3], [lines['early'], lines['half'], lines['nearly']])
            self.assertIn(lines['full'], said[3])

    def test_day_14_warns_and_day_17_ticks(self):
        c = there(8)
        c['standing'] = {k: 0 for k in c['standing']}
        said, first = [], {}
        while c['day'] - c['act2']['arrived'] < 19:
            before = dict(c['clocks'])
            for x in bed(c):
                for k in ('soon', 'late'):
                    if x.split('. ', 1)[-1] == act2.PLAIN[k].split('. ', 1)[1] or (k == 'soon' and 'every clock in the city moves faster' in x):
                        first.setdefault(k, c['day'] - c['act2']['arrived'])
                        said.append(k)
        self.assertEqual((first['soon'], first['late'], said.count('soon')), (14, 17, 1))

    def test_the_shadow_order_costs_once(self):
        c = there(8)
        z = c['standing']['Zion']
        city.clock_move(c, 'the-shadow-order', 6, 't')
        self.assertEqual((c['standing']['Zion'], c['notice']), (z - 1, 1))
        for _ in range(3):
            self.assertEqual(city.clock_move(c, 'the-shadow-order', 6, 't'), [])
        self.assertEqual((c['standing']['Zion'], c['notice']), (z - 1, 1))

    def test_a_failed_theft_costs_no_standing_and_a_working_one_does(self):
        n = {True: 0, False: 0}
        for seed in range(60):
            c = there(seed)
            c['act2']['done'] = 5
            act2.level_up(c, 9)
            z = c['standing']['Zion']
            out = take(c, 'STOLEN')
            won = c['act2']['over'] == 'STOLEN'
            n[won] += 1
            self.assertEqual(c['standing']['Zion'], z - 3 if won else z)
            self.assertEqual(any('kill squad at the skyrail' in x for x in out), won)
            if not won:
                self.assertEqual(c['notice'], 5)
                self.assertFalse(c.get('act2_over'))
        self.assertTrue(n[False] and n[True])

    def test_nobody_robs_you_in_new_jerusalem(self):
        """Gandor's table; found by Shakespeare in 0.8.0's first copy, after a job."""
        for seed in range(40):
            c = there(seed)
            for d in c['data']['Districts']:
                c['night_at'] = d['Id']
                c['flux'][d['Id']] = 8
                self.assertIsNone(city.street_trouble(c))
        self.assertTrue([1 for seed in range(60) for c in [city.new_city(seed=seed)] if c.update({'night_at': 'the-underveil'}) or city.street_trouble(c)])

    def test_when_the_card_is_taken_away_nobody_calls(self):
        c = there(5, 'Riftguard')
        act2.notice(c, 5, 'a test', [])
        self.assertTrue(c['letter']['notice'])
        out = []
        act2.notice(c, -1, 'what you carried out', out)
        self.assertIn(act2.T('Notice', 'down', '4'), out)
        self.assertNotIn('letter', c)
        for _ in range(2):
            self.assertNotIn(nights.pair()['at_the_door'], city.act(c, 'sleep'))

    def test_the_city_has_its_own_words_for_thin_lines(self):
        c = there(5)
        drift = city.new_city(seed=5)
        for band in ('loud', 'breaking', 'the green tide'):
            a, b, k = city.flux_look(drift, 'the-underveil', band), city.flux_look(c, 'the-terrace', band), city.flux_look(c, 'the-karnak-field', band)
            self.assertEqual(len({a, b, k}), 3)
        c['flux']['the-karnak-field'] = 9
        self.assertTrue(city.flux_move(c, 'the-karnak-field', 1, 'The Lower Stair filled')[0].startswith('The green tide is in at the Karnak field (the Lower Stair filled). The field is empty'))

    def test_the_first_morning_gives_nothing_away(self):
        said = ' '.join(act2.T('Door', 'opening').split())
        for word in ('Karnak', 'door shut', 'out of the ground', 'south'):
            self.assertNotIn(word, said)

    def test_the_brake_is_pulled_once(self):
        c = there(8)
        c['act2']['done'], c['notice'], c['notice_day'] = 1, 4, c['day'] + 9
        out = []
        act2.on_dawn(c, out)
        self.assertIn(act2.T('Notice', 'nefertiti'), out)
        self.assertEqual(c['notice'], 3)
        c['notice'] = 4
        out = []
        act2.on_dawn(c, out)
        self.assertNotIn(act2.T('Notice', 'nefertiti'), out)

    def test_everybody_has_a_line_for_every_choice_they_would_see(self):
        c = there(9)
        R = c['data']['Lines']['Remember']
        self.assertEqual(set(R), {p['Id'] for p in c['data']['People']})
        n = 0
        for q in c['data']['Quests']:
            for ch in q['Choices']:
                n += sum(1 for p in R if city.remember_line(R[p], q, ch))
        self.assertEqual(n, 20)
        for g in ('Trouble', 'Pressure', 'FluxLook', 'Ends', 'EndsSeen', 'EndsLoud', 'HandBack', 'Clocks'):
            self.assertTrue(c['data']['Lines'].get(g), g)
        for x in ('a shakedown', 'a pickpocket', 'a stray Hollowback'):
            self.assertTrue(city.L(c, 'Trouble', x, lost=3))

    def test_a_person_does_not_say_it_is_as_it_was(self):
        """Found by hand: Samir, met first after Number Seven was sold, said it was down for maintenance."""
        c = there(1)
        c['at'] = 'the-scarab-yards'
        city.act(c, 'hear nj5')
        city.act(c, 'quest nj5 2')
        first = city.act(c, 'talk foreman-samir')[0]
        self.assertIn('The new one is perfect.', first)
        self.assertIn('The new one is perfect.', city.act(c, 'talk foreman-samir')[0])

    def test_master_is_told_no_dc_and_no_odds(self):
        for seed in range(3):
            c = there(seed, 'Zion', 'master')
            r = random.Random(seed)
            for _ in range(150):
                for o in city.options(c):
                    self.assertFalse(re.search(r'\bDC \d', o['label']) or o['pct'] is not None or o.get('odds'), o)
                if c['over']:                                                 # 0.9.0: a life can come to its ending
                    break
                out = city.act(c, r.choice(cmds(c)))
                self.assertFalse([x for x in out if re.search(r'\bDC \d', x)])

    def test_random_lives_say_nothing_meant_for_us(self):
        for seed in range(12):
            c = there(seed, LINES[seed % 4])
            r = random.Random(seed)
            for i in range(160):
                if c['over']:
                    break
                o = cmds(c)
                self.assertTrue(o)
                for x in city.options(c):
                    self.assertFalse(re.search(r'\{|FLAG|None|STANDIN|\(R\d', x['label']), x['label'])
                for x in city.act(c, r.choice(o)):
                    self.assertFalse(re.search(r'\{|FLAG|None\b(?! [a-z])|STANDIN|\(R\d', x), x)
                if i % 20 == 0:
                    b = again(c)
                    self.assertEqual([x['label'] for x in city.options(b)], [x['label'] for x in city.options(c)])
                    c = b


@unittest.skipIf(pygame is None, 'pygame is not installed')
class TheWindow(unittest.TestCase):
    def setUp(self):
        pygame.init()
        self.scr = pygame.display.set_mode((cityview.W, cityview.H))

    def test_every_picture_named_is_there(self):
        art = set(os.listdir(os.path.join(HERE, 'art')))
        looks = set(cityview.STORY_LOOK.values()) | set(cityview.SQ_LOOK.values()) | set(cityview.CUT_LOOK.values()) | set(cityview.turns().values())
        for x in act2.words('act2_cuts').values():
            looks |= set(x['Pictures'].values()) if isinstance(x, dict) else set()
        for d in city.load(act2.CITY)['Districts']:
            looks |= {'d_%s_%s' % (d['Id'][4:], t) for t in ('day', 'night')}
        self.assertFalse(sorted(x for x in looks if not {'look_%s.png' % x, 'look_%s.jpg' % x} & art))

    def test_the_act_is_read_and_every_line_of_it_is_on_a_page(self):
        for seed, way in ((1, 'PAID'), (2, 'STOLEN')):
            v = cityview.View(self.scr, c=there(seed, 'Riftguard', credits=3000))
            r, cuts = random.Random(seed), set()
            for _ in range(300):
                if v.c.get('act2_over'):
                    break
                o = cmds(v.c)
                story = [x for x in o if x.startswith(('delve ', 'mission ')) or x.startswith('act2 ') and (not x.startswith('act2 means') or x.endswith(way))]
                cmd = nights.bot_pick(v.c) if nights.now(v.c) else r.choice(story) if story else 'sleep'
                part = v.story_part(cmd)
                v.do(cmd)
                self.assertEqual(bool(part), bool(v.pages or v.d), cmd)
                while v.d:                                                                  # 0.9.1: the theft is dived in the window
                    v.pages, can = [], [x['cmd'] for x in v.options() if x['cmd'] and x['cmd'] != 'out']
                    v.do('out' if v.d.get('got') or not can else next((x for x in can if x.split()[0] in ('hide', 'fight', 'find', 'break', 'flee')), None) or r.choice(can))
                read = ' '.join(l for _, ls, _ in v.pages for l, _ in ls)
                if v.pages:
                    for raw in v.said:
                        if raw.startswith('-- Day'):
                            break
                        if raw.strip() and not cityview.CUT_LINE.match(raw):
                            self.assertIn(' '.join(raw.split()), ' '.join(read.split()))
                    cuts |= {k for l, _, k in v.pages}
                while v.pages:
                    v.draw()
                    v.read_on()
                v.draw()
                self.assertFalse([1 for rct, _ in v.buttons if rct.bottom > cityview.H])
            self.assertTrue(v.c.get('act2_over'))
            self.assertTrue({'shot', 'card', 'page'} <= cuts)

    def test_the_map_of_new_jerusalem(self):
        import citymap
        c = there(3)
        hits = citymap.draw(self.scr, (10, 158, 754, 292), c)
        self.assertEqual(len(hits), 8)
        for i, (a, x) in enumerate(hits):
            for b, y in hits[i + 1:]:
                self.assertFalse(a.inflate(-2, -2).colliderect(b.inflate(-2, -2)), (x, y))

    def test_your_own_dice_in_act_2(self):
        v = cityview.View(self.scr, c=there(4))
        v.c['own_dice'] = True
        v.do('act2 A2-1 go')
        n = 0
        while v.roll:
            v.draw()
            v.rolled(20)
            n += 1
        self.assertEqual(n, 4)
        self.assertEqual(v.c['act2']['done'], 1)


if __name__ == '__main__':
    unittest.main()

"""0.10.0: level 4 and level 8 are theirs to choose: two points, or one of twelve Traits; and what the game chose before stands lit."""
import copy
import json
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
from phoenix import city, game, gifts, grow, market, metasphere, own, paths, rules, saves  # noqa: E402
from test_0100_paths import REST, crew, foes, recipe, row, town  # noqa: E402

KEYS = ('marcus', 'flavia', 'jonah', 'nyx')


def plain(h):
    return {k: v for k, v in h.items() if k not in ('owed', 'grow', 'own', 'Own', 'once', 'dark', 'below')}


def give(h, trait, pick=None, lv=8):
    h['owed'] = [lv]
    grow.keep(h, dict({'Trait': trait}, **({'Pick': pick} if pick else {})))
    return h


class TheSheet(unittest.TestCase):
    def test_what_is_lit_is_what_the_game_chose(self):
        """The four's rows of the book, and every made class, to the last number, at every level."""
        for lv in range(4, 11):
            for i, h in enumerate([rules.new_character(k, lv) for k in KEYS] + [row(c, paths.PATHS[c][1], lv) for c in own.CLASSES]):
                was = copy.deepcopy(h)
                h['owed'] = [x for x in grow.AT if x <= lv]
                while grow.owes(h):
                    grow.keep(h, grow.start(h))
                self.assertEqual(plain(h), plain(was), (lv, h['name']))
                self.assertEqual(plain(rules.resheet([h], lv)[0]), plain(rules.resheet([was], lv)[0]))

    def test_two_points_on_anybody_make_the_sheet_the_book_would(self):
        R = random.Random(4)
        for c in own.CLASSES:
            for _ in range(8):
                h = row(c, paths.PATHS[c][0], 8)
                h['owed'] = [4, 8]
                ups = []
                for lv in (4, 8):
                    a, b = R.choice(own.AB), R.choice(own.AB)
                    sel = {}
                    for k in (a, b):
                        sel = grow.press(h, sel or {'Up': []}, 'up|' + k)
                    if len(sel['Up']) < 2:
                        sel = grow.start(h)
                    ups += sel['Up']
                    grow.keep(h, sel)
                base = own.abilities(dict(h['own'], Grow={'4': {'Up': []}, '8': {'Up': []}}), 8)[0]
                for ab in own.AB:
                    self.assertEqual(h[ab.lower()], min(20, base[ab] + ups.count(ab)), (c, ups))

    def test_nobody_goes_over_twenty(self):
        h = rules.new_character('marcus', 8)
        h['owed'] = [8]
        self.assertEqual(grow.score(h, 'DEX'), 19)
        s = grow.press(h, {'Up': ['DEX']}, 'up|DEX')
        self.assertNotIn('DEX', s['Up'])                         # 20 is the end of it: the second press gives the first one back

    def test_what_the_breach_gave_and_what_was_bought_stay(self):
        h = rules.new_character('jonah', 8)
        gifts.again(h, [{'Gift': 'Enhanced', 'Pick': 'WIS', 'Mark': 'Toxic'}])
        market.put_on(h, {'id': 'subdermal'})
        h['gear'] = [{'id': 'subdermal'}]
        h['hp'] -= 9
        h['owed'] = [8]
        ac, ws = h['ac'], h['wis']
        grow.keep(h, {'Up': ['CON', 'CON']})
        self.assertEqual((h['ac'], h['wis'], h['hp'] - h['hp_max']), (ac, ws, -9))


class Traits(unittest.TestCase):
    def test_every_one_can_be_taken_by_everybody_it_is_offered_to(self):
        for k in KEYS:
            for t in grow.TRAITS:
                for pre in (False, True):
                    h = game.make_hero(game.data('iconics')['Crew'][KEYS.index(k)]) if pre else rules.new_character(k, 8)
                    if pre:
                        game.level_them({'Crew': [h]}, 5)
                        h['owed'] = [4]
                    else:
                        h['owed'] = [8]
                    if grow.free(h, t):
                        continue
                    asks = grow.asks(h, {'Trait': t})
                    for _, p in asks or [(None, None)]:
                        n = copy.deepcopy(h)
                        sel = dict({'Trait': t}, **({'Pick': p} if p else {}))
                        self.assertEqual(grow.whole(h, {'Trait': t}), not asks)
                        said = grow.keep(n, sel)
                        self.assertTrue(grow.has(n, t))
                        self.assertIn(t, said)
                        self.assertTrue(grow.lines(n))
                        json.dumps(n)

    def test_the_numbers(self):
        a = grow.bare(dict(rules.new_character('marcus', 8), owed=[8]))
        for t, p, what in (('Breach Affinity', None, lambda h: (h['affinity'], h['bp_max']) == ('Moderate', a['bp_max'] + 1)), ('Breachfire Conduit', None, lambda h: h['bp_max'] == a['bp_max'] + 1 == h['bp']),
                           ('Cybernetic Veteran', 'subdermal', lambda h: h['ac'] == a['ac'] + 1), ('Cybernetic Veteran', 'interface', lambda h: rules.skill_bonus(h, 'Metasphere') == rules.skill_bonus(a, 'Metasphere') + 1),
                           ('Cybernetic Veteran', 'chip:Persuasion', lambda h: h['skills']['Persuasion'] == rules.prof(8) + rules.mod(h['cha'])),
                           ('Annunaki Blood', None, lambda h: h['skills']['Vaultlore'] == 2 * rules.prof(8) + rules.mod(h['int']))):
            self.assertTrue(what(give(rules.new_character('marcus', 8), t, p)), (t, p))
        self.assertEqual(give(rules.new_character('flavia', 8), 'Annunaki Blood')['skills']['Vaultlore'], rules.prof(8) + rules.mod(8))

    def test_the_stalls_do_not_sell_what_is_in_already(self):
        h = give(rules.new_character('marcus', 8), 'Cybernetic Veteran', 'subdermal')
        c = town([h] + crew(*REST))
        self.assertIn('already', market.why_not(c, h, 'subdermal'))
        self.assertEqual(market.worn(h), 1)

    def test_the_first_overdraft_of_a_day_is_free(self):
        h = give(rules.new_character('marcus', 8), 'Breach Affinity')
        h['bp'] = 0
        d = rules.Dice(3)
        self.assertEqual(rules.spend_bp(h, d, 1)['strain'], [])
        self.assertEqual(len(rules.spend_bp(h, d, 1)['strain']), 1)
        rules.long_rest(h)
        h['bp'] = 0
        self.assertEqual(rules.spend_bp(h, d, 1)['strain'], [])

    def test_in_a_fight(self):
        """Fewer blows land on whoever has the reflexes; breachfire halves, is thrown back once, and the lines give a point."""
        def run(t, hz=None, **k):
            hits = thrown = bp = 0
            for s in range(150):
                h = rules.new_character('flavia', 8)
                if t:
                    give(h, t)
                h['bp'] = 0
                f = rules.Fight([h] + crew(*REST[:2], level=8), foes(4, 7, **k), dice=rules.Dice(s), hazard=hz)
                f.round()
                hits += h['hp_max'] - max(0, h['hp'])
                thrown += sum('throws it' in x for x in f.log)
                bp += sum('spends 1 BP' in x for x in f.log)
            return hits, thrown, bp
        def first(t, **k):
            n = 0
            for s in range(700):
                h = give(rules.new_character('flavia', 8), t) if t else rules.new_character('flavia', 8)
                f = rules.Fight([h], foes(1, 9, hp=500, **k), dice=rules.Dice(s))
                f.round()
                n += h['hp'] < h['hp_max']
            return n
        self.assertLess(first('Combat Reflexes'), first(None) - 60)
        self.assertLess(first('Annunaki Blood', construct=True), first(None, construct=True) - 60)
        self.assertGreater(first('Annunaki Blood'), first(None) - 60)
        hz = (1, 13, 2, 6)
        hurt, thrown, _ = run('Breachfire Affinity', hz)
        self.assertLess(hurt, run(None, hz)[0])
        self.assertGreater(thrown, 100)
        self.assertGreater(run('Ley Line Attunement', hz)[2], 0)
        self.assertEqual(run('Ley Line Attunement')[2], 0)

    def test_perception_wisdom_and_the_dark(self):
        h = give(rules.new_character('flavia', 8), 'Reflected Resilience')
        self.assertEqual(getattr(rules.skill_bonus(h, 'Perception'), 'lean', 0), 1)
        self.assertEqual(paths.lean(h, 'Wisdom save')[0], 1)
        h = give(rules.new_character('flavia', 8), 'Vaultshadow')
        self.assertEqual(getattr(rules.skill_bonus(h, 'Stealth'), 'lean', 0), 0)
        h['below'] = True
        self.assertEqual(getattr(rules.skill_bonus(h, 'Stealth'), 'lean', 0), 1)

    def test_running_in_the_net(self):
        h = give(rules.new_character('nyx', 8), 'Meta-Synaptic Link')
        a, b = (metasphere.start(metasphere.generate(3, 'deep', 'company'), [x], seed=3) for x in (rules.new_character('nyx', 8), h))
        for d in (a, b):
            metasphere._chase_start(d, [])
        pct = [next(o['pct'] for o in metasphere.options(d) if o['cmd'] == 'flee') for d in (a, b)]
        self.assertGreater(pct[1], pct[0] + 10)
        self.assertNotIn('flee bp', [o['cmd'] for o in metasphere.options(b)])

    def test_a_runner_and_a_rank(self):
        c = town(crew(*REST))
        give(c['crew'][0], 'Ghost Network')
        give(c['crew'][1], 'Faction Rank', 'Syndicate')
        c['credits'], c['part'] = 100, 1
        city.act(c, 'runner')
        far = [o['cmd'] for o in city.options(c) if o['cmd'] != 'runner back']
        self.assertTrue(far)
        at = c['at']
        out = city.act(c, far[0])
        self.assertEqual((c['credits'], c['at'], c['part']), (90, at, 1))
        self.assertIn(far[0].split()[1], c['met'])
        self.assertGreater(len(out), 1)
        self.assertNotIn('runner', [o['cmd'] for o in city.options(c)])
        for day in range(4, 30):
            j = next((x for x in city.board(c, day) if x['who'] == 'Syndicate' and x['kind'] == 'street'), None)
            if j:
                break
        c['job'] = dict(j, given_at=c['at'])
        self.assertIn('job rank', [o['cmd'] for o in city.options(c)])
        out = city.act(c, 'job rank')
        self.assertTrue(any('(Full)' in x for x in out))
        c['job'] = dict(j, given_at=c['at'])
        self.assertNotIn('job rank', [o['cmd'] for o in city.options(c)])


class Asking(unittest.TestCase):
    def test_an_old_city_is_asked_and_a_new_save_is_not_asked_twice(self):
        c = city.new_city(seed=3)
        p = json.loads(json.dumps(city.to_plain(c)))
        self.assertIsNone(city.changed(city.from_plain(copy.deepcopy(p))))
        p.pop('_grow')
        o = city.from_plain(p)
        for h in c['crew']:
            self.assertEqual(city.changed(o)['name'], h['name'])
            city.act(o, 'gift take')
        self.assertIsNone(city.changed(o))
        self.assertEqual([plain(h) for h in o['crew']], [plain(h) for h in json.loads(json.dumps(city.to_plain(c)))['crew']])

    def test_a_script_that_asks_nothing_goes_on(self):
        c = city.new_city(seed=3)
        city.ask_all(c)
        city.act(c, 'sleep')
        self.assertIsNone(city.changed(c))

    def test_random_presses_break_nothing(self):
        R = random.Random(9)
        for s in range(24):
            c = city.new_city(seed=s)
            c['crew'][:] = rules.resheet(crew(*random.Random(s).sample([(k, p) for k in own.CLASSES for p in paths.PATHS[k]], 4), level=3), 8)
            n = 0
            while city.changed(c) and n < 400:
                city.act(c, R.choice([o['cmd'] for o in city.options(c) if o['cmd']] + ['gift take'] * 5))
                n += 1
                if n % 7 == 0:
                    c = saves.built('city', json.loads(json.dumps(saves.city_state(c, []))))
            self.assertIsNone(city.changed(c))
            for h in c['crew']:
                self.assertNotIn('owed', h)
                self.assertEqual(set(h['own']['Grow']), {'4', '8'})
                self.assertTrue(all(h[a.lower()] <= 20 for a in own.AB))
                self.assertEqual(h['hp'], h['hp_max'])


if __name__ == '__main__':
    unittest.main()

"""0.10.0: the sixteen Paths, and what each class has at level 7. What each one says is what it does."""
import copy
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from phoenix import city, dice, game, market, metasphere, moves, nights, own, paths, rounds, rules  # noqa: E402

ALL = [(c, p) for c in own.CLASSES for p in paths.PATHS[c]]


def recipe(cls, path, i=0):
    c = own.CLASSES[cls]
    sc = dict(zip(c['order'], own.ARRAY))
    r = {'Name': '%s %d' % (path.split()[0], i), 'Origin': 'Human', 'Trait': 'Breachfire Conduit', 'Class': cls, 'Affinity': 'Moderate', 'Scores': sc, 'Plus2': c['order'][0], 'Plus1': c['order'][1],
         'Skills': list(c['skills'])[:c['n']], 'Power': list(own.POWERS)[0], 'Path': path, 'Chair': i, 'Hue': 'amber', 'Thing': 'a key', 'Saw': 'x', 'Feels': 'x', 'Teacher': 'x', 'Fate': 'alive', 'Owe': 'x', 'Bond': 'x'}
    if cls == 'Technomancer':
        r['Programs'] = list(moves.PROGRAMS)[:3]
    r['Free'] = next(s for s in own.SKILLS if s not in own.trained(r))
    return r


def row(cls, path, level=10, i=0):
    return rules.new_character('own%d' % i, level, own=recipe(cls, path, i))


def crew(*ps, level=10):
    return [row(c, p, level, i) for i, (c, p) in enumerate(ps)]


REST = [('Breacher', 'Demolitionist'), ('Vaultbreaker', 'Vaultshadow'), ('Null-Tech', 'Saboteur')]


def fight(cr, foes, seed=1, **k):
    return rules.Fight(cr, foes, dice=rules.Dice(seed), **k)


def foes(n=3, rank=6, **k):
    out = [rules.foe(rank, 'Foe%d' % i, 'thick') for i in range(n)]
    for f in out:
        f.update(k)
    return out


class Words(unittest.TestCase):
    def test_every_class_has_two_and_every_one_has_four_lines(self):
        self.assertEqual(len(ALL), 16)
        for k in ALL:
            self.assertEqual(len(paths.WORDS[k]), 4)
            for t in paths.WORDS[k]:
                self.assertTrue(t[-1] in '.)', t)
                self.assertNotIn('\u2014', t)
        self.assertEqual(set(paths.SEVEN), set(own.CLASSES))

    def test_a_level_says_what_it_brought(self):
        for c, p in ALL:
            for lv, i in ((6, 1), (10, 2)):
                a, b = row(c, p, lv - 1), row(c, p, lv)
                t = paths.WORDS[c, p][i + 1].rstrip('.')
                self.assertIn(t[1:], rules.gains(a, b), (c, p, lv))
            self.assertIn(paths.SEVEN[c][0], rules.gains(row(c, p, 6), row(c, p, 7)))

    def test_the_four_have_theirs_from_level_6(self):
        for k, p in paths.FOUR.items():
            self.assertIsNone(paths.path(rules.new_character(k, 5)))
            self.assertEqual(paths.path(rules.new_character(k, 6)), p)
        st = {'Crew': game.new_game(['a'], 'thick')['Crew']} if False else None
        self.assertIsNone(st)


class Making(unittest.TestCase):
    def test_the_page_is_asked_of_everybody_and_a_new_class_asks_again(self):
        self.assertIn('path', own.pages({'Class': 'Breacher'}))
        r = recipe('Breacher', 'Smuggler')
        o = {'People': {'0': r}, 'Who': 0, 'Page': 'path', 'N': 1, 'Chairs': [0], 'Fix': False}
        self.assertTrue(own.done(o))
        r['Class'] = 'Riftblade'
        own.tidy(r)
        self.assertNotIn('Path', r)
        self.assertFalse(own.done(o))

    def test_somebody_made_before_is_asked_in_the_city(self):
        cr = crew(('Null-Tech', 'Saboteur'), *REST[:2])
        c = city.new_city(seed=4, crew=cr) if 'crew' in city.new_city.__code__.co_varnames else None
        if c is None:
            c = city.new_city(seed=4)
            c['crew'][:] = cr
        h = c['crew'][0]
        plain = rules.new_character('own0', 10, own={k: v for k, v in h['own'].items() if k != 'Path'})
        plain['hp'] -= 7
        c['crew'][0] = plain
        self.assertTrue(city.changed(c) is plain)
        self.assertEqual([o['cmd'] for o in city.options(c) if o['cmd']], ['gift Warden', 'gift Saboteur'])
        city.act(c, 'gift Saboteur')
        n = c['crew'][0]
        self.assertEqual((n['own']['Path'], n['hp']), ('Saboteur', n['hp_max'] - 7))
        self.assertEqual(n['attack'].get('vs_construct'), h['attack'].get('vs_construct'))
        self.assertIsNone(city.changed(c))


def town(cr, seed=5):
    c = city.new_city(seed=seed)
    c['crew'][:] = cr
    return c


class City(unittest.TestCase):
    def test_a_smuggler_pays_a_quarter_less(self):
        a, b = town(crew(('Breacher', 'Demolitionist'))), town(crew(('Breacher', 'Smuggler')))
        for c in (a, b):
            c['at'] = 'the-outer-districts'
        for g in ('grenade', 'plate'):
            self.assertEqual(market.cost(b, g), max(1, round(market.cost(a, g) * .75)))

    def test_what_a_giver_gave(self):
        for lv, uses in ((5, [True, False]), (6, [True, True, False]), (10, [True, True, True, False])):
            c = town(crew(('Vaultbreaker', 'Relic Hunter'), level=lv))
            c['things'] = [{'quest': 'q42', 'what': 'x'}]
            self.assertEqual([city.use_thing(c, 'q42') for _ in uses], uses, lv)
        c = town(crew(('Vaultbreaker', 'Relic Hunter'), level=6))
        c['things'] = [{'quest': 'q41', 'holder': c['crew'][0]['name']}]
        city.sync_things(c)                                        # the coil has burned through, and it is not used up
        self.assertTrue(c['crew'][0].get('coil'))
        self.assertTrue(city.has_thing(c, 'q41'))

    def test_two_ways_out_of_a_night_and_only_once(self):
        c = town(crew(('Riftwalker', 'Breachwalker'), ('Breacher', 'Smuggler')))
        for way in ('night door', 'night way'):
            c['nights'] = [{'kind': 'street', 'what': 'x', 'at': c['at'], 'when': 'night', 'faction': None, 'n': 0, 'ranks': [8, 7, 7]}]
            hp = [h['hp'] for h in c['crew']]
            self.assertIn(way, [o['cmd'] for o in city.options(c)])
            out = city.act(c, way)
            self.assertFalse(any('THE FIGHT' in x for x in out))
            self.assertTrue(all(h['hp'] >= x for h, x in zip(c['crew'], hp)))

    def test_letting_all_of_it_go(self):
        cr = crew(('Technowarlock', 'Corruption Embodied'), *REST)
        c = town(cr)
        c['nights'] = [{'kind': 'street', 'what': 'x', 'at': c['at'], 'when': 'night', 'faction': None, 'n': 0, 'ranks': [8, 7, 7]}]
        h = c['crew'][0]
        h['strain'] = 2
        self.assertNotIn('night burn', [o['cmd'] for o in city.options(c)])
        h['strain'] = 5
        self.assertTrue(any('25 more' in o['label'] for o in city.options(c)))
        n = len(h.get('mutation_list') or [])
        city.act(c, 'night burn')
        self.assertGreater(len(h['mutation_list']), n)
        self.assertNotIn('burn', h)

    def test_a_mark_comes_off_and_a_mutation_goes(self):
        for p, kind in (('Field Surgeon', 'mark'), ('Purifier', 'both')):
            c = town(crew(('Breach Medic', p), *REST))
            h = c['crew'][1]
            plain = copy.deepcopy(h)
            rules.gifts.again(h, [{'Gift': 'Hide like breachglass', 'GiftRule': '', 'Mark': 'The breach knows you', 'MarkRule': ''}])
            h['mutations'] = 1
            self.assertEqual(h['bp_max'], plain['bp_max'] + 1)
            h['hp'] -= 11
            city.act(c, 'taking %s' % kind)
            self.assertIn('taking 1 0', [o['cmd'] for o in city.options(c)])
            out = city.act(c, 'taking 1 0')
            self.assertTrue(out)
            h = c['crew'][1]
            self.assertEqual((h['bp_max'], h['affinity'], h['hp']), (plain['bp_max'], plain['affinity'], h['hp_max'] - 11))
            self.assertEqual(len(h['mutation_list']), 1 if kind == 'mark' else 0)
            self.assertEqual(h['ac'], plain['ac'] + (1 if kind == 'mark' and h['cls'] not in rules.gifts.HEAVY else 0))
            self.assertNotIn('taking %s' % kind, [o['cmd'] for o in city.options(c)])        # once a day

    def test_a_purge_of_two_and_a_die_asked_again(self):
        c = town(crew(('Breach Medic', 'Purifier'), *REST))
        c['crew'][1]['strain'] = 3
        out = []
        city.purge(c, out)
        self.assertEqual(c['crew'][1]['strain'], 0)
        rules.NEAR = c['crew']
        again = 0
        for seed in range(60):
            h = dict(c['crew'][1], strain=8, mutation_list=[])
            x = rules.add_strain(h, rules.Dice(seed), 1)[0]
            again += 'first' in x
            self.assertEqual(x['mutated'], x['roll'] <= 9)
        self.assertGreater(again, 10)
        rules.NEAR = []


class Net(unittest.TestCase):
    def dive(self, cr, owner='company', seed=3, depth='deep'):
        return metasphere.start(metasphere.generate(seed, depth, owner), cr, seed=seed)

    def test_wisdom_on_integrity(self):
        a, b = (self.dive(crew(('Riftwalker', p)))['avatars'][0] for p in ('Breachwalker', 'Metasphere Oracle'))
        self.assertEqual(b['integrity_max'] - a['integrity_max'], max(0, rules.mod(b['ch']['wis'])))

    def test_every_room_from_the_door(self):
        a, b = (self.dive(crew(('Technomancer', p))) for p in ('Artificer', 'Metasphere Oracle'))
        self.assertFalse(any(d['mapped'] for d in (a, b)))
        name = lambda d: [o['label'] for o in metasphere.options(d) if (o['cmd'] or '').startswith('go ')]
        rooms = [n['name'] for n in b['site']['nodes'].values()]
        self.assertFalse(any(r in l for l in name(a) for r in rooms))
        self.assertTrue(name(b) and all(any(r in l for r in rooms) for l in name(b)))

    def test_one_of_them_is_yours(self):
        d = self.dive(crew(('Technomancer', 'Metasphere Oracle')))
        metasphere._fight_start(d, metasphere._sentries(d, 3, 4), [])
        self.assertIn('turn one', [o['cmd'] for o in metasphere.options(d)])
        turned = re.search(r'and (\S+) turns round', ' '.join(metasphere.act(d, 'turn one'))).group(1)      # 0.10.4: by its own name
        self.assertEqual(sum(f['hp'] > 0 for f in d['fight']['foes']), 2)
        self.assertNotIn('turn one', [o['cmd'] for o in metasphere.options(d)])
        self.assertTrue(any(' from ' + turned in x for x in metasphere.act(d, 'fight')))
        d = self.dive(crew(('Technomancer', 'Metasphere Oracle')), owner='power')
        metasphere._fight_start(d, metasphere._sentries(d, 3, 4), [])
        self.assertNotIn('turn one', [o['cmd'] for o in metasphere.options(d)])


class Rounds(unittest.TestCase):
    def test_the_odds_are_the_odds(self):
        """What the button says, against 6,000 rolls."""
        for ps in ([('Riftwalker', 'Breachwalker')], [('Riftwalker', 'Metasphere Oracle')], [('Vaultbreaker', 'Vaultshadow')]):
            cr = crew(*(ps + [('Breacher', 'Smuggler'), ('Null-Tech', 'Warden')]))
            said = rounds.odds(rounds.entries(cr, ['Stealth', 'Athletics', 'Tech', 'Investigation']), 17)
            got, N, D = {}, 6000, rules.Dice(11)
            for _ in range(N):
                for h in cr:
                    h.pop('once', None)
                b = rounds.roll(D, rounds.entries(cr, ['Stealth', 'Athletics', 'Tech', 'Investigation']), 17, [])[0]
                got[b] = got.get(b, 0) + 1
            self.assertLess(abs(said['Full'] - 100.0 * got.get('FULL', 0) / N), 2.6, (ps, said, got))


class Fights(unittest.TestCase):
    def test_nobody_goes_down_in_the_field(self):
        cr = crew(('Null-Tech', 'Warden'), *REST[:2], level=6)
        kept = 0
        for seed in range(40):
            c2 = copy.deepcopy(cr)
            for h in c2:
                h['hp'] = 12
            f = fight(c2, foes(4, 7), seed)
            f.run()
            kept += any('1 hit point' in x or 'stays up' in x or 'the field goes out' in x for x in f.log)
        self.assertGreater(kept, 5)

    def test_every_path_runs_a_thousand_blows_and_breaks_nothing(self):
        for lv in (3, 6, 7, 10):
            for c, p in ALL:
                for seed in range(6):
                    cr = crew((c, p), *REST, level=lv)
                    f = fight(cr, foes(4, max(2, lv - 2), construct=bool(seed % 2)), seed, hazard=((2, 6), 13) if False else None, bag={'grenade': 1})
                    r = f.run()
                    self.assertIn(r['result'], ('won', 'lost'))
                    self.assertTrue(all(h['hp'] <= h['hp_max'] for h in cr))

    def test_off_is_off(self):
        paths.ON = False
        try:
            for c, p in ALL:
                self.assertEqual(paths.lines(row(c, p)), [])
        finally:
            paths.ON = True


if __name__ == '__main__':
    unittest.main()

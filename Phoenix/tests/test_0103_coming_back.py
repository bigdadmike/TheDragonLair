"""0.10.3: a place that you come back to is not the same sentence every time (data/places_again.json, city.sight)."""
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from phoenix import act3, city          # noqa: E402

with open(os.path.join(ROOT, 'data', 'places_again.json'), encoding='utf-8') as h:
    AGAIN = {k: v for k, v in json.load(h).items() if k[0] != '_'}


class ComingBack(unittest.TestCase):
    def test_every_district_of_the_three_cities_has_other_words(self):
        ids = set()
        for name in ('elysium_drift', 'havnholm', 'new_jerusalem'):
            data = city.load(name)
            for d in data['Districts']:
                ids.add(d['Id'])
        self.assertTrue(ids <= set(AGAIN))
        for k, v in AGAIN.items():
            self.assertEqual((len(v['Day']), len(v['Night'])), (3, 2), k)
        L = [x for v in AGAIN.values() for y in v.values() for x in y]
        self.assertEqual(len(L), len(set(L)))
        self.assertFalse([x for x in L if '  ' in x or not x.endswith(('.', '!', '?', '"')) or len(x) > 170])

    def test_the_first_line_is_the_books_and_then_they_go_round_one_a_day(self):
        c = city.new_city(seed=2)
        d, said = city.district(c), []
        c['sights'] = {}                                             # the city has been read out once already
        for day in range(1, 7):
            c['day'], c['part'] = day, 1
            a, b = city.sight(c, d), city.sight(c, d)
            self.assertEqual(a, b)                                  # the same day, the same sight
            said.append(a)
        self.assertEqual(said[0], d['Day'])
        self.assertEqual(said[4], said[0])
        self.assertEqual(len(set(said)), 4)
        c['part'] = 5
        self.assertEqual(city.sight(c, d), city.by_night(d))

    def test_it_is_kept_and_an_older_save_begins_with_the_books_line(self):
        c = city.new_city(seed=2)
        d = city.district(c)
        city.sight(c, d)
        c['day'] += 1
        b = city.from_plain(json.loads(json.dumps(city.to_plain(c))))
        self.assertEqual(city.sight(b, d), city.sight(c, d))
        b.pop('sights')
        self.assertEqual(city.sight(b, d), d['Day'])


class Thin(unittest.TestCase):
    def test_every_line_about_a_thin_place_is_one_that_a_city_says(self):
        with open(os.path.join(ROOT, 'data', 'places_again.json'), encoding='utf-8') as h:
            thin = json.load(h)['_thin']
        said = set()
        for name in ('elysium_drift', 'havnholm', 'new_jerusalem'):
            L = city.load(name)['Lines']
            for t in [L['FluxLook']] + list((L.get('FluxLookAt') or {}).values()):
                said |= {t['loud'], t['breaking']}
        self.assertEqual(said, set(thin))
        c = city.new_city(seed=3)
        c['flux'][c['at']], seen = 7, []
        for day in range(20, 24):
            c['day'] = day
            seen.append(next(x for x in city.arrive(c) if x in thin or any(x in v for v in thin.values())))
        self.assertEqual(len(set(seen)), 4)


class Talk(unittest.TestCase):
    def test_everybody_has_five_things_to_say(self):
        with open(os.path.join(ROOT, 'data', 'people_again.json'), encoding='utf-8') as h:
            more = {k: v for k, v in json.load(h).items() if k != '_about'}
        ids = [p['Id'] for name in ('elysium_drift', 'havnholm', 'new_jerusalem') for p in city.load(name)['People']]
        self.assertEqual(sorted(ids), sorted(more))
        self.assertTrue(all(len(v) == 3 for v in more.values()))

    def test_one_a_day_and_whoever_lives_with_what_you_did_keeps_to_that(self):
        c = city.new_city(seed=4)
        c['at'], said = 'the-underveil', []
        for day in range(1, 8):
            c['day'] = day
            a = city.act(c, 'talk bao')
            said.append(a[0])
        self.assertEqual(len(set(said[:5])), 5)
        self.assertEqual(said[1], said[5])
        c['remembers']['bao'] = 'I am counting.'
        c['data'] = dict(c['data'], Act=2)                          # from Act 2 on (Shakespeare, 12-22)
        for day in range(8, 11):
            c['day'] = day
            self.assertIn('I am counting.', city.act(c, 'talk bao')[0])


if __name__ == '__main__':
    unittest.main()

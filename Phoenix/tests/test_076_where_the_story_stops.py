"""0.7.6: after Act 1 the game says where the story stops, and nothing on the page was meant for us. Words: Shakespeare, RIFT_after-act-1 v1."""
import copy
import json
import os
import random
import sys
import unittest

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'view'))
try:
    import pygame
    import city as cityview  # noqa: E402  view/city.py
except ImportError:
    pygame = None
from phoenix import act2, city, needs, nights  # noqa: E402

ACT = needs.W()['Parts']['ACT']


class WhereItStops(unittest.TestCase):
    def test_the_end_of_act_1_says_so(self):
        c = city.new_city(seed=3, credits=400)
        out = needs.end_act(c)
        self.assertEqual(out[-2:], ACT['over'])
        self.assertIn('The skyrail to New Jerusalem leaves every morning.', out[-2])      # 0.8.0: Act 2 is in the game
        self.assertTrue(c['act_over'])

    def test_the_city_goes_on(self):
        c = city.new_city(seed=3, credits=400)
        needs.end_act(c)
        for _ in range(12):
            self.assertTrue([o for o in city.options(c) if o['cmd']])
            city.act(c, nights.bot_pick(c) if nights.now(c) else 'sleep')

    def test_nights_say_how_they_ended_and_nothing_meant_for_us(self):
        lines = city.load()['Lines']
        met = set()
        for seed in range(60):
            c = city.new_city(seed=seed, credits=5000)
            r = random.Random(seed)
            for f in c['standing']:
                c['standing'][f] = -100                                       # everybody is after them
            for d in c['flux']:
                c['flux'][d] = r.choice([3, 8])
            for _ in range(25):
                c['at'] = r.choice(c['data']['Districts'])['Id']
                was = len(c['troubles'])
                out = city.act(c, 'sleep')
                self.assertFalse([ln for ln in out if "the game's to run" in ln or '{' in ln], out)
                for t in c['troubles'][was:]:
                    met.add(t['what'])
                while nights.now(c):                                          # 0.8.0: it is met, and it says how it ended
                    x = nights.now(c)
                    way = r.choice([o['cmd'] for o in city.options(c) if o['cmd']])
                    out += city.act(c, way)
                    ends = {nights.said(x, k) for k in (('won', 'lost', 'Full') if x['kind'] in ('street', 'beast') else ('won', 'lost'))}
                    self.assertTrue(way in ('night pay', 'night run') or ends & set(out), (way, out[-6:]))
                ev = c['last_event']
                if ev and ev['kind'] == 'kill squad':
                    met.add('kill squad')
                    self.assertEqual(len(ev['foes']), 3)                       # "three of them"
                    self.assertIn(nights.faction_kill(ev['faction']), out)
        self.assertEqual(met, {'a shakedown', 'a pickpocket', 'a stray Hollowback', 'kill squad'})

    @unittest.skipIf(pygame is None, 'pygame is not installed')
    def test_the_top_line_rests_once_a_day_and_covers_nothing(self):
        pygame.init()
        scr = pygame.display.set_mode((cityview.W, cityview.H))
        v = cityview.View(scr, c=city.new_city(seed=4, credits=400))

        class Ink(object):
            def __init__(self, f, seen):
                self.f, self.seen = f, seen

            def render(self, text, *a, **k):
                self.seen.append(text)
                return self.f.render(text, *a, **k)

            def __getattr__(self, n):
                return getattr(self.f, n)
        seen = []
        v.small = Ink(v.small, seen)

        def says():
            del seen[:]
            v.draw()
            return act2.T('Rests', 'beside_the_place_once_a_day') in seen
        self.assertFalse(says())                                              # not while there is a story
        v.c['act_over'] = True
        self.assertFalse(says())                                              # 0.8.0: it goes on to New Jerusalem
        v.c['act2_over'] = True
        here = 0
        for d in v.c['data']['Districts']:                                    # beside every name it has room for
            v.c['at'], v.c['part'] = d['Id'], 1
            here += says()
        self.assertGreaterEqual(here, len(v.c['data']['Districts']) - 1)      # one name is too long to share the line
        v.c['part'] = 2
        self.assertFalse(says())

    def test_a_city_saved_past_act_1_opens(self):
        c = city.new_city(seed=5, credits=400)
        needs.end_act(c)
        d = city.from_plain(json.loads(json.dumps(city.to_plain(copy.deepcopy(c)))))
        self.assertTrue(d['act_over'])
        self.assertNotIn('Lines', json.dumps(sorted(city.to_plain(c))))       # the words come from the game, not from the save


if __name__ == '__main__':
    unittest.main()

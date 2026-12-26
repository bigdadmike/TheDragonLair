"""0.10.3 (by hand): the rounds of a city's fight can be read, and the fight that waits is drawn."""
import json
import os
import re
import sys
import unittest

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, 'view')]
from phoenix import act2, act3, blows, city, nights      # noqa: E402

A = {'name': 'Ada Vane', 'hp_max': 50, 'attack': {'name': 'Maul'}}
B = {'name': 'Bo', 'hp_max': 40, 'attack': {'name': 'Shock Code'}}
G = [{'n': 'the first guard', 'hp_max': 40}, {'n': 'the second guard', 'hp_max': 40}]


def told(log, before=(40, 40)):
    n = {}

    def turn(k):
        n[k] = n.get(k, 0) + 1
        return n[k] - 1
    return blows.told([A, B], G, dict(zip((g['n'] for g in G), before)), log, turn)


class Told(unittest.TestCase):
    def test_each_of_them_takes_what_it_takes_in_one_sentence(self):
        o = told(['Ada Vane hits the first guard for 3', 'Ada Vane hits the first guard for 4', "Bo's code hits the first guard for 2", "Bo's drone hits the first guard for 1"])
        self.assertEqual(o, ["The first guard takes 3 and 4 from Ada Vane, 2 from Bo's code and 1 from Bo's drone."])

    def test_whoever_falls_is_said_to_fall(self):
        o = told(['Ada Vane hits the first guard for 5', 'Ada Vane hits the second guard for 3'], (5, 40))
        self.assertIn('The first guard takes 5 from Ada Vane, and is down. The second guard takes 3 from Ada Vane.', o[0])
        self.assertTrue(o[0].startswith(blows.words()['maul']['last'][0].format(who='Ada Vane', foe='the first guard', Foe='The first guard')))

    def test_theirs_are_a_line_of_their_own_and_the_breach_is_one_sentence(self):
        o = told(['Bo hits the first guard for 1', 'the second guard hits Bo for 12', 'the breach: Ada Vane takes 3', 'the breach: Bo takes 2', 'Bo is down'])
        self.assertEqual(len(o), 2)
        self.assertIn('The second guard hits Bo for 12.', o[1])
        self.assertIn('The breach comes up, and takes 3 from Ada Vane and 2 from Bo. Bo is down.', o[1])
        self.assertEqual(told([]), ['Nobody gets through to anybody.'])

    def test_three_second_tries_are_one_sentence(self):
        a, b = ['%s misses, and will not have it (Heroic Inspiration%s)' % (n, m) for n, m in (('Ada Vane', '; there is one more'), ('Bo', ''))]
        self.assertEqual(told([a]), ['Ada Vane misses, and will not have it (Heroic Inspiration).'])
        self.assertEqual(told([a, a, b]), ['Ada Vane twice and Bo miss, and will not have it (Heroic Inspiration).'])

    def test_no_number_of_a_real_fight_is_lost(self):
        """Every number in the fight's own log is in what is told, for a hundred fights."""
        for seed in range(100):
            c = city.new_city(seed=seed)
            f = nights.rules.Fight(c['crew'], [nights.rules.foe(4, 'a scavver', 'master') for _ in range(3)], dice=c['dice'], hazard=(2, 12, 1, 6), day=1)
            for i, x in enumerate(f.foes):
                x['n'] = nights.one_of('a scavver', i)
            while not f.over:
                n, before = len(f.log), {x['n']: x['hp'] for x in f.foes}
                f.round()
                log = f.log[n:]
                got = ' '.join(blows.told(f.crew, f.foes, before, log, lambda k: 0))
                self.assertEqual(sorted(re.findall(r'\d+', ' '.join(log))), sorted(re.findall(r'\d+', got)), (seed, log, got))
                self.assertEqual(sum(x['hp'] <= 0 < before[x['n']] for x in f.foes), len(re.findall(', and is down', got)), (log, got))

    def test_the_words(self):
        W = blows.words()
        for k, v in W.items():
            if k in ('_about', 'net'):                              # 0.10.4: the net's own words are test_0104_the_net_told's
                continue
            for L in (v.values() if isinstance(v, dict) else [v]):
                for x in L:
                    s = x.format(who='WHO', foe='FOE', Foe='BIG')
                    self.assertNotIn('{', s)
                    self.assertTrue(s.endswith('.'), s)
                self.assertEqual(len(L), len(set(L)))
        for _, k in blows.ARMS:
            self.assertEqual(sorted(W[k]), ['big', 'last'])


class Drawn(unittest.TestCase):
    def test_a_fight_that_waits_is_drawn_and_everybody_in_it_has_a_face(self):
        import pygame
        import fightstrip
        import city as view
        pygame.init()
        s = pygame.display.set_mode((view.W, view.H))
        c = city.new_city(seed=3)
        for i, who in enumerate(['a scavver', 'contract security', 'the Ley-Guard', 'one of the breach-touched', 'a stranger', 'the first of three sledges']):
            self.assertTrue(os.path.exists(os.path.join(ROOT, 'art', 'token_%s_48.png' % fightstrip.token(nights.one_of(who, 0)))), who)
        for n in act2.FOES['karnak'] + act2.FOES['skyrail'] + act3.S('Foes'):
            self.assertTrue(os.path.exists(os.path.join(ROOT, 'art', 'token_%s_48.png' % fightstrip.token(n))), n)
            self.assertLess(len(fightstrip.short(n)), 18)
        c['nights'] = [{'kind': 'street', 'at': c['at'], 'ranks': [3, 3], 'faction': None, 'when': 'night', 'n': 0, 'what': 'x'}]
        nights.street(c, c['nights'][0], [7, 7], out := [])
        self.assertTrue(c['nights'][0].get('mid'))
        v = view.View(s, c=c) if hasattr(view, 'View') else None
        if v:
            v.said = out
            drawn, was = [], fightstrip.draw
            fightstrip.draw = lambda *a: drawn.append(was(*a))
            try:
                v.draw_city()
            finally:
                fightstrip.draw = was
            self.assertEqual(len(drawn), 1)
            self.assertEqual(len(drawn[0]), 4 + sum(f['hp'] > 0 for f in fightstrip.now(c)))

    def test_the_end_of_a_fight_is_read_as_pages_and_a_kept_game_opens_on_the_same_one(self):
        import pygame
        import city as view
        pygame.init()
        s, n = pygame.display.set_mode((view.W, view.H)), 0
        for seed in range(12):
            c = city.new_city(seed=seed)
            c['nights'] = [{'kind': 'street', 'at': c['at'], 'ranks': [6, 6, 6], 'faction': None, 'when': 'night', 'n': 0, 'what': 'x'}]
            v = view.View(s, c=c)
            v.said = []
            nights.street(c, c['nights'][0], [6, 6, 6], v.said)
            if not c['nights'][0].get('mid'):
                continue
            n += 1
            v.do('night press')
            self.assertTrue(v.pages)
            v.draw()
            words = ' '.join(ln for _, L, _ in v.pages for ln, _ in L)
            self.assertIn('Round 3.', words)
            self.assertIn('THE FIGHT:', words)
            w = view.View(s, c=city.new_city(seed=1))
            state = json.loads(json.dumps({'Said': v.said, 'Page': ['fight', 0]}))
            w.back(v.c, state)
            self.assertEqual(w.pages, v.pages)
            while v.pages:
                v.read_on()
            self.assertTrue(v.said[0].startswith('THE FIGHT: '))
            v.draw()
        self.assertGreater(n, 5)


if __name__ == '__main__':
    unittest.main()

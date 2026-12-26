"""0.9.1: the five dives in the middle of a mission are played in the window. Until then the engine's careful diver did them all and the
player, whose dice they were, read how it had gone (by hand, the Syndicate's oath)."""
import os
import random
import re
import sys
import unittest

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import test_080_act2 as t80  # noqa: E402
from phoenix import act2, city, metasphere, missions  # noqa: E402

pygame, cityview = t80.pygame, t80.cityview if t80.pygame else None
FIRST = {'ZION-1': 'Zion', 'RES-2': 'Resistance', 'GUARD-2': 'Riftguard', 'SYN-2': 'Syndicate'}


def crew(mid, own=False, seed=5):
    c, f = city.new_city(seed=seed, credits=900), FIRST[mid]
    c['standing'][f], c['day'], c['own_dice'] = 5, 8, own
    if mid[-1] == '2':
        c['missions'][f], c['lines'] = 1, [f]
    return c


@unittest.skipUnless(pygame, 'pygame is not here')
class MissionDives(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        cls.screen = pygame.display.set_mode((1024, 720))

    def view(self, c, start):
        v = cityview.View(self.screen, c=c)
        v.do(next(o['cmd'] for o in v.options() if o['cmd'] and o['cmd'].startswith(start)))
        return v

    def dive(self, v, r, low=8, plan=('say', 'hide', 'fight', 'find', 'break', 'flee', 'cut')):
        """To the end of the dive and of what the mission does after it. Returns everything that was read."""
        seen = [x for p in v.pages for x, _ in p[1]]
        v.pages = []
        for _ in range(600):
            v.draw()
            if v.roll:
                v.roll['reading'] = False
                v.rolled(r.randint(low, 20))
            elif v.pages:
                seen += [x for p in v.pages for x, _ in p[1]]
                v.pages = []
            elif v.d:
                can = [o['cmd'] for o in v.options() if o['cmd'] and o['cmd'] != 'out']
                seen += v.said
                v.do('out' if v.d.get('got') or not can else next((x for w in plan for x in can if x.split()[0] == w), None) or r.choice(can))
            else:
                return seen
        self.fail('no end to it')

    def test_each_is_the_players_and_the_mission_goes_on_from_it(self):
        for own in (False, True):
            for mid in FIRST:
                v = self.view(crew(mid, own), 'mission ' + mid)
                self.assertTrue(v.d and v.pages and v.under, mid)
                self.assertTrue(any('Your goal' in x for x, _ in v.pages[-1][1]), mid)
                self.assertEqual(v.c['day'], 8)
                P = missions.W()[mid] if mid == 'ZION-1' else city.missions.missions2.W(mid)
                self.assertEqual(metasphere.aim(v.d), P['Goal'])
                self.assertIn(P['Dive']['NodeLooks'][0], v.said)
                seen = self.dive(v, random.Random(3))
                self.assertIsNone(v.under)
                self.assertFalse([k for k in ('window', 'dove', 'dive_said') if k in v.c])
                goal = [x for x in seen if x.startswith('Your goal')]
                self.assertEqual(len(goal), 1, 'the mission is not told again: %s' % mid)
                got = any('nobody left behind' in x or 'at a cost' in x for x in seen)
                up = metasphere.line('dive_out') in seen or any(x.startswith('THE DIVE IS OVER') for x in seen)
                self.assertEqual(up, not (got and mid in ('ZION-1', 'RES-2', 'GUARD-2')), (mid, seen[-12:]))      # 0.9.2: the scene is down there
                self.assertTrue([x for x in seen if x.startswith('The dive: ')], mid)
                if mid == 'ZION-1':
                    self.assertEqual([x for x in v.c['mission_flags'] if x.startswith('zion-1-said')], ['zion-1-said-nobody'])
                    self.assertTrue(v.c['mission_pending'] or v.c['day'] == 9)

    def test_the_sentries_may_be_answered_once_and_it_moves_no_die(self):
        v = self.view(crew('ZION-1'), 'mission ZION-1')
        d = v.d
        se = next(n for n in d['site']['nodes'].values() if n['kind'] == 'sentry')
        d['at'] = se['id']
        says = [o for o in metasphere.options(d) if o['cmd'].startswith('say')]
        self.assertEqual(len(says), 3)
        was = d['dice'].r.getstate() if hasattr(d['dice'], 'r') else None
        out = metasphere.act(d, 'say 2')
        self.assertIn('Nobody comes to say', ' '.join(out))
        self.assertFalse([o for o in metasphere.options(d) if o['cmd'].startswith('say')])
        self.assertIn('hide', [o['cmd'] for o in metasphere.options(d)])
        if was:
            self.assertEqual(was, d['dice'].r.getstate())

    def test_a_checkpoint_walked_through_again(self):
        v = self.view(crew('SYN-2'), 'mission SYN-2')
        d = v.d
        se = next(n for n in d['site']['nodes'].values() if n['kind'] == 'sentry')
        for k, words in (('passed', 'still not seen you'), ('cleared', 'nobody on watch')):
            se[k], d['at'], n = True, se['id'], len(d['log'])
            metasphere._arrive(d)
            self.assertIn(words, ' '.join(d['log'][n:]))
            self.assertNotIn('Account number', ' '.join(d['log'][n:]))

    def test_out_at_once_and_the_mission_has_not_begun(self):
        for own in (False, True):
            v = self.view(crew('SYN-2', own), 'mission SYN-2')
            before = (v.c['day'], v.c['part'], v.c['credits'], dict(v.c['standing']))
            v.pages = []
            v.do('out')
            self.assertEqual((v.c['day'], v.c['part'], v.c['credits'], dict(v.c['standing'])), before)
            self.assertTrue(v.said[-1].startswith('You came out before'))
            self.assertTrue([o for o in v.options() if o['cmd'] and o['cmd'].startswith('mission SYN-2')])

    def test_the_theft_under_the_terrace_too(self):
        ends = set()
        for seed in range(4):
            c = t80.there(seed)
            c['act2']['done'] = 5
            act2.level_up(c, 9)
            city.act(c, 'act2 A2-6 go')
            v = self.view(c, next(o['cmd'] for o in city.options(c) if o['cmd'] and 'STOLEN' in o['cmd']))
            self.assertTrue(v.d)
            self.assertEqual(metasphere.here(v.d)['name'], 'a corridor of doors')
            self.assertIn('reliquary', metasphere.aim(v.d))
            seen = self.dive(v, random.Random(seed))
            ends.add(next(x for x in seen if x.startswith('The dive: ')))
        self.assertTrue(ends)

    def test_the_train_south_from_a_morning_at_karnak(self):
        for at, papers in ((act2.KARNAK, True), ('the-dust-gate', False)):
            c = t80.there(3)
            c['act2']['done'], c['at'], c['part'] = 3, at, 1
            o = next(o for o in city.options(c) if (o['cmd'] or '').startswith('act2 A2-4'))
            self.assertEqual('papers' in o['label'], papers)
            self.assertEqual(act2.PLAIN['papers_got'] in city.act(c, o['cmd']), papers)

    def test_no_window_and_the_careful_diver_does_it(self):
        for mid in FIRST:
            c = crew(mid)
            out = city.act(c, next(o['cmd'] for o in city.options(c) if o['cmd'] and o['cmd'].startswith('mission ' + mid)))
            self.assertTrue([x for x in out if x.startswith('The dive: ')], mid)

    def test_the_games_own_dice_and_the_players_fall_on_the_same_mission(self):
        """A dive is not kept: closed in the middle, the city is as it was before it, and the mission is still on offer."""
        c = crew('GUARD-2')
        v = self.view(c, 'mission GUARD-2')
        self.assertIsNone(v.now())
        self.assertEqual(v.c['part'], 1)
        self.assertTrue([o for o in city.options(v.c) if o['cmd'] and re.match('mission GUARD-2', o['cmd'])])


if __name__ == '__main__':
    unittest.main()

"""P1_GEM-102 / RIFT-18: Elysium Drift's six side quests (check rounds, Help, Result lines, shard text, and all 6 giver's-thing rules)
plus NetScraper GEM-94 view/city.py DC-tail preservation and Dexter RIFT-23 side-quest plates."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
try:
    import pygame
except ImportError:
    pygame = None

import phoenix
from phoenix import city, metasphere, missions, needs, rules

D = city.load()


class FixedDice(rules.Dice):
    """Deterministic dice returning scripted d20/d(1,20) rolls first, then falling back to seeded Random."""
    def __init__(self, scripted, seed=1):
        super().__init__(seed=seed)
        self._q = list(scripted)

    def d(self, n, s, what=""):
        if n == 1 and s == 20 and self._q:
            v = self._q.pop(0)
            self.log.append((what or "1d20", [v], v))
            return v
        return super().d(n, s, what=what)


class Gem102Rift18SideQuests(unittest.TestCase):
    def setUp(self):                                                  # 0.10.0: one use is one use; what a Relic Hunter makes of it is in test_0100_paths
        from phoenix import paths
        paths.ON = False
        self.addCleanup(setattr, paths, 'ON', True)

    def test_version_is_073(self):
        self.assertGreaterEqual(tuple(int(n) for n in phoenix.VERSION.split('.')), (0, 7, 3))

    def test_all_six_side_quests_check_round_odds_help_result_shard_and_thing(self):
        for q in D['Quests']:
            for idx, ch in enumerate(q['Choices'], 1):
                c = city.new_city(D, seed=17 + idx)
                c['at'] = q['At']
                opts = {o['cmd']: o for o in city.options(c) if o['cmd']}
                hear_cmd = 'hear %s' % q['Id']
                help_cmd = 'hear %s help' % q['Id']
                self.assertIn(hear_cmd, opts)
                self.assertIn(help_cmd, opts)
                self.assertIn('(check round, DC 14)', opts[hear_cmd]['label'])
                self.assertIn(sum(opts[hear_cmd]['odds'].values()), (99, 100, 101))
                self.assertIn(sum(opts[help_cmd]['odds'].values()), (99, 100, 101))
                self.assertGreaterEqual(opts[help_cmd]['odds']['Full'], opts[hear_cmd]['odds']['Full'])

                # Run check round (alternate plain hear and Help)
                out_hear = city.act(c, help_cmd if idx == 1 else hear_cmd)
                self.assertEqual(c['part'], 1)  # hearing costs 0 Parts
                self.assertIn(c['sq_band'][q['Id']], ('FULL', 'HALF', 'FEWER'))
                self.assertIn(q['Goal'], out_hear)
                if idx == 1:
                    self.assertTrue(any(' helps ' in ln for ln in out_hear))
                    self.assertTrue(any('steadies' in ln or 'is not needed' in ln or 'Two pairs of eyes' in ln for ln in out_hear))

                # Pick the way: 1 Part spent, Result + Shard Text + Giver's Thing printed
                out_pick = city.act(c, 'quest %s %d' % (q['Id'], idx))
                self.assertEqual(c['part'], 2)
                self.assertIn(ch['Result'], out_pick)
                sid = city.QUEST_SHARD[q['Number']]
                self.assertIn(sid, c['shards'])
                self.assertIn(city.shards()[sid]['Text'], out_pick)
                self.assertEqual(c['things'][-1]['quest'], q['Id'])
                self.assertEqual(c['things'][-1]['sells'], 25)
                if not ch['Standing']:
                    self.assertEqual(c['influence'], 0)

    def test_q41_stabilizer_coil_lowers_mutation_band_once(self):
        c = city.new_city(D, seed=11)
        q = next(x for x in D['Quests'] if x['Id'] == 'q41')
        c['at'] = q['At']
        city.act(c, 'hear q41')
        city.act(c, 'quest q41 1')
        self.assertTrue(city.has_thing(c, 'q41'))

        # Hand the coil to Flavia
        res = city.act(c, 'thing q41 Flavia')
        self.assertTrue(any('Flavia Orsini takes Ruvim' in ln for ln in res))
        flavia = next(h for h in c['crew'] if h['key'] == 'flavia')
        self.assertTrue(flavia.get('coil'))

        # Strain 1 -> rises to 2; coil lowers band by 2 -> eff 0, so even a d20 = 1 will NOT mutate!
        flavia['strain'] = 1
        c['dice'] = FixedDice([1, 1], seed=11)
        out = []
        needs._strain(c, flavia, 1, 'test anomaly', out)
        self.assertEqual(flavia.get('mutations', 0), 0)
        self.assertEqual(flavia['strain'], 2)
        self.assertTrue(any("Ruvim's stabilizer coil holds, once" in ln for ln in out))
        self.assertFalse(city.has_thing(c, 'q41'))

        # Second rise with d20 = 1: coil is already spent, so Flavia mutates
        out2 = []
        needs._strain(c, flavia, 1, 'second anomaly', out2)
        self.assertEqual(flavia.get('mutations', 0), 1)

    def test_q42_side_gate_lowers_blacklight_yards_job_dc_by_two_once(self):
        c = city.new_city(D, seed=5)
        q = next(x for x in D['Quests'] if x['Id'] == 'q42')
        c['at'] = q['At']
        city.act(c, 'hear q42')
        city.act(c, 'quest q42 1')
        self.assertTrue(city.has_thing(c, 'q42'))

        j = dict(city.board(c)[0], kind='street', at=city.YARDS_ID, hit='Syndicate', dc=15, given_at=c['at'])
        c['job'] = j
        opts = {o['cmd']: o for o in city.options(c) if o['cmd']}
        self.assertIn('job quiet gate', opts)
        self.assertIn('job loud gate', opts)
        self.assertIn('DC 13', opts['job quiet gate']['label'])
        self.assertGreater(opts['job quiet gate']['pct'], opts['job quiet']['pct'])

        out = city.act(c, 'job quiet gate')
        self.assertTrue(any("Marisol left the customs shed's side gate on the latch" in ln for ln in out))
        self.assertTrue(any('vs DC 13.' in ln for ln in out))
        self.assertFalse(city.has_thing(c, 'q42'))

        # Next day, another Yards job no longer offers the spent gate
        c['job'] = dict(j, id='d5-1')
        opts2 = {o['cmd']: o for o in city.options(c) if o['cmd']}
        self.assertNotIn('job quiet gate', opts2)

    def test_q43_wall_name_opens_voice_need_and_adds_fourth_job_at_melted_circuit_once(self):
        c = city.new_city(D, seed=9)
        q = next(x for x in D['Quests'] if x['Id'] == 'q43')
        c['at'] = q['At']
        city.act(c, 'hear q43')
        city.act(c, 'quest q43 2')  # Stone: Resistance -1 (down to +1, well below Trusted +4)
        self.assertLess(c['standing']['Resistance'], 4)
        self.assertTrue(city.has_thing(c, 'q43'))

        # Day 5: VOICE-1 is open despite Resistance < 4
        city.act(c, 'sleep')
        c['at'] = D['Fixer']['At']
        cmds = [o['cmd'] for o in city.options(c) if o['cmd']]
        self.assertIn('need VOICE-1 A', cmds)
        self.assertNotIn('need VOICE-0 talk', cmds)

        # Before saying the name: 3 jobs on the board
        self.assertEqual(len(city.board(c)), 3)
        self.assertIn('thing q43', cmds)
        out = city.act(c, 'thing q43')
        self.assertTrue(any('pins a fourth card to the far wall' in ln for ln in out))
        self.assertFalse(city.has_thing(c, 'q43'))
        self.assertEqual(len(city.board(c)), 4)
        j4 = city.board(c)[-1]
        self.assertEqual(j4['id'], 'd%d-4' % c['day'])
        self.assertIn('take %s' % j4['id'], [o['cmd'] for o in city.options(c) if o['cmd']])

        # Next day: back to 3 jobs, thing q43 spent
        city.act(c, 'sleep')
        self.assertEqual(len(city.board(c)), 3)
        self.assertNotIn('thing q43', [o['cmd'] for o in city.options(c) if o['cmd']])

    def test_q44_thimble_warms_in_thin_places_without_being_spent(self):
        c = city.new_city(D, seed=12)
        q = next(x for x in D['Quests'] if x['Id'] == 'q44')
        c['at'] = q['At']
        city.act(c, 'hear q44')
        city.act(c, 'quest q44 2')
        self.assertTrue(city.has_thimble(c))

        # Calm district (Flux < 7): thimble stays quiet
        c['at'] = 'the-upper-spires'
        self.assertFalse(any('brass thimble is warm' in ln for ln in city.arrive(c)))

        # Straining district (Flux >= 7): thimble warms
        c['flux']['the-outer-districts'] = 7
        c['at'] = 'the-outer-districts'
        self.assertTrue(any('brass thimble is warm' in ln for ln in city.arrive(c)))

        # REASON-1 (thin places on dead ground): thimble warms and is still kept
        c['day'], c['part'] = 5, 1
        out_r1 = city.act(c, 'need REASON-1 A')
        self.assertTrue(any('brass thimble is warm' in ln for ln in out_r1))
        self.assertTrue(city.has_thimble(c))

        # GUARD-1 (thin place on half-landing): thimble warms
        c['standing']['Riftguard'] = 4
        out_g1 = city.act(c, 'mission GUARD-1 go')
        self.assertTrue(any('brass thimble is warm' in ln for ln in out_g1))
        self.assertTrue(city.has_thimble(c))

        # Metasphere Gate node: thimble warms
        site = metasphere.generate('thimble-gate', 'fractured', 'company')
        dv = metasphere.start(site, c['crew'], seed=3, thimble=city.has_thimble(c))
        dv['at'] = site['goal']
        metasphere._arrive(dv)
        self.assertTrue(any('brass thimble is warm' in ln for ln in dv['log']))

    def test_q45_yusras_best_chair_starts_one_dive_with_integrity_whole(self):
        c = city.new_city(D, seed=19)
        q = next(x for x in D['Quests'] if x['Id'] == 'q45')
        c['at'] = q['At']
        city.act(c, 'hear q45')
        city.act(c, 'quest q45 1')
        self.assertTrue(city.has_thing(c, 'q45'))

        for h in c['crew']:
            h['integrity'] = 5
        site = metasphere.generate('chair-test', 'deep', 'company')
        dv_worn = metasphere.start(site, c['crew'], seed=1, chair=False)
        self.assertEqual([a['integrity'] for a in dv_worn['avatars']], [5] * 4)

        # Now launch dive job from Yusra's best chair
        j = dict(city.board(c)[0], kind='dive', dive={'seed': 'chair-job', 'depth': 'deep', 'owner': 'company'}, given_at=c['at'])
        c['job'] = j
        cmds = [o['cmd'] for o in city.options(c) if o['cmd']]
        self.assertIn('job dive chair', cmds)
        dv_whole = metasphere.start(site, c['crew'], seed=1, chair=True)
        self.assertEqual([a['integrity'] for a in dv_whole['avatars']], [a['integrity_max'] for a in dv_whole['avatars']])

        for h in c['crew']:
            h['integrity'] = 5
        out = city.act(c, 'job dive chair')
        self.assertTrue(any("Yusra's best chair first" in ln for ln in out))
        self.assertFalse(city.has_thing(c, 'q45'))

    def test_q46_loose_page_starts_one_chase_in_dive_or_street_one_step_ahead(self):
        # 1. Dive chase
        site = metasphere.generate('page-dive', 'deep', 'company')
        crew = rules.new_crew(level=6)
        dv = metasphere.start(site, crew, seed=4, loose_page=True)
        out = []
        metasphere._chase_start(dv, out)
        self.assertEqual(dv['chase']['steps'], metasphere.CHASE_START + 1)  # 3 instead of 2
        self.assertTrue(dv['loose_page_used'])
        self.assertTrue(any("runner's loose page" in ln for ln in out))
        # Second chase in same dive starts at normal 2 steps
        out2 = []
        metasphere._chase_start(dv, out2)
        self.assertEqual(dv['chase']['steps'], metasphere.CHASE_START)

        # 2. Street chase
        c = city.new_city(D, seed=23)
        q = next(x for x in D['Quests'] if x['Id'] == 'q46')
        c['at'] = q['At']
        city.act(c, 'hear q46')
        city.act(c, 'quest q46 3')
        self.assertTrue(city.has_thing(c, 'q46'))
        r1 = city.street_chase(c, pursuer='Syndicate runners')
        self.assertEqual(r1['start_steps'], 3)
        self.assertTrue(r1['loose_page_used'])
        self.assertFalse(city.has_thing(c, 'q46'))
        r2 = city.street_chase(c, pursuer='Syndicate runners')
        self.assertEqual(r2['start_steps'], 2)
        self.assertFalse(r2['loose_page_used'])

    @unittest.skipIf(pygame is None, 'needs pygame')
    def test_view_city_preserves_dc_tag_in_clipped_option_tail_and_shows_sq_plate(self):
        sys.path.insert(0, os.path.join(HERE, 'view'))
        import city as view_city
        pygame.init()
        screen = pygame.display.set_mode((view_city.W, view_city.H))
        c = city.new_city(D, seed=7, day=5, credits=500, difficulty='master')
        c['standing']['Resistance'] = 4
        c['standing']['Riftguard'] = 4
        v = view_city.View(screen, c=c)
        v.draw()

        # Verify clipped long STORY/MISSION check-round buttons never clip "(check round, DC XX)"
        import re
        mw = view_city.W - view_city.SIDE
        self.assertFalse([x for x in v.options() if re.search(r'\bDC \d', x['label'])])      # 0.8.0: Master is told no DC, in the city either
        opts = city._options(c)                                                              # and where they are told, a clipped line keeps it
        self.assertGreater(len(opts), 10)
        checked_clipped = 0
        for x in opts:
            if '(check round, DC ' in x['label']:
                dc_num = re.search(r'\bDC \d+\b', x['label']).group(0)
                rendered = v.clip_choice(x, mw - 70)
                self.assertIn(dc_num + ')', rendered)
                self.assertLessEqual(v.small.size(rendered)[0], mw - 70)
                if ' ... ' in rendered:
                    checked_clipped += 1
        self.assertGreaterEqual(checked_clipped, 3)

        # Hearing q46 at the Melted Circuit loads Dexter's q46_auction plate
        v.do('hear q46')
        v.draw()
        self.assertTrue(any(k[0] == 'q46_auction' for k in v.pics))


if __name__ == '__main__':
    unittest.main()

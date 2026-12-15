"""RIFT-16 (NetRunner 12-14): act 1's four first questline missions (Gandor's RULINGS-R16 and addendum 1, Shakespeare's v1.1 words)."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from phoenix import city, missions, rules

D = city.load()


def C(seed=7):
    c = city.new_city(D, seed=seed)
    city.act(c, 'sleep')
    return c


def cmds(c):
    return [o['cmd'] for o in city.options(c) if o['cmd'] and o['cmd'].startswith('mission')]


class Missions(unittest.TestCase):
    def test_offered_at_trusted_two_lines_never_rivals(self):
        c = C(); self.assertEqual(cmds(c), [])
        for f in ('Resistance', 'Zion', 'Riftguard', 'Syndicate'):
            c['standing'][f] = 4
        self.assertEqual(sorted(cmds(c)), sorted(['mission RES-1 go', 'mission ZION-1 go', 'mission GUARD-1 go', 'mission SYN-1 SOFT', 'mission SYN-1 HARD']))
        c['lines'] = ['Resistance']
        self.assertNotIn('mission ZION-1 go', cmds(c))
        c['lines'] = ['Resistance', 'Riftguard']
        self.assertEqual(sorted(cmds(c)), ['mission GUARD-1 go', 'mission RES-1 go'])

    def test_roll_call_pays_and_sets_mission_one(self):
        c = C(); c['standing']['Resistance'] = 4; cr = c['credits']
        out = city.act(c, 'mission RES-1 go')
        self.assertEqual(c['missions']['Resistance'], 1); self.assertEqual(c['standing']['Resistance'], 5)
        self.assertEqual(missions.pay(c), 300); self.assertGreaterEqual(c['credits'], cr + 300 - city.UPKEEP * 4)   # the act's major pay at level 6, less a night's upkeep
        self.assertTrue(any('cupboard door' in l for l in out)); self.assertIn('Resistance', c['lines'])
        self.assertNotIn('mission RES-1 go', cmds(c))

    def test_the_cap_still_holds_after_mission_one(self):
        c = C(); c['standing']['Resistance'] = 5; c['missions'] = {'Resistance': 1}
        city.move(c, 'Resistance', 2, 'quest'); self.assertEqual(c['standing']['Resistance'], 5)    # R12: mission TWO lifts it

    def test_zion_answer_read_or_sealed(self):
        for way, gain, f in (('read', 1, 'read-the-second-opinion'), ('sealed', 2, 'carried-it-sealed')):
            c = C(); c['standing']['Zion'] = 3; c['mission_pending'] = 'ZION-1'
            self.assertEqual(cmds(c), ['mission ZION-1 read', 'mission ZION-1 sealed'])
            day = c['day']; city.act(c, 'mission ZION-1 %s' % way)
            self.assertEqual(c['standing']['Zion'], 3 + gain); self.assertIn(f, c['mission_flags']); self.assertEqual(c['day'], day + 1)

    def test_zion_dive_runs(self):
        c = C(); c['standing']['Zion'] = 4
        out = city.act(c, 'mission ZION-1 go')
        self.assertTrue(any(l.startswith('The dive') for l in out))

    def test_first_mark_as_ruled(self):
        held = back = down = 0
        N = 200
        for s in range(N):
            c = city.new_city(D, seed=s); c['dice'] = rules.Dice(s)
            r = missions.first_mark(c, [], spend_bp=False)
            held += r['result'] == 'held'; back += r['back']; down += r['downs'] > 0
        self.assertGreater(back / N, 0.2); self.assertLess(back / N, 0.55)         # Gandor: 38 % thick, never spending
        self.assertGreater(held / N, 0.95)

    def test_a_lost_first_mark_waits_two_days(self):
        c = C(); c['standing']['Riftguard'] = 4
        for h in c['crew']:
            h['hp'] = 1
        out = city.act(c, 'mission GUARD-1 go')
        if 'GUARD-1' in c['mission_wait']:
            self.assertNotIn('mission GUARD-1 go', cmds(c)); self.assertIn('the-first-mark-open', c['mission_flags'])

    def test_collection_hard_marks_the_underveil(self):
        c = C(); c['standing']['Syndicate'] = 4
        city.act(c, 'mission SYN-1 HARD')
        self.assertIn('collected-hard', c['mission_flags']); self.assertTrue(c['after'].get('the-underveil'))


if __name__ == '__main__':
    unittest.main()

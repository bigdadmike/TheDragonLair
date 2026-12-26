"""RIFT-15 (NetRunner 12-14): act 1's three needs (Gandor's RULINGS-R15 v1.1, Shakespeare's words)."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from phoenix import nights, city, needs, rules

D = city.load()


def C(seed=7, day=5):
    c = city.new_city(D, seed=seed)
    while c['day'] < day:
        city.act(c, 'sleep')
    return c


def cmds(c):
    return [o['cmd'] for o in city.options(c) if o['cmd'] and o['cmd'].startswith('need')]


class Needs(unittest.TestCase):
    def test_closed_before_day_five(self):
        c = city.new_city(D, seed=7)
        self.assertEqual(cmds(c), [])
        c['credits'] = 340; city.act(c, 'sleep'); self.assertIn('need KEY-1 A1', cmds(c)); self.assertIn('need KEY-1 A2', cmds(c))

    def test_the_gates(self):
        c = C()
        self.assertIn('need VOICE-0 talk', cmds(c)); self.assertNotIn('need VOICE-1 A', cmds(c))   # Resistance +2: not Trusted
        c['standing']['Resistance'] = 4; self.assertIn('need VOICE-1 A', cmds(c))
        c['standing']['Riftguard'] = -1; self.assertIn('need REASON-0 job', cmds(c))
        c['standing']['Syndicate'] = -6; self.assertEqual([x for x in cmds(c) if x.startswith('need KEY')], ['need KEY-1 LOUD'])   # hunted by the holder: LOUD only

    def test_a_need_takes_the_day_and_its_second_day_is_a_later_day(self):
        c = C(); day = c['day']
        city.act(c, 'need KEY-1 B')
        self.assertEqual(c['day'], day + 1); self.assertEqual(c['part'], 1)
        self.assertEqual(needs.start(c)['stage']['KEY'], 1)
        self.assertIn('need KEY-2 A', cmds(c)); self.assertNotIn('need KEY-1 A1', cmds(c))
        city.act(c, 'go %s' % D['Districts'][0]['Links'][0] if False else 'sleep')

    def test_key2_fights_the_table_rows_and_levels_to_seven(self):
        for (way, band), ranks in needs.KEY2_FIGHT.items():
            self.assertEqual(len(ranks), {('A', 'FULL'): 2, ('B', 'FEWER'): 4}.get((way, band), 3))
        c = C(); city.act(c, 'need KEY-1 A'); out = city.act(c, 'need KEY-2 B')
        self.assertTrue(any(l.startswith('THE FIGHT: three wardens of Deep 43') for l in out))
        self.assertIn('SIGNAL-TAKEN', needs.start(c)['flags']); self.assertIn('deep-tap-vault-43', c['shards'])   # Gandor 10:45: one list
        self.assertEqual(c['level'], 7); self.assertTrue(any('The stair goes up, and the Spire is the top of it.' == l for l in out))

    def test_signal_taken_makes_the_sending_dc_12(self):
        c = C(); needs.flag(c, 'SIGNAL-TAKEN'); needs.flag(c, 'VOICE-GATE'); needs.start(c)['stage']['VOICE'] = 1; needs.start(c)['day']['VOICE'] = c['day'] - 1
        o = next(x for x in city.options(c) if x['cmd'] == 'need VOICE-2 A'); self.assertEqual(o['dc'], 12)

    def test_held_open_a_fewer_counts_as_a_half_and_gridcorp_minus_one(self):
        c = C(); n = needs.start(c); n['stage']['VOICE'] = 1; n['day']['VOICE'] = 1
        g = c['standing']['GridCorp']; ab = c['clocks']['project-abyss']
        out = []; needs._VOICE_2(c, 'B', 99, out)                    # DC 99: every check fails
        self.assertIn('SPIRE-ANSWERED', n['flags']); self.assertNotIn('SIGNAL-BROKEN', n['flags'])
        self.assertEqual(c['standing']['GridCorp'], g - 1); self.assertEqual(c['clocks']['project-abyss'], ab + 1)

    def test_reason_fewer_holds_reason_two_back_a_day(self):
        c = C(); out = []; needs._REASON_1(c, 'A', 99, out)
        self.assertEqual(needs.start(c)['day']['REASON'], c['day'] + 1)

    def test_loud_through_the_thin_place_ends_the_act(self):
        c = C(); n = needs.start(c); n['stage']['REASON'] = 1; n['day']['REASON'] = 1
        r = c['standing']['Riftguard']
        out = city.act(c, 'need REASON-2 LOUD')
        self.assertEqual(n['over'], 'CS-A1'); self.assertTrue(any('ACT 2. THE THRONES.' in l for l in out))
        self.assertIn('KEY-TORN', n['flags']); self.assertIn('VOICE-HALF', n['flags']); self.assertIn('BRANNOCK-ANSWER=LOUD', n['flags'])
        self.assertLessEqual(c['standing']['Riftguard'], r - 3)

    def test_the_whole_act_by_the_bot_fires_cs_a1(self):
        for seed in range(1, 21):
            c = C(seed); g = 0
            while not needs.start(c)['over'] and g < 40:
                g += 1
                city.act(c, nights.bot_pick(c) if nights.now(c) else needs.bot_pick(c) or 'sleep')      # 0.8.0: a night is met
            self.assertEqual(needs.start(c)['over'], 'CS-A1', seed)
            self.assertEqual(sorted(c['shards']), ['deep-tap-vault-43', 'riven-sky-guide', 'sky-burning-2'])

    def test_past_day_sixteen_every_clock_ticks(self):
        c = C(day=16); before = dict(c['clocks']); out = []; c['day'] = 17
        needs.on_new_day(c, out)
        self.assertTrue(all(c['clocks'][k] >= min(before[k] + 1, 6) or k in c['filled'] for k in before))


if __name__ == '__main__':
    unittest.main()

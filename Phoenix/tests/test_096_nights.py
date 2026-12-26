"""0.9.6: the second toll of the week is not the first one again."""
import json, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from phoenix import city, nights, tally


class Nights(unittest.TestCase):
    def test_the_first_is_the_old_one_and_then_they_come_in_turn(self):
        for kind in ('a shakedown', 'a stray Hollowback', 'a pressure fight', 'a pickpocket', 'kill squad, won', 'kill squad, lost'):
            self.assertIsNone(nights.more(kind, 0))
            self.assertIsNone(nights.more(kind, None))
            n = len(nights._MORE[kind])
            got = [json.dumps(nights.more(kind, i)) for i in range(1, n + 1)]
            self.assertEqual(len(set(got)), n)
            self.assertIsNone(nights.more(kind, n + 1))
            self.assertEqual(nights.more(kind, 1), nights.more(kind, n + 2))
        for w in nights._MORE['a shakedown']:
            self.assertEqual(set(w), {'before', 'who', 'Full', 'Half', 'Fewer', 'won', 'lost'})
        for w in nights._MORE['a stray Hollowback']:
            self.assertEqual(set(w), {'before', 'Full', 'Half', 'Fewer', 'won', 'lost'})

    def test_they_are_met_and_said(self):
        heads = {}
        for seed in range(60):
            c = city.new_city(seed=seed, opening=False)
            c['level'] = 6
            c['at'] = 'the-underveil'
            for _ in range(14):
                if c['over']:
                    break
                c['at'] = 'the-underveil'
                out = city.act(c, 'sleep') if not nights.now(c) else []
                for x in out:
                    if x.startswith('In the night. '):
                        heads.setdefault(seed, []).append(x[:60])
                while nights.now(c):
                    self.assertTrue(all(o['label'] for o in nights.options(c)))
                    out = city.act(c, nights.bot_pick(c, 'loud' if seed % 2 else 'careful'))
                    self.assertFalse(any('{' in x for x in out), out)
        again = [h for h in heads.values() if len(h) > 1]
        self.assertTrue(again)
        for h in again:
            self.assertEqual(len(set(h[:5])), len(h[:5]), h)


    def test_the_great_fight_says_who_went_down(self):
        n = 0
        for seed in range(40):
            c = city.new_city(seed=seed, opening=False)
            c['level'] = 10
            for h in c['crew']:
                h['hp'] = max(1, h['hp'] // 2)
            out = []
            end = nights.great(c, [13, 8, 8], ['a', 'b', 'c'], 'them', 'north', 'x', out)
            while end is None:
                out = []
                end = nights.stand(c, 'press', out)[1]
            last = [x for x in out if x.startswith('THE FIGHT')][-1] if any(x.startswith('THE FIGHT') for x in out) else ''
            self.assertNotIn('of you went down', last)
            n += 'went down' in last and 'nobody' not in last
        self.assertTrue(n > 10, n)


class Deeds(unittest.TestCase):
    def test_what_each_of_them_did_is_counted_once(self):
        import random
        for seed in range(6):
            c = city.new_city(seed=seed, opening=False)
            r = random.Random(seed)
            asked = 0
            for _ in range(60):
                o = [x['cmd'] for x in city.options(c) if x.get('cmd')]
                out = city.act(c, r.choice(o))
                asked += sum(1 for x in out if x.startswith('[ROLL] ') and ('SUCCESS' in x or 'FAILED' in x))
            D = c.get('deeds') or {}
            self.assertEqual(sum(v['Tried'] for v in D.values()), asked)
            self.assertLessEqual(len(D), 4)
            for ln in tally.city_lines(c):
                self.assertRegex(ln, r'(; |: )(never went down|went down \w+( times)?)\.$')
            if D:
                self.assertIn('WHAT EACH OF YOU HAS DONE', [p[0] for p in city.journal_pages(c)])

    def test_a_fight_is_counted_from_its_log(self):
        class F:
            crew = [{'name': 'Jonah'}, {'name': 'Marcus'}]
            log = ['Jonah hits a man for 12', "Jonah's grenade: a man takes 6", 'a man hits Marcus for 9', "Jonah's medkit: Marcus gets 7 back", 'Marcus is down']
        c = {'crew': F.crew}
        f = F()
        tally.fought(c, f)
        tally.fought(c, f)
        self.assertEqual((c['deeds']['Jonah']['Dealt'], c['deeds']['Jonah']['Best'], c['deeds']['Jonah']['Back'], c['deeds']['Marcus']['Fell']), (18, 12, 7, 1))


if __name__ == '__main__':
    unittest.main()

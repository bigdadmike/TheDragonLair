"""RIFT-26 (NetRunner 12-15 push 3): KEY-1 A either/or (Gandor 12:10, Shakespeare 12:15); act-end flags to the log; dive and upkeep lines."""
import os, random, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from phoenix import city, needs

D = city.load()


def C(credits, seed=7):
    c = city.new_city(D, seed=seed, credits=credits)
    while c['day'] < 5:
        city.act(c, 'sleep')
    c['credits'] = credits
    return c


def labels(c):
    return {o['cmd']: o['label'] for o in city.options(c) if o['cmd'] and o['cmd'].startswith('need KEY-1')}


class Key1(unittest.TestCase):
    def test_two_buttons_with_the_words(self):
        L = labels(C(340))
        self.assertIn('A: Pay it in credits.', L['need KEY-1 A1'])
        self.assertIn('300 credits, counted out', L['need KEY-1 A1'])
        self.assertIn('A: Owe him the favour.', L['need KEY-1 A2'])
        self.assertNotIn('need KEY-1 A', L)

    def test_no_pay_button_when_you_cannot(self):
        self.assertEqual(sorted(k for k in labels(C(100)) if k.endswith(('A1', 'A2'))), ['need KEY-1 A2'])

    def test_never_both(self):
        for seed in range(1, 25):
            c = C(340, seed); out = '\n'.join(city.act(c, 'need KEY-1 A1'))
            self.assertIn('Paid: 300 credits.', out); self.assertNotIn('FAVOUR-OWED', needs.start(c)['flags'])
            c = C(340, seed); out = '\n'.join(city.act(c, 'need KEY-1 A2'))
            self.assertNotIn('Paid:', out); self.assertIn('FAVOUR-OWED', needs.start(c)['flags']); self.assertEqual(c['credits'] >= 340 - 40, True)

    def test_old_single_A_still_plays(self):
        c = C(340); out = '\n'.join(city.act(c, 'need KEY-1 A'))
        self.assertIn('Paid: 300 credits.', out)


class Lines(unittest.TestCase):
    def test_act_end_flags_go_to_the_log(self):
        c = C(340); n = needs.start(c); n['flags'] = ['FAVOUR-OWED', 'BRANNOCK-ANSWER=B']
        out = needs.end_act(c)
        self.assertTrue(any(l.startswith('Act 1 is over.') for l in out))
        self.assertFalse(any('Flags carried' in l for l in out))
        self.assertTrue(any('BRANNOCK-ANSWER=B' in l for l in n['log']))

    def test_upkeep_short_line(self):
        c = city.new_city(D, seed=3, credits=0)
        out = city.act(c, 'sleep')
        self.assertTrue(any('and you had 0. Somebody sleeps badly.' in l for l in out), out)


class Mutation(unittest.TestCase):
    def test_a_mutation_is_named(self):                               # RIFT-28 (Shakespeare 12:20, 11)
        from phoenix import rules
        h = {'name': 'Flavia', 'strain': 19}
        x = rules.add_strain(h, rules.Dice(1), 1, why='test')[0]
        self.assertTrue(x['mutated'])
        t = rules.mut_text(x)
        self.assertIn('The gift: ', t); self.assertIn('The mark: ', t)
        self.assertEqual(h['mutation_list'][0]['Gift'], x['gift'])
        self.assertEqual(h['mutations'], 1)


if __name__ == '__main__':
    unittest.main()

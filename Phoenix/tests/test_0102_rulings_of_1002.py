"""0.10.2: Gandor's rulings of 12-23 10:02 (a street fight stops once and asks; the switch learns) and NetRunner's five finds of 10:05."""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from phoenix import city, flaws, nights, paths, rules            # noqa: E402


def night(kind='kill', seed=3, level=8):
    c = city.new_city(seed=seed, crew=rules.new_crew(level=level))
    c['level'], c['flux'][c['at']] = level, 0
    c['nights'] = [{'kind': kind, 'what': kind, 'at': c['at'], 'when': 'morning', 'faction': 'Syndicate', 'n': 0, 'ranks': nights.street_ranks(level) if kind == 'street' else city.kill_squad_ranks(level)}]
    return c


def again(c):
    return city.from_plain(json.loads(json.dumps(city.to_plain(c))))


def cmds(c):
    return [o['cmd'] for o in city.options(c) if o['cmd']]


class TheStreetAsks(unittest.TestCase):
    def test_two_rounds_and_then_three_buttons_kept_in_a_save(self):
        c = night()
        out = city.act(c, 'night fight')
        self.assertIn('Round 2.', out)
        self.assertNotIn('Round 3.', out)
        self.assertTrue(set(cmds(c)) <= {'night press', 'night hold', 'night cover'})
        self.assertGreater(len(cmds(c)), 1)
        b = again(c)
        self.assertEqual([o['label'] for o in city.options(b)], [o['label'] for o in city.options(c)])
        one, two = city.act(c, cmds(c)[1]), city.act(b, cmds(b)[1])
        self.assertEqual(one, two)                                   # the same dice, kept or not
        self.assertEqual(sum(x.startswith('THE FIGHT') for x in one), 1)
        self.assertFalse(nights.now(c))

    def test_it_ends_as_a_fight_that_nobody_stopped(self):
        """Press gives both sides 2; so hold with nobody hurt is not it either. Only the count of rounds, the money and the day are looked at here."""
        for kind in ('street', 'pressure', 'kill'):
            for seed in range(12):
                c = night(kind, seed)
                c['nights'][0]['faction'] = None if kind == 'street' else 'Syndicate'
                was = c['credits']
                out = city.act(c, 'night fight')
                if nights.now(c):
                    self.assertIn('Still standing', out[-1])
                    out += city.act(c, 'night press')
                end = next(x for x in out if x.startswith('THE FIGHT'))
                self.assertFalse(nights.now(c))
                if kind != 'kill' and 'WON' in end:
                    self.assertEqual(c['credits'], was + 10 * 3)

    def test_the_hollowback_does_not_stop(self):
        self.assertEqual(nights.ASKS, ('street', 'pressure', 'kill', 'ice'))          # 0.10.3: the sledges too
        for who in list(nights.WHO.values()) + list(nights.SENT.values()):
            self.assertRegex(nights.one_of(who, 1), '^the second ')

    def test_what_stood_still_stands_after_the_question(self):
        """The field, the box and whoever was surprised once: a fight that went on was a new one until now."""
        c = night()
        f = rules.Fight(c['crew'], [rules.foe(9, 'x')], dice=c['dice'], bag=c['bag'] if 'bag' in c else {})
        f.fielded, f.wary, f.breaches, f.log, f.rnd = c['crew'][3]['name'], ['Marcus Antonius'], 1, ['a', 'b'], 2
        g = nights.go_on(c, json.loads(json.dumps(nights.keep(f))), stand='hold', covered=None)
        self.assertEqual((g.fielded, g.wary, g.breaches, g.log, g.rnd, g.stand), (f.fielded, f.wary, 1, ['a', 'b'], 2, 'hold'))


class TheChair(unittest.TestCase):
    def test_who_holds_the_shaft_is_the_preludes_clock(self):
        from phoenix import favour, needs
        for n, who in ((8, 'Syndicate'), (7, 'Resistance'), (0, 'Resistance')):
            c = city.from_prelude({'Seed': 2, 'Crew': [], 'Flags': [], 'Clocks': {'Syndicate': n, 'Splinter': 1, 'Abyss': 4}})
            self.assertEqual(needs.start(again(c))['holder'], who)
            s = needs.start(c)
            s['flags'].append('FAVOUR-OWED')
            s['day']['KEY'] = c['day'] - 3
            out = []
            favour.dawn(c, out)
            self.assertEqual('Syndicate scarf' in out[0], who == 'Syndicate', out)
            self.assertEqual(favour.on_wall(c)[0]['who'], who)
        self.assertEqual(needs.start(city.new_city(seed=1))['holder'], 'Syndicate')


class TheSwitchLearns(unittest.TestCase):
    def test_three_harder_each_time(self):
        self.assertEqual(paths.LEARNS, 3)
        self.assertIn('3 harder for each time it has worked', paths.LINES['Null-Tech', 'Saboteur'][2] if hasattr(paths, 'LINES') else ' '.join(paths.WORDS['Null-Tech', 'Saboteur']))


class NetRunnersFive(unittest.TestCase):
    def test_a_tenth_is_a_tenth(self):
        c = night()
        c['nights'] = []
        h = c['crew'][0]
        h.setdefault('own', {})
        flaws_of = flaws.has
        self.addCleanup(setattr, flaws, 'has', flaws_of)
        self.addCleanup(setattr, flaws, 'save', flaws.save)
        flaws.has, flaws.save = (lambda p, f: p is h and f == 'Greed'), (lambda *a, **k: False)
        for got, n in ((40, 4), (10, 1), (250, 25)):
            h.pop('bought', None)
            c['credits'] = 1000
            flaws.paid(c, got, [])
            self.assertEqual(c['credits'], 1000 - n)

    def test_affinity_first_and_the_d20_for_the_rest(self):
        ch = rules.new_character('jonah', 8) if hasattr(rules, 'new_character') else rules.new_crew(level=8)[2]
        ch['bp'] = 0
        on, has = paths.on, rules.grow.has
        self.addCleanup(setattr, paths, 'on', on)
        self.addCleanup(setattr, rules.grow, 'has', has)
        paths.on = lambda p, name, lv=0: name == 'Corruption Embodied'
        rules.grow.has = lambda p, name: name == 'Breach Affinity'
        rolled = []

        class D(rules.Dice):
            def d(self, n, s, what=''):
                if what == 'Corruption Embodied':
                    rolled.append(1)
                    return 20
                return rules.Dice.d(self, n, s, what)
        r = rules.spend_bp(ch, D(1), 3)
        self.assertEqual((r['kept'], len(rolled), r['strain']), (3, 2, []))


if __name__ == '__main__':
    unittest.main()

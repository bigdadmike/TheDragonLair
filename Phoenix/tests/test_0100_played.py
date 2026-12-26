"""0.10.0: what the second hand-played crew found (Tamsin Vole and three)."""
import os, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..'), os.path.join(HERE, '..', 'view'), HERE]
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
import pygame  # noqa: E402

import play  # noqa: E402
from phoenix import game  # noqa: E402


def key(k):
    return pygame.event.Event(pygame.KEYDOWN, key=k, unicode=' ' if k == pygame.K_SPACE else '', mod=0)


class Space(unittest.TestCase):
    def test_it_goes_on_and_never_chooses(self):
        """The second Space after a page of reading had picked the first way in, and the third had sent somebody after a runner."""
        pygame.init()
        v = play.View(pygame.display.set_mode((play.W, play.H)), game.new_game(7))
        game.act(v.st, 'crew:iconic')
        game.goto(v.st, 'part')
        for k in (pygame.K_SPACE, pygame.K_RETURN):
            v.reading = None
            before = v.st['Screen']
            self.assertGreater(len(v.options()), 1)
            v.key(key(k))
            self.assertEqual(v.st['Screen'], before)
            self.assertIn('Press a number', v.note[0])

    def test_nor_for_good_on_the_page_of_level_4(self):
        pygame.init()
        import growpage
        self.assertIsNone(growpage.key(key(pygame.K_SPACE), {}, {}))


class ThePrism(unittest.TestCase):
    def test_whoever_picked_it_up_looks_through_it(self):
        st = game.new_game(7)
        game.act(st, 'crew:iconic')
        self.assertEqual(game.holder(st)['Name'], st['Crew'][0]['Name'])      # a game kept before this
        st['Crew'][2]['Own'] = {'Flaws': ['Greed']}
        game.relic_reactions(st)
        self.assertEqual(game.holder(st)['Name'], st['Crew'][2]['Name'])


class AllFourMissed(unittest.TestCase):
    def setUp(self):
        from phoenix import flaws
        self.flaws, self.was = flaws, flaws.A_ROUND
        flaws.A_ROUND = 2

    def tearDown(self):
        self.flaws.A_ROUND = self.was

    def test_a_round_takes_one(self):
        from phoenix import rounds
        self.assertEqual(self.was, 1)
        self.assertIsNone(rounds.plan([0, 0, 0, 0], [1, 1, 1, 1], [.5, .6, .4, .3], 4, {'insp': [0, 1, 2, 3], 'tries': 1}))      # one alone would change nothing
        self.assertEqual(rounds.plan([1, 0, 0, 1], [1, 1, 1, 1], [.5, .6, .4, .3], 4, {'insp': [1, 2], 'tries': 1}), ('insp', 1))
        self.assertIsNone(rounds.plan([1, 0, 0, 1], [1, 1, 1, 1], [.5, .6, .4, .3], 4, {'insp': [1, 2], 'tries': 0}))
        self.flaws.A_ROUND = 1
        st = game.new_game(3)
        game.act(st, 'crew:iconic')
        for h in st['Crew']:
            h[self.flaws.key(h, 'Insp')] = 1
        st['Rolls'] = dict((h['Name'], i > 1) for i, h in enumerate(st['Crew']))
        self.assertEqual(len(game.again_who(st)), 2)
        st['Tries'] = 1
        self.assertEqual(game.again_who(st), [])

    def test_they_can_do_it_between_them(self):
        from phoenix import rounds
        none, one, sure = [0, 0, 0, 0], [1, 1, 1, 1], [.5, .6, .4, .3]
        self.assertEqual(rounds.plan(none, one, sure, 4, {'insp': [0, 1, 2, 3]}), ('insp', 1))
        self.assertIsNone(rounds.plan(none, one, sure, 4, {'insp': [2, 2]}))      # one of them, twice, is still one of four
        self.assertEqual(rounds.plan([1, 0, 0, 0], one, sure, 4, {'insp': [2]}), ('insp', 2))

    def test_and_in_the_prelude_they_are_asked(self):
        st = game.new_game(3)
        game.act(st, 'crew:iconic')
        names = [h['Name'] for h in st['Crew']]
        st['Rolls'] = dict((n, 0) for n in names)
        self.assertEqual(game.again_who(st), [])
        for h in st['Crew'][:2]:
            h[game.flaws.key(h, 'Insp')] = 1
        self.assertEqual([h['Name'] for h in game.again_who(st)], names[:2])
        st['Rolls'][names[0]] = 1
        self.assertEqual([h['Name'] for h in game.again_who(st)], names[1:2])
        st['Rolls'] = dict((n, 0) for n in names)
        st['Crew'][1][game.flaws.key(st['Crew'][1], 'Insp')] = 0
        self.assertEqual(game.again_who(st), [])


class DownThere(unittest.TestCase):
    def test_the_stairs_help_is_who_it_says(self):
        from phoenix import act2, city, own, paths, rules
        c = city.new_city(seed=4, crew=[rules.new_character(k, 8, own=dict(own.THE_FOUR[k], Path=paths.PATHS[own.THE_FOUR[k]['Class']][0], Flaws=['Claustrophobia'])) for k in ('marcus', 'flavia', 'jonah', 'nyx')])
        before = act2.stair_help(c, 'A2-5')
        for h in c['crew']:
            self.assertFalse(h.get('below'))
        paths.ground(c, True)
        self.assertEqual(before, act2.stair_help(c, 'A2-5'))

    def test_a_shaft_is_below_ground_wherever_the_city_says_you_are(self):
        """Oriel Crake, a Vaultshadow of level 6, climbed the last drop of Deep 43 with one die, and nobody could try anything again."""
        from phoenix import city, flaws, needs, paths
        from test_0100_flaws import made
        from phoenix import rules
        said = []
        for seed in range(12):
            o = dict(made('marcus', 'Oriel Crake', 'Greed'), Class='Vaultbreaker', Path='Vaultshadow')
            c = city.new_city(seed=seed, crew=[rules.new_character('marcus', 6, own=o)] + [rules.new_character(k, 6) for k in ('flavia', 'jonah', 'nyx')])
            c['auto_descent'] = True
            flaws.fresh(c['crew'][0])
            said += needs.descent(c, third=True)
            self.assertTrue(c['crew'][0].get('below'))
            paths.ground(c)
            self.assertTrue(c['crew'][0].get('below'))                   # they sleep at the engine: the Underveil
            c['at'] = 'the-melted-circuit'
            paths.ground(c)
            self.assertFalse(c['crew'][0].get('below'))
            self.assertIn(flaws.left(c['crew'][0]), (0, 1))
        self.assertTrue([x for x in said if 'Oriel Crake, A' in x and 'Vaultshadow' in x], [x for x in said if 'Oriel' in x][:12])
        self.assertTrue([x for x in said if 'Oriel Crake takes a breath' in x])


class TheNet(unittest.TestCase):
    def test_a_door_left_open_shows_in_a_check_round(self):
        """Meta-Virus Susceptibility did what it says in the net's fights, and nothing in the round before them."""
        st = game.new_game(7)
        game.act(st, 'crew:iconic')
        st['Part'] = next(i for i, p in enumerate(game.data('parts')['Parts']) if p.get('Dive'))
        h = dict(st['Crew'][0], Own={'Flaws': ['Meta-Virus Susceptibility']})
        self.assertEqual(game.lean(st, h, 'Constitution save'), (-1, 'Meta-Virus Susceptibility'))
        self.assertEqual(game.lean(st, h, 'Metasphere')[0], 0)
        self.assertEqual(game.lean(dict(st, Up=True), h, 'Wisdom save')[0], 0)
        st['Part'] = 0
        self.assertEqual(game.lean(st, h, 'Constitution save')[0], 0)


class Master(unittest.TestCase):
    def test_no_dc_and_no_odds_from_the_first_part_to_the_last(self):
        """The welcome says "DCs are never shown". The check rounds kept it; the node, the seal, the stabilizer and every hazard did not."""
        import random, re
        for seed in range(3):
            st, R = game.new_game(seed), random.Random(seed)
            game.act(st, 'crew:iconic')
            st['Style'], st['OwnDice'] = 'master', False
            game.goto(st, 'part')
            for _ in range(2500):
                o = game.options(st)
                if not o or st['Screen'] == 'end':
                    break
                for w, _c in o:
                    self.assertIsNone(re.search(r'\bDC\b|\d%', w), w)
                game.act(st, R.choice(o)[1])
                for w in st['Out']:
                    self.assertIsNone(re.search(r'\bDC \d', w), w)
            self.assertGreater(st['Part'], 8)


class Built(unittest.TestCase):
    def test_what_the_cities_call_built_is_built(self):
        """No fight in the three cities was with a construct, whatever the page said, so half of what a Saboteur learns was never of use."""
        from phoenix import act2, act3, rules
        for n in ('a warden of Deep 43', act2.FOES['karnak'][0]) + tuple(act3.S('Foes')):
            self.assertTrue(rules.foe(6, n)['construct'], n)
        self.assertFalse(rules.foe(6, 'the kill squad')['construct'])


class Hardened(unittest.TestCase):
    def test_no_die_is_said_where_none_was_rolled(self):
        from phoenix import rules
        w = rules.mut_said('Tamsin Vole', {'strain': 0, 'roll': 0, 'mutated': False, 'hardened': True})
        self.assertNotIn('d20', w)
        self.assertIn('Hardened', w)


class TheCityNet(unittest.TestCase):
    def dive(self):
        from phoenix import metasphere, rules
        d = metasphere.start(metasphere.generate('a|b'), rules.crew(8) if hasattr(rules, 'crew') else [rules.new_character(k, 8) for k in ('marcus', 'flavia', 'jonah', 'nyx')], seed='a|b')
        d['at'] = next(k for k, n in d['site']['nodes'].items() if n['kind'] == 'sentry')
        return metasphere, d

    def test_somebody_else_stands_where_one_came_apart(self):
        m, d = self.dive()
        m.act(d, 'attack')
        first = [f['n'] for f in d['fight']['foes']]
        d['fight']['foes'][0]['hp'] = 0
        out = m.act(d, 'run')
        self.assertIn('  Another light is lit already where %s stood.' % first[0], out)
        self.assertNotIn(first[0], [f['n'] for f in m._sentries(d)])

    def test_whose_net_it_is(self):
        from phoenix import city
        self.assertEqual(city.whose_net({'hit': 'Riftguard', 'dive': {'owner': 'company'}}), "the Riftguard's")
        self.assertEqual(city.whose_net({'hit': 'GridCorp', 'dive': {'owner': 'power'}}), "GridCorp's own")
        self.assertIsNone(city.whose_net({'hit': None, 'dive': {'owner': 'company'}}))


if __name__ == '__main__':
    unittest.main()

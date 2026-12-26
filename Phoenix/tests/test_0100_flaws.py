"""0.10.0, step 3: ten of the book's twelve Flaws, and the Heroic Inspiration each one is worth (Gandor 12-23 04:40)."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from phoenix import city, dice, flaws, game, metasphere, own, paths, rounds, rules


def made(k='marcus', name=None, *f):
    return dict(own.THE_FOUR[k], Name=name or own.THE_FOUR[k]['Name'], Path=paths.PATHS[own.THE_FOUR[k]['Class']][0], Flaws=list(f), Saw='a', Feels='b', Teacher='t', Fate='Alive', Power='The Syndicate', Owe='o', Thing='a coin', Bond='b')


def row(level=6, k='marcus', *f):
    return rules.new_character(k, level, own=made(k, None, *f))


def crew(level=6, *f):
    return [row(level, 'marcus', *f)] + [row(level, k) for k in ('flavia', 'jonah', 'nyx')]


def part(pid, *f):
    st = game.new_game(5)
    st['Style'], st['OwnDice'] = 'thick', False
    st['Crew'] = [game.make_hero(own.hero(made('marcus', None, *f)))] + [game.make_hero(x) for x in game.data('iconics')['Crew'][1:]]
    st['Part'] = next(i for i, p in enumerate(game.data('parts')['Parts']) if p['Id'] == pid)
    st['Memories'] = ['cs%d' % i for i in range(20)]
    game.goto(st, 'part')
    return st


class Faces(object):
    """The next d20s are these."""
    def __init__(self, *f):
        self.f, self.d, self.mine = list(f), dice.d, dice.mine

    def __enter__(self):
        dice.d = lambda s: self.f.pop(0) if s == 20 and self.f else self.d(s)

    def __exit__(self, *_):
        dice.d = self.d


class ThePage(unittest.TestCase):
    def page(self):
        st = game.new_game(3)
        st['Style'], st['OwnDice'], st['Screen'] = 'thick', False, 'crew'
        game.act(st, 'crew:own')
        game.act(st, 'own:n|4')
        game.act(st, 'own:next')
        for _ in range(20):
            if st['Own']['Page'] == 'flaws':
                return st
            if not own.done(st['Own']):
                game.act(st, 'own:suggest')
            game.act(st, 'own:next')
        self.fail(st['Own']['Page'])

    def test_one_two_or_none_and_the_third_puts_the_first_back(self):
        st = self.page()
        me = own.person(st['Own'])
        self.assertFalse(own.done(st['Own']))
        game.act(st, 'own:flaw|Greed')
        game.act(st, 'own:flaw|Debt')
        self.assertEqual(me['Flaws'], ['Greed', 'Debt'])
        game.act(st, 'own:flaw|Wanted')
        self.assertEqual(me['Flaws'], ['Debt', 'Wanted'])
        game.act(st, 'own:flaw|Debt')
        self.assertEqual(me['Flaws'], ['Wanted'])
        game.act(st, 'own:flaw|none')
        self.assertEqual(me['Flaws'], [])
        self.assertTrue(own.done(st['Own']))
        game.act(st, 'own:flaw|Bloodlust')
        self.assertEqual(me['Flaws'], [])

    def test_a_press_on_a_path_takes_it(self):
        """By hand: the card of a Path did nothing. The bots had only ever asked for a suggestion."""
        st = self.page()
        st['Own']['Page'] = 'path'
        me = own.person(st['Own'])
        a, b = paths.PATHS[me['Class']]
        for p in (a, b):
            game.act(st, 'own:pick|Path|' + p)
            self.assertEqual(me['Path'], p)
        other = next(k for c, two in paths.PATHS.items() if c != me['Class'] for k in two)
        game.act(st, 'own:pick|Path|' + other)
        self.assertEqual(me['Path'], b)

    def test_whoever_lets_the_game_fill_it_in_has_none(self):
        st = self.page()
        own.person(st['Own'])['Flaws'] = None
        game.act(st, 'own:all')
        self.assertEqual(own.person(st['Own'])['Flaws'], [])

    def test_the_four_have_none(self):
        self.assertEqual([len(flaws.kept(h)) for h in rules.new_crew(level=6)], [0] * 4)
        self.assertEqual([len(flaws.kept(game.make_hero(h))) for h in game.data('iconics')['Crew']], [0] * 4)


class Inspiration(unittest.TestCase):
    def test_one_a_part_and_with_two_flaws_one_more(self):
        for f, n in ((('Greed',), 1), (('Greed', 'Debt'), 2), ((), 0)):
            st = part('p2', *f)
            h = st['Crew'][0]
            self.assertEqual(flaws.left(h), n)
            for k in range(n):
                flaws.spend(h)
            self.assertEqual(flaws.left(h), 0)
            game.goto(st, 'part')                                    # the same Part again, after a cut: nothing new
            self.assertEqual(flaws.left(h), 0)
            st['Part'] += 1
            game.goto(st, 'part')
            self.assertEqual(flaws.left(h), n)

    def round_(self, st, face):
        for _ in range(12):
            o = game.options(st)
            if st.get('Again') == 'ask' or st['Screen'] not in ('part', 'assign'):
                return o
            c = next((c for w, c in o if c.startswith('pick:')), o[0][1])
            f = face if 'Marcus' in c else 19
            with Faces(f, f):
                game.act(st, c)
        self.fail(st['Screen'])

    def test_a_miss_can_be_rolled_again_once_and_only_where_it_matters(self):
        st = part('p2', 'Greed')
        o = self.round_(st, 2)
        self.assertEqual([c for _, c in o], ['again:Marcus Antonius', 'again:no'], o)
        n = sum(st['Rolls'].values())
        with Faces(19, 19):
            game.act(st, 'again:Marcus Antonius')
        self.assertEqual(flaws.left(st['Crew'][0]), 0)
        self.assertEqual(sum(st['Rolls'].values()), n + 1)
        self.assertEqual(st['Screen'], 'outcome')
        self.assertNotIn('Again', st)

    def test_the_first_roll_did_not_happen_in_the_net_either(self):
        """Played: Bex Harrow rolled it again and made it, and went into the fight six Integrity short."""
        st = part('p3', 'Greed')
        o = self.round_(st, 2)
        self.assertIn('again:Marcus Antonius', [c for _, c in o])
        h = st['Crew'][0]
        self.assertLess(h['Integrity'], game.integrity_max(h))
        with Faces(19, 19):
            game.act(st, 'again:Marcus Antonius')
        self.assertEqual(h['Integrity'], game.integrity_max(h))
        self.assertNotIn('Fed', st)

    def test_at_the_table_of_the_intermission_too(self):
        """Played: "any one d20 of yours, rolled again", and a round of the safehouse could not be."""
        for say, left in (('down:again', 0), ('down:let', 1)):
            st = part('p5', 'Greed')
            if not game.part(st).get('Downtime'):
                st['Part'] = next(i for i, x in enumerate(game.data('parts')['Parts']) if x.get('Downtime'))
                game.goto(st, 'part')
            game.act(st, 'rest:none')
            c = game.options(st)[0][1]
            with Faces(2, 2):
                game.act(st, c)
            self.assertEqual([k for _, k in game.options(st)][:2], ['down:again', 'down:let'], st['Out'])
            with Faces(19, 19):
                game.act(st, say)
            self.assertEqual(flaws.left(st['Crew'][0]), left)
            self.assertNotIn('Downed', st)
            self.assertNotIn('Marcus', game.options(st)[0][0])

    def test_or_let_lie(self):
        st = part('p2', 'Greed')
        self.round_(st, 2)
        game.act(st, 'again:no')
        self.assertEqual((st['Screen'], flaws.left(st['Crew'][0])), ('outcome', 1))

    def test_nobody_is_asked_after_a_clean_round(self):
        st = part('p2', 'Greed')
        self.round_(st, 19)
        self.assertEqual(st['Screen'], 'outcome')

    def test_with_your_own_dice(self):
        st = part('p2', 'Greed')
        st['OwnDice'] = True
        for _ in range(16):
            if st.get('Again') == 'ask':
                break
            o = game.options(st)
            game.act(st, ('typed:2' if 'Marcus' in st['RollFor'] else 'typed:19') if st['Screen'] == 'roll' else next((c for w, c in o if c.startswith('pick:')), o[0][1]))
        game.act(st, 'again:Marcus Antonius')
        self.assertEqual((st['Screen'], st['RollFor']), ('roll', 'Marcus Antonius'))
        game.act(st, 'unpick:')
        self.assertEqual(st['Screen'], 'roll')                       # it has been spent: it is rolled
        game.act(st, 'typed:20')
        self.assertEqual(st['Rolls'].get('Marcus Antonius'), 2)
        self.assertEqual(st['Screen'], 'outcome')

    def test_in_a_fight_it_is_held_ready(self):
        st = part('p2', 'Greed')
        st['FightNext'] = {'Id': next(k for k, f in game.data('parts')['Fights'].items() if not f.get('Dive'))}
        game.fight_start(st)
        st['Screen'] = 'fight'
        h = st['Crew'][0]
        self.assertIn('insp', [c for _, c in game.options(st)])
        game.act(st, 'insp')
        self.assertEqual((flaws.left(h), h['Arm']), (1, True))
        self.assertNotIn('insp', [c for _, c in game.options(st)])
        with Faces(2, 19):
            game.act(st, 'atk:0')
        self.assertEqual(flaws.left(h), 0)
        self.assertNotIn('Arm', h)
        self.assertIn('HIT', ' '.join(st['Out']))

    def test_the_odds_of_a_city_round_are_the_odds(self):
        """Every button's number, with a Heroic Inspiration or two in it, against forty thousand rounds."""
        for f in (('Greed',), ('Greed', 'Debt'), ('Paranoia',)):
            C = crew(6, *f)
            flaws.fresh(C[0])
            es = rounds.entries(C, ['Tech', 'Stealth'])
            want = rounds.chances(es, 17, True)
            D, got, N = rules.Dice(7), {}, 8000
            for _ in range(N):
                flaws.fresh(C[0])
                b = rounds.roll(D, es, 17, [], True)[0]
                got[b] = got.get(b, 0) + 1
            full = float(want['clean'] + want['works'])
            self.assertAlmostEqual(got.get('FULL', 0) / N, full, delta=.02)
            self.assertAlmostEqual(got.get('HALF', 0) / N, float(want['cost']), delta=.02)


class WhatTheyCost(unittest.TestCase):
    def test_paranoia_neither_helps_nor_is_helped(self):
        C = crew(6, 'Paranoia')
        for skills in (['Tech'], ['Stealth'], ['Persuasion'], ['Vaultlore']):
            self.assertNotIn(0, rounds.pair(rounds.entries(C, skills)))
        st = part('p2', 'Paranoia')
        for _ in range(8):
            o = game.options(st)
            self.assertFalse([c for _, c in o if c.startswith('help:') and 'Marcus' in c])
            if st['Screen'] == 'outcome':
                break
            game.act(st, next((c for w, c in o if c.startswith('pick:')), o[0][1]))

    def test_the_walls(self):
        h = row(6, 'marcus', 'Claustrophobia')
        self.assertEqual(getattr(rules.skill_bonus(h, 'Perception'), 'lean', 0), 0)
        h['under'] = True
        self.assertEqual(getattr(rules.skill_bonus(h, 'Perception'), 'lean', 0), -1)
        self.assertEqual(getattr(rules.skill_bonus(h, 'Stealth'), 'lean', 0), 0)
        st = part('p10', 'Claustrophobia')
        self.assertEqual(game.lean(st, st['Crew'][0], 'Perception')[0], -1)
        st = part('p2', 'Claustrophobia')
        self.assertEqual(game.lean(st, st['Crew'][0], 'Perception')[0], 0)

    def test_the_implants(self):
        for face, off in ((2, True), (19, False)):
            with Faces(face):
                st = part('p2', 'Cybernetic Dependency')
            h = st['Crew'][0]
            self.assertEqual(bool(h.get('Shaky')), off)
            self.assertEqual(game.lean(st, h, 'Stealth')[0], -1 if off else 0)
            game.long_rest(st)
            self.assertFalse(h.get('Shaky'))

    def test_the_net(self):
        h = row(6, 'nyx', 'Meta-Virus Susceptibility', 'Digital Addiction')
        self.assertEqual(flaws.lean(h, 'net save')[0], -1)
        c = city.new_city(seed=4, crew=[h] + crew(6)[:3])
        h['dived'], n = True, 0
        out = []
        flaws.after_dive(c, out)
        self.assertNotIn('dived', h)
        self.assertTrue(out[-1].strip().startswith('Nyx'))
        h['drawn'] = True
        self.assertEqual(getattr(rules.skill_bonus(h, 'Investigation'), 'lean', 0), -1)
        flaws.dawn(c, out)
        self.assertFalse(h.get('drawn'))

    def test_a_breach_point_goes_wide_one_time_in_six(self):
        h = row(6, 'flavia', 'Ley Line Dissonance')
        self.assertEqual([flaws.astray(h, lambda: n) for n in range(1, 7)], [True] + [False] * 5)
        self.assertFalse(flaws.astray(row(6, 'flavia'), lambda: 1))

    def test_the_debt_is_asked_for_every_fifth_day_and_ends(self):
        c = city.new_city(seed=4, crew=crew(6, 'Debt'), credits=2000)
        h, out = c['crew'][0], []
        for day in range(4, 60):
            c['day'] = day
            flaws.dawn(c, out)
        self.assertEqual((h['debt'], c['credits']), (0, 1000))
        self.assertEqual(sum('that was the last of it' in x for x in out), 1)
        c = city.new_city(seed=4, crew=crew(6, 'Debt'), credits=0)
        c['day'] = 5
        flaws.dawn(c, [])
        self.assertEqual(c['crew'][0]['debt'], 1010)

    def test_a_new_level_does_not_make_the_debt_whole_again(self):
        old = crew(7, 'Debt')
        old[0]['debt'] = 900
        self.assertEqual(rules.resheet(old, 8)[0]['debt'], 900)

    def test_wanted_once_in_a_city(self):
        c = city.new_city(seed=4, crew=crew(6, 'Wanted'))
        got = []
        for day in range(4, 30):
            c['day'] = day
            got += [e for e in [flaws.wanted(c)] if e]
        self.assertEqual(len(got), 1)
        self.assertEqual(got[0]['face'], 'Marcus Antonius')
        self.assertIsNone(flaws.wanted(city.new_city(seed=4, crew=crew(6))))

    def test_greed_after_a_job(self):
        c = city.new_city(seed=4, crew=crew(6, 'Greed'), credits=300)
        lost = 0
        for day in range(5, 45):
            c['day'], c['credits'], out = day, 300, []
            flaws.paid(c, 200, out)
            self.assertIn(300 - c['credits'], (0, 20))
            lost += c['credits'] < 300
            flaws.paid(c, 200, out)                                   # once a day
            self.assertIn(300 - c['credits'], (0, 20))
        self.assertTrue(8 < lost < 32, lost)

    def test_every_flaw_says_what_it_costs_on_the_card(self):
        for f in flaws.FLAWS:
            t = flaws.lines(row(6, 'marcus', f))
            self.assertTrue(t[0].startswith(f + ': '))
            self.assertIn('Heroic Inspiration', t[-1])


if __name__ == '__main__':
    unittest.main()

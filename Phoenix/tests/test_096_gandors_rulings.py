"""0.9.6: Gandor's rulings of 12-23, 03:08, on Rift 0.9.5."""
import copy, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from phoenix import act3, city, dice, game, gifts, moves, nights, own, rules


def prelude(seed=5, fight='p6'):
    st = game.new_game(seed)
    st['Style'] = 'thick'
    st['Crew'] = [game.make_hero(h) for h in game.data('iconics')['Crew']]
    st['Part'] = next(i for i, p in enumerate(game.data('parts')['Parts']) if p['Id'] == fight.split('-')[0])
    st['FightNext'] = {'Id': next(k for k in game.data('parts')['Fights'] if k.startswith(fight))}
    game.fight_start(st)
    st['Screen'] = 'fight'
    return st


class Squads(unittest.TestCase):
    def test_a_squad_is_heavier_on_calm_ground_and_says_so(self):
        c = city.new_city(seed=3)
        c['level'] = 8
        calm = next(d for d, n in c['flux'].items() if not city.breach_in(c, d))
        thin = calm
        x = {'kind': 'kill', 'what': '', 'at': calm, 'when': 'dawn', 'faction': 'Syndicate', 'ranks': [8, 7, 7]}
        self.assertEqual(nights.heavy(c, x)['ranks'], [9, 9, 9])
        self.assertEqual(x['ranks'], [8, 7, 7])
        c['nights'] = [x]
        self.assertIn('rank 9, 9, 9', nights.options(c)[0]['label'] + ''.join(o['label'] for o in nights.options(c)))
        c['flux'][thin] = 9
        self.assertTrue(city.breach_in(c, thin))
        self.assertEqual(nights.heavy(c, x)['ranks'], [9, 9, 8] if city.breach_in(c, thin)[0] > 1 else [9, 8, 7])       # 0.10.2
        c['level'] = 5
        c['flux'][calm] = 0
        self.assertEqual(nights.heavy(c, dict(x, ranks=[2, 2, 2]))['ranks'], [2, 2, 2])

    def test_somebody_is_down_as_often_as_before_the_moves(self):
        for level in (6, 8, 10):
            n, down = 700, 0
            for s in range(n):
                f = rules.Fight(rules.new_crew(level=level), [rules.foe(r, 'a kill squad', 'thick') for r in city.CALM[level]], dice=rules.Dice(s))
                f.run()
                down += f.downs > 0
            self.assertTrue(.30 < down / n < .46, (level, down / n))

    def test_the_last_fights_of_part_one(self):
        self.assertEqual((act3.LAST, act3.LIGHT, act3.RIVAL), ([15, 10, 10], [12, 11, 10], [12, 12, 11]))


class TheMedPatch(unittest.TestCase):
    def test_anybody_puts_one_on_anybody_and_the_medic_too(self):
        st = prelude()
        self.assertFalse(any(c == 'dress' for _, c in game.options(st)))
        st['Patches'] = 2
        self.assertFalse(any(c == 'dress' for _, c in game.options(st)))        # nobody is under half
        h = game.current(st)
        low = next(x for x in st['Crew'] if x is not h)
        low['Hp'], low['Down'] = 0, True
        label = next(t for t, c in game.options(st) if c == 'dress')
        self.assertIn('they are up again', label)
        for x in st['Fight']['Foes']:
            x['Atk'] = -30
        game.act(st, 'dress')
        self.assertFalse(low['Down'])
        self.assertGreaterEqual(low['Hp'], 4)
        self.assertEqual(game.patches(st), 1)

    def test_not_in_the_net_where_there_are_no_bodies(self):
        st = prelude()
        st['Patches'], st['Fight']['Dive'] = 2, True
        st['Crew'][1]['Hp'] = 1
        self.assertIsNone(game.to_dress(st))


class HighAffinity(unittest.TestCase):
    def test_the_breach_knows_them(self):
        st = prelude(fight='p12')
        for h in st['Crew']:
            h['Affinity'], h['Hp'], h['MaxHp'] = 'High', 90, 90
        st['Crew'][0]['Affinity'] = 'Moderate'
        st['Out'] = []
        game.hazard(st, game.data('parts')['Fights']['p12-abyss']['Hazard'])
        rolls = [x for x in st['Out'] if x.startswith('[ROLL]')]
        self.assertIn('vs DC 13', rolls[0])
        self.assertNotIn('the breach knows them', rolls[0])
        self.assertTrue(all('vs DC 13' in x and 'one die more, since the breach knows them' in x for x in rolls[1:]))      # 0.9.7: a die, not the DC
        st['Out'] = []
        game.hazard(st, dict(game.data('parts')['Fights']['p12-abyss']['Hazard'], Name='Firewall surge'))
        self.assertFalse(any('knows them' in x for x in st['Out'] if x.startswith('[ROLL]')))

    def test_in_the_city_it_burns_them_more(self):
        def burned(aff):
            got = 0
            for s in range(300):
                c = rules.new_crew(level=6)
                for h in c:
                    h['affinity'], h['hp'], h['hp_max'] = aff, 500, 500
                f = rules.Fight(c, [dict(rules.foe(6, 'a man', 'thick'), hp=9999, atk=-50)], hazard=(1, 13, 2, 6), dice=rules.Dice(s))
                for _ in range(4):
                    f.round()
                got += f.burned
            return got
        self.assertGreater(burned('High'), burned('Low') * 1.3)
        h = rules.new_crew(level=6)[0]
        self.assertFalse(gifts.lines(h))
        self.assertIn('one die more', gifts.lines(dict(h, affinity='High'))[0])


class TheFightInOneLine(unittest.TestCase):
    def test_how_many_and_who_went_down(self):
        self.assertEqual([nights.against(a, b) for a, b in (('a scavver', [5, 5, 5]), ('a warden of Deep 43', [6, 5]), ('a masked cell hand', [1]), ('the Ley-Guard', [7, 7, 7]), ('a man', [1, 1]),
                                                            ('the dust on the stair', [8, 8]), ('the other bidders', [8, 8]))],
                         ['three scavvers', 'two wardens of Deep 43', 'a masked cell hand', 'three of the Ley-Guard', 'two men', 'the dust on the stair', 'two of the other bidders'])

        class F:
            log, downs = ['Ilse Quist is down', 'x hits y', 'Sable Wren is down'], 2
        self.assertEqual(nights.fell(F), ', Ilse Quist and Sable Wren went down')
        F.downs = 3
        self.assertEqual(nights.fell(F), ', 3 of you went down')
        F.downs = 0
        self.assertEqual(nights.fell(F), ', nobody went down')


class ShadowStrike(unittest.TestCase):
    def test_every_time_they_step_out_of_sight(self):
        self.assertTrue(game.SHADOW_AGAIN)


if __name__ == '__main__':
    unittest.main()

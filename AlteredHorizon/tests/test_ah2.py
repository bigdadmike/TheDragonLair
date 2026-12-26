"""AH-3: Gandor's H1 core loop (watches, three beats, heat per power, the bill), the looks, Shakespeare's words."""
import os
import random
import re
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'tools'))
from altered import career, city, dice, game, looks  # noqa: E402
import bot  # noqa: E402


def person(seed=7, style='thick', dice_='game', edge='runner'):
    c = career.new(seed)
    for v in ['go', style, dice_, 'Vex', 'street', 'keep', edge]:
        assert career.answer(c, v), v
    return c


class Loop(unittest.TestCase):
    def test_no_dead_end_and_nobody_dies_by_random_play(self):
        for seed in range(10):
            st = game.new(person(seed))
            r = random.Random(seed)
            for _ in range(1500):
                if st['Over']:
                    break
                o = [x for x in game.options(st) if x[1] != 'no']
                self.assertTrue(o, 'a screen with no way on: %s' % st['Screen'])
                game.command(st, r.choice(o)[1])
                self.assertGreaterEqual(st['Creds'], 0)
                self.assertLess(st['Hurt'], game.HURT_MAX)
                self.assertTrue(0 <= st['Watch'] < 3)
                self.assertTrue(all(0 <= h <= 10 for h in st['Heat'].values()))

    def test_four_doors_and_every_button_says_its_cost(self):
        st = game.new(person(3))
        self.assertEqual([c for _, c in game.options(st)], ['board', 'street', 'room', 'move'])
        game.command(st, 'board')
        for t, c in game.options(st):
            if c.startswith('take:run:'):                                    # H1 10 (NetRunner): a fixer's run is the whole night
                self.assertIn('THE WHOLE NIGHT', t)
            elif c.startswith('take:'):
                self.assertIn('2 watches', t)
                self.assertEqual(len(re.findall(r'\d+%', t)), 3)             # best odds on each of the three beats
        game.command(st, next(c for _, c in game.options(st) if c.startswith('take:')))
        for t, c in game.options(st):
            self.assertRegex(t, r'\d+%\)\. A miss: (LOUD|HURT)')

    def test_a_job_is_three_beats_two_watches_and_pays_by_tier(self):
        st = game.new(person(3))
        game.command(st, 'board')
        game.command(st, next(c for _, c in game.options(st) if c.startswith('take:')))
        j = dict(st['Job'])
        self.assertEqual(j['Pay'], game.pay_for(game.here(st), j['Tier']))
        for _ in range(3):
            st['Own'].append(20)
            game.command(st, game.options(st)[0][1])
        self.assertIsNone(st['Job'])
        self.assertEqual((st['Night'], st['Watch']), (1, 2))
        self.assertEqual(st['Creds'], 100 + j['Pay'])

    def test_two_misses_blow_the_job_and_loud_is_heat_with_that_power(self):
        st = game.new(person(3))
        game.command(st, 'board')
        game.command(st, next(c for _, c in game.options(st) if c.startswith('take:')))
        power, t = st['Job']['Power'], st['Job']['Tier']
        for _ in range(2):
            st['Own'].append(1)
            game.command(st, next(c for _, c in game.options(st) if c.endswith(':loud')))
        self.assertIsNone(st['Job'])
        self.assertEqual(st['Blown'], 1)
        self.assertEqual(st['Creds'], 100)
        self.assertEqual(st['Heat'][power], min(10, 2 * game.loud({'Tier': t, 'Mood': game.here(st)['Mood']})))

    def test_story_forgives_the_first_miss_each_night(self):
        st = game.new(person(5, style='story'))
        game.command(st, 'board')
        game.command(st, next(c for _, c in game.options(st) if c.startswith('take:')))
        st['Own'].append(1)
        out = game.command(st, game.options(st)[0][1])
        self.assertTrue(any('looks the other way' in l for l in out))
        self.assertEqual((st['Hurt'], sum(st['Heat'].values())), (0, 0))

    def test_the_bill_and_heat_cooling_elsewhere(self):
        st = game.new(person(4))
        st['Creds'] = 1000
        st['Heat'] = {'somebody else': 4}
        for _ in range(7):
            game.command(st, 'room')
            game.command(st, 'sleep')
        self.assertEqual(st['Night'], 8)
        self.assertEqual(st['Creds'], 1000 - game.BILL)
        self.assertEqual(st['Paid'], 1)
        self.assertEqual(st['Heat']['somebody else'], 0)

    def test_a_careful_player_meets_most_bills(self):
        met = sum(1 for s in range(30) if (lambda r: r['Over'] or r['Paid'] >= 3)(bot.play(s, 28, 'story')))
        self.assertGreaterEqual(met, 27)

    def test_own_die(self):
        st = game.new(person(5, dice_='mine'))
        game.command(st, 'board')
        game.command(st, next(c for _, c in game.options(st) if c.startswith('take:')))
        self.assertTrue(game.needs_roll(st, game.options(st)[0][1]))

    def test_words_and_names(self):
        for m in city.MOODS:
            self.assertIn(m, city.ARRIVE)
        for n in ('Vantage', 'Haldane Reach'):
            self.assertNotIn(n, city.CITY_NAMES)
        self.assertNotIn('the Signal Church', city.POWERS)
        self.assertIn('raining', ' '.join(career.WELCOME))
        self.assertEqual([game.heat_word(n) for n in (0, 3, 5, 8)], ['nobody', 'NOTICED', 'WATCHED', 'HUNTED'])

    def test_looks(self):
        c = person(edge='enforcer')
        look = looks.default_look(c)
        self.assertEqual(set(look), {k for k, _ in looks.LAYERS})
        self.assertGreaterEqual(len(looks.portraits()), 12)


if __name__ == '__main__':
    unittest.main()

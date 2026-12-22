"""Gandor's H1 sections 15 and 16 (12-07): the Cut table, the City table, the missed bill, the screen after the night
turns. NetRunner. The rules in words: Fun\\AlteredHorizon\\story\\RULINGS-H1_the-core-loop_v1.md."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'tools'))
from altered import career, city, game  # noqa: E402
import bot  # noqa: E402


def person(seed=3, style='thick'):
    c = career.new(seed)
    for v in ['go', style, 'game', 'Vex', 'street', 'keep', 'runner']:
        assert career.answer(c, v), v
    return c


class TheCity(unittest.TestCase):
    def test_home_is_danger_1_or_2_with_a_mild_neighbour_and_a_working_mood(self):
        for seed in range(300):
            town = city.generate(seed)
            home = town['Districts'][0]
            self.assertIn(home['Danger'], (1, 2), seed)
            self.assertIn(home['Mood'], city.HOME_MOODS, seed)
            self.assertTrue(any(town['Districts'][n]['Danger'] <= 2 for n in home['Links']), seed)
            self.assertEqual(city.generate(seed), town)                       # same seed, same city
            self.assertEqual(len(city.reachable(town)), len(town['Districts']))

    def test_the_rest_of_the_city_is_as_the_seed_made_it(self):
        import random
        for seed in range(40):
            town = city.generate(seed)
            r = random.Random('city|%s' % seed)                               # the first district drawn by the old dice
            r.choice(city.FIRST), r.choice(city.SECOND)
            self.assertEqual(town['Districts'][0]['Power'], r.choice(city.POWERS))


class TheCuts(unittest.TestCase):
    def test_the_cell_is_a_fifth_and_20_at_least(self):
        self.assertEqual([game.cell_cut(n) for n in (0, 12, 20, 60, 100, 400, 3090)], [0, 12, 20, 20, 20, 80, 618])
        st = game.new(person())
        st['Creds'] = 400
        game.cell(st, 'the Dock Unions', [])
        self.assertEqual((st['Creds'], st['Heat']['the Dock Unions'], st['Watch']), (320, 4, 3))

    def test_the_clinic_is_one_night_40_and_a_tenth(self):
        self.assertEqual([game.clinic_cut(n) for n in (0, 30, 40, 140, 1040)], [0, 30, 40, 50, 140])
        st = game.new(person())
        st['Creds'], st['Hurt'], night = 1040, game.HURT_MAX, st['Night']
        out = game.command(st, 'back')
        self.assertEqual((st['Creds'], st['Hurt'], st['Night']), (900, 0, night + 1))
        self.assertTrue(any('The night is gone.' in l for l in out))

    def test_they_say_their_price_one_step_away_once_a_night(self):
        st = game.new(person())
        st['Hurt'] = game.HURT_MAX - 1
        out = game.command(st, 'back')
        self.assertTrue(any(l.startswith('One more hurt is the clinic: a night, 40 creds and a tenth') for l in out))
        self.assertFalse(any('One more hurt' in l for l in game.command(st, 'back')))          # not again this night
        st['Heat'][game.here(st)['Power']] = 8
        self.assertTrue(any('you wake in the clinic: a restore, a night' in l for l in game.command(st, 'back')))


class TheBill(unittest.TestCase):
    def week(self, st, creds):
        st['Creds'] = creds
        out = []
        while True:
            game.new_night(st, out)
            if (st['Night'] - 1) % 7 == 0:
                return out

    def test_a_missed_bill_leaves_50_and_adds_a_flat_25(self):
        st = game.new(person())
        out = self.week(st, 120)
        self.assertEqual(st['Creds'], 50)                                     # they took 70
        self.assertEqual(st['Owed'], 180 + 25)                                # 250 - 70 = 180 still owed, and the late fee
        self.assertEqual(st['MissedRun'], 1)
        self.assertIsNone(st['Over'])
        st2 = game.new(person())
        self.week(st2, 30)
        self.assertEqual((st2['Creds'], st2['Owed']), (30, 250 + 25))         # under 50: they take nothing
        st3 = game.new(person())
        st3['Owed'] = 600
        self.week(st3, 50)
        self.assertEqual(st3['Owed'], 850 + 25)                               # H1 17: flat, never a tenth of the running total
        st4 = game.new(person())
        for _ in range(3):
            self.week(st4, 0)
        self.assertEqual(st4['Owed'], 825)                                    # Gandor: "three bills and three late fees"; she can check it herself

    def test_two_running_hold_the_deck_three_let_the_capsule_and_paying_clears_both(self):
        st = game.new(person())
        game.here(st)['Danger'] = 3                                           # a district where a fixer offers a run
        self.week(st, 0)
        self.assertFalse(game.deck_held(st))
        self.assertEqual(game.room_cost(st), 0)
        out = self.week(st, 0)
        self.assertTrue(game.deck_held(st))
        self.assertTrue(any('the deck is HELD' in l for l in out))
        self.assertFalse([j for j in game.board(st) if j['Kind'] == 'run'])
        st['Screen'] = 'board'
        self.assertTrue(any('HELD' in t for t, _ in game.options(st)))
        self.assertTrue(any(c.startswith('take:') for _, c in game.options(st)))          # jobs go on
        out = self.week(st, 0)
        self.assertEqual(game.room_cost(st), game.ROOM)                       # the capsule is let: a room is 20, at home too
        self.assertTrue(any('the capsule is LET' in l for l in out))
        self.assertIsNone(st['Over'])                                         # never the end
        st['Creds'], st['Screen'] = 5, 'room'                                 # broke, and no capsule: the room says why, and the board still works
        self.assertTrue(any('your capsule is let until the bill is clear' in t for t, _ in game.options(st)))
        st['Screen'] = 'district'
        self.assertIn('board', [c for _, c in game.options(st)])
        out = self.week(st, st['Owed'] + game.BILL + 10)
        self.assertEqual((st['MissedRun'], st['Owed'], st['Creds']), (0, 0, 10))
        self.assertFalse(game.deck_held(st))
        self.assertEqual(game.room_cost(st), 0)
        self.assertTrue(any('You are clear.' in l for l in out))


class TheNightTurns(unittest.TestCase):
    def test_the_screen_is_the_district_after_a_command_that_turns_the_night(self):
        st = game.new(person())
        st['Hurt'], st['Creds'], st['Watch'] = 1, 500, 2
        game.command(st, 'room')
        night = st['Night']
        game.command(st, 'mend')                                              # the last watch: the night turns
        self.assertEqual((st['Night'], st['Screen']), (night + 1, 'district'))

    def test_the_bot_goes_back_to_work_after_a_mend_and_meets_its_bills(self):
        st = game.new(person())
        st['Hurt'], st['Creds'], st['Watch'] = 1, 500, 0
        game.command(st, 'room')
        game.command(st, 'mend')
        self.assertEqual(bot.pick(st), 'back')                                # two watches left: not to bed
        # Gandor's targets, 120 people, 28 nights. AH-24 (Gandor 12-09 11:28, 11:30): with street trouble in (4 % x danger a watch out,
        # a won trouble pays 20 x danger), the careful bot meets all its bills thick 89 %, master 79 % (was 94 / 81 with no trouble).
        # RULED: for a world with street trouble the targets are thick 86 and master 70 (they were 90 and 80). NetRunner's table:
        # Fun\AlteredHorizon\research\AH-24_measure_out.txt.
        for style, want in (('story', 100), ('thick', 86), ('master', 70)):
            rs = [bot.play(s, 28, style) for s in range(120)]
            got = 100 * sum(1 for r in rs if r['Over'] or r['Paid'] >= 4) // 120
            self.assertGreaterEqual(got, want, style)


if __name__ == '__main__':
    unittest.main()

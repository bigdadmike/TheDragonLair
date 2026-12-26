"""0.10.2: the favour owed for the way down is asked for (Gandor 2026-12-14, R15 addendum 5, 2; it was never built)."""
import unittest

from phoenix import act3, city, favour, needs


def owing(day=8, seed=3, asked=True):
    c = city.new_city(seed=seed, day=day)
    n = needs.start(c)
    n['stage']['KEY'], n['day']['KEY'], n['flags'] = 2, day, ['FAVOUR-OWED']
    c['at'] = 'the-melted-circuit'
    if asked:
        for _ in range(3):
            sleep(c)
    return c


def sleep(c):
    """One night, and nobody comes in it."""
    out = []
    c['pressure'], c['night_at'] = [], None
    city._dawn(c, out)
    c.pop('nights', None)
    return out


def cards(c):
    return [o for o in city.options(c) if o['cmd'] and 'favour' in o['cmd']]


class TheFavour(unittest.TestCase):
    def test_he_asks_on_the_third_day_and_says_so_once(self):
        c = owing(asked=False)
        said = [' '.join(sleep(c)) for _ in range(5)]
        self.assertEqual([('He is asking' in s) for s in said], [False, False, True, False, False])
        self.assertTrue(cards(c)[0]['label'].startswith('THE FAVOUR (it takes the day), Syndicate, no pay:'), cards(c))

    def test_nobody_who_paid_is_asked(self):
        c = owing(asked=False)
        needs.start(c)['flags'] = []
        for _ in range(4):
            self.assertNotIn('He is asking', ' '.join(sleep(c)))
        self.assertEqual(cards(c), [])

    def test_it_is_the_same_job_until_it_goes_wrong(self):
        c = owing()
        a = favour.job(c)
        sleep(c)
        self.assertEqual(a, favour.job(c))
        self.assertIn('Then I am still asking', favour.settled(c, a, 'Fewer')[0])
        self.assertNotEqual(a['id'], favour.job(c)['id'])
        self.assertTrue(favour.owed(c))

    def test_done_it_is_square_and_pays_nothing(self):
        c = owing()
        had = c['credits']
        city.act(c, cards(c)[0]['cmd'])
        self.assertEqual(c['job']['pay'], 0)
        out = city.settle(c, c['job'], 'Half')
        self.assertIn('"Square," he says.', ' '.join(out))
        self.assertNotIn('Paid', ' '.join(out))
        self.assertEqual(c['credits'], had)
        c['job'] = None
        self.assertEqual(cards(c), [])

    def test_a_no_costs_two_and_it_is_still_owed(self):
        c = owing()
        c['standing']['Syndicate'] = 1
        self.assertEqual([o['cmd'] for o in cards(c)][1], 'favour no')
        out = city.act(c, 'favour no')
        self.assertEqual(c['standing']['Syndicate'], -1)
        self.assertIn('It will still be owed when the season turns.', ' '.join(out))
        self.assertEqual(cards(c), [])
        self.assertTrue(favour.owed(c))

    def test_past_the_sixteenth_day_it_is_a_no(self):
        c = owing(day=10)
        s = c['standing']['Syndicate']
        while c['day'] < 16:
            sleep(c)
            c['standing']['Syndicate'] = s
        self.assertTrue(cards(c))
        self.assertIn('You do not go.', ' '.join(sleep(c)))
        self.assertEqual(c['standing']['Syndicate'], s - 2)
        self.assertNotIn('You do not go.', ' '.join(sleep(c)))

    def test_a_faction_that_will_not_hire_you_still_asks(self):
        c = owing()
        c['standing']['Syndicate'] = -7
        self.assertTrue(cards(c))

    def test_it_is_against_whoever_thinks_best_of_you(self):
        c = owing(asked=False)
        c['standing']['Zion'] = 4
        for _ in range(3):
            sleep(c)
        self.assertEqual(favour.job(c)['hit'], 'Zion')

    def test_the_debt_goes_on_to_new_jerusalem(self):
        from phoenix import act2
        c = owing()
        out = []
        favour.leaving(c, out)
        self.assertIn('You do not go.', out[0])
        act2.travel(c, out)
        c['at'] = c['data']['Fixer']['At']
        self.assertEqual(cards(c), [])
        said = [' '.join(sleep(c)) for _ in range(3)]
        self.assertIn('He is asking', said[2])
        self.assertEqual(len(cards(c)), 1)                                  # and there is no "no": it can only be left
        self.assertIn('Square', ' '.join(city.settle(c, dict(favour.job(c)), 'Full')))
        self.assertFalse(favour.owed(c))

    def test_reading_writes_nothing(self):
        c = owing()
        a = repr({k: v for k, v in c.items() if k not in ('dice', 'data')})
        city.options(c), city.board(c)
        self.assertEqual(a, repr({k: v for k, v in c.items() if k not in ('dice', 'data')}))


if __name__ == '__main__':
    unittest.main()

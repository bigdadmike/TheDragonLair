"""NetRunner N32 (2026-12-02): the Numbers pay from the spread (Gandor RULINGS 1 C9, and 12-02 10:35 ruling A).
Two tickets on a number: EXACT pays only on the number; NEAR pays within Near either side (the number counts). Each
stat has its own book (economy.json City.Numbers.Books, payouts in tenths), priced so every ticket returns 80 to 90 in
100: a day stat from its even spread, a week stat from the bell of its seven days. Before this, one ticket paid both
lines (151-632 percent), and the book in the data was never read (it sat under City; the code looked at the top)."""
import copy
import unittest

from helpers import ROOT  # noqa: F401
from splithorizon import city, console

RULED = {'breakins': (160, 3, 23), 'alarms': (770, 3, 110), 'flatlines': (60, 1, 20), 'dronefines': (350, 3, 50),
         'snuffouts': (80, 1, 28), 'raids': (80, 1, 28)}


def start():
    game, _ = console.start('michael', 5, role='decker')
    k = 0
    while console.prompt(game) == 'choice' and k < 20:
        console.command(game, '1')
        k += 1
    game['State']['Credits'] = 2000
    return game


def ticket(stat, pick, near=False, line=38):
    t = {'Stake': 100, 'Stat': stat, 'Pick': str(pick), 'Line': line}
    if near:
        t['Near'] = True
    return t


class TheBooks(unittest.TestCase):
    def test_each_stat_has_its_book(self):
        content = console.load_content()
        for stat, (exact, near, pays) in RULED.items():
            self.assertEqual(city.book(content, stat), {'Exact': exact, 'Near': near, 'NearPays': pays}, stat)

    def test_every_ticket_returns_80_to_90_in_100_by_the_arithmetic(self):
        content = console.load_content()
        ou = int(city.rules(content)['Numbers']['OverUnder'])
        for stat in city.stats(content):
            p, b = city.spread_chances(content, stat), city.book(content, stat)
            near = sum(p.get(k, 0.0) for k in range(-b['Near'], b['Near'] + 1))
            for what, back in (('exact', p[0] * b['Exact'] / 10), ('near', near * b['NearPays'] / 10)):
                self.assertTrue(0.80 <= back <= 0.90, '%s %s returns %.3f' % (stat, what, back))
            self.assertLess(sum(v for k, v in p.items() if k > 0) * ou / 10, 0.95, stat + ' over/under (1.9 stands)')

    def test_a_week_is_a_bell_and_a_day_is_even(self):
        content = console.load_content()
        day = city.spread_chances(content, 'breakins')
        self.assertEqual(len(day), 19)
        self.assertAlmostEqual(max(day.values()), min(day.values()))
        week = city.spread_chances(content, 'snuffouts')
        self.assertGreater(week[0], week[5])
        self.assertAlmostEqual(week[0], 0.104, places=3)
        self.assertAlmostEqual(sum(week.values()), 1.0)

    def test_the_book_in_the_data_is_the_one_read(self):
        content = copy.deepcopy(console.load_content())
        city.rules(content)['Numbers']['OverUnder'] = 30
        city.rules(content)['Numbers']['Books']['breakins']['Exact'] = 500
        self.assertEqual(city._settle_numbers({}, content, ticket('breakins', 'over'), 40), 300)
        self.assertEqual(city._settle_numbers({}, content, ticket('breakins', 38), 38), 5000)


class TwoTickets(unittest.TestCase):
    def test_exact_pays_only_on_the_number(self):
        content = console.load_content()
        self.assertEqual(city._settle_numbers({}, content, ticket('breakins', 38), 38), 1600)
        self.assertEqual(city._settle_numbers({}, content, ticket('breakins', 38), 39), 0, 'close is not exact')

    def test_near_pays_within_its_width_and_the_number_counts(self):
        content = console.load_content()
        for actual, paid in ((38, 230), (35, 230), (41, 230), (34, 0), (42, 0)):
            self.assertEqual(city._settle_numbers({}, content, ticket('breakins', 38, near=True), actual), paid, actual)
        self.assertEqual(city._settle_numbers({}, content, ticket('snuffouts', 28, near=True), 29), 280)
        self.assertEqual(city._settle_numbers({}, content, ticket('snuffouts', 28, near=True), 30), 0, 'a week is near by one')

    def test_over_and_under_as_before(self):
        content = console.load_content()
        self.assertEqual(city._settle_numbers({}, content, ticket('breakins', 'over'), 39), 190)
        self.assertEqual(city._settle_numbers({}, content, ticket('breakins', 'under'), 38), 0, 'on the line loses both')

    def test_buying_a_near_ticket(self):
        game = start()
        lines = console.command(game, 'numbers 20 breakins near 38')
        self.assertTrue(lines[0].startswith('TALLY>') and 'near 38' in lines[0], lines)
        t = game['State']['Econ']['Numbers'][-1]
        self.assertEqual((t['Pick'], t.get('Near')), ('38', True))
        self.assertEqual(city.pick_words(t), 'near 38')
        self.assertTrue(console.command(game, 'numbers 20 breakins near over')[0].startswith('?'))
        console.command(game, 'numbers 20 breakins 38')
        self.assertNotIn('Near', game['State']['Econ']['Numbers'][-1])

    def test_the_board_says_both_tickets_with_their_odds(self):
        game = start()
        board = '\n'.join(console.command(game, 'numbers'))
        self.assertIn('the number: wins about 5 in 100, pays 16 to 1.  near (within 3): wins about 37 in 100, pays 2.3 to 1.', board)
        self.assertIn('near (within 1): wins about 31 in 100, pays 2.8 to 1.', board)
        self.assertIn('(over or under: wins about 47 in 100)', board)
        self.assertIn('Over or under the line pays 1.9 to 1.', board)

    def test_a_near_ticket_settles_and_texts_you_what_you_picked(self):
        game = start()
        console.command(game, 'numbers 20 breakins near 38')
        said = [str(l) for l in console.command(game, 'rest')]
        self.assertTrue(any(l.startswith('The Numbers: Break-ins in Meridian came in at ') and 'Your ticket: 20 on near 38.' in l for l in said), said)
        self.assertEqual(game['State']['Econ']['Numbers'], [])
        texts = [m for m in game['State']['Phone'] if m['From'] == 'Mother Tally']
        self.assertTrue(texts and 'You picked near 38.' in str(texts[-1]), texts[-1:])


if __name__ == '__main__':
    unittest.main()

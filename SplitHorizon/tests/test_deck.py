"""deck.py - where the deck's numbers come from; parts, implants, paying the clinic. Ported by meaning from the
reference's Test-SH.Deck.ps1."""
import unittest

from helpers import DATA  # noqa: F401
from splithorizon import console, deck, journal, rng, state
from test_journal import Books

CONTENT = console.load_content()


def fresh(credits=5000):
    rng.init(4)
    s = state.new_state('deck', 4)
    journal.add_credits(s, credits - 400, 'test', 'a float')
    return s


class DeckTests(unittest.TestCase):
    def setUp(self):
        self.s = fresh()

    def numbers(self):
        d = self.s['Deck']
        return d['MemoryMax'], d['Integrity'], d['TraceBonus'], d['Cooling']

    def test_a_bare_deck(self):
        s = self.s
        self.assertEqual([deck.stat(s, CONTENT, n) for n in deck.STATS], [4, 5, 0, 0])
        self.assertEqual(deck.sources(s, CONTENT, 'memory'), [{'Source': 'street chassis, your level and what has happened to it', 'Value': 4, 'Broken': False}])
        self.assertEqual(deck.text(s, CONTENT), ['memory: 4', '     +4  street chassis, your level and what has happened to it', 'integrity: 5',
                                                 '     +5  street chassis, your level and what has happened to it', 'trace clock bonus: 0', 'cooling: 0'])

    def test_a_part_is_paid_for_fitted_and_counted(self):
        s = self.s
        books = Books(self, s)
        self.assertEqual(books.step(lambda: deck.buy_part(s, CONTENT, 'Memory bank II')), ['Fitted Memory bank II. Credits left: 4200'])
        self.assertEqual(books.step(lambda: deck.buy_part(s, CONTENT, 'fw-1')), ['Fitted Spare fuses. Credits left: 3600'])
        self.assertEqual(deck.buy_part(s, CONTENT, 'msk-c1'), ['Fitted Copper shroud. Credits left: 2600'])
        self.assertEqual(deck.buy_part(s, CONTENT, 'Box fan'), ['Fitted Box fan. Credits left: 2200'])
        self.assertEqual(self.numbers(), (6, 7, 5, 1))
        self.assertEqual(deck.buy_part(s, CONTENT, 'mem-2'), ['! already fitted'])
        self.assertEqual(deck.buy_part(s, CONTENT, 'Faraday skin'), ['! not enough credits'])
        self.assertIsNone(deck.buy_part(s, CONTENT, 'a kettle'))
        self.assertEqual(s['Credits'], 2200)
        self.assertEqual([(e['Stat'], e['Amount'], e['Kind'], e['Text']) for e in s['Journal'][1:3]], [('credits', -800, 'buy', 'part Memory bank II'), ('deck:memory', 2, 'deck', 'fitted Memory bank II')])
        self.assertIn('     +2  Memory bank II', deck.text(s, CONTENT))
        self.assertEqual((s['Deck']['BaseMemory'], s['Deck']['BaseIntegrity']), (4, 5), 'a part never touches the base')

    def test_exactly_the_price_buys_it(self):
        s = fresh(800)
        self.assertEqual(deck.buy_part(s, CONTENT, 'mem-2'), ['Fitted Memory bank II. Credits left: 0'])

    def test_a_broken_part_counts_nothing_and_says_so(self):
        s = self.s
        deck.buy_part(s, CONTENT, 'mem-2')
        s['Deck']['Broken'] = ['mem-2']
        deck.update(s, CONTENT)
        self.assertEqual(self.numbers()[0], 4)
        self.assertIn('     +0  Memory bank II  (BROKEN - counts nothing)', deck.text(s, CONTENT))

    def test_the_base_and_the_parts_add_up(self):
        s = self.s
        deck.buy_part(s, CONTENT, 'mem-2')
        journal.add_deck_base(s, 'memory', 1, 'a gift')
        deck.update(s, CONTENT)
        self.assertEqual(self.numbers()[0], 7)
        journal.add_xp(s, 300, 'three levels')
        deck.update(s, CONTENT)
        self.assertEqual(self.numbers()[:2], (4 + 1 + 1 + 2, 5 + 2), 'level 3: integrity +2, memory +1')

    def test_cooling_is_one_at_most(self):
        s = self.s
        game = dict(CONTENT, Parts=CONTENT['Parts'] + [{'Id': 'cool-2', 'Name': 'Second fan', 'Kind': 'Cooling', 'Value': 1, 'Price': 1, 'Tier': 1, 'Description': ''}])
        deck.buy_part(s, game, 'cool-1'); deck.buy_part(s, game, 'cool-2')
        self.assertEqual(s['Deck']['Cooling'], 1)

    def test_an_implant_costs_humanity_and_a_jack_gives_memory(self):
        s = self.s
        books = Books(self, s)
        lines, installed = books.step(lambda: deck.buy_implant(s, CONTENT, 'Broadband jack'))
        self.assertEqual((lines, installed), (['Installed Broadband jack. Humanity 92/100. You lose a day on the table.'], True))
        self.assertEqual((s['Implants'], s['Credits'], s['Humanity'], s['Deck']['MemoryMax']), (['imp-jack'], 3200, 92, 5))
        self.assertIn('     +1  Broadband jack', deck.text(s, CONTENT))
        self.assertEqual(deck.buy_implant(s, CONTENT, 'imp-jack'), (['! already installed'], False))
        self.assertEqual(deck.buy_implant(s, CONTENT, 'Neural buffer'), (['! not enough credits'], False))
        self.assertEqual(deck.buy_implant(s, CONTENT, 'a kettle'), (None, False))
        self.assertEqual([(e['Stat'], e['Amount'], e['Text']) for e in s['Journal'][-2:]], [('humanity', -8, 'implant Broadband jack'), ('deck:memory', 1, 'installed Broadband jack')])

    def test_the_ripperdoc_refuses_at_low_humanity(self):
        s = self.s
        journal.add_humanity(s, -(100 - 22), 'test')                     # the reflex splice costs 12: 22 is not enough, 23 is
        self.assertEqual(deck.buy_implant(s, CONTENT, 'imp-reflex'), (['! the ripperdoc looks at your chart and shakes her head. Not with that humanity.'], False))
        self.assertEqual((s['Credits'], s['Implants']), (5000, []))
        journal.add_humanity(s, 1, 'test')
        self.assertTrue(deck.buy_implant(s, CONTENT, 'imp-reflex')[1])
        self.assertEqual(s['Humanity'], 11)

    def test_unfit(self):
        s = self.s
        deck.buy_part(s, CONTENT, 'mem-2'); deck.buy_part(s, CONTENT, 'fw-1')
        self.assertEqual(deck.unfit(s, CONTENT, 'mem-2', 5), ['! your loadout needs 5 memory; without Memory bank II the deck has 4. Load less first.'])
        self.assertEqual(s['Deck']['Parts'], ['mem-2', 'fw-1'])
        self.assertEqual(deck.unfit(s, CONTENT, 'Memory bank II', 4), ['Took out Memory bank II. It is not worth selling. Memory 4, integrity 7.'])
        self.assertEqual((s['Deck']['Parts'], s['Credits']), (['fw-1'], 5000 - 800 - 600))
        self.assertEqual(deck.unfit(s, CONTENT, 'mem-2', 0), ['? no such part fitted. Type deck.'])
        self.assertEqual(deck.unfit(s, CONTENT, 'fw-1', 9), ['Took out Spare fuses. It is not worth selling. Memory 4, integrity 5.'], 'only a memory part is held by the loadout')

    def test_a_broken_memory_part_comes_out_whatever_is_loaded(self):
        s = self.s
        deck.buy_part(s, CONTENT, 'mem-2')
        s['Deck']['Broken'] = ['mem-2']
        self.assertEqual(deck.unfit(s, CONTENT, 'mem-2', 6)[0][:8], 'Took out')
        self.assertEqual(s['Deck']['Broken'], [])

    def test_paying_the_clinic(self):
        s = fresh(500)
        self.assertEqual(deck.pay_debt(s, 100), ['Debt 0. Type pay <amount>.'])
        journal.add_debt(s, 700, 'the clinic')
        books = Books(self, s)
        self.assertEqual(books.step(lambda: deck.pay_debt(s, 200)), ['Paid 200. Debt 500, credits 300.'])
        self.assertEqual(books.step(lambda: deck.pay_debt(s, 9999)), ['Paid 300. Debt 200, credits 0.'], 'never more than you have')
        journal.add_credits(s, 1000, 'test', 'x')
        self.assertEqual(deck.pay_debt(s, 9999), ['Paid 200. Debt 0, credits 800.'], 'never more than is owed')
        self.assertEqual([(e['Stat'], e['Amount'], e['Kind']) for e in s['Journal'][-2:]], [('debt', -200, 'debt'), ('credits', -200, 'debt')])


if __name__ == '__main__':
    unittest.main()

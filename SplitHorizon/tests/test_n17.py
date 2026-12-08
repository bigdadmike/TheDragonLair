"""NetRunner N17 (2026-12-01): the DeckMemory hook, fifth of the gear hooks in Gandor's G6 order. The Signal spine
(cyb-08) adds 1 deck memory and the Ghostwriter cortex (wet-07) adds 2, always, once installed."""
import unittest

from helpers import ROOT  # noqa: F401  (puts the game on the path)
from splithorizon import console, deck, gear, journal


def start(seed=7, credits=40000):
    game, _ = console.start('michael', seed, role='decker')
    k = 0
    while console.prompt(game) == 'choice' and k < 20:
        console.command(game, '1')
        k += 1
    game['State']['Credits'] = credits
    return game


def say(game, line):
    return [str(l) for l in console.command(game, line)]


class DeckMemory(unittest.TestCase):
    def test_both_are_sold_with_the_hook_and_not_without(self):
        game = start()
        c = game['Content']
        self.assertIn('DeckMemory', gear.book(c)['HooksBuilt'])
        for item_id in ('cyb-08', 'wet-07'):
            self.assertTrue(gear.for_you(c, gear.item(c, item_id)), item_id)
            self.assertEqual([r['Kind'] for r in gear.live_rows(c, gear.item(c, item_id))].count('H'), 1)
        gear.have(game['State'])['wet-07'] = 1
        self.assertEqual(deck.stat(game['State'], c, 'memory'), 4 + 2)
        gear.book(c)['HooksBuilt'] = [h for h in gear.book(c)['HooksBuilt'] if h != 'DeckMemory']
        self.assertFalse(gear.ready(c, gear.item(c, 'wet-07')))
        self.assertEqual(deck.stat(game['State'], c, 'memory'), 4, 'a cortex put in before the hook adds no memory')

    def test_bought_and_installed_the_deck_has_the_memory_at_once(self):
        game = start()
        state, c = game['State'], game['Content']
        state['Standing']['brightwater'] = 60
        self.assertEqual(state['Deck']['MemoryMax'], 4)
        out = say(game, 'dealer ledger buy cyb-08')
        self.assertEqual(out[0], 'Nurse Ledger: Signal spine, 10080 cr. Humanity -%d.' % int(gear.item(c, 'cyb-08')['Humanity']))
        self.assertIn('Deck memory +1: now 5.', out)
        self.assertEqual(state['Deck']['MemoryMax'], 5)
        out = say(game, 'dealer ledger buy wet-07')
        self.assertIn('Deck memory +2: now 7.', out)
        self.assertEqual((state['Deck']['MemoryMax'], deck.stat(state, c, 'memory')), (7, 7))
        text = say(game, 'deck')
        self.assertEqual(text[0], 'memory: 7')
        self.assertIn('     +1  Signal spine', text)
        self.assertIn('     +2  Ghostwriter cortex', text)
        self.assertEqual(journal.text(state, 2, 'deck'), ['  day   1  deck:memory               +1  =      5   bought Signal spine',
                                                          '  day   1  deck:memory               +2  =      7   bought Ghostwriter cortex'], 'the journal says why the deck moved')

    def test_the_memory_is_real_a_bigger_loadout_fits(self):
        game = start()
        state, c = game['State'], game['Content']
        programs = c['Programs']
        from splithorizon import shop
        used = shop.loadout_memory(programs, state['Deck']['Loaded'])
        extra = next(p for p in programs if p['Id'] not in state['Deck']['Loaded'] and used + int(p['MemoryCost']) == 5)
        self.assertGreater(shop.loadout_memory(programs, state['Deck']['Loaded'] + [extra['Id']]), int(state['Deck']['MemoryMax']), 'does not fit in 4')
        gear.have(state)['cyb-08'] = 1
        deck.update(state, c, 'test')
        self.assertLessEqual(shop.loadout_memory(programs, state['Deck']['Loaded'] + [extra['Id']]), int(state['Deck']['MemoryMax']), 'fits in 5')

    def test_it_is_still_there_after_the_deck_is_worked_out_again_and_other_numbers_do_not_move(self):
        game = start()
        state, c = game['State'], game['Content']
        before = {n: deck.stat(state, c, n) for n in deck.STATS}
        gear.have(state)['cyb-08'] = 1
        gear.have(state)['wet-07'] = 1
        console.new_game(state, c)                              # what loading a save does
        self.assertEqual(state['Deck']['MemoryMax'], before['memory'] + 3)
        self.assertEqual({n: deck.stat(state, c, n) for n in ('integrity', 'trace', 'cooling')}, {n: before[n] for n in ('integrity', 'trace', 'cooling')})
        self.assertEqual(gear.run_rows(state, c).get('Trace'), 3, 'the spine\'s trace row is a run row, as before; it is not counted into the deck twice')

    def test_the_cortex_line_says_the_memory_again(self):
        c = start()['Content']
        self.assertEqual(gear.item(c, 'wet-07')['Reads'], 'memory +2: always; stealth +1: every Stealth program you run',
                         'Dexter\'s memory half, back now the hook is in, in front of Shakespeare\'s line for the half that worked before')
        self.assertEqual(gear.item(c, 'cyb-08')['Reads'], 'trace +3: ticks added to every trace clock; memory +1: always')

    def test_gear_with_no_memory_row_adds_none(self):
        game = start()
        state, c = game['State'], game['Content']
        gear.have(state)['cyb-01'] = 1
        gear.have(state)['gad-06'] = 1
        self.assertEqual(gear.memory_sources(state, c), [])
        out = say(game, 'dealer thumbs buy gad-02')
        self.assertFalse([l for l in out if l.startswith('Deck memory')])
        gear.have(state)['cyb-08'] = 1
        deck.update(state, c, 'test')
        del gear.have(state)['gad-06']
        out = say(game, 'dealer thumbs buy gad-06')
        self.assertEqual(out[0], 'Thumbs: Paper notebook, 35 cr.')
        self.assertFalse([l for l in out if l.startswith('Deck memory')], 'with a spine in, buying something else says nothing of memory')


if __name__ == '__main__':
    unittest.main()

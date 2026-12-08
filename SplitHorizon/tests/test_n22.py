"""NetRunner N22 (2026-12-02): the ChipSocket hook. The Second jack (cyb-04): "chip slot +1: always" (Dexter's row:
chrome.py, one more socket (prism) on the processor). G6 change 5: a socket, and both jacks allowed."""
import unittest

from helpers import ROOT  # noqa: F401
from splithorizon import chrome, console, gear


def start(proc='np-2', jack=False, chips=()):
    game, _ = console.start('michael', 7, role='decker')
    k = 0
    while console.prompt(game) == 'choice' and k < 20:
        console.command(game, '1')
        k += 1
    state, c = game['State'], game['Content']
    state['Credits'] = 40000
    state['Standing']['brightwater'] = 30
    ch = chrome.ensure(state, c)
    if proc:
        ch['Processor'] = proc
    ch['Chips'] = list(ch['Chips']) + [{'Id': i, 'Charges': 6, 'Socket': -1} for i in chips]
    if jack:
        gear.have(state)['cyb-04'] = 1
    return game


def say(game, line):
    return [str(l) for l in console.command(game, line)]


class SecondJack(unittest.TestCase):
    def test_one_prism_socket_on_the_processor(self):
        plain, game = start(), start(jack=True)
        own = chrome.proc_sockets(plain['State'], plain['Content'])
        self.assertEqual(chrome.proc_sockets(game['State'], game['Content']), own + ['prism'])
        self.assertEqual(chrome.proc_sockets(game['State'], game['Content'], own=True), own)
        self.assertEqual(gear.extra_sockets(plain['State'], plain['Content']), 0)

    def test_bought_and_said(self):
        game = start()
        out = say(game, 'dealer ledger buy cyb-04')
        self.assertTrue(out[0].startswith('Nurse Ledger: Second jack,'), out)
        self.assertIn('One more socket on your processor: prism, any chip fits.', out)
        self.assertEqual(len(chrome.proc_sockets(game['State'], game['Content'])), len(chrome.proc_sockets(game['State'], game['Content'], own=True)) + 1)
        text = say(game, 'chrome')
        self.assertTrue(any(l.count('[') == len(chrome.proc_sockets(game['State'], game['Content'])) and '[prism: empty]' in l for l in text), text)

    def test_no_processor_no_socket_and_it_says_so(self):
        game = start(proc='')
        self.assertEqual(chrome.proc_sockets(game['State'], game['Content']), [])
        out = say(game, 'dealer ledger buy cyb-04')
        self.assertIn('It wants a neural processor to add a socket to. The clinic fits one: chrome shop.', out)
        self.assertEqual(chrome.proc_sockets(game['State'], game['Content']), [])

    def test_a_chip_goes_in_the_extra_socket_and_works(self):
        game = start(jack=True, chips=('chip-05', 'chip-05', 'chip-05', 'chip-05'))
        state, c = game['State'], game['Content']
        n = len(chrome.proc_sockets(state, c))
        said = [say(game, 'chrome socket chip-05')[0] for _ in range(n + 1)]
        placed = sorted(int(e['Socket']) for r, e in chrome.socketed_chips(state, c))
        fitting = [i for i, s in enumerate(chrome.proc_sockets(state, c)) if chrome.fits(s, 'yellow')]
        self.assertEqual(placed, fitting[:4], said)
        self.assertIn(n - 1, placed, 'the prism socket took a yellow chip the processor alone had no room for')
        self.assertIn('Market Ear socketed (prism socket %d).' % n, said)
        state['Standing']['washline'] = 30
        self.assertEqual(gear.dealer_pct(state, c, 'washline'), -10, 'the chip in the prism socket works; two Ears count once (Gandor 12-02 09:54, N27)')

    def test_the_extra_socket_never_switches_the_bonus_off(self):
        plain, game = start(), start(jack=True)
        for g in (plain, game):
            state, c = g['State'], g['Content']
            ch = chrome.ensure(state, c)
            own = chrome.proc_sockets(state, c, own=True)
            for i, colour in enumerate(own):
                rec = next(x for x in chrome.skill_chips(c) if x['Colour'] == colour)
                ch['Chips'].append({'Id': rec['Id'], 'Charges': 6, 'Socket': i})
        self.assertTrue(chrome.proc_bonus_on(plain['State'], plain['Content']))
        self.assertTrue(chrome.proc_bonus_on(game['State'], game['Content']), 'the prism socket empty: the bonus is still on')

    def test_a_new_processor_keeps_a_chip_in_the_extra_socket(self):
        game = start(proc='np-1', jack=True, chips=('chip-05',))
        state, c = game['State'], game['Content']
        n = len(chrome.proc_sockets(state, c))
        entry = chrome.ensure(state, c)['Chips'][-1]
        entry['Socket'] = n - 1
        say(game, 'chrome buy np-2')
        self.assertEqual(chrome.ensure(state, c)['Processor'], 'np-2')
        self.assertLess(int(entry['Socket']), len(chrome.proc_sockets(state, c)))

    def test_both_jacks_and_no_word_against_it(self):
        game = start()
        self.assertEqual(gear.item(game['Content'], 'cyb-04')['Drawback'], '', 'G6 change 5: both jacks may be installed')
        state = game['State']
        state['Implants'] = list(state['Implants']) + ['imp-jack']             # the Broadband jack already in
        self.assertFalse(say(game, 'dealer ledger buy cyb-04')[0].startswith('!'))

    def test_a_smaller_processor_keeps_the_chip_that_now_sits_in_the_prism_socket(self):
        game = start(proc='np-2', jack=True, chips=('chip-05',))
        state, c = game['State'], game['Content']
        entry = chrome.ensure(state, c)['Chips'][-1]
        entry['Socket'] = 1                                  # np-2's own second socket
        say(game, 'chrome buy np-1')
        self.assertEqual(chrome.proc_sockets(state, c), ['blue', 'prism'])
        self.assertEqual(int(entry['Socket']), 1, 'socket 2 is the jack\'s prism socket now: the chip stays in')

    def test_without_the_hook_nothing(self):
        game = start(jack=True)
        gear.book(game['Content'])['HooksBuilt'].remove('ChipSocket')
        self.assertEqual(gear.extra_sockets(game['State'], game['Content']), 0)


if __name__ == '__main__':
    unittest.main()

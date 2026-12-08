"""NetRunner N11b (2026-11-30): the dealers in the window. A Dealers plate in the City ribbon; its move list is what
you can use and what some dealer will sell you now; a help page."""
import os
import re
import unittest

from helpers import ROOT
from splithorizon import console, gear, moves, window


def start(credits=20000):
    game, _ = console.start('michael', 7, role='decker')
    k = 0
    while console.prompt(game) == 'choice' and k < 20:
        console.command(game, '1')
        k += 1
    game['State']['Credits'] = credits
    return game


def every(game):
    """Every line of the dealers screen, all its pages together (N11d pages it at twelve)."""
    out = []
    for page in range(1, moves.dealer_pages(game) + 1):
        out += [m for m in moves.moves(game, 'dealers:%d' % page)['Moves'] if not m['Command'].startswith('screen:') and m['Command'] != 'board']
    return out


class DealersScreen(unittest.TestCase):
    def test_the_plate_the_verb_and_the_tip(self):
        city = dict(window.RIBBON)['CITY']
        self.assertIn(('Dealers', 'screen:dealers'), city)
        self.assertEqual(window.SCREEN_VERBS['dealers'], 'dealers')
        self.assertIn('screen:dealers', [k for k in vars(window).values() if isinstance(k, dict) and 'screen:pawn' in k][0])
        self.assertIn('dealers', moves.SCREENS)

    def test_what_is_offered_is_what_can_be_bought_now(self):
        game = start()
        state, c = game['State'], game['Content']
        screen = moves.moves(game, 'dealers')
        self.assertTrue(screen['Title'].startswith('The dealers, by kind. 20000 credits in hand.'))
        buys = [m for m in every(game) if m['Command'].startswith('dealer ')]
        self.assertTrue(buys)
        for m in buys:
            before = (int(state['Credits']), dict(gear.have(state)), len(state['Chrome']['Chips']) if 'Chrome' in state else 0)
            trial = start()
            out = [str(l) for l in console.command(trial, m['Command'])]
            self.assertFalse(out[0].startswith(('!', '?')), '%s -> %s' % (m['Command'], out[0]))
        ids = [m['Command'].split()[-1] for m in buys]
        self.assertEqual(len(ids), len(set(ids)), 'each thing once, at one seller')
        self.assertNotIn('gad-08', ids, 'not open to you: not offered')
        self.assertNotIn('wpn-01', ids, 'not sold to the player')

    def test_the_cheapest_open_seller_and_the_order_by_kind(self):
        game = start()
        state, c = game['State'], game['Content']
        buys = [m for m in every(game) if m['Command'].startswith('dealer ')]
        patch = next(m for m in buys if m['Command'].endswith(' con-01'))
        self.assertEqual(patch['Command'], 'dealer teru buy con-01', 'Old Teru at 140, not Nurse Ledger at 170')
        self.assertTrue(patch['Label'].startswith('Old Teru: Clinic patch, 140 cr. '))
        kinds = [(list(moves.DEALER_KINDS) + [gear.item(c, m['Command'].split()[-1])['Kind']]).index(gear.item(c, m['Command'].split()[-1])['Kind']) for m in buys]
        self.assertEqual(kinds, sorted(kinds), 'by kind, in the ruled order (N11d)')

    def test_money_humanity_and_a_one_shot_to_use(self):
        game = start(credits=150)
        state = game['State']
        buys = [m for m in every(game) if m['Command'].startswith('dealer ')]
        self.assertTrue(buys and all(int(re.search(r', (\d+) cr', m['Label']).group(1)) <= 150 for m in buys), 'only what you can pay for')
        game = start()
        wrist = next(m for m in every(game) if m['Command'].endswith(' cyb-01'))
        self.assertIn(', humanity -6. ', wrist['Label'])
        self.assertEqual(wrist['Confirm'], 'It costs 6 humanity and is not taken out again.')
        notebook = next(m for m in every(game) if m['Command'].endswith(' gad-06'))
        self.assertEqual(notebook['Confirm'], '')
        console.command(game, 'dealer teru buy con-01')
        first = every(game)[0]
        self.assertEqual((first['Command'], first['Confirm']), ('gear use con-01', 'It is used up.'))
        self.assertTrue(first['Label'].startswith('Use Clinic patch ('))
        console.command(game, 'dealer thumbs buy gad-06')
        self.assertFalse([m for m in every(game) if m['Command'] == 'gear use gad-06'], 'a gadget is not a thing you use up')

    def test_the_help_page(self):
        path = os.path.join(ROOT, 'data', 'help', '31_gear.md')
        with open(path, encoding='utf-8') as handle:
            text = handle.read()
        for word in ('dealers', 'dealer thumbs buy gad-06', 'gear use con-01', 'standing 30', 'back room opens at 60', 'One to a body slot'):
            self.assertIn(word, text)
        self.assertNotIn('—', text)


if __name__ == '__main__':
    unittest.main()

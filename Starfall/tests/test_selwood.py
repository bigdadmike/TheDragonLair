"""Gandor RULINGS 18:00 item 4 (owner 17:48), built by NetRunner: THE SHARK'S BAILOUT. The first time the Trust would take
the ship, Mister Selwood clears it for a cut of her earnings (6 settlements; 20%, +10 if worth under 20,000, +10 if he
clears more than half her cash) and a stake of 50% of her net value, out of the ship when she goes. Persuade STANDARD,
two tries; a natural 1 adds 5 to the cut. A missed cut: his people in the Long; two: the debt goes to the Red Wake.
Once a game; For the story, always."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import game, rng, sector, selwood, ship, travel  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


def lost(marks=0, style='thick'):
    """Three misses, and not the 24,000: the Trust's crew at the airlock."""
    st = game.load(FIX)
    st['Out'], st['Screen'], st['Sub'], st['Difficulty'] = [], 'port', '', style
    st['Marks'] = marks
    st['PaperFalls'] = ship.GRACE
    st['Ship']['Missed'] = 2
    st['Day'] = st['Due'] + 1
    ship.month_end(st)
    st.pop('Pending', None)                       # the tutorial's missed-payment scene is not what is tested here
    return st


class rolls:
    def __init__(self, *seq):
        self.seq = list(seq)

    def __enter__(self):
        self.orig = rng.randint
        rng.randint = lambda a, b: self.seq.pop(0) if self.seq else self.orig(a, b)

    def __exit__(self, *a):
        rng.randint = self.orig


class TheOffer(unittest.TestCase):
    def test_he_is_at_the_counter_the_first_time(self):
        st = lost(0)
        self.assertEqual(st['Screen'], 'shark')
        o = st['SharkOffer']
        self.assertEqual(o['Clears'], 24000)
        net = selwood.net_value(st)
        self.assertEqual(o['Cut'], 20 + (10 if net < 20000 else 0), 'Gandor 19:00: 20%, +10 under 20,000')
        self.assertEqual(selwood.stake_of(o), max(0, net) * 50 // 100)
        cmds = [c for _, c in game.options(st)]
        self.assertEqual(cmds, ['shark:yes', 'shark:cut', 'shark:stake', 'shark:no'])
        self.assertTrue(any('That\'s arithmetic.' in l for l in game.view(st)['Text']))

    def test_twenty_and_ten_if_poor(self):
        st = lost(7999)
        self.assertEqual(st['Screen'], 'shark')
        self.assertEqual(st['SharkOffer']['Cut'], 30 if selwood.net_value(st) < 20000 else 20)

    def test_refuse_and_the_trust_takes_her(self):
        st = lost(0)
        game.command(st, 'shark:no')
        self.assertEqual(st['Screen'], 'over')

    def test_accept_clears_it(self):
        st = lost(0)
        bal = st['Ship']['Balance']
        game.command(st, 'shark:yes')
        self.assertEqual(st['Screen'], 'port')
        self.assertEqual(st['Ship']['Missed'], 0)
        self.assertEqual(st['Ship']['Balance'], bal - 24000)
        self.assertEqual(st['Selwood']['Left'], 6)
        self.assertIn('selwood-bailout', st['Flags'])
        self.assertTrue(any('Mister Selwood' in l for l in game.view(st)['Text']), 'the sheet... or the log says so')

    def test_once_a_game(self):
        st = lost(0)
        st['Flags'].append('selwood-bailout')
        st['Screen'] = 'port'
        st.pop('SharkOffer')
        st['Day'] = st['Due'] + 1
        st['Ship']['Missed'] = 2
        ship.month_end(st)
        self.assertEqual(st['Screen'], 'over')

    def test_for_the_story_he_always_comes(self):
        st = lost(0, 'story')
        st['Flags'].append('selwood-bailout')
        self.assertTrue(selwood.will_come(st))


class Bargain(unittest.TestCase):
    def test_a_pass_takes_five_off_the_cut(self):
        st = lost(0)
        cut = st['SharkOffer']['Cut']
        with rolls(19):
            game.command(st, 'shark:cut')
        self.assertEqual(st['SharkOffer']['Cut'], cut - 5)
        self.assertEqual(st['SharkOffer']['Tries'], 1)

    def test_a_pass_takes_ten_off_the_stake(self):
        st = lost(0)
        with rolls(19):
            game.command(st, 'shark:stake')
        self.assertEqual(st['SharkOffer']['StakePct'], 40)

    def test_a_natural_one_adds_five(self):
        st = lost(0)
        cut = st['SharkOffer']['Cut']
        with rolls(1):
            game.command(st, 'shark:cut')
        self.assertEqual(st['SharkOffer']['Cut'], cut + 5)

    def test_two_tries_only(self):
        st = lost(0)
        with rolls(2, 2):
            game.command(st, 'shark:cut')
            game.command(st, 'shark:cut')
        self.assertEqual([c for _, c in game.options(st)], ['shark:yes', 'shark:no'])


class HisCut(unittest.TestCase):
    def dealt(self):
        st = lost(0)
        game.command(st, 'shark:yes')
        return st

    def test_paid_at_the_settlement(self):
        st = self.dealt()
        cut = st['Selwood']['Cut']
        selwood.earned(st, 10000)
        st['Marks'] = 50000
        st['Day'] = st['Selwood']['Next']
        st['Out'] = []
        selwood.settle(st)
        self.assertEqual(st['Marks'], 50000 - 10000 * cut // 100)
        self.assertEqual(st['Selwood']['Left'], 5)
        self.assertTrue(any('as agreed. -S.' in l for l in st['Out']))

    def test_missed_once_his_people_then_the_wake(self):
        st = self.dealt()
        selwood.earned(st, 10000)
        st['Marks'] = 0
        st['Day'] = st['Selwood']['Next']
        selwood.settle(st)
        self.assertTrue(st.get('SelwoodGoons'))
        dest = sector.here(st)
        travel._event(st, dest, dest)
        self.assertEqual(st['Screen'], 'boarding')
        self.assertFalse(st.get('SelwoodGoons'))
        wake = st['Rep'].get('RW', 0)
        selwood.earned(st, 10000)
        st['Day'] = st['Selwood']['Next']
        selwood.settle(st)
        self.assertTrue(st['Selwood']['Done'])
        self.assertEqual(st['Rep']['RW'], wake - 3)

    def test_six_and_square(self):
        st = self.dealt()
        st['Marks'] = 10 ** 6
        for _ in range(6):
            st['Day'] = st['Selwood']['Next']
            selwood.settle(st)
        self.assertTrue(st['Selwood']['Done'])
        self.assertTrue(any('Square. A pleasure, Captain.' in l for l in st['Out']))

    def test_the_stake_comes_out_of_a_trade_in(self):
        st = self.dealt()
        before = game._down(st, 'puffin')[0]
        stake = selwood.stake_owed(st)
        st['Selwood']['Stake'] = 0
        self.assertGreaterEqual(game._down(st, 'puffin')[0], before - stake)
        st['Selwood']['Stake'] = stake
        self.assertEqual(game._down(st, 'puffin')[0], before)

"""SF-71 (NetRunner, from SF-60 by hand): the tutorial's Saltmere sale after a haggle that shut the book. The scene says the book
is shut and offers the way on (no "Sell." that sells nothing); the next scene does not call a hold of provisions empty."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from starfall import game  # noqa: E402

FIX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'sf_saltmere_day16.json')


def st_with(provisions, refused):
    st = game.load(FIX)
    st['Ship']['Cargo'] = {'provisions': provisions} if provisions else {}
    st['Refused'] = {'provisions': st['Day'] + 3} if refused else {}
    return st


def scene(sid):
    return game.modules()['tut']['Scenes'][sid]


class ShutBook(unittest.TestCase):
    def test_a_shut_book_offers_no_sell(self):
        st = st_with(5, True)
        sc = scene('saltmere-sell')
        lines = game._lines(st, sc['Text'])
        choices = [c['Text'] for c in sc['Choices'] if game.shows(st, c)]
        self.assertTrue(any('shut the book' in l for l in lines), lines)
        self.assertNotIn('"Sell."', choices)
        self.assertEqual(len(choices), 1)

    def test_an_open_book_sells_as_before(self):
        st = st_with(5, False)
        sc = scene('saltmere-sell')
        self.assertEqual([c['Text'] for c in sc['Choices'] if game.shows(st, c)], ['"Sell."'])
        self.assertEqual(game._lines(st, sc['Text']), ['The flagman runs your price up the pole and waits.'])

    def test_the_hold_is_not_called_empty_with_provisions_aboard(self):
        lines = ' '.join(game._lines(st_with(5, True), scene('empty')['Text']))
        self.assertNotIn('all but empty', lines)
        self.assertIn('still in the nets', lines)


if __name__ == '__main__':
    unittest.main()

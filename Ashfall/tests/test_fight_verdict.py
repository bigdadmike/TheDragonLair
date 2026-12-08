"""NetRunner ASH-fight-words (2026-12-02): the fight button's three states (Gandor 12-02 10:27): "This will go badly."
when you drop in under 0.8 of the rounds you need to win; "This is close." within 0.8 either way; nothing when you
clearly win. One average round taking half your HP stays "badly", as before. No dice are rolled to say it."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ashfall import chargen, fight, game, rng  # noqa: E402


class Verdict(unittest.TestCase):
    def test_the_three_words(self):
        self.assertEqual(fight.verdict(2.0, 10, 3.9, 5.0), 'badly', 'drops in 3.9 rounds, needs 5: under 0.8')
        self.assertEqual(fight.verdict(2.0, 10, 4.0, 5.0), 'close', 'exactly 0.8 of the rounds needed is close')
        self.assertEqual(fight.verdict(2.0, 10, 5.0, 5.0), 'close')
        self.assertEqual(fight.verdict(2.0, 10, 6.2, 5.0), 'close', 'a little ahead is still close')
        self.assertEqual(fight.verdict(2.0, 10, 6.3, 5.0), '', 'ahead by more than 0.8 either way: no word')
        self.assertEqual(fight.verdict(2.0, 10, 6.25, 5.0), '', 'exactly 0.8 the other way is clear (5 needed of 6.25)')
        self.assertEqual(fight.verdict(6.0, 10, 9.0, 1.0), 'badly', 'one round takes half of you: badly whatever the race')

    def test_the_words_on_the_button(self):
        self.assertEqual(fight.VERDICT_WORDS, {'badly': ' This will go badly.', 'close': ' This is close.', '': ''})

    def test_a_first_fight_that_is_close_says_so(self):
        rng.init(3)
        ch = chargen.quick('changed', 'psion', 'vault', 'Dex', 'p1')
        st, _ = game.new_game(ch, seed=3, tutor=False, start='tut:hounds')
        label = next(l for l, _c in game.options(st) if '[FIGHT]' in l)
        self.assertTrue(label.endswith('You have 9 HP; it has 8. This is close.'), label)

    def test_a_fight_you_clearly_win_says_nothing(self):
        rng.init(2)
        ch = chargen.quick('beast', 'rover', 'vault', 'Dex', 'p1')
        st, _ = game.new_game(ch, seed=2, tutor=False, start='tut:hounds')
        label = next(l for l, _c in game.options(st) if '[FIGHT]' in l)
        self.assertTrue(label.endswith('it has 8.'), label)


if __name__ == '__main__':
    unittest.main()

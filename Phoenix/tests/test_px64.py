"""PX-64 (Gandor desk 12-09): Shakespeare's P-3 words (PX-62) in the game: the landing's words, the Prism's, the stabilizer's, CS10-CS12."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from phoenix import game  # noqa: E402
from tests.test_px43_p2_first_sitting import start_at  # noqa: E402


class Words(unittest.TestCase):
    def test_the_landing_uses_its_own_words(self):
        st = start_at('p11')
        game.act(st, 'app:descend')
        while st['Screen'] == 'assign':
            game.act(st, game.options(st)[0][1])
        labels = [l for l, _ in game.options(st)]
        self.assertIn('The gallery below', labels[0])
        game.act(st, 'alcove:rest')
        self.assertIn('old seat', ' '.join(st['Out']))

    def test_cs12_cannot_be_skipped_and_cs10_names_the_holder(self):
        st = start_at('p10')
        st['Cut'] = {'Id': 'cs12', 'Frame': 0, 'Then': 'next'}
        st['Screen'] = 'cut'
        self.assertEqual([c for _, c in game.options(st)], ['cut:next'])
        self.assertNotIn('{holder}', game.cut_text(st, game.data('cutscenes')['Cuts']['cs10']['Frames'][0]['Text']))

    def test_the_stabilizer_speaks(self):
        st = start_at('p12')
        game.act(st, 'app:fight')
        game.act(st, 'fight:start')
        while st['Screen'] == 'cut':
            game.act(st, 'cut:skip')
        self.assertTrue(any('integrity 70' in l or 'Integrity' in l for l in st['Out']))
        self.assertFalse([l for l in st['Out'] if '{integrity}' in l or '{holder_odds}' in l])


if __name__ == '__main__':
    unittest.main()

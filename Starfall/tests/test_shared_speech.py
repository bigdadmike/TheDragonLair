"""SHARED: this file is the same in Starfall and Ashfall (SISTERS; Gandor 15:32 #5: speech.py, "read aloud is one promise
in both"). speech.py is ONE file in both games; this test pins its md5. A game's own words are kept by GAME (from the
package name), not by a second copy. Change speech.py in both, then SPEECH_MD5 in both copies of this file. NetRunner 2026-12-02."""
import hashlib
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
try:
    from starfall import speech
    PKG = 'starfall'
except ImportError:
    from ashfall import speech
    PKG = 'ashfall'

SPEECH_MD5 = '6aafeb6628e64fe79aeb498fc7a162fb'


class OneFile(unittest.TestCase):
    def test_speech_is_the_shared_file(self):
        with open(os.path.join(HERE, PKG, 'speech.py'), 'rb') as h:
            self.assertEqual(hashlib.md5(h.read()).hexdigest(), SPEECH_MD5, 'speech.py differs from the sisters\' shared copy')

    def test_each_game_keeps_its_own_words(self):
        self.assertEqual(speech.GAME, PKG)
        if PKG == 'starfall':
            self.assertEqual((speech.SAY_AS['INT'], speech.SAY_AS['mk']), ('Wits', 'marks'))
        else:
            self.assertEqual(speech.SAY_AS['INT'], 'Intelligence')
            self.assertNotIn('mk', speech.SAY_AS)


class TheReader(unittest.TestCase):
    def test_hit_points_are_said(self):
        self.assertEqual(speech.spoken(['You have 12 HP and 3 XP.']), 'You have 12 hit points and 3 X P.')


if __name__ == '__main__':
    unittest.main()

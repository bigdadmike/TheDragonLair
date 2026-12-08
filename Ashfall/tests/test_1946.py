"""1.9.46 (owner 12-02): music and ambience at off 30 50 70 100, a Music off button, a SOUND ribbon, a mark on every button."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from ashfall import pixel, settings  # noqa: E402

LABELS = ['New game', 'Continue', 'Save', 'Quick save', 'Load', 'Settings', 'Quit', 'Sheet', 'Gear', 'Companions', 'Short rest',
          'Long rest', 'Map', 'Quests', 'Field guide', 'Sky', 'Story so far', 'Reader: on', 'Read again', 'Stop', 'Choices: read',
          'Rolls: quiet', 'Speed: Brisk', 'Voice', 'Text +', 'Text -', 'Full screen', 'Dice: shown', 'Tips: on', 'Type-out: on',
          'All sound: on', 'All sound: OFF', 'Effects: on', 'Ambience: 50%', 'Music: 30%', 'Music: off', 'Music off', 'Music on',
          'Help', 'Start here', 'Keys', 'About']


class Sound1946(unittest.TestCase):
    def test_levels_and_old_values(self):
        self.assertEqual(settings.LEVELS, (0, 30, 50, 70, 100))
        st = settings.migrate({'Music': 40, 'Ambience': 60, 'MusicWas': 20})
        self.assertEqual((st['Music'], st['Ambience'], st['MusicWas']), (30, 50, 30))
        self.assertEqual(settings.migrate({'Music': 0})['Music'], 0)

    def test_every_button_has_a_mark(self):
        names = {label: next((n for start, n in pixel.RIBBON_FOR if label.startswith(start)), None) for label in LABELS}
        self.assertFalse([l for l, n in names.items() if n is None])
        self.assertEqual(names['Music off'], 'noteoff')
        self.assertEqual(names['Music on'], 'note')
        self.assertEqual(names['All sound: OFF'], 'mute')
        self.assertEqual(names['Quick save'], 'qsave')


if __name__ == '__main__':
    unittest.main()


class Soft1948(unittest.TestCase):
    def test_soft_is_the_default_and_chip_is_kept(self):
        import array, wave
        from ashfall import sound
        self.assertEqual(settings.DEFAULTS['SoundStyle'], 'soft')
        here = os.path.join(os.path.dirname(__file__), '..', 'data', 'sound')
        for n in ('m_town', 'm_battle', 'hit', 'alarm', 'wind'):
            self.assertTrue(os.path.isfile(os.path.join(here, 'chip', n + '.wav')), n)
        sound.STYLE = 'chip'
        self.assertIn(os.sep + 'chip' + os.sep, sound._path(here, 'm_town'))
        sound.STYLE = 'soft'
        self.assertNotIn(os.sep + 'chip' + os.sep, sound._path(here, 'm_town'))
        for n in ('hit', 'alarm', 'dice', 'win'):                      # the effects stay under the reader's loudness
            w = wave.open(os.path.join(here, n + '.wav'))
            a = array.array('h', w.readframes(w.getnframes()))
            self.assertLessEqual(max(abs(x) for x in a), 32767 * 0.61, n)

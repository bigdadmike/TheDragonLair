"""1.9.26: chiptune effects and music (owner 2026-12-01 23:30: "the retro feel, but sounds make a game")."""
import os
import sys
import time
import unittest
import wave

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from ashfall import settings, sound  # noqa: E402

SND = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'sound')


def frames(name):
    with wave.open(os.path.join(SND, name + '.wav'), 'rb') as w:
        return w.getnframes()


class Music(unittest.TestCase):
    def test_every_tune_fits_its_place(self):
        for amb, mus in sound.MUSIC.items():
            a, m = frames(amb), frames(mus)
            self.assertEqual(m % a, 0, (amb, mus, a, m))          # a whole number of turns of the ambience: a seamless mix
        self.assertGreater(frames(sound.BATTLE), 22050 * 10)

    def test_mix(self):
        t = time.time()
        p = sound.mixed(SND, 'drone', 'm_drone', 50, 40)
        self.assertTrue(p and os.path.isfile(p))
        self.assertEqual(wave.open(p).getnframes(), frames('m_drone'))
        self.assertLess(time.time() - t, 20)
        self.assertIsNone(sound.mixed(SND, '', '', 0, 0))

    def test_new_effects_exist_and_cue(self):
        for n in ('crit', 'trade', 'rest', 'lit', 'alarm', 'dice', 'win', 'level'):
            self.assertTrue(os.path.isfile(os.path.join(SND, n + '.wav')), n)
        snap = {'Fighting': False, 'Rads': 0, 'Deep': False, 'Road': False, 'Wet': False, 'Indoors': False, 'Town': True}
        fx, amb = sound.cues(snap, snap, ['Bought Stim for 10 bv (paid: 20 Ammo).'])
        self.assertEqual(fx[0], 'trade')
        fx, _ = sound.cues(snap, snap, ['[ROLL] Ash vs Sealed hatch: d20 20 (natural 20) +3 Tech = 23 vs DC 15. SUCCESS.'])
        self.assertEqual(fx[0], 'crit')
        fx, _ = sound.cues(snap, dict(snap, Fighting=True), ['A FIGHT: two hounds', '[ROLL] Ash initiative: d20 20 (natural 20) +2 DEX = 22'])
        self.assertEqual(fx[0], 'alarm')
        fx, _ = sound.cues(snap, snap, ['You rest through the night. Day 3. HP and powers restored.'])
        self.assertEqual(fx[0], 'rest')

    def test_setting(self):
        self.assertEqual(settings.DEFAULTS['Music'], 50)        # 1.9.48: the soft music starts at 50 (1.9.46: a saved 40 moves to 30)
        self.assertEqual(settings.migrate({'SettingsVersion': 1914})['Music'], 50)
        self.assertEqual(settings.migrate({'Music': 40, 'Ambience': 60})['Ambience'], 50)


if __name__ == '__main__':
    unittest.main()

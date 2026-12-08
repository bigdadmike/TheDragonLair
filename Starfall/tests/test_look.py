"""SF-4: the look (faces, dice tray, ship fight picture, sound cues). The drawing itself is checked by tools.uisoak."""
import os
import unittest

from starfall import core, form, look, sound

HIT = '[ROLL] Juno Vale, turret 1 at Bad Penny: d20 16 -3 untrained Gunnery -4 long range = 9 vs Defence 12. MISS.'
BACK = '[ROLL] Bad Penny, turret 1: d20 20 (natural 20) +1 Gunnery = 21 vs Defence 13. HIT.'


class Faces(unittest.TestCase):
    def test_reads_d20s(self):
        got = look.faces([HIT, 'They match you turn for turn.', BACK], 'Juno Vale')
        self.assertEqual(got[0], ('Juno Vale', 16, 9, True, 'lose'))
        self.assertEqual(got[1][:2], ('Bad Penny', 20))
        self.assertFalse(got[1][3])
        self.assertEqual(got[1][4], 'win')

    def test_short_names(self):
        self.assertEqual(look._short('Bad Penny'), 'Bad Penny')
        self.assertEqual(look._short('Cass Pellmoor'), 'Cass')
        self.assertEqual(look._short('two Wasps'), 'Wasps')
        self.assertEqual(look._short('a lone Wasp'), 'Wasp')

    def test_captain_dice_stand_out(self):
        f = form.captain({'Name': 'Juno Vale', 'Career': 'navy'})
        self.assertEqual(f['Dice'], 'Glass')
        self.assertNotEqual(form.dice_of(f)[0], form.DICE['Bone'][0])
        self.assertEqual(len(form.grid(f)), 32)


class Sound(unittest.TestCase):
    def test_cues(self):
        self.assertEqual(sound.cues('port', 'fight', ['Contact!'])[0], 'alarm')
        self.assertEqual(sound.cues('fight', 'fight', [BACK])[:1], ['crit'])
        self.assertIn('miss', sound.cues('fight', 'fight', [HIT]))

    def test_every_cue_and_tune_has_a_file(self):
        folder = os.path.join(core.ROOT, 'data', 'sound')
        for name in ('alarm', 'laser', 'hit', 'miss', 'win', 'crit', 'jump', 'trade', 'quest', 'level', 'dice', 'fail'):
            self.assertTrue(os.path.isfile(os.path.join(folder, name + '.wav')), name)
        for screen in ('fight', 'arrive', 'port', 'scene', 'create', 'over', 'title'):
            self.assertTrue(os.path.isfile(os.path.join(folder, sound.tune(screen) + '.wav')), screen)


if __name__ == '__main__':
    unittest.main()

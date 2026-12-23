"""0.15.9: found by playing on from the first camp: the interludes' people stand on the table, a level says what it gives."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (ROOT, os.path.join(ROOT, 'view')):
    if p not in sys.path:
        sys.path.insert(0, p)
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
from ninthlamp import world  # noqa: E402
try:
    import pygame
    import play
    import stand
except ImportError:
    pygame = None


class Levels(unittest.TestCase):
    def test_a_level_says_what_it_gives(self):
        w = world.World(chapter='ch01', seed=3)
        out = w._effects(['LEVEL-UP 2'])
        said = ' '.join(out)
        for h in w.party:
            self.assertIn('%s %d' % (h['Name'], h['MaxHp']), said)
        self.assertNotIn('trained', said)
        out = ' '.join(w._effects(['LEVEL-UP 5']))
        self.assertIn('from +2 to +3', out)
        self.assertRegex(out, r'Galen\b.* twice in a turn')
        self.assertIn("Idwal's fire bolt rolls two dice of damage now.", out)


@unittest.skipUnless(pygame, 'pygame is not here')
class TheInterludes(unittest.TestCase):
    def test_who_walks_in_is_somebody(self):
        pygame.init()
        pygame.display.set_mode((912, 814))
        for sid, who in stand.WALK_IN.items():
            if sid.startswith('in'):
                w = world.World(chapter=sid[:4], seed=1)
                self.assertIn(sid, w.scenes)
                self.assertTrue(who)

    def test_the_ninth_burns_behind_gwilym_until_it_does_not(self):
        pygame.init()
        pygame.display.set_mode((912, 814))
        lit, dark = stand.backdrop('aldersford-night.png', 300, 90, True), stand.backdrop('aldersford-night.png', 300, 90, False)
        self.assertNotEqual(pygame.image.tobytes(lit, 'RGB'), pygame.image.tobytes(dark, 'RGB'))


class TheWords(unittest.TestCase):
    def test_no_camp_calls_itself_a_scene(self):
        for ch in ['ch%02d' % i for i in range(1, 14)] + ['in%02d' % i for i in range(1, 10)]:
            for sid, s in world.World(chapter=ch, seed=1).scenes.items():
                self.assertNotRegex(' '.join(s['Text']), r'\bshort scene\b|\bevery camp will be\b', sid)

    def test_a_life_says_a_thing_once_and_names_the_right_lamp(self):
        w = world.World(chapter='ch06', seed=3)
        w.flags.append('iverson-wrapped')
        w.scene = None
        w._light_cache = {}
        lamp = w.data['Maps']['tollbridge']['Lamps'][0]
        w.played, w.map_id = [], 'tollbridge'
        self.assertFalse(w.lamp_lit(lamp))                # wrapped in the night: dark on the map too
        w.scene_start('ch06:s01')
        w.pick(0)
        w.choose_price(0)
        self.assertTrue(w.lamp_lit(lamp))
        lives = [h.get('Life', []) for h in w.party]
        self.assertFalse(any('Lit the Ninth' in l for life in lives for l in life))
        for life in lives:
            self.assertEqual(len(life), len(set(life)))

    def test_the_other_company_knows_whether_the_scale_was_used(self):
        for flags, word in (([], 'nearly used it'), (['weighed-the-patron'], 'And they used it')):
            w = world.World(chapter='in03', seed=1)
            w.flags += flags
            w.scene, w.played = None, []
            w.scene_start('in03:s01')
            self.assertIn(word, ' '.join(w.scene_text()))
            self.assertEqual(len(w.replies()), 3)

    def test_the_one_who_reads_the_most(self):
        w = world.World(chapter='ch03', seed=1)
        w.scene = None
        w.scene_start('ch03:s12')
        self.assertIn('Idwal, who reads the most', ' '.join(w.scene_text()))


if __name__ == '__main__':
    unittest.main()

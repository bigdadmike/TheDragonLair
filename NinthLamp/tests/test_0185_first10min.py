"""0.18.5 (Anvil, P1_GEM-735): First Ten Minutes fixes — one-click ready-made Four Lamplighters,
Chapter 1 Scene 1 Reply 3 fast-start straight to Scene 4 with hand-lamp, and aldersford-green objective banner."""
import os
import sys
import unittest

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (ROOT, os.path.join(ROOT, 'view')):
    if p not in sys.path:
        sys.path.insert(0, p)

import pygame  # noqa: E402
import play  # noqa: E402
import ninthlamp  # noqa: E402
from ninthlamp import fight as F, looks, script, world  # noqa: E402


class FirstTenMinutes0185(unittest.TestCase):
    def test_version_is_0185(self):
        self.assertEqual(ninthlamp.VERSION, '0.18.5')

    def test_one_click_ready_made_party_launches_from_seat_zero(self):
        pygame.init()
        v = play.View(pygame.display.set_mode((play.W, play.H)), world.World(seed=5))
        v.setup = looks.new_setup()
        v.setup['Step'] = 'seats'
        v.setup['Seats'][0]['Name'] = 'Bryn'
        v.draw_setup()
        ready_rects = [r for r, tag in v.setup_rects if tag == ('ready', 0)]
        self.assertEqual(len(ready_rects), 1)
        self.assertTrue(pygame.Rect(0, 0, play.W, play.H).contains(ready_rects[0]))
        play.click_setup(v, ready_rects[0].center)
        self.assertIsNone(v.setup)
        self.assertEqual(len(v.w.party), 4)
        self.assertEqual(v.w.party[0]['Name'], 'Bryn')

    def test_ch01_scene1_reply3_fast_starts_to_scene4_with_hand_lamp(self):
        w = world.World(chapter='ch01', seed=5)
        self.assertEqual(w.scene['Id'], 'ch01:s01')
        replies = w.replies()
        self.assertEqual(replies[2], '"We go now. Give us the hand-lamp and tell us what matters on the walk."')
        w.pick(2)
        self.assertIn('hand-lamp', w.items)
        self.assertTrue(any('dark takes a tenth' in line.get('Text', '') for line in w.journal.lines))
        if w.scene and w.scene.get('Stage') == 'after':
            w.go_on()
        self.assertIsNone(w.scene)
        self.assertNotIn('ch01:s02', w.played)
        self.assertNotIn('ch01:s03', w.played)

    def test_aldersford_green_renders_objective_banner_cleanly(self):
        pygame.init()
        rows = F.parse_rows(world._load('ch01-the-ninth-lamp.md'), 'aldersford-green')
        w = world.World(chapter='ch01', seed=5)
        w.fight = F.Fight(
            w.party, rows, bearer=w.party[-1]['Name'],
            foes=['the shepherd', 'the woman in the wedding dress', 'the schoolmaster with the slate'],
        )
        v = play.View(pygame.display.set_mode((play.W, play.H)), w)
        v.draw_fight()
        self.assertTrue(hasattr(v, 'banner_font'))


if __name__ == '__main__':
    unittest.main()

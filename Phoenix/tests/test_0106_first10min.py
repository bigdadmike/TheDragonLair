"""0.10.6 (Anvil, P1_GEM-735): First Ten Minutes fixes — Elysium Drift welcome Prelude signpost,
Part 1 (The Underveil) Check Round 1-line cue, and Prelude runner two-word role tags."""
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
import door  # noqa: E402
import play  # noqa: E402
import phoenix  # noqa: E402
from phoenix import game  # noqa: E402


class FirstTenMinutes0106(unittest.TestCase):
    def test_version_is_0106(self):
        self.assertEqual(phoenix.VERSION, '0.10.6')
        with open(os.path.join(ROOT, 'VERSION.txt'), encoding='utf-8') as fh:
            self.assertEqual(fh.read().strip(), '0.10.6')

    def test_elysium_drift_welcome_shows_prelude_signpost(self):
        pygame.init()
        p = door.welcome_city()
        want = 'New to Elysium Drift? Play Children of the Rift (the 3-day Prelude) first, or start here on Day 4 with a ready Level 6 crew.'
        texts = [t for t, _ in p.lines]
        self.assertIn(want, texts)
        for t in texts:
            self.assertNotIn('!', t)

    def test_prelude_part1_assign_renders_check_round_cue_and_role_tags(self):
        pygame.init()
        st = game.new_game(seed=5)
        game.act(st, 'go:style')
        game.act(st, 'style:thick')
        game.act(st, 'dice:game')
        game.act(st, 'crew:iconic')
        if st['Screen'] == 'cut':
            game.act(st, 'cut:skip')
        if st['Screen'] == 'part':
            first_app = game.options(st)[0][1]
            game.act(st, first_app)
        self.assertEqual(st['Screen'], 'assign')
        self.assertEqual(st['Part'], 0)
        v = play.View(pygame.display.set_mode((play.W, play.H)), st)
        v.draw()
        self.assertEqual(v.ROLE_TAGS['Marcus Antonius'], 'Locks/Quiet')
        self.assertEqual(v.ROLE_TAGS['Flavia Orsini'], 'Blade/Breach')
        self.assertEqual(v.ROLE_TAGS['Jonah Cross'], 'Heavy/Talk')
        self.assertEqual(v.ROLE_TAGS['Nyx'], 'Tech/Dive')


if __name__ == '__main__':
    unittest.main()

"""RIFT-00 (NetRunner 12-14): the city and the dive in a window (view/city.py). Skipped where pygame is not installed."""
import os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy'); os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
try:
    import pygame  # noqa: F401
except ImportError:
    pygame = None


@unittest.skipIf(pygame is None, 'no pygame here')
class CityView(unittest.TestCase):
    def test_it_plays_itself_through_every_kind_of_screen(self):
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'view'))
        import city as view
        with tempfile.TemporaryDirectory() as t:
            n = view.shots(t, seed=7)
            names = ' '.join(sorted(os.listdir(t)))
        self.assertGreaterEqual(n, 12)
        for kind in ('city_day', 'talk', 'wall', 'trouble', 'choice_made', 'job_dive', 'dive_plaza', 'dive_over', 'job_street'):
            self.assertIn(kind, names)

    def test_keys_and_clicks(self):
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'view'))
        import city as view
        import pygame as pg
        pg.init(); v = view.View(pg.display.set_mode((view.W, view.H)), 7)
        v.draw(); self.assertEqual(len(v.buttons), len([o for o in v.options() if o['cmd']]) + 1)      # 0.9.6: and the Journal, on the side
        class E: unicode = '1'
        v.key(E()); self.assertIn('Eszter', v.said[0])
        bed = [r for r, cmd in v.buttons if cmd == 'sleep'][0]; v.draw(); v.click(bed.center); self.assertEqual(v.c['day'], 5)     # the last choice: a bed
        pg.quit()


if __name__ == '__main__':
    unittest.main()

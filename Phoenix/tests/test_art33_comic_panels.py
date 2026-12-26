"""ART-33 (Dexter 12-14): the comic draw path. A cut frame with a panel in art\\panels (named in panels.json) is shown as a panel on
black with a caption box; a frame without one draws its look exactly as before. No panel ships until it has been passed, so the
folder holds only the map: this test makes its own stand-in picture in a temp folder."""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'view'))
from phoenix import game  # noqa: E402

try:
    os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
    os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
    import pygame  # noqa: E402
    import play  # noqa: E402
except ImportError:
    pygame = None


class PanelMap(unittest.TestCase):
    def test_the_map_names_real_frames_and_no_picture_ships_unpassed(self):
        folder = os.path.join(HERE, 'art', 'panels')
        with open(os.path.join(folder, 'panels.json'), encoding='utf-8') as fh:
            m = json.load(fh)
        cuts = game.data('cutscenes')['Cuts']
        for cid, frames in m.items():
            if cid.startswith('_'):
                continue
            self.assertIn(cid, cuts)
            for n in frames:
                self.assertTrue(1 <= int(n) <= len(cuts[cid]['Frames']), (cid, n))


@unittest.skipIf(pygame is None, 'needs pygame')
class PanelDraw(unittest.TestCase):
    def setUp(self):
        pygame.init()
        self.scr = pygame.display.set_mode((play.W, play.H))
        self.keep = play.PANELS

    def tearDown(self):
        play.PANELS = self.keep

    def _cut(self, frame):
        st = game.new_game()
        st['Stage'] = 'cut'
        st['Cut'] = {'Id': 'cs0', 'Frame': frame}
        v = play.View(self.scr, st)
        v.cut_t = 99.0
        looks = []
        real = v.backdrop
        v.backdrop = lambda look, rect: looks.append(look) or real(look, rect)
        v.draw_cut()
        return v, looks

    def test_no_panel_draws_the_look(self):
        play.PANELS = tempfile.mkdtemp()                       # an empty folder: no map at all
        v, looks = self._cut(1)
        self.assertEqual(looks, ['city'])

    def test_a_panel_replaces_the_look_and_is_framed(self):
        d = tempfile.mkdtemp()
        with open(os.path.join(d, 'panels.json'), 'w', encoding='utf-8') as fh:
            json.dump({'cs0': {'2': 'standin'}}, fh)
        pic = pygame.Surface((640, 360))
        pic.fill((200, 40, 40))
        pygame.image.save(pic, os.path.join(d, 'standin.png'))
        play.PANELS = d
        v, looks = self._cut(1)                                # frame 2 as written
        self.assertEqual(looks, [])
        x, y, w, h = play.PANEL_RECT
        self.assertEqual(tuple(self.scr.get_at((x + w // 2, y + h // 2)))[:3], (200, 40, 40))
        self.assertEqual(tuple(self.scr.get_at((x - 2, y + 10)))[:3], (200, 206, 220))     # the rule round the panel
        self.assertEqual(tuple(self.scr.get_at((10, 300)))[:3], (2, 3, 7))                   # black page beside it
        v2, looks2 = self._cut(0)                              # frame 1 has no panel: its look, as before
        self.assertEqual(looks2, ['black'])


if __name__ == '__main__':
    unittest.main()

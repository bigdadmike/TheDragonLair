"""ART-33 (Dexter 12-14): a scene shows a panel pair above its words where art exists (data/story/panels/<ch>-<sNN>_1 and _2),
and draws exactly as before where it does not. The words always fit first: a long scene gets smaller panels, or none.
No panel ships until it has been passed, so this test makes its own stand-ins in a temp folder."""
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'view'))
from ninthlamp import world  # noqa: E402

try:
    os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
    import pygame  # noqa: E402
    import play  # noqa: E402
except ImportError:
    pygame = None


@unittest.skipIf(pygame is None, 'needs pygame')
class ScenePanels(unittest.TestCase):
    def setUp(self):
        pygame.init()
        self.scr = pygame.display.set_mode((play.W, play.H))
        self.keep = play.PANELS
        self.w = world.World(chapter='ch01', seed=11)
        self.assertTrue(self.w.scene and self.w.scene['Stage'] in ('pick', 'after'))
        self.sid = self.w.scene['Id']

    def tearDown(self):
        play.PANELS = self.keep

    def _stand_ins(self, n):
        d = tempfile.mkdtemp()
        for i in range(n):
            pic = pygame.Surface((640, 360))
            pic.fill((200, 40 + 100 * i, 40))
            pygame.image.save(pic, os.path.join(d, '%s_%d.png' % (self.sid.replace(':', '-'), i + 1)))
        return d

    def test_none_made_nothing_changes(self):
        play.PANELS = tempfile.mkdtemp()
        v = play.View(self.scr, self.w)
        v.draw_scene()
        self.assertEqual(v.scene_panels(self.sid), [])
        first = pygame.image.tostring(self.scr, 'RGB')
        play.PANELS = os.path.join(tempfile.mkdtemp(), 'not-there')
        v2 = play.View(self.scr, self.w)
        self.scr.fill((0, 0, 0)); v.draw_scene(); a = pygame.image.tostring(self.scr, 'RGB')
        self.scr.fill((0, 0, 0)); v2.draw_scene(); b = pygame.image.tostring(self.scr, 'RGB')
        self.assertEqual(a, b)
        self.assertTrue(first)

    def _count(self, colour):
        near = lambda c: all(abs(a - b) <= 4 for a, b in zip(c[:3], colour))          # smoothscale moves a flat colour a shade
        return sum(1 for x in range(60, play.W - 60, 8) for y in range(70, 330, 8) if near(tuple(self.scr.get_at((x, y)))))

    def test_a_pair_is_shown_and_the_words_are_never_cut(self):
        play.PANELS = self._stand_ins(2)
        v = play.View(self.scr, self.w)
        v.draw_scene()
        self.assertEqual(len(v.scene_panels(self.sid)), 2)
        self.assertTrue(self._count((200, 40, 40)) > 50 and self._count((200, 140, 40)) > 50)
        if v.plate_up:                                         # a long scene: the pictures first, on their own; space reads on
            self.assertEqual(v.reply_rects, [])
            ev = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE, unicode=' ', mod=0)
            stage = self.w.scene['Stage']
            self.assertTrue(play.handle(v, self.w, ev))
            self.assertEqual((self.w.scene['Id'], self.w.scene['Stage']), (self.sid, stage))     # the key did not pick a reply
            self.scr.fill((0, 0, 0))
            v.draw_scene()
            self.assertFalse(v.plate_up)
            self.assertEqual(self._count((200, 40, 40)), 0)
        self.assertTrue(v.reply_rects)

    def test_a_long_scene_shows_the_pictures_first(self):
        play.PANELS = self._stand_ins(2)
        keep = play.PANEL_HEIGHTS
        play.PANEL_HEIGHTS = ()                                # as if the words left no room above them
        try:
            v = play.View(self.scr, self.w)
            v.draw_scene()
            self.assertTrue(v.plate_up)
            self.assertEqual(v.reply_rects, [])
            stage = self.w.scene['Stage']
            self.assertTrue(play.handle(v, self.w, pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE, unicode=' ', mod=0)))
            self.assertEqual((self.w.scene['Id'], self.w.scene['Stage']), (self.sid, stage))   # the key read on; it did not pick a reply
            self.scr.fill((0, 0, 0))
            v.draw_scene()
            self.assertFalse(v.plate_up)
            self.assertTrue(v.reply_rects)
        finally:
            play.PANEL_HEIGHTS = keep

    def test_loaded_once_a_scene(self):
        play.PANELS = self._stand_ins(1)
        v = play.View(self.scr, self.w)
        a = v.scene_panels(self.sid)
        self.assertIs(v.scene_panels(self.sid), a)
        self.assertEqual(v.scene_panels('ch01:s99'), [])


if __name__ == '__main__':
    unittest.main()

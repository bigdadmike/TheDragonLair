"""0.15.7 (Duet), from Dexter's hand-play of 0.15.6 (19:13): one height for everybody at the table, a scene with no picture always shows the
table, the ones you are about to fight stand on it, the small pictures are the standee's own head, and a marked picture is out."""
import glob
import json
import os
import re
import unittest

import test_0156_tabletop as t56                                     # its Paint, view, fight and fights
from test_0156_tabletop import CHAPTERS, setUpModule, view           # noqa: F401
import pygame
import play
import stand
from ninthlamp import saves, world

ROOT = t56.os.path.dirname(t56.HERE)


def solid(img, foot):
    """How high what is drawn is, from its highest solid spot to its foot."""
    return foot - pygame.mask.from_surface(img, 120).get_bounding_rects()[0].top


class OneHeight(unittest.TestCase):
    def test_painted_and_drawn_stand_equally_high(self):
        w = world.World(chapter='ch01', seed=5)
        v = view(w)
        for tall in (130, 172, 230):
            galen = stand.piece(stand.of_hero(w.party[0]), None, tall)
            self.assertTrue(stand.of_hero(w.party[0]))
            for pid in ('oswin', 'fence', 'the shepherd'):
                p = v.person_piece(pid, tall)
                a, b = solid(galen[0], galen[2]), solid(p[0], p[2])
                self.assertTrue(.93 < b / float(a) < 1.07, (tall, pid, a, b))
            self.assertTrue(solid(*[v.person_piece('ninth', tall)[i] for i in (0, 2)]) < .85 * solid(galen[0], galen[2]))

    def test_the_table_asks_one_height_of_all(self):
        w = world.World(chapter='ch01', seed=5)
        v, asked, was = view(w), [], stand.piece
        stand.piece = lambda path, drawn, tall, *a, **k: asked.append(tall) or was(path, drawn, tall, *a, **k)
        try:
            v.draw_table(pygame.Rect(60, 70, 792, 216), ['oswin', 'miller'])
        finally:
            stand.piece = was
        self.assertEqual((len(asked), len(set(asked))), (6, 1))


class EveryScene(unittest.TestCase):
    def scenes(self):
        for ch in CHAPTERS:
            w = world.World(chapter=ch, seed=5)
            v = view(w)
            for sid in w.scenes:
                w.scene = {'Id': sid, 'Stage': 'pick'}
                yield ch, sid, w, v

    def test_a_scene_has_its_picture_or_the_table(self):
        shown, bare = [], []
        was = play.View.draw_table
        play.View.draw_table = lambda self, r, who: shown.append((self.w.scene['Id'], tuple(who)))
        try:
            for ch, sid, w, v in self.scenes():
                n = len(shown)
                v.draw_scene()
                if v.scene_panels(sid):
                    self.assertEqual(len(shown), n)
                elif len(shown) == n:
                    body, said, opts = v.scene_rows()
                    ht = 70 + 24 * (len(body) + len(said)) + 26 * sum(len(v.wrap(o, v.font, play.W - 140)) for o in opts)
                    self.assertTrue(ht + min(play.TABLE_LOW) + 14 > play.ROWS * play.TS - 40, sid)      # only for want of room
                    bare.append(sid)
        finally:
            play.View.draw_table = was
        got = dict(shown)
        self.assertEqual(got['ch01:s06'], ())
        self.assertEqual(got['ch01:s05'], ('fence',))
        self.assertEqual(len(got['ch01:s10']), 3)
        self.assertGreater(len(shown), 5 * len(bare))

    def test_whoever_walks_in_is_known_and_the_fights_have_their_foes(self):
        foes = {}
        for ch, sid, fid in t56.fights():
            w = t56.fight(ch, sid, fid)
            if w:
                foes.setdefault(sid, {})[fid] = [k for k, t in w.fight.b.tokens.items() if t['Side'] != 'party']
        for sid, who in stand.WALK_IN.items():
            w = world.World(chapter=sid[:4], seed=5)
            self.assertIn(sid, w.scenes)
            for x in who:
                pid, flag = x if isinstance(x, tuple) else (x, '')
                if flag:
                    self.assertIn('FLAG ' + flag.lstrip('-'), ' '.join(w.scenes[sid]['Text']) + str(w.scenes[sid]['Replies']))
                if pid in stand.WHO:
                    self.assertTrue(pid in play.NPC_LOOKS or '%s@%s' % (pid, sid[:4]) in play.NPC_LOOKS, pid)
                elif play.folk_look(pid) or sid not in foes:              # 0.15.9: the living with no name, and the dead met where nobody fights them: each has a look of its own
                    self.assertTrue(play.folk_look(pid) or play.foe_look(pid) or pid.startswith('clerk '), pid)
                elif sid not in ('ch03:s09', 'ch05:s03'):                # met before they are fought: the duns on the road, the clerks at their count
                    self.assertTrue(any(pid in f for f in foes[sid].values()), (sid, pid, foes.get(sid)))
        for x in [p for who in stand.WALK_IN.values() for p in who]:
            self.assertNotIn('ninth', x)

    def test_nobody_is_cut_by_the_edge_of_the_table(self):
        for h in play.PANEL_HEIGHTS + play.TABLE_LOW:
            r = pygame.Rect(60, 76, play.W - 120, h)
            for sid in stand.WALK_IN:
                w = world.World(chapter=sid[:4], seed=5)
                w.scene = {'Id': sid, 'Stage': 'pick'}
                w.flags.append('undercroft-guardian')
                v, put = view(w), []

                class Scr(pygame.Surface):
                    def blit(self, img, at, *a):
                        if img.get_flags() & pygame.SRCALPHA and img.get_height() > h * .5 and img.get_width() < h:
                            m = pygame.mask.from_surface(img, 120).get_bounding_rects()
                            put.append(m[0].unionall(m[1:]).move(at))
                        return pygame.Surface.blit(self, img, at, *a)
                table, stand.table = stand.table, lambda *a: None
                v.screen = Scr((play.W, play.H))
                try:
                    v.draw_table(r, v.scene_cast())
                finally:
                    stand.table = table
                self.assertGreaterEqual(len(put), 4 if sid[:2] == 'ch' else 2)      # an interlude has its one teller
                for p in put:
                    self.assertTrue(r.contains(p), (sid, h, p, r))

    def test_after_the_fight_the_foes_are_gone_and_the_opening_is_not_told_again(self):
        w = t56.fight('ch01', 'ch01:s10', 'aldersford-green')
        w.scene.update(Stage='after', Said=['It is over.'])
        w.fight = None
        w = saves.world_from(json.loads(json.dumps(saves.state_of(w), default=str)))
        self.assertTrue(w.scene.get('Fought'))
        v = view(w)
        body, said, opts = v.scene_rows()
        self.assertEqual((body, [l for l in said if l]), ([], ['It is over.']))
        self.assertEqual(v.scene_cast(), [])
        v.draw()
        w.scene['Said'] = ['A line of what came of it, and a long one at that, so that it takes the whole width of the page.'] * 40
        got, seen = v.scene_rows(), []
        v.draw()
        while True:
            seen += v.scene_page(*got)[0]
            if not v.turn_scene(1):
                break
        self.assertEqual([l for l in seen if l], [l for l in got[1] if l])

    def test_the_card_of_a_fight_stands_clear_of_the_board(self):
        for ch, sid, fid in t56.fights():
            w = t56.fight(ch, sid, fid)
            if not w:
                continue
            v, boxes = view(w), []
            was = v.box
            v.box = lambda *a: boxes.append(pygame.Rect(*a)) or was(*a)
            v.draw()
            self.assertFalse(boxes[1].colliderect(boxes[0]), (fid, boxes))
            self.assertTrue(pygame.Rect(0, 0, play.W, play.ROWS * play.TS).contains(boxes[1]), (fid, boxes))


class Bust(t56.Paint):
    def test_the_small_pictures_are_the_standees_own_head(self):
        w = world.World(seed=5)
        v = view(w)
        plain = [pygame.image.tobytes(play.face(h, 48), 'RGB') for h in w.party]
        s = pygame.Surface((192, 256), pygame.SRCALPHA)
        pygame.draw.rect(s, (90, 60, 20), (150, 4, 6, 220))          # a staff, higher than the head
        pygame.draw.ellipse(s, (250, 10, 200), (80, 30, 34, 44))     # the head
        pygame.draw.rect(s, (30, 60, 200), (62, 70, 90, 150))
        pygame.image.save(s, os.path.join(self.dir, 'standee_galen.png'))
        stand.forget()
        v = view(w)
        pic = play.face(w.party[0], 48)
        self.assertEqual(pic.get_size(), (48, 48))
        self.assertNotEqual(pygame.image.tobytes(pic, 'RGB'), plain[0])
        self.assertTrue(pic.get_at((24, 12))[0] > 200, pic.get_at((24, 12)))                    # the head, not the staff
        self.assertEqual([pygame.image.tobytes(play.face(h, 48), 'RGB') for h in w.party[1:]], plain[1:])
        self.assertEqual(stand.of_hero(dict(w.party[0], Figure='drawn')), None)                  # whoever asked for the drawn one keeps it

    def test_no_picture_is_no_bust(self):
        self.assertIsNone(stand.bust(None, 48))
        self.assertIsNone(stand.bust(os.path.join(self.dir, 'none.png'), 48))


class Marked(unittest.TestCase):
    def test_crystals_first_twelve_are_in_and_all_four_sailors_are_painted(self):
        for n in 'galen elspet celyn idwal oswin bellamy viggo ysmay the-shepherd a-drowned-sailor a-soldier-of-the-host the-door-guardian'.split():
            path = stand.painted(n)
            self.assertTrue(path, n)
            self.assertEqual(pygame.image.load(path).get_size(), (576, 768))
        from ninthlamp import fight
        self.assertEqual(len({stand.of_token(k, {'Side': 'foe'}) for k in fight.SAILORS}), 1)
        self.assertTrue(stand.of_token(fight.SAILORS[3], {'Side': 'foe'}))

    def test_the_marked_picture_is_out(self):
        self.assertEqual(glob.glob(os.path.join(ROOT, 'data', 'story', 'panels', 'ch01-s05*')), [])

    def test_everybody_who_speaks_has_a_look_of_their_own(self):
        self.assertEqual([p for p in stand.WHO if p not in play.NPC_LOOKS and not any(k.startswith(p + '@') for k in play.NPC_LOOKS)], [])


if __name__ == '__main__':
    unittest.main()

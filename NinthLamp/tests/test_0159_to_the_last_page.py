"""0.15.9: found by playing chapters 8 to 13 and the endings by hand."""
import json
import os
import random
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (ROOT, os.path.join(ROOT, 'view')):
    if p not in sys.path:
        sys.path.insert(0, p)
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
from ninthlamp import fight, script, world  # noqa: E402
try:
    import pygame
    import play
    import stand
except ImportError:
    pygame = None

CHAPTERS = ['ch%02d' % n for n in range(1, 14)] + ['in%02d' % n for n in range(1, 10)]


def board(cls, name, chapter, **kw):
    w = world.World(chapter=chapter, seed=5)
    rows = fight.parse_rows(world._load('%s-the-ninth-lamp.md' % chapter), name)
    return cls(w.party, rows, bearer=w.party[-1]['Name'], **kw)


def first_hero(f):
    for _ in range(40):
        if f.hero_turn():
            return f.tok(f.current())
        f.end_turn()
    raise AssertionError('nobody\'s turn')


class Aim(unittest.TestCase):
    def test_the_guardian_first_where_he_is_the_goal(self):
        f = next(c for c in vars(fight).values() if isinstance(c, type) and issubclass(c, fight.Fight) and 'guardian, whenever' in (c.__dict__.get('aim').__doc__ or '' if c.__dict__.get('aim') else ''))
        g = f.__new__(f)
        toks = {'a': dict(Kind='dead', Hp=1), 'g': dict(Kind='guard', Hp=60)}
        g.tok = toks.__getitem__
        self.assertEqual(g.aim(['a', 'g']), 'g')

    def test_walk_up_ends_beside_the_foe_and_costs_no_more_than_is_left(self):
        for seed in range(12):
            random.seed(seed)
            f = board(fight.EighthFight, 'the-eighth', 'ch11')
            me = first_hero(f)
            go = f.walk_up()
            if not go or f.targets():
                continue
            foe, sq = go
            self.assertIn(sq, f.reach())
            self.assertLessEqual(f.far(*sq), 6 - f.moved)
            for dx, dy in f.path(*sq):
                f.step(dx, dy)
            self.assertEqual((me['X'], me['Y']), sq)
            self.assertIn(foe, f.targets())
            self.assertFalse(f.acted)


class Names(unittest.TestCase):
    def test_a_struck_name_is_not_said_at_the_eighth(self):
        for struck in (False, True):
            w = world.World(chapter='ch11', seed=2)
            if struck:
                w.flags += ['struck-oswin', 'struck-name=Oswin']
            out = w._effects(['GIVE oswins-spare-wick'])
            f = board(fight.EighthFight, 'the-eighth', 'ch11')
            f.OLD = 'the old lamplighter' if struck else 'Oswin'
            f.wrapped = True
            said = ' '.join(out) + f.goal()
            self.assertEqual('Oswin' in said, not struck, said)
            self.assertTrue(out[0].startswith('You have '), out)

    def test_the_story_never_speaks_of_its_own_machinery(self):
        for ch in CHAPTERS:
            for sid, s in script.parse(world._load('%s-the-ninth-lamp.md' % ch), ch).items():
                for t in s['Text']:
                    self.assertNotIn("hero's thread", t, sid)
                    self.assertNotIn('interlude', t.lower(), sid)


class TheReckoning(unittest.TestCase):
    def test_the_dead_come_nearer_reach_the_sea_and_turn_back(self):
        w = world.World(chapter='ch11', seed=2)
        w.count_set(12000, 9000, 47, 62)
        w.flags.append('reckoning=62')
        seen = {}
        for n in (1, 2, 3, 4, 5, 10, 11):
            w.scene_start('ch11:s%02d' % n)
            seen[n] = w.count_line()
        self.assertIn('62 great lamps', seen[2])
        self.assertIn('56 great lamps', seen[3])
        self.assertIn('55 great lamps', seen[4])
        self.assertIn('53 great lamps', seen[5])
        self.assertIn('have reached the sea', seen[10])
        self.assertIn('walk east again', seen[11])


class Maps(unittest.TestCase):
    def test_a_scene_sets_the_company_down_where_people_can_stand(self):
        for ch in CHAPTERS[:13]:                                 # nobody walks in an interlude
            d = json.loads(world._load('%s-map.json' % ch))
            for sid, to in (d.get('SceneMaps') or {}).items():
                if sid.startswith('_'):
                    continue
                m = d['Maps'][to['Map']]
                x, y = to['At']
                self.assertTrue(d['Legend'][m['Rows'][y][x]].get('Walk'), sid)

    def test_the_ground_is_ground_and_every_map_knows_its_letters(self):
        for ch in CHAPTERS:                                      # 0.15.10 (NetRunner): the stair under the arch, and a bridge the interlude's legend had not heard of
            w = world.World(chapter=ch, seed=2)
            for mid, m in w.data['Maps'].items():
                self.assertEqual(set(''.join(m['Rows'])) - set(w.data['Legend']), set(), (ch, mid))
            for sid, to in (w.data.get('SceneMaps') or {}).items():
                if not sid.startswith('_'):
                    w.map_id = to['Map']
                    self.assertTrue(w.can_stand(*to['At']), (ch, sid))

    def test_nobody_walks_off_the_edge_of_a_map(self):
        for ch in CHAPTERS:
            w = world.World(chapter=ch, seed=2)
            for mid in w.data['Maps']:
                for d, xy in (('N', (3, 0)), ('S', (3, 3)), ('E', (3, 3)), ('W', (0, 3))):
                    w.map_id, (w.x, w.y), w.scene = mid, xy, None
                    self.assertTrue(w._leave(d, -1, -1) is not None, (ch, mid, d))

    def test_long_ago_says_so(self):
        for ch in ('in02', 'in05', 'in07'):
            w = world.World(chapter=ch, seed=2)
            self.assertEqual(w.data['Past'], 'LONG AGO.')
            self.assertNotIn('hand-lamp', w.where())
        w = world.World(chapter='in07', seed=2)
        w.flags.append('coldbrook-lit')
        self.assertFalse(any(w.lamp_lit(l) for l in w.m()['Lamps']))


class TheJournal(unittest.TestCase):
    def test_a_line_is_written_once(self):
        w = world.World(chapter='ch11', seed=2)
        for _ in range(2):
            w._effects(['JOURNAL-LINE "The children say the lamp words now."'])
        self.assertEqual(sum('lamp words now' in (l['Text'] or '') for l in w.journal.lines), 1)

    def test_the_road_teaches_once_in_a_life(self):
        w = world.World(chapter='ch01', seed=2)
        w._effects(['LEVEL-UP 2'])
        w._effects(['LEVEL-UP 3'])
        for h in w.party:
            self.assertEqual(sum('The road teaches' in t for t in h['Life']), 1)
            self.assertTrue(any('level 3' in t for t in h['Life']))


@unittest.skipUnless(pygame, 'pygame is not here')
class TheTable(unittest.TestCase):
    def setUp(self):
        pygame.init()
        pygame.display.set_mode((912, 814))

    def test_every_room_behind_is_a_picture_of_a_scene_there_is(self):
        scenes = set()
        for ch in CHAPTERS:
            scenes |= set(script.parse(world._load('%s-the-ninth-lamp.md' % ch), ch))
        for sid, pic in stand.BEHIND.items():
            self.assertIn(sid, scenes)
            self.assertTrue(os.path.isfile(os.path.join(ROOT, 'data', 'story', pic)), pic)

    def test_who_sleeps_does_not_stand(self):
        self.assertNotIn('ysmay', stand.cast('Ysmay is still asleep on its step, a blanket somebody put over her.'))
        self.assertIn('ysmay', stand.cast('Ysmay is sitting on its step.'))
        self.assertIn('oswin', stand.cast('The old lamplighter is sitting on the top step.'))

    def test_wickmere_is_not_painted_lit_when_its_lamp_is_out(self):
        a = pygame.image.tobytes(stand.backdrop('wickmere.png', 300, 90, True), 'RGB')
        b = pygame.image.tobytes(stand.backdrop('wickmere.png', 300, 90, False), 'RGB')
        self.assertNotEqual(a, b)

    def test_the_king_stands_while_he_speaks(self):
        w = world.World(chapter='ch12', seed=2)
        v = play.View(pygame.display.set_mode((play.W, play.H)), w)
        for sid in ('ch12:s04', 'ch12:s08'):
            w.scene_start(sid)
            drawn = []
            keep, v.draw_table = v.draw_table, lambda r, who, us=None: drawn.append((r.h, list(who)))
            v.draw()
            v.draw_table = keep
            self.assertTrue(drawn and 'king' in drawn[0][1], sid)

    def test_and_in_a_wider_font_too(self):
        """Webz, 12-23: under pygame-ce the letters are a little wider, the king's scene was one page with 20 pixels too few, and nobody was drawn."""
        w = world.World(chapter='ch12', seed=2)
        v = play.View(pygame.display.set_mode((play.W, play.H)), w)
        wrap = v.wrap
        for wide in (1.0, .97, .94, .9, .85):
            v.wrap = lambda t, f, wd: wrap(t, f, int(wd * wide))
            for sid in ('ch12:s04', 'ch12:s08'):
                w.scene_start(sid)
                v.scene_at, drawn = None, []
                keep, v.draw_table = v.draw_table, lambda r, who, us=None: drawn.append((r.h, list(who)))
                v.draw()
                v.draw_table = keep
                self.assertTrue(drawn and 'king' in drawn[0][1], (sid, wide))
                self.assertLessEqual(getattr(v, 'scene_low', 0), 30 + play.ROWS * play.TS - 40)


if __name__ == '__main__':
    unittest.main()

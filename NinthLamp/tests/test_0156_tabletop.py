"""0.15.6 (Duet), card GEM-721: everybody stands on the table as a standee, in fights, talks and scenes; a painted one takes the drawn one's
place with no change of code; a die to look at; a talk held at the table, by mouse or keys."""
import json
import os
import re
import shutil
import sys
import tempfile
import unittest

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(HERE), os.path.join(os.path.dirname(HERE), 'view')]
import pygame  # noqa: E402
import play  # noqa: E402
import stand  # noqa: E402
from ninthlamp import looks, saves, world  # noqa: E402

CHAPTERS = ['ch%02d' % i for i in range(1, 14)] + ['in%02d' % i for i in range(1, 10)]


def setUpModule():
    pygame.init()
    pygame.display.set_mode((play.W, play.H))


def view(w):
    v = play.View(pygame.display.get_surface(), w)
    v.mouse = lambda: (-1, -1)
    return v


def fights():
    """Every fight the story opens: (chapter, scene, fight)."""
    out = []
    for ch in CHAPTERS:
        w, seen = world.World(chapter=ch), set()
        for sid, s in w.scenes.items():
            for fid in re.findall(r'FIGHT ([a-z0-9-]+)', str(s['Replies']) + str(s.get('AllDo')) + str(s.get('OnOpen'))):
                if fid not in seen:
                    seen.add(fid)
                    out.append((ch, sid, fid))
    return out


def fight(ch, sid, fid):
    w = world.World(chapter=ch, seed=5)
    w.scene = None
    w.scene_start(sid)
    w._start_fight({'Fight': fid}, 0, [], False)
    if not w.fight:
        return None
    w.scene['Stage'] = 'fight'
    return w


class Paint(unittest.TestCase):
    """The folder of standees is a scratch one here, so the tests say what is painted."""
    def setUp(self):
        self.dir, self.was = tempfile.mkdtemp(), stand.STANDEES
        stand.STANDEES = self.dir
        stand.forget()

    def tearDown(self):
        stand.STANDEES = self.was
        stand.forget()
        shutil.rmtree(self.dir)

    def paint(self, name, colour=(250, 10, 200)):
        s = pygame.Surface((192, 256), pygame.SRCALPHA)
        pygame.draw.rect(s, colour, (60, 20, 70, 210))
        pygame.draw.ellipse(s, (40, 40, 40), (30, 206, 130, 44))
        pygame.image.save(s, os.path.join(self.dir, 'standee_%s.png' % name))
        stand.forget()

    def name(self, path):
        return path and os.path.basename(path)[8:-4]


class Finding(Paint):
    def test_dexters_first_twelve_are_found_by_the_games_own_names(self):
        for n in ('galen', 'elspet', 'celyn', 'idwal', 'oswin', 'bellamy', 'viggo', 'ysmay', 'the-shepherd', 'a-drowned-sailor',
                  'a-soldier-of-the-host', 'the-door-guardian'):
            self.paint(n)
        for h in world.World(seed=1).party:
            self.assertEqual(self.name(stand.of_hero(h)), h['Name'].lower())
        for pid in ('oswin', 'bellamy', 'viggo', 'ysmay'):
            self.assertEqual(self.name(stand.of_person(pid, 'ch06')), pid)
        for k, n in (('the shepherd', 'the-shepherd'), ('a drowned sailor', 'a-drowned-sailor'), ('a soldier of the Host 3', 'a-soldier-of-the-host'),
                     ('the door guardian', 'the-door-guardian')):
            self.assertEqual(self.name(stand.of_token(k, {'Side': 'foe'})), n)
        self.assertEqual(self.name(stand.of_token('Viggo', {'Side': 'ally'})), 'viggo')
        self.assertIsNone(stand.of_token('owed dead 2', {'Side': 'foe'}))

    def test_one_painting_for_a_crowd_or_one_for_each_face(self):
        self.paint('owed-dead')
        self.paint('owed-dead-2')
        self.assertEqual([self.name(stand.of_token('owed dead %d' % n, {'Side': 'foe'})) for n in (1, 2, 3)], ['owed-dead', 'owed-dead-2', 'owed-dead'])
        self.paint('a-giant-rat')
        self.assertEqual({self.name(stand.of_token(k, {'Side': 'foe'})) for k in ('a giant rat', 'a second rat', 'a third rat')}, {'a-giant-rat'})

    def test_a_hero_the_player_changed_keeps_a_painting_in_their_colours(self):          # 0.15.10: before, a new name was enough to lose it
        self.paint('galen')
        self.paint('hero_old-soldier')
        h = dict(world.World(seed=1).party[0])
        self.assertEqual(self.name(stand.of_hero(h)), 'galen')
        self.assertEqual(self.name(stand.of_hero(dict(h, Look=dict(looks.READY_LOOKS['Galen'])))), 'galen')
        self.assertTrue(stand.of_hero(dict(h, Look=dict(looks.READY_LOOKS['Galen'], Hair='red'))).endswith('standee_galen.png|hair=166,78,40'))
        self.assertIsNone(stand.of_hero(dict(h, Class='Bard')))                                    # the bard's figure is Celyn's, and she is not painted in this folder
        self.assertEqual(self.name(stand.of_hero(dict(h, Name='Hild'))), 'galen')
        self.assertIsNone(stand.of_hero(dict(h, Figure='drawn')))
        self.assertEqual(self.name(stand.of_hero(dict(h, Portrait='old-soldier.png'))), 'hero_old-soldier')
        self.assertEqual(self.name(stand.of_hero(dict(h, Portrait='me at the lake.jpg'))), 'galen')

    def test_nobody_young_is_shown_old(self):
        self.paint('ysmay')
        self.assertTrue(stand.of_person('ysmay', 'ch06'))
        for ch in ('ch09', 'ch10', 'ch11', 'ch12', 'ch13'):
            self.assertIsNone(stand.of_person('ysmay', ch))
        self.paint('ysmay-ch12')
        self.assertEqual(self.name(stand.of_person('ysmay', 'ch12')), 'ysmay-ch12')

    def test_a_file_that_is_no_picture_is_as_good_as_none(self):
        with open(os.path.join(self.dir, 'standee_galen.png'), 'w') as f:
            f.write('not a picture')
        drawn = play.figure(looks.READY_LOOKS['Galen'])
        self.assertEqual(stand.piece(stand.painted('galen'), drawn, 104)[0].get_size(), stand.piece(None, drawn, 104)[0].get_size())


class Board(Paint):
    def test_a_painted_one_takes_the_drawn_ones_place(self):
        def pink():
            w = fight('ch01', 'ch01:s10', 'aldersford-green')
            v = view(w)
            v.draw()
            t = w.fight.tok('the shepherd')
            ox, oy, cs = v.fight_geom
            return v.screen.get_at((ox + t['X'] * cs + cs // 2, oy + t['Y'] * cs + 10))[:3]
        self.assertFalse(pink()[0] > 200 > pink()[1] + 100)
        self.paint('the-shepherd')
        r, g, b = pink()
        self.assertTrue(r > 200 and g < 100 and b > 150, (r, g, b))

    def test_every_fight_is_drawn_and_no_child_is_in_one(self):
        n = 0
        for ch, sid, fid in fights():
            w = fight(ch, sid, fid)
            if not w:
                continue
            n += 1
            self.assertNotIn('ninth', [stand.slug(k) for k in w.fight.b.tokens])
            v, before = view(w), json.dumps(saves.state_of(w), sort_keys=True, default=str)
            for _ in range(3):
                v.draw()
            self.assertEqual(before, json.dumps(saves.state_of(w), sort_keys=True, default=str))
        self.assertGreaterEqual(n, 14)
        self.paint('ninth')
        self.assertIsNone(stand.of_token('Ninth', {'Side': 'ally'}))
        self.assertTrue(stand.of_person('ninth', 'ch01'))

    def test_a_figure_stands_in_its_own_square_and_lies_in_it_when_it_falls(self):
        self.paint('galen')
        drawn = play.figure(looks.READY_LOOKS['Galen'])
        for path in (None, stand.painted('galen')):
            p = stand.piece(path, drawn, play.STAND)
            self.assertTrue(76 < p[0].get_height() <= play.STAND + 4, p[0].get_size())
            self.assertTrue(abs(p[1] - p[0].get_width() // 2) < 20)
            self.assertTrue(p[0].get_height() - 6 <= p[2] <= p[0].get_height() + 1)
            f = stand.fallen(p, 72)
            self.assertTrue(f.get_width() <= 73 and f.get_height() <= 73, f.get_size())

    def test_the_name_under_the_mouse_and_the_writers_line(self):
        with open(os.path.join(self.dir, 'lines.json'), 'w') as f:
            json.dump({'the-shepherd': 'He counts the ones that came home.'}, f)
        stand.forget()
        w = fight('ch01', 'ch01:s10', 'aldersford-green')
        v = view(w)
        said, v.small = [], Ink(v.small)
        v.small.said = said
        v.draw()
        t = w.fight.tok('the shepherd')
        ox, oy, cs = v.fight_geom
        self.assertNotIn('He counts the ones that came home.', said)
        v.mouse = lambda: (ox + t['X'] * cs + 9, oy + t['Y'] * cs + 9)
        v.draw()
        self.assertIn('The shepherd', said)
        self.assertIn('He counts the ones that', ' '.join(said))


class Ink(object):
    def __init__(self, f):
        self.f, self.said = f, []

    def __getattr__(self, k):
        return getattr(self.f, k)

    def render(self, t, *a):
        self.said.append(t)
        return self.f.render(t, *a)


class Dice(unittest.TestCase):
    def test_what_is_read_from_a_roll(self):
        got = stand.dice_in(['[ROLL] the shepherd, initiative: d20 5 +0 DEX = 5', 'Galen waits.',
                             '[ROLL] Galen, longsword at the shepherd: d20 17 +5 attack = 22 vs AC 12. HIT.', '[ROLL] Elspet, Persuasion: d20 4 +2 CHA = 6 vs DC 15. FAILED',
                             '[ROLL] The half-wrapped lamp flickers: d6 3. It is LIT this round.'])
        self.assertEqual([(d['Who'], d['N'], d['End']) for d in got], [('the shepherd', 5, 'initiative'), ('Galen', 17, 'HIT'), ('Elspet', 4, 'FAILED')])

    def test_every_d20_of_a_fight_lies_on_the_tray_as_told(self):
        w = fight('ch01', 'ch01:s10', 'aldersford-green')
        v, n = view(w), 0
        for i in range(24):
            if not w.fight or w.fight.over:
                break
            lines = w.auto('foes')
            v.say(lines)
            told = [int(re.search(r'd20 (\d+)', l).group(1)) for l in lines if l.startswith('[ROLL]') and 'd20' in l]
            if told:
                self.assertEqual([d['N'] for d in v.dice], told[-5:])
                n += 1
            if w.fight and w.scene and w.scene['Stage'] == 'fight':
                v.draw()
        self.assertGreater(n, 3)

    def test_drawing_dice_takes_none_from_the_game(self):
        from ninthlamp import rng
        w = fight('ch01', 'ch01:s10', 'aldersford-green')
        v = view(w)
        v.say(w.auto('foes'))
        was = rng.state() if hasattr(rng, 'state') else None
        for _ in range(60):
            v.draw()
        self.assertEqual(was, rng.state() if hasattr(rng, 'state') else None)


class Talk(unittest.TestCase):
    def people(self):
        for ch in CHAPTERS:
            w = world.World(chapter=ch)
            seen = set()
            for mid, m in w.data['Maps'].items():
                for p in m.get('People', []):
                    if p['Id'] not in seen:
                        seen.add(p['Id'])
                        yield ch, mid, p

    def test_everybody_everywhere_can_be_asked_everything_by_mouse(self):
        n = words = 0
        for ch, mid, p in self.people():
            w = world.World(chapter=ch, seed=3)
            w.scene, w.map_id = None, mid
            v = view(w)
            v.say(w.talk_start(p))
            if not w.talking:
                continue
            v.draw()
            asked, n = set(), n + 1
            while True:
                word = next((x for _, x in v.word_rects if x not in asked and x != 'BYE'), None)
                if not word:
                    break
                r = next(r for r, x in v.word_rects if x == word)
                self.assertTrue(60 <= r.x and r.right <= play.W - 50 and r.bottom < play.ROWS * play.TS - 40, (ch, p['Id'], word, r))
                play.handle(v, w, pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=r.center))
                asked.add(word)
                words += 1
                was, seen = v.font, []
                v.font = Ink(was)
                v.draw()
                seen += v.font.said
                for _ in range(v.talk_more):
                    v.mouse = lambda: (300, 300)
                    play.wheel(v, -1)
                    v.draw()
                    seen += v.font.said
                v.font = was
                whole = ' '.join(' '.join(seen).split())
                for l in v.talk_said()[1]:
                    for row in v.wrap(l, v.font, play.W - 120):
                        self.assertIn(' '.join(row.split()), whole, (ch, p['Id'], word))
            r = next(r for r, x in v.word_rects if x == 'BYE')
            play.handle(v, w, pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(5, 5)))
            self.assertTrue(w.talking)
            play.handle(v, w, pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=r.center))
            self.assertIsNone(w.talking)
            v.draw()
        self.assertGreater(n, 30)
        self.assertGreater(words, 120)

    def test_a_word_can_still_be_typed(self):
        w = world.World(chapter='ch01', seed=3)
        w.scene = None
        v = view(w)
        v.say(w.talk_start('oswin'))
        for ch in 'job':
            play.handle(v, w, pygame.event.Event(pygame.KEYDOWN, key=ord(ch), unicode=ch, mod=0))
        play.handle(v, w, pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, unicode='\r', mod=0))
        v.draw()
        self.assertEqual(v.talk_said()[0], 'JOB')
        self.assertIn('THOUSAND', [x for _, x in v.word_rects])
        self.assertIn('JOB', v.asked_words())

    def test_a_stranger_has_no_name_yet(self):
        w = world.World(chapter='ch06', seed=3)
        w.scene = None
        v = view(w)
        self.assertEqual(v.person_name('brassey'), '')
        w.talk_start('brassey')
        w.ask('NAME')
        self.assertEqual(v.person_name('brassey'), 'Captain Brassey')
        self.assertEqual(v.person_name('toll-man'), 'The toll man')


class Scenes(unittest.TestCase):
    def test_who_stands_in_a_scene(self):
        self.assertEqual(stand.cast('Mother Bellamy has the cord in her hands. "Oswin says so," she says. Behind her, Ninth is teaching the dog to sit.'), ['bellamy', 'ninth'])
        self.assertEqual(stand.cast('Oswin said the dark takes. The Ninth burns. In the pocket of Ysmay\'s coat is a key. Ferrand is gone.'), [])
        self.assertEqual(stand.cast('"Lamplighters," says Captain Roderick Amory.'), ['amory'])
        self.assertEqual(stand.cast('The king is counting.', 'ch11:s11'), [])

    def test_the_table_never_pushes_a_word_out_of_the_box(self):
        n = 0
        for ch in CHAPTERS:
            w = world.World(chapter=ch, seed=2)
            for sid in w.scenes:
                w.scene = None
                w.scene_start(sid)
                if not w.scene or w.scene['Stage'] != 'pick' or not v_cast(w):
                    continue
                v = view(w)
                v.scene_low = 0
                v.draw()
                self.assertLess(v.scene_low, 30 + play.ROWS * play.TS - 40, sid)
                n += 1
        self.assertGreater(n, 30)

    def test_what_the_table_shows_is_in_the_folder(self):
        for n in ('galen', 'elspet', 'celyn', 'idwal'):
            self.assertTrue(stand.painted(n), n)


def v_cast(w):
    return stand.cast(' '.join(w.scene_text()), w.scene['Id'])


if __name__ == '__main__':
    unittest.main()

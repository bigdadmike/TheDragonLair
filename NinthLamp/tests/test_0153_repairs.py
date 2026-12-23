"""0.15.3 (Duet): cards GEM-520 and GEM-521, every item. The old saves in tests/saves_0152 were written by 0.15.2 itself."""
import glob
import json
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'view'))
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
import pygame  # noqa: E402
import play  # noqa: E402
from ninthlamp import looks, rng, rules, saves, savekit, world  # noqa: E402

OLD = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'saves_0152')
PARTS = sorted(os.path.basename(f)[:4] for f in glob.glob(os.path.join(world.STORY, '*-map.json')) if os.path.basename(f)[4:] == '-map.json')


def setUpModule():
    pygame.init()


def everybody():
    """(chapter, map, person) for every person on every map of every part."""
    for ch in PARTS:
        w = world.World(chapter=ch, seed=1)
        for mid, m in w.data['Maps'].items():
            for p in m.get('People', []):
                yield ch, mid, p


def key(v, k, ch=''):
    return play.handle(v, v.w, pygame.event.Event(pygame.KEYDOWN, key=k, mod=0, unicode=ch, scancode=0))


def click(v, pos):
    return play.handle(v, v.w, pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos))


class Talk(unittest.TestCase):
    """GEM-520."""
    def test_everybody_answers_and_lets_go(self):
        n = 0
        for ch, mid, p in everybody():
            for leave in ('BYE', 'bye', 'ESC'):
                w = world.World(chapter=ch, seed=1)
                w.scene, w.map_id = None, mid
                w.talk_start(p)
                at = (ch, mid, p['Id'])
                self.assertTrue(w.talking, at)
                said = ' '.join(w.ask('NAME'))
                self.assertTrue(said.strip() and '...' not in said, at)
                w.ask(leave)
                self.assertIsNone(w.talking, at)
                n += 1
        self.assertEqual(n, 49 * 3)                                  # 0.15.5: and Oswin on his step at the end

    def test_everybody_through_the_windows_own_keys(self):
        for ch, mid, p in everybody():
            w = world.World(chapter=ch, seed=1)
            w.scene, w.map_id, (w.x, w.y) = None, mid, p['At']
            v = play.View(pygame.display.set_mode((play.W, play.H)), w)
            v.say(w.talk_start(p))
            for c in 'name':
                key(v, ord(c), c)
            key(v, pygame.K_RETURN)
            v.draw()
            self.assertTrue(key(v, pygame.K_ESCAPE))
            self.assertIsNone(w.talking, (ch, mid, p['Id']))
            self.assertFalse(v.leaving)

    def test_no_answer_anywhere_is_empty(self):
        for f in glob.glob(os.path.join(world.STORY, '*-talk.json')):
            for pid, t in json.load(open(f, encoding='utf-8')).get('People', {}).items():
                for word, lines in t.get('Words', {}).items():
                    self.assertTrue(lines and all(isinstance(l, str) and l.strip() for l in lines), (f, pid, word))

    def test_the_last_chapters_say_shakespeares_own_words(self):
        """Every answer of chapters 11 to 13 stands word for word in the chapter's own TALK section."""
        for ch in ('ch11', 'ch12', 'ch13'):
            talk = world._load('%s-the-ninth-lamp.md' % ch).split('## TALK (keywords)')[1]
            for pid, t in json.loads(world._load('%s-talk.json' % ch))['People'].items():
                self.assertNotIn('Scene', t['Look'])
                for word, lines in t['Words'].items():
                    if word != 'UNKNOWN':
                        self.assertIn('%s: "%s"' % (word, lines[0]), talk, (ch, pid))

    def test_asking_about_the_miller_brings_him(self):
        w = world.World(chapter='ch02', seed=1)
        w.scene, w.map_id = None, 'aldersford'
        self.assertNotIn('gwilym', [p['Id'] for p, _ in w.people()])
        w.talk_start('bellamy')
        w.ask('MILLER')
        self.assertIn('ask-gwilym', w.flags)
        self.assertNotIn('', w.flags)
        self.assertIn('gwilym', [p['Id'] for p, _ in w.people()])

    def test_what_a_talk_writes_is_written_once(self):
        w = world.World(seed=1)
        w.scene = None
        w.talk_start('oswin')
        n = len(w.journal.lines)
        self.assertIn('JOURNAL: Oswin: the dark takes a tenth, and does not ask.', w.ask('DARK'))
        self.assertEqual(len(w.journal.lines), n + 1)
        w.ask('DARK')
        self.assertEqual(len(w.journal.lines), n + 1)

    def test_a_line_already_written_or_paid_is_not_written_again(self):
        for paid in (False, True):
            w = world.World(seed=1)
            w.scene = None
            i = w.journal.add('party', 'Oswin: the dark takes a tenth, and does not ask.')
            if paid:
                w.journal.pay(i)
            n = len(w.journal.lines)
            w.talk_start('oswin')
            w.ask('DARK')
            self.assertEqual(len(w.journal.lines), n)

    def test_no_writers_note_on_the_lives_page(self):
        for ch, mid, p in everybody():
            w = world.World(chapter=ch, seed=1)
            w.scene, w.map_id = None, mid
            w.talk_start(p)
            w.ask('NAME')
            line = w.party[0]['Life'][-1]
            self.assertNotRegex(line, r'[Ss]cene|ask-gwilym|, \.|at \.', (ch, p['Id']))

    def test_a_person_with_no_words(self):
        w = world.World(seed=1)
        w.scene = None
        w.data['Maps']['wickmere']['People'].append({'Id': 'nobody', 'At': [1, 1], 'Talk': 'ch01-talk.json:nobody'})
        for who in ({'Id': 'nobody', 'Talk': 'ch01-talk.json:nobody'}, 'nobody at all', {'Id': 'x'}):
            self.assertEqual(len(w.talk_start(who)), 1)
            self.assertIsNone(w.talking)

    def test_a_save_made_inside_the_trap_can_be_left(self):
        for leave in ('esc', 'bye'):
            v = play.View(pygame.display.set_mode((play.W, play.H)), world.World(seed=1))
            v.take(saves.world_from(json.load(open(os.path.join(OLD, 'trapped_with_bellamy_ch02.json')))))
            self.assertEqual(v.w.talking, 'bellamy')
            self.assertIn('Bellamy', ' '.join(v.w.ask('NAME')))
            if leave == 'esc':
                key(v, pygame.K_ESCAPE)
            else:
                for c in 'bye':
                    key(v, ord(c), c)
                key(v, pygame.K_RETURN)
            self.assertIsNone(v.w.talking)
            self.assertIn('ask-gwilym', v.w.flags)          # the nameless flag it carried has its name
            self.assertNotIn('', v.w.flags)

    def test_oswin_at_the_end_of_chapter_eleven(self):
        v = play.View(pygame.display.set_mode((play.W, play.H)), world.World(seed=1))
        v.take(saves.world_from(json.load(open(os.path.join(OLD, 'end_of_ch11.json')))))
        key(v, pygame.K_t, 't')
        self.assertEqual(v.w.talking, 'oswin')
        for c in 'wife':
            key(v, ord(c), c)
        key(v, pygame.K_RETURN)                              # Enter asks him; it does not walk off into the next chapter
        self.assertEqual(v.w.chapter, 'ch11')
        self.assertIn('I cannot say it. Fetch it for me.', v.msgs)
        key(v, pygame.K_ESCAPE)
        self.assertIsNone(v.w.talking)
        key(v, pygame.K_RETURN)
        self.assertEqual(v.w.chapter, 'in09')


class Saves(unittest.TestCase):
    """GEM-521."""
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.v = self.window()

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def window(self, w=None):
        """The game opened: a new window on the first screen, as main() opens it (or past it, with a world)."""
        v = play.View(pygame.display.set_mode((play.W, play.H)), w or world.World())
        v.setup = None if w else looks.new_setup()
        v.shelf = saves.Shelf(self.dir)
        v.look_for_saves()
        return v

    def files(self):
        return sorted(f for f in os.listdir(self.dir) if f.endswith('.save.json'))

    def test_f5_f9_j_and_l_in_a_scene_of_every_part(self):
        for ch in PARTS:
            v = self.window(world.World(chapter=ch, seed=2))
            w = v.w
            self.assertTrue(w.scene, ch)
            was = json.dumps(saves.state_of(w), sort_keys=True)
            for k in (pygame.K_j, pygame.K_l):
                key(v, k)
                self.assertTrue(v.page_open(), ch)
                v.draw()
                key(v, pygame.K_1)                           # behind a page no reply is picked
                key(v, pygame.K_ESCAPE)
                self.assertFalse(v.page_open() or v.leaving, ch)
            self.assertEqual(json.dumps(saves.state_of(w), sort_keys=True), was, ch)
            key(v, pygame.K_F5)
            self.assertEqual(v.msgs[-1], 'Saved.', ch)
            there = (w.map_id, w.x, w.y, w.scene['Id'], w.scene['Stage'], list(w.flags))
            key(v, pygame.K_1)
            key(v, pygame.K_F9)
            w = v.w
            self.assertEqual((w.map_id, w.x, w.y, w.scene['Id'], w.scene['Stage'], list(w.flags)), there, ch)

    def test_the_letters_still_type_in_a_talk(self):
        w = world.World(seed=1)
        w.scene = None
        v = self.window(w)
        w.talk_start('oswin')
        key(v, pygame.K_j, 'j')
        key(v, pygame.K_l, 'l')
        self.assertEqual(v.typed, 'jl')
        self.assertFalse(v.page_open())

    def test_the_game_keeps_itself_and_carries_on(self):
        v = self.window(world.World(chapter='ch04', seed=3))
        v.shelf.new_company(v.w)
        v.autosave()
        self.assertEqual(len(self.files()), 1)
        key(v, pygame.K_1)
        v.ask_die = None
        v.autosave()
        want = json.dumps(saves.state_of(v.w), sort_keys=True)
        nxt = rng.state()
        v2 = self.window()                                   # the PC was switched off here
        rng.init(99)
        self.assertEqual(len(v2.kept), 1)
        self.assertIn('Chapter 4', v2.kept[0][1])
        v2.draw()
        key(v2, pygame.K_RETURN)
        self.assertIsNone(v2.setup)
        self.assertEqual(json.dumps(saves.state_of(v2.w), sort_keys=True), want)
        self.assertEqual(rng.state(), nxt)

    def test_esc_closes_the_page_then_asks(self):
        v = self.window(world.World(chapter='ch04', seed=3))
        key(v, pygame.K_j)
        self.assertTrue(key(v, pygame.K_ESCAPE))
        self.assertFalse(v.leaving)
        self.assertTrue(key(v, pygame.K_ESCAPE))
        self.assertTrue(v.leaving)
        v.draw()
        self.assertTrue(key(v, pygame.K_1))                  # the question takes every other key
        self.assertEqual(v.w.scene['Stage'], 'pick')
        self.assertTrue(key(v, pygame.K_ESCAPE))
        self.assertFalse(v.leaving)
        key(v, pygame.K_ESCAPE)
        v.draw()
        stay = next(r for r, go in v.leave_rects if not go)
        self.assertTrue(click(v, stay.center))
        key(v, pygame.K_ESCAPE)
        v.draw()
        go = next(r for r, go in v.leave_rects if go)
        self.assertFalse(click(v, go.center))
        key(v, pygame.K_ESCAPE)
        self.assertFalse(key(v, pygame.K_y))

    def test_esc_in_a_fight_and_on_the_first_screen(self):
        v = self.window()
        self.assertTrue(key(v, pygame.K_ESCAPE))
        self.assertTrue(v.leaving)
        w = world.World(seed=3)
        w.scene_start('ch01:s10')
        while w.scene['Stage'] != 'fight':
            w.pick(0) if w.scene['Stage'] == 'pick' else w.go_on()
        v = self.window(w)
        self.assertTrue(key(v, pygame.K_ESCAPE))
        self.assertTrue(v.leaving)
        v.draw()
        key(v, pygame.K_ESCAPE)
        key(v, pygame.K_F5)
        self.assertIn('Not in the middle of this', v.msgs[-1])
        v.autosave(now=True)
        self.assertEqual(self.files(), [])

    def test_a_cut_off_file(self):
        v = self.window(world.World(chapter='ch04', seed=3))
        key(v, pygame.K_F5)
        first = v.w.scene['Stage']
        key(v, pygame.K_1)
        v.ask_die = None
        key(v, pygame.K_F5)
        p = os.path.join(self.dir, self.files()[0])
        text = open(p, encoding='utf-8').read()
        for cut in (text[:len(text) // 2], '', 'not a save', '[]'):
            open(p, 'w', encoding='utf-8').write(cut)
            key(v, pygame.K_F9)                              # the one before it
            self.assertEqual(v.w.scene['Stage'], first)
            self.assertIn('the one before it', ' '.join(v.msgs))
        os.remove(p + '.bak')
        w = v.w
        key(v, pygame.K_F9)                                  # none left: said, and the game goes on
        self.assertIs(v.w, w)
        self.assertRegex(v.msgs[-1], 'could not be read|not a save')
        self.assertEqual(open(p, encoding='utf-8').read(), '[]')      # and nothing was thrown away
        self.assertEqual(self.window().kept, [])
        self.assertEqual(self.window().shelf.unread, 1)

    def test_a_save_of_something_that_is_gone(self):
        good = saves.state_of(world.World(chapter='ch04', seed=3))
        good = json.loads(json.dumps(good))
        bad = [dict(good, scene=dict(good['scene'], Id='ch04:s99')), dict(good, scene=dict(good['scene'], Next='ch04:s99')),
               dict(good, map_id='oldmap'), dict(good, chapter='ch99'), dict(good, chapter='../ch04'), dict(good, x=900), dict(good, x=None),
               dict(good, party=[]), dict(good, party=[{'Name': 'Maren'}]), dict(good, scene=dict(good['scene'], Stage='fight')),
               {k: v for k, v in good.items() if k != 'journal'}, dict(good, journal={'lines': [{}]}), dict(good, flags=None), {}, [], None, 7]
        v = self.window(world.World(seed=1))
        v.shelf.new_company(v.w)
        w, dice = v.w, rng.state()
        rules.STYLE = 'story'
        for i, st in enumerate(bad):
            with self.assertRaises(saves.SaveRefused, msg=i):
                saves.world_from(st)
            v.shelf.kit.save(w.company, st)
            shutil.rmtree(os.path.join(self.dir, '_Delete'), ignore_errors=True)
            if os.path.exists(v.shelf.kit.path(w.company) + '.bak'):
                os.remove(v.shelf.kit.path(w.company) + '.bak')
            key(v, pygame.K_F9)
            self.assertIs(v.w, w, i)
            self.assertIn('That save could not be read', v.msgs[-1], i)
            self.assertEqual((rng.state(), rules.STYLE), (dice, 'story'), i)

    def test_every_part_of_a_save_missing_in_turn(self):
        good = json.loads(json.dumps(saves.state_of(world.World(chapter='ch09', seed=3))))
        opened = 0
        for k in good:
            try:
                saves.world_from({a: b for a, b in good.items() if a != k})
                opened += 1
            except saves.SaveRefused:
                pass
        self.assertGreater(opened, 10)

    def test_a_new_company_after_an_old_one(self):
        v = self.window(world.World(chapter='ch04', seed=3))
        key(v, pygame.K_F5)
        v.autosave()
        old = {f: open(os.path.join(self.dir, f), encoding='utf-8').read() for f in self.files()}
        self.assertEqual(len(old), 2)
        v = self.window()
        key(v, pygame.K_n, 'n')
        for _ in range(2):
            key(v, pygame.K_RETURN)
        for _ in range(4):
            key(v, pygame.K_TAB)
        self.assertIsNone(v.setup)
        v.autosave()
        key(v, pygame.K_F5)
        for f, text in old.items():                          # the same leader's name, and still not one letter of it touched
            self.assertEqual(open(os.path.join(self.dir, f), encoding='utf-8').read(), text)
        v = self.window()
        self.assertEqual(len(v.kept), 2)
        v.draw()
        key(v, pygame.K_2)
        self.assertEqual(v.w.chapter, 'ch04')

    def test_f9_opens_the_players_own_save_not_the_games(self):
        v = self.window(world.World(chapter='ch04', seed=3))
        key(v, pygame.K_F9)
        self.assertIn('No save yet', v.msgs[-1])
        key(v, pygame.K_F5)
        key(v, pygame.K_1)
        v.ask_die = None
        v.autosave()
        key(v, pygame.K_F9)
        self.assertEqual(v.w.scene['Stage'], 'pick')

    def test_the_company_is_the_same_across_chapters(self):
        w = world.World(chapter='ch02', seed=1)
        w.company, w.scene, w.over = 'maren-1234', None, True
        self.assertEqual(w.next_chapter().company, 'maren-1234')

    def test_a_folder_that_cannot_be_written(self):
        v = self.window(world.World(chapter='ch04', seed=3))
        flat = os.path.join(self.dir, 'a_file')
        open(flat, 'w').close()
        v.shelf = saves.Shelf(os.path.join(flat, 'saves'))
        key(v, pygame.K_F5)
        self.assertIn('could not be saved', v.msgs[-1])
        v.autosave()
        n = len(v.msgs)
        key(v, pygame.K_1)
        v.ask_die = None
        v.autosave()
        self.assertEqual(sum('could not be saved' in m for m in v.msgs[n:]), 0)      # said once, not at every scene

    def test_saves_from_0152_carry_on(self):
        for f in sorted(os.listdir(OLD)):
            d = json.load(open(os.path.join(OLD, f), encoding='utf-8'))
            shutil.copy(os.path.join(OLD, f), os.path.join(self.dir, 'quick.json'))
            v = self.window()
            self.assertEqual(len(v.kept), 1, f)
            v.draw()
            key(v, pygame.K_RETURN)
            w = v.w
            self.assertEqual([h['Name'] for h in w.party], [h['Name'] for h in d['party']], f)
            self.assertEqual((w.chapter, w.map_id, w.x, w.y, w.items, w.style), (d['chapter'], d['map_id'], d['x'], d['y'], d['items'], d['style']), f)
            self.assertEqual(w.journal.lines, d['journal']['lines'], f)
            self.assertEqual([h['Hp'] for h in w.party], [h['Hp'] for h in d['party']], f)
            self.assertFalse(os.path.exists(os.path.join(self.dir, 'quick.json')))
            self.assertTrue(os.path.exists(os.path.join(self.dir, 'quick.json.pre-savekit')))
            self.tearDown()
            os.makedirs(self.dir)

    def test_a_bad_old_save_is_left_alone(self):
        p = os.path.join(self.dir, 'quick.json')
        with open(p, 'w') as h:
            h.write('{"party": [')
        v = self.window()
        self.assertEqual(v.kept, [])
        v.draw()
        self.assertEqual(open(p).read(), '{"party": [')

    def test_loading_chapter_nine_does_not_strike_a_second_name(self):
        """Chapter 9 opens by striking a name. 0.15.2 did it again to the saved heroes each time such a save was opened."""
        w = world.World(chapter='ch09', seed=4)
        a = json.dumps(saves.state_of(w), sort_keys=True)
        self.assertEqual(json.dumps(saves.state_of(saves.world_from(json.loads(a))), sort_keys=True), a)

    def test_the_browser_copy_keeps_its_way(self):
        """web/main.py uses play.save, play.load and play.SAVE; on a page Esc asks nothing and nothing is written beside it."""
        was, line = play.SAVE, play.KEYS_LINE
        play.SAVE = os.path.join(self.dir, 'page.json')
        play.KEYS_LINE = play.WEB_KEYS_LINE
        try:
            w = world.World(chapter='ch05', seed=1)
            play.save(w)
            nw = world.World()
            self.assertTrue(play.load(nw))
            self.assertEqual((nw.chapter, nw.scene['Id']), ('ch05', w.scene['Id']))
            with open(play.SAVE, 'w') as h:
                h.write('{')
            with self.assertRaises(saves.SaveRefused):
                play.load(nw)
            self.assertEqual(nw.chapter, 'ch05')
            v = play.View(pygame.display.set_mode((play.W, play.H)), nw)
            self.assertFalse(key(v, pygame.K_ESCAPE))
            self.assertFalse(v.leaving)
        finally:
            play.SAVE, play.KEYS_LINE = was, line


if __name__ == '__main__':
    unittest.main()

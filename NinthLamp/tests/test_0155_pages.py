"""0.15.5 (Duet), card GEM-523: nothing runs out of its box. Scenes, the journal, the lives and the news turn their pages; a fight's goal
stays on the screen; the window fits the screen it opens on; and the game has a last page with a way to begin again."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_0153_repairs import PARTS, key  # noqa: E402
from test_0154_burned_and_dice import fights  # noqa: E402
import pygame  # noqa: E402
import play  # noqa: E402
import pages  # noqa: E402
import window  # noqa: E402
from ninthlamp import world  # noqa: E402
from ninthlamp.journal import GAP  # noqa: E402

LOW = 30 + play.ROWS * play.TS - 40                                # the foot of the tallest box


def setUpModule():
    pygame.init()


class Ink(object):
    """A font that keeps what it was asked to draw."""
    def __init__(self, f, said):
        self.f, self.said = f, said

    def __getattr__(self, k):
        return getattr(self.f, k)

    def render(self, t, *a):
        self.said.append(t)
        return self.f.render(t, *a)


def view(w):
    v = play.View(pygame.display.set_mode((play.W, play.H)), w)
    v.said = []
    v.font, v.small, v.big = (Ink(f, v.said) for f in (v.font, v.small, v.big))
    return v


def drawn(v):
    del v.said[:]
    v.draw()
    return list(v.said)


def turn(v, k, uni=''):
    key(v, k, uni)


class Scenes(unittest.TestCase):
    def read(self, v, where):
        """Every page of the scene, from the first; all its rows are there, in order, and inside the box."""
        v._plate_seen = v.w.scene['Id']
        body, said, opts = v.scene_rows()
        want = [l for l in body + said if l]
        v.scene_at = None
        drawn(v)
        while v.turn_scene(-1):
            pass
        got, n = [], 0
        while True:
            got += [t for t in drawn(v)]
            self.assertLessEqual(v.scene_low if v.reply_rects else 0, LOW, where)
            n += 1
            if not v.turn_scene(1):
                break
        self.assertTrue(v.reply_rects, where)
        self.assertEqual([t for t in got if t in set(want)][:0], [], where)
        left = list(got)
        for l in want:
            self.assertIn(l, left, where)
            left = left[left.index(l) + 1:] if l in left else left
        return n

    def test_every_scene_as_it_opens(self):
        for ch in PARTS:
            w = world.World(chapter=ch, seed=1)
            v = view(w)
            for sid in w.scenes:
                w.scene = {'Id': sid, 'Stage': 'pick', 'Said': []}
                self.read(v, sid)

    def test_every_answer(self):
        many = 0
        for ch in PARTS:
            for sid in world.World(chapter=ch, seed=1).scenes:
                w = world.World(chapter=ch, seed=2)
                for i in range(len(w.scenes[sid]['Replies'])):
                    w = world.World(chapter=ch, seed=3 + i)
                    w.scene = {'Id': sid, 'Stage': 'pick', 'Said': []}
                    if i >= len(w.replies()):
                        continue
                    w.pick(i)
                    if w.scene and w.scene['Stage'] == 'after':
                        many += self.read(view(w), (sid, i)) > 1
        self.assertGreater(many, 0)

    def home(self, lines=60):
        w = world.World(chapter='ch13', seed=4)
        w.flags += ['ending-relit', 'count=2140000,310400,3,60', 'reckoning=0']
        for i in range(lines):
            w.journal.add('party', 'Night %d. We walked, and somebody told the one about the ferryman and the two geese, and nobody minded that it was long.' % i)
        w.scene = {'Id': 'ch13:s10', 'Stage': 'pick', 'Said': []}
        return w

    def test_the_last_scene_of_the_game_can_be_read(self):
        w = self.home()
        v = view(w)
        self.assertGreater(self.read(v, 'home') + 1, 1)
        w.pick(0)
        self.assertGreater(self.read(v, 'home, after'), 3)

    def test_an_answer_opens_at_what_was_just_said(self):
        w = self.home()
        v = view(w)
        drawn(v)
        w.pick(0)
        said = drawn(v)
        self.assertTrue(any('READ BACK' in t for t in said))
        self.assertFalse(any('thousand miles' in t for t in said))
        turn(v, pygame.K_PAGEUP)
        self.assertTrue(any('sea' in t or 'came back' in t for t in drawn(v)))
        n = 0
        while w.scene:                                            # Space reads to the end, and then goes on
            turn(v, pygame.K_SPACE)
            drawn(v)
            n += 1
        self.assertGreater(n, 3)
        self.assertTrue(w.over)

    def test_a_number_answers_nothing_that_is_not_on_the_screen(self):
        w = self.home()
        v = view(w)
        w.scenes['ch13:s10']['Text'] = ['A long evening, told slowly. ' * 12] * 9
        drawn(v)
        self.assertEqual(v.reply_rects, [])
        turn(v, pygame.K_1, '1')
        self.assertEqual(w.scene['Stage'], 'pick')
        drawn(v)
        self.assertTrue(v.reply_rects)
        turn(v, pygame.K_1, '1')
        self.assertEqual(w.scene['Stage'], 'after')

    def test_cut(self):
        for n in range(0, 90):
            rows = [('' if i % 7 == 6 else 'r%d' % i) for i in range(n)]
            for full, last in ((21, 21), (21, 9), (21, 1), (5, 5)):
                got = pages.cut(rows, full, last)
                self.assertEqual([r for p in got for r in p if r], [r for r in rows if r])
                self.assertTrue(all(len(p) <= full for p in got) and len(got[-1]) <= last)


class Journal(unittest.TestCase):
    def test_every_line_is_on_some_page(self):
        w = world.World(chapter='ch08', seed=5)
        w.scene = None
        for i in range(70):
            w.journal.add(w.party[i % 4]['Name'], 'Line %d, and it goes on for a good while longer than the page is wide, the way the lines of tired people do, up to its number again: %d.' % (i, i))
        v = view(w)
        turn(v, pygame.K_j, 'j')
        text = ' '.join(drawn(v))
        self.assertIn('Line 69,', text)                              # it opens at the newest
        self.assertGreater(v.page_n, 5)
        for _ in range(20):
            turn(v, pygame.K_LEFT)
            text += ' ' + ' '.join(drawn(v))
        for i in range(70):
            self.assertIn('Line %d,' % i, text)
            self.assertIn('again: %d.' % i, ' '.join(text.split()))
        self.assertEqual(v.page_at, 0)
        rect, _ = next(r for r in v.page_rects if r[1] == 'on')      # and by the mouse
        play.handle_click(v, rect.center)
        self.assertEqual(v.page_at, 1)
        rect, _ = next(r for r in v.page_rects if r[1] == 'close')
        play.handle_click(v, rect.center)
        self.assertFalse(v.page_open())

    def test_no_line_is_wider_than_the_page(self):
        w = world.World(chapter='ch08', seed=5)
        w.journal.add('party', 'x ' * 400)
        v = view(w)
        v.journal_open = True
        for t in drawn(v):
            self.assertLessEqual(v.small.size(t)[0], play.W - 24)

    def test_a_long_life(self):
        w = world.World(chapter='ch08', seed=5)
        w.scene = None
        w.party[2]['Life'] = ['Did the thing with the number %d on it, in the rain, and was not thanked for it by anybody who mattered.' % i for i in range(60)]
        v = view(w)
        v.open_page(life=2)
        text = ' '.join(drawn(v))
        self.assertIn('number 59 ', text)
        for _ in range(12):
            turn(v, pygame.K_UP)
            text += ' ' + ' '.join(drawn(v))
        for i in range(60):
            self.assertIn('number %d ' % i, text)
        turn(v, pygame.K_RIGHT)
        self.assertEqual((v.life_open, v.page_at), (3, None))


class TheFight(unittest.TestCase):
    def test_every_fight_says_what_it_is_for(self):
        seen = set()
        for ch, sid, i, o in fights():
            w = world.World(chapter=ch, seed=2)
            w.scene = {'Id': sid, 'Stage': 'pick', 'Said': []}
            w._fight_from(o) if hasattr(w, '_fight_from') else None
            for n in range(len(w.replies())):
                w = world.World(chapter=ch, seed=2 + n)
                w.scene = {'Id': sid, 'Stage': 'pick', 'Said': []}
                if n < len(w.replies()):
                    w.pick(n)
                if w.fight:
                    break
            if not w.fight:
                continue
            v = view(w)
            v.say(['Something is said, and then something else is said, at length, about the weather.'] * 30)
            said = drawn(v)
            self.assertTrue(any(t.startswith('Goal: ') for t in said), sid)
            self.assertLessEqual(len(v.wrap('Goal: ' + w.fight.goal(), v.small, play.W - 244)), 2)
            seen.add(w.fight.goal())
        self.assertGreater(len(seen), 7)

    def test_old_news_can_be_read_again(self):
        w = world.World(chapter='ch08', seed=5)
        w.scene = None
        v = view(w)
        v.say(['News number %d.' % i for i in range(40)])
        self.assertIn('News number 39.', drawn(v))
        text = []
        for _ in range(14):
            turn(v, pygame.K_PAGEUP)
            text += drawn(v)
        self.assertIn('News number 0.', text)
        v.say(['Something new.'])
        self.assertIn('Something new.', drawn(v))


class TheEnd(unittest.TestCase):
    def test_every_ending_has_a_last_page_and_a_way_to_begin_again(self):
        for flag, name in play.View.ENDINGS:
            w = world.World(chapter='ch13', seed=4)
            w.scene, w.over = None, True
            w.flags += [flag, 'count=2140000,310400,3,60', 'reckoning=0']
            v = view(w)
            said = drawn(v)
            self.assertIn(name, said)
            self.assertTrue(any('2,140,000' in t for t in said))
            for h in w.party:
                self.assertIn(h['Name'], said)
            turn(v, pygame.K_j, 'j')
            self.assertIn('THE JOURNAL', drawn(v))
            turn(v, pygame.K_j, 'j')
            drawn(v)
            rect, _ = next(r for r in v.end_rects if r[1] == 'new')
            play.handle(v, v.w, pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=rect.center))
            self.assertEqual(v.setup['Step'], 'welcome')
            drawn(v)

    def test_a_chapter_s_end_is_not_the_game_s(self):
        w = world.World(chapter='ch05', seed=4)
        w.scene, w.over = None, True
        self.assertFalse(view(w).the_end())


class TheWindow(unittest.TestCase):
    def test_it_opens_inside_the_screen(self):
        size = (play.W, play.H)
        for desk in ((1280, 720), (1280, 800), (1366, 768), (1920, 1080), (2560, 1440), (3840, 2160)):
            w, h = window.opening(size, desk)
            self.assertLessEqual(w, desk[0])
            self.assertLessEqual(h, desk[1] - 80)
            self.assertAlmostEqual(w / float(h), size[0] / float(size[1]), delta=.02)
            self.assertGreater(h, desk[1] * .7)

    def test_the_mouse_lands_where_it_points(self):
        for real in ((912, 814), (762, 680), (1920, 1080), (1366, 768), (500, 900)):
            win = window.Window((play.W, play.H), desktop=(1366, 768))
            win.real = pygame.Surface(real)
            k, x, y = window.lay(win.size, real)
            for gx, gy in ((0, 0), (456, 407), (911, 813)):
                at = win.to_game((x + gx * k, y + gy * k))
                self.assertLessEqual(max(abs(at[0] - gx), abs(at[1] - gy)), 2)
            self.assertLessEqual(k * play.W, real[0] + 1)
            self.assertLessEqual(k * play.H, real[1] + 1)

    def test_full_and_back(self):
        win = window.Window((play.W, play.H), desktop=(1366, 768))
        was = win.real.get_size()
        win.toggle()
        self.assertTrue(win.full)
        win.canvas.fill((200, 30, 30))
        win.show()
        win.toggle()
        self.assertEqual((win.full, win.small), (False, was))
        k, x, y = window.lay(win.size, win.real.get_size())
        ev = win.event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(int(x + play.W * k) - 1, int(y + play.H * k) - 1)))
        self.assertGreater(ev.pos[0], play.W - 4)


class SmallThings(unittest.TestCase):
    def at(self, sid, **k):
        w = world.World(chapter=sid[:4], seed=6)
        w.flags += k.get('flags', [])
        w.scene = {'Id': sid, 'Stage': 'pick', 'Said': []}
        return w

    def test_none_of_us(self):
        for sid in ('ch13:s08', 'ch13:s09'):
            for first in (None, 2):
                w = self.at(sid)
                w.pick(0)
                self.assertEqual(w.price_choices()[-1]['Text'], 'None of us. Step back.')
                if first is not None:                              # "No. Not her.", and then nobody at all
                    w.choose_price(first)
                    w.choose_price(1)
                w.choose_price(4)
                self.assertEqual((w.scene['Id'], w.scene['Stage'], len(w.party)), (sid, 'pick', 4))
                self.assertTrue(any('Step back' in str(r) for r in w.replies()))
                v = view(w)
                drawn(v)
                w.pick(0)                                          # and the second time it can still be done
                w.choose_price(0)
                w.choose_price(0)
                self.assertEqual(len(w.party), 3)

    def test_the_named_king_sends_every_line_home(self):
        w = self.at('ch13:s07')
        ids = [w.journal.add('party', 'Line %s.' % c) for c in 'abcd']
        w.journal.pay(ids[0])
        w.journal.dark_takes(3)
        w.journal.strike('Celyn')
        self.assertIn(GAP, w.journal.recap())
        self.assertFalse(any(GAP in t for t in w.scene_text()))
        w.pick(0)
        self.assertNotIn(GAP, w.journal.recap())
        self.assertIn('Line a.', w.journal.recap())
        w.go_on()
        self.assertTrue(any('the words are there again' in t for t in w.scene_text()))
        self.assertFalse(any('nobody fills it in' in t for t in w.scene_text()))
        said = ' '.join(w.pick(0))
        self.assertIn(', 0 of them gaps', said)

    def test_no_other_ending_does(self):
        w = self.at('ch13:s06')
        w.journal.pay(w.journal.lines[0]['Id'])
        w.pick(0)
        self.assertIn(GAP, w.journal.recap())
        w.go_on()
        self.assertTrue(any('nobody fills it in' in t for t in w.scene_text()))

    def test_the_one_who_says_the_words_pays_first(self):
        w = self.at('ch01:s11', flags=['lighter=Celyn'])
        w.scene.update(Stage='choose', Choose=True)
        got = [l['Who'] for l in w.price_choices()]
        self.assertEqual(got[0], 'Celyn')
        self.assertGreater(len(set(got)), 1)

    def test_a_reply_with_no_answer_goes_straight_on(self):
        w = self.at('ch13:s05')
        v = view(w)
        drawn(v)
        turn(v, pygame.K_3, '3')
        self.assertEqual((w.scene['Id'], w.scene['Stage']), ('ch13:s08', 'pick'))

    def test_the_choosing_page_asks_its_own_question(self):
        for sid, flags, asks, never in (('ch13:s08', [], 'Which of you will hold the book?', 'The lamp takes'), ('ch13:s09', [], 'Whose name goes', 'The lamp takes'),
                                        ('ch07:s08', [], 'Who takes it down?', 'The lamp takes'), ('ch06:s01', [], 'The lamp takes', 'Bell')):
            w = self.at(sid, flags=flags)
            v = view(w)
            w.pick(0)
            self.assertEqual(w.scene['Stage'], 'choose', sid)
            t = ' '.join(drawn(v))
            self.assertIn(asks, t)
            self.assertNotIn(never, t)
            self.assertNotIn(' : None', t)
            self.assertLess(v.scene_low, LOW + 30)

    def test_scenes_told_somewhere_else_are_shown_there(self):
        for sid, flags, where, lit in (('in02:s01', [], 'tollbridge', False), ('in02:s04', [], 'tollbridge', True), ('in03:s02', [], 'overworld', True),
                                       ('in03:s03', [], 'sevengates', True), ('ch13:s10', ['ending-named'], 'wickmere', False), ('ch13:s10', ['ending-crowned'], 'wickmere', False),
                                       ('ch13:s10', ['ending-relit'], 'wickmere', True)):
            w = self.at(sid, flags=flags)
            w.scene_start(sid)
            self.assertEqual(w.map_id, where, sid)
            self.assertEqual((w.x, w.y) in w.lit_set(), lit, (sid, flags))
            drawn(view(w))

    def test_the_bell_hung_back(self):
        for flags, said in (([], 'came through the door last night'), (['bell-left'], 'they stopped calling last night')):
            t = ' '.join(self.at('ch07:s12', flags=flags).scene_text())
            self.assertIn(said, t)
            self.assertEqual(t.count('Sister Ebba'), 1)

    def test_over_the_rail_together(self):
        for flags, n in (([], 0), (['patience-ready'], 4)):
            w = self.at('ch06:s07', flags=flags)
            said = w.pick(0)
            if not w.fight:                                        # the oil is asked for first
                said = w.pick(1)
            self.assertTrue(w.fight)
            self.assertEqual(sum(1 for t in said + w.fight.log if 'is ready: d20' in t), n)


if __name__ == '__main__':
    unittest.main()

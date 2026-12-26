"""0.4.5 (Duet), card GEM-562: the story is read from its first new line, the game has a title, a help page and an end card, the words can be
larger, and the window keeps its shape."""
import os, random, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_043_repairs import Case, boot, ev, play_to, same, setUpModule  # noqa: F401
import pygame
import front
import play
import window
from clearance import rules, saves

SPACE, UP, DOWN, ENTER, ESC = pygame.K_SPACE, pygame.K_UP, pygame.K_DOWN, pygame.K_RETURN, pygame.K_ESCAPE


class Ink(object):
    def __init__(self, f, said):
        self.f, self.said = f, said

    def __getattr__(self, k):
        return getattr(self.f, k)

    def render(self, t, *a):
        self.said.append(t)
        return self.f.render(t, *a)


class Base(Case):
    def titled(self, w=None):
        v = self.view(w)
        v.titled = True
        v.open_title()
        v.draw()
        return v

    def watch(self, v):
        """What the story panel draws, row by row."""
        v.told = []
        v.story = [Ink(f, v.told) for f in v.story]
        return v

    def rows(self, v):
        """The story's rows on the screen now (the card's own words use the same letters, so they are taken from the rows themselves)."""
        all_rows, first = v.story_rows(play.LOG_RECT.w - 36)
        return [r[0] for r in all_rows[v.top:v.top + v.fit]], [r[0] for r in all_rows], first

    def random_play(self, v, stop, seed=2, each=None):
        r = random.Random(seed)
        for _ in range(2500):
            if stop(v.w):
                return
            o = [c for c in v.cards() if c['playable'] and c['cmd'] != 'end']
            if v.w.screen == 'name':
                v.typed = 'Hester Pym'
                v.activate_selected()
            else:
                c = next((c for c in o if c['cmd'] == 'next'), None) or r.choice(o)
                v.choose(c['cmd'], c['label'])
                while v.pending:
                    v.sunny_rolls()
            v.draw()
            if each:
                each(v)
        self.fail('never got there')


class Story(Base):
    def test_every_new_word_of_a_campaign_is_seen_from_its_first_line(self):
        for size in (0, 1, 2):
            v = self.view(boot())
            v.size = size
            seen = [0, 0, 0]

            def look(v):
                now, rows, first = self.rows(v)
                if v.w.screen == 'fight' and v.top < first:          # the round so far, above it: only while all of it fits
                    self.assertEqual(v.more, 0)
                    seen[2] += 1
                else:
                    self.assertEqual(v.top, first)
                self.assertTrue(now[0].strip())
                got, n = set(range(v.top, v.top + len(now))), 0
                while v.more:
                    self.key(v, SPACE, ' ')
                    self.assertIn(v.top, got)                    # the last row read stays
                    self.assertGreater(v.top + v.fit - 1, max(got))
                    got |= set(range(v.top, v.top + len(self.rows(v)[0])))
                    n += 1
                    self.assertLess(n, 60)
                self.assertEqual(got, set(range(v.top if not n else min(got), len(rows))))
                self.assertLessEqual(min(got), first)
                seen[0] += 1
                seen[1] += n > 0
            self.random_play(v, lambda w: w.mi == 5 and w.screen == 'debrief', each=look)
            self.assertGreater(seen[0], 60)
            self.assertGreater(seen[1], 3)
            self.assertGreater(seen[2], 3)

    def test_the_players_own_card_or_die_is_the_first_line(self):
        v = self.view(boot())
        c = next(c for c in v.cards() if c['playable'])
        v.choose(c['cmd'], c['label'])
        v.draw()
        self.assertTrue(self.rows(v)[0][0].startswith('>') or self.rows(v)[0][0])
        w = play_to(boot(own=True), lambda w: any(w.wants(c) for _, c in w.options()))
        v = self.view(w)
        v.choose(next(c for _, c in w.options() if w.wants(c)))
        while v.pending:
            v.typed = '12'
            v.roll_pending()
        v.draw()
        self.assertTrue(self.rows(v)[0][0].startswith('>'))
        self.assertTrue(any('d20 12' in x for x in v.said))

    def test_back_and_forth(self):
        v = self.view(boot())
        self.random_play(v, lambda w: w.mi == 1)
        at = v.top
        self.key(v, UP)
        self.assertEqual(v.top, at - 3)
        for _ in range(400):
            v.wheel(1, play.LOG_RECT.center)
        v.draw()
        self.assertEqual(v.top, 0)
        self.key(v, pygame.K_END)
        self.assertEqual((v.top, v.more), (v.lowest, 0))
        self.key(v, DOWN)
        self.assertEqual(v.top, v.lowest)
        self.key(v, pygame.K_HOME)
        self.assertEqual(v.top, 0)
        self.assertTrue(v.more_rect)
        self.click(v, v.more_rect)
        self.assertEqual(v.top, v.fit - 1)

    def test_larger_words_keep_the_place(self):
        v = self.view(boot())
        kept = []
        v.on_size = kept.append
        self.random_play(v, lambda w: w.mi == 1 and w.screen == 'scene')
        self.key(v, UP)
        line = v.at_top
        for ch, size in (('+', 1), ('+', 2), ('+', 2), ('-', 1), ('-', 0), ('-', 0)):
            self.key(v, 0, ch)
            self.assertEqual((v.size, v.at_top), (size, line))
        self.assertEqual(kept, [1, 2, 2, 1, 0, 0])

    def test_a_name_may_hold_a_dash(self):
        v = self.view(boot(upto=3))
        self.assertEqual(v.w.screen, 'name')
        self.key(v, pygame.K_MINUS, '-')
        self.assertEqual((v.typed, v.size), ('-', 0))

    def test_a_kept_game_opens_on_its_last_page(self):
        v = self.view(boot())
        self.random_play(v, lambda w: w.mi == 1)
        v2 = self.view()
        v2.choose(v2.cards()[0]['cmd'])
        v2.draw()
        self.assertEqual(v2.more, 0)
        self.assertGreater(len([x for x in self.rows(v2)[0] if x]), 5)       # with what came before it
        self.assertIn(play.WELCOME_BACK.split(' ')[-1], ' '.join(self.rows(v2)[0]))

    def test_no_word_of_a_card_is_cut_that_was_whole_before(self):
        v = self.view(boot())
        n = [0]

        def look(v):
            for c in v.cards():
                for size in (0, 1, 2):
                    v.size = size
                    for text, fonts, wide, high, most in ((c['detail'], v.xs, 456, 80, 3), (c['body'], v.story, 476, 118, 4), (c['sunny_note'], v.xs_i, 476, 58, 2)):
                        whole = len(v.wrap(text, fonts[0], wide)) <= most
                        f, rows = v.best_fit(text, fonts, wide, high, most)
                        if whole:
                            self.assertEqual(' '.join(rows).split(), text.split())
                        n[0] += 1
            v.size = 0
        self.random_play(v, lambda w: w.mi == 2, each=look)
        self.assertGreater(n[0], 400)


class Pages(Base):
    def test_the_title_and_what_is_on_it(self):
        v = self.titled()
        self.assertEqual([i[0] for i in v.page_items()], ['New game', 'Help', 'Quit'])
        self.key(v, ENTER)
        self.assertEqual((v.page, v.w.screen), ('', 'welcome'))
        self.random_play(v, lambda w: w.mi == 0 and w.screen == 'scene')
        was = same(v.w)
        self.key(v, ESC)
        self.assertEqual([i[0] for i in v.menu_items()][:4], ['Carry on', 'Save here', 'Back to the first screen', 'Help'])
        self.num(v, 3)
        self.assertEqual(v.page, 'title')
        self.assertEqual(v.page_items()[0][0], 'Continue')
        self.key(v, ENTER)
        self.assertEqual((v.page, same(v.w)), ('', was))

    def test_the_credit_is_on_the_title_and_in_a_file(self):
        v = self.titled()
        self.assertLess(v.credit_low, play.H - 6)
        self.assertLess(max(r[0].bottom for r in v.page_rects), play.H - 170)
        with open(os.path.join(play.ROOT, 'CREDITS.txt'), encoding='utf-8') as f:
            whole = ' '.join(f.read().split())
        self.assertIn(front.CREDIT.split(' This game is')[0], whole)

    def test_new_game_shows_no_old_files_and_older_files_shows_them(self):
        for name in ('Ann Ott', 'Ben Hay'):
            w = play.World(5)
            for c in ('ring', 'style thick', 'dice sunny', 'name ' + name, 'class Hygienist'):
                w.act(c)
            saves.Shelf(self.dir).autokeep(w, ['x'])
        v = self.titled()
        self.assertEqual([i[0] for i in v.page_items()], ['Continue', 'New game', 'Open an older file', 'Help', 'Quit'])
        self.num(v, 2)
        self.assertFalse([c for c in v.cards() if c['cmd'].startswith('carry')])
        v.first_screen()
        v.draw()
        self.click(v, v.page_rects[2][0])
        self.assertEqual(len([c for c in v.cards() if c['cmd'].startswith('carry')]), 2)

    def test_quit_is_asked_for(self):
        v = self.titled()
        self.key(v, ESC)
        self.assertEqual((v.running, v.page, v.page_items()[v.page_at][0]), (True, 'title', 'Quit'))
        self.key(v, ENTER)
        self.assertFalse(v.running)

    def test_help_opens_anywhere_and_changes_nothing(self):
        v = self.titled()
        self.key(v, pygame.K_F1)
        self.assertEqual(v.page, 'help')
        self.assertLess(v.help_low, 920)
        self.key(v, ESC)
        self.assertEqual(v.page, 'title')
        self.key(v, ENTER)
        self.random_play(v, lambda w: w.screen == 'fight')
        was, sel = same(v.w), v.sel_idx
        self.key(v, pygame.K_F1)
        for k, ch in ((pygame.K_1, '1'), (pygame.K_F5, ''), (DOWN, '')):
            self.key(v, k, ch)
        self.click(v, v.page_rects[0][0])
        self.assertEqual((v.page, same(v.w), v.sel_idx), ('', was, sel))
        self.key(v, ESC)
        self.num(v, 4)
        self.assertEqual((v.page, v.menu), ('help', False))

    def test_the_menu_makes_the_words_larger(self):
        v = self.titled(boot())
        v.page = ''
        self.key(v, ESC)
        for size in (1, 2, 0):
            self.num(v, 5)
            self.assertEqual((v.size, v.menu), (size, True))
        self.assertEqual(v.menu_items()[-1][:2], ('Leave the game', '6'))

    def test_the_end_card_and_then_the_title(self):
        v = self.titled(boot())
        v.page = ''
        self.random_play(v, lambda w: w.mi == 5 and w.screen == 'debrief' and 'order-said' in w.flags)
        team = v.w.team
        v.choose('end')
        v.draw()
        self.assertEqual((v.page, v.ending['Missions'], v.ending['Gone']), ('after', 6, False))      # 0.4.15: what became of everybody comes first
        while v.page == 'after':
            v.page_items()[0][2]()
        self.assertEqual(v.page, 'end')
        self.assertEqual([(a['name'], a['stars'], a['smiles'], a['frowns'], a['spares']) for a in v.ending['Team']],
                         [(b['name'], b['stars'], b['smiles'], b['frowns'], b['spares']) for b in team])
        self.key(v, ENTER)
        self.assertEqual((v.page, v.page_items()[0][0]), ('title', 'Continue'))

    def test_going_home_early_goes_to_the_title(self):
        v = self.titled(boot())
        v.page = ''
        self.random_play(v, lambda w: w.mi == 0 and w.screen == 'debrief' and 'order-said' in w.flags)
        v.choose('end')
        self.assertEqual(v.page, 'title')
        self.assertIn('same debrief', v.note)

    def test_the_last_of_the_team(self):
        v = self.titled(boot())
        v.page = ''
        w = v.w
        w.screen, w.gone, w.scene, w.fight = 'over', True, None, None
        for x in w.team:
            x['retired'] = True
        v.draw()
        v.choose('end')
        v.draw()
        self.assertEqual((v.page, v.ending['Gone']), ('after', True))
        while v.page == 'after':
            v.page_items()[0][2]()
        self.assertEqual(v.page, 'end')

    def test_a_page_of_the_browser_copy_has_none_of_this(self):
        v = self.view(boot(), shelf=False)
        self.assertEqual((v.page, v.titled), ('', False))
        v.said.append('x')
        v.scroll = 0
        v.draw()
        self.assertEqual(v.more, 0)


class TheWindow(Case):
    def test_it_fits_and_keeps_its_shape(self):
        for desk in ((1280, 720), (1280, 800), (1366, 768), (1920, 1080), (2560, 1440)):
            w, h = window.opening((play.W, play.H), desk)
            self.assertTrue(w <= desk[0] and h <= desk[1] - 80 and abs(w / float(h) - 16 / 9.) < .02, (desk, w, h))
        win = window.Window((play.W, play.H), desktop=(1366, 768))
        v = play.View(win.canvas, boot())
        win.real = pygame.Surface((1000, 900))
        v.win = win
        v.draw()
        k, x, y = window.lay(win.size, (1000, 900))
        r = v.mini_rects[1][0]
        at = win.event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(int(x + r.centerx * k), int(y + r.centery * k)))).pos
        v.click(at)
        self.assertEqual(v.sel_idx, 1)
        pygame.display.set_mode((play.W, play.H))

    def test_the_size_of_the_words_is_kept(self):
        d = tempfile.mkdtemp()
        was, play.SIZE_FILE = play.SIZE_FILE, os.path.join(d, 'saves', 'words.txt')
        try:
            class Win(object):
                real = pygame.Surface((1300, 700))
            self.assertEqual(play.read_size(Win), 1)
            Win.real = pygame.Surface((1900, 1000))
            self.assertEqual(play.read_size(Win), 0)
            play.keep_size(2)
            self.assertEqual(play.read_size(Win), 2)
            self.assertEqual(saves.Shelf(os.path.join(d, 'saves')).campaigns(), [])
            self.assertEqual(saves.Shelf(os.path.join(d, 'saves')).unread, 0)
        finally:
            play.SIZE_FILE = was


if __name__ == '__main__':
    unittest.main()

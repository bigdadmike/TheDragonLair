"""CLEARANCE 0.4.3 repairs: GEM-561 (the card you pick is the card you play), GEM-560 (never lose a campaign), Webz's window patch."""
import copy, json, os, random, re, shutil, sys, tempfile, unittest
os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [ROOT, os.path.join(ROOT, 'view')]
import pygame
import play
from clearance import VERSION, rules, savekit, saves, sheet
from clearance.world import World

OLD = os.path.join(HERE, 'saves_042')
INTAKE = ('ring', 'style thick', 'dice sunny', 'name Dora Quill', 'class Hygienist', 'score auto', 'skill Athletics', 'skill Perception', 'sign', 'envelope', 'begin')


def setUpModule():
    pygame.init()
    pygame.display.set_mode((play.W, play.H))


def boot(seed=11, own=False, upto=len(INTAKE)):
    w = World(seed)
    for c in INTAKE[:upto]:
        w.act('dice own' if own and c == 'dice sunny' else c)
    return w


def play_to(w, stop, seed=1):
    r = random.Random(seed)
    for _ in range(1500):
        if stop(w):
            return w
        o = [c for _, c in w.options() if c != 'end']
        w.act('next' if 'next' in o else r.choice(o))
    raise AssertionError('never got there')


def ev(key, ch=''):
    return pygame.event.Event(pygame.KEYDOWN, key=key, mod=0, unicode=ch, scancode=0)


def same(w):
    return json.dumps(w.to_json(), sort_keys=True)


def text_of(path):
    with open(path, encoding='utf-8') as h:
        return h.read()


class Case(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.now = 10000
        self._ticks, pygame.time.get_ticks = pygame.time.get_ticks, lambda: self.now

    def tearDown(self):
        pygame.time.get_ticks = self._ticks
        shutil.rmtree(self.dir, ignore_errors=True)

    def view(self, w=None, shelf=True):
        v = play.View(pygame.display.get_surface(), w or World(3))
        if shelf:
            v.shelf = saves.Shelf(self.dir)
            v.look_for_saves()
        v.draw()
        return v

    def key(self, v, k, ch=''):
        v.key(ev(k, ch))
        v.draw()

    def num(self, v, n):
        self.key(v, pygame.K_0 + n, str(n))

    def click(self, v, r, wait=1000):
        self.now += wait
        v.click(r.center if hasattr(r, 'center') else r)
        v.draw()

    def files(self):
        return sorted(f for f in os.listdir(self.dir) if f.endswith('.json'))


class Pick(Case):
    """GEM-561"""

    def line(self, a, b, n):
        return [(a[0] + (b[0] - a[0]) * i // n, a[1] + (b[1] - a[1]) * i // n) for i in range(n + 1)]

    def test_a_straight_line_from_any_card_plays_that_card(self):
        tried = set()
        w = play_to(boot(), lambda w: w.screen == 'fight' and len(w.card_options()) >= 5)
        for make in (lambda: copy.deepcopy(w), lambda: boot(upto=4)):
            for slot in range(5):
                for steps in (6, 40, 200):
                    v = self.view(make(), shelf=False)
                    got = []
                    v.choose = lambda cmd, label='': got.append(cmd)
                    r, idx = v.mini_rects[slot]
                    card = v.cards()[idx]
                    self.click(v, r)
                    for i, p in enumerate(self.line(r.center, v.play_btn_rect.center, steps)):
                        v.motion(p)
                        if i % 20 == 3:
                            v.draw()
                    self.click(v, v.play_btn_rect)
                    self.assertEqual(got, [card['cmd']] if card['playable'] else [])
                    tried.add(slot)
        self.assertEqual(tried, {0, 1, 2, 3, 4})

    def test_hover_lights_and_never_chooses(self):
        v = self.view(boot())
        v.motion(v.mini_rects[2][0].center)
        v.draw()
        self.assertEqual((v.hover, v.sel_idx), (2, 0))
        v.motion((5, 5))
        self.assertIsNone(v.hover)

    def test_the_wheel_turns_the_page_and_chooses_nothing(self):
        v = self.view(boot(upto=4))
        self.click(v, v.mini_rects[1][0])
        v.wheel(-1, play.TRAY_RECT.center)
        v.draw()
        self.assertEqual((v.tray_page, v.sel_idx), (1, 1))

    def test_a_double_click_plays_one_card(self):
        v = self.view(World(3))
        self.click(v, v.play_btn_rect)
        self.assertEqual(v.w.screen, 'style')
        self.click(v, v.play_btn_rect, wait=332)
        self.assertEqual(v.w.screen, 'style')
        self.click(v, v.play_btn_rect, wait=2)
        self.assertEqual(v.w.screen, 'dice')

    def test_a_card_chosen_on_purpose_can_be_played_at_once(self):
        v = self.view(World(3))
        self.click(v, v.play_btn_rect)
        self.click(v, v.mini_rects[2][0], wait=100)
        self.click(v, v.play_btn_rect, wait=100)
        self.assertEqual((v.w.screen, v.w.style), ('dice', 'master'))

    def test_every_number_key_shows_first_and_plays_second(self):
        w = play_to(boot(), lambda w: w.screen == 'fight')
        for n in range(1, 6):
            v = self.view(copy.deepcopy(w))
            did = []
            v.do = did.append
            card = v.cards()[n - 1]
            self.num(v, n)
            self.assertEqual((v.sel_idx, did), (n - 1, []))
            self.num(v, n)
            self.assertEqual(did, [card['cmd']] if card['playable'] else [])

    def test_the_second_press_does_not_run_on_into_the_next_card(self):
        w = play_to(boot(), lambda w: w.screen == 'fight' and not any(f['down'] for f in w.fight['foes']))
        v = self.view(w)
        self.num(v, 1), self.num(v, 1)
        n = len(v.w.dice.log)
        self.num(v, 1)
        self.assertEqual(len(v.w.dice.log), n)

    def test_clicking_a_card_then_its_number_only_shows_it(self):
        v = self.view(boot())
        self.click(v, v.mini_rects[1][0])
        done = set(v.w.done)
        self.num(v, 2)
        self.assertEqual(v.w.done, done)

    def test_a_whole_game_with_the_mouse_only(self):
        for own in (False, True):
            v, r = self.view(World(9)), random.Random(4)
            for n in range(1200):
                if v.home:
                    break
                cards = v.cards()
                if v.w.screen == 'name' and not v.typed:
                    self.click(v, v.name_btn_rect)
                elif v.pending:
                    self.click(v, r.choice(v.die_rects)[0])
                else:
                    ok = [i for i, c in enumerate(cards) if c['playable'] and (c['cmd'] != 'end' or v.w.mi == 5)]
                    if v.w.screen == 'dice':
                        ok = [0 if own else 1]
                    nxt = [i for i in ok if cards[i]['cmd'] == 'next']
                    want = nxt[0] if nxt else r.choice(ok)
                    while want // play.TRAY_PAGE_SIZE > v.tray_page:
                        self.click(v, v.page_next_rect)
                    while want // play.TRAY_PAGE_SIZE < v.tray_page:
                        self.click(v, v.page_prev_rect)
                    self.click(v, next(q for q, i in v.mini_rects if i == want))
                self.click(v, v.play_btn_rect)
            self.assertEqual(v.home, 'Cheerwell campaign complete', n)

    def test_a_suggested_name_is_nobody_on_the_team(self):
        from clearance.world import team_words
        self.assertFalse(set(play.NAMES) & {t['Name'] for t in team_words()['Teammates']})
        self.assertTrue(all(len(n) <= 24 for n in play.NAMES))

    def test_the_die_can_be_clicked_and_put_back(self):
        v = self.view(boot(own=True))
        for x in v.w.team:
            x['quirk'] = 'Echo'                                    # 0.4.12: whoever has Paper Sight reads the envelope without a roll
        self.click(v, v.play_btn_rect)
        self.assertTrue(v.pending)
        self.click(v, v.die_back_rect)
        self.assertIsNone(v.pending)
        self.click(v, v.play_btn_rect)
        self.click(v, v.die_rects[16][0])
        self.click(v, v.play_btn_rect)
        self.assertTrue(any('d20 17 ' in x for x in v.said))


class Read(Case):
    """GEM-561 #4 and Webz's patch"""

    @staticmethod
    def contrast(a, b):
        def lum(c):
            f = [x / 255 / 12.92 if x / 255 <= .03928 else ((x / 255 + .055) / 1.055) ** 2.4 for x in c[:3]]
            return .2126 * f[0] + .7152 * f[1] + .0722 * f[2]
        hi, lo = sorted((lum(a), lum(b)), reverse=True)
        return (hi + .05) / (lo + .05)

    def test_health_numbers_reach_4_5_on_every_bar(self):
        for bar in (play.WELL, play.SUN, play.FROWN, play.SHIELD_COL, play.FOE_BAR):
            self.assertGreaterEqual(self.contrast(play.METER_INK, bar), 4.5)
        self.assertGreaterEqual(self.contrast(play.INK, (18, 21, 28)), 4.5)

    def test_no_pale_letter_is_left_on_a_bar(self):
        font = pygame.font.SysFont('dejavusans', 18, bold=True)
        for cur, col in ((20, play.WELL), (9, play.SUN), (3, play.FROWN), (5, play.FOE_BAR)):
            s = pygame.Surface((330, 30))
            r = pygame.Rect(4, 3, 320, 24)
            play.draw_meter(s, r, cur, 20, col, 'HP %d/20 +4' % cur, font, temp_val=4)
            fw = int((r.w - 4) * cur / 20)
            for x in range(r.x + 4, r.x + 2 + fw - 2):
                for y in range(r.y + 4, r.bottom - 4):
                    c = s.get_at((x, y))[:3]
                    self.assertLessEqual(sum(c), max(sum(col), sum(play.SHIELD_COL)) + 6, (cur, x, y, c))

    def test_the_name_button_is_dark_on_green(self):
        src = text_of(os.path.join(ROOT, 'view', 'play.py'))
        self.assertIn("(16, 22, 20) if ok_nm else DIM", src)

    def test_home_for_today_is_not_the_end_of_the_campaign(self):
        w = play_to(boot(), lambda w: w.screen == 'debrief' and 'order-said' in w.flags)
        w.act('end')
        self.assertEqual(self.view(w, shelf=False).title(), 'Home for today')
        w.mi = 5
        self.assertEqual(self.view(w, shelf=False).title(), 'Cheerwell campaign complete')


class Keep(Case):
    """GEM-560"""

    def start(self, v):
        for c in INTAKE:
            v.do(c)
        v.draw()
        return v

    def test_it_saves_after_every_card(self):
        v, r = self.view(World(21)), random.Random(3)
        for c in INTAKE:
            v.do(c)
        for _ in range(160):
            o = [c for _, c in v.w.options() if c != 'end']
            if not o:
                break
            v.do('next' if 'next' in o else r.choice(o))
            w, said, _ = saves.Shelf(self.dir).carry_on(v.w.campaign)
            self.assertEqual(same(w), same(v.w))
            self.assertEqual(said, v.said[-saves.SAID:])

    def test_continue_opens_the_newest(self):
        self.start(self.view())
        v = self.view()
        self.assertTrue(v.cards()[0]['title'].startswith('Continue: Dora Quill'))
        self.key(v, pygame.K_RETURN)
        self.assertEqual((v.w.screen, v.w.scene), ('scene', 's1'))
        self.assertIn('THE BRIEFING (THE DAMP, LEVEL 38)', v.said)

    def test_go_home_keeps_the_same_debrief(self):
        v = self.view()
        self.start(v)
        play_to(v.w, lambda w: w.screen == 'debrief' and 'order-said' in w.flags and 'next' in [c for _, c in w.options()])
        was = same(v.w)
        v.choose('end')
        v.draw()
        self.assertTrue(v.running)
        self.assertEqual((v.w.screen, v.title()), ('welcome', 'Home for today'))
        self.key(v, pygame.K_RETURN)
        self.assertEqual(v.w.screen, 'debrief')
        self.assertEqual(same(v.w), was)
        self.assertIn('next', [c['cmd'] for c in v.cards()])

    def test_the_end_of_the_campaign_goes_to_the_first_screen_too(self):
        v = self.view()
        self.start(v)
        play_to(v.w, lambda w: w.mi == 5 and w.screen == 'debrief' and 'order-said' in w.flags)
        v.choose('end')
        self.assertEqual((v.running, v.title()), (True, 'Cheerwell campaign complete'))
        self.assertTrue(v.kept)

    def test_nobody_is_sent_home_when_the_save_fails(self):
        v = self.view()
        self.start(v)
        play_to(v.w, lambda w: w.screen == 'debrief' and 'order-said' in w.flags)
        v.shelf.autokeep = lambda *a: (_ for _ in ()).throw(saves.SaveRefused('The disk is full.'))
        v.choose('end')
        self.assertEqual((v.w.screen, v.note), ('debrief', 'The disk is full.'))

    def test_esc_opens_a_menu(self):
        v = self.start(self.view())
        self.key(v, pygame.K_ESCAPE)
        self.assertTrue(v.menu and v.running)
        self.assertEqual(len(v.menu_rects), 4)
        self.key(v, pygame.K_ESCAPE)
        self.assertFalse(v.menu)
        self.key(v, pygame.K_ESCAPE)
        self.click(v, v.menu_rects[2][0])
        self.assertEqual((v.w.screen, v.menu, len(v.kept)), ('welcome', False, 1))
        self.key(v, pygame.K_ESCAPE)
        self.assertEqual([i[0] for i in v.menu_items()], ['Carry on', 'Leave the game'])
        self.num(v, 2)
        self.assertFalse(v.running)

    def test_esc_puts_a_waiting_die_back_first(self):
        v = self.view(boot(own=True))
        for x in v.w.team:
            x['quirk'] = 'Echo'
        self.key(v, pygame.K_RETURN)
        self.key(v, pygame.K_ESCAPE)
        self.assertEqual((v.pending, v.menu), (None, False))

    def test_the_windows_x_asks_once(self):
        v = self.start(self.view())
        v.ask_to_leave()
        self.assertTrue(v.menu and v.running)
        v.ask_to_leave()
        self.assertFalse(v.running)

    def test_nothing_plays_behind_the_menu(self):
        v = self.start(self.view())
        was = same(v.w)
        self.key(v, pygame.K_ESCAPE)
        self.click(v, play.READER_RECT.topleft), v.click((60, 900)), v.wheel(1, (60, 900))
        self.assertEqual(same(v.w), was)

    def test_f5_f9_go_back_and_the_autosave_leaves_f5_alone(self):
        v = self.view()
        self.start(v)
        self.key(v, pygame.K_F5)
        was = same(v.w)
        self.num(v, 1), self.num(v, 1), self.num(v, 2), self.num(v, 2)
        self.assertNotEqual(same(v.w), was)
        self.key(v, pygame.K_F9)
        self.assertEqual(same(v.w), was)
        self.assertEqual(len(self.files()), 2)
        n = self.view()                                          # closed right after F9: Continue opens what was on the table
        self.key(n, pygame.K_RETURN)
        self.assertEqual(same(n.w), was)

    def test_f9_with_nothing_kept_says_so(self):
        v = self.start(self.view())
        self.key(v, pygame.K_F9)
        self.assertIn('F5 makes one', v.note)

    def test_loading_while_a_die_waits(self):
        v = self.view(boot(own=True))
        self.key(v, pygame.K_F5)
        self.key(v, pygame.K_RETURN)
        self.key(v, pygame.K_1, '1')
        self.key(v, pygame.K_F9)
        self.assertEqual((v.pending, v.typed), (None, ''))
        self.key(v, pygame.K_RETURN), self.key(v, pygame.K_RETURN)

    def test_a_new_volunteer_never_writes_over_an_old_one(self):
        a = self.start(self.view())
        b = self.start(self.view(World(77)))
        self.assertNotEqual(a.w.campaign, b.w.campaign)
        self.assertEqual(len(self.view().kept), 2)

    def test_bad_files_are_refused_and_the_last_good_one_is_opened(self):
        v = self.view()
        self.start(v)
        self.num(v, 1), self.num(v, 1)
        path = v.shelf.kit.path(v.shelf.kit.auto_slot(v.w.campaign))
        good = text_of(path)
        env = json.loads(good)
        gone = copy.deepcopy(env['state'])
        gone['world']['scene'] = 's99'
        kit = v.shelf.kit

        def wrap(state):
            text = json.dumps(state, sort_keys=True, ensure_ascii=False)
            return json.dumps(dict(env, state=state, check=savekit._digest(text)))
        bad = ['', good[:len(good) // 2], '[]', '{}', wrap({}), wrap({'world': {}}), wrap(gone), good.replace(VERSION, '9.9.9'), '\x00\x01']
        for text in bad:
            with open(path, 'w', encoding='utf-8') as f:
                f.write(text)
            n = self.view()
            self.assertEqual(len(n.kept), 1, text[:40])
            self.key(n, pygame.K_RETURN)                         # the one before it
            self.assertEqual(n.w.screen, 'scene', text[:40])
            self.assertIn('the one before it', n.note)
        os.remove(path + '.bak')
        for text in bad:
            with open(path, 'w', encoding='utf-8') as f:
                f.write(text)
            n = self.view()
            if n.kept:
                self.key(n, pygame.K_RETURN)
                self.assertTrue(re.match(r'That (save|file) .*\.$', n.note), n.note)
            else:
                self.assertTrue(any('could not be read' in x for x in n.said))
            self.assertEqual(n.w.screen, 'welcome')
            self.assertTrue(os.path.exists(path))                # nothing is deleted

    def test_a_save_that_cannot_be_drawn_changes_nothing(self):
        v = self.start(self.view())
        self.key(v, pygame.K_F5)
        w, draw = v.w, v._draw_sidebar
        v._draw_sidebar = lambda: 1 / 0
        v.key(ev(pygame.K_F9))
        v._draw_sidebar = draw
        self.assertIs(v.w, w)
        self.assertIn('could not be read', v.note)

    def test_a_folder_that_cannot_be_written(self):
        f = os.path.join(self.dir, 'saves')
        open(f, 'w').close()                                     # a file where the folder should be
        v = self.view()
        v.shelf = saves.Shelf(f)
        self.start(v)
        self.assertIn('could not be saved', v.note)
        self.key(v, pygame.K_F5)
        self.assertIn('could not be saved', v.note)


class Old(Case):
    """Real 0.4.2 saves, written by 0.4.2"""

    def test_each_opens_at_the_same_place_with_the_same_team_and_a_story(self):
        for f in sorted(os.listdir(OLD)):
            with open(os.path.join(OLD, f), encoding='utf-8') as h:
                j = json.load(h)
            w, said = saves.world_from(j)
            got = json.loads(same(w))
            for x, new in [(v, ('deal',)) for v in got['team']] + [(got['fight'] or {}, ('hands', 'played', 'guard'))]:      # 0.4.20: a hand is dealt
                for y in new:
                    x.pop(y, None)
            for k in j:
                self.assertEqual(sorted(map(str, got[k])) if k == 'done' else [x for x in got[k] if not x.startswith('been-')] if k == 'flags' else got[k], sorted(map(str, j[k])) if k == 'done' else [sheet.in_hand(v) for v in j[k]] if k == 'team' else j[k], (f, k))      # 0.4.14: each class has something of its own in its hand
            self.assertTrue(said and all(isinstance(x, str) for x in said), f)

    def test_the_two_files_become_one_campaign(self):
        shutil.copy(os.path.join(OLD, 'fight.json'), os.path.join(self.dir, 'clearance.json'))
        shutil.copy(os.path.join(OLD, 'debrief.json'), os.path.join(self.dir, 'clearance_autosave.json'))
        os.utime(os.path.join(self.dir, 'clearance.json'), (1000, 1000))
        v = self.view()
        self.assertEqual(len(v.kept), 1)
        self.key(v, pygame.K_RETURN)
        self.assertEqual(v.w.screen, 'debrief')
        self.assertIn('THE DEBRIEF (level 38)', v.said)
        self.key(v, pygame.K_F9)
        self.assertEqual(v.w.screen, 'fight')
        self.assertTrue(any(x.startswith('A FIGHT, round') for x in v.said))
        self.assertTrue(os.path.exists(os.path.join(self.dir, 'clearance.json.pre-savekit')))
        self.key(v, pygame.K_RETURN)
        self.assertEqual(v.w.screen in ('fight', 'scene', 'debrief'), True)

    def test_a_broken_old_file_is_left_alone(self):
        p = os.path.join(self.dir, 'clearance.json')
        with open(p, 'w') as h:
            h.write('{"seed": 1')
        v = self.view()
        self.assertEqual((v.kept, os.path.exists(p)), ([], True))
        self.assertTrue(any('could not be read' in x for x in v.said))


class Page(Case):
    """The browser copy (web/main.py): View without a shelf, World.to_json and from_json, play.SAVE, play.AUTO, play.SAVE_PILL"""

    def test_a_page_has_no_menu_and_writes_no_files(self):
        v = self.view(boot(), shelf=False)
        self.key(v, pygame.K_ESCAPE)
        self.assertEqual((v.menu, v.running), (False, True))
        play_to(v.w, lambda w: w.screen == 'debrief' and 'order-said' in w.flags)
        v.do('end')
        self.assertEqual((v.w.screen, v.title()), ('over', 'Home for today'))
        self.assertEqual(self.files(), [])
        self.assertTrue(play.SAVE_PILL and play.AUTO and play.SAVE)

    def test_the_browsers_save_shape_opens(self):
        w = boot()
        got, said = saves.world_from(json.loads(json.dumps({'world': w.to_json(), 'said': ['one', 'two']})))
        self.assertEqual((got.scene, said), ('s1', ['one', 'two']))

    def test_a_plain_save_cut_short_does_not_cost_the_old_one(self):
        p = os.path.join(self.dir, 'x', 'a.json')
        w = boot()
        w.save(p)
        good = text_of(p)
        w.to_json = lambda: {'a': object()}
        self.assertRaises(TypeError, w.save, p)
        self.assertEqual(text_of(p), good)
        self.assertEqual(World.load(p).log[-1:], boot().log[-1:])


if __name__ == '__main__':
    unittest.main()

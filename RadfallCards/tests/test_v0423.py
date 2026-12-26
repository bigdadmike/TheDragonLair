"""0.4.23: the story (seven Chiefs on one road), the page between two players, and a limit on the pictures held."""
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "view"))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
if "--shots" not in sys.argv:
    sys.argv += ["--shots", "-"]
import pygame
import play as V
import pictures as P
from radfall import bots as B, cards as C, engine as E, saves as S, story as T

CARDS = C.load_cards()
FAC = C.derive_factions(CARDS)
DECKS = C.load_decks(CARDS, FAC)
KEYS = sorted(k for k in DECKS if not k.startswith("my-"))


class PassTheScreen(unittest.TestCase):
    def test_it_shows_the_chief_whose_turn_it_is_and_no_other_card(self):
        app = V.App()
        app.hot = True
        app.g = E.Game(app.decks["road"], app.decks["choir"], names=("Raiders", "The Choir"), humans=(True, True), seed=3, cards=app.cards, factions=app.fac)
        app.stage = "table"
        for seat, who in ((0, "Garrick Salt, Old Drover"), (1, "Cantor Nell of the Relay")):
            app.curtain = seat
            shown, cut = [], V.App.picture
            app.picture = lambda c, r, *a: (shown.append(c["name"]), cut(app, c, r, *a))[1]
            app.draw()
            self.assertEqual(shown, [who])
            self.assertEqual([a[0] for r, a in app.zones], ["uncurtain"])


def tale(key="road", dice="game", seed=7, diff="thick"):
    return T.Story(CARDS, FAC, DECKS).begin(key, diff, dice, seed)


def signed(st):
    """Past the first page and the form (0.4.31), to the first chapter."""
    for _ in range(9):
        if st.s["page"] == "scene":
            return st
        st.choose(0)
    raise AssertionError("the form never ends")


def walk(st, pick, win=lambda st: True, stop=lambda st: False):
    """Turns pages with pick(story, page, open options); a game is won or lost by win(story), not played. Yields nothing: returns the pages seen."""
    seen = []
    for _ in range(400):
        if stop(st):
            return seen
        p = st.page()
        seen.append((st.s["page"], p))
        ok = [i for i, o in enumerate(p["opts"]) if not o.get("off")]
        what = st.choose(pick(st, p, ok))
        if what == "deal":
            st.finished(win(st), 8)
        elif what == "home":
            return seen
    raise AssertionError("the story never ends")


class TheStory(unittest.TestCase):
    def test_every_citadel_meets_the_other_seven_once_each_and_the_tale_ends(self):
        for k in KEYS:
            st = tale(k)
            self.assertEqual(len(st.s["order"]), 7)
            self.assertNotIn(st.group(DECKS[k]["faction"]), st.s["order"])
            seen = walk(st, lambda st, p, ok: ok[0])
            self.assertEqual([n for n, _ in seen].count("scene"), 7)
            self.assertEqual(seen[-1][0], "after")
            self.assertEqual(len(seen[-1][1]["rows"]), 7)
            self.assertEqual(len(st.friends()), 7)
            self.assertFalse(st.s["late"])                   # no detours, no losses: there in time

    def test_random_readers_reach_an_end_with_a_legal_deck_whatever_happens(self):
        for n in range(60):
            r = random.Random(n)
            st = tale(KEYS[n % 8], dice=r.choice(["own", "game"]), seed=n)

            def check(st, p, ok):
                self.assertEqual(C.check_deck(st.s["deck"], CARDS), [])
                self.assertTrue(p["title"] and p["opts"])
                self.assertEqual(json.loads(json.dumps(st.record())), st.record())         # what is kept comes back the same
                return r.choice(ok)
            seen = walk(st, check, win=lambda st: r.random() < 0.55 or st.s["days"] < -30)
            self.assertEqual(seen[-1][0], "after")

    def test_no_page_has_a_hole_or_a_code_word_in_it(self):
        for n in range(24):
            r = random.Random(n)
            st = tale(KEYS[n % 8], seed=n)
            for name, p in walk(st, lambda st, p, ok: r.choice(ok), win=lambda st: r.random() < 0.6 or st.s["days"] < -9):
                for w in [p["title"], p["kicker"], p.get("more", "")] + p["paras"] + [x for o in p["opts"] for x in (o["label"], o["sub"])] + [w for _, w in p.get("rows", [])]:
                    self.assertNotRegex(w, r"%[sd]|None|\{|rf_|\bspells?\b|  ", (name, w))
                    self.assertNotRegex(w, r"\b0 (more|less|fewer)|\b1 (more|fewer) (Keys|Rads)\b|\b[2-9] (more|fewer) (Key|Rad)\b")

    def test_a_loss_costs_a_day_and_the_long_way_round_two_and_nobody_is_ever_stuck(self):
        st = tale()
        walk(st, lambda st, p, ok: 0, stop=lambda st: st.s["page"] == "ready")
        st.finished(False, 5)
        d = st.s["days"]
        st.choose(0)
        self.assertEqual((st.s["page"], st.s["at"], st.s["days"]), ("scene", 0, d - 1))
        a = st.s["tries"]
        st.choose(0)
        first = st.deal()["seed"]
        st.finished(False, 5)
        self.assertEqual(st.s["tries"], a + 1)
        self.assertNotEqual(st.deal()["seed"] if st.s["way"] is not None else None, first)       # new cards, not the same loss again
        st.choose(1)
        self.assertEqual((st.s["at"], st.s["days"], st.friends()), (1, d - 3, []))
        seen = walk(st, lambda st, p, ok: ok[-1] if st.s["page"] == "lost" else 0, win=lambda st: False)
        self.assertEqual(seen[-1][0], "after")
        self.assertTrue(st.s["late"])

    def test_a_rough_way_in_costs_a_day_to_mend_and_friends_count_in_the_last_game(self):
        st = tale()
        walk(st, lambda st, p, ok: 0, stop=lambda st: st.s["page"] == "scene")
        hard = next(i for i, w in enumerate(st.chapter["ways"]) if w.get("hard"))
        st.choose(hard)
        st.finished(True, 8)
        d = st.s["days"]
        st.choose(0)
        self.assertEqual(st.s["days"], d - 1)
        self.assertIn(st.book["chapters"][st.s["order"][0]]["sorry"], st.page()["paras"])
        walk(st, lambda st, p, ok: 0, stop=lambda st: st.last and st.s["page"] == "ready")
        you, rival = st.terms()
        way = st.chapter["ways"][st.s["way"]]
        self.assertEqual(you["life"], way.get("you", {}).get("life", 0) + 6 * st.n["friend_life"] + st.learned("give").get("life", 0))
        self.assertEqual(rival["life"], way.get("rival", {}).get("life", 0) + st.n["last_life"])

    def test_the_first_act_goes_easy_and_master_never_does(self):
        for diff, first in (("thick", "story"), ("master", None)):
            st = tale(diff=diff)
            brains = []
            walk(st, lambda st, p, ok: (brains.append(st.terms()[1].get("brain")) if st.s["page"] == "ready" else None) or 0)
            self.assertEqual(brains, [first] * 2 + [None] * 5)
        g = E.Game(DECKS["road"], DECKS["choir"], humans=(True, False), seed=5, cards=CARDS, factions=FAC, terms=[{}, {"brain": "story"}])
        self.assertEqual((B.brain_of(g, 0), B.brain_of(g, 1)), ("thick", "story"))
        self.assertEqual(S.rebuild(S.record(g), CARDS, FAC)[0].brains, g.brains)

    def test_the_gate_of_many_hands_needs_three_who_came(self):
        for lose, off in ((True, True), (False, False)):
            st = tale()
            walk(st, lambda st, p, ok: (1 if lose else 0) if st.s["page"] == "won" else 0, stop=lambda st: st.s["page"] == "last")
            self.assertEqual(bool(st.page()["opts"][1].get("off")), off)
            if off:
                self.assertIsNone(st.choose(1))
                self.assertEqual(st.s["page"], "last")

    def test_your_own_die_is_the_one_that_counts(self):
        for off, good in ((-1, False), (0, True), (None, True), (1 - 99, False)):
            st = tale(dice="own")
            walk(st, lambda st, p, ok: len(p["opts"]) - 1 if st.s["page"] == "card" else 0, stop=lambda st: st.s["page"] == "road")
            st.choose(1)
            st.choose(next(i for i, o in enumerate(st.errand()["do"]) if o.get("roll")))
            self.assertEqual(len(st.page()["opts"]), 20)
            o = st.errand()["do"][st.s["doing"]]
            shows = 20 if off is None else max(1, st.need + off)
            st.choose(shows - 1)
            self.assertEqual(st.page()["paras"], ["You rolled %d." % shows, o["win"] if good else o["lose"]])

    def test_a_won_card_is_one_the_deck_may_hold_and_never_a_stockpile_card_or_a_site(self):
        st = tale("glass")
        for _ in range(200):
            st.s["at"] = _ % 7
            st.draw_offer()
            self.assertEqual(len(set(st.s["offer"])), 3)
            for i in st.s["offer"]:
                c = CARDS[i]
                self.assertEqual(c["factions"], ["The Lens"])
                self.assertFalse(c["vault"] or c["kind"] in ("Site", "Icon"))

    def test_a_deck_with_a_card_that_is_gone_is_mended_and_a_torn_file_falls_back(self):
        d = tempfile.mkdtemp()
        was = os.environ.get("RADFALL_SAVES")
        os.environ["RADFALL_SAVES"] = d
        try:
            st = signed(tale("rust"))
            st.save()
            st.s["deck"]["main"][0] = "rf_gone_999"
            st.save()
            back = T.Story.kept(CARDS, FAC, DECKS)
            self.assertEqual(back.s["page"], "scene")
            self.assertTrue(all(i in CARDS for i in back.s["deck"]["main"]))
            with open(os.path.join(d, "story.json"), "w") as f:
                f.write('{"format": 1, "deck"')
            self.assertEqual(T.Story.kept(CARDS, FAC, DECKS).s["page"], "scene")             # the one before it
            with open(os.path.join(d, "story.bak.json"), "w") as f:
                f.write("[]")
            self.assertIsNone(T.Story.kept(CARDS, FAC, DECKS))
        finally:
            os.environ.pop("RADFALL_SAVES") if was is None else os.environ.update(RADFALL_SAVES=was)
            shutil.rmtree(d)


class Terms(unittest.TestCase):
    def deal(self, terms, **k):
        return E.Game(DECKS["road"], DECKS["choir"], names=("A", "B"), humans=(True, False), seed=5, cards=CARDS, factions=FAC, terms=terms, **k)

    def test_life_keys_and_rads_start_where_the_story_says(self):
        a, b = self.deal(None), self.deal([{"life": 4, "keys": -1}, {"life": -40, "rads": 2}])
        self.assertEqual((b.p[0].life, b.p[1].life, b.p[1].rads), (a.p[0].life + 4, 1, 2))
        self.assertEqual(b.p[0].keys, a.p[0].keys - 1)
        self.assertEqual(a.p[0].hand, b.p[0].hand)

    def test_a_kept_chapter_comes_back_with_its_terms_and_so_does_a_step_back(self):
        g = self.deal([{"life": 4, "keys": 2}, {"life": -3, "rads": 1}])
        for _ in range(120):
            if g.over:
                break
            g.answer(B.choose(g))
        back, why = S.rebuild(json.loads(json.dumps(S.record(g))), CARDS, FAC)
        self.assertEqual(why, "")
        self.assertEqual(S.where_it_stands(back), S.where_it_stands(g))
        self.assertEqual(S.where_it_stands(S.back_to(g, len(g.answers), CARDS, FAC)), S.where_it_stands(g))

    def test_a_plain_game_is_kept_just_as_before(self):
        self.assertNotIn("terms", S.record(self.deal(None)))


class StoryWindow(unittest.TestCase):
    """The pages in the window: each is drawn, pressed where its buttons are, and kept."""

    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.was = os.environ.get("RADFALL_SAVES")
        os.environ["RADFALL_SAVES"] = self.d
        self.shots, V.SHOTS = V.SHOTS, None
        self.app = V.App()
        self.app.quick, self.app.PAGE_GUARD_MS, self.app.ASK_GUARD_MS, self.app.END_GUARD_MS = True, -1, 0, 0

    def tearDown(self):
        V.SHOTS = self.shots
        os.environ.pop("RADFALL_SAVES") if self.was is None else os.environ.update(RADFALL_SAVES=self.was)
        shutil.rmtree(self.d)

    def press(self, *action):
        self.app.draw()
        r = next(r for r, a in self.app.zones if tuple(a) == action)
        self.app.press(r.center)
        self.app.draw()

    def begin(self):
        for a in (("pick", "diff", "thick"), ("pick", "dice", "game"), ("what", "story"), ("pick", "you", "glass"), ("start",)):
            self.press(*a)

    def play_out(self):
        app = self.app
        while app.g.pending is not None:
            app.g.answer(B.choose(app.g))
        app.bots_done()

    def test_from_the_welcome_to_the_end_page_by_its_buttons(self):
        self.begin()
        app, r = self.app, random.Random(3)
        self.assertEqual((app.stage, app.story.s["page"]), ("story", "intro"))
        for _ in range(300):
            app.draw()
            if app.stage == "table":
                self.play_out()
                self.press("story_on")
            elif app.stage == "welcome":
                break
            else:
                n = len(app.story.page()["opts"])
                turns = [a[1] for q, a in app.zones if a[0] == "turn"]
                self.assertTrue(set(turns) <= set(range(n)) and turns, app.story.s["page"])
                for q, a in app.zones:
                    if a[0] == "turn":
                        self.assertTrue(q.right <= V.W and q.bottom <= V.H - 44, (app.story.s["page"], a, q))
                self.press("turn", 1 if app.story.s["page"] == "lost" else r.choice(turns))
        self.assertEqual((app.stage, app.told.s["page"]), ("welcome", "after"))

    def test_words_and_buttons_never_run_into_each_other_on_any_page(self):
        app = self.app
        for n in range(16):
            r = random.Random(n)
            app.story = tale(KEYS[n % 8], dice=("own", "game")[n % 2], seed=n)
            app.stage = "story"

            def look(st, p, ok):
                texts, cut = [], V.App.text
                app.text = lambda s, pos, font="s", col=V.INK, maxw=None: (texts.append((s, pos, font, maxw)), cut(app, s, pos, font, col, maxw))[1]
                app.draw()
                del app.text
                turns = [q for q, a in app.zones if a[0] == "turn"]
                top = min(q.top for q in turns)
                words = [(s, pos, f) for s, pos, f, w in texts if w is None and pos[0] == 70 and pos[1] < 660 and not any(q.collidepoint(pos) for q in turns)]
                self.assertLessEqual(max(q.bottom for q in turns), V.H - 44, st.s["page"])
                for s, pos, f in words:
                    if not p["cards"]:
                        self.assertLessEqual(pos[1] + app.f[f].size(s)[1], top + 4, (st.s["page"], s))
                    if p.get("pic"):
                        self.assertLessEqual(pos[0] + app.f[f].size(s)[0], 800 if pos[1] > 104 else 1240, (st.s["page"], s))
                for s, pos, f, w in texts:                   # no line of a button is cut short
                    if w and s and any(q.collidepoint(pos) for q in turns):
                        self.assertLessEqual(app.f[f].size(s)[0], w, (st.s["page"], s))
                return r.choice(ok)
            walk(app.story, look, win=lambda st: r.random() < 0.6 or st.s["days"] < -9)

    def test_leaving_a_chapter_and_coming_back_is_the_same_table_and_a_game_of_its_own_is_kept_beside_it(self):
        self.begin()
        app = self.app
        while app.stage == "story":
            self.press("turn", 0)
        n = 0
        while n < 40 or app.g.pending["pid"] != 0:           # leave on a question of yours: on the rival's, the rival would play on as soon as you are back
            app.g.answer(B.choose(app.g))
            n += 1
        app.keep()
        was = S.where_it_stands(app.g)
        app.click(("leave",))
        self.press("quit_yes")
        self.assertIsNone(app.waiting)
        app = self.app = V.App()
        app.quick, app.PAGE_GUARD_MS, app.ASK_GUARD_MS = True, -1, 0
        for a in (("pick", "diff", "thick"), ("pick", "dice", "game"), ("what", "one"), ("pick", "you", "road"), ("pick", "rival", "choir"), ("start",)):
            self.press(*a)
        self.assertFalse(app.in_story)
        app.click(("leave",))
        self.press("quit_yes")
        self.assertIsNotNone(app.waiting)
        self.press("story_go")
        self.assertTrue(app.in_story)
        self.assertEqual(S.where_it_stands(app.g), was)
        self.assertIsNotNone(S.peek())                       # the other game still waits

    def test_leaving_at_the_end_page_of_a_chapter_keeps_the_result(self):
        self.begin()
        app = self.app
        while app.stage == "story":
            self.press("turn", 0)
        self.play_out()
        won = app.g.over["winner"] == 0
        app.click(("leave",))
        self.assertEqual(app.stage, "welcome")
        app = self.app = V.App()
        app.PAGE_GUARD_MS = -1
        self.press("story_go")
        self.assertIsNotNone(app.g.over)
        self.press("story_on")
        self.assertEqual(app.story.s["page"], "won" if won else "lost")

    def test_the_second_half_of_a_double_click_does_not_turn_two_pages(self):
        self.begin()
        app = self.app
        app.PAGE_GUARD_MS = 350
        app.page_at = V.pygame.time.get_ticks() - 1000
        self.press("turn", 0)
        self.assertEqual(app.story.s["page"], "form")
        app.turn_page(0)
        self.assertEqual(app.story.s["form"], {})
        self.assertEqual(app.story.s["page"], "form")


class TextStory(unittest.TestCase):
    def test_the_text_table_tells_it_too_and_goes_on_where_it_was(self):
        d = tempfile.mkdtemp()
        try:
            moves = os.path.join(d, "m.txt")
            with open(moves, "w") as f:
                f.write("1\n2\n7\n6\n1\n1\n1\nq\n")
            env = dict(os.environ, RADFALL_SAVES=d, PYTHONDONTWRITEBYTECODE="1")
            one = subprocess.run([sys.executable, os.path.join(ROOT, "play_text.py"), "--story", "--you", "glass", "--seed", "4", "--moves", moves, "--stop"], env=env, capture_output=True, text=True, timeout=60)
            self.assertIn("THE ROAD IS SHUT", one.stdout)
            self.assertIn("Your game is kept.", one.stdout)
            with open(moves, "w") as f:
                f.write("1\nauto\n")
            two = subprocess.run([sys.executable, os.path.join(ROOT, "play_text.py"), "--story", "--moves", moves, "--stop"], env=env, capture_output=True, text=True, timeout=90)
            self.assertRegex(two.stdout, "YOU WON|YOU LOST THAT ONE")
            self.assertEqual((one.stderr, two.stderr), ("", ""))
        finally:
            shutil.rmtree(d)


class Pictures(unittest.TestCase):
    def test_a_long_look_through_the_cards_does_not_keep_them_all(self):
        cs = [c for c in CARDS.values() if c.get("id") != "token"][:200]
        for c in cs:
            P.whole(c, [(90, 90, 90)], [None])
        self.assertLessEqual(len(P._whole), 92)

    def test_the_three_paintings_dexter_moved_hang_where_they_belong(self):
        for i in ("rf_site_006", "rf_ring_055", "rf_glow_037"):
            self.assertTrue(P.painted(CARDS[i]), i)


class Keys(unittest.TestCase):
    """Oracle, 12-22 19:53: every screen up to the first turn of play can be worked from the keyboard. Here the whole table can."""
    setUp, tearDown = StoryWindow.setUp, StoryWindow.tearDown

    def key(self, *keys):
        app = self.app

        class Out(Exception):
            pass

        def stop(*a):
            raise Out
        app.PAGE_GUARD_MS = app.FIGHT_GUARD_MS = -1
        for k in keys:
            app.draw()
            pygame.event.clear()
            pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=k, unicode="", mod=0))
            app.tick = stop
            try:
                app.loop()
            except Out:
                pass
            del app.tick
            if app.acting:
                app.skip()
        app.draw()

    def to_the_first_turn(self, most=60):
        """Only arrows and Enter from here. Returns the kinds of question met."""
        app, met = self.app, []
        for _ in range(most):
            if app.stage == "table" and app.g.pending is not None and app.g.pending["kind"] == "main" and app.curtain is None:
                return met
            met.append("curtain" if app.stage == "table" and app.curtain is not None else app.g.pending["kind"] if app.stage == "table" else app.story.s["page"])
            self.key(pygame.K_DOWN, pygame.K_RETURN)
        self.fail("no first turn after %s" % met)

    def test_one_game_with_enter_alone_on_the_welcome(self):
        E_ = pygame.K_RETURN
        self.key(E_)
        self.assertEqual(self.app.lit_action(), ("pick", "diff", "story"))     # nothing was lit: Enter lights the first line
        self.key(pygame.K_RIGHT, E_, E_, pygame.K_RIGHT, E_, pygame.K_DOWN, E_, E_)
        self.assertEqual((self.app.pick["diff"], self.app.pick["dice"], self.app.telling, self.app.hot), ("thick", "own", False, False))
        self.assertTrue(self.app.pick["you"] and self.app.pick["rival"])
        self.key(E_)
        self.assertEqual(self.app.stage, "table")
        met = self.to_the_first_turn()
        self.assertIn("die", met)
        self.assertIn("mulligan", met)

    def test_numbers_pick_the_open_line_and_the_story_opens(self):
        self.key(pygame.K_2, pygame.K_2, pygame.K_1, pygame.K_3)
        self.assertEqual((self.app.pick["diff"], self.app.pick["dice"], self.app.telling), ("thick", "game", True))
        self.key(pygame.K_RETURN)
        self.assertEqual(self.app.stage, "story")
        while len(self.app.story.page()["opts"]) == 1:
            self.key(pygame.K_RETURN)
        page = self.app.story.s["page"]
        self.key(pygame.K_RETURN)                            # a page with a choice: the first Enter lights, it does not choose
        self.assertEqual((self.app.story.s["page"], self.app.lit_action()), (page, ("turn", 0)))
        met = self.to_the_first_turn()
        self.assertIn("scene", met)

    def test_two_players(self):
        self.key(pygame.K_2, pygame.K_2, pygame.K_3, pygame.K_1, pygame.K_2, pygame.K_RETURN)
        self.assertTrue(self.app.hot)
        self.key(pygame.K_RETURN, pygame.K_RETURN)
        if self.app.curtain is not None:                     # Enter alone never turns the page between two players: it could be the end of a double press
            was = self.app.curtain
            self.key(pygame.K_RETURN)
            self.assertEqual(self.app.curtain, was)
        self.assertIn("curtain", self.to_the_first_turn())

    def test_whole_turns_from_the_keyboard(self):
        r, app = random.Random(5), self.app
        with mock.patch.object(V.sys, "argv", ["play.py", "--seed", os.environ.get("KSEED", "3")]):   # the deal is fixed too (NetRunner: it failed on some deals)
            self.key(pygame.K_2, pygame.K_2, pygame.K_2, pygame.K_1, pygame.K_4, pygame.K_RETURN)
        kinds = set()
        for _ in range(260):
            if app.g.over:
                break
            d, was = app.g.pending, len(app.g.answers)
            kinds.add(d["kind"])
            for _ in range(r.randrange(1, 9)):
                self.key(r.choice([pygame.K_DOWN, pygame.K_DOWN, pygame.K_UP]))
            a = app.lit_action()
            if d["kind"] == "main" and a[0] == "opt" and d["options"][a[1]].get("tag") == "end" and len(app.rows_at) > 1 and r.random() < 0.8:
                self.key(pygame.K_UP)                        # a player who mostly plays first and ends the turn after
            self.assertIn(app.lit_action(), [q[0] for q in app.rows_at])
            self.assertTrue(any(a == app.lit_action() for q, a in app.zones), "the lit line was brought into sight")
            self.key(pygame.K_SPACE)
            if d["multi"] and app.g.pending is d:
                self.key(pygame.K_RETURN)
                self.assertGreater(len(app.g.answers), was)
        self.assertGreater(app.g.turn_no, 4)
        self.assertLessEqual({"main", "attackers", "block"}, kinds)

    def test_the_mouse_puts_the_light_out_and_escape_goes_back(self):
        self.key(pygame.K_DOWN)
        self.assertIsNotNone(self.app.lit_action())
        self.key(pygame.K_2, pygame.K_2, pygame.K_1, pygame.K_3, pygame.K_RETURN, pygame.K_ESCAPE)
        self.assertEqual(self.app.stage, "welcome")
        self.key(pygame.K_F1)
        self.assertTrue(self.app.help)
        self.key(pygame.K_RETURN)
        self.assertFalse(self.app.help)


class WelcomeFits(unittest.TestCase):
    def test_the_story_button_holds_its_words_for_every_chapter(self):
        app = V.App()
        st = tale("choir")
        for i in range(7):
            st.s["at"], st.s["page"] = i, "scene"
            self.assertLessEqual(app.f["s"].size(st.short())[0], 310 - 14, st.short())


class ByHand(unittest.TestCase):
    """What the last chapter showed when I played it."""

    def test_enter_does_not_throw_away_a_card_at_a_toll(self):
        opts = [{"label": "Pay {2}", "value": True, "tag": "pay"}, {"label": "Let it go", "value": False, "tag": "pass"}]
        for kind in ("toll", "ransom", "block"):
            self.assertIsNone(V.App.quiet({"kind": kind, "multi": False, "options": opts}))
        self.assertEqual(V.App.quiet({"kind": "counter", "multi": False, "options": opts}), 1)

    def baton(self, *hand):
        g = E.Game(DECKS["choir"], DECKS["spire"], names=("The Choir", "The Sealed"), humans=(True, True), seed=3, cards=CARDS, factions=FAC)
        by = {c["name"]: i for i, c in CARDS.items()}
        while g.pending["kind"] != "main":
            g.answer(B.choose(g))
        pl = g.p[g.pending["pid"]]
        pl.hand[:] = [by[n] for n in hand]
        return g, pl.idx, by

    def test_a_lent_refrain_with_nothing_to_repeat_says_so_and_waits(self):
        g, pid, by = self.baton("Relay Runner")
        g.p[pid].echo_next = {"card"}
        g.leave_echo(pid, CARDS[by["Relay Runner"]], "enter")
        self.assertEqual(g.p[pid].echoes, [])
        self.assertIn("does nothing as it arrives", g.log[-1])
        self.assertIn("card", g.p[pid].echo_next)
        g.leave_echo(pid, CARDS[by["Copper-Bell Ringer"]], "enter")
        self.assertEqual(len(g.p[pid].echoes), 1)

    def test_the_words_know_which_cards_can_repeat(self):
        g, pid, by = self.baton()
        for name, can in (("Relay Runner", False), ("Mast-Singer Prime", False), ("The Great Mast", False), ("Copper-Bell Ringer", True), ("Feedback", True), ("Decon Scrubber", True)):
            self.assertEqual(bool(g.repeats(CARDS[by[name]])), can, name)


if __name__ == "__main__":
    unittest.main()

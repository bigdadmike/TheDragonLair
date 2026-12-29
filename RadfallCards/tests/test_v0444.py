"""0.4.44: the Arena table is whole. Every legal move has a spot to press, the welcome shows only what is true, and each table has the way to the other."""
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "view"))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
if "--shots" not in sys.argv:
    sys.argv += ["--shots", "-"]
import pygame
import play as V
import table2 as T2
import table2_home as H
from radfall import bots as B, engine as E

WINDOW = (1742, 980)


def quiet():
    app = T2.Table2App(win_size=WINDOW)
    app.keep = lambda: None
    return app


def deal(app, you, rival, seed):
    app.hot = app.telling = False
    app.side = {"you": False, "rival": False}
    app.pick.update(diff="thick", dice="game", you=you, rival=rival)
    app.start(seed=seed)
    app.stage, app.acting = "table", False
    return app.g


def play_until(app, want, limit=900):
    """The bot plays both sides until `want(g, d)` is true of a question to the person."""
    g = app.g
    while not g.over and g.pending is not None and len(g.answers) < limit:
        d = g.pending
        if g.p[d["pid"]].human and want(g, d):
            return d
        g.answer(B.choose(g))
    return None


def look(app):
    app.acting, app.curtain = False, None
    app.draw_table2()
    app.fx.update(5)
    app.draw_table2()


def words_of(app, f):
    said, real = [], app._txt
    app._txt = lambda surf, s, pos, font="s", *a, **k: (said.append((str(s), pos, font, k.get("center"), k.get("maxw"))), real(surf, s, pos, font, *a, **k))[1]
    try:
        f()
    finally:
        del app._txt
    return said


class EveryMoveHasASpot(unittest.TestCase):
    def reach(self, app):
        """Every answer a press can give now: spots nothing lies over, every page of a long list, and what opens behind a list or the Stockpile."""
        got, todo, seen = set(), [None], []
        def spots():
            out, box = [], pygame.Rect(0, 0, T2.TW, T2.TH)
            for r, a in app.zones:
                if a[0] in ("opt", "sub") and a not in out:
                    q = r.clip(box)
                    if any(app.resolve((q.x + q.w * k // 8, q.y + q.h * j // 8)) == a for k in range(1, 8) for j in range(1, 8)):
                        out.append(a)
            return out
        def take():
            for a in spots():
                if a[0] == "opt":
                    got.add(a[1])
                elif a[1] is not None and a[1] not in seen:
                    seen.append(a[1])
                    todo.append(a[1])
        while todo:
            app.sub, app.t2_page = todo.pop(), 0
            look(app)
            take()
            for _ in range(8):
                if not any(a == ("t2_more",) for r, a in app.zones):
                    break
                app.click(("t2_more",))
                app.draw_table2()
                take()
        app.sub, app.vault_open = None, True
        app.draw_table2()
        take()
        while todo:
            app.sub, app.vault_open = todo.pop(), False
            look(app)
            take()
        app.sub, app.vault_open = None, False
        return got

    def test_in_two_whole_games(self):
        app, asked = quiet(), 0
        for you, rival, seed in (("glass", "ring", 4), ("rust", "choir", 9)):
            g = deal(app, you, rival, seed)
            while not g.over and g.pending is not None and len(g.answers) < 900:
                d = g.pending
                if g.p[d["pid"]].human and (d["kind"] != "main" or len(g.answers) % 3 == 0):
                    asked += 1
                    missing = set(range(len(d["options"]))) - self.reach(app)
                    self.assertFalse(missing, (you, seed, len(g.answers), d["prompt"], [d["options"][i]["label"] for i in missing]))
                g.answer(B.choose(g))
        self.assertGreater(asked, 40)


class TheTable(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = quiet()

    def test_every_people_has_its_own_ground(self):
        for k in ("hollow", "road", "spire", "ring", "glow", "glass", "rust", "choir"):
            g = deal(self.app, k, "ring" if k != "ring" else "rust", 3)
            self.assertEqual(self.app._faction_id(g.p[0]), k)

    def test_people_never_run_off_the_table_or_into_each_other(self):
        class Somebody:
            def __init__(self, i, kind):
                self.uid, self.kind = i, kind
        for n in range(1, 31):
            for gear in (0, n // 4, n // 2, n):
                who = [Somebody(i, "Gear" if i < gear else "Survivor") for i in range(n)]
                for mine in (True, False):
                    at = self.app._places(who, mine)
                    self.assertEqual({q[0].uid for q in at}, set(range(n)))
                    rs = [pygame.Rect(*q[1:]) for q in at]
                    for i, r in enumerate(rs):
                        self.assertTrue(pygame.Rect(440, 230, 1050, 520).contains(r), (n, gear, mine, r))
                        self.assertTrue(r.bottom <= 481 if not mine else r.y >= 480, (n, gear, mine, r))
                        self.assertEqual(r.collidelistall(rs), [i])

    def test_every_cards_words_stand_whole_on_the_large_card(self):
        g = deal(self.app, "glass", "rust", 3)
        surf = self.app.canvas
        for c in self.app.cards.values():
            self.app._body_end = (0, 1)
            self.app._draw_hand_card(surf, g, 0, c, pygame.Rect(1580, 72, 286, 408), large=True)
            end, room = self.app._body_end                 # where the next line would start; the strike and guard stand under the last one
            self.assertLessEqual(end, room + 3, c["name"])

    def test_the_help_fits_its_page(self):
        deal(self.app, "glass", "rust", 3)
        self.app.help = True
        self.app.draw_table2()
        self.app.help = False
        end, room = self.app._help_end
        self.assertLessEqual(end, room)

    def test_no_tip_or_help_line_speaks_of_the_old_tables_list(self):
        from radfall import coach as K
        app, said = self.app, []
        for seed in K.SEEDS[:3]:
            app.pick.update(diff="story", dice="game", you=K.FIRST["you"], rival=K.FIRST["rival"])
            app.start(seed=seed, tips=[])
            app.stage, app.acting = "table", False
            g = app.g
            while not g.over and g.pending is not None and len(g.answers) < 400:
                if g.p[g.pending["pid"]].human:
                    app.sub, app.multi = None, set()
                    who, lines, _ = app._callout_lines(g, app.viewer, g.pending, g.pending["options"])
                    if who:
                        said.append(" ".join(l for l, _ in lines))
                g.answer(B.choose(g))
        app.tips = None
        self.assertTrue([w for w in said if "bright blue edge" in w])
        app.help = True
        said += [w[0] for w in words_of(app, app.draw_table2)]
        app.help = False
        for w in said:
            for old in ("under the list", "Each line says", "green edge", "The lines there"):
                self.assertNotIn(old, w)

    def test_the_big_cards_note_never_lies_over_the_sum_of_the_fight(self):
        app = self.app
        g = deal(app, "hollow", "road", 6)
        d = play_until(app, lambda g, d: d["kind"] == "attackers" and any(q.att is not None for q in g.mine(0)))
        self.assertIsNotNone(d)
        app.multi = {0}
        look(app)
        top = app.t2_note_y
        self.assertLess(top, 742)
        pm = max((x for x in g.mine(0) if g.is_surv(x)), key=lambda x: len(app.table_notes(x.card, x, None)))
        real, rects = pygame.draw.rect, []
        app.t2_hover, app.t2_hover_perm, app.t2_hover_spot = pm.card, pm, None
        app._mpos2 = lambda: (800, 580)
        pygame.draw.rect = lambda s, c, r, *a, **k: (rects.append(pygame.Rect(r)), real(s, c, r, *a, **k))[1]
        try:
            app._draw_hover_card(app.canvas, g, 0)
        finally:
            pygame.draw.rect = real
            del app._mpos2
        self.assertFalse([r for r in rects if r.right > 1482 and r.bottom > top], (top, rects))
        app.multi = set()

    def test_it_says_which_attacker_it_asks_about(self):
        for seed in range(1, 12):
            deal(self.app, "road", "rust", seed)
            d = play_until(self.app, lambda g, d: d["kind"] == "block")
            if d is not None:
                break
        said = [w[0] for w in words_of(self.app, lambda: look(self.app))]
        self.assertTrue([w for w in said if w.startswith("Block this one? It hits for ")])

    def test_a_worn_gear_that_is_seized_says_so_on_the_tile(self):
        found = None
        for seed in range(1, 25):
            g = deal(self.app, "road", "ring", seed)
            if play_until(self.app, lambda g, d: d["kind"] == "main" and any(x.kind == "Gear" and x.att is not None and g.perm(x.att) is not None for x in g.mine(d["pid"]))) is not None:
                found = next(x for x in g.mine(g.pending["pid"]) if x.kind == "Gear" and x.att is not None and g.perm(x.att) is not None)
                break
        self.assertIsNotNone(found)
        found.rust = 2
        self.assertTrue(g.seized(found))
        said = [w[0] for w in words_of(self.app, lambda: look(self.app))]
        self.assertTrue([w for w in said if w.startswith("Seized: ")], said)

    def test_the_curtain_leaves_one_spot_and_no_card(self):
        app = self.app
        g = deal(app, "glass", "rust", 5)
        app.curtain = 1
        app.draw_table2()
        self.assertEqual([a for r, a in app.zones], [("uncurtain",)])
        app.curtain = None

    def test_the_end_page_keeps_inside_its_frame(self):
        app = self.app
        g = deal(app, "spire", "glow", 113)
        while not g.over and len(g.answers) < 900:
            g.answer(B.choose(g))
        frame = pygame.Rect(T2.TW // 2 - 560, 110, 1120, 830)
        whys = [g.over["why"], "The Citadel Stands: The Sealed holds Chief, Lieutenant, Warden, Icon, both Relics, Gate and Well at 22 Life", "Ten Rads: The Sealed"]
        for why in whys:
            g.over = {"winner": 0, "why": why}
            for s, pos, font, center, maxw in words_of(app, lambda: app._draw_end_overlay(app.canvas, g)):
                w = min(app._f2(font).size(s)[0], maxw or 10 ** 6)
                left = pos[0] - w // 2 if center else pos[0]
                self.assertTrue(frame.left <= left and left + w <= frame.right, (why, s))

    def test_esc_closes_an_open_list_before_it_asks_about_leaving(self):
        app = self.app
        deal(app, "glass", "rust", 5)
        self.assertIsNotNone(play_until(app, lambda g, d: d["kind"] == "main"))
        for first in ([0, 1], None):
            app.sub, app.ask_quit = first, False
            pygame.event.clear()
            pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE, unicode="", mod=0))
            pygame.event.post(pygame.event.Event(pygame.QUIT))
            app.loop()
            self.assertIsNone(app.sub)
            self.assertEqual(app.ask_quit, first is None)
        app.ask_quit = False


class TheWelcomeOfTheArena(unittest.TestCase):
    """With a folder of its own for what is kept."""
    def setUp(self):
        self.d, self.was, self.shots = tempfile.mkdtemp(), os.environ.get("RADFALL_SAVES"), V.SHOTS
        os.environ["RADFALL_SAVES"] = self.d
        V.SHOTS = None

    def tearDown(self):
        V.SHOTS = self.shots
        os.environ.pop("RADFALL_SAVES")
        if self.was is not None:
            os.environ["RADFALL_SAVES"] = self.was
        shutil.rmtree(self.d)

    def app(self):
        return T2.Table2App(win_size=WINDOW)

    def press(self, app, kind, payload=None):
        app.draw()
        self.assertTrue([1 for r, k, p in app.home._hitboxes if k == kind and (payload is None or p == payload)], kind)
        app._handle_home_action(app.home._activate(kind, payload))

    def test_a_first_start_shows_nothing_that_did_not_happen(self):
        for name in ("DEFAULT_JOBS", "DEFAULT_CAPS"):
            self.assertFalse(hasattr(H, name), name)
        app = self.app()
        said, real = [], app.home._words
        app.home._words = lambda surf, s, *a, **k: (said.append(str(s)), real(surf, s, *a, **k))[1]
        app.draw()
        app.home.set_tab("story")
        app.draw()
        text = " | ".join(said)
        self.assertNotIn("Go on", text)
        self.assertNotIn("last played", text)
        self.assertNotIn("caps", text.lower())
        kinds = [k for r, k, p in app.home._hitboxes]
        self.assertNotIn("resume", kinds)

    def test_a_game_you_left_waits_and_play_asks_before_it_goes(self):
        app = self.app()
        app.home._activate("select_deck", "road")
        self.press(app, "play")
        self.assertEqual(app.stage, "table")
        names = [p.name for p in app.g.p]
        while len(app.g.answers) < 12:
            app.g.answer(B.choose(app.g))
        app.keep()
        n = len(app.g.answers)
        app = self.app()
        self.press(app, "play")
        self.assertEqual(app.stage, "welcome")
        self.assertIsNotNone(app.home.ask)
        self.press(app, "answer") if any(k == "answer" for r, k, p in app.home._hitboxes) else None
        app.home.ask = None
        self.press(app, "resume")
        self.assertEqual(app.stage, "table")
        self.assertEqual(([p.name for p in app.g.p], len(app.g.answers)), (names, n))

    def test_the_deck_you_have_just_built_is_the_one_play_deals(self):
        from radfall import cards as C
        app = self.app()
        app.open_builder(app.decks["rust"]["faction"])
        key = C.my_key(app.fac, app.b["deck"])
        path = os.path.join(C.DATA, "decks", "my_%s.json" % key[3:])
        was = open(path, "rb").read() if os.path.exists(path) else None
        try:
            app.click(("b_save",))
            self.assertTrue(app.b["note"].startswith("Saved."), app.b["note"])
            app.click(("b_back",))
            app.draw()
            self.assertEqual(app.home.selected_deck_key, key)
        finally:
            for f in (path, path + ".bak"):
                if os.path.exists(f):
                    os.remove(f)
            if was is not None:
                open(path, "wb").write(was)

    def test_the_story_goes_on_where_you_left_it(self):
        app = self.app()
        app.home._activate("select_deck", "rust")
        self.press(app, "story_go")
        self.assertEqual(app.stage, "story")
        app.turn_page(0)
        app.turn_page(0)
        page, title = app.story.s["page"], app.story.page()["title"]
        app = self.app()
        self.press(app, "story_go")
        self.assertEqual((app.stage, app.story.s["page"], app.story.page()["title"]), ("story", page, title))

    def test_the_storys_page_is_not_black(self):
        app = self.app()
        app.home._activate("select_deck", "rust")
        self.press(app, "story_go")
        for _ in range(2):
            app.draw()
            app.present()
        w, h = app.win.get_size()
        light = sum(1 for x in range(20, w, 23) for y in range(20, h, 19) if sum(app.win.get_at((x, y))[:3]) > 330)
        self.assertGreater(light, 40)
        for x0, x1 in ((0, w // 2), (w // 2, w)):            # on both halves: it once stood small in a corner
            self.assertTrue([1 for x in range(x0 + 5, x1, 11) for y in range(5, h, 11) if sum(app.win.get_at((x, y))[:3]) > 330])

    def test_your_own_dice_two_players_and_the_rival_you_pick(self):
        app = self.app()
        app.home._activate("select_deck", "glass")
        self.press(app, "toggle_diff")
        for k, p in (("pick_diff", 2), ("pick_dice", "own"), ("pick_two", True), ("pick_rival", 1), ("pick_rival", 1)):
            self.press(app, k, p)
        rival = app.home.rival_key
        self.press(app, "toggle_diff")
        self.press(app, "play")
        self.assertEqual((app.g.difficulty, app.g.dice, [p.human for p in app.g.p]), ("master", "own", [True, True]))
        self.assertTrue(app.g.p[1].name.startswith(app.home.label(rival)))


class TheWayFromOneTableToTheOther(unittest.TestCase):
    def opened(self, *args):
        was, old, new, seen = sys.argv, V.old_table, T2.main, []
        sys.argv = ["play.py"] + list(args)
        turns = ["switch", 0]
        V.old_table = lambda: (seen.append("old"), turns.pop(0))[1]
        T2.main = lambda: (seen.append("arena"), turns.pop(0))[1]
        try:
            self.assertEqual(V.main(), 0)
        finally:
            sys.argv, V.old_table, T2.main = was, old, new
        return seen

    def test_the_old_table_opens_and_each_has_a_button_for_the_other(self):
        self.assertEqual(self.opened(), ["old", "arena"])
        self.assertEqual(self.opened("--classic"), ["old", "arena"])
        for a in ("--arena", "--table2"):
            self.assertEqual(self.opened(a), ["arena", "old"])
        app = V.App()
        app.draw()
        self.assertIn(("other_table",), [a for r, a in app.zones])
        app = quiet()
        app._handle_home_action({"action": "classic"})
        self.assertTrue(app.switch)

    def test_the_three_files_you_double_click(self):
        read = lambda n: open(os.path.join(ROOT, n), encoding="ascii", newline="").read()
        for n, sw in (("Play-RadfallCards.cmd", ""), ("Play-RadfallCards-Arena.cmd", "--arena "), ("Play-RadfallCards-Classic.cmd", "--classic ")):
            t = read(n)
            self.assertIn("%PY% view\\play.py " + sw + "%*", t)
            self.assertEqual(t.count("\n"), t.count("\r\n"), n)


if __name__ == "__main__":
    unittest.main()

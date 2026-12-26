"""0.4.24: a rival that a slow drain is beating comes out and fights; what the review of 0.4.23 found; four new names."""
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
import test_v0423 as K                                       # its window and its key presses
import pygame
from radfall import bots as B, cards as C, engine as E, explain as X, saves as S
V = K.V

CARDS = C.load_cards()
FAC = C.derive_factions(CARDS)
DECKS = C.load_decks(CARDS, FAC)


def game(us, them, seed, cards=CARDS):
    g = E.Game(DECKS[us], DECKS[them], names=("Us", "Them"), humans=(False, False), seed=seed, cards=cards, factions=FAC)
    g.brains = ("thick", "thick")
    return g


class TheDrain(unittest.TestCase):
    def tearDown(self):
        B.COUNT_DRAIN = True

    def test_the_sealed_leave_their_wall_when_time_is_against_them(self):
        g = game("spire", "choir", 12, S.cards_before(CARDS))         # with The Last Gate-Captain as he was (0.4.32)
        g.ways = 26                                          # this very game, as it was before an Icon could be attacked (0.4.29)
        with open(os.path.join(ROOT, "tests", "fixtures", "sealed_v_choir_seed12_0424.json"), encoding="utf-8") as f:
            for a in json.load(f):                           # its answers are kept, since the rival plays better by now (0.4.30)
                g.answer(a)
        self.assertEqual((g.pending["kind"], g.pending["pid"]), ("attackers", 0))
        self.assertGreater(B._drain(g, 0), 0.2)
        B.COUNT_DRAIN = False
        self.assertEqual(B.choose(g), [])
        B.COUNT_DRAIN = True
        self.assertGreater(len(B.choose(g)), 4)

    def test_only_life_somebody_else_takes_outside_a_fight_counts(self):
        g = game("spire", "choir", 1)
        g.turn_no, me = 9, g.p[0]
        self.assertEqual(B._drain(g, 0), 0)
        g.hit_player(0, 4, "Mast-Singer Prime")
        theirs = type("Theirs", (), {"ctrl": 1, "name": "The Great Mast", "slot": None, "owner": 1})()
        g.hit_player(0, 5, theirs, combat=True)
        self.assertEqual(me.bled, [(9, 4)])
        mine = type("Own", (), {"ctrl": 0, "name": "My own price", "slot": None, "owner": 0})()
        g.hit_player(0, 3, mine)
        self.assertEqual(me.bled, [(9, 4)])
        self.assertGreater(B._drain(g, 0), 0)
        g.turn_no = 15                                       # three rounds later it is over
        self.assertEqual(B._drain(g, 0), 0)
        self.assertEqual(B._drain(g, 1), 0)


class TheLight(unittest.TestCase):
    """NetRunner on 0.4.23: under a question that shows a card to read, Down walked off the last answer and onto Help."""
    setUp, tearDown, key = K.Keys.setUp, K.Keys.tearDown, K.Keys.key

    def test_down_stops_on_the_last_answer(self):
        app = self.app
        app.pick.update(you="choir", rival="road", diff="thick", dice="game")
        app.g = E.Game(app.decks["choir"], app.decks["road"], names=("The Choir", "Raiders"), humans=(True, False), seed=3, cards=app.cards, factions=app.fac)
        app.sit_down()
        app.draw()
        d = app.g.pending
        d["show"] = [c for c in app.cards.values() if c["name"] == "Resonant Giant"]
        self.assertFalse(d["multi"])
        app.draw()
        self.assertEqual(app.rows_at[-1][0], ("noop",))
        self.key(*[pygame.K_DOWN] * 12)
        self.assertEqual(app.lit_action(), ("opt", len(d["options"]) - 1))
        self.key(*[pygame.K_UP] * 12)
        self.assertEqual(app.lit_action(), ("opt", 0))


class TheEndInSight(unittest.TestCase):
    """By hand, chapter five: The Lens' Citadel stood for two turns and won, and two words in its bar were all that said so."""

    def at(self, us, them, seed, n, **k):
        g = game(us, them, seed)
        for _ in range(n):
            g.answer(B.choose(g))
        return g

    def standing(self):
        for seed in range(10, 60):
            g = game("spire", "hollow", seed)
            while g.pending is not None:
                if g.pending["pid"] == 0 and g.pending["kind"] == "main" and g.p[1].standing and g.stands(1):
                    return g
                g.answer(B.choose(g))
        self.fail("no Citadel stood")

    def test_a_rival_about_to_win_is_said_and_what_stops_it(self):
        g = self.standing()
        lines = X.clock_notes(g, 0)
        self.assertIn("That wins the game at the start of the rival's next turn", lines[0][0])
        self.assertTrue(lines[0][1])
        self.assertIn(g.chief(1).name.split(",")[0], lines[1][0])
        mine = X.clock_notes(g, 1)
        self.assertIn("you win at the start of your next turn", mine[0][0])
        self.assertFalse(mine[0][1])
        g.p[1].life = 19                                     # it is true: any one of them stops it
        self.assertEqual([l for l, bad in X.clock_notes(g, 0) if "Citadel" in l], [])
        g.p[1].life = 30
        chief = g.chief(1)
        g.board.remove(chief)
        self.assertEqual([l for l, bad in X.clock_notes(g, 0) if "Citadel" in l], [])

    def test_one_more_hit_from_a_chief(self):
        g = self.at("choir", "road", 3, 80)
        c = g.chief(1)
        self.assertIsNotNone(c)
        hit = g.stats(c)[0]
        for reck, said in ((15 - hit, True), (14 - hit, False)):
            g.p[0].reck = reck
            self.assertEqual(any("One more hit" in l for l, bad in X.clock_notes(g, 0)), said)

    def test_a_card_that_costs_more_today_says_so_in_the_hand(self):
        app = V.App()
        app.g = g = self.at("choir", "road", 3, 40)
        app.sit_down()
        app.curtain = None
        said = []
        was, app.text = app.text, lambda s, *a, **k: said.append(s) or was(s, *a, **k)
        app.draw()
        self.assertFalse(any(str(s).endswith(" now") and str(s)[0] in "+-" for s in said))
        g.p[app.viewer].tolls.append((2, "The Thousand-Pane Colossus"))
        app.draw()
        self.assertIn("+2 now", said)

    def test_a_chief_who_would_fall_shuts_the_stockpile(self):
        g = self.at("choir", "road", 3, 80)
        a, b = g.chief(1), g.chief(0)
        self.assertTrue(a and b)
        b.damage = g.stats(b)[1] - 1
        g.turn_no = max(g.turn_no, 12)
        self.assertIn("your Stockpile shuts", X.block_words(g, a, b))
        b.slot = None
        self.assertNotIn("Stockpile", X.block_words(g, a, b))


class BeforeTheTurnEnds(unittest.TestCase):
    """By hand, chapter six: a turn ended with two Sites ready and nothing cast, and a Site drawn late and left in the hand."""

    def table(self, n=40):
        app = V.App()
        app.g = g = game("choir", "road", 3)
        for _ in range(400):
            d = g.pending
            if d["pid"] == 0 and d["kind"] == "main" and any(o.get("tag") == "site" for o in d["options"]) and g.turn_no > 4:
                break
            g.answer(B.choose(g))
        g.p[0].human = True
        app.sit_down()
        app.curtain, app.viewer = None, 0
        app.END_GUARD_MS = app.ASK_GUARD_MS = -1
        app.draw()
        return app, g

    def end(self, g):
        return ("opt", next(i for i, o in enumerate(g.pending["options"]) if o["tag"] == "end"))

    def test_a_site_left_in_the_hand_is_said_once(self):
        app, g = self.table()
        turn, said = g.turn_no, len(g.answers)
        app.click(self.end(g))
        self.assertEqual((g.turn_no, len(g.answers)), (turn, said))
        self.assertIn("You can still play a Site", app.tip[2])
        app.draw()
        app.click(self.end(g))
        self.assertGreater(len(g.answers), said)

    def test_the_second_half_of_a_double_click_does_not_end_it(self):
        app, g = self.table()
        app.ASK_GUARD_MS, app._ask_at, app._answered_at = 450, -10 ** 9, -10 ** 9
        said = len(g.answers)
        app.click(self.end(g))
        app.draw()
        app._ask_at = -10 ** 9
        app.click(self.end(g))
        self.assertEqual(len(g.answers), said)

    def test_nothing_is_said_when_the_turn_was_used(self):
        g = game("choir", "road", 3)
        for _ in range(300):
            d = g.pending
            if d["kind"] == "main" and g.p[d["pid"]].spells_cast and not any(o.get("tag") == "site" for o in d["options"]):
                self.assertEqual(X.left_undone(g, d["pid"]), "")
                return
            g.answer(B.choose(g))
        self.fail("nobody cast anything")


class TheRivalAndItsRads(unittest.TestCase):
    """By hand, chapter six: at 8 Rads The Changed cast nothing for two turns, with seven ready Sites and a Lead Cellar in the hand."""

    def at_eight(self):
        for seed in range(40):
            g = game("glow", "choir", seed)
            while g.pending is not None:
                d = g.pending
                if d["pid"] == 0 and d["kind"] == "main" and g.turn_no > 8:
                    plain = [o for o in d["options"] if o.get("tag") == "cast" and "keys" not in o and o["card"]["kind"] == "Survivor" and C.self_rads(o["card"]) == (0, 0) and not B._paid_in_rads(g, 0, o)]
                    if plain:
                        return g, plain[0]
                g.answer(B.choose(g))
        self.fail("no such turn")

    def tearDown(self):
        B.RAD_SENSE = True

    def test_a_card_that_gives_no_rads_is_cast_at_eight(self):
        g, o = self.at_eight()
        g.p[0].rads = 8
        self.assertGreater(B._card_score(g, 0, o), 0)
        B.RAD_SENSE = False
        self.assertLess(B._card_score(g, 0, o), 0)

    def test_a_card_that_gives_rads_is_not(self):
        g, o = self.at_eight()
        glow = next(c for c in CARDS.values() if c["name"] == "Mutant Bull")
        g.p[0].rads = 6
        self.assertLess(B._card_score(g, 0, {"card": glow, "label": "Cast Mutant Bull", "value": ("cast", "hand", 0, 0), "tag": "cast"}), 0)

    def test_the_cellar_comes_first_when_the_rads_are_high(self):
        g, o = self.at_eight()
        cellar = {"card": next(c for c in CARDS.values() if c["name"] == "Lead Cellar"), "label": "Cast Lead Cellar", "value": ("cast", "hand", 0, 0), "tag": "cast"}
        g.p[0].rads = 8
        self.assertGreater(B._card_score(g, 0, cellar), 40)


class NewNames(unittest.TestCase):
    """Card file v0.4.9: four cards got grown people's names, and nothing else moved."""

    def test_nobody_on_a_card_is_a_child(self):
        for c in CARDS.values():
            self.assertNotRegex(c["name"], r"\b(Kid|Child|Boy|Girl|Baby)\b")

    def test_a_game_left_on_the_old_names_opens(self):
        g = game("choir", "hollow", 5)
        old = next(iter(S.SAME_CARDS))
        while not (g.pending["kind"] == "main" and any("Roof Listener" in o["label"] for o in g.pending["options"])):
            g.answer(B.choose(g))
        d = S.record(g)
        now = d["stands"]
        d["cards"], d["stands"] = {"version": "0.4.8", "print": old}, S.where_it_stands(g, S.SAME_CARDS[old])
        self.assertNotEqual(now, d["stands"])
        back, why = S.rebuild(d, CARDS, FAC)
        self.assertIsNotNone(back, why)
        self.assertEqual(back.pending["options"][0]["label"], g.pending["options"][0]["label"])
        d["cards"] = {"version": "0.4.7", "print": "somethingelse"}
        self.assertIsNone(S.rebuild(d, CARDS, FAC)[0])


class TheInstaller(unittest.TestCase):
    def test_it_deletes_nothing(self):
        """Doc, 12-22 20:50: no installer deletes anything on Michael's PC."""
        with open(os.path.join(ROOT, "Install-Game.cmd"), encoding="utf-8") as f:
            self.assertNotRegex(f.read().lower(), r"(^|[\s(&])(del|erase|rd|rmdir|remove-item)\s")


if __name__ == "__main__":
    unittest.main()

"""0.4.30: what a won chapter on Master showed. The rival doesn't bury its own people, counts what its Life is worth, and keeps its Lieutenant awake."""
import json, os, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.path.join(ROOT, "tests"))
from radfall import cards as C, engine as E, bots as B, explain as X, saves as S, story as T  # noqa: E402
import test_v0429  # noqa: E402

CARDS = C.load_cards()
FAC = C.derive_factions(CARDS)
SPOT = json.load(open(os.path.join(ROOT, "tests", "fixtures", "the_changed_on_master_0430.json"), encoding="utf-8"))


def at(n):
    """The hand-played game, before its answer number n."""
    d = SPOT
    g = E.Game(d["decks"][0], d["decks"][1], names=tuple(d["names"]), humans=tuple(d["humans"]), seed=d["seed"], difficulty=d["difficulty"], dice=d["dice"], cards=CARDS, factions=FAC,
               terms=d["terms"], ways=d["ways"])
    for a in d["answers"][:n]:
        g.answer(a)
    return g


def at7(n):
    """Chapter seven, by hand: The Sealed on Master."""
    d = json.load(open(os.path.join(ROOT, "tests", "fixtures", "the_sealed_on_master_0430.json"), encoding="utf-8"))
    g = E.Game(d["decks"][0], d["decks"][1], names=tuple(d["names"]), humans=tuple(d["humans"]), seed=d["seed"], difficulty=d["difficulty"], dice=d["dice"], cards=CARDS, factions=FAC,
               terms=d["terms"], ways=d["ways"])
    for a in d["answers"][:n]:
        g.answer(a)
    return g


def says(g):
    i = B.choose(g)
    return g.pending["options"][i]["label"]


class TheSameGame(unittest.TestCase):
    def test_it_does_not_bury_its_own_people(self):
        g = at(224)
        icon = next(o for o in g.pending["options"] if o.get("slot") == "icon")
        self.assertLess(B._own_sweep(g, 1, icon["card"]), -60)
        self.assertNotIn("Glow Leviathan", says(g))
        for x in [x for x in g.survivors(1) if g.stats(x)[1] <= 2]:      # with none of its small ones out, the Icon comes
            g.board.remove(x)
        self.assertGreaterEqual(B._own_sweep(g, 1, icon["card"]), -30)
        self.assertGreater(B._card_score(g, 1, icon), 0)

    def test_a_small_body_stands_in_front_of_eight_damage(self):
        for n, life in ((160, 31), (190, 16)):
            g = at(n)
            self.assertEqual((g.pending["kind"], g.p[1].life), ("block", life))
            self.assertIn("Terrace Titan", g.pending["prompt"])
            self.assertIn("Ashfield Squatter 1/1", says(g))

    def test_only_the_master_throws_them_in_the_way(self):
        """With every side doing it The Changed win 64 games in 100, up from 48."""
        g = at(160)
        self.assertNotEqual(B.choose(g), 0)
        g.brains = ("thick", "thick")
        self.assertEqual(B.choose(g), 0)

    def test_plenty_of_life_is_no_reason_to_throw_anybody_away(self):
        g = at(160)
        g.p[1].life = 90
        self.assertIn("Nobody", says(g))

    def test_the_lieutenant_stays_awake(self):
        g = at(52)
        self.assertTrue(any("Sister Kel" in o["label"] for o in g.pending["options"]))
        self.assertEqual(says(g), "End the turn")
        for x in g.survivors(0):
            g.board.remove(x)
        self.assertIn("Sister Kel", says(g))             # nobody there to come: then she may look

    def test_a_battery_is_not_spent_on_a_look(self):
        g = at(56)
        o = next(o for o in g.pending["options"] if "Spare Battery" in o["label"])
        self.assertLessEqual(B._card_score(g, 1, o), 0)
        for x in g.survivors(1):
            x.tapped = True
            x.damage = 0
        self.assertGreater(B._line_use(g, 1, o["card"]), 0)


class Words(unittest.TestCase):
    def test_what_the_citadel_wants_of_the_chief(self):
        g = at(120)
        self.assertIn("3 damage to the other player from your Chief", X.citadel_missing(g, 0))
        self.assertIn("doesn't count", open(os.path.join(ROOT, "HOW-TO-PLAY.md"), encoding="utf-8").read().split("The slow, proud win")[1][:500])

    def test_a_free_relic_is_not_forgotten(self):
        told, g = 0, at(0)
        for a in SPOT["answers"]:
            d = g.pending
            if d["pid"] == 0 and d["kind"] == "main" and not any(o["tag"] == "site" for o in d["options"]):
                gift = [o["card"]["name"] for o in d["options"] if o["tag"] == "cast" and ", free)" in o["label"]]
                self.assertEqual(bool(gift), "is free" in X.left_undone(g, 0))
                if gift:
                    told += 1
                    self.assertIn(gift[0], X.left_undone(g, 0))
            g.answer(a)
        self.assertGreater(told, 1)

    def test_a_card_in_the_deck_says_what_it_is(self):
        by = {c["name"]: c for c in CARDS.values()}
        self.assertEqual(X.in_the_deck(by["Thornhedge Walker"], "4 + Water"), ": 4 + Water, 5/5")
        self.assertEqual(X.in_the_deck(by["Rain Barrel"], "Water"), ": Water")
        self.assertEqual(X.in_the_deck(by["Terrace"], ""), "")


class TheIconFallsFirst(test_v0429.Helpers):
    """NetRunner, reading 0.4.29: when those who strike first bring the Icon down, the list still said it struck back."""
    def fought(self, strike):
        t = self.table(((strike, 3),))
        shiv = t.put(next(c["name"] for c in CARDS.values() if c["name"] == "Glass Shiv"), 0)
        shiv.att = t.gang[0].uid
        self.fight(t.g)
        self.at(t.g, t.gang)
        self.on(t.g)
        return t, " ".join(t.g.log[-4:])

    def test_it_falls_before_it_can_strike(self):
        t, log = self.fought(9)
        self.assertNotIn(t.icon, t.g.board)
        self.assertEqual(t.gang[0].damage, 0)
        self.assertIn("It falls before it can strike back.", log)
        self.assertNotIn("It strikes back at", log)

    def test_it_strikes_back_when_it_is_still_there(self):
        t, log = self.fought(2)
        self.assertIn(t.icon, t.g.board)
        self.assertIn("It strikes back at", log)


class ChapterSeven(unittest.TestCase):
    def test_the_jammer_waits_for_a_card_that_matters(self):
        g = at7(83)
        self.assertEqual(g.pending["kind"], "counter")
        self.assertIn("Spring Planting", g.pending["prompt"])
        self.assertEqual(says(g), "Let it happen")
        B.KEEP_JAM = False
        self.addCleanup(setattr, B, "KEEP_JAM", True)
        self.assertIn("Signal Jammer", says(g))

    def test_a_ready_blocker_is_spent_and_not_somebody_spent_already(self):
        g = at7(95)
        self.assertIn("who is spent?", g.pending["prompt"])
        self.assertIn("Doc Sallow", says(g))

    def test_with_a_citadel_standing_everybody_goes(self):
        g = at7(129)
        self.assertEqual((g.pending["kind"], g.p[0].standing), ("attackers", True))
        self.assertEqual(len(B.choose(g)), len(g.pending["options"]))
        g.answer(B.choose(g))
        self.assertEqual(g.pending["kind"], "at_icon")   # 43 Life is out of reach, so they go for Terrace Titan
        self.assertEqual(len(B.choose(g)), len(g.pending["options"]))
        g = at7(129)
        g.p[0].standing = False                          # with nothing Standing they stay at home
        self.assertEqual(B.choose(g), [])


DECKS = {k: d for k, d in C.load_decks(CARDS, FAC, []).items() if not k.startswith("my-")}


class WhatTheChiefLearns(unittest.TestCase):
    """Five trades of three abilities each, one learned after every chapter that's won."""

    def road(self, skills=(), at=0, diff="thick"):
        st = T.Story(CARDS, FAC, DECKS).begin("hollow", diff, "game", 5)
        st.s["skills"] = list(skills)
        st.s["met"] = {f: {"how": "share", "turns": 8} for f in st.s["order"][:at]}
        st.s["at"], st.s["page"] = at, "road"
        return st

    def deal(self, st):
        st.s["page"] = "scene"
        st.choose(0)
        d = st.deal()
        return E.Game(d["you"], d["rival"], humans=(True, False), seed=d["seed"], difficulty=d["difficulty"], cards=CARDS, factions=FAC, terms=d["terms"])

    def to_main(self, g, turn=1):
        while g.pending is not None and not (g.pending["kind"] == "main" and g.pending["pid"] == 0 and g.round_no() >= turn):
            g.answer(B.choose(g))
        return g

    def test_every_ability_has_words_and_does_something(self):
        book = T.load()["learn"]
        self.assertEqual([len(t["ranks"]) for t in book["trades"]], [3] * 5)
        for a in [a for t in book["trades"] for a in t["ranks"]]:
            self.assertTrue(a["name"] and a["does"].endswith("."), a)
            self.assertTrue(a.get("give") or a.get("road"), a)
            self.assertLessEqual(set(a.get("give") or {}), {"life", "keys", "look", "again", "hand", "early", "chief", "lieutenant", "warden", "toll", "stand"})
            self.assertLessEqual(set(a.get("road") or {}), {"roll", "days", "friend_life"})

    def test_one_is_learned_after_a_chapter_that_is_won(self):
        st = T.Story(CARDS, FAC, DECKS).begin("hollow", "thick", "game", 5)
        seen = []
        for _ in range(400):
            p = st.s["page"]
            if p == "learn":
                self.assertEqual(len(st.page()["opts"]), 6 - sum(1 for t in st.trades if st.ranks(t["key"]) == 3))
                seen.append(st.s["at"])
            if p == "after":
                break
            if st.choose(0) == "deal":
                st.finished(len(st.s["met"]) != 2, 9) if p == "ready" else None
                if st.s["page"] == "lost":
                    st.choose(1)                             # the third Chief is passed by: nothing is learned there
        self.assertEqual(seen, [1, 2, 4, 5, 6])              # and nothing after the last one
        self.assertEqual(st.s["skills"], ["gate"] * 3 + ["locks"] * 2)

    def test_a_story_begun_before_catches_up(self):
        st = self.road(at=3)
        del st.s["skills"]
        self.assertTrue(st.owed())
        st.page()
        for k in range(3):
            st.on()
            self.assertEqual(st.s["page"], "learn")
            st.choose(0)
        self.assertEqual((st.s["page"], len(st.known())), ("road", 3))

    def test_the_road(self):
        st = self.road(at=2)
        need, days = st.need, st.s["days"]
        st.learn("company")
        self.assertEqual(st.need, need - 2)
        st.learn("company")
        self.assertEqual(st.s["days"], days + 2)
        st = self.road(["company"] * 3, at=6)
        st.s["page"] = "scene"
        st.choose(0)
        plain = self.road(at=6)
        plain.s["page"] = "scene"
        plain.choose(0)
        self.assertEqual(st.terms()[0]["life"] - plain.terms()[0]["life"], 6)      # six Chiefs came along

    def test_the_gate_and_the_locks(self):
        a, b = self.deal(self.road()), self.deal(self.road(["gate"] * 3 + ["locks"] * 3))
        self.assertEqual(b.p[0].life - a.p[0].life, 5)
        self.to_main(a), self.to_main(b)
        self.assertEqual(b.p[0].keys - a.p[0].keys, 2)
        self.assertEqual((a.stockpile_from(0), b.stockpile_from(0), b.stockpile_from(1)), (5, 4, 5))

    def test_reading_the_road(self):
        g = self.deal(self.road(["road"] * 3))
        while g.pending["kind"] != "mulligan":
            g.answer(B.choose(g))
        g.answer(1)
        self.assertEqual(g.pending["kind"], "mulligan")      # no card on the bottom for the first one
        g.answer(0)
        self.assertEqual(g.pending["kind"], "dig")
        self.assertIn("The long look: Dig 2", g.pending["prompt"])
        self.assertEqual((g.pending["pid"], len(g.pending["options"]), len(g.p[0].hand)), (0, 2, 8))
        self.assertTrue(any("packed light, and starts with 1 more card." in x for x in g.log))
        plain = self.deal(self.road())
        while plain.pending["kind"] != "mulligan":
            plain.answer(B.choose(plain))
        plain.answer(1)
        self.assertEqual(plain.pending["kind"], "discard")

    def test_giving_orders(self):
        a, b = self.to_main(self.deal(self.road())), self.to_main(self.deal(self.road(["orders"] * 3 + ["gate"] * 2)))
        for slot in ("chief", "lieutenant", "warden"):
            c = CARDS[b.p[0].cit[slot]["id"]]
            self.assertEqual((a.cost_of(0, c, slot)[0], b.cost_of(0, c, slot)[0], b.cost_of(1, c, slot)[0]), (0, -1, 0), slot)
        self.assertEqual(b.cost_of(0, CARDS[b.p[0].cit["rig"]["id"]], "rig")[0], 0)
        for g, more in ((a, 2), (b, 1)):
            while not (g.pending["kind"] == "main" and g.pending["pid"] == 0 and any(o.get("slot") == "chief" for o in g.pending["options"])):
                g.answer(B.choose(g))
            g.answer(next(i for i, o in enumerate(g.pending["options"]) if o.get("slot") == "chief"))
            self.to_main(g)
            self.assertEqual((g.p[0].toll, g.cost_of(0, CARDS[g.p[0].cit["chief"]["id"]], "chief")[0]), (more, more))

    def test_a_game_with_abilities_is_picked_up_again(self):
        g = self.to_main(self.deal(self.road(["road"] * 3 + ["orders"] * 3)), 4)
        d = json.loads(json.dumps(S.record(g)))
        h = E.Game(d["decks"][0], d["decks"][1], names=tuple(d["names"]), humans=tuple(d["humans"]), seed=d["seed"], difficulty=d["difficulty"], dice=d["dice"], cards=CARDS, factions=FAC,
                   terms=d["terms"], ways=d["ways"])
        for a in d["answers"]:
            h.answer(a)
        self.assertEqual(h.log, g.log)

    def test_the_pages(self):
        st = self.road(["gate", "road", "orders"], at=3)
        self.assertIn("You've learned three things from the Chiefs you've beaten.", st.page()["paras"])
        st.s["page"] = "scene"
        st.choose(0)
        self.assertTrue(any("look at your top 2 cards" in p and "Lieutenant costs 1 less" in p for p in st.page()["paras"]))

    def test_the_reader_counts_one_rad(self):
        rows = {n: next(X._fill(l, n) for r, l in X.WORDS if "Purge" in r) for n in (1, 2)}
        self.assertEqual(rows, {1: "Purge 1: take up to 1 Rad off one player.", 2: "Purge 2: take up to 2 Rads off one player."})


if __name__ == "__main__":
    unittest.main()

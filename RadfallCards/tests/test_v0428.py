"""0.4.28: each chapter stands in its own country, the story's cards say what their words mean, and two peoples can share one deck on the road."""
import json, os, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
from radfall import cards as C, engine as E, bots as B, saves as S, story as T  # noqa: E402
from test_v0423 import signed  # noqa: E402

CARDS = C.load_cards()
FAC = C.derive_factions(CARDS)
DECKS = {k: d for k, d in C.load_decks(CARDS, FAC).items() if not k.startswith("my-")}
PAIRABLE = ("hollow", "road", "spire", "ring", "glow")


def on_the_road(key, friends, seed=7):
    """A story that stands on the road, with these Chiefs along."""
    st = T.Story(CARDS, FAC, DECKS).begin(key, "thick", "game", seed)
    order = [f for f in friends if f != key] + [f for f in st.s["order"] if f not in friends]
    st.s.update(order=order, at=len(friends), page="road", met={f: {"how": "share", "turns": 8} for f in friends}, skills=["gate"] * len(friends))
    return st


def pick(st, words):
    i = next(i for i, o in enumerate(st.page()["opts"]) if words in o["label"])
    return st.choose(i)


class Places(unittest.TestCase):
    def test_every_chapter_has_its_own_painted_place(self):
        from view import dress as D
        st = T.Story(CARDS, FAC, DECKS).begin("rust", "thick", "game", 3)
        self.assertIsNone(st.where())
        seen = set()
        for f in st.book["order"]:
            self.assertIn(f, D.PLACES)
            self.assertTrue(os.path.exists(os.path.join(ROOT, "art", "table", D.PLACES[f][0] + ".jpg")) or any(D.PLACES[f][0] in " ".join(fs) for _, _, fs in os.walk(os.path.join(ROOT, "art"))), f)
            seen.add(D.PLACES[f][0])
        self.assertEqual(len(seen), len(st.book["order"]))
        self.assertEqual(signed(st).where(), st.s["order"][0])


class OneDeck(unittest.TestCase):
    def test_parting_pushes_no_won_card_out(self):
        """NetRunner, on 0.4.28: a card won before the join could make room for one won since."""
        lost = tried = 0
        for key in PAIRABLE:
            for seed in range(12):
                st = on_the_road(key, [f for f in PAIRABLE if f != key][:3], seed)
                pool = sorted((c for c in st.pool() if c["factions"] == [st.s["deck"]["faction"]]), key=lambda c: (C.mv(c), c["id"]))
                old, new = pool[seed % len(pool)]["id"], [c["id"] for c in pool[seed % len(pool) + 1:seed % len(pool) + 3]]
                st.bring(st.s["deck"], [old])
                st.s["gained"] = [old]
                can = st.could_join()
                if not can:
                    continue
                st.join(can[0][1])
                st.s["gained"] += new
                st.s["fresh"] = list(new)
                st.part()
                tried += 1
                self.assertEqual(len(st.s["deck"]["main"]), 50)
                lost += any(i not in st.s["deck"]["main"] for i in [old] + new)
        self.assertGreater(tried, 20)
        self.assertEqual(lost, 0)

    def test_nobody_is_asked_before_somebody_comes_along(self):
        st = on_the_road("road", [])
        self.assertFalse(st.could_join())
        self.assertFalse(any("whose deck" in o["label"] for o in st.page()["opts"]))

    def test_a_chief_who_was_robbed_shares_nothing(self):
        st = on_the_road("road", ["ring"])
        st.s["met"]["ring"]["how"] = "toll"
        self.assertFalse(st.could_join())

    def test_peoples_with_no_ready_made_pair_are_not_offered(self):
        self.assertFalse(on_the_road("rust", ["road", "ring"]).could_join())
        self.assertFalse(on_the_road("road", ["rust", "choir", "glass"]).could_join())

    def test_all_ten_pairs_both_ways_make_a_legal_deck_that_plays(self):
        for a in PAIRABLE:
            for b in PAIRABLE:
                if a == b:
                    continue
                st = on_the_road(a, [b])
                pick(st, "whose deck")
                self.assertEqual(st.s["page"], "join")
                st.choose(0)
                d = st.s["deck"]
                self.assertEqual(sorted(d["factions"]), sorted([DECKS[a]["faction"], DECKS[b]["faction"]]))
                self.assertFalse(C.check_deck(d, CARDS))
                self.assertEqual(st.mine()["faction"], DECKS[a]["faction"])
                st.choose(0)
                self.assertEqual(st.s["page"], "road")
        st.choose(0)
        st.choose(0)
        t = st.deal()
        g = E.Game(t["you"], t["rival"], humans=(True, False), seed=t["seed"], cards=CARDS, factions=FAC, terms=t["terms"])
        for _ in range(400):
            if g.over or not g.pending:
                break
            g.answer(B.choose(g))
        self.assertTrue(g.turn > 2 or g.over)

    def test_won_cards_come_along_and_go_back(self):
        st = on_the_road("road", ["ring"])
        before = list(st.s["deck"]["main"])
        for n in range(3):
            st.draw_offer()
            st.s["page"] = "card"
            st.choose(0)
            st.choose(0)
        won = list(st.s["gained"])
        self.assertEqual(len(won), 3)
        own = list(st.s["deck"]["main"])
        self.assertNotEqual(own, before)
        st.s["page"] = "join"
        st.choose(0)
        d = st.s["deck"]
        self.assertFalse(C.check_deck(d, CARDS))
        for i in won:
            self.assertTrue(i in d["main"] or i in d["citadel"].values(), CARDS[i]["name"])
        # a card won while two peoples share a deck may be either's
        both = {tuple(c["factions"]) for c in st.pool()}
        self.assertEqual(both, {("Raiders",), ("Collectors",)})
        mine = next(c["id"] for c in st.pool() if c["factions"] == ["Raiders"] and own.count(c["id"]) == 0 and c["id"] not in st.mine()["citadel"].values())
        st.s.update(offer=[mine], page="card")
        st.choose(0)
        st.choose(0)
        st.s["page"] = "join"
        pick(st, "Your own people alone")
        self.assertNotIn("own", st.s)
        self.assertEqual(st.s["deck"]["main"].count(mine), 1)
        self.assertFalse(C.check_deck(st.s["deck"], CARDS))
        self.assertEqual(sum(1 for a, b in zip(own, st.s["deck"]["main"]) if a != b), 1)

    def test_going_back_to_the_road_changes_nothing(self):
        st = on_the_road("glow", ["hollow", "spire"])
        was = json.dumps(st.s["deck"])
        pick(st, "whose deck")
        self.assertEqual(len(st.page()["opts"]), 4)
        pick(st, "Go back")
        self.assertEqual((st.s["page"], json.dumps(st.s["deck"])), ("road", was))

    def test_a_kept_story_opens_with_the_joined_deck_and_an_older_one_without(self):
        st = on_the_road("ring", ["glow"])
        with tempfile.TemporaryDirectory() as d:
            old = os.environ.get("RADFALL_SAVES")
            real = S.path
            S.path = lambda n: os.path.join(d, n + ".json")
            try:
                self.assertTrue(st.save())
                self.assertNotIn("own", T.Story.kept(CARDS, FAC, DECKS).s)
                st.s["page"] = "join"
                st.choose(0)
                st.save()
                k = T.Story.kept(CARDS, FAC, DECKS)
                self.assertEqual(k.s["deck"], json.loads(json.dumps(st.s["deck"])))
                st.s["deck"]["main"][3] = "rf_gone_999"       # a newer card file without this card
                st.save()
                k = T.Story.kept(CARDS, FAC, DECKS)
                self.assertNotIn("own", k.s)
                self.assertFalse(C.check_deck(k.s["deck"], CARDS))
            finally:
                S.path = real


class EasyRival(unittest.TestCase):
    def test_even_an_easy_going_rival_leaves_the_rooted_alone(self):
        baton = next(c for c in CARDS.values() if c["name"] == "Stun Baton")
        hollow, road = DECKS["hollow"], DECKS["road"]
        seen = 0
        for seed in range(1, 40):
            g = E.Game(hollow, road, humans=(False, False), seed=seed, cards=CARDS, factions=FAC)
            g.brains = ("thick", "story")
            for _ in range(700):
                if g.over or g.pending is None:
                    break
                d = g.pending
                e = (d["options"][0].get("effect") or {}) if d["kind"] == "target" else {}
                if d["pid"] == 1 and e.get("do") in ("tapx", "bounce"):
                    free = [o for o in d["options"] if o["value"][0] == "perm" and g.perm(o["value"][1]).ctrl == 0 and not g.has(g.perm(o["value"][1]), "Rooted")]
                    x = g.perm(d["options"][B.choose(g)]["value"][1])
                    if free:
                        seen += 1
                        self.assertFalse(g.has(x, "Rooted"), "seed %d: %s" % (seed, d["prompt"]))
                g.answer(B.choose(g))
            if seen >= 3:
                break
        self.assertTrue(seen, "nobody opened a %s in all these games" % baton["name"])


class TheyWakeUp(unittest.TestCase):
    def deal(self, diff):
        st = signed(T.Story(CARDS, FAC, DECKS).begin("hollow", diff, "game", 5))
        st.choose(0)
        t = st.deal()
        return E.Game(t["you"], t["rival"], humans=(True, False), seed=t["seed"], difficulty=t["difficulty"], cards=CARDS, factions=FAC, terms=t["terms"])

    def play(self, g, rounds):
        while g.pending is not None and g.round_no() < rounds:
            d = g.pending
            g.p[0].life, g.p[0].rads, g.p[0].reck = 900, 0, 0     # somebody who can't lose while we count the rounds
            quiet = next((i for i, o in enumerate(d["options"]) if o["label"] in ("End the turn", "Nothing", "Nobody blocks it")), None)
            g.answer(B.choose(g) if d["pid"] == 1 or quiet is None else quiet)
        return g

    def test_the_first_chiefs_play_in_earnest_from_turn_ten(self):
        g = self.deal("thick")
        self.assertEqual(B.brain_of(g, 1), "story")
        g.p[0].life = 900
        self.play(g, 10)
        self.assertEqual(B.brain_of(g, 1), "story" if not any("seriously" in l for l in g.log) else "thick")
        self.play(g, 11)
        self.assertEqual(B.brain_of(g, 1), "thick")
        self.assertEqual(sum("you seriously from now on" in l for l in g.log), 1)

    def test_a_story_heavy_rival_stays_easy(self):
        g = self.deal("story")
        g.p[0].life = 900
        self.play(g, 12)
        self.assertEqual(B.brain_of(g, 1), "story")
        self.assertFalse(any("seriously" in l for l in g.log))

    def test_a_chapter_left_in_an_older_copy_still_opens(self):
        g = self.deal("thick")
        g.terms[1].pop("wakes")
        g.p[0].life = 900
        self.play(g, 12)
        self.assertEqual(B.brain_of(g, 1), "story")


class Pictures(unittest.TestCase):
    def test_a_pairs_chief_shows_both_people(self):
        import pygame
        from view import pictures as P
        pygame.init()
        for i, two in P.BOTH.items():
            self.assertIn(i, CARDS)
            for one in two:
                self.assertIn(one, CARDS)
                self.assertEqual(CARDS[one]["type"], "Legend")
                self.assertIn(CARDS[one]["factions"][0], CARDS[i]["factions"])
            names = CARDS[i]["name"].replace(",", "").replace("&", " ").split()
            for one in two:
                self.assertTrue(any(len(n) > 3 and n in CARDS[one]["name"] for n in names), (CARDS[i]["name"], CARDS[one]["name"]))
        im = P.side_by_side(CARDS["rf_pair_001"])
        self.assertEqual(im.get_size(), (P.W, P.H))
        self.assertIsNone(P.side_by_side(CARDS["rf_road_001"]))


class Keys(unittest.TestCase):
    def test_enter_lights_the_first_answer_before_the_first_card_and_takes_nothing(self):
        sys.path.insert(0, os.path.join(ROOT, "view"))
        import pygame
        import play as V
        app = V.App()
        app.ASK_GUARD_MS = 0                                 # no waiting here
        app.stage = "table"
        app.g = E.Game(DECKS["road"], DECKS["rust"], humans=(True, False), seed=3, cards=CARDS, factions=FAC)
        app.sit_down()
        while app.g.pending["pid"] != 0 or app.g.pending["kind"] not in ("yesno", "mulligan"):
            app.g.answer(B.choose(app.g))
        app.acting = False
        app.draw()
        n = len(app.g.answers)
        self.assertTrue(app.key_move(pygame.K_RETURN))
        self.assertEqual(len(app.g.answers), n)
        self.assertEqual(app.lit_action(), ("opt", 0))
        app.draw()
        self.assertTrue(app.key_move(pygame.K_RETURN))
        self.assertGreater(len(app.g.answers), n)


class Words(unittest.TestCase):
    def test_the_storys_cards_say_what_their_words_mean(self):
        src = open(os.path.join(ROOT, "view", "play.py"), encoding="utf-8").read()
        body = src[src.index("def draw_story"):src.index("def draw_company")]
        self.assertEqual(body.count("self.big_card("), body.count("notes=True"))


if __name__ == "__main__":
    unittest.main()

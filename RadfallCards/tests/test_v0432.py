"""0.4.32: Gandor's card file v0.4.11 and pair lists v0.4, a line at the table for Good company, and games left on the older cards."""
import json, os, random, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from radfall import bots as B, cards as C, engine as E, explain as X, saves as S, story as T
from test_v0417 import Table, named

CARDS = C.load_cards()
FAC = C.derive_factions(CARDS)
DECKS = C.load_decks(CARDS, FAC)


class TwoIcons(unittest.TestCase):
    def test_the_card_file(self):
        self.assertEqual(S.cards_stamp(), {"version": "0.4.11", "print": "2c4b9bc03a80"})
        self.assertIn("1 strike or less", named("The Last Gate-Captain")["show"])
        self.assertIn("At the start of your first Main step", named("The Auctioneer")["show"])

    def test_the_gate_captain_leaves_a_two_standing(self):
        t = Table(["The Last Gate-Captain"])
        t.guy("One", 1, 4, 1), t.guy("Two", 2, 1, 1)
        t.do("Cast The Last Gate-Captain").rest()
        self.assertFalse(t.has("One"))
        self.assertTrue(t.has("Two"))

    def test_the_auctioneer_turns_the_cards_after_the_draw_and_sells_theirs_for_anything(self):
        t = Table()
        t.put("The Auctioneer")
        theirs = next(c for c in CARDS.values() if c["kind"] == "Survivor" and c["factions"] == ["Raiders"] and C.mv(c) == 3)
        for x in [x for x in t.g.board if x.kind == "Site" and x.ctrl == 0]:
            if FAC["Raiders"]["basic"] == x.card["id"]:
                t.g.board.remove(x)                          # not one of ours makes what it asks for
        t.foe.deck.insert(0, theirs["id"])
        drawn, own = t.me.deck[0], t.me.deck[1]
        t.begin().rest()
        self.assertIn(drawn, t.me.hand)
        self.assertEqual([c for _, c in t.me.auction], [own, theirs["id"]])
        t.do(next(l for l in t.labels() if "Cast " + theirs["name"] in l)).rest()
        self.assertTrue(any(x.card["id"] == theirs["id"] and x.ctrl == 0 for x in t.g.board))

    def test_every_card_is_still_in_full(self):
        self.assertEqual([c["name"] for c in CARDS.values() for e in c["effects"] if e["do"] == "text" and not C.text_ok(c, " ".join(e["args"]))], [])


class ThePair(unittest.TestCase):
    def test_gandors_citadel_for_collectors_and_the_sealed(self):
        pairs = C.load_pairs(CARDS)
        self.assertEqual(len(pairs), 10)
        for p in pairs.values():
            self.assertFalse(C.check_deck(p, CARDS), p["name"])
        cit = {k: CARDS[i]["name"] for k, i in pairs["pair-ring+spire"]["citadel"].items() if i}
        self.assertEqual((cit["lieutenant"], cit["icon"]), ("Warden Brigg, Gate Sergeant", "The Last Gate-Captain"))
        self.assertIn("Idony's Lead Seal", cit.values())
        self.assertTrue(any("Spire Signet" in n for n in cit.values()))


class OlderCards(unittest.TestCase):
    """A game left on card file v0.4.10 or before is played out with the two Icons it was dealt."""

    def old_game(self, a="ring", b="spire", seed=3, moves=400):
        was = S.cards_before(CARDS)
        g = E.Game(DECKS[a], DECKS[b], names=("A", "B"), humans=(True, True), seed=seed, cards=was, factions=FAC)
        while g.pending is not None and len(g.answers) < moves:
            g.answer(B.choose(g))
        g.dealt_on = S.OLD_ICONS
        return g

    def test_only_two_cards_differ(self):
        was = S.cards_before(CARDS)
        self.assertEqual(sorted(CARDS[i]["name"] for i in CARDS if was[i] is not CARDS[i]), ["The Auctioneer", "The Last Gate-Captain"])
        self.assertIn("2 strike or less", was[named("The Last Gate-Captain")["id"]]["show"])

    def test_it_opens_goes_on_and_opens_again(self):
        met = 0
        for seed in range(12):
            g = self.old_game(seed=seed, moves=90)
            if g.pending is None:
                continue
            d = json.loads(json.dumps(S.record(g)))
            self.assertEqual(d["cards"]["print"], "0b08b764cef4")
            h, why = S.rebuild(d, CARDS, FAC)
            self.assertEqual(why, "")
            self.assertIn("2 strike or less", h.cards[named("The Last Gate-Captain")["id"]]["show"])
            for _ in range(60):
                if h.pending is not None:
                    h.answer(B.choose(h))
            if h.pending is None:
                continue
            met += 1
            back = S.back_to(h, len(h.answers) - 5, CARDS, FAC)
            self.assertEqual(S.record(back)["cards"]["print"], "0b08b764cef4")
            again, why = S.rebuild(json.loads(json.dumps(S.record(h))), CARDS, FAC)
            self.assertEqual(why, "")
            self.assertEqual(S.where_it_stands(again), S.where_it_stands(h))
        self.assertGreater(met, 3)

    def test_a_new_game_never_reads_them(self):
        g = E.Game(DECKS["ring"], DECKS["spire"], seed=1, cards=CARDS, factions=FAC)
        self.assertEqual(S.record(g)["cards"], S.cards_stamp())


class GoodCompany(unittest.TestCase):
    """Gandor, 12-23 09:22: one line at the table. Once a game, ready one of your spent survivors."""

    def table(self, stand=1):
        t = Table()
        t.g.terms = [{"stand": stand}, {}]
        t.tired, t.fresh = t.guy("Tired", 3, 3, 0), t.guy("Fresh", 1, 1, 0)
        t.tired.tapped = True
        return t

    def back(self, t):
        return [l for l in t.labels() if l.startswith("Get somebody back up")]

    def test_once_a_game_one_of_them_gets_back_up(self):
        t = self.table().rest()
        self.assertEqual(len(self.back(t)), 1)
        t.do(self.back(t)[0])
        self.assertEqual(t.g.pending["kind"], "stand")
        self.assertEqual([o.get("uid") for o in t.g.pending["options"]], [None, t.tired.uid])
        t.g.answer(1)
        self.assertFalse(t.tired.tapped)
        t.tired.tapped = True
        t.fresh.tapped = True
        self.assertEqual(self.back(t), [])
        self.assertIn("gets Tired back up", "\n".join(t.g.log[-3:]))

    def test_thinking_better_of_it_costs_nothing(self):
        t = self.table().rest()
        t.do(self.back(t)[0])
        t.g.answer(0)
        self.assertTrue(t.tired.tapped)
        self.assertEqual(len(self.back(t)), 1)

    def test_nobody_has_it_without_learning_it(self):
        self.assertEqual(self.back(self.table(0).rest()), [])

    def test_the_story_brings_it(self):
        st = T.Story(CARDS, FAC, DECKS).begin("ring", "thick", "own", 5)
        st.s["way"] = 0
        self.assertNotIn("stand", st.terms()[0])
        st.s["skills"] = ["company"]
        self.assertEqual(st.terms()[0]["stand"], 1)
        self.assertEqual(st.learned("road")["roll"], 2)
        self.assertIn("gets back up", st.known()[0]["does"])

    def test_a_bot_uses_it_after_its_fight_and_the_game_rebuilds(self):
        used = 0
        for seed in range(6):
            g = E.Game(DECKS["road"], DECKS["choir"], humans=(True, False), seed=seed, cards=CARDS, factions=FAC, terms=[{"stand": 1}, {}])
            while g.pending is not None:
                g.answer(B.choose(g))
            used += g.p[0].stood
            self.assertLessEqual(g.p[0].stood, 1)
            self.assertEqual(g.p[1].stood, 0)
        self.assertGreater(used, 2)


class OwnPeople(unittest.TestCase):
    """What each of the eight peoples teaches its own Chief."""

    def story(self, key, n=3):
        st = T.Story(CARDS, FAC, DECKS).begin(key, "thick", "own", 5)
        st.s.update(way=0, at=3, skills=["own"] * n)
        return st

    def table(self, key):
        t = Table()
        t.g.terms = [{k: v for k, v in self.story(key).terms()[0].items() if k == "once"}, {}]
        t.mine, t.theirs = t.guy("Mine", 2, 2, 0), t.guy("Theirs", 3, 3, 1)
        t.kit = t.put("Lead Apron", 1)
        t.g.turn_no += 2 * E.OWN_FROM
        return t

    def test_all_eight_have_three(self):
        own = T.load()["learn"]["own"]
        self.assertEqual(sorted(own), sorted(k for k in DECKS if "+" not in k and not k.startswith("my-")))
        names = [r["name"] for o in own.values() for r in o["ranks"]] + [r["name"] for tr in T.load()["learn"]["trades"] for r in tr["ranks"]]
        self.assertEqual(len(names), len(set(names)))
        for o in own.values():
            self.assertEqual(len(o["ranks"]), 3)
            for r in o["ranks"]:
                for w in (r["give"].get("once") or []) + (r["give"].get("opens") or []):
                    for e in w["do"]:
                        self.assertIn(e["do"], C.DO_WORDS)

    def test_the_page_offers_six_and_the_ready_page_says_where_the_button_is(self):
        st = self.story("spire", 1)
        st.s.update(page="learn", met={})
        opts = st.page()["opts"]
        self.assertEqual(len(opts), 6)
        self.assertEqual(opts[-1]["label"], "Papers, please (What the gate knows, 2 of 3)")
        st.s["page"] = "ready"
        self.assertNotIn("button", " ".join(st.page()["paras"]))
        st.s["skills"] = ["own", "own"]
        self.assertIn("has its button in your Main step", " ".join(st.page()["paras"]))

    def test_each_button_works_once(self):
        seen = 0
        for key in T.load()["learn"]["own"]:
            t = self.table(key)
            labs = [l for l in t.labels() if l.endswith("(once a game)")]
            for l in labs:
                t = self.table(key)
                t.me.rads, t.foe.rads = 4, 1
                before = (t.me.life, t.me.rads, t.foe.rads, t.foe.debt, t.me.shards, len(t.me.hand), len(t.g.board), t.kit.ctrl, t.kit.rust, t.theirs.damage, t.theirs.tapped, t.g.stats(t.mine))
                t.do(l).rest()
                after = (t.me.life, t.me.rads, t.foe.rads, t.foe.debt, t.me.shards, len(t.me.hand), len(t.g.board), t.kit.ctrl, t.kit.rust, t.theirs.damage, t.theirs.tapped, t.g.stats(t.mine))
                self.assertNotEqual(before, after, l)
                self.assertNotIn(l, t.labels())
                seen += 1
        self.assertEqual(seen, 16)                           # two each

    def test_there_is_no_button_before_round_three(self):
        t = self.table("road")
        self.assertGreaterEqual(t.g.round_no(), E.OWN_FROM)
        t.g.turn_no = 3
        self.assertEqual([l for l in t.labels() if l.endswith("(once a game)")], [])

    def test_no_button_with_nobody_to_use_it_on(self):
        for key, word in (("ring", "It fell off a cart"), ("rust", "Salt water"), ("spire", "Papers, please"), ("road", "Rake the roof")):
            t = self.table(key)
            self.assertTrue(any(l.startswith(word) for l in t.labels()))
            t.g.board.remove(t.kit)
            t.g.board.remove(t.theirs)
            self.assertFalse(any(l.startswith(word) for l in t.labels()), word)

    def test_what_is_there_when_a_game_starts(self):
        for key, name in (("hollow", "Sapling"), ("spire", "Recruit"), ("ring", "Scrap"), ("glow", "Glowmoth"), ("rust", "Scrap"), ("choir", "Chorister")):
            st = self.story(key, 1)
            d = st.deal()
            g = E.Game(d["you"], d["rival"], humans=(True, False), seed=4, cards=CARDS, factions=FAC, terms=d["terms"])
            while not g.turn_no:
                g.answer(B.choose(g))
            self.assertEqual([x.name for x in g.board if x.ctrl == 0 and x.kind != "Site"][:1], [name], key)
        st = self.story("road", 1)
        self.assertEqual(st.terms()[0]["rig"], 1)

    def test_a_whole_game_with_all_three_rebuilds(self):
        for key in ("spire", "choir", "ring"):
            d = self.story(key).deal()
            g = E.Game(d["you"], d["rival"], humans=(True, False), seed=9, cards=CARDS, factions=FAC, terms=json.loads(json.dumps(d["terms"])))
            while g.pending is not None:
                g.answer(B.choose(g))
            self.assertEqual(len(g.p[0].spent_own), len(set(g.p[0].spent_own)))
            back, why = S.rebuild(json.loads(json.dumps(S.record(g))), CARDS, FAC)
            self.assertEqual(why, "")


class PawnShop(unittest.TestCase):
    """0.4.32 by hand: Collectors sold every Relic they had, one a turn, for a card."""

    def test_a_relic_of_their_own_is_never_sold(self):
        sold = gave = 0
        for a, b, seed in (("ring", "road", 9003), ("road", "ring", 9010), ("ring", "spire", 9024), ("hollow", "ring", 9031), ("ring", "hollow", 9046), ("ring", "choir", 9051)):
            g = E.Game(DECKS[a], DECKS[b], names=(a, b), humans=(False, False), seed=seed, cards=CARDS, factions=FAC)
            g.brains = ("thick", "thick")
            while g.pending is not None:
                d, i = g.pending, B.choose(g)
                if d["kind"] == "give" and "give up which Gear" in d["prompt"]:
                    x = g.perm(d["options"][i]["value"])
                    gave += 1
                    sold += x.slot in ("relic1", "relic2") and x.owner == d["pid"] and not g.seized(x)
                g.answer(i)
        self.assertGreater(gave, 0)
        self.assertEqual(sold, 0)

    def test_the_other_side_s_relic_goes_before_anything_worn(self):
        t = Table()
        shop = t.put("Pawn Shop")
        worn = t.guy("Worn", 2, 2)
        mine, theirs = t.put("Combat Exosuit", 0, worn), t.put("Wenna's Pruning Hook", 0)
        theirs.slot, theirs.owner = "relic1", 1
        t.do("Use Pawn Shop")
        d = t.g.pending
        self.assertEqual(d["options"][B.choose(t.g)]["value"], theirs.uid)


if __name__ == "__main__":
    unittest.main()


class FreeRelic(unittest.TestCase):
    """By hand: Garrick went into a fight 4/3 and died, with his Cask Hook left in the Citadel. It costs nothing."""

    def notes(self, t, *send):
        return X.attack_notes(t.g, 0, [x.uid for x in send])

    def test_the_list_of_attackers_names_it_until_somebody_carries_it(self):
        t = Table()
        chief = t.put("Garrick Salt, Old Drover")
        t.me.cit = {"chief": {"id": chief.card["id"], "state": "play"}, "relic1": {"id": named("Garrick's Cask Hook")["id"], "state": "zone"}}
        chief.slot = "chief"
        self.assertEqual(self.notes(t, chief)[0], "Garrick's Cask Hook is free, and nobody carries it yet.")
        self.assertFalse(any("nobody carries it" in l for l in self.notes(t)))      # nobody picked: nothing to say yet
        t.me.cit["relic1"]["state"] = "play"
        self.assertFalse(any("nobody carries it" in l for l in self.notes(t, chief)))

    def test_nobody_to_carry_it_nothing_said(self):
        t = Table()
        one = t.guy("One", 2, 2)
        t.me.cit = {"relic1": {"id": named("Garrick's Cask Hook")["id"], "state": "zone"}}
        self.assertEqual(X.free_relic(t.g, 0), "")
        self.assertFalse(any("nobody carries it" in l for l in self.notes(t, one)))

"""0.4.31: what a game by hand on the middle setting showed (Duet)."""
import os, sys, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
from radfall import cards as C, engine as E, bots as B, explain as X, story as T  # noqa: E402
from test_v0415 import window  # noqa: E402
from test_v0417 import Table  # noqa: E402
from test_v0423 import walk  # noqa: E402

CARDS = C.load_cards()
FAC = C.derive_factions(CARDS)
DECKS = {k: v for k, v in C.load_decks(CARDS, FAC).items() if not k.startswith("my-")}


def deal(a, b, seed, brains=("thick", "thick")):
    g = E.Game(DECKS[a], DECKS[b], names=(DECKS[a]["faction"], DECKS[b]["faction"]), humans=(False, False), seed=seed, cards=CARDS, factions=FAC)
    g.brains = brains
    return g


class ByHand(unittest.TestCase):
    def test_vesper_is_not_spent_on_a_look_at_your_hand(self):
        """She was, every turn, and stood in nobody's way."""
        could = 0
        for seed in (1, 2, 3):
            g = deal("rust", "glass", seed)
            while g.pending is not None and g.round_no() < 9:
                i, d = B.choose(g), g.pending
                if d["kind"] == "main" and d["pid"] == 1:
                    looks = [n for n, o in enumerate(d["options"]) if o["label"].startswith("Use Vesper")]
                    could += bool(looks)
                    self.assertNotIn(i, looks)
                g.answer(i)
            self.assertFalse([l for l in g.log if "uses Vesper" in l])
        self.assertGreater(could, 3)

    def test_the_list_says_whose_billboard(self):
        """Miri moved a Rust counter "from Old Billboard to Old Billboard"."""
        for seed in range(1, 12):
            g = deal("rust", "glass", seed)
            while g.pending is not None and g.round_no() < 9:
                d = g.pending
                use = next((i for i, o in enumerate(d["options"]) if o["label"].startswith("Use Scale-Scraper Miri")), None) if d["kind"] == "main" and d["pid"] == 0 else None
                both = [x for x in g.board if x.name == "Old Billboard"]
                if use is None or len(both) < 2 or not any(x.rust for x in both if x.ctrl == 1):
                    g.answer(B.choose(g))
                    continue
                pick = lambda who: next(i for i, o in enumerate(g.pending["options"]) if o["label"].startswith("Old Billboard") and who in o["label"])
                g.answer(use)
                g.answer(pick("(The Lens)"))
                g.answer(pick("(The Rusted)"))
                self.assertIn("moves a Rust counter from Old Billboard of The Lens to Old Billboard of The Rusted", "\n".join(g.log[-3:]))
                return
        self.fail("no such table in these deals")


class Pairs(unittest.TestCase):
    def test_gandors_list(self):
        """v0.2: The Last Gate-Captain is the Icon of Collectors & The Sealed, and nothing else moved."""
        pairs = C.load_pairs(CARDS)
        self.assertEqual(len(pairs), 10)
        d = pairs["pair-ring+spire"]
        self.assertEqual(CARDS[d["citadel"]["icon"]]["name"], "The Last Gate-Captain")
        for p in pairs.values():
            self.assertFalse(C.check_deck(p, CARDS), p["name"])


class Guard(unittest.TestCase):
    def test_the_master_puts_a_small_body_before_a_thief(self):
        """The Lens let the Steward by twice, with seventeen people idle, and Tallow's Pry Bar took two of its Relics."""
        for brain, gear, want in (("master", True, 1), ("thick", True, 0), ("master", False, 0)):
            t = Table()
            g = t.g
            g.brains = ("thick", brain)
            a = t.guy("Steward", 1, 7)
            if gear:
                t.put("Tallow's Pry Bar", on=a)
            relic = t.put("Golden Contract", 1)
            relic.slot = "relic1"
            small = t.guy("Sweeper", 1, 1, 1)
            a.attacking = True
            d = {"pid": 1, "kind": "block", "multi": False, "options": [{"label": "Nobody blocks it", "value": None, "attacker": a.uid}, {"label": "Block with Sweeper", "value": small.uid, "attacker": a.uid}]}
            self.assertEqual(B._plan_block(g, 1, d), want, (brain, gear))


class Fallen(unittest.TestCase):
    def test_a_dead_warden_is_not_still_wanted(self):
        """Ledger Moss was in the discard pile, and the line went on asking for "your Warden"."""
        g = deal("ring", "glass", 3)
        me = g.p[0]
        cid = me.cit["warden"]["id"]
        x = g.enter(CARDS[cid], 0, slot="warden")
        me.cit["warden"]["state"] = "play"
        self.assertFalse([w for w in X.citadel_missing(g, 0) if "Warden" in w])
        g.leave(x)
        self.assertIn("your Warden, lost for good", X.citadel_missing(g, 0))
        self.assertEqual(B._near_whole(g, 0), 0)


class Asks(unittest.TestCase):
    def test_a_purge_with_nothing_of_yours_to_clean_asks_nothing(self):
        for mine, theirs, ways, asked in ((0, 3, 30, False), (2, 3, 30, True), (0, 3, 29, True), (2, 0, 30, False)):
            t = Table()
            g = t.g
            g.ways, t.me.rads, t.foe.rads = ways, mine, theirs
            run = g._effect({"on": "cast", "do": "purge", "args": ["2"]}, 0, None, {"name": "A sponge"}, {})
            try:
                next(run)
                got = True
            except StopIteration:
                got = False
            self.assertEqual(got, asked, (mine, theirs, ways))


class Lead(unittest.TestCase):
    def test_the_clan_banner_lifts_no_empty_rig(self):
        """My Handcart read 4/3 with nobody on it while Wenna & Garrick attacked."""
        t = Table()
        boss, cart, man = t.put("Compost Turner"), t.put("Handcart"), t.put("Hollow Goatherd")
        t.put("Malcolm Clan Banner", on=boss)
        before = [t.g.stats(x)[0] for x in (cart, man)]
        boss.attacking = True
        self.assertEqual([t.g.stats(x)[0] for x in (cart, man)], [before[0], before[1] + 1])
        cart.crewed = True
        self.assertEqual(t.g.stats(cart)[0], before[0] + 1)


class Baton(unittest.TestCase):
    def test_a_lent_refrain_says_that_an_outpost_cannot_take_it(self):
        t = Table(hand=("Old Billboard", "Copper-Bell Choir"))
        nell = t.put("Cantor Nell of the Relay")
        t.put("Nell's Copper Baton", on=nell)
        t.do("Use Nell's Copper Baton", "Cast Old Billboard")
        self.assertIn("No Refrain takes hold on Old Billboard.", " ".join(X.words(l) if hasattr(X, "words") else l.replace("Echo", "Refrain") for l in t.g.log[-6:]))
        self.assertIn("card", t.me.echo_next)


class Auction(unittest.TestCase):
    def test_the_new_words_turn_the_cards_after_the_draw_and_sell_theirs_for_anything(self):
        """Gandor, 12-23 07:08: words to be counted. The engine reads them whether or not the card file has them yet."""
        say = ("Reveal the top card of each player's deck. You may cast one of them this turn, paying {2} more. "
               "The other player's card may be paid for with any resource.")
        t = Table()
        icon = t.put("The Auctioneer")
        icon.card = dict(icon.card, effects=[{"on": "main", "do": "text", "args": say.split(" ")}])
        theirs = next(c for c in CARDS.values() if c["kind"] == "Survivor" and c["factions"] == ["Raiders"] and C.mv(c) == 3)
        for x in [x for x in t.g.board if x.kind == "Site" and x.ctrl == 0]:
            if FAC["Raiders"]["basic"] == x.card["id"]:
                t.g.board.remove(x)                          # not one of ours makes what it asks for
        t.foe.deck.insert(0, theirs["id"])
        drawn, own = t.me.deck[0], t.me.deck[1]
        t.begin().rest()
        self.assertIn(drawn, t.me.hand)
        self.assertEqual([c for _, c in t.me.auction], [own, theirs["id"]])
        lab = next(l for l in t.labels() if "Cast " + theirs["name"] in l)
        spent = lambda: sum(1 for x in t.g.board if x.kind == "Site" and x.ctrl == 0 and x.tapped)
        was = spent()
        t.do(lab).rest()
        self.assertEqual(spent() - was, 5)
        self.assertTrue(any(x.card["id"] == theirs["id"] and x.ctrl == 0 for x in t.g.board))


class OnTheRoad(unittest.TestCase):
    def test_the_roll_says_what_helped(self):
        for skills, line in (([], "You need 11 or more on a d20. Roll yours, and pick what it shows."),
                             (["company"], "You need 9 or more on a d20. For most people it's 11: the rest is \"A name for fairness\". Roll yours, and pick what it shows.")):
            st = T.Story(CARDS, FAC, DECKS).begin("ring", "thick", "own", 5)
            st.s.update(at=1, skills=skills, page="roll", errand=["job", 0], doing=1)
            while not st.errand()["do"][st.s["doing"]].get("roll"):
                st.s["errand"][1] += 1
            self.assertIn(line, st.page()["paras"])


class TheForm(unittest.TestCase):
    """Who you were before: three questions, a d6 each, rolled or picked."""

    def story(self, did=0, coat=0, owe=0, dice="own", seed=5):
        st = T.Story(CARDS, FAC, DECKS).begin("ring", "thick", dice, seed)
        for i in (0, did, coat, owe):
            st.choose(i)
        return st

    def at_roll(self, st, about):
        """On the page of an errand whose d20 is about this."""
        e, i = next((e, i) for e in range(len(st.book["jobs"])) for i, o in enumerate(st.book["jobs"][e]["do"]) if o.get("roll") == about)
        st.s.update(at=1, page="roll", errand=["job", e], doing=i, todo=[])
        return st

    def test_it_can_be_torn_up_and_signed(self):
        st = self.story(1, 2, 3)
        self.assertEqual((st.s["page"], len(st.page()["opts"]), st.s["days"], st.s["bag"]), ("form", 2, 27, {}))
        st.choose(1)
        self.assertEqual((st.s["page"], st.s["form"]), ("form", {}))
        for i in (5, 2, 0, 0):
            st.choose(i)
        self.assertEqual((st.s["page"], st.s["days"], len(st.s["log"])), ("scene", 26, 3))      # two days to the first Chief, and one more from the watch

    def test_the_game_rolls_only_where_the_game_rolls_the_dice(self):
        for dice, n in (("own", 6), ("game", 7)):
            st = T.Story(CARDS, FAC, DECKS).begin("ring", "thick", dice, 5)
            st.choose(0)
            self.assertEqual(len(st.page()["opts"]), n)
        got = set()
        for seed in range(60):
            st = self.story(6, 6, 6, "game", seed)
            f = st.s["form"]
            got |= {(k, f[k]) for k in ("did", "coat", "owe")}
            self.assertIn("You rolled a %d. You owe " % (f["owe"] + 1), st.page()["paras"][0])
        self.assertEqual(len(got), 18)

    def test_what_you_did_helps_with_what_it_was_about(self):
        for i, w in enumerate(T.load()["form"]["asks"][0]["ways"]):
            for about in ("hands", "heart", "wits"):
                st = self.at_roll(self.story(i), about)
                self.assertEqual(st.need, 11 - w["knack"].get(about, 0))
                self.assertEqual(w["short"] in st.page()["paras"][1], about in w["knack"])
                st.s["page"] = "errand"
                self.assertIn("Roll %d or more" % (11 - w["knack"].get(about, 0)), " ".join(o["sub"] for o in st.page()["opts"]))

    def test_every_roll_in_the_book_is_about_something(self):
        b = T.load()
        about = [o["roll"] for e in list(b["sides"].values()) + b["jobs"] for o in e["do"] if o.get("roll")]
        self.assertEqual((len(about), set(about)), (13, set(b["form"]["about"])))

    def test_the_foot_gives_one_more_roll_and_only_one(self):
        st = self.at_roll(self.story(coat=3), "heart")
        st.choose(0)
        self.assertEqual(st.s["page"], "again")
        st.choose(0)
        self.assertEqual(st.s["page"], "roll")
        st.choose(0)
        self.assertEqual((st.s["page"], st.page()["paras"][0]), ("said", "You rolled 1."))
        st = self.at_roll(self.story(coat=3), "heart")                                          # left in the coat: it is still there
        st.choose(4)
        st.choose(1)
        self.assertEqual((st.s["page"], st.page()["paras"][0], st.coat("reroll")), ("said", "You rolled 5.", 1))

    def test_the_map_the_letter_the_key_and_the_tin(self):
        st = self.story(coat=4)
        st.draw_offer()
        self.assertEqual(len(st.s["offer"]), 4)
        st.draw_offer()
        self.assertEqual(len(st.s["offer"]), 3)
        st = self.story(coat=5)
        st.choose(0)
        for cost in (0, 1):
            st.finished(False, 5)
            days = st.s["days"]
            self.assertIn("no day" if not cost else "costs a day", st.page()["opts"][0]["sub"])
            st.choose(0)
            self.assertEqual(st.s["days"], days - cost)
        for coat, more in ((0, {"keys": 1}), (1, {"life": 3})):
            st = self.story(coat=coat)
            st.choose(0)
            self.assertEqual(st.s["bag"], more)

    def test_what_you_owe_comes_along_to_the_last_page(self):
        for i, w in enumerate(T.load()["form"]["asks"][2]["ways"]):
            st = self.story(owe=i, dice="game")
            seen = walk(st, lambda st, p, ok: ok[0])
            pages = [(k, p["paras"]) for k, p in seen]
            self.assertEqual([k for k, q in pages if w["mid"] in q], ["road"])
            self.assertEqual([k for k, q in pages if w["end"] in q], ["end"])

    def test_a_story_from_before_there_was_a_form_goes_on_without_one(self):
        st = self.story()
        del st.s["form"]
        seen = walk(st if st.s.update(page="scene") is None else st, lambda st, p, ok: ok[0])
        self.assertEqual(seen[-1][0], "after")


class TheWindow(unittest.TestCase):
    def test_a_block_can_be_chosen_again(self):
        """One wrong press lost me Ledger Moss."""
        out = window("""
app.click(('first',))
again=asked=0
for _ in range(1500):
    d=app.g.pending
    if d is None or app.g.over or again>5: break
    if d['kind']!='block' or d['pid']!=0:
        app.g.answer(B.choose(app.g)); continue
    n=len(app.g.answers); label=[o['label'] for o in d['options']]; life=app.g.p[0].life
    app.click(('opt',1)); asked+=1
    now=app.g.pending
    mine=now is not None and now['pid']==0 and now['kind'] in ('block','respond') and len(app.g.answers)==n+1
    way=app.can_go_back()
    assert way in (None,'Back to your last block','Take the card back'), way
    if way=='Back to your last block':
        assert mine; again+=1
        app.zones=[];app.draw(); assert any(a==('back',) for r,a in app.zones)
        app.click(('back',))
        assert len(app.g.answers)==n and app.g.pending['kind']=='block' and [o['label'] for o in app.g.pending['options']]==label and app.g.p[0].life==life
        app.click(('opt',0))
print('again',again,'of',asked)
""")
        self.assertRegex(str(out), r"again [1-9]")

    def test_the_story_so_far_keeps_who_you_are_on_top(self):
        out = window("""
from radfall import story as T
st=T.Story(app.cards,app.fac,app.decks).begin('ring','thick','own',5)
for i in (0,2,3,5,0): st.choose(i)
st.s['log']+=['Line %d.'%i for i in range(60)]
app.story=st; app.stage='story'; app.recap=True; said=[]; was=app.text
app.text=lambda t,*a,**k:(said.append(t),was(t,*a,**k))[1]
app.draw_story_log()
print(any('sat with the sick' in t for t in said), 'Line 59.' in said, 'Line 20.' in said, len([t for t in said if t.startswith('Line')]))
""")
        self.assertRegex(str(out), r"True True False (1[5-9]|2[01])")

    def test_a_broken_citadel_does_not_read_as_standing(self):
        """I burned Sola's Burning Lens, and the bar still said CITADEL STANDING."""
        out = window("""
app.click(('first',)); pl=app.g.p[1]; said=[]
for whole,stood in ((0,0),(1,0),(1,1),(0,1)):
    pl.complete,pl.standing=bool(whole),bool(stood); said.append(app.stand_word(pl)); app.zones=[]; app.draw()
print(said)
""")
        self.assertIn("['', 'COMPLETE', 'STANDING', 'BROKEN']", str(out))


if __name__ == "__main__":
    unittest.main()

"""0.4.25: Overload says what each X would do, and can be taken back while X is not named."""
import json
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_v0415 import B, C, CARDS, DECKS, E, FAC, S, X, window
from test_v0417 import Table, named


class HowMuchIsX(unittest.TestCase):
    def ask(self, t):
        t.do("Cast Overload")
        self.assertEqual(t.g.pending["kind"], "x")
        return {o["value"]: X.x_words(t.g, 0, o["value"]) for o in t.g.pending["options"]}

    def test_the_line_says_who_falls_and_where_it_leaves_you(self):
        t = Table(["Overload"])
        t.guy("Mine", 2, 2)
        t.guy("Small", 2, 2, 1)
        t.guy("Large", 4, 4, 1)
        said = self.ask(t)
        self.assertEqual(said[0], "nobody falls. You: 30 Life, 0 Rads. They: 30 Life")
        self.assertEqual(said[2], "1 of theirs falls and 1 of yours falls. You: 28 Life, 2 Rads. They: 28 Life")
        self.assertEqual(said[4], "2 of theirs fall and 1 of yours falls. You: 26 Life, 4 Rads. They: 26 Life")
        self.assertTrue(said[10].endswith("You lose, at 10 Rads"), said[10])

    def test_it_says_when_x_ends_the_game(self):
        t = Table(["Overload"])
        t.foe.life = 3
        said = self.ask(t)
        self.assertTrue(said[2].endswith("They: 1 Life"))
        self.assertTrue(said[3].endswith("It wins you the game"))
        self.assertIn("it's a draw", said[10])
        t.do("X is 3")
        self.assertEqual(t.g.over["winner"], 0)

    def test_what_it_says_is_what_happens(self):
        r = random.Random(425)
        for k in range(150):
            t = Table(["Overload"], seed=k)
            t.me.life, t.foe.life, t.me.rads = r.randint(1, 12), r.randint(1, 12), r.randint(0, 6)
            t.me.rad_ward = r.choice((0, 0, 1))
            for i in range(r.randint(0, 7)):
                who = t.guy("G%d" % i, r.randint(0, 4), r.randint(1, 6), i % 2, *r.choice(((), (), ("Hardened 1",), ("Rooted",), ("Hardened 2",))))
                who.damage = r.choice((0, 0, r.randint(0, t.g.stats(who)[1] - 1)))
                if r.random() < .25:
                    t.put(r.choice(("Lead Apron", "Filter Mask", "Rad-Suit")), i % 2, who)
            here = {x.uid: x.ctrl for x in t.g.board if t.g.is_surv(x)}
            said, n = self.ask(t), r.randint(0, 11)
            t.do("X is %d" % n)
            while t.g.pending and t.g.pending["kind"] != "main":
                t.g.answer(0)
            g, line = t.g, said[n]
            left = {x.uid for x in g.board}
            gone = [c for u, c in here.items() if u not in left]
            for whose, c in (("theirs", 1), ("yours", 0)):
                m = gone.count(c)
                self.assertEqual("%d of %s" % (m, whose) in line, bool(m), (k, n, line, gone))
            end = "draw" if g.over and g.over["winner"] is None else "wins you" if g.over and g.over["winner"] == 0 else "You lose" if g.over else "You: %d Life, %d Rad" % (t.me.life, t.me.rads)
            self.assertIn(end, line, (k, n, g.over))


class ACardThatLosesYouTheGame(unittest.TestCase):
    """By hand, 0.4.25: a Glow 4 with 6 Rads on me was offered, and the end-of-turn line even advised it."""

    def opt(self, t):
        t.labels()
        return next(o for o in t.g.pending["options"] if o["label"].startswith("Cast Glow Leviathan"))

    def test_it_says_so_only_when_it_is_true(self):
        for rads, gear, bad in ((5, None, False), (6, None, True), (6, "Lead Apron", False), (7, "Lead Apron", True)):
            t = Table(["Glow Leviathan"])
            who = t.guy("Mine", 2, 2)
            if gear:
                t.put(gear, 0, who)
            t.me.rads = rads
            said = X.ends_you(t.g, 0, self.opt(t))
            self.assertEqual(bool(said), bad, (rads, gear, said))
            t.do("Cast Glow Leviathan")
            while t.g.pending and t.g.pending["kind"] != "main":
                t.g.answer(0)
            self.assertEqual(bool(t.g.over), bad, (rads, gear))

    def test_the_reminder_does_not_advise_it(self):
        t = Table(["Glow Leviathan"])
        t.labels()
        t.me.rads = 5
        self.assertIn("Glow Leviathan", X.left_undone(t.g, 0))
        t.me.rads = 6
        self.assertNotIn("Glow Leviathan", X.left_undone(t.g, 0))


class ShotsBeforeBlocks(unittest.TestCase):
    """By hand, 0.4.25: an 8/8 Chief attacked, was hit for 2 and 2, met a 5/4 and fell. The Stockpile shut with nobody saying so."""

    def table(self, guard, *words):
        t = Table()
        me = t.guy("Bull", 4, guard, 0, *words)
        t.put("Security Turret", 1)
        t.put("Sola's Burning Lens", 1, t.guy("Holder", 1, 1, 1))
        t.guy("Wall", 5, 4, 1)
        return t, me

    def test_the_line_counts_what_is_ready(self):
        t, me = self.table(8)
        said = " ".join(X.attack_notes(t.g, 0, [me.uid]))
        self.assertIn("Before blocks they can hit an attacker for 4: Security Turret and Sola's Burning Lens. Bull could fall to that and a block.", said)
        t, me = self.table(10)
        self.assertNotIn("could fall to that", " ".join(X.attack_notes(t.g, 0, [me.uid])))
        t, me = self.table(9, "Hardened 1")
        self.assertNotIn("could fall to that", " ".join(X.attack_notes(t.g, 0, [me.uid])))
        self.assertEqual((me.damage, me.hard_used), (0, 0))
        for x in t.g.board:
            if x.name in ("Security Turret", "Sola's Burning Lens"):
                x.tapped = True
        self.assertNotIn("Before blocks", " ".join(X.attack_notes(t.g, 0, [me.uid])))

    def test_a_shut_stockpile_is_said(self):
        t = Table()
        g = t.g
        g.turn_no = 11
        chief = g.enter(CARDS[g.p[0].deckinfo["citadel"]["chief"]], 0)
        chief.slot, chief.owner = "chief", 0
        g.p[0].cit = {"chief": {"id": chief.card["id"], "state": "play"}}
        g.p[0].vault = [{"id": named("Old-World Medkit")["id"], "used": False}]
        self.assertEqual(g.stockpile_shut(0), "")
        g.leave(chief)
        self.assertIn("Stockpile is shut until a Chief is in play", g.log[-1])


class TheWayBack(unittest.TestCase):
    def test_overload_can_be_taken_back_until_x_is_named(self):
        out = window('''
import copy
deck=copy.deepcopy(app.decks["glow"])                # no ready-made deck holds it: one built in the deck builder does
seen,out=set(),[]
for c in deck["main"]:
    if app.cards[c]["kind"]!="Site" and c not in seen: seen.add(c)
hold=sorted(seen)[:12]
deck["main"]=["rf_glow_051" if c in hold else c for c in deck["main"]]
app.decks["glow"]=deck
app.pick={"diff":"thick","dice":"system","you":"glow","rival":ks[1]}
app.start(); n=0
def mine(kind): return app.g.pending and app.curtain is None and not app.acting and app.g.pending["kind"]==kind and app.g.pending["pid"]==0
def rows(): app.zones=[]; app.draw(); return [a for r,a in app.zones if a[0]=="back"]
def cast(): return next((i for i,o in enumerate(app.g.pending["options"]) if o["label"].startswith("Cast Overload")),None)
while n<4000 and not (mine("main") and cast() is not None and len(app.g.sources(0))>=4): n+=1; go(1)
g=app.g; was=S.where_it_stands(g); hand=list(g.p[0].hand); k=len(g.answers)
app.click(("opt",cast()))
assert mine("x"), app.g.pending["kind"]
assert rows(), "no way back"
app.click(("back",))
assert mine("main") and len(app.g.answers)==k and app.g.p[0].hand==hand and S.where_it_stands(app.g)==was
app.click(("opt",cast())); app.click(("opt",1))
assert not rows(), "X is named and paid: it stands"
print("fine", n)
''')
        self.assertIn("fine", out)


class TwoTogether(unittest.TestCase):
    """Rules, section 4: a pair is two factions working together. Thirty cards, ten of them Chiefs, and until 0.4.25 no screen could put them in a deck."""
    PAIRS = C.load_pairs(CARDS)

    def test_there_are_ten_and_each_is_legal_and_led_by_its_own_chief(self):
        self.assertEqual(len(self.PAIRS), 10)
        for k, d in self.PAIRS.items():
            self.assertEqual(C.check_deck(d, CARDS), [], k)
            self.assertEqual(sorted(CARDS[d["citadel"]["chief"]]["factions"]), sorted(d["factions"]), k)
            own = {i for i in d["main"] if sorted(CARDS[i]["factions"]) == sorted(d["factions"])}
            self.assertEqual(len(own), 2, k)
            self.assertEqual(len(set(d["vault_chosen"])), 2, k)
        self.assertEqual(sorted(x for d in self.PAIRS.values() for x in d["factions"]).count("Raiders"), 4)

    def test_the_eight_are_still_the_eight(self):
        self.assertEqual(len([k for k in DECKS if not k.startswith("my-")]), 8)
        self.assertEqual(C.partners(CARDS, "Weirborn"), ["Collectors", "Raiders", "The Changed", "The Sealed"])
        self.assertEqual(C.partners(CARDS, "The Lens"), [])

    def test_a_pair_plays_to_the_end_and_a_kept_game_opens(self):
        for n, (a, b) in enumerate((("pair-road+hollow", "pair-glow+spire"), ("pair-ring+road", "choir"))):
            x, y = self.PAIRS[a], self.PAIRS.get(b) or DECKS[b]
            g = E.Game(x, y, names=(C.deck_name(x), C.deck_name(y)), humans=(True, False), seed=40 + n, cards=CARDS, factions=FAC)
            for _ in range(90):
                g.answer(B.choose(g))
            again, why = S.rebuild(json.loads(json.dumps(S.record(g))), CARDS, FAC)
            self.assertFalse(why)
            self.assertEqual(S.where_it_stands(again), S.where_it_stands(g))
            while g.pending is not None:
                g.answer(B.choose(g))
            self.assertTrue(g.over)
            self.assertNotIn(" casts ", " ".join(l for l in g.log if l.startswith(C.deck_name(x))))      # two factions are many people: they cast

    def test_a_list_that_names_a_card_that_is_gone_is_left_out(self):
        import tempfile
        was, C.DATA = C.DATA, tempfile.mkdtemp()
        try:
            os.makedirs(os.path.join(C.DATA, "pairs"))
            with open(os.path.join(C.DATA, "pairs", "x.json"), "w") as f:
                f.write('{"decks": [{"faction": "Raiders", "factions": ["Raiders", "Weirborn"], "citadel": {"chief": "Nobody"}, "main": []}]}')
            said = []
            self.assertEqual(C.load_pairs(CARDS, said), {})
            self.assertEqual(len(said), 1)
        finally:
            C.DATA = was


class InTheWindow(unittest.TestCase):
    def test_the_welcome_and_the_builder(self):
        out = window('''
import tempfile, shutil, json
from radfall import cards as C
data=tempfile.mkdtemp(); shutil.copytree(os.path.join(C.DATA,"decks"),os.path.join(data,"decks")); shutil.copytree(os.path.join(C.DATA,"pairs"),os.path.join(data,"pairs"))
def zones(k): app.zones=[]; app.draw(); return [a for r,a in app.zones if a[0]==k]
app.click(("pick","diff","thick")); app.click(("pick","dice","game"))
assert len([a for a in zones("pick") if a[1]=="you"])==8
app.click(("side","you",True)); assert len([a for a in zones("pick") if a[1]=="you"])==10
app.click(("pick","you","pair-road+hollow")); assert len([a for a in zones("pick") if a[1]=="rival"])==8
app.click(("side","you",False)); assert app.pick["you"] is None
app.click(("side","you",True)); app.click(("pick","you","pair-road+hollow"))
app.click(("what","story")); assert app.pick["you"] is None and not zones("side")
app.click(("what","one")); app.click(("pick","you","pair-road+hollow"))
app.click(("builder",)); b=app.b
assert b["factions"]==["Raiders","Weirborn"] and not app.builder_problems(), app.builder_problems()
names={c["name"] for c in app.builder_pool()}
assert "Cistern Convoy" in names and "Handcart Runner" in names and "Ditch Warden" in names and "Green Rot" not in names
app.click(("b_slot","vault1")); pool=app.builder_pool(); assert pool and all(c["vault"] for c in pool)
other=b["deck"]["vault_chosen"][1]; app.click(("b_card",other)); assert b["note"] and b["slot"]=="vault1"
pick=next(c["id"] for c in pool if c["id"] not in b["deck"]["vault_chosen"]); app.click(("b_card",pick)); assert b["deck"]["vault_chosen"]==[pick,other]
b["deck"]["main"]=b["deck"]["main"][:40]; app.click(("b_fill",)); assert len(b["deck"]["main"])==50 and not app.builder_problems()
C.DATA=data; app.click(("b_save",)); assert b["note"].startswith("Saved"), b["note"]
again=C.load_decks(app.cards,app.fac); mine=again["my-road+hollow"]
assert mine["vault_chosen"]==[pick,other] and mine["factions"]==["Raiders","Weirborn"] and len(again)==9
app.click(("b_partner",None)); assert app.b["factions"]==["Raiders"] and app.b["deck"]["citadel"]["chief"]!=b["deck"]["citadel"]["chief"]
app.click(("b_faction","The Lens")); assert not zones("b_partner")
app.click(("b_back",)); assert len([a for a in zones("pick") if a[1]=="you"])==11
app.click(("pick","you","my-road+hollow")); app.click(("side","rival",True)); app.click(("pick","rival","pair-ring+spire")); app.click(("start",))
assert [p.name for p in app.g.p]==["Raiders & Weirborn","Collectors & The Sealed"], [p.name for p in app.g.p]
ov=next(c for c in app.cards.values() if c["name"]=="Overload"); assert app.short_cost(ov).startswith("X + "), app.short_cost(ov)
for _ in range(60): go(1); app.draw()
assert pick in [v["id"] for v in app.g.p[0].vault]
print("fine")
''')
        self.assertIn("fine", out)

    def test_many_decks_of_your_own_all_have_a_place(self):
        out = window('''
import copy
from radfall import cards as C
def zones(k,slot="you"): app.zones=[]; app.draw(); return [(r,a) for r,a in app.zones if a[0]==k and a[1]==slot]
app.click(("pick","diff","thick")); app.click(("pick","dice","game")); app.click(("side","you",True))
for n in (3,5,9,30):
    for i in range(n):
        d=copy.deepcopy(app.pairs["pair-road+hollow"]); app.decks["my-road+x%d"%i]=dict(d,key="my-road+x%d"%i)
    seen=set()
    for turn in range(5):
        z=zones("pick"); rs=[r for r,a in z]+[r for r,a in zones("more")]
        assert all(not a.colliderect(b) for i,a in enumerate(rs) for b in rs[:i]) and all(r.right<=1212 and r.bottom<494 for r in rs), (n,rs)
        seen|={a[2] for r,a in z}
        if zones("more"): app.click(("more","you"))
    assert len(seen)==10+n,(n,len(seen))
    assert bool(zones("more"))==(n>5)
print("fine")
''')
        self.assertIn("fine", out)

    def test_the_window_asks_before_a_card_that_loses_you_the_game(self):
        out = window('''
import copy
from radfall import explain as X
lev=next(c["id"] for c in app.cards.values() if c["name"]=="Glow Leviathan")
app.click(("pick","diff","thick")); app.click(("pick","dice","game")); app.click(("pick","you","glow")); app.click(("pick","rival","road")); app.click(("start",))
for _ in range(4000):
    g=app.g
    if g.over: break
    d=g.pending
    if d["pid"]==0 and d["kind"]=="main":
        i=next((i for i,o in enumerate(d["options"]) if o.get("tag")=="cast" and C.self_rads(o["card"])[0]),None) if hasattr(app,"cards") else None
        if i is not None:
            g.p[0].rads=9; app._answered_at=-9999
            app.click(("opt",i)); assert app.g.pending is d and app.sub==("sure",i), app.sub
            app.zones=[]; app.draw(); assert any(a==("sure",i) for r,a in app.zones) and any(a==("sub",None) for r,a in app.zones)
            app.click(("sub",None)); assert app.sub is None and app.g.pending is d
            print("fine"); break
    go(1)
'''.replace("import copy", "import copy\nfrom radfall import cards as C", 1))
        self.assertIn("fine", out)


if __name__ == "__main__":
    unittest.main()

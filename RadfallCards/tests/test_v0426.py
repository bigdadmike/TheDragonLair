"""0.4.26: Your first game, with its tips, and a rival that keeps Sites ready for an answer."""
import os
import subprocess
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_v0415 import B, C, CARDS, DECKS, E, FAC, S, X, window
from test_v0417 import Table, named
from radfall import coach as K

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def first(seed, brain="thick"):
    f = K.FIRST
    g = E.Game(DECKS[f["you"]], DECKS[f["rival"]], names=("Weirborn", "Raiders"), humans=(True, False), seed=seed, difficulty=f["diff"], dice=f["dice"], cards=CARDS, factions=FAC)
    g.brains = (brain, "story")
    return g


def walk(g, ask=True):
    seen = []
    while g.pending is not None:
        if ask and g.pending["pid"] == 0:
            t = K.tip(g, 0, [k for k, _ in seen])
            if t:
                seen.append(t)
        g.answer(B.choose(g))
    return seen


class Tips(unittest.TestCase):
    def test_every_first_deal_can_be_won_with_care_and_without(self):
        for seed in K.SEEDS:
            for brain in ("thick", "story"):
                g = first(seed, brain)
                seen = walk(g)
                self.assertEqual(g.over["winner"], 0, (seed, brain))
                self.assertGreaterEqual(len(seen), 20, (seed, brain))

    def test_a_tip_changes_nothing_in_the_game(self):
        a, b = first(K.SEEDS[0]), first(K.SEEDS[0])
        walk(a)
        walk(b, ask=False)
        self.assertEqual(a.answers, b.answers)
        self.assertEqual(a.log, b.log)

    def test_each_tip_comes_once_and_is_short(self):
        for seed in K.SEEDS:
            seen = walk(first(seed))
            keys = [k for k, _ in seen]
            self.assertEqual(len(keys), len(set(keys)))
            for k, w in seen:
                self.assertLessEqual(len(w), 260, k)
                self.assertNotIn("%", w)
                self.assertNotIn("\u2014", w)

    def test_the_first_two_are_the_hand_and_the_site(self):
        for seed in K.SEEDS:
            keys = [k for k, _ in walk(first(seed)) if k != "yesno"]
            self.assertEqual(keys[:2], ["mulligan", "site"])

    def test_the_numbers_it_names_are_the_tables(self):
        t = Table()
        t.me.rads, t.foe.reck = 4, 9
        seen, said = [], {}
        while (got := K.tip(t.g, 0, seen)):
            seen.append(got[0])
            said[got[0]] = got[1]
        self.assertIn("You have 4 Rads", said["rads"])
        self.assertIn("hit them for 9", said["reckoning"])
        self.assertIsNone(K.tip(t.g, 1, []))                 # it isn't their question


class WhatTheCitadelWants(unittest.TestCase):
    def test_it_agrees_with_the_rule_in_whole_games(self):
        seen = set()
        for seed in range(4260, 4268):
            g = E.Game(DECKS["hollow"], DECKS["glass"], names=("Weirborn", "The Lens"), seed=seed, cards=CARDS, factions=FAC)
            while g.pending is not None:
                for q in (0, 1):
                    self.assertEqual(g.stands(q), not X.citadel_missing(g, q), (seed, X.citadel_missing(g, q)))
                    seen.add(g.stands(q))
                g.answer(B.choose(g))
        self.assertEqual(seen, {True, False})

    def test_the_words(self):
        t = Table()
        want = X.citadel_missing(t.g, 0)
        self.assertIn("your Chief", want)
        self.assertIn("both Relics", want)
        self.assertIn("3 damage to the other player from your Chief", want)
        t.foe.reck, t.me.life, t.me.rads = 1, 12, 6
        want = X.citadel_missing(t.g, 0)
        self.assertIn("2 more damage to the other player from your Chief", want)
        self.assertIn("20 Life (you have 12)", want)
        self.assertIn("fewer than 5 Rads (you have 6)", want)


class Stopped(unittest.TestCase):
    def test_a_card_they_cancelled_is_named(self):
        t = Table()
        self.assertIsNone(K.stopped(t.g, 0))
        t.g.say("Orbital Mirror is cancelled.")
        self.assertEqual(K.stopped(t.g, 0), "Orbital Mirror")
        self.assertIsNone(K.stopped(t.g, 1))                 # not theirs to hear
        self.assertEqual(K.tip(t.g, 0, [])[0], "stopped")
        t.g.say("Weirborn play Terrace.")
        self.assertIsNone(K.stopped(t.g, 0))


class TheWindow(unittest.TestCase):
    def test_fight_pressed_and_the_game_left_there_is_still_a_way_back(self):
        out = window("""
app.click(('first',))
for _ in range(400):
    d=app.g.pending
    if d is None or (d['kind']=='main' and d['pid']==0 and any(o.get('tag')=='fight' for o in d['options'])): break
    go(1)
i=next(i for i,o in enumerate(app.g.pending['options']) if o.get('tag')=='fight')
app.click(('opt',i)); assert app.g.pending['kind']=='attackers' and app.can_go_back()
app.keep(); app.click(('again',)); app.mark=None; app.waiting=S.peek(); app.resume()
assert app.g.pending['kind']=='attackers' and app.can_go_back(), app.can_go_back()
app.click(('back',)); assert app.g.pending['kind']=='main'
print('fine')
""")
        self.assertIn("fine", str(out))

    def test_one_press_deals_it_and_the_tip_shows(self):
        out = window("""
app.zones=[];app.draw()
assert any(a==('first',) for r,a in app.zones)
app.click(('first',))
assert app.stage=='table' and app.g.difficulty=='story' and app.tips==[]
assert S.peek()['view']['tips']==[]                          # kept as a first game from its first moment (0.4.26 by hand: picked up again, it had no tips)
app.zones=[];app.draw()
while app.g.pending['pid']!=0: app.next_at=0; app.tick()
app.zones=[];app.draw()
n=list(app.tips); assert n and app.coach_line()
app.draw(); assert app.tips==n                               # drawn again, it is the same tip
app.keep()
d=S.peek(); assert d['view']['tips']==n
for _ in range(8): go(4); app.zones=[]; app.draw()
assert len(app.tips)>len(n)
if app.g.pending is not None:
    app.keep(); was=list(app.tips); app.waiting=S.peek(); app.click(('again',)) ; app.waiting=S.peek(); app.resume(); assert app.tips==was,(app.tips,was)
app.click(('tips_off',)); assert app.tips is None and app.coach_line() is None
app.pick.update(diff='thick',dice='game',you=ks[0],rival=ks[1]); app.start(); assert app.tips is None
print('fine')
""")
        self.assertIn("fine", str(out))

    def test_the_text_table_has_it_too(self):
        r = subprocess.run([sys.executable, "play_text.py", "--seed", "113", "--stop", "--moves", os.devnull], cwd=ROOT, capture_output=True, text=True, timeout=60)
        self.assertIn("4. New here? Your first game", r.stdout)
        import tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
            f.write("4\n1\n1\n")
        r = subprocess.run([sys.executable, "play_text.py", "--seed", "113", "--stop", "--moves", f.name], cwd=ROOT, capture_output=True, text=True, timeout=60)
        os.unlink(f.name)
        self.assertIn(K.VOICE + ": This is your first hand", r.stdout.replace("\n  ", " "), r.stdout[-600:] + r.stderr[-600:])


class KeepAnAnswer(unittest.TestCase):
    def cheap(self):
        return next(c for c in CARDS.values() if c["kind"] == "Tactic" and not c["vault"] and C.mv(c) <= 2 and any(e["do"] == "counter" for e in c["effects"]))

    def table(self, ready):
        a = self.cheap()
        t = Table([a["name"]], ["Sand Skiff"], sites=1)
        f = a["factions"][0]
        sites = [x for x in t.g.mine(0) if x.kind == "Site"]
        sites.sort(key=lambda x: x.card["id"] != FAC[f]["basic"])
        for x in sites[ready:]:
            x.tapped = True
        return t, a

    def test_a_small_card_waits_while_the_price_would_go(self):
        t, a = self.table(3)
        small = next(c for c in CARDS.values() if c["kind"] == "Gear" and not c["vault"] and C.mv(c) == 2 and not c.get("factions"))
        t.me.hand.append(small["id"])
        t.again()
        opts = t.g.pending["options"]
        i = next(i for i, o in enumerate(opts) if small["name"] in o["label"])
        self.assertEqual(B._price_of(t.g, 0, opts[i]), 2)
        self.assertEqual(B._keep_an_answer(t.g, 0, opts, [(i, 3.0)]), [])
        self.assertEqual(B._keep_an_answer(t.g, 0, opts, [(i, B.KEEP_LINE)]), [(i, B.KEEP_LINE)])      # a big play doesn't wait
        t.foe.hand = []
        self.assertEqual(B._keep_an_answer(t.g, 0, opts, [(i, 3.0)]), [(i, 3.0)])                      # nothing to answer
        t.foe.hand = [named("Sand Skiff")["id"]]
        t.me.hand.remove(a["id"])
        self.assertEqual(B._keep_an_answer(t.g, 0, opts, [(i, 3.0)]), [(i, 3.0)])                      # and nothing to answer with

    def test_it_waits_only_when_it_could_have_paid(self):
        t, a = self.table(6)
        small = next(c for c in CARDS.values() if c["kind"] == "Gear" and not c["vault"] and C.mv(c) == 2 and not c.get("factions"))
        t.me.hand.append(small["id"])
        t.again()
        opts = t.g.pending["options"]
        i = next(i for i, o in enumerate(opts) if small["name"] in o["label"])
        self.assertEqual(B._keep_an_answer(t.g, 0, opts, [(i, 3.0)]), [(i, 3.0)])                      # there is enough for both

    def test_only_the_master_rival_does_it(self):
        t, a = self.table(3)
        small = next(c for c in CARDS.values() if c["kind"] == "Gear" and not c["vault"] and C.mv(c) == 2 and not c.get("factions"))
        t.me.hand = [a["id"], small["id"]]
        t.guy("Mine", 2, 2)
        for brain, asked in (("thick", 0), ("master", 1)):
            t.g.brains, was, calls = (brain, brain), B._keep_an_answer, []
            B._keep_an_answer = lambda g, pid, opts, casts: calls.append(1) or was(g, pid, opts, casts)
            try:
                t.again()
                B.choose(t.g)
            finally:
                B._keep_an_answer = was
            self.assertEqual(len(calls), asked, brain)


class TheRootedStay(unittest.TestCase):
    """0.4.26 by hand: The Sealed spent a Halt and two Quarantine Officers on Thatch, who is Rooted."""
    def table(self, *guys):
        t = Table(["Halt"])
        got = [t.guy(n, p, q, 1, *w) for n, p, q, w in guys]
        t.guy("Mine", 5, 5)
        t.g.brains = ("thick", "thick")
        return t, got

    def test_it_aims_past_the_rooted_one(self):
        t, (big, small) = self.table(("Big", 7, 7, ("Rooted",)), ("Small", 2, 2, ()))
        t.do("Cast Halt")
        self.assertEqual(t.g.pending["kind"], "target")
        o = t.g.pending["options"][B.choose(t.g)]
        self.assertEqual(o["value"][1], small.uid)

    def test_it_keeps_the_card_when_everybody_there_is_rooted(self):
        for words, use in ((("Rooted",), False), ((), True)):
            t, (big,) = self.table(("Big", 7, 7, words),)
            t.g.phase, t.g.turn, big.attacking = "fight", 1, True      # it is coming at us: the moment such a card is for
            self.assertEqual(B._line_use(t.g, 0, named("Halt")) > 0, use, words)


class RadsAndPaying(unittest.TestCase):
    """NetRunner's two finds in 0.4.25, and Gandor's rulings of 12-23 00:19."""
    def table(self, hand, *sites):
        t = Table(hand, sites=0)
        for n in sites:
            t.put(n)
        t.again()
        return t

    def warn(self, t, name):
        return X.ends_you(t.g, 0, next(o for o in t.g.pending["options"] if name in o["label"]))

    def test_the_site_that_pays_is_counted(self):
        t = self.table(["Flash of Green"], "The Ashfield")
        t.guy("Theirs", 1, 1, 1)
        t.again()
        t.me.rads = 7
        self.assertEqual(self.warn(t, "Flash of Green"), "")
        t.me.rads = 8
        self.assertEqual(self.warn(t, "Flash of Green"), "Paying for Flash of Green gives you 1 Rad and the card 1 Rad, and you have 8. At 10 you lose the game.")
        t.do("Cast Flash of Green", "Theirs")
        self.assertEqual(t.g.over["winner"], 1)

    def test_not_while_another_site_can_pay(self):
        t = self.table(["Flash of Green"], "The Ashfield", "Hotspot")
        t.guy("Theirs", 1, 1, 1)
        t.again()
        t.me.rads = 8
        self.assertEqual(self.warn(t, "Flash of Green"), "")
        t.do("Cast Flash of Green", "Theirs")
        self.assertEqual(t.me.rads, 9)

    def test_every_payment_is_the_cheapest_in_rads(self):
        """300 heaps of Sites and prices: what the game pays with, against every other way to pay."""
        import itertools
        import random
        r = random.Random(426)
        glow = [c["name"] for c in CARDS.values() if c["kind"] == "Site" and "The Changed" in (c.get("makes") or [])]
        anys = [c["name"] for c in CARDS.values() if c["kind"] == "Site" and c.get("any") and not c.get("only")]
        names = ["The Ashfield"] * 3 + glow + anys + ["Terrace", "Cinder Hollow Well"]
        self.assertGreater(len(glow), 2)
        saved = 0
        for _ in range(300):
            t = self.table([], *[r.choice(names) for _ in range(r.randint(1, 5))])
            here = [x for x in t.g.mine(0) if x.kind == "Site"]
            pips = {f: n for f, n in (("The Changed", r.randint(0, 2)), ("Weirborn", r.randint(0, 2))) if n}
            more = r.randint(0, 1)
            want = [f for f, n in pips.items() for _ in range(n)]
            ways = [sum(1 for x, f in zip(xs, want) if x.card.get("rad_on") == f) for xs in itertools.permutations(here, len(want))
                    if len(here) - len(want) >= more and all(f in x.card["makes"] or x.card.get("any") for x, f in zip(xs, want))]
            plan = t.g.plan_payment(0, {"generic": more, "pips": pips})
            self.assertEqual(plan is None, not ways)
            if plan is not None:
                rads = sum(1 for x, f in plan if f and x.card.get("rad_on") == f)
                self.assertEqual(rads, min(ways), ([x.name for x in here], pips, more))
                self.assertEqual(len({x.uid for x, _ in plan}), len(want) + more)
                t.g.ways = 25
                saved += sum(1 for x, f in t.g.plan_payment(0, {"generic": more, "pips": pips}) if f and x.card.get("rad_on") == f) - rads
        self.assertGreater(saved, 0)

    def test_it_is_quiet_when_rads_do_not_end_you(self):
        cellar = next(c for c in CARDS.values() if any(e["do"] == "text" and C.TEXT["cellar"].match(" ".join(e["args"])) for e in c["effects"]))
        t = self.table(["Flash of Green"], "Hotspot")
        t.guy("Theirs", 1, 1, 1)
        t.again()
        t.me.rads = 9
        self.assertIn("At 10 you lose", self.warn(t, "Flash of Green"))
        t.put(cellar["name"])
        t.again()
        self.assertEqual(self.warn(t, "Flash of Green"), "")


class TheTollWhileReady(unittest.TestCase):
    WHO = "Ma Malcolm & Brigg, Licensed Toll"

    def test_it_holds_only_while_she_is_ready(self):
        t = Table()
        x = t.put(self.WHO, 1)
        self.assertEqual(t.g.gate_tax(0), 1)
        x.tapped = True
        self.assertEqual(t.g.gate_tax(0), 0)
        t.g.ways = 25                                        # a game kept in 0.4.25 is played out as it was begun
        self.assertEqual(t.g.gate_tax(0), 1)

    def test_a_game_kept_in_0425_is_played_out_by_its_own_ways(self):
        g = first(17)
        for _ in range(40):
            g.answer(B.choose(g))
        self.assertEqual(S.rebuild(S.record(g), CARDS, FAC)[0].ways, E.WAYS)
        old = E.Game(g.p[0].deckinfo, g.p[1].deckinfo, seed=17, cards=CARDS, factions=FAC, ways=25)
        for _ in range(40):
            old.answer(B.choose(old))
        d = S.record(old)
        del d["ways"]                                        # 0.4.25 didn't write it
        d["cards"] = {"version": "0.4.9", "print": "bde19b4962e4"}
        back, why = S.rebuild(d, CARDS, FAC)
        self.assertIsNotNone(back, why)
        self.assertEqual(back.ways, 25)
        self.assertEqual(S.back_to(back, 10, CARDS, FAC).ways, 25)

    def test_warden_brigg_is_as_before(self):
        t = Table()
        t.put("Warden Brigg, Gate Sergeant", 1).tapped = True
        self.assertEqual(t.g.gate_tax(0), 1)

    def test_the_card_says_so(self):
        c = named(self.WHO)
        self.assertIn("While this is ready, opponents' survivors attacking you cost 1 each.", c["show"])
        self.assertIn("Whenever this attacks, Dig 1.", c["show"])
        self.assertEqual([e for e in c["effects"] if e["do"] == "text" and not C.text_ok(c, " ".join(e["args"]))], [])


class ABrokenPair(unittest.TestCase):
    def test_only_the_bad_one_is_left_out(self):
        import json
        import shutil
        import tempfile
        tmp, was = tempfile.mkdtemp(), C.DATA
        shutil.copytree(os.path.join(was, "pairs"), os.path.join(tmp, "pairs"))
        p = os.path.join(tmp, "pairs", os.listdir(os.path.join(tmp, "pairs"))[0])
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        d["decks"][2]["main"] = d["decks"][2]["main"][:5]
        with open(p, "w", encoding="utf-8") as f:
            json.dump(d, f)
        said = []
        C.DATA = tmp
        try:
            got = C.load_pairs(CARDS, said)
        finally:
            C.DATA = was
            shutil.rmtree(tmp)
        self.assertEqual(len(got), 9)
        self.assertEqual(len(said), 1)
        self.assertIn("1 of the 10 pair decks", said[0])
        self.assertIn("was left out", said[0])


if __name__ == "__main__":
    unittest.main()

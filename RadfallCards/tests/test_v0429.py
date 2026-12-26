"""0.4.29: an Icon can be attacked (rules section 10; Gandor, 12-23 0229)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_v0415 import B, C, CARDS, DECKS, E, FAC, S, X, window
from test_v0417 import Table

MAST, TITAN = CARDS["rf_choir_004"]["name"], CARDS["rf_hollow_033"]["name"]


class Helpers(unittest.TestCase):
    def table(self, mine=((5, 5), (5, 5)), theirs=(), icon=MAST, **kw):
        t = Table(**kw)
        t.icon = t.put(icon, 1)
        t.icon.slot = "icon"
        t.g.p[1].cit["icon"] = {"state": "play", "id": t.icon.card["id"]}
        t.gang = [t.guy("Rider %d" % i, p, q) for i, (p, q) in enumerate(mine)]
        t.home = [t.guy("Guard %d" % i, p, q, 1) for i, (p, q) in enumerate(theirs)]
        t.icon.tapped = True                             # so it can't block, unless a test says so
        return t

    def fight(self, g, who=None):
        opts = g.pending["options"]
        if not any(o["tag"] == "fight" for o in opts):
            opts.append({"label": "Fight: choose attackers", "value": ("fight",), "tag": "fight"})
        g.answer(next(i for i, o in enumerate(opts) if o["tag"] == "fight"))
        self.assertEqual(g.pending["kind"], "attackers")
        g.answer([i for i, o in enumerate(g.pending["options"]) if who is None or o["value"] in who])

    def at(self, g, who):
        self.assertEqual(g.pending["kind"], "at_icon")
        g.answer([i for i, o in enumerate(g.pending["options"]) if o["value"] in {x.uid for x in who}])

    def on(self, g, until=("main",)):
        """Everything else let go by."""
        for _ in range(20):
            if g.pending is None or g.pending["kind"] in until:
                return
            g.answer(next(i for i, o in enumerate(g.pending["options"]) if o["value"] is None))
        self.fail("it never ended")


class Icons(Helpers):
    def test_it_falls_and_the_player_is_not_hurt(self):
        t = self.table(((5, 5), (5, 5)))                 # the Mast has 8 guard and Hardened 1
        g, life = t.g, t.g.p[1].life
        self.fight(g)
        self.at(g, t.gang)
        self.on(g, ("main", "icon_hits"))
        self.assertEqual((g.pending["kind"], g.pending["pid"]), ("icon_hits", 1))
        self.assertEqual({o["value"] for o in g.pending["options"]}, {x.uid for x in t.gang})
        g.answer(1)
        self.assertNotIn(t.icon, g.board)
        self.assertEqual((g.p[1].life, g.p[1].reck), (life, 0))
        self.assertEqual(t.gang[1].damage + t.gang[0].damage, 4)      # it struck one of them, once
        self.assertEqual(t.gang[1].damage, 4)

    def test_the_others_go_for_the_player(self):
        t = self.table(((5, 5), (5, 5), (3, 3)))
        g, life = t.g, t.g.p[1].life
        self.fight(g)
        self.at(g, t.gang[:2])
        self.on(g, ("main", "icon_hits"))
        g.answer(0)
        self.assertEqual(g.p[1].life, life - 3)
        self.assertNotIn(t.icon, g.board)

    def test_what_it_takes_wears_off(self):
        t = self.table(((5, 9),))
        g = t.g
        self.fight(g)
        self.at(g, t.gang)
        self.on(g)
        self.assertEqual((t.icon in g.board, t.icon.damage, t.gang[0].damage), (True, 4, 4))
        g.answer(next(i for i, o in enumerate(g.pending["options"]) if o["tag"] == "end"))
        for _ in range(6):
            if g.pending["kind"] != "discard":
                break
            g.answer(0)
        self.assertEqual(t.icon.damage, 0)

    def test_nobody_at_it_is_the_old_fight(self):
        t = self.table(((5, 5),))
        g, life = t.g, t.g.p[1].life
        self.fight(g)
        self.at(g, [])
        self.on(g)
        self.assertEqual((g.p[1].life, t.icon.damage), (life - 5, 0))

    def test_a_block_saves_it(self):
        t = self.table(((5, 5), (5, 5)), ((1, 1),))
        g = t.g
        self.fight(g)
        self.at(g, t.gang)
        self.on(g, ("block",))
        self.assertIn(t.icon.name, g.pending["prompt"])
        notes = " ".join(X.block_notes(g, 1))
        self.assertIn("The Great Mast takes 10 and falls (9 are enough)", notes)
        self.assertIn("Nothing more is coming at you", notes)
        g.answer(1)
        self.on(g)
        self.assertIn(t.icon, g.board)
        self.assertEqual(sum(x.damage for x in t.gang), 4 + 1)

    def test_blocking_with_the_icon_itself_saves_nothing(self):
        t = self.table(((5, 5), (5, 5)))
        g = t.g
        t.icon.tapped = False
        self.fight(g)
        self.assertIn("However they block", " ".join(X.icon_notes(g, 0, [x.uid for x in t.gang])))
        self.at(g, t.gang)
        self.on(g, ("block",))
        o = g.pending["options"][1]
        self.assertEqual(o["value"], t.icon.uid)
        self.assertIn("The Great Mast takes 5 all the same", X.block_words(g, g.perm(o["attacker"]), t.icon))
        t.icon.blocking = o["attacker"]
        self.assertIn("The Great Mast takes 10 and falls (9 are enough)", " ".join(X.blows(g)))
        t.icon.blocking = None
        g.answer(1)
        self.on(g)
        self.assertNotIn(t.icon, g.board)

    def test_the_chief_earns_no_reckoning_from_it_and_rads_stay_off(self):
        t = self.table(((5, 9),))
        g = t.g
        t.gang[0].slot = "chief"
        t.gang[0].card = dict(t.gang[0].card, keywords=["Irradiate 2"])
        self.fight(g)
        self.at(g, t.gang)
        self.on(g)
        self.assertEqual((g.p[1].reck, g.p[1].rads), (0, 0))

    def test_rooted_shrugs_it_off_once(self):
        t = self.table(((9, 9),), icon=TITAN)
        g = t.g
        self.fight(g)
        self.assertIn("Rooted", " ".join(X.icon_notes(g, 0, [t.gang[0].uid])))
        self.at(g, t.gang)
        self.on(g)
        self.assertEqual((t.icon in g.board, t.icon.rooted_used), (True, True))

    def test_the_switch(self):
        was = C.RULES["attack_icon"]
        try:
            C.RULES["attack_icon"] = {"on": False, "most": 0}
            t = self.table()
            self.fight(t.g)
            self.assertNotEqual(t.g.pending["kind"], "at_icon")
            C.RULES["attack_icon"] = {"on": True, "most": 1}
            t = self.table()
            self.fight(t.g)
            self.assertIn("1 at most", t.g.pending["prompt"])
            self.at(t.g, t.gang)
            self.assertEqual([x.at for x in t.gang], [t.icon.uid, None])
        finally:
            C.RULES["attack_icon"] = was

    def test_a_game_from_before_is_played_out_the_old_way(self):
        t = self.table()
        t.g.ways = 26
        self.fight(t.g)
        self.assertNotEqual(t.g.pending["kind"], "at_icon")

    def test_the_icon_gone_before_the_blow(self):
        t = self.table(((5, 5),), ((1, 1),))
        g, life = t.g, t.g.p[1].life
        self.fight(g)
        self.at(g, t.gang)
        self.on(g, ("block",))
        g.leave(t.icon)
        self.on(g)
        self.assertEqual(g.p[1].life, life)
        self.assertTrue(any("the Icon is gone" in l for l in g.log))


class Rival(Helpers):
    """The rival, sending and defending."""
    def test_it_goes_for_an_icon_that_stands(self):
        t = self.table(((5, 5), (5, 5), (2, 2)), ((1, 1),))
        g = t.g
        g.p[1].complete = g.p[1].standing = True
        g.brains = ("thick", "thick")
        t.home[0].tapped = True
        opts = g.pending["options"]
        if not any(o["tag"] == "fight" for o in opts):
            opts.append({"label": "Fight: choose attackers", "value": ("fight",), "tag": "fight"})
        g.answer(next(i for i, o in enumerate(opts) if o["tag"] == "fight"))
        g.answer(B.choose(g))
        self.assertEqual(g.pending["kind"], "at_icon")
        g.answer(B.choose(g))
        self.assertGreaterEqual(sum(g.blow(x) for x in t.gang if x.at == t.icon.uid), 9)

    def test_it_blocks_to_save_its_own(self):
        t = self.table(((5, 5), (5, 5)), ((1, 1),))
        g = t.g
        g.p[1].complete = True
        g.brains = ("thick", "thick")
        self.fight(g)
        self.at(g, t.gang)
        self.on(g, ("block",))
        got = 0
        while g.pending["kind"] == "block":
            i = B.choose(g)
            got += i > 0
            g.answer(i)
        self.assertEqual(got, 1)

    def test_it_throws_nobody_away_when_that_saves_nothing(self):
        t = self.table(((9, 9), (9, 9)), ((1, 1),))
        g = t.g
        g.p[1].complete = True
        g.brains = ("thick", "thick")
        self.fight(g)
        self.at(g, t.gang)
        self.on(g, ("block",))
        while g.pending["kind"] == "block":
            i = B.choose(g)
            self.assertEqual(i, 0)
            g.answer(i)

    def test_it_strikes_the_dearest_it_can_fell(self):
        t = self.table(((5, 9), (5, 4), (5, 2)))
        g = t.g
        self.fight(g)
        self.at(g, t.gang)
        self.on(g, ("icon_hits",))
        self.assertEqual(g.pending["options"][B.choose(g)]["value"], t.gang[1].uid)


class Window(unittest.TestCase):
    def test_the_question_its_buttons_and_the_way_back(self):
        out = window("""
app.still=True
found=False
for seed in range(900,960):
    a,b=ks[seed%8],ks[(seed*3+1)%8]
    if a==b: continue
    app.g=g=E.Game(app.decks[a],app.decks[b],names=('A','B'),humans=(True,False),seed=seed,cards=app.cards,factions=app.fac)
    app.stage='table'; app.sit_down(); app.curtain=None
    while g.pending is not None and g.round_no()<16:
        d=g.pending
        if d['pid']==0 and d['kind']=='main' and g.icons(1) and any(o['tag']=='fight' for o in d['options']) and sum(g.attack_ok(x) for x in g.mine(0))>3:
            found=True; break
        g.answer(B.choose(g))
    if found: break
assert found
app.acting=False
main=len(g.answers)
app.draw(); app.click(('opt',next(i for i,o in enumerate(g.pending['options']) if o['tag']=='fight')))
assert app.g.pending['kind']=='attackers'
app.draw(); app.click(('every',)); app.draw(); app.click(('confirm',))
g=app.g
assert g.pending['kind']=='at_icon', g.pending['kind']
said=[]
was=app.button
def button(r,label,action,**kw):
    said.append((label,action)); return was(r,label,action,**kw)
app.button=button
app.draw()
labels=[l for l,a in said]
assert any(l.startswith('Nobody at it') for l in labels), labels
assert 'All (A)' in labels and 'Go back' in labels, labels
app.click(('every',)); said.clear(); app.draw()
assert any(l.startswith('At the Icon') for l,a in said), said
app.click(('back',))
assert app.g.pending['kind']=='main' and len(app.g.answers)==main
app.draw(); app.click(('opt',next(i for i,o in enumerate(app.g.pending['options']) if o['tag']=='fight')))
app.click(('every',)); app.click(('confirm',)); app.click(('every',)); app.click(('confirm',))
assert any('Going for' in l for l in app.g.log[-40:])
print('fine')
""")
        self.assertIn("fine", out)

    def test_a_game_kept_at_the_question_opens_there(self):
        for seed in range(30):
            ks = sorted(DECKS)
            g = E.Game(DECKS[ks[seed % 8]], DECKS[ks[(seed + 3) % 8]], humans=(True, False), seed=700 + seed, cards=CARDS, factions=FAC)
            g.brains = ("thick", "thick")
            while g.pending is not None and g.pending["kind"] != "at_icon":
                g.answer(B.choose(g))
            if g.pending is not None:
                h, why = S.rebuild(S.record(g), CARDS, FAC)
                self.assertEqual(why, "")
                self.assertEqual((h.pending["kind"], S.where_it_stands(h)), ("at_icon", S.where_it_stands(g)))
                return
        self.fail("no Icon was ever attacked")


class RelicWords(unittest.TestCase):
    def test_the_line_says_who_takes_it(self):
        """What the line says is what happens, over whole games."""
        said = {"straight": 0, "asked": 0}
        for seed, (a, b) in enumerate((("spire", "choir"), ("road", "glow"), ("glass", "rust"))):
            g = E.Game(DECKS[a], DECKS[b], humans=(False, False), seed=seed, cards=CARDS, factions=FAC)
            g.brains = ("thick", "thick")
            while g.pending is not None:
                d = g.pending
                i = B.choose(g)
                words = "" if d["multi"] else X.relic_words(g, d["pid"], d["options"][i])
                n = len(g.log)
                g.answer(i)
                new = "\n".join(g.log[n:])
                if words.startswith(", straight onto") and "goes straight onto" in new:
                    self.assertIn("goes straight onto " + C.shown(words.split("onto ")[1]), new)
                    said["straight"] += 1
                elif words and g.pending is not None and g.pending["kind"] == "target":
                    self.assertIn("who carries it", g.pending["prompt"])
                    said["asked"] += 1
        self.assertGreater(said["straight"], 5)


if __name__ == "__main__":
    unittest.main()

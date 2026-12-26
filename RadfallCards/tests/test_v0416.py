"""RADFALL card game 0.4.16 (Duet, GEM-686): both sides act after blocks, Gandor's v0.4.4 words, Dexter's rival that guards against a Chief."""
import json
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_v0415 import B, C, CARDS, DECKS, FAC, KEYS, S, X, bare, body, named, new, to, window


def set_blocks(g, block=True):
    """Seat 0 attacks with one, seat 1 blocks it or not, and everyone passes until blocks are set."""
    g._gen = g._fight(0)
    g._advance(None)
    g.answer([0])
    while g.pending is not None and not g.blocks_set:
        g.answer(1 if g.pending["kind"] == "block" and block else 0)
    return g


def ready(seed=5, hand0=(), hand1=(), sites=5):
    """An empty table in seat 0's Main step, Sites for both, and only these cards in hand."""
    g = bare(to(new(seed=seed), "main"))
    for pid, hand in ((0, hand0), (1, hand1)):
        g.p[pid].hand, g.p[pid].vault = [named(n)["id"] for n in hand], []
        for f in ("The Choir", "The Changed", "The Sealed"):
            for _ in range(sites):
                g.enter(CARDS[FAC[f]["basic"]], pid).tapped = False
    return g


def pick(g, word):
    return next(i for i, o in enumerate(g.pending["options"]) if word in o["label"])


class AfterBlocks(unittest.TestCase):
    """Rules v0.4.5, section 10, step 5."""

    def test_dexters_trap_springs(self):
        """Flash of Green after blocks, from the defender: 2 from the card and 3 from the blocker fell a 5/5."""
        g = ready(hand1=("Flash of Green",))
        miri, tendril = body(g, 0, "Miri", 5, 5), body(g, 1, "Tendril", 3, 3)
        set_blocks(g)
        self.assertEqual((g.pending["pid"], g.pending["prompt"]), (1, "Blocks are set. Anything before damage?"))
        g.answer(pick(g, "Flash of Green"))
        g.answer(pick(g, "Miri"))
        while g.pending is not None and g.phase == "fight":
            g.answer(0)
        self.assertNotIn(miri, g.board)
        self.assertNotIn(tendril, g.board)
        self.assertTrue(any("Flash of Green" in l for l in g.log))

    def test_back_and_forth_and_each_is_told_what_the_other_did(self):
        g = ready(hand0=("Delayed Dispatch",), hand1=("Delayed Dispatch",))
        a, b = body(g, 0, "Ours", 2, 2), body(g, 1, "Theirs", 2, 2)
        set_blocks(g)
        self.assertEqual(g.pending["pid"], 0)
        g.answer(0)
        self.assertEqual(g.pending["pid"], 1)
        g.answer(pick(g, "Delayed Dispatch"))
        if g.pending["kind"] == "target":
            g.answer(pick(g, "Theirs"))
        self.assertEqual((g.pending["pid"], g.pending["prompt"]), (0, "Blocks are set. B used Delayed Dispatch. Anything back?"))
        g.answer(pick(g, "Delayed Dispatch"))
        if g.pending is not None and g.pending["kind"] == "target":
            g.answer(pick(g, "Ours"))
        while g.pending is not None and g.phase == "fight":
            g.answer(0)
        self.assertNotIn(a, g.board)
        self.assertNotIn(b, g.board)

    def test_the_defender_reads_what_will_happen(self):
        """With nobody blocking, the defender used to be shown the lines for choosing a blocker."""
        g = ready(hand1=("Delayed Dispatch",))
        body(g, 0, "Ours", 4, 4)
        body(g, 1, "Tired", 1, 1).tapped = True
        life = g.p[1].life
        set_blocks(g, False)
        self.assertTrue(g.blocks_set and g.pending["pid"] == 1)
        self.assertEqual(X.blows(g)[0], "4 gets through: B would be at %d Life." % (life - 4))
        self.assertTrue(any("B has nobody ready to block." in l for l in g.log))

    def test_a_card_that_only_answers_is_not_offered_when_there_is_nothing_to_answer(self):
        g = ready(hand1=("Read the Pane",))
        g.p[1].shards = 4
        body(g, 0, "Ours", 2, 2)
        for speed in ("fast", "main"):
            self.assertFalse([o for o in g.castable(1, speed) if o["card"]["name"] == "Read the Pane"], speed)
        self.assertTrue([o for o in g.castable(1, "counter") if o["card"]["name"] == "Read the Pane"])

    def test_a_game_left_at_the_new_question_goes_on_there(self):
        seen = 0
        for s in range(40):
            g = new(KEYS[s % 8], KEYS[(s + 3) % 8], seed=900 + s)
            while g.pending is not None and not (g.pending["prompt"].startswith("Blocks are set") and g.pending["pid"] != g.turn):
                g.answer(B.choose(g))
            if g.pending is None:
                continue
            two, why = S.rebuild(json.loads(json.dumps(S.record(g))), CARDS, FAC)
            self.assertIsNotNone(two, why)
            self.assertEqual((two.pending["prompt"], two.log), (g.pending["prompt"], g.log))
            seen += 1
            if seen == 4:
                break
        self.assertEqual(seen, 4)


class Words(unittest.TestCase):
    """Gandor's card file v0.4.4 and Shakespeare's page."""

    def test_the_table_speaks_v044(self):
        """Whole games: no question, button or log line says Crew or "end of turn"."""
        old = re.compile(r"\b[Cc]rew(s|ed|ing)?\b|end of turn")
        worked = 0
        for s in range(18):
            g = new(("road", "ring", "rust", "road")[s % 4], KEYS[(s * 3 + 1) % 8], seed=300 + s)
            while g.pending is not None:
                d = g.pending
                for t in [d["prompt"]] + [o["label"] for o in d["options"]]:
                    self.assertIsNone(old.search(t), t)
                g.answer(B.choose(g))
            for l in g.log:
                self.assertIsNone(old.search(l), l)
                worked += "to work on" in l
        self.assertGreater(worked, 5)

    def test_muscle_is_explained_where_it_is_a_number_to_reach(self):
        rig = next(c for c in CARDS.values() if c["kind"] == "Rig" and c["show"].splitlines()[-1] == "Muscle 2" or "\nMuscle 2" in c["show"])
        self.assertIn("Muscle 2: spend survivors with 2 strike between them, and it fights as a survivor until the turn ends.", X.keyword_notes(rig))
        for word in ("Malcolm", "Rust Flats"):               # "need 1 less Muscle" is not "Muscle 1"
            c = next(c for c in CARDS.values() if word in c["name"] and "Muscle" in c["show"])
            self.assertFalse([l for l in X.keyword_notes(c) if l.startswith("Muscle")], c["name"])

    def test_the_new_words_read_as_the_old_ones_did(self):
        """Nothing is lost to the reader. Since 0.4.17 no card has a line the table does not carry out (it was 76)."""
        self.assertEqual(sum(bool(C.unsupported_bits(c)) for c in CARDS.values()), 0)
        self.assertEqual(C.word_check(CARDS), [])
        for d in DECKS.values():
            self.assertLessEqual(sum(C.mv(CARDS[i]) for i in d["citadel"].values() if i), 32)

    def test_how_to_play_says_todays_rules(self):
        with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "HOW-TO-PLAY.md"), encoding="utf-8") as f:
            page = f.read()
        for good in ("two Sites on their third turn", "The Changed** (Heat)", "Rads build up in you", "back and forth until you both pass"):
            self.assertIn(good, page)
        for bad in ("second turn", "crewed", "(Rads)"):
            self.assertNotIn(bad, page)


class HelpPage(unittest.TestCase):
    def test_every_line_fits(self):
        # 0.4.22: the lines wrap, so the page holds with wider letters too (Gandor's PC measured one line at 1,152)
        out = window("for w in (1110, 1000):\n    n=[len(app.wrap(l,'s',w)) for l in V.HELP]\n    gap=min(31,(430-17*sum(k-1 for k in n))//len(n))\n    assert gap>=19,(w,n,gap)\nprint('fits')\n")
        self.assertIn("fits", out)


class DextersPatch(unittest.TestCase):
    def test_a_small_body_steps_in_front_of_a_chief_one_blow_from_fifteen(self):
        g = bare(to(new(), "main"))
        g.brains = ("thick", "thick")
        g.p[1].hand, g.p[1].reck = [], 8
        chief = body(g, 0, "Nell", 4, 6)
        chief.slot = "chief"
        for i in range(4):
            body(g, 1, "Small%d" % i, 1, 1)
        g._gen = g._fight(0)
        g._advance(None)
        g.answer([0])
        while g.pending["kind"] != "block":
            g.answer(0)
        self.assertGreater(B.choose(g), 0)
        g.p[1].reck = 0
        self.assertEqual(B.choose(g), 0)

    def test_a_spent_attacker_and_a_spent_side_are_named(self):
        g = ready(hand1=("Delayed Dispatch",))
        a = body(g, 0, "Ours", 4, 4)
        body(g, 0, "Second", 2, 2)
        g._gen = g._fight(0)
        g._advance(None)
        g.answer([0, 1])

        def spend():
            yield from g.effect({"on": "cast", "do": "tapx", "args": ["attacker"]}, 1, None, named("Delayed Dispatch"), {})
        g._gen = spend()
        g._advance(None)
        g.answer(pick(g, "Ours"))
        self.assertFalse(a.attacking)
        self.assertIn("Ours is out of the fight.", g.log)

    def test_a_click_on_gear_that_can_be_carried_asks_by_whom(self):
        """By hand: it said "you can't pay that now" with a Site ready and Equip on the list."""
        out = window(
            "app.pick={'diff':'thick','dice':'game','you':ks[0],'rival':ks[1]};app.start()\n"
            "while not (app.g.pending['kind']=='main' and app.g.pending['pid']==0 and not app.acting and app.curtain is None): go(1)\n"
            "g=app.g;put=lambda c:g.enter(c,0)\n"
            "gear=put(next(c for c in app.cards.values() if c['type']=='Gear'));who=put(next(c for c in app.cards.values() if c['type']=='Survivor'))\n"
            "g.pending['options'].insert(0,{'label':'Equip it','value':('equip',gear.uid,who.uid),'uid':who.uid,'gear':gear.uid,'tag':'equip'})\n"
            "app.zones=[];app.draw()\n"
            "spot=next(r.center for r,a in reversed(app.zones) if a[0]=='hover' and len(a)>2 and a[2] is gear)\n"
            "assert V.X.why_still(g,0,gear)==''\n"
            "app.press(spot);app.draw();assert app.sub==gear.uid and app.tip is None,(app.sub,app.tip)\n"
            "app.click(('sub',None));app.draw();print('asked')\n")
        self.assertIn("asked", out)

    def test_the_rivals_names_keep_to_five_rows(self):
        out = window(
            "for a in range(8):\n"
            "    app.pick={'diff':'thick','dice':'game','you':ks[a],'rival':ks[(a+1)%8]};app.start();go(30)\n"
            "    while app.acting: app.next_at=0;app.tick()\n"
            "    app.curtain=None;app.zones=[];app.draw()\n"
            "    foe=app.g.p[1]\n"
            "    names=[r for r,z in app.zones if z[0]=='hover' and r.h==13 and 600<=r.x<950]\n"
            "    rows=sorted({r.y for r in names})\n"
            "    assert 1<=len(rows)<=5 and max(r.right for r in names)<=950,(rows,names)\n"
            "    print('fits',len(names),len(rows))\n")
        self.assertEqual(out.count("fits"), 8, out)


if __name__ == "__main__":
    unittest.main()

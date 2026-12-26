"""RADFALL card game 0.4.19 (Duet, GEM-708): The Choir's new starter, the four Gear cards about Rads (Gandor, 12-22 12:46),
and a rival that clears your blockers only for a fight it then goes to."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_v0415 import B, C, CARDS, named
from test_v0417 import Table
from radfall import explain as X

FOUR = ("Filter Mask", "Lead Apron", "Fused Glass Plate", "Rad-Suit")
LINE = "While this is worn, each time you would get Rads, you get 1 less."


class Decks(unittest.TestCase):
    def test_the_choir_carries_copper_bell_choirs(self):
        decks = C.load_decks(CARDS, C.derive_factions(CARDS))
        d = next(d for d in decks.values() if d["faction"] == "The Choir" and not d["missing"])
        names = [CARDS[c]["name"] for c in d["main"]]
        self.assertEqual((len(names), names.count("Copper-Bell Choir"), names.count("Hand-Crank Radio")), (50, 2, 0))


class RadGear(unittest.TestCase):
    def wear(self, *names):
        t = Table()
        for i, n in enumerate(names):
            t.put(n, 0, t.guy("Bearer %d" % i, 2, 2))
        return t

    def test_all_four_say_the_same_line(self):
        for n in FOUR:
            c = named(n)
            self.assertIn(LINE, c["show"], n)
            self.assertNotIn("can't get", c["show"], n)
            self.assertFalse(C.unsupported_bits(c), n)
        self.assertEqual(named("Fused Glass Plate")["grants"], ["Hardened 1"])

    def test_one_less_each_time(self):
        for n in FOUR:
            t = self.wear(n)
            t.g.add_rads(0, 3, "a test")
            self.assertEqual(t.me.rads, 2, n)
            t.g.add_rads(0, 1, "a test")
            self.assertEqual(t.me.rads, 2, n)
            self.assertTrue(t.said("gets no Rads from a test: %s" % n))

    def test_two_worn_take_off_two(self):
        t = self.wear("Filter Mask", "Rad-Suit")
        t.g.add_rads(0, 3, "a test")
        self.assertEqual(t.me.rads, 1)
        self.assertTrue(t.said("Filter Mask and Rad-Suit"))

    def test_not_worn_or_seized_does_nothing(self):
        t = Table()
        t.put("Filter Mask")
        t.g.add_rads(0, 1, "a test")
        self.assertEqual(t.me.rads, 1)
        t = self.wear("Filter Mask")
        next(x for x in t.g.board if x.name == "Filter Mask").rust = C.RULES["seize_at"]["Gear"]
        t.g.add_rads(0, 1, "a test")
        self.assertEqual(t.me.rads, 1)

    def test_theirs_does_not_help_me(self):
        t = Table()
        t.put("Filter Mask", 1, t.guy("Bearer", 2, 2, 1))
        t.g.add_rads(0, 1, "a test")
        self.assertEqual(t.me.rads, 1)

    def test_rads_that_pay_for_something_are_paid_whole(self):
        t = self.wear("Rad-Suit")
        t.me.debt = 1
        t.g.debt_for_rad(0, "Kettle & Harrow")
        self.assertEqual((t.me.debt, t.me.rads), (0, 1))

    def test_the_shade_cloth_waits_when_the_gear_was_enough(self):
        t = self.wear("Filter Mask")
        t.me.rad_ward = 1
        t.g.add_rads(0, 1, "a test")
        self.assertEqual((t.me.rads, t.me.rad_ward), (0, 1))

    def test_the_rival_counts_it(self):
        t = Table()
        x = t.guy("Glow Hound", 2, 2)
        x.card["keywords"] = ["Irradiate 2"]
        self.assertEqual(B._glow(t.g, x), 2)
        t.put("Lead Apron", 1, t.guy("Bearer", 2, 2, 1))
        self.assertEqual(B._glow(t.g, x), 1)


class ClearFirst(unittest.TestCase):
    """0.4.18 by hand: The Choir opened Riot Foam after its own fight, and nobody went."""

    def table(self):
        t = Table()
        t.g.brains = ("thick", "thick")
        for n in ("One", "Two", "Three"):
            t.guy(n, 4, 4)
        for n in ("Ox", "Bull"):
            t.guy(n, 3, 5, 1)
        t.again()
        return t

    def test_worth_it_before_the_fight(self):
        t = self.table()
        t.foe.life = 12                                      # twelve strike, two in the way
        self.assertGreater(B._cleared(t.g, 0, t.g.survivors(1)), 3)
        self.assertGreater(B._line_use(t.g, 0, named("Riot Foam")), 0)

    def test_never_after_it(self):
        t = self.table()
        t.foe.life = 12
        t.g.pending["options"] = [o for o in t.g.pending["options"] if o.get("tag") != "fight"]
        self.assertEqual(B._cleared(t.g, 0, t.g.survivors(1)), 0)
        self.assertLessEqual(B._line_use(t.g, 0, named("Riot Foam")), 0)

    def test_the_table_is_left_as_it_was(self):
        t = self.table()
        was = [(x.uid, x.tapped) for x in t.g.board]
        B._cleared(t.g, 0, t.g.survivors(1))
        self.assertEqual([(x.uid, x.tapped) for x in t.g.board], was)


class Rigs(unittest.TestCase):
    """0.4.19 by hand: The Sealed sent all eleven at 30 Life with two of my Rigs parked, and lost to what came back."""

    def table(self, life):
        t = Table(theirs=["Loan Shark's Clerk"])
        t.g.brains = ("thick", "thick")
        t.me.life, t.foe.life = life, 14
        self.one = t.guy("One", 8, 3)
        for n, p in (("Ox", 3), ("Bull", 2)):
            t.guy(n, p, 2, 1).tapped = True
        t.put("Scrapper's Crawler", 1)                       # 4 strike, Muscle 3
        return t

    def test_a_parked_rig_counts_in_what_can_come_back(self):
        t = self.table(6)                                    # five without it, six when it goes in the place of whoever works it
        self.assertEqual(B._best_fight(t.g, 0, [self.one])[0], [])
        try:
            B.COUNT_RIGS = False
            self.assertEqual(B._best_fight(t.g, 0, [self.one])[0], [self.one])
        finally:
            B.COUNT_RIGS = True

    def test_with_life_to_spare_it_goes(self):
        t = self.table(25)
        self.assertEqual(B._best_fight(t.g, 0, [self.one])[0], [self.one])

    def test_whoever_just_arrived_works_the_rig_on_your_own_turn(self):
        t = Table()
        t.put("Scrapper's Crawler")
        t.guy("Ready", 3, 3)
        new = t.guy("New", 4, 4)
        new.sick = True
        self.assertEqual([list(o["value"][2]) for o in t.g.crews(0)], [[new.uid]])

    def test_and_the_weakest_who_can_on_theirs(self):
        t = Table()
        t.put("Scrapper's Crawler", 1)
        weak = t.guy("Weak", 3, 3, 1)
        t.guy("Strong", 4, 4, 1).sick = True
        self.assertEqual([list(o["value"][2]) for o in t.g.crews(1)], [[weak.uid]])


class Words(unittest.TestCase):
    def test_the_reader_counts_the_gear_on_a_glow_card(self):
        t = Table(hand=["Mutant Bull", "Ashfield Squatter"])
        say = lambda n: [l for l in X.cost_notes(t.g, 0, named(n)) if "Rad" in l]
        self.assertEqual(say("Mutant Bull"), [])
        t.put("Fused Glass Plate", 0, t.guy("Bearer", 2, 2))
        self.assertEqual(say("Mutant Bull"), ["You would get 1 Rad from it now: Fused Glass Plate."])
        self.assertEqual(say("Ashfield Squatter"), ["You would get no Rads from it now: Fused Glass Plate."])

    def test_you_are_told_when_a_rig_can_still_block(self):
        for rig, told in ((True, True), (False, False)):
            t = Table()
            t.g.p[1].human = True
            t.guy("One", 3, 3)
            t.guy("Hand", 3, 3, 1)
            if rig:
                t.put("Scrapper's Crawler", 1)
            asked = []
            t.do("Fight")
            t.g.answer([0])
            while t.g.pending is not None and t.g.pending["kind"] != "main":
                asked.append(t.g.pending["prompt"])
                t.g.answer([] if t.g.pending["multi"] else 0)
            self.assertEqual(any("A Rig can block only if it goes to work now." in p for p in asked), told, asked)


class LentRefrain(unittest.TestCase):
    """Gandor, 12-22 13:32: Nell's Copper Baton does not lend its Refrain to a card opened from the Stockpile."""

    def table(self):
        t = Table(hand=["Morning Broadcast"])
        t.foe.vault, t.me.keys = [], 9
        nell = t.guy("Nell", 2, 5)
        nell.slot, nell.owner = "chief", 0                   # the Stockpile opens for whoever has a Chief
        t.put("Nell's Copper Baton", 0, nell)
        t.me.vault = [{"id": named("Mapping Drone")["id"], "used": False}]
        return t

    def test_the_card_says_so(self):
        c = named("Nell's Copper Baton")
        self.assertIn("gains Refrain. (A card you open from the Stockpile does not count.)", c["show"])
        self.assertFalse(C.unsupported_bits(c))
        self.assertEqual(len(c["uses"]), 1)

    def test_it_waits_for_a_card_from_the_hand(self):
        t = self.table()
        t.me.echo_next.add("card")
        t.g.leave_echo(0, named("Orbital Mirror"), "cast")
        self.assertEqual((t.me.echoes, "card" in t.me.echo_next), ([], True))
        t.g.leave_echo(0, named("Ashfall Drift"), "cast")
        self.assertEqual(([e["card"]["name"] for e in t.me.echoes], "card" in t.me.echo_next), (["Ashfall Drift"], False))


class NamedFirst(unittest.TestCase):
    """Gandor, 12-22 13:32: a Tactic's target is named when it is played, before the other side answers."""

    def table(self, mine, theirs):
        t = Table(hand=[mine], theirs=theirs)
        t.g.p[1].human = True
        self.ox, self.bull = t.guy("Ox", 2, 4, 1), t.guy("Bull", 3, 4, 1)
        return t

    def kinds(self, t, *picks):
        """Play the one card in hand, and answer by the words given; what was asked, of whom, in order."""
        seen, picks = [], list(picks)
        t.do("Cast ")
        while t.g.pending is not None and t.g.pending["kind"] != "main":
            d = t.g.pending
            seen.append((d["pid"], d["kind"], d["prompt"]))
            w = picks.pop(0) if picks else None
            t.g.answer(next((i for i, o in enumerate(d["options"]) if w and w in o["label"]), 0))
        return seen

    def test_the_other_side_hears_the_target(self):
        t = self.table("Flash of Green", ["Paperwork Delay"])
        seen = self.kinds(t, "Bull", "Let it happen")
        self.assertEqual([s[:2] for s in seen], [(0, "target"), (1, "counter")])
        self.assertIn("casts Flash of Green on Bull. Answer it?", seen[1][2])
        self.assertEqual((self.ox.damage, self.bull.damage), (0, 2))

    def test_cancelled_means_nothing_happened(self):
        t = self.table("Flash of Green", ["Paperwork Delay"])
        t.me.rads = 0
        seen = self.kinds(t, "Bull", "Paperwork", "Let it go")
        self.assertEqual([s[1] for s in seen], ["target", "counter", "toll"])
        self.assertEqual((self.bull.damage, t.me.rads), (0, 0))
        self.assertTrue(t.said("Flash of Green is cancelled."))
        self.assertIsNone(t.g.named)
        self.assertFalse(t.g.naming)

    def test_a_plan_too(self):
        t = self.table("Strip the Wreck", ["Paperwork Delay"])
        gear = t.put("Lucky Washer", 1, self.ox)
        t.again()
        seen = self.kinds(t, "Lucky Washer", "Let it happen")
        self.assertEqual([s[1] for s in seen], ["target", "counter"])
        self.assertIn("on Lucky Washer", seen[1][2])
        self.assertNotIn(gear, t.g.board)

    def test_a_target_that_has_gone_is_not_chosen_again(self):
        t = self.table("Flash of Green", ["Paperwork Delay"])
        t.do("Cast ")
        t.g.answer(next(i for i, o in enumerate(t.g.pending["options"]) if "Bull" in o["label"]))
        t.g.board.remove(self.bull)
        t.g.answer(0)
        self.assertEqual(t.g.pending["kind"], "main")
        self.assertEqual(self.ox.damage, 0)
        self.assertTrue(t.said("Flash of Green finds nothing: what it was aimed at is gone."))

    def test_naming_alone_changes_nothing(self):
        """Every Tactic and Plan in the game: until the other side has had its say, the table stands as it stood."""
        n = 0
        for c in sorted(CARDS.values(), key=lambda c: c["id"]):
            if c["kind"] not in ("Tactic", "Plan"):
                continue
            t = self.table("Flash of Green", [])
            t.guy("Mine", 3, 3).tapped = True
            for pid in (0, 1):
                t.put("Lucky Washer", pid).rust = 1
                t.put("Scrapper's Crawler", pid)
            snap = lambda: ([(x.uid, x.ctrl, x.damage, x.tapped, x.rust, x.tp, x.tt, x.crewed) for x in t.g.board],
                            [(p.life, p.rads, p.keys, len(p.hand), len(p.deck), len(p.discard), p.debt) for p in t.g.p], len(t.g.log))
            was, gen, asked = snap(), t.g.name_targets(0, c, {"x": 1}), 0
            try:
                q = next(gen)
                while True:
                    asked += 1
                    self.assertEqual(q["kind"], "target", c["name"])
                    self.assertEqual(snap(), was, c["name"])
                    q = gen.send(q["options"][0]["value"])
            except StopIteration as end:
                self.assertEqual(len([v for v in end.value.values() if v]), asked, c["name"])
            self.assertEqual(snap(), was, c["name"])
            n += asked
        self.assertGreater(n, 20)


if __name__ == "__main__":
    unittest.main()

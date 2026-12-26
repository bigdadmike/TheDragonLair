"""RADFALL card game 0.4.20 (Duet, GEM-713): Gandor's seven new names, no more "spell" (Shakespeare), you say who works a Rig (Dexter),
and a rival that leaves Rust on an Outpost whose work is done."""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_v0415 import B, C, CARDS, named
from test_v0417 import Table

NEW = {"Rad-Counter": "Dial-Reader", "Rad-Counter Fetish": "Tin Dial Charm", "Dredge": "Dredge Works", "Junk Golem": "Crane-Strut Walker", "Root Snare": "Terrace Vines",
       "Hostile Takeover": "New Name on the Awning", "Green Vault Hatch": "Green Vault Stair"}
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Names(unittest.TestCase):
    def test_the_seven(self):
        names = {c["name"] for c in CARDS.values()}
        self.assertEqual(len(CARDS), 520)
        for old, new in NEW.items():
            self.assertIn(new, names)
            self.assertNotIn(old, names)

    def test_every_starter_finds_its_cards(self):
        for d in C.load_decks(CARDS, C.derive_factions(CARDS)).values():
            self.assertFalse(d["missing"], d["faction"])

    def test_nothing_a_player_reads_says_spell_or_poison(self):
        for c in CARDS.values():
            self.assertNotRegex(c["show"], r"(?i)\bspells?\b|poison", c["name"])
        for f in ("HOW-TO-PLAY.md", "view/play.py", "radfall/explain.py"):
            self.assertNotRegex(open(os.path.join(ROOT, f), encoding="utf-8").read(), r"(?i)\bspells?\b|poison", f)

    def test_the_eight_still_work(self):
        for n in ("Stamp-and-Seal Man", "Gate Ledger Clerk", "Seal Stamp", "Idony's Lead Seal", "Toll House", "The Ring Takes Its Cut", "Pell & Marrow, the Accounting", "The Quarantined Psion"):
            self.assertRegex(named(n)["show"], r"\bcards?\b", n)
            self.assertFalse(C.unsupported_bits(named(n)), n)


class WhoWorksIt(unittest.TestCase):
    def table(self, *guys):
        t = Table()
        t.g.p[0].human = True
        self.rig = t.put("Dredge Barge", 0)              # Muscle 2
        self.who = [t.guy("G%d" % i, s, 3) for i, s in enumerate(guys)]
        self.need = t.g.crew_need(self.rig)
        return t

    def run_it(self, t, *picks):
        """Answers pick_crew by hand; what it asked, and what it returned."""
        it, asked, v = t.g.pick_crew(0, self.rig.uid), [], None
        try:
            q = next(it)
            for p in picks:
                asked.append(q)
                q = it.send(p)
            asked.append(q)
        except StopIteration as e:
            v = e.value
        return asked, v

    def test_a_second_choice_only_when_there_is_one(self):
        t = self.table(2, 3)
        self.assertEqual([o["tag"] for o in t.g.crews(0)], ["crew", "crewpick"])
        t = self.table(2)
        self.assertEqual([o["tag"] for o in t.g.crews(0)], ["crew"])

    def test_the_rival_is_not_asked(self):
        t = self.table(2, 3)
        t.g.p[0].human = False
        self.assertEqual([o["tag"] for o in t.g.crews(0)], ["crew"])

    def test_the_one_you_name_goes(self):
        t = self.table(self_need(), 5)
        asked, done = self.run_it(t, self.who[1].uid)
        self.assertTrue(done)
        self.assertEqual((self.who[0].tapped, self.who[1].tapped, self.rig.crewed), (False, True, True))
        self.assertIn("Who works Dredge Barge?", asked[0]["prompt"])

    def test_nobody_after_all(self):
        t = self.table(1, 1, 1)
        asked, done = self.run_it(t, self.who[2].uid, None)
        self.assertIs(done, False)
        self.assertIn("G2: 1 so far", asked[1]["prompt"])
        self.assertFalse(any(w.tapped for w in self.who) or self.rig.crewed)

    def test_whoever_was_not_needed_stays_free(self):
        t = self.table(1, 4)
        self.run_it(t, self.who[0].uid, self.who[1].uid)
        self.assertEqual((self.who[0].tapped, self.who[1].tapped, self.rig.crewed), (False, True, True))


def self_need():
    return int(named("Dredge Barge")["crew"])


class IdleRust(unittest.TestCase):
    def pick(self, name):
        t = Table()
        x = t.put(name, 0)
        x.rust = 3
        for _ in range(4):
            t.put("Silt", 0) if "Silt" in {c["name"] for c in CARDS.values()} else None
        opts = [{"label": "scrub", "value": ("scrub", x.uid, 1), "uid": x.uid, "tag": "scrub"}, {"label": "End", "value": ("end",), "tag": "end"}]
        return B._main(t.g, 0, opts)

    def test_old_billboard_is_left_alone(self):
        self.assertEqual(self.pick("Old Billboard"), 1)

    def test_one_that_still_works_is_scrubbed(self):
        self.assertEqual(self.pick("Signal Fire"), 0)


class Scrounging(unittest.TestCase):
    def table(self, human):
        t = Table(["Salvage Diver"])
        t.me.human = human
        t.me.deck[:4] = [named(n)["id"] for n in ("Bilge Rat", "Silt Up", "Ox-Team Driver", "Flake Scraper")]
        t.do("Cast Salvage Diver")
        return t

    def test_you_are_shown_what_you_looked_at(self):
        t = self.table(True)
        self.assertIn("You see Bilge Rat, Silt Up, Ox-Team Driver, Flake Scraper. No Gear and no Site among them", t.g.pending["prompt"])
        self.assertEqual([o["label"] for o in t.g.pending["options"]], ["Take nothing"])
        t.rest()
        self.assertTrue(t.said("scrounges and takes nothing"))

    def test_the_rival_is_not_held_up_and_the_log_says_so(self):
        t = self.table(False)
        self.assertEqual(t.g.pending["kind"], "main")
        self.assertTrue(t.said("scrounges and takes nothing"))


class LeftOpen(unittest.TestCase):
    """0.4.20 by hand: The Choir sent twelve at 15 Life, counting on three of mine to die. One did, and the rest won me the game."""

    def fight(self, on):
        B.COUNT_SPARED = on
        try:
            t = Table()
            t.g.p[0].life, t.g.p[1].life = 4, 7
            mine = [t.guy("M%d" % i, *x) for i, x in enumerate([(4, 2), (3, 4), (4, 1)])]
            for i, x in enumerate([(4, 1), (3, 1)]):
                t.guy("T%d" % i, *x, 1)
            return B._best_fight(t.g, 0, mine)[0]
        finally:
            B.COUNT_SPARED = True

    def test_it_does_not_bet_the_game_on_your_losses(self):
        self.assertEqual(len(self.fight(False)), 3)
        self.assertEqual(self.fight(True), [])


if __name__ == "__main__":
    unittest.main()

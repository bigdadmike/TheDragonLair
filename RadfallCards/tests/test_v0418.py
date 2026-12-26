"""RADFALL card game 0.4.18 (Duet, GEM-698): a rival with nothing left to lose attacks, a rival that can win this turn does, a Rig is not worked
for nothing after the fight, and Enter presses what is lit."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_v0415 import B, C, CARDS, X, fight_question, named, window
from test_v0417 import Table

WAGON = "Hay Wain"                                       # a plain Rig, Muscle 2


def seat(brain="thick", life=30, foe_life=30):
    t = Table()
    t.g.brains = (brain, brain)
    t.me.life, t.foe.life = life, foe_life
    return t


class LastThrow(unittest.TestCase):
    """Item 1: a rival that loses for sure by staying home sends everybody."""

    def lost(self, brain="thick"):
        t = seat(brain, life=4)
        for n in ("One", "Two"):
            t.guy(n, 2, 2)
        for n in ("Ox", "Bull", "Ram", "Boar"):          # four big ones against two at home: at least 12 gets through
            t.guy(n, 6, 6, 1)
        return t

    def test_everybody_goes(self):
        for brain in ("story", "thick", "master"):
            t = self.lost(brain)
            self.assertTrue(B._doomed(t.g, 0))
            self.assertEqual(sorted(fight_question(t.g)), ["One", "Two"], brain)

    def test_0417_sat_and_waited(self):
        t = self.lost()
        try:
            B.LAST_THROW = False
            self.assertEqual(fight_question(t.g), [])
        finally:
            B.LAST_THROW = True

    def test_enough_blockers_at_home_is_not_lost(self):
        t = self.lost()
        t.guy("Three", 2, 2)
        t.guy("Four", 2, 2)
        self.assertFalse(B._doomed(t.g, 0))
        self.assertEqual(fight_question(t.g), [])

    def test_blockers_that_cant_reach_do_not_count(self):
        t = seat(life=5)
        for n in ("One", "Two", "Three"):
            t.guy(n, 2, 2)
        t.guy("Kite", 6, 6, 1, "Aloft")
        self.assertTrue(B._doomed(t.g, 0))
        t.guy("Lookout", 1, 1, 0, "Spotter")
        self.assertFalse(B._doomed(t.g, 0))

    def test_the_best_blocks_are_found(self):
        """The Lookout must take the flyer and the other one the walker: a blocker put in the wrong place first is moved."""
        t = seat(life=5)
        t.guy("Lookout", 1, 1, 0, "Spotter")
        t.guy("One", 1, 1)
        t.guy("Walker", 7, 7, 1)
        t.guy("Kite", 6, 6, 1, "Aloft")
        self.assertFalse(B._doomed(t.g, 0))

    def test_a_card_that_could_still_save_it_counts(self):
        t = self.lost()
        t.me.hand = [named("Lock the Stair")["id"]]      # nobody can attack that turn
        self.assertFalse(B._doomed(t.g, 0))
        t.me.hand = [named("Old-World Medkit")["id"]]
        t.me.life = 1
        self.assertTrue(B._doomed(t.g, 0))               # a Stockpile card in a hand with no Chief in play saves nobody

    def test_a_rig_that_could_be_worked_counts(self):
        t = seat(life=4)
        t.guy("One", 2, 2)
        t.guy("Ox", 6, 6, 1)
        t.guy("Bull", 6, 6, 1)
        self.assertTrue(B._doomed(t.g, 0))
        t.put(WAGON)
        self.assertFalse(B._doomed(t.g, 0))

    def test_they_must_pay_our_gate_too(self):
        t = self.lost()
        for x in [x for x in t.g.mine(1) if x.kind == "Site"]:
            t.g.board.remove(x)
        t.put("Warden Brigg, Gate Sergeant", 0).tapped = True      # Ma Malcolm & Brigg until 12-23: her toll holds only while she is ready now
        self.assertFalse(B._doomed(t.g, 0))              # not a Site over there to pay with

    def test_the_last_push_is_counted(self):
        t = seat(life=6)
        t.guy("Ox", 5, 5, 1)
        self.assertFalse(B._doomed(t.g, 0))
        t.g.turn_no = 29 if t.g.turn_no % 2 else 30      # their next strike is the Push's first or later
        self.assertTrue(B._doomed(t.g, 0))

    def test_a_body_at_home_comes_before_the_toll(self):
        t = Table(["Copper Bus Crawler"], sites=0)
        t.g.brains = ("thick", "thick")
        t.put("Warden Brigg, Gate Sergeant", 1).tapped = True
        cost = C.mv(named("Copper Bus Crawler"))
        f = t.g.wanted(0)[0]
        for _ in range(cost):
            t.g.enter(CARDS[t.g.factions[f]["basic"]], 0).tapped = False
        t.guy("One", 2, 2)
        t.guy("Ox", 6, 6, 1)
        t.guy("Bull", 6, 6, 1)
        t.me.life = 5
        t.labels()
        if not any(o["tag"] == "cast" for o in t.g.pending["options"]):
            self.skipTest("this seat can't pay for a Trooper")
        self.assertEqual(t.g.pending["options"][B.choose(t.g)]["tag"], "cast")


class SureWin(unittest.TestCase):
    """The stretch: the same reasoning for a rival that can win this turn."""

    def drover(self, brain="thick"):
        """Garrick gives everybody +1 as they go: five of 1 strike and Garrick against two blockers."""
        t = seat(brain, foe_life=6)
        t.put("Garrick Salt, Old Drover")
        for i in range(5):
            t.guy("Raider %d" % i, 1, 1)
        t.guy("Wall A", 4, 9, 1)
        t.guy("Wall B", 4, 9, 1)
        return t

    def test_strikes_they_add_to_one_another_count(self):
        t = self.drover()
        self.assertEqual(len(fight_question(t.g)), 6)

    def test_0417_missed_it(self):
        t = self.drover()
        try:
            B.COUNT_TOGETHER = False
            self.assertLess(len(fight_question(t.g)), 6)
        finally:
            B.COUNT_TOGETHER = True

    def test_it_fights_before_it_spends(self):
        t = self.drover()
        t.me.hand = [named("Glare Spotter")["id"]]
        t.labels()
        self.assertEqual(t.g.pending["options"][B.choose(t.g)]["tag"], "fight")

    def test_a_rig_they_could_still_work_is_counted(self):
        t = seat(foe_life=4)
        t.guy("Ox", 4, 4)
        t.guy("Ram", 4, 4)
        t.guy("Wall", 1, 9, 1)
        self.assertTrue(B._sure(t.g, 0, [x for x in t.g.survivors(0)], 2))
        t.put(WAGON, 1)
        self.assertFalse(B._sure(t.g, 0, [x for x in t.g.survivors(0)], 2))

    def test_the_chief_by_the_reckoning(self):
        t = seat(foe_life=30)
        t.foe.reck = 11
        x = t.guy("Head", 4, 4, 0, "Aloft")
        x.slot, x.owner = "chief", 0
        t.guy("Wall", 1, 9, 1)
        self.assertEqual(fight_question(t.g), ["Head"])

    def test_a_win_that_better_blocks_would_stop_is_not_counted(self):
        """By hand, 0.4.18: twelve Raiders came for a win that was only there if I blocked the small ones."""
        t = seat(foe_life=6)
        for n in ("Ox", "Ram"):
            t.guy(n, 5, 5)
        for n in ("Mite", "Midge"):
            t.guy(n, 1, 1)
        for n in ("Wall A", "Wall B"):
            t.guy(n, 2, 4, 1)
        xs = t.g.survivors(0) + t.g.survivors(1)
        F = {x.uid: (t.g.blow(x), B._left(t.g, x), B._prize(t.g, x), False) for x in xs}
        F["can"] = {(b.uid, a.uid): True for b in t.g.survivors(1) for a in t.g.survivors(0)}
        through = lambda: B._clash(t.g, t.g.survivors(0), t.g.survivors(1), 6, 0, F)[0]
        self.assertEqual(through(), 2)                   # the walls stand in front of the Ox and the Ram
        try:
            B.REBLOCK = False
            self.assertGreaterEqual(through(), 6)
        finally:
            B.REBLOCK = True

    def test_the_gate_tax_is_paid_for(self):
        t = self.drover()
        t.put("Warden Brigg, Gate Sergeant", 1).tapped = True
        ready = [x for x in t.g.mine(0) if t.g.attack_ok(x)]
        self.assertIsNone(B._sure(t.g, 0, ready, 2))
        self.assertTrue(B._sure(t.g, 0, ready, 6))


class RigAfterTheFight(unittest.TestCase):
    """Item 2."""

    def after(self, *hand):
        t = Table(list(hand))
        t.rig = t.put(WAGON)
        t.guy("Scrapper", 3, 3)
        t.guy("Runner", 1, 1)
        self.assertTrue(any("Work " + WAGON in l for l in [o["label"] for o in t.g.crews(0)]))
        t.fight("Runner").rest()
        self.assertEqual(t.g.pending["kind"], "main")
        return t

    def offered(self, t):
        return any(o["tag"] == "crew" for o in t.g.pending["options"])

    def test_before_the_fight_it_is_offered(self):
        t = Table()
        t.put(WAGON)
        t.guy("Scrapper", 3, 3)
        t.guy("Runner", 1, 1)
        t.do("Scrub") if any("Scrub" in l for l in t.labels()) else None
        self.assertTrue(self.offered(t))

    def test_after_the_fight_it_is_not(self):
        t = self.after()
        self.assertFalse(self.offered(t))
        self.assertIn("fight is over", X.why_still(t.g, 0, t.rig))

    def test_unless_something_we_can_pay_for_wants_a_survivor(self):
        for name in ("Green Sky Night", "Cloning Vat", "Rootfolk Grafter", "The Long Haul"):
            t = self.after(name)
            if any(o.get("card") and o["card"]["name"] == name for o in t.g.pending["options"]):
                self.assertTrue(self.offered(t), name)
            else:
                t.g.p[0].keys = 9                        # a Stockpile card held in hand by the test: the rule itself is asked
                self.assertTrue(t.g.still_works(t.rig.uid, [{"card": named(name)}]), name)

    def test_unless_somebody_can_be_given_up(self):
        t = Table()
        t.put("Salvage Yard")
        t.rig = t.put(WAGON)
        t.guy("Scrapper", 3, 3)
        t.guy("Runner", 1, 1)
        t.fight("Runner").rest()
        self.assertTrue(self.offered(t))

    def test_the_next_turn_it_is_offered_again(self):
        t = self.after()
        t.do("End the turn")
        t.begin().rest()
        self.assertFalse(t.g.fights_done)
        self.assertTrue(self.offered(t))

    def test_the_defender_may_still_work_one(self):
        t = Table()
        t.put(WAGON, 1)
        t.guy("Scrapper", 3, 3, 1)
        t.guy("Runner", 1, 1)
        t.fight("Runner")
        while t.g.pending["kind"] != "main" and not (t.g.pending["pid"] == 1 and self.offered(t)):
            t.g.answer([] if t.g.pending["multi"] else 0)
        self.assertEqual(t.g.pending["pid"], 1)


class ByHand(unittest.TestCase):
    """What Dexter's game of 0.4.17 turned up."""

    def asked(self, wall):
        """How often seat 0 is asked while one flyer comes in, with a Medkit it could use each time."""
        t = Table()
        t.g.p[0].human = True
        t.g.p[0].hand = [named("Clean Water")["id"]]
        if wall:
            t.guy("Wall", 1, 9, 0)
        t.guy("Runner", 3, 3, 1)
        t.begin(1)
        while t.g.pending["kind"] != "main" or t.g.pending["pid"] != 1:
            t.g.answer([] if t.g.pending["multi"] else 0)
        for x in t.g.mine(0):
            x.tapped = False
        t.fight("Runner")
        said = []
        while t.g.pending["pid"] == 0:
            said.append(t.g.pending["kind"])
            t.g.answer(0)
        return said

    def test_nobody_is_asked_the_same_thing_twice(self):
        self.assertEqual(self.asked(False), ["respond"])
        self.assertEqual(self.asked(True), ["respond", "block", "respond"])

    def test_a_key_is_not_spent_on_a_small_one(self):
        t = seat(foe_life=30)
        flare = named("Emergency Flare")
        t.guy("Small", 1, 1, 1)
        self.assertLess(B._line_use(t.g, 0, flare), 0)
        t.guy("Big", 4, 3, 1)
        self.assertGreater(B._line_use(t.g, 0, flare), 3)
        t.foe.life = 3
        self.assertGreater(B._line_use(t.g, 0, flare), 50)

    def test_the_card_file(self):
        self.assertIn("Spend it only on Rigs.", named("Fuel Depot")["print"])
        self.assertTrue(named("Lead-Lined Coffin")["print"].split("\n")[0].endswith("when the turn ends."))
        self.assertEqual(C.RULES["last_push"], {"from_round": 15, "strike": 1, "every": 2})


class Enter(unittest.TestCase):
    """Item 3 and NetRunner's find: Enter presses the lit button."""

    def test_the_window(self):
        out = window(
            "import pygame\n"
            "app.FIGHT_GUARD_MS=0;app.waiting=None\n"
            "class Out(Exception):pass\n"
            "def stop(*a):raise Out\n"
            "def key(k):\n"
            "    pygame.event.clear();pygame.event.post(pygame.event.Event(pygame.KEYDOWN,key=k,unicode='',mod=0))\n"
            "    real=app.tick;app.tick=stop\n"
            "    try:app.loop()\n"
            "    except Out:pass\n"
            "    app.tick=real\n"
            "E=pygame.K_RETURN\n"
            "key(E);assert app.stage=='welcome'\n"
            "app.pick.update(diff='thick',dice='game',you=ks[0]);key(E);assert app.stage=='welcome'\n"
            "app.pick['rival']=ks[1];app.draw();app.help=True;key(E);assert app.stage=='welcome';app.help=False\n"
            "key(E);assert app.stage=='table' and app.g is not None\n"
            "n=0;seen=set()\n"
            "for _ in range(4000):\n"
            "    g=app.g\n"
            "    if g.pending is None or n>1 and len(seen)==2:break\n"
            "    app.acting=False;d=g.pending;me=g.p[d['pid']].human\n"
            "    if me and d['kind']=='respond' and d['prompt'].startswith('Blocks are set'):\n"
            "        app.draw();key(E);assert g.pending is not d,d['prompt'];n+=1\n"
            "    elif me and d['kind'] in ('block','main') and d['kind'] not in seen:\n"
            "        seen.add(d['kind']);app.draw();key(E);assert g.pending is d,d['kind']\n"
            "    else:g.answer(B.choose(g))\n"
            "assert n and len(seen)==2,(n,seen);print('ok')\n")
        self.assertIn("ok", out)

    def test_a_long_line_is_not_cut(self):
        """NetRunner, 0.4.17: the list cut off "You may put it on the"."""
        out = window(
            "app.pick.update(diff='thick',dice='game',you=ks[0],rival=ks[1]);app.start()\n"
            "while app.g.pending['kind']!='main' or not app.g.p[app.g.pending['pid']].human: app.g.answer(B.choose(app.g))\n"
            "app.acting=False\n"
            "app.g.pending['options'][:]=[{'label':\"Use Forecast Desk: look at the top card of target player's deck. You may put it on the bottom.\",'value':('x',),'tag':'x'}]\n"
            "said=[];real=app.text\n"
            "app.text=lambda s,*a,**k:(said.append(s),real(s,*a,**k))[1]\n"
            "app.draw();assert any(l.endswith('bottom.') for l in said),said;print('whole')\n")
        self.assertIn("whole", out)


if __name__ == "__main__":
    unittest.main()

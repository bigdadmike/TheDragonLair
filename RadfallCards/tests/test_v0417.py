"""RADFALL card game 0.4.17 (Duet, GEM-691): every line on every card is carried out, The Last Push, and a rival that keeps its toll money.

Cards at the table: each test lays one table, plays the card the way a player would (the same questions, answered by their words), and looks at what happened."""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_v0415 import B, C, CARDS, DECKS, E, FAC, KEYS, S, X, bare, body, named, new, to


def words(*path):
    with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), *path), encoding="utf-8") as f:
        return f.read()


class Table:
    """Seat 0's Main step on an empty table: six Sites of every kind on both sides, the hands you name, no Stockpiles."""

    def __init__(self, hand=(), theirs=(), seed=5, sites=6):
        g = self.g = bare(to(new(seed=seed), "main"))
        for pid, cards in ((0, hand), (1, theirs)):
            pl = g.p[pid]
            pl.hand, pl.vault, pl.life, pl.rads, pl.keys = [named(n)["id"] for n in cards], [], 30, 0, 0
            pl.cit, pl.ground = {}, {}
            for f in FAC.values():
                for _ in range(sites):
                    g.enter(CARDS[f["basic"]], pid).tapped = False
        self.me, self.foe = g.p

    def put(self, name, pid=0, on=None):
        x = self.g.enter(named(name), pid)
        x.sick, x.tapped = False, False
        if on is not None:
            x.att = on.uid
        return x

    def guy(self, name, p, t, pid=0, *words):
        return body(self.g, pid, name, p, t, keywords=list(words))

    def again(self):
        """The Main step's list, made again from the table as it is now. What the engine added itself (a Debt to clear) is kept."""
        g = self.g
        pid = g.pending["pid"]
        own = [o for o in g.pending["options"] if o["tag"] in ("debtrad", "fight")]
        if own and (g.extra_fights or own[0]["tag"] == "debtrad"):
            return
        g.pending["options"][:] = (g.castable(pid, "main") + g.equips(pid) + g.abilities(pid, "main") + g.crews(pid) + g.scrubs(pid) + g.lifts(pid) + g.own_ways(pid)
                                   + ([{"label": "Fight: choose attackers", "value": ("fight",), "tag": "fight"}] if g.can_attack(pid) else [])
                                   + [{"label": "End the turn", "value": ("end",), "tag": "end"}])

    def labels(self):
        if self.g.pending["kind"] == "main":
            self.again()
        return [o["label"] for o in self.g.pending["options"]]

    def do(self, *words):
        """Answer with the option that holds these words. Questions in between that offer a pass are passed."""
        for w in words:
            for _ in range(20):
                assert self.g.pending is not None, (w, self.g.over, self.g.log[-6:])
                d, ls = self.g.pending, self.labels()
                i = next((i for i, l in enumerate(ls) if w in l), None)
                if i is not None:
                    self.g.answer([i] if d["multi"] else i)
                    break
                assert d["multi"] or d["options"][0]["tag"] in ("pass", "no", "keep", "life"), (w, d["prompt"], ls[:12])
                self.g.answer([] if d["multi"] else 0)
            else:
                raise AssertionError((w, self.labels()))
        return self

    def rest(self):
        """Pass every question until somebody's Main step, or the end of the turn."""
        for _ in range(60):
            d = self.g.pending
            if d is None or d["kind"] == "main":
                return self
            self.g.answer([] if d["multi"] else 0)
        raise AssertionError(d["prompt"])

    def begin(self, pid=0):
        """The next turn that belongs to pid starts."""
        g = self.g
        g.over = None
        g.turn_no += 2 if g.turn == pid else 1
        g.turn = pid
        g._gen = g._turn(False)
        g._advance(None)
        return self

    def fight(self, *names):
        """Seat whose Main step it is sends these, and nobody blocks or answers unless a test says so."""
        self.do("Fight")
        d = self.g.pending
        self.g.answer([i for i, o in enumerate(d["options"]) if any(n in o["label"] for n in names)])
        return self

    def kill(self, x):
        """Something destroys x, and everything that sets off runs."""
        g = self.g
        for gen in (g.destroy(x, "a test"), g.settle()):
            g.over, g._gen = None, gen
            g._advance(None)
        g.over = None

    def named(self, name, pid=None):
        return next(x for x in self.g.board if x.name == name and (pid is None or x.ctrl == pid))

    def has(self, name, pid=None):
        return any(x.name == name and (pid is None or x.ctrl == pid) for x in self.g.board)

    def said(self, words):
        return any(words in l for l in self.g.log)


class Base(unittest.TestCase):
    pass


class NoIdleLines(Base):
    def test_every_card_runs_in_full(self):
        self.assertEqual([c["name"] for c in CARDS.values() if C.unsupported_bits(c)], [])

    def test_each_of_the_lines_belongs_to_one_reading(self):
        """No line is read two ways: a wide pattern must not take another card's words."""
        for c in CARDS.values():
            for e in c["effects"]:
                if e["do"] == "text":
                    t = " ".join(e["args"])
                    self.assertLessEqual(len([k for k in C.MORE if C.TEXT[k].match(t)]), 1, (c["name"], t))


class GateCaptain(Base):
    """Gandor, 09:12: before every other line."""

    def table(self):
        t = Table(["The Last Gate-Captain"])
        t.small, t.big = t.put("Glow-Touched Drifter", 1), t.guy("Big", 3, 3, 1)
        t.kid = t.put("Roof Listener", 1)
        t.do("Cast The Last Gate-Captain").rest()
        return t

    def test_he_locks_away_the_small_ones(self):
        t = self.table()
        self.assertFalse(t.has("Glow-Touched Drifter") or t.has("Roof Listener"))
        self.assertTrue(t.has("Big"))
        self.assertEqual(sorted(CARDS[c]["name"] for c in t.foe.exile), ["Glow-Touched Drifter", "Roof Listener"])

    def test_they_come_back_to_their_owner_when_he_goes(self):
        t = self.table()
        t.kill(t.named("The Last Gate-Captain"))
        self.assertTrue(t.has("Glow-Touched Drifter", 1) and t.has("Roof Listener", 1))
        self.assertEqual(t.foe.exile, [])

    def test_a_token_is_gone_for_good_and_a_chief_goes_home(self):
        t = Table(["The Last Gate-Captain"])
        g = t.g
        tok = body(g, 1, "Sapling", 1, 1)
        tok.token = True
        home = E.Game(DECKS["hollow"], DECKS["road"], names=("A", "B"), seed=1, cards=CARDS, factions=FAC, humans=(False, False)).p[1].cit
        chief_id = home["chief"]["id"]
        t.foe.cit = home
        home["chief"]["state"] = "play"
        c = g.enter(CARDS[chief_id], 1, slot="chief")
        c.tp = 1 - g.stats(c)[0]
        t.do("Cast The Last Gate-Captain").rest()
        self.assertNotIn(tok, g.board)
        self.assertNotIn(c, g.board)
        self.assertEqual(t.foe.cit["chief"]["state"], "zone")
        self.assertEqual(t.foe.exile, [])
        cap = next(x for x in g.board if x.name == "The Last Gate-Captain")
        self.assertEqual(cap.holds, [])

    def test_the_rooted_stay(self):
        t = Table(["The Last Gate-Captain"])
        t.guy("Stump", 1, 1, 1, "Rooted")
        t.do("Cast The Last Gate-Captain").rest()
        self.assertTrue(t.has("Stump"))


class Starters(Base):
    """The other twelve lines a new player can be handed, in Gandor's order."""

    def test_lead_cellar(self):
        t = Table()
        t.put("Lead Cellar")
        t.guy("One", 1, 1)
        t.g.add_rads(0, 11, "a test")
        t.g.check()
        self.assertIsNone(t.g.over)
        t.begin().do("One")                                  # at the start of the turn somebody goes
        self.assertFalse(t.has("One"))
        next(x for x in t.g.board if x.name == "Lead Cellar").rust = 3        # Seized, it holds nothing back
        t.g.check()
        self.assertEqual(t.g.over["winner"], 1)

    def test_silica_duelist_strikes_first(self):
        t = Table()
        t.put("Silica Duelist")
        them = t.guy("Glass Jaw", 5, 3, 1)
        t.fight("Silica Duelist").do("Glass Jaw").rest()
        self.assertTrue(t.has("Silica Duelist"))
        self.assertNotIn(them, t.g.board)

    def test_glass_stalker_slips_past_spotters(self):
        t = Table()
        a, spot, plain = t.put("Glass-Stalker"), t.guy("Eyes", 2, 2, 1, "Spotter"), t.guy("Plain", 2, 2, 1)
        self.assertFalse(t.g.can_block(spot, a))
        self.assertTrue(t.g.can_block(plain, a))

    def test_miri_moves_a_rust_counter(self):
        t = Table()
        t.put("Scale-Scraper Miri")
        who = t.guy("Bearer", 2, 2)
        mine, theirs = t.put("Lead Apron", 0, who), t.put("Wind-Wall", 1)
        mine.rust = 1
        t.do("Use Scale-Scraper Miri", "Lead Apron", "Wind-Wall").rest()
        self.assertEqual((mine.rust, theirs.rust), (0, 1))

    def test_the_cooperage_gate_turns_gear_into_resources(self):
        t = Table(sites=0)
        t.put("The Cooperage Gate")
        t.put("Lead Apron", 0, t.guy("Bearer", 2, 2))
        i = next(l for l in t.labels() if "The Cooperage Gate" in l)
        t.do(i)
        while t.g.pending["kind"] != "main":
            t.g.answer(0)
        self.assertFalse(t.has("Lead Apron"))
        self.assertEqual(len(t.me.pool), 2)
        t.do("End the turn")
        t.begin()
        self.assertEqual(t.me.pool, [])

    def test_the_auctioneer_turns_over_both_decks_and_sells_one(self):
        t = Table()
        t.put("The Auctioneer")
        t.foe.deck.insert(0, named("Wind-Wall")["id"])
        t.me.deck.insert(0, named("Big Rig")["id"] if any(c["name"] == "Big Rig" for c in CARDS.values()) else t.me.deck[0])
        n = len(t.foe.deck)
        t.begin().rest()
        self.assertEqual(len(t.me.auction), 2)
        lab = next(l for l in t.labels() if "Wind-Wall" in l)
        spent = lambda: sum(1 for x in t.g.board if x.kind == "Site" and x.ctrl == 0 and x.tapped)
        was = spent()
        t.do(lab).rest()
        self.assertTrue(t.has("Wind-Wall", 0))
        self.assertEqual(spent() - was, 4)                   # 2, and 2 more
        self.assertEqual(len(t.foe.deck), n - 1)
        self.assertFalse(any("Auction" in l or "Turned over" in l for l in t.labels()), "one of them, not both")

    def test_glassfall_oracle_buries_their_next_card(self):
        t = Table(["Glassfall Oracle"])
        top = t.foe.deck[0]
        t.do("Cast Glassfall Oracle", "bottom").rest()
        self.assertEqual(t.foe.deck[-1], top)

    def test_sister_kel_stacks_a_deck(self):
        t = Table()
        t.put("Sister Kel, Psion of the Ashfield")
        a, b, c = t.foe.deck[:3] = [named(n)["id"] for n in ("Wind-Wall", "Lead Apron", "Fissure Jumper")]
        t.do("Use Sister Kel", "B's deck", "Fissure Jumper", "Lead Apron").rest()
        self.assertEqual(t.foe.deck[:3], [c, b, a])

    def test_filter_mask_lead_apron_and_glass_plate_take_one_rad_off(self):
        """Gandor, 12-22 12:46: 1 less each time (0.4.17 stopped them all)."""
        for name, on in (("Filter Mask", "hit"), ("Lead Apron", "tap"), ("Fused Glass Plate", "tap")):
            t = Table()
            x = t.guy("Bearer", 2, 2)
            t.put(name, 0, x)
            t.g._gen = t.g.effect({"on": on, "do": "rads", "args": ["2", "self"]}, 0, x, x.card, {})
            t.g._advance(None)
            t.g.over = None
            self.assertEqual(t.me.rads, 1, name)

    def test_spire_signet_hides_its_bearer_from_their_tactics_only(self):
        t = Table(["Burn Across"], ["Burn Across"])
        x = t.guy("Bearer", 2, 2)
        t.put("Spire Signet", 0, x)
        self.assertTrue(t.g.hidden_from(x, 1, named("Burn Across")))
        self.assertFalse(t.g.hidden_from(x, 0, named("Burn Across")))
        self.assertFalse(t.g.hidden_from(x, 1, named("Wick, the Woken Furnace")))
        t.do("Cast Burn Across", "Bearer")                   # your own still can


class Rads(Base):
    def test_rad_suit_and_sealed_suit(self):
        t = Table()
        t.put("Rad-Suit", 0, t.guy("Bearer", 2, 2))
        t.g.add_rads(0, 3, "a test")
        self.assertEqual(t.me.rads, 2)                       # 1 less each time (Gandor, 12-22 12:46)
        self.assertIsNotNone(t.g.own_line(t.put("Sealed-Suit Patrol"), "no_rads_self"))

    def test_shade_cloth_weaver_stops_the_next_lot_once(self):
        t = Table(["Shade-Cloth Weaver"])
        t.do("Cast Shade-Cloth Weaver").rest()
        t.g.add_rads(0, 3, "a test")
        t.g.add_rads(0, 1, "a test")
        self.assertEqual(t.me.rads, 1)

    def test_rad_eater_grows_on_what_it_eats(self):
        t = Table(["Rad-Eater"])
        t.me.rads = 5
        t.do("Cast Rad-Eater", "2").rest()
        x = next(x for x in t.g.board if x.name == "Rad-Eater")
        self.assertEqual((t.me.rads, t.g.stats(x)), (3, (4, 4)))

    def test_nera_harrow_and_the_glow_answers(self):
        t = Table()
        t.put("Changed Matriarch Nera")
        a = t.guy("One", 1, 1)
        t.me.rads = 7
        self.assertEqual(t.g.stats(a), (3, 3))
        t.put("Hotspot Harrow")
        t.put("The Glow Answers")
        t.g.add_rads(1, 2, "a test")
        self.assertEqual((t.me.life, t.foe.life, t.foe.rads), (32, 28, 2))

    def test_hotspot_seer(self):
        t = Table()
        t.put("Hotspot Seer")
        top, n = t.me.deck[0], len(t.me.hand)
        t.begin().do("take it").rest()
        self.assertEqual(t.me.rads, 1)
        self.assertEqual(t.me.hand[n], top)

    def test_the_ground_remembers(self):
        t = Table(["The Ground Remembers"])
        t.guy("Brute", 4, 4, 1)
        t.do("Cast The Ground Remembers", "Brute").rest()
        self.assertFalse(t.has("Brute"))
        self.assertEqual(t.foe.rads, 4)

    def test_green_sky_night_and_green_rot(self):
        t = Table(["Green Sky Night", "Green Rot"])
        for i in range(3):
            t.guy("Mine%d" % i, 1, 1)
        t.guy("Theirs", 2, 2, 1)
        t.do("Cast Green Sky Night").rest()
        self.assertEqual(t.foe.rads, 3)
        t.do("Cast Green Rot", "Theirs").rest()
        self.assertFalse(t.has("Theirs"))
        self.assertEqual(t.foe.life, 33)

    def test_overload_asks_for_x_and_burns_everybody(self):
        t = Table(["Overload"])
        t.guy("Small", 2, 2)
        t.guy("Large", 4, 4, 1)
        t.do("Cast Overload", "X is 3").rest()
        self.assertFalse(t.has("Small"))
        self.assertTrue(t.has("Large"))
        self.assertEqual((t.me.life, t.foe.life, t.me.rads), (27, 27, 3))

    def test_wick_and_the_psion_circle_spend_rads(self):
        t = Table()
        t.put("Wick, the Woken Furnace")
        t.put("Psion Circle")
        self.assertFalse(any("Use Wick" in l or "Use Psion Circle" in l for l in t.labels()))
        t.me.rads, n = 3, len(t.me.hand)
        t.do("Use Wick", "B (").rest().do("Use Psion Circle").rest()
        self.assertEqual((t.me.rads, t.foe.life, len(t.me.hand)), (0, 28, n + 1))

    def test_the_quarantined_psion_bars_the_big_spells(self):
        t = Table()
        t.put("The Quarantined Psion", 1)
        t.me.rads = 5
        t.me.hand = [named("Second Planting")["id"], named("Fissure Jumper")["id"], named("Hit the Road")["id"]]
        ls = " ".join(t.labels())
        self.assertIn("Fissure Jumper", ls)
        self.assertNotIn("Cast Hit the Road", ls)
        t.me.rads = 4
        self.assertIn("Cast Hit the Road", " ".join(t.labels()))

    def test_kettle_and_harrow_let_a_debt_go_for_a_rad(self):
        t = Table()
        t.put("Kettle & Harrow, Rad Lenders", 1)
        t.me.debt = 2
        t.begin().rest()
        self.assertEqual(t.me.debt, 1)                       # it paid at the start of the turn, as ever
        t.me.debt = 2
        t.do("Clear 1 Debt").rest()
        self.assertEqual((t.me.debt, t.me.rads), (1, 1))

    def test_seal_the_hotspot(self):
        t = Table(["Seal the Hotspot"])
        t.put("Hotspot Harrow", 1)
        t.guy("Plain", 2, 2, 1)
        t.foe.rads = 5
        t.do("Cast Seal the Hotspot")
        self.assertFalse(any("Plain" in l for l in t.labels()))
        t.do("Hotspot Harrow").rest()
        self.assertFalse(t.has("Hotspot Harrow"))
        self.assertEqual(t.foe.rads, 3)
        self.assertEqual(len(t.foe.exile), 1)


class Fights(Base):
    def test_who_can_stand_in_front(self):
        t = Table()
        j, cart = t.put("Fissure Jumper"), t.put("False-Bottom Cart")
        big, small = t.guy("Big", 3, 3, 1), t.guy("Small", 2, 2, 1)
        g = t.g
        self.assertEqual([g.can_block(big, j), g.can_block(small, j)], [False, True])
        self.assertTrue(g.can_block(small, cart))
        t.put("Spare Fuel Bladder", 0, cart)
        self.assertFalse(g.can_block(small, cart))

    def test_run_the_toll_before_anybody_blocks(self):
        t = Table(["Run the Toll"])
        t.guy("Runner", 4, 4)
        t.guy("Wall", 1, 9, 1)
        t.fight("Runner")
        self.assertIn("Before anybody blocks", t.g.pending["prompt"])
        t.do("Run the Toll", "Runner").rest()
        self.assertEqual(t.foe.life, 26)

    def test_clean_manifest(self):
        t = Table(["Clean Manifest"])
        x = t.guy("Courier", 3, 3)
        w = t.guy("Wall", 1, 9, 1)
        t.do("Cast Clean Manifest", "Courier").rest()
        self.assertFalse(t.g.can_block(w, x))
        self.assertTrue(t.g.hidden_from(x, 1, None))
        t.fight("Courier").rest()
        self.assertEqual(t.foe.life, 27)

    def test_the_malcolms_gate(self):
        t = Table()
        t.put("Ma Malcolm & Brigg, Licensed Toll", 1)
        t.guy("One", 2, 2)
        t.guy("Two", 2, 2)
        self.assertEqual(t.g.gate_tax(0), 1)
        t.fight("One", "Two").rest()
        self.assertTrue(t.said("pays {2} at the gate") or t.said("pays 2 at the gate"))

    def test_red_annie_leads_the_quick(self):
        t = Table()
        annie, quick, slow = t.put("Red Annie, Outrider Captain"), t.guy("Quick", 2, 2, 0, "Outrider"), t.guy("Slow", 2, 2)
        self.assertEqual([t.g.stats(x)[0] for x in (annie, quick, slow)], [5, 3, 2])

    def test_wind_wall(self):
        t = Table()
        bird = t.guy("Bird", 3, 3, 0, "Aloft")
        t.put("Wind-Wall", 1)
        t.fight("Bird").rest()
        self.assertEqual(t.foe.life, 28)
        self.assertEqual(t.g.blow(bird), 2)

    def test_hit_the_road_and_water_run(self):
        t = Table(["Hit the Road", "Water Run"])
        a, b = t.guy("New", 1, 1), t.guy("Newer", 1, 1)
        a.sick = b.sick = True
        self.assertFalse(t.g.attack_ok(a))
        t.do("Cast Water Run", "Newer").rest()
        self.assertTrue(t.g.attack_ok(b) and not t.g.attack_ok(a))
        self.assertEqual((t.me.life, t.g.stats(b)[0]), (33, 3))
        t.do("Cast Hit the Road").rest()
        self.assertTrue(t.g.attack_ok(a))
        self.assertEqual(t.g.stats(a), (3, 2))

    def test_the_long_haul_fights_twice(self):
        t = Table(["The Long Haul"])
        t.guy("Walker", 3, 3)
        t.fight("Walker").rest()
        t.do("Cast The Long Haul").rest()
        g = t.g
        self.assertEqual(g.extra_fights, 1)
        g.answer(next(i for i, o in enumerate(g.pending["options"]) if o["tag"] == "fight"))
        g.answer([0])
        t.rest()
        self.assertEqual(t.foe.life, 24)
        self.assertFalse(any(o["tag"] == "fight" for o in g.pending["options"]))

    def test_quarantine_and_the_way_back(self):
        for back in (True, False):
            t = Table([], ["Quarantine"])
            t.put("Fissure Jumper")
            t.fight("Fissure Jumper").do("Quarantine", "Fissure Jumper").rest()
            self.assertFalse(t.has("Fissure Jumper"))
            self.assertEqual(t.foe.life, 30)
            t.do("End the turn")
            t.do("Bring it back" if back else "Leave it")
            self.assertEqual(t.has("Fissure Jumper", 0), back)
            if back:
                self.assertTrue(next(x for x in t.g.board if x.name == "Fissure Jumper").tapped)

    def test_mirror_shield_cancels_the_first(self):
        t = Table(["Green Rot", "Green Rot"])
        x = t.guy("Bearer", 2, 2, 1)
        t.put("Mirror Shield", 1, x)
        t.do("Cast Green Rot", "Bearer").rest()
        self.assertTrue(t.has("Bearer"))
        self.assertEqual(t.foe.life, 30)                     # cancelled whole: no 3 Life either
        t.do("Cast Green Rot", "Bearer").rest()
        self.assertFalse(t.has("Bearer"))

    def test_grease_monkey_wakes_a_rig(self):
        t = Table()
        t.put("Grease Monkey")
        rig = next(c["name"] for c in CARDS.values() if c["kind"] == "Rig")
        r = t.put(rig)
        t.do("Use Grease Monkey", rig).rest()
        self.assertTrue(r.crewed and t.g.is_surv(r))

    def test_burn_across_readies_a_rig(self):
        t = Table(["Burn Across"])
        rig = next(c["name"] for c in CARDS.values() if c["kind"] == "Rig")
        r = t.put(rig)
        r.tapped = True
        t.do("Cast Burn Across", "B (", rig).rest()
        self.assertFalse(r.tapped)
        self.assertEqual(t.foe.life, 28)


class Told(Base):
    def test_the_rooted_are_not_said_to_be_spent(self):
        """By hand: the log said "will not be moved" and then "spends Wenna"."""
        t = Table(["Halt"])
        t.guy("Stump", 2, 2, 1, "Rooted")
        t.do("Cast Halt")
        self.assertIn("Rooted, it will not be moved", t.labels()[0])
        t.do("Stump").rest()
        self.assertFalse(t.named("Stump").tapped)
        self.assertTrue(t.said("will not be moved"))
        self.assertFalse(t.said("spends Stump"))


class Kit(Base):
    def test_audit_can_be_bought_off(self):
        for give in (True, False):
            t = Table(["Hit the Road"], ["Audit"])
            t.put("Lead Apron", 0, t.guy("Bearer", 2, 2))
            t.do("Cast Hit the Road", "Audit")
            t.do("Give Lead Apron" if give else "Let it go").rest()
            self.assertEqual((t.said("have Outrider") or t.said("has Outrider"), t.has("Lead Apron", 0)), (give, not give))

    def test_dredge_warrant_and_dredge_yard(self):
        t = Table(["Dredge Warrant"])
        t.put("Dredge Yard")
        x = t.put("Rad-Suit", 1, t.guy("Bearer", 2, 2, 1))
        self.assertFalse(any("Dredge Warrant" in l for l in t.labels()))
        x.rust = 1
        t.do("Cast Dredge Warrant", "Rad-Suit").rest()
        self.assertFalse(t.has("Rad-Suit"))
        self.assertTrue(t.has("Scrap", 0))

    def test_the_works_stop(self):
        t = Table(["The Works Stop"])
        a, b = t.put("Wind-Wall", 1), t.put("Rad-Suit", 1, t.guy("Bearer", 2, 2, 1))
        t.do("Cast The Works Stop").rest()
        self.assertTrue(t.g.seized(a) and t.g.seized(b))
        self.assertEqual((a.rust, b.rust), (1, 1))
        t.begin(1)
        self.assertTrue(t.g.seized(a))
        t.begin(0)
        self.assertFalse(t.g.seized(a))

    def test_the_seal_keeper_gives_it_back(self):
        t = Table(["The Seal-Keeper", "Green Rot"])
        t.put("Wind-Wall", 1)
        t.do("Cast The Seal-Keeper", "Wind-Wall").rest()
        self.assertFalse(t.has("Wind-Wall"))
        t.kill(t.named("The Seal-Keeper"))
        self.assertTrue(t.has("Wind-Wall", 1))

    def test_copies(self):
        t = Table(["Counterfeit Tinker"])
        t.put("Lead Apron", 0, t.guy("Bearer", 2, 2))
        t.do("Cast Counterfeit Tinker", "Lead Apron").rest()
        self.assertEqual(sum(x.name == "Lead Apron" for x in t.g.board), 2)
        t.me.vault, t.me.keys = [{"id": named("Cloning Vat")["id"], "used": False}], 5
        t.guy("Boss", 1, 1).slot, t.g.turn_no = "chief", 9     # a Chief in play, and late enough to open the Stockpile
        t.do("Cloning Vat", "Counterfeit Tinker").rest()
        self.assertEqual(sum(x.name == "Counterfeit Tinker" for x in t.g.board), 2)
        t.begin().rest()
        self.assertEqual(sum(x.name == "Counterfeit Tinker" for x in t.g.board), 3)

    def test_the_mended_pail_and_the_coffin(self):
        t = Table(["Green Rot"])
        x, y = t.put("Fissure Jumper"), t.put("Fissure Jumper", 1)
        t.put("The Mended Pail", 0, x)
        t.put("Lead-Lined Coffin", 0, y)
        t.kill(x)
        t.begin().rest()
        self.assertIn(named("The Mended Pail")["id"], t.me.hand)
        t.do("Cast Green Rot", "with Lead-Lined Coffin").rest()
        self.assertFalse(t.has("Fissure Jumper"))
        t.do("End the turn").rest()
        self.assertTrue(t.has("Fissure Jumper", 0), "it comes back on the coffin's side")

    def test_mutagen_shot(self):
        t = Table()
        x = t.guy("Patient", 1, 1)
        t.put("Mutagen Shot", 0, x)
        t.do("Use Mutagen Shot", "Patient").rest()
        self.assertEqual((t.g.stats(x), t.me.rads, t.has("Mutagen Shot")), ((4, 4), 2, False))

    def test_pinch_and_the_salvage_yard(self):
        t = Table()
        p = t.put("Pinch, Scrapyard Boss")
        t.put("Salvage Yard")
        t.guy("Junk", 1, 1, 0, "Salvage")
        t.do("Use Salvage Yard", "Junk").rest()
        self.assertEqual(t.g.stats(p), (3, 3))
        self.assertTrue(t.has("Scrap", 0))
        self.assertFalse(t.has("Junk"))


class Resources(Base):
    def test_what_adds_and_what_it_takes(self):
        """(card, what to press, how many wait afterwards, Rads)"""
        for name, n, rads, gone in (("Glow-Touched Drifter", 1, 1, False), ("Spare Fuel Bladder", 2, 0, True), ("Reactor Core", 3, 1, False)):
            t = Table(sites=0)
            x = t.put(name, 0, t.guy("Bearer", 2, 2) if name == "Spare Fuel Bladder" else None)
            lab = next(l for l in t.labels() if name in l and "Use" in l)
            t.do(lab)
            while t.g.pending["kind"] != "main":
                t.g.answer(0)
            self.assertEqual((len(t.me.pool), t.me.rads, x not in t.g.board), (n, rads, gone), name)

    def test_pawnbroker(self):
        t = Table(sites=0)
        t.put("Pawnbroker")
        t.put("Lead Apron", 0, t.guy("Bearer", 2, 2))
        t.do("Use Pawnbroker")
        while t.g.pending["kind"] != "main":
            t.g.answer(0)
        self.assertEqual(t.g.pool_words(0), "3 Scrap")

    def test_fuel_cell_stack_pays_for_a_card(self):
        t = Table(sites=0)
        t.g._gen = t.g.run_line("add_any", C.TEXT["add_any"].match("Add six resources of any one type."), {"on": "cast"}, 0, None, named("Fuel Cell Stack"), {})
        t.g._advance(None)
        while t.g.pending is not None:
            t.g.answer(0)
        self.assertEqual(len(t.me.pool), 6)
        self.assertIsNotNone(t.g.plan_payment(0, {"generic": 6, "pips": {}}))
        self.assertIsNone(t.g.plan_payment(0, {"generic": 7, "pips": {}}))

    def test_rust_baron_doubles_the_scrap(self):
        t = Table(sites=0)
        t.put("Rust Baron")
        t.g.scrap(0)
        self.assertIsNotNone(t.g.plan_payment(0, {"generic": 2, "pips": {}}))
        self.assertIsNone(t.g.plan_payment(0, {"generic": 3, "pips": {}}))

    def test_tolls(self):
        """Pell & Marrow, and The Ring Takes Its Cut."""
        t = Table()
        t.put("Pell & Marrow, the Accounting", 1)
        t.me.debt = 1
        t.begin(1).rest()
        t = Table(["Fissure Jumper"])
        t.put("The Ring Takes Its Cut", 1)
        n = len(t.foe.hand)
        t.do("Cast Fissure Jumper", "Let them draw").rest()
        self.assertEqual(len(t.foe.hand), n + 1)
        self.assertTrue(t.has("Fissure Jumper"))
        t = Table(["Fissure Jumper"])
        t.put("The Ring Takes Its Cut", 1)
        t.do("Cast Fissure Jumper", "Pay").rest()
        self.assertEqual(len(t.foe.hand), 0)

    def test_pell_and_marrow(self):
        t = Table()
        t.put("Pell & Marrow, the Accounting")
        t.foe.debt = 1
        t.begin().rest()
        self.assertEqual([n for n, _ in t.foe.tolls], [1])
        t.begin(1)
        self.assertEqual(t.foe.tolls, [])

    def test_the_mirror_lock_opens_one_without_keys(self):
        t = Table(["The Mirror Lock Opens"])
        t.guy("Boss", 1, 1).slot, t.g.turn_no = "chief", 9     # a Chief in play, and late enough to open the Stockpile
        t.me.vault = [{"id": named(n)["id"], "used": False} for n in ("Reactor Core", "Cloning Vat")]
        t.do("Cast The Mirror Lock Opens").rest()
        t.me.keys = 0
        t.do("Open the Stockpile: Reactor Core").rest()
        self.assertTrue(t.has("Reactor Core"))
        self.assertFalse(any("Open the Stockpile" in l for l in t.labels()))


class Hands(Base):
    def test_a_trade_needs_both(self):
        t = Table(["Barter Fair Matron", "Lead Apron"], ["Wind-Wall"])
        t.do("Cast Barter Fair Matron", "Wind-Wall", "Lead Apron").rest()
        self.assertEqual([CARDS[c]["name"] for c in t.me.hand + t.foe.hand], ["Wind-Wall", "Lead Apron"])
        self.assertEqual(t.me.life, 32)

    def test_ossie_grue(self):
        t = Table(["Dealmaker Ossie Grue"], ["Wind-Wall"])
        t.do("Cast Dealmaker", "Give Wind-Wall").rest()
        self.assertEqual((len(t.me.hand), len(t.foe.hand)), (1, 2))
        t = Table(["Dealmaker Ossie Grue"], ["Wind-Wall"])
        t.do("Cast Dealmaker", "Give nothing").rest()
        self.assertEqual((len(t.me.hand), len(t.foe.hand)), (1, 1))

    def test_lamplow_and_second_planting(self):
        t = Table(["Second Planting"])
        t.put("Brother Lamplow, Seed Monk")
        ids = [named(n)["id"] for n in ("Fissure Jumper", "Rad-Eater", "Hotspot Seer")]
        t.me.discard = list(ids)
        t.do("Use Brother Lamplow", "Hotspot Seer").rest()
        self.assertEqual(t.me.deck[0], ids[2])
        t.do("Cast Second Planting", "Fissure Jumper", "Rad-Eater").rest()
        self.assertTrue(t.has("Fissure Jumper", 0) and t.has("Rad-Eater", 0))
        self.assertEqual([c for c in t.me.discard if c in ids], [])

    def test_who_sees_which_top_card(self):
        t = Table()
        g = t.g
        self.assertIsNone(g.top_card(0, 0))
        t.put("Geiger Clicker", 0, t.guy("Bearer", 2, 2))
        self.assertEqual(g.top_card(0, 0)["id"], t.me.deck[0])
        self.assertIsNone(g.top_card(1, 0))
        t.put("Lens Tower")
        self.assertEqual(g.top_card(0, 1)["id"], t.foe.deck[0])

    def test_the_vending_machine(self):
        t = Table()
        t.put("Prewar Vending Machine")
        t.g.roll = lambda *a, **k: iter(()) if False else _die(1)
        t.do("Use Prewar Vending Machine").rest()
        self.assertEqual((len(t.me.hand), t.has("Prewar Vending Machine")), (1, False))

    def test_the_road_sign_shrine_keeps_eight(self):
        t = Table()
        self.assertEqual(t.g.hand_limit(), 7)
        t.put("The Road Sign Shrine", 1)
        self.assertEqual(t.g.hand_limit(), 8)
        t.me.hand = t.me.deck[:8]
        t.do("End the turn").rest()
        self.assertEqual(len(t.me.hand), 8)


def _die(n):
    return n
    yield


class Endings(Base):
    def test_the_road_goes_on(self):
        t = Table()
        road = t.put("The Road Goes On")
        t.guy("Walker", 1, 9)
        t.fight("Walker").do("End the turn").rest()
        self.assertEqual(road.miles, 1)
        road.miles = 5
        t.begin()
        self.assertEqual(t.g.over["winner"], 0)
        t = Table()
        road = t.put("The Road Goes On")
        road.miles = 3
        t.do("End the turn").rest()
        self.assertEqual(road.miles, 0)

    def test_seeds(self):
        t = Table(["Seed the Green Vault"])
        t.do("Cast Seed the Green Vault").rest()
        self.assertEqual([s["n"] for s in t.me.seeds], [1])
        for want in (2, 3, 4, 5):
            t.begin().rest()
            self.assertEqual(t.me.seeds[0]["n"], want)
            t.me.deck += [t.me.deck[0]] * 2
        t.me.life = 19
        t.begin().rest()
        self.assertIsNone(t.g.over)
        t.me.life = 20
        t.begin()
        self.assertEqual(t.g.over["winner"], 0)

    def test_the_weather_engine(self):
        t = Table()
        t.put("Weather Engine")
        bird, a = t.guy("Bird", 2, 2, 0, "Aloft"), t.guy("Walker", 2, 2)
        t.begin().do("Dust").rest()
        self.assertEqual([t.g.attack_ok(bird), t.g.attack_ok(a)], [False, True])
        t.begin().do("Ash-Fall").rest()
        self.assertEqual(t.g.stats(a)[0], 1)
        t.begin(1).do("Acid Rain").rest()
        self.assertEqual((t.me.rads, t.foe.rads), (1, 1))

    def test_the_window_has_words_for_each_way_to_win(self):
        src = words("view", "play.py")
        for w in ("The Road Goes On", "Seed the Green Vault"):
            self.assertIn('"%s": (' % w, src)


class TheLastPush(Base):
    """Gandor's rule, Oracle's yes (09:15): a game nobody can end is a fault."""

    def at(self, rnd, pid=0):
        t = Table()
        t.a, t.b = t.guy("Ours", 2, 2), t.guy("Theirs", 2, 2, 1)
        t.g.turn_no, t.g.turn = 2 * rnd - 1 + pid, pid
        return t

    def test_the_numbers(self):
        got = {r: self.at(r).g.stats(self.at(r).a) for r in (1, 14)}
        self.assertEqual(set(got.values()), {(2, 2)})
        for rnd, more in ((15, 1), (16, 1), (17, 2), (18, 2), (19, 3), (25, 6)):
            t = self.at(rnd)
            self.assertEqual((t.g.stats(t.a), t.g.stats(t.b)), ((2 + more, 2), (2, 2)), rnd)
            t = self.at(rnd, 1)
            self.assertEqual((t.g.stats(t.a), t.g.stats(t.b)), ((2, 2), (2 + more, 2)), rnd)

    def test_rigs_too_and_nothing_that_never_fights(self):
        t = self.at(15)
        r = t.put(next(c["name"] for c in CARDS.values() if c["kind"] == "Rig"))
        self.assertEqual(t.g.stats(r)[0], int(r.card["power"]) + 1)
        self.assertEqual(t.g.stats(t.put("Wind-Wall")), (0, 0))

    def test_it_is_said_when_it_starts_and_when_it_grows(self):
        # Shakespeare's words: a warning in round 14, a line for whoever plays on their own turn, and the number in the log.
        for human in (True, False):
            for rnd, words in ((13, []), (14, ["The light is going"]), (15, ["THE LAST PUSH"]), (16, []), (17, ["The Last Push grows. On your turn, your survivors and Rigs strike for 2 more"]), (18, [])):
                t = self.at(rnd - 1)
                t.me.human = human
                n = len(t.g.log)
                t.g.turn_no, t.g.turn = 2 * rnd - 2, 1
                t.begin(0)
                now = [l for l in t.g.log[n:] if "last push" in l.lower()]
                want = (words if human or rnd == 14 else []) + (["Round %d. The Last Push is +%d." % (rnd, 1 + (rnd - 15) // 2)] if rnd in (15, 17) else [])
                self.assertEqual(len(now), len(want), (rnd, now))
                for a, b in zip(want, now):
                    self.assertIn(a, b)

    def test_the_reader_says_where_it_comes_from(self):
        t = self.at(17)
        self.assertIn(("The Last Push", 2, 0), t.g.stat_parts(t.a))
        self.assertEqual(t.g.stat_parts(t.b), [])
        t.me.human = True
        self.assertIn("+2 strike from The Last Push. It lasts until your turn ends.", X.stat_notes(t.g, t.a))
        self.assertIn(("The Last Push: +2 on your own turn", None), X.side_notes(t.g, 0, 0))
        self.assertIn(("The Last Push: +2 on their own turn", None), X.side_notes(t.g, 0, 1))
        self.assertIn(("Next round: The Last Push", None), X.side_notes(self.at(14).g, 0, 0))

    def test_whoever_blocks_is_told_that_blockers_strike_as_usual(self):
        t = self.at(15, 1)
        t.b.attacking = True
        self.assertIn(C.PUSH_WORDS["blocking"], X.block_notes(t.g, 0))
        t = self.at(13, 1)
        t.b.attacking = True
        self.assertNotIn(C.PUSH_WORDS["blocking"], X.block_notes(t.g, 0))

    def test_what_could_come_back_counts_their_next_turn(self):
        t = self.at(14)
        self.assertIn("Next turn they could swing 2 at you", " ".join(X.attack_notes(t.g, 0, [])))
        t = self.at(16)                                      # their turn 16 gives 1
        self.assertIn("Next turn they could swing 3 at you", " ".join(X.attack_notes(t.g, 0, [])))

    def test_the_card_file_can_move_it_or_turn_it_off(self):
        was = dict(C.RULES["last_push"])
        try:
            C.RULES["last_push"] = {"from_round": 3, "strike": 2, "every": 1}
            self.assertEqual([self.at(r).g.push(0) for r in (2, 3, 4, 5)], [0, 2, 4, 6])
            C.RULES["last_push"] = {"from_round": 0}
            self.assertEqual(self.at(40).g.push(0), 0)
        finally:
            C.RULES["last_push"] = was

    def test_a_standoff_hardly_ever_reaches_the_guard(self):
        """Weirborn against The Sealed, the pair that sat still until round 30."""
        key = {d["faction"]: k for k, d in DECKS.items()}
        long, called = [], 0
        for s in range(6):
            g = new(key["Weirborn"], key["The Sealed"], seed=900 + s)
            B.play_out(g)
            called = called + 1 if "sixty" in g.over["why"] else called
            long.append(g.round_no())
        self.assertLessEqual(called, 1, long)                # 0.4.31: seed 905 is called on Life now, 16 people against 15 with a toll between them; of 96 other games of this pair none is, and the longest takes 27 rounds
        self.assertLessEqual(sorted(long)[3], 23, long)      # and as a rule they're done well before that


class TheRestOfTheList(Base):
    def test_garricks_bonus_is_in_what_they_could_swing(self):
        """Item 3: 0.4.16 by hand said 7 when 10 came."""
        lead = next((c for c in CARDS.values() for e in c["effects"] if e["on"] == "attack" and e["do"] == "pump" and len(e["args"]) > 1 and e["args"][1] == "all_own"), None)
        self.assertIsNotNone(lead)
        t = Table()
        x = t.put(lead["name"], 1)
        t.guy("One", 1, 1, 1)
        t.guy("Two", 1, 1, 1)
        plain = sum(t.g.stats(y)[0] for y in t.g.survivors(1))
        n = int(next(e["args"][0] for e in lead["effects"] if e["on"] == "attack" and e["do"] == "pump").split("/")[0])
        self.assertIn("Next turn they could swing %d at you" % (plain + 3 * n), " ".join(X.attack_notes(t.g, 0, [])))

    def test_the_rival_keeps_its_toll_money(self):
        """Item 2: against Warden Brigg the rival spent every Site first and never attacked."""
        t = Table(["Wind-Wall"], sites=0)
        brigg = next(c["name"] for c in CARDS.values() for e in c["effects"] if e["do"] == "text" and C.TEXT["attack_tax"].match(" ".join(e["args"])))
        t.put(brigg, 1)
        tax = t.g.gate_tax(0)
        for _ in range(tax + 1):                             # enough for the wall or for the gate, not for both
            t.g.enter(CARDS[next(iter(FAC.values()))["basic"]], 0).tapped = False
        t.guy("Brute", 7, 7)
        t.foe.life = 12
        t.labels()
        t.g.brains = ("thick", "thick")
        i = B.choose(t.g)
        self.assertEqual(t.g.pending["options"][i]["tag"], "fight", t.g.pending["options"][i]["label"])

    def test_the_story_rival_can_choose_who_carries_it(self):
        """It stopped the game in 0.4.16: a Story-heavy rival asked who carries a Gear."""
        t = Table()
        a = t.guy("One", 1, 1)
        t.g.brains = ("story", "story")
        t.g.pending = {"pid": 0, "kind": "target", "prompt": "Who carries it?", "multi": False, "show": [], "options": [{"label": "One", "value": a.uid, "uid": a.uid, "tag": "target"}]}
        self.assertEqual(B.choose(t.g), 0)

    def test_a_game_full_of_the_new_lines_can_be_put_away_and_opened(self):
        """Starter decks to the end, saved at many points: each comes back the same."""
        for s in range(4):
            g = new(KEYS[s], KEYS[7 - s], seed=40 + s)
            n = 0
            while g.pending is not None:
                if n % 60 == 30:
                    d = json.loads(json.dumps(S.record(g)))
                    back, why = S.rebuild(d, CARDS, FAC)
                    self.assertEqual(why, "")
                    self.assertEqual(S.where_it_stands(back), S.where_it_stands(g))
                g.answer(B.choose(g))
                n += 1

    def test_shakespeares_line(self):
        self.assertIn("both of you may use Tactics and abilities: the attacker first", words("HOW-TO-PLAY.md"))


if __name__ == "__main__":
    unittest.main()

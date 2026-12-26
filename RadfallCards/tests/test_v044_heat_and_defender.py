"""RADFALL: the Card Game — v0.4.4 spec tests: Heat, defender's turn after blocks,
"until the turn ends", Shakespeare's Hitch Rider / Grease Monkey sentences, and
second-player two Sites on turn 3.

Source of truth:
  Drops/RADFALL/cardgame/RADFALL_card-game_rules_GAN_v0.4.4.md
  Drops/RADFALL/cardgame/RADFALL_cards_core_v0.4.4_GAN.json
  Drops/RADFALL/cardgame/tools/v044/own_words.py

Run from the unpacked RADFALL card game root:
  python -m unittest tests/test_v044_heat_and_defender.py -v

Codez wrote these from the rules, before 0.4.16 existed. Duet ran them on it as written (10 of 18 stopped) and mended the
test's side only; every assertion about the game is Codez's. What was mended:
  1. ask_again(): a Main step question is a list made before the test puts cards on the table, so it has to be made again.
  2. The question for blockers is called "block", not "blockers".
  3. A game cannot be deep-copied (it is a running generator), so the two-Sites test reads sites_left.
  4. The made-up Tactic is written the way the card file writes one ("pump", the numbers first, then whom).
  5. Grease Monkey stands in a test of its own. In 0.4.16 it was expected to fail; since 0.4.17 (GEM-691) it passes.
"""
import glob
import json
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from radfall import cards as C, engine as E, bots as B

CARDS = C.load_cards()
FAC = C.derive_factions(CARDS)
DECKS = {k: v for k, v in C.load_decks(CARDS, FAC).items() if not k.startswith("my-")}
KEYS = sorted(DECKS)


def new_game(a="glow", b="hollow", seed=7, **kw):
    kw.setdefault("humans", (False, False))
    return E.Game(
        DECKS[a],
        DECKS[b],
        names=(a.title(), b.title()),
        seed=seed,
        cards=CARDS,
        factions=FAC,
        **kw,
    )


def advance_to(g, kind, pid=0, limit=5000):
    """Drive the game with bots until g.pending matches (kind, pid)."""
    n = 0
    while g.pending is not None and not (
        g.pending["kind"] == kind and g.pending["pid"] == pid
    ) and n < limit:
        g.answer(B.choose(g))
        n += 1
    return g


def clear_non_sites(g):
    """Remove all non-Site permanents from the board for deterministic combat setups."""
    for x in list(g.board):
        if x.kind != "Site":
            g.board.remove(x)
    return g


def add_sites(g, pid, site_id, count=6):
    """Put `count` ready Sites of `site_id` into play under `pid`."""
    out = []
    for _ in range(count):
        s = g.enter(CARDS[site_id], pid)
        s.tapped = False
        s.sick = False
        out.append(s)
    return out


def add_body(g, pid, name, strike, guard, **kw):
    """Put a ready plain survivor onto the board under `pid`."""
    base = next(
        c for c in CARDS.values()
        if c["kind"] == "Survivor" and not c.get("effects") and not c.get("keywords")
    )
    card = dict(
        base,
        id="test_v044_" + name.lower().replace(" ", "_"),
        name=name,
        power=str(strike),
        toughness=str(guard),
        keywords=list(kw.pop("keywords", [])),
        effects=list(kw.pop("effects", [])),
    )
    card.update(kw)
    x = g.enter(card, pid)
    x.sick = False
    x.tapped = False
    return x


def find_card_by_name(name):
    for c in CARDS.values():
        if c["name"] == name:
            return c
    return None


def make_fast_pump_tactic(cid, name, strike_delta=2, guard_delta=2):
    """Synthetic 1-generic Tactic usable in any post-blocks combat window."""
    return {
        "id": cid,
        "name": name,
        "type": "Tactic",
        "kind": "Tactic",
        "vault": False,
        "rarity": "C",
        "group": "neutral",
        "factions": [],
        "cost": {"generic": 1, "pips": {}, "x": False, "mv": 1},
        "cost_text": "{1}",
        "mv": 1,
        "keywords": [],
        "effects": [
            {"on": "cast", "do": "pump", "args": ["+%d/+%d" % (strike_delta, guard_delta), "own", "eot"]}
        ],
        "text": "Target survivor you control gets +%d/+%d until end of turn." % (strike_delta, guard_delta),
        "print": "Target survivor you control gets +%d strike and +%d guard until the turn ends." % (strike_delta, guard_delta),
        "show": "Target survivor you control gets +%d strike and +%d guard until the turn ends." % (strike_delta, guard_delta),
        "grants": [],
        "uses": [],
        "blank": False,
        "cbuffs": [],
        "buffs": [],
    }


def make_stockpile_tactic(cid, name, keys=1):
    """Synthetic 1-Key Stockpile Tactic usable in the post-blocks combat window."""
    c = make_fast_pump_tactic(cid, name, strike_delta=3, guard_delta=3)
    c["type"] = "Stockpile-Tactic"
    c["vault"] = True
    c["cost"] = {"generic": 0, "pips": {}, "x": False, "mv": 0, "keys": keys}
    c["cost_text"] = "%d Key" % keys
    return c


def _pick_option(g, pred):
    """Return index of first option in g.pending['options'] matching pred, or None."""
    for i, opt in enumerate(g.pending["options"]):
        if pred(opt):
            return i
    return None


def ask_again(g):
    """The Main step question, made again from the table as it is now (the game makes it before the test adds its cards)."""
    pid = g.pending["pid"]
    g.pending["options"][:] = (g.castable(pid, "main") + g.equips(pid) + g.abilities(pid, "main") + g.crews(pid) + g.scrubs(pid)
                               + ([{"label": "Fight: choose attackers", "value": ("fight",), "tag": "fight"}] if g.can_attack(pid) else [])
                               + [{"label": "End the turn", "value": ("end",), "tag": "end"}])
    return g


def _is_pass_option(opt):
    v = opt.get("value")
    lab = (opt.get("label") or "").lower()
    return v in (None, "pass", "done", "no") or lab.startswith(("pass", "no", "done", "nothing"))


def _enter_fight_to_post_blocks(g, attacker_uid, blocker_uid=None):
    """From pid=0 Main step, click Fight, declare attacker_uid, skip pre-block window,
    and declare blocker_uid (or no blocker). Stops at the first decision after blocks."""
    # Enter Fight from Main
    ask_again(g)
    idx = _pick_option(g, lambda o: o.get("value") == "fight" or "fight" in (o.get("label") or "").lower())
    assert idx is not None, "Could not enter Fight from Main: %r" % (g.pending,)
    g.answer(idx)

    # Declare attacker
    assert g.pending is not None and g.pending["kind"] == "attackers", g.pending
    a_idx = _pick_option(g, lambda o: o.get("value") == attacker_uid)
    assert a_idx is not None, "Attacker %r not offered: %r" % (attacker_uid, g.pending)
    g.answer([a_idx] if g.pending.get("multi") else a_idx)

    # Pass any pre-blocker / attack-trigger / crew window until blockers or post-blocks
    guard = 0
    while g.pending is not None and g.pending["kind"] not in ("block", "main") and guard < 20:
        guard += 1
        prompt = (g.pending.get("prompt") or "").lower()
        if "blocks are set" in prompt or "before damage" in prompt:
            return
        p_idx = _pick_option(g, _is_pass_option)
        if p_idx is None:
            break
        g.answer([] if g.pending.get("multi") else p_idx)

    # Declare blocker (if asked)
    if g.pending is not None and g.pending["kind"] == "block":
        if blocker_uid is not None:
            b_idx = _pick_option(g, lambda o: o.get("value") == blocker_uid)
            assert b_idx is not None, "Blocker %r not offered: %r" % (blocker_uid, g.pending)
            g.answer([b_idx] if g.pending.get("multi") else b_idx)
        else:
            p_idx = _pick_option(g, _is_pass_option)
            g.answer([] if g.pending.get("multi") else (p_idx if p_idx is not None else 0))


# ============================================================================
# 1. HEAT RESOURCE vs RADS POISON (v0.4.4 change #2)
# ============================================================================
class TestHeatResourceAndRadsSeparation(unittest.TestCase):
    """v0.4.4: The Changed's Sites make Heat, and their cards cost Heat.
    Rads are only ever the poison (10 Rads = Glow Out)."""

    def test_changed_faction_resource_is_heat(self):
        self.assertIn("The Changed", FAC, "Expected faction 'The Changed' in derived factions")
        self.assertEqual(
            FAC["The Changed"]["resource"],
            "Heat",
            "The Changed's resource must be 'Heat', not 'Rads'",
        )
        glow_entry = next((f for f in C.FILE_FACTIONS if f.get("id") == "glow"), None)
        self.assertIsNotNone(glow_entry, "Expected faction id 'glow' in FILE_FACTIONS")
        self.assertEqual(glow_entry["resource"], "Heat")
        self.assertEqual(glow_entry.get("basic_site"), "Hotspot")

    def test_hotspot_makes_heat_and_gives_zero_rads(self):
        hotspot_id = FAC["The Changed"]["basic"]
        self.assertIsNotNone(hotspot_id, "The Changed must have a basic Site (Hotspot)")
        hotspot = CARDS[hotspot_id]
        self.assertEqual(hotspot["name"], "Hotspot")
        self.assertEqual(hotspot["makes"], ["The Changed"])
        self.assertIsNone(hotspot.get("rad_on"), "Basic Hotspot must NOT give Rads when used")
        printed = hotspot.get("print") or hotspot.get("show") or hotspot.get("text", "")
        self.assertIn("Heat", printed, "Hotspot must print 'Heat': %r" % printed)
        self.assertNotIn("Add one Rads", printed, "Hotspot must not say 'Add one Rads'")

        # Live game check: spending Hotspots to cast a Changed card adds 0 Rads
        g = clear_non_sites(advance_to(new_game("glow", "hollow", seed=11), "main", pid=0))
        add_sites(g, 0, hotspot_id, count=5)
        changed_no_glow = next(
            (
                c for c in CARDS.values()
                if c.get("group") == "glow"
                and c["kind"] == "Survivor"
                and not c.get("vault")
                and c["cost"].get("pips", {}).get("The Changed", 0) >= 1
                and not any(k.startswith("Glow") for k in c.get("keywords", []))
                and not any(e.get("do") == "rads" for e in c.get("effects", []))
            ),
            None,
        )
        self.assertIsNotNone(changed_no_glow, "Expected a Changed survivor without Glow keyword")
        g.p[0].hand = [changed_no_glow["id"]]
        g.p[0].rads = 0
        ask_again(g)
        opt = next((o for o in g.castable(0, "main") if o.get("card", {}).get("id") == changed_no_glow["id"]), None)
        self.assertIsNotNone(opt, "Should be able to cast %s using Hotspots" % changed_no_glow["name"])
        idx = _pick_option(g, lambda o: o.get("value") == opt["value"])
        self.assertIsNotNone(idx)
        g.answer(idx)
        self.assertEqual(
            g.p[0].rads,
            0,
            "Spending basic Hotspots for Heat must NEVER add Rads to the controller",
        )

    def test_hazard_site_gives_rad_when_adding_heat(self):
        hazard_sites = [
            c for c in CARDS.values()
            if c["kind"] == "Site" and c.get("rad_on") == "The Changed"
        ]
        self.assertGreaterEqual(
            len(hazard_sites),
            1,
            "Expected at least one hazard Site (e.g. The Ashfield) with rad_on == 'The Changed'",
        )
        for site in hazard_sites:
            printed = site.get("print") or site.get("show") or site.get("text", "")
            self.assertIn("Heat", printed, "%s must name Heat as the resource it makes" % site["name"])
            self.assertIn("1 Rad", printed, "%s must still warn 'You get 1 Rad'" % site["name"])
            self.assertNotIn("when you add Rads", printed, "%s must say 'when you add Heat'" % site["name"])

    def test_changed_cards_cost_heat_never_rads(self):
        heat_cost_cards = [
            c for c in CARDS.values()
            if c.get("cost", {}).get("pips", {}).get("The Changed", 0) > 0
        ]
        self.assertGreaterEqual(len(heat_cost_cards), 60, "Expected ~71 cards costing Heat")
        for c in heat_cost_cards:
            ct = c.get("cost_text", "")
            self.assertIn("{Heat}", ct, "%s (%s) must cost {Heat}, got %r" % (c["id"], c["name"], ct))
            self.assertNotIn("{Rads}", ct, "%s (%s) must not cost {Rads}" % (c["id"], c["name"]))

        # Across all 520 cards: zero {Rads} in cost_text, zero "Add one Rads" in printed text
        for c in CARDS.values():
            self.assertNotIn("{Rads}", c.get("cost_text", ""), "%s still has {Rads} in cost_text" % c["id"])
            printed = c.get("print") or c.get("show") or ""
            self.assertNotIn("Add one Rads", printed, "%s still prints 'Add one Rads'" % c["id"])
            self.assertNotIn("add Rads", printed, "%s still prints 'add Rads'" % c["id"])

    def test_rads_remain_poison_only_and_lose_at_ten(self):
        self.assertEqual(C.RULES.get("rads_to_lose"), 10)
        # Verify Glow and Irradiate cards still exist and use Rads
        glow_cards = [c for c in CARDS.values() if any(k.startswith("Glow ") for k in c.get("keywords", []))]
        irradiate_cards = [c for c in CARDS.values() if any(k.startswith("Irradiate ") for k in c.get("keywords", []))]
        self.assertGreater(len(glow_cards), 0, "Expected Glow N cards to remain")
        self.assertGreater(len(irradiate_cards), 0, "Expected Irradiate N cards to remain")

        # 10 Rads loses the game (Glow Out)
        g = clear_non_sites(advance_to(new_game("glow", "hollow", seed=13), "main", pid=0))
        g.p[1].rads = 9
        # Deal 1 Rad via an Irradiate 1+ unblocked attacker or direct effect
        irr = add_body(g, 0, "Irradiator", 1, 2, keywords=["Irradiate 1"])
        _enter_fight_to_post_blocks(g, irr.uid, blocker_uid=None)
        guard = 0
        while g.pending is not None and g.over is None and guard < 10:
            guard += 1
            p_idx = _pick_option(g, _is_pass_option)
            g.answer([] if g.pending.get("multi") else (p_idx if p_idx is not None else 0))
        self.assertIsNotNone(g.over, "Reaching 10 Rads must end the game")
        self.assertEqual(g.over["winner"], 0, "Opponent reaching 10 Rads must lose to pid 0")

    def test_how_to_play_names_heat_not_rads_for_changed(self):
        htp = os.path.join(ROOT, "HOW-TO-PLAY.md")
        if not os.path.exists(htp):
            self.skipTest("HOW-TO-PLAY.md not present in ROOT")
        with open(htp, encoding="utf-8") as f:
            txt = f.read()
        self.assertNotIn(
            "The Changed (Rads)",
            txt,
            "HOW-TO-PLAY.md must update 'The Changed (Rads)' to 'The Changed (Heat)'",
        )
        self.assertIn("Heat", txt, "HOW-TO-PLAY.md must name Heat")


# ============================================================================
# 2. DEFENDER MAY ACT AFTER BLOCKS (v0.4.4 change #1 — §10, step 5)
# ============================================================================
class TestDefenderActsAfterBlocks(unittest.TestCase):
    """v0.4.4 §10 step 5:
    After blocks, both players may act: attacker first, then defender — play a Tactic
    or Stockpile Tactic, use an ability, or pass. Goes back and forth until both pass
    one after the other. Table tells both players what was done. If nobody can do
    anything, nobody is asked.
    """

    def _register_card(self, card):
        CARDS[card["id"]] = card
        self.addCleanup(CARDS.pop, card["id"], None)
        return card

    def test_defender_is_asked_after_blocks_and_tactic_changes_combat(self):
        g = clear_non_sites(advance_to(new_game("hollow", "road", seed=21), "main", pid=0))
        site_id = FAC["Weirborn"]["basic"]
        add_sites(g, 0, site_id, count=3)
        add_sites(g, 1, site_id, count=3)
        g.p[0].hand = []
        g.p[0].vault = []
        g.p[1].vault = []

        tactic = self._register_card(make_fast_pump_tactic("t_v044_def_pump", "Snap Brace", 2, 3))
        g.p[1].hand = [tactic["id"]]

        atk = add_body(g, 0, "Attacker33", 3, 3)
        blk = add_body(g, 1, "Blocker22", 2, 2)

        _enter_fight_to_post_blocks(g, atk.uid, blocker_uid=blk.uid)

        # Attacker has nothing to do; defender MUST be asked before damage!
        self.assertIsNotNone(g.pending, "Defender holding a fast Tactic must be asked after blocks")
        if g.pending["pid"] == 0:
            # If attacker is asked first even with nothing, pass it
            p_idx = _pick_option(g, _is_pass_option)
            g.answer(p_idx)
        self.assertIsNotNone(g.pending, "Defender must be asked after blocks before damage")
        self.assertEqual(
            g.pending["pid"],
            1,
            "Expected defender (pid 1) to get a turn after blocks, got %r" % (g.pending,),
        )

        # Defender casts Snap Brace on Blocker22 (now 4/5 vs Attacker33 3/3)
        c_idx = _pick_option(g, lambda o: "Snap Brace" in (o.get("label") or ""))
        self.assertIsNotNone(c_idx, "Snap Brace should be castable by defender: %r" % (g.pending["options"],))
        log_mark = len(g.log)
        g.answer(c_idx)
        # Target Blocker22 if prompted
        if g.pending is not None and g.pending["kind"] == "target":
            t_idx = _pick_option(g, lambda o: o.get("value") == ("perm", blk.uid) or blk.name in (o.get("label") or ""))
            g.answer(t_idx if t_idx is not None else 0)

        # Pass any remaining post-blocks prompts until combat damage resolves
        guard = 0
        while g.pending is not None and g.pending["kind"] != "main" and guard < 15:
            guard += 1
            p_idx = _pick_option(g, _is_pass_option)
            g.answer([] if g.pending.get("multi") else (p_idx if p_idx is not None else 0))

        # Outcome: Blocker22 (4/5) survived and Attacker33 (3/3) died; log announced Snap Brace
        self.assertIn(blk, g.board, "Pumped blocker (4/5) should survive 3 damage")
        self.assertNotIn(atk, g.board, "Attacker (3/3) should die to pumped blocker (4/5)")
        new_log = "\n".join(g.log[log_mark:])
        self.assertIn("Snap Brace", new_log, "Table log must tell both players what defender did")

    def test_attacker_first_then_defender_back_and_forth_until_both_pass(self):
        """§10 step 5: attacker goes first, then defender, back and forth until both pass
        one after the other. If defender acts, attacker MUST get a chance to respond."""
        g = clear_non_sites(advance_to(new_game("hollow", "road", seed=22), "main", pid=0))
        site_id = FAC["Weirborn"]["basic"]
        add_sites(g, 0, site_id, count=5)
        add_sites(g, 1, site_id, count=5)
        g.p[0].vault = []
        g.p[1].vault = []

        atk_tactic = self._register_card(make_fast_pump_tactic("t_v044_atk_pump", "Edge Thrust", 2, 2))
        def_tactic = self._register_card(make_fast_pump_tactic("t_v044_def_pump2", "Shield Check", 2, 2))
        g.p[0].hand = [atk_tactic["id"]]
        g.p[1].hand = [def_tactic["id"]]

        atk = add_body(g, 0, "Striker22", 2, 2)
        blk = add_body(g, 1, "Guard22", 2, 2)

        _enter_fight_to_post_blocks(g, atk.uid, blocker_uid=blk.uid)

        # Step 1: Attacker MUST be asked first
        self.assertIsNotNone(g.pending)
        self.assertEqual(g.pending["pid"], 0, "Attacker (pid 0) must act first after blocks")

        # Attacker passes first (saving Edge Thrust to see if defender acts)
        p_idx = _pick_option(g, _is_pass_option)
        self.assertIsNotNone(p_idx)
        g.answer(p_idx)

        # Step 2: Defender MUST now be asked
        self.assertIsNotNone(g.pending, "Defender must be asked after attacker passes")
        self.assertEqual(g.pending["pid"], 1, "Expected defender (pid 1) after attacker passes")

        # Defender casts Shield Check on Guard22
        c_idx = _pick_option(g, lambda o: "Shield Check" in (o.get("label") or ""))
        self.assertIsNotNone(c_idx, "Defender should be able to cast Shield Check")
        g.answer(c_idx)
        if g.pending is not None and g.pending["kind"] == "target":
            t_idx = _pick_option(g, lambda o: o.get("value") == ("perm", blk.uid) or blk.name in (o.get("label") or ""))
            g.answer(t_idx if t_idx is not None else 0)

        # Step 3: Because defender acted (did NOT pass), attacker MUST get priority again
        # before combat damage! (Back and forth until both pass one after the other.)
        self.assertIsNotNone(g.pending)
        self.assertNotEqual(
            g.pending["kind"],
            "main",
            "After defender acts, combat must NOT jump straight to damage/Main2 without asking attacker again",
        )
        self.assertEqual(
            g.pending["pid"],
            0,
            "After defender acts, attacker (pid 0) must get another chance to respond (back-and-forth rule)",
        )

        # Attacker responds with Edge Thrust on Striker22
        c_idx = _pick_option(g, lambda o: "Edge Thrust" in (o.get("label") or ""))
        self.assertIsNotNone(c_idx, "Attacker should be able to respond with Edge Thrust")
        g.answer(c_idx)
        if g.pending is not None and g.pending["kind"] == "target":
            t_idx = _pick_option(g, lambda o: o.get("value") == ("perm", atk.uid) or atk.name in (o.get("label") or ""))
            g.answer(t_idx if t_idx is not None else 0)

        # Finish passing any remaining windows until Main 2
        guard = 0
        while g.pending is not None and g.pending["kind"] != "main" and guard < 15:
            guard += 1
            p_idx = _pick_option(g, _is_pass_option)
            g.answer([] if g.pending.get("multi") else (p_idx if p_idx is not None else 0))

        # Both 4/4s traded
        self.assertNotIn(atk, g.board, "Striker22 (4/4) should trade with Guard22 (4/4)")
        self.assertNotIn(blk, g.board, "Guard22 (4/4) should trade with Striker22 (4/4)")

    def test_defender_can_act_after_unblocked_attack(self):
        """Even with no blockers declared, defender gets a window before damage."""
        g = clear_non_sites(advance_to(new_game("hollow", "road", seed=23), "main", pid=0))
        site_id = FAC["Weirborn"]["basic"]
        add_sites(g, 0, site_id, count=3)
        add_sites(g, 1, site_id, count=3)
        g.p[0].hand = []
        g.p[0].vault = []
        g.p[1].vault = []

        tactic = self._register_card(make_fast_pump_tactic("t_v044_unblk", "Last Ditch", 1, 1))
        g.p[1].hand = [tactic["id"]]

        atk = add_body(g, 0, "Runner32", 3, 2)
        # Defender has a tapped survivor (cannot block, valid target for Last Ditch)
        bystander = add_body(g, 1, "Tired11", 1, 1)
        bystander.tapped = True

        _enter_fight_to_post_blocks(g, atk.uid, blocker_uid=None)

        self.assertIsNotNone(g.pending)
        if g.pending["pid"] == 0:
            p_idx = _pick_option(g, _is_pass_option)
            g.answer(p_idx)
        self.assertIsNotNone(g.pending)
        self.assertEqual(
            g.pending["pid"],
            1,
            "Defender must still be asked after blocks even when no blocker was declared",
        )

    def test_nobody_is_asked_when_neither_player_can_act(self):
        """§10 step 5: 'If nobody can do anything, nobody is asked.'"""
        g = clear_non_sites(advance_to(new_game("hollow", "road", seed=24), "main", pid=0))
        g.p[0].hand = []
        g.p[1].hand = []
        g.p[0].vault = []
        g.p[1].vault = []
        g.p[0].shards = 0
        g.p[1].shards = 0

        atk = add_body(g, 0, "PlainAtk", 2, 2)
        blk = add_body(g, 1, "PlainBlk", 2, 2)

        _enter_fight_to_post_blocks(g, atk.uid, blocker_uid=blk.uid)

        # Must already be in Second Main (or game over), NOT stuck in a post-blocks window
        if g.over is None:
            self.assertIsNotNone(g.pending)
            self.assertEqual(
                g.pending["kind"],
                "main",
                "When neither player can act after blocks, nobody should be asked; got %r" % (g.pending,),
            )

    def test_defender_cannot_crew_rig_after_blocks(self):
        """Rigs may be crewed before blockers to block, NOT after blocks."""
        rig_card = next((c for c in CARDS.values() if c["kind"] == "Rig" and not c.get("vault")), None)
        self.assertIsNotNone(rig_card, "Expected a Rig card in CARDS")

        g = clear_non_sites(advance_to(new_game("hollow", "road", seed=25), "main", pid=0))
        site_id = FAC["Weirborn"]["basic"]
        add_sites(g, 1, site_id, count=3)
        g.p[0].hand = []
        g.p[0].vault = []
        g.p[1].vault = []

        tactic = self._register_card(make_fast_pump_tactic("t_v044_nocrew", "Quick Patch", 1, 1))
        g.p[1].hand = [tactic["id"]]

        atk = add_body(g, 0, "Raider32", 3, 2)
        driver = add_body(g, 1, "Driver55", 5, 5)
        rig = g.enter(rig_card, 1)
        rig.sick = False
        rig.tapped = False
        rig.crewed = False

        _enter_fight_to_post_blocks(g, atk.uid, blocker_uid=None)

        if g.pending is not None and g.pending["pid"] == 0:
            g.answer(_pick_option(g, _is_pass_option))

        self.assertIsNotNone(g.pending)
        self.assertEqual(g.pending["pid"], 1)
        crew_opts = [
            o for o in g.pending["options"]
            if "crew" in (o.get("label") or "").lower()
            or "muscle" in (o.get("label") or "").lower()
            or (isinstance(o.get("value"), tuple) and o["value"][0] == "crew")
        ]
        self.assertEqual(
            crew_opts,
            [],
            "Post-blocks window must NOT offer crewing a Rig: %r" % (crew_opts,),
        )

    def test_defender_can_open_stockpile_tactic_after_blocks(self):
        """§10 step 5 explicitly lists 'play a Tactic or a Stockpile Tactic'."""
        g = clear_non_sites(advance_to(new_game("hollow", "road", seed=26), "main", pid=0))
        g.turn_no = max(g.turn_no, 10)  # Past turn 5 so Stockpile is open
        g.p[0].hand = []
        g.p[0].vault = []
        g.p[1].hand = []
        g.p[1].keys = 4

        # Defender's Chief must be in play for Stockpile to be open
        chief_id = g.p[1].cit["chief"]["id"]
        chief = g.enter(CARDS[chief_id], 1)
        chief.slot = "chief"
        chief.sick = False
        g.p[1].cit["chief"]["state"] = "play"

        stac = self._register_card(make_stockpile_tactic("t_v044_stac", "Vault Flash", keys=1))
        g.p[1].vault = [{"id": stac["id"], "used": False}]

        atk = add_body(g, 0, "ChiefHitter", 3, 3)
        _enter_fight_to_post_blocks(g, atk.uid, blocker_uid=chief.uid)

        if g.pending is not None and g.pending["pid"] == 0:
            g.answer(_pick_option(g, _is_pass_option))

        self.assertIsNotNone(g.pending)
        self.assertEqual(g.pending["pid"], 1, "Defender with open Stockpile Tactic must be asked after blocks")
        s_idx = _pick_option(g, lambda o: "Vault Flash" in (o.get("label") or ""))
        self.assertIsNotNone(s_idx, "Vault Flash Stockpile Tactic should be offered: %r" % (g.pending["options"],))


# ============================================================================
# 3. "UNTIL THE TURN ENDS" & SHAKESPEARE'S TWO SENTENCES (v0.4.4 #3 & #4)
# ============================================================================
class TestUntilTheTurnEndsAndCardWording(unittest.TestCase):
    """v0.4.4 changes #3 & #4:
    - 'Until the turn ends' in place of 'until end of turn' on every card and in engine.py.
    - Hitch Rider and Grease Monkey carry Shakespeare's sentences and still parse cleanly.
    """

    def test_no_card_prints_until_end_of_turn(self):
        offenders = []
        turn_ends_count = 0
        for c in CARDS.values():
            printed = c.get("print") or c.get("show") or ""
            if re.search(r"until end of turn", printed, re.I):
                offenders.append((c["id"], c["name"], printed))
            if re.search(r"until the turn ends", printed, re.I):
                turn_ends_count += 1
        self.assertEqual(offenders, [], "Cards still printing 'until end of turn': %r" % (offenders[:5],))
        self.assertGreaterEqual(turn_ends_count, 20, "Expected ~24 cards using 'until the turn ends'")

    def test_engine_messages_use_until_the_turn_ends(self):
        eng_path = os.path.join(ROOT, "radfall", "engine.py")
        if not os.path.exists(eng_path):
            self.skipTest("radfall/engine.py not found")
        with open(eng_path, encoding="utf-8") as f:
            src = f.read()
        # Check player-facing string literals in engine.py (ignore regex/parser literals)
        bad = []
        for lineno, line in enumerate(src.splitlines(), 1):
            code_part = line.split("#", 1)[0]
            if "until end of turn" in code_part.lower():
                bad.append((lineno, line.strip()))
        self.assertEqual(
            bad,
            [],
            "engine.py still has 'until end of turn' in code/messages: %r" % (bad,),
        )

    def test_hitch_rider_and_grease_monkey_sentences_and_support(self):
        hitch = find_card_by_name("Hitch Rider")
        grease = find_card_by_name("Grease Monkey")
        self.assertIsNotNone(hitch, "Hitch Rider not found in CARDS")
        self.assertIsNotNone(grease, "Grease Monkey not found in CARDS")

        hitch_printed = hitch.get("print") or hitch.get("show") or ""
        grease_printed = grease.get("print") or grease.get("show") or ""

        self.assertIn(
            "Whenever this attacks, it can work one of your Rigs alone.",
            hitch_printed,
            "Hitch Rider missing Shakespeare's v0.4.4 sentence: %r" % hitch_printed,
        )
        self.assertIn(
            "Use: Until the turn ends, target Rig fights as a survivor, and nobody has to work it.",
            grease_printed,
            "Grease Monkey missing Shakespeare's v0.4.4 sentence: %r" % grease_printed,
        )
        # It must still be understood by the engine (not dropped into unsupported_bits)
        self.assertEqual(
            C.unsupported_bits(hitch),
            [],
            "Hitch Rider must remain fully supported after wording update",
        )

    def test_grease_monkey_is_carried_out(self):
        """One of the 76 lines that came in with 0.4.17 (GEM-691)."""
        grease = find_card_by_name("Grease Monkey")
        self.assertEqual(
            C.unsupported_bits(grease),
            [],
            "Grease Monkey must remain fully supported after wording update",
        )

    def test_own_words_round_trip_when_present(self):
        try:
            from radfall import own_words
        except ImportError:
            self.fail("radfall.own_words must be wired in for card file v0.4.4")
        for reader_line, print_line in own_words.FIXED:
            self.assertEqual(own_words.to_print(reader_line), print_line)
            self.assertEqual(own_words.to_reader(print_line), reader_line)
        sample = "Target survivor gets +2 strike until end of turn."
        printed = own_words.to_print(sample)
        self.assertIn("until the turn ends", printed)
        self.assertEqual(own_words.to_reader(printed), sample)


# ============================================================================
# 4. SECOND PLAYER TURN-3 EXTRA SITE & FULL BOT SOAK (v0.4.2/v0.4.4)
# ============================================================================
class TestSecondPlayerTurnThreeAndBotSoak(unittest.TestCase):
    """v0.4.2 / v0.4.4: second player gets 2 Sites on their THIRD turn (not second),
    and full bot games across all 8 factions finish cleanly with Heat + defender window."""

    def test_second_player_gets_two_sites_on_third_turn_only(self):
        self.assertEqual(
            C.RULES.get("second_player_extra_site_on_turn"),
            3,
            "v0.4.4 rules must set second_player_extra_site_on_turn == 3",
        )
        g = new_game("hollow", "road", seed=31)
        counts = []
        seen_turns = set()
        limit = 0
        while g.pending is not None and len(counts) < 6 and limit < 4000:
            limit += 1
            if g.pending["kind"] == "main":
                key = (g.turn_no, g.turn)
                if key not in seen_turns:
                    seen_turns.add(key)
                    # How many Sites this seat may play this turn, as its first Main step opens
                    counts.append(g.p[g.turn].sites_left)
            g.answer(B.choose(g))
        # Turns 1..6 alternating (p0 t1, p1 t1, p0 t2, p1 t2, p0 t3, p1 t3) -> [1, 1, 1, 1, 1, 2]
        self.assertEqual(
            counts,
            [1, 1, 1, 1, 1, 2],
            "Second player must get 2 Sites on their third turn only ([1,1,1,1,1,2]), got %r" % (counts,),
        )

    def test_bot_soak_all_eight_factions_with_heat_and_defender_window(self):
        """16 seeded bot games across all 8 factions (including The Changed in both seats)
        must finish cleanly with no crash and no infinite post-blocks loop."""
        for i in range(16):
            a = KEYS[i % len(KEYS)]
            b = "glow" if i % 4 == 0 else KEYS[(i * 3 + 1) % len(KEYS)]
            if a == b:
                b = KEYS[(KEYS.index(a) + 1) % len(KEYS)]
            g = new_game(a, b, seed=400 + i)
            B.play_out(g)
            self.assertIsNotNone(g.over, "Game %d (%s vs %s) did not finish" % (i, a, b))


if __name__ == "__main__":
    unittest.main()

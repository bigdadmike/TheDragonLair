"""RADFALL card game 0.4.15 (Duet): the rival that plays its own side, the rules it met on the way, saved games, and the reasons."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from radfall import cards as C, engine as E, bots as B, explain as X, saves as S

CARDS = C.load_cards()
FAC = C.derive_factions(CARDS)
DECKS = {k: v for k, v in C.load_decks(CARDS, FAC).items() if not k.startswith("my-")}
KEYS = sorted(DECKS)
PLAIN = next(c for c in CARDS.values() if c["kind"] == "Survivor" and not c["effects"] and not c["keywords"])


def new(a="hollow", b="road", seed=5, **kw):
    kw.setdefault("humans", (False, False))
    return E.Game(DECKS[a], DECKS[b], names=("A", "B"), seed=seed, cards=CARDS, factions=FAC, **kw)


def to(g, want, pid=0, limit=5000):
    n = 0
    while g.pending is not None and not (g.pending["kind"] == want and g.pending["pid"] == pid) and n < limit:
        g.answer(B.choose(g))
        n += 1
    return g


def bare(g):
    """An empty table: only Sites stay."""
    for x in list(g.board):
        if x.kind != "Site":
            g.board.remove(x)
    return g


def body(g, pid, name, p, t, **kw):
    x = g.enter(dict(PLAIN, id="t_" + name, name=name, power=str(p), toughness=str(t), keywords=list(kw.pop("keywords", [])), effects=list(kw.pop("effects", [])), **kw), pid)
    x.sick = False
    return x


def named(word):
    return next(c for c in CARDS.values() if c["name"] == word)


def fight_question(g, pid=0):
    """Ask the bot who attacks on the table as it stands."""
    opts = [{"label": x.name, "value": x.uid, "uid": x.uid, "tag": "attacker"} for x in g.mine(pid) if g.attack_ok(x)]
    g.pending = {"pid": pid, "kind": "attackers", "prompt": "", "options": opts, "multi": True, "show": []}
    return [g.perm(opts[i]["value"]).name for i in B.choose(g)]


HARM = ("damage", "destroy", "tapx", "jam", "bounce", "steal")


class Rival(unittest.TestCase):
    """GEM-582."""

    def test_no_rival_ever_harms_its_own_side(self):
        """Whole games at every setting: no shot, blow or Jam of a rival's is aimed at itself or its own while it had any choice, or could have held it."""
        for s in range(24):
            a, b = KEYS[s % 8], KEYS[(s * 3 + 1 + s // 8) % 8]
            g = new(a, b, seed=100 + s)
            g.brains = (("story", "thick"), ("thick", "story"), ("master", "master"))[s % 3]
            while g.pending is not None:
                d = g.pending
                i = B.choose(g)
                if d["kind"] == "target":
                    o = d["options"][i]
                    if (o.get("effect") or {}).get("do") in HARM and isinstance(o["value"], tuple):
                        kind, ref = o["value"]
                        self.assertNotEqual(ref if kind == "player" else g.perm(ref).ctrl, d["pid"], (d["prompt"], g.log[-4:]))
                g.answer(i)

    def test_it_attacks_when_its_own_blockers_make_it_safe(self):
        """Duet's hand game: six ready attackers stayed home against four blockers, with the player at 8 Life."""
        g = bare(to(new(), "main"))
        g.phase = "fight"
        g.p[0].life, g.p[1].life = 12, 14
        for i in range(6):
            body(g, 0, "Ours%d" % i, 4, 4)
        for i in range(4):
            body(g, 1, "Theirs%d" % i, 3, 3)
        g.brains = ("thick", "thick")
        self.assertGreaterEqual(len(fight_question(g)), 5)
        g.brains = ("story", "story")                        # the easy-going rival still sits on its hands: 12 could come back at 12 Life
        self.assertEqual(fight_question(g), [])

    def test_it_goes_for_a_standing_citadel(self):
        g = bare(to(new(), "main"))
        g.phase = "fight"
        g.p[0].life, g.p[1].life = 6, 22
        for i in range(3):
            body(g, 0, "Ours%d" % i, 3, 2)
        for i in range(2):
            body(g, 1, "Theirs%d" % i, 3, 4)
        g.p[1].standing = g.p[1].complete = True
        g.brains = ("thick", "thick")
        self.assertEqual(len(fight_question(g)), 3)          # 3 gets through whatever they block: 19 Life, and the Stand breaks

    def test_it_stays_home_when_going_would_lose_the_game(self):
        g = bare(to(new(), "main"))
        g.phase = "fight"
        g.p[0].life, g.p[1].life = 3, 30
        body(g, 0, "Wall", 2, 6)
        body(g, 1, "Brute", 5, 5)
        g.brains = ("thick", "thick")
        self.assertEqual(fight_question(g), [])

    def test_the_medkit_is_used_for_its_life_alone(self):
        """One idle line (Purge 3 at 0 Rads) used to ban the whole card."""
        g = bare(to(new(), "main"))
        med = named("Old-World Medkit")
        g.p[0].life, g.p[0].rads = 11, 0
        g.brains = ("thick", "thick")
        self.assertGreater(B._card_score(g, 0, {"card": med, "label": "Open", "keys": 1}), 0)
        g.p[0].life = 30
        self.assertLess(B._card_score(g, 0, {"card": med, "label": "Open", "keys": 1}), 0)

    def test_the_welcomes_setting_picks_the_rival(self):
        for diff, thinks in (("story", False), ("thick", True), ("master", True)):
            g = new(difficulty=diff, humans=(True, False))
            self.assertEqual(B.plans(g, 1), thinks)

    def test_the_sharp_rival_beats_the_easy_one(self):
        """Forty games on fixed seeds, both seats. The table in review/ has the real numbers; this only guards against a broken brain."""
        won = 0
        for s in range(20):
            for brains, seat in ((("thick", "story"), 0), (("story", "thick"), 1)):
                g = new(KEYS[s % 8], KEYS[(s * 3 + 1 + s // 8) % 8], seed=4000 + s)
                g.brains = brains
                B.play_out(g)
                won += g.over["winner"] == seat
        self.assertGreaterEqual(won, 20)

    def test_it_crews_a_rig_only_for_a_fight_it_will_pick(self):
        for wall, want in ((9, False), (0, True)):
            g = bare(new())
            g.brains = ("thick", "thick")
            rig = next(c for c in CARDS.values() if c["kind"] == "Rig" and int(c.get("crew", 0)) == 1)
            r = g.enter(dict(rig, id="t_rig", power="4", toughness="4", effects=[], keywords=[]), 0)
            r.sick = False
            body(g, 0, "Hand", 1, 1).sick = True
            if wall:
                body(g, 1, "Wall", wall, wall)
            opts = g.crews(0)
            self.assertEqual(len(opts), 1)
            g.pending = {"pid": 0, "kind": "main", "prompt": "", "multi": False, "show": [], "options": opts + [{"label": "Fight", "value": ("fight",), "tag": "fight"}, {"label": "End", "value": ("end",), "tag": "end"}]}
            self.assertEqual(B._crew_pays(g, 0, opts[0]), want, "a wall of %d" % wall)
            self.assertEqual((r.crewed, [x.tapped for x in g.survivors(0)]), (False, [False]))

    def test_it_answers_a_big_stockpile_card(self):
        for name, want in (("Orbital Mirror", 1), ("The Second Sun", 1), ("Old-World Medkit", 0)):
            g = new()
            card = named(name)
            o = {"label": "", "value": None, "tag": "pass", "against": card}
            g.pending = {"pid": 0, "kind": "counter", "prompt": "", "multi": False, "show": [], "options": [o, dict(o, label="jam", value=1, tag="cast")]}
            self.assertEqual(B.choose(g), want, name)

    def test_it_reads_only_what_its_seat_can_see(self):
        """Shuffle the other hand and both decks: the answer must not change."""
        import random
        r = random.Random(4)
        g = new("glass", "rust", seed=77)
        n = 0
        while g.pending is not None and n < 400:
            pid = g.pending["pid"]
            i = B.choose(g)
            foe, me = g.p[1 - pid], g.p[pid]
            keep = (list(foe.hand), list(foe.deck), list(me.deck))
            pool = foe.hand + foe.deck
            r.shuffle(pool)
            foe.hand, foe.deck = pool[:len(foe.hand)], pool[len(foe.hand):]
            r.shuffle(me.deck)
            self.assertEqual(B.choose(g), i, g.pending["prompt"])
            foe.hand, foe.deck, me.deck = keep
            g.answer(i)
            n += 1


class RulesFixed(unittest.TestCase):
    """GEM-581, items 2 to 6, and Gandor's v0.4.1 keys that 0.4.14 did not run."""

    def test_outrider_from_gear_counts_the_turn_a_survivor_arrives(self):
        g = bare(to(new(), "main"))
        x = body(g, 0, "Fresh", 2, 2)
        x.sick = True
        self.assertFalse(g.attack_ok(x))
        g.enter(named("Wind Goggles"), 0).att = x.uid
        self.assertTrue(g.attack_ok(x))

    def test_the_bigger_keyword_number_wins(self):
        self.assertEqual(E.kwn(["Hardened 1", "Hardened 3"], "Hardened"), 3)
        self.assertEqual(E.kwn(["Hardened 2", "Hardened 1"], "Hardened"), 2)
        self.assertEqual(E.kwn(["Rooted"], "Rooted"), 1)
        self.assertEqual(E.kwn(["Rooted"], "Aloft"), 0)

    def test_wire_brush_and_oxide_ledger_are_offered(self):
        for name in ("Wire Brush", "Oxide Ledger"):
            self.assertTrue(named(name)["uses"], name)
        g = bare(to(new(), "main"))
        x = body(g, 0, "Bearer", 2, 2)
        brush = g.enter(named("Wire Brush"), 0)
        brush.att = x.uid
        self.assertFalse([o for o in g.abilities(0, "main") if o["uid"] == brush.uid])       # nothing rusty: not offered
        rig = g.enter(next(c for c in CARDS.values() if c["kind"] == "Rig"), 0)
        rig.rust = 1
        self.assertTrue([o for o in g.abilities(0, "main") if o["uid"] == brush.uid])

    def test_each_copy_of_a_rooted_card_has_its_own_save(self):
        g = bare(to(new(), "main"))
        card = dict(PLAIN, id=g.p[0].deckinfo["main"][0], name="Twin", keywords=["Rooted"], effects=[])
        two = g.p[0].deckinfo["main"].count(card["id"])
        self.assertEqual(two, 2)
        a, b = g.enter(card, 0), g.enter(card, 0)
        a.damage = 99
        g.check()
        self.assertTrue(a.rooted_used and not b.rooted_used)
        self.assertFalse(g.enter(card, 0).rooted_used)
        b.damage = 99
        g.check()
        self.assertTrue(g.enter(card, 0).rooted_used)

    def test_every_word_in_the_card_file_means_something(self):
        self.assertEqual(C.word_check(CARDS), [])
        bad = dict(PLAIN, name="Typo", keywords=["Hardend 1"], effects=[{"on": "entr", "do": "drw", "args": ["1"]}, {"on": "cast", "do": "damage", "args": ["2", "atacker"]}])
        self.assertEqual(len(C.word_check({"x": bad})), 4)

    def test_a_rig_may_be_crewed_to_block(self):
        g = bare(to(new(), "main"))
        g.p[1].hand = []
        foe = body(g, 0, "Raider", 3, 3)
        hand = body(g, 1, "Driver", 2, 1)
        rig = g.enter(next(c for c in CARDS.values() if c["kind"] == "Rig" and int(c.get("crew", 1)) <= 2), 1)
        g._gen = g._fight(0)
        g._advance(None)
        g.answer([0])
        self.assertEqual((g.pending["pid"], g.pending["kind"]), (1, "respond"))
        i = next(i for i, o in enumerate(g.pending["options"]) if o.get("tag") == "crew")
        g.answer(i)
        self.assertTrue(hand.tapped and rig.crewed)
        while g.pending["kind"] == "respond":
            g.answer(0)
        self.assertEqual(g.pending["kind"], "block")
        self.assertIn(rig.uid, [o.get("uid") for o in g.pending["options"]])
        self.assertTrue(foe.attacking)

    def test_crewing_spends_only_who_is_needed(self):
        g = bare(new())
        rig = next(c for c in CARDS.values() if c["kind"] == "Rig" and int(c.get("crew", 0)) == 3)
        g.enter(dict(rig, id="t_rig", effects=[], keywords=[]), 0).sick = False
        idle, kid, thug = body(g, 0, "Idle", 0, 3), body(g, 0, "Kid", 1, 1), body(g, 0, "Thug", 3, 1)
        self.assertEqual([list(o["value"][2]) for o in g.crews(0)], [[thug.uid]])
        g.board.remove(thug)
        more = body(g, 0, "Pair", 2, 2)
        self.assertEqual([sorted(o["value"][2]) for o in g.crews(0)], [sorted([kid.uid, more.uid])])
        self.assertFalse(idle.tapped)

    def test_two_rust_flats_add_up(self):
        flat = next(c for c in CARDS.values() if any(e["do"] == "text" and C.TEXT["crew_more"].match(" ".join(e["args"])) for e in c["effects"]))
        g = bare(to(new(), "main"))
        rig = g.enter(next(c for c in CARDS.values() if c["kind"] == "Rig"), 0)
        base = g.crew_need(rig)
        g.enter(flat, 1)
        one = g.crew_need(rig)
        g.enter(flat, 1)
        self.assertEqual(g.crew_need(rig) - one, one - base)

    def test_debt_covers_a_factions_resource(self):
        g = bare(to(new("ring", "road"), "main"))
        for x in list(g.board):
            g.board.remove(x)
        site = next(c for c in CARDS.values() if c["kind"] == "Site" and c.get("makes") == ["Raiders"])
        for _ in range(2):
            g.enter(site, 0).tapped = False
        cost = {"generic": 2, "pips": {"Collectors": 1}}
        self.assertIsNone(g.plan_payment(0, cost))
        self.assertIsNotNone(g.plan_payment(0, cost, less=1))         # the Scrap goes on Debt, Fuel pays the rest
        self.assertIsNone(g.plan_payment(0, {"generic": 2, "pips": {"Collectors": 2}}, less=1))

    def test_a_lent_refrain_works_on_a_plan_of_plain_words(self):
        g = bare(to(new("choir", "road"), "main"))
        g.p[0].echo_next.add("card")
        g.leave_echo(0, named("Ring Market Day"), "cast")            # "Put three Scrap tokens into play."
        self.assertEqual(len(g.p[0].echoes), 1)
        self.assertNotIn("card", g.p[0].echo_next)
        g.p[0].echo_next.add("card")
        g.leave_echo(0, dict(PLAIN, name="Quiet"), "enter")          # does nothing as it arrives: the lent Refrain is still there
        self.assertIn("card", g.p[0].echo_next)

    def test_nothing_is_asked_after_the_winning_hit(self):
        g = bare(to(new(), "main"))
        g.p[1].life = 1
        g.p[1].hand, g.p[0].hand = [], []
        body(g, 0, "Digger", 3, 3, effects=[{"on": "hit", "do": "dig", "args": ["2"]}])
        g._gen = g._fight(0)
        g._advance(None)
        g.answer([0])
        while g.pending is not None and g.pending["kind"] == "respond":
            g.answer(0)
        self.assertIsNotNone(g.over)
        self.assertEqual(g.over["winner"], 0)

    def test_moving_gear_off_a_hurt_survivor_warns_first(self):
        g = to(new(), "main")
        bare(g)
        hurt, other = body(g, 0, "Hurt", 2, 3), body(g, 0, "Other", 2, 2)
        q = g.enter(dict(next(c for c in CARDS.values() if c["name"] == "Lucky Washer"), equip=0), 0)
        q.att, hurt.damage = hurt.uid, 3
        g.plan_payment = lambda *a, **k: []
        self.assertEqual([o["label"] for o in g.equips(0)], ["Equip Lucky Washer onto Other ({0}): Hurt falls without it"])
        self.assertEqual(q.att, hurt.uid)
        hurt.damage = 2
        self.assertEqual([o["label"] for o in g.equips(0)], ["Equip Lucky Washer onto Other ({0})"])

    def test_every_loss_of_life_names_what_did_it(self):
        lines = []
        for seed in range(24):
            a, b = KEYS[seed % 8], KEYS[(seed * 3 + 1 + seed // 8) % 8]
            if a != b:
                lines += B.play_out(new(a, b, seed=900 + seed)).log
        hurt = [l for l in lines if " takes " in l and "(Life" in l]
        self.assertGreater(len(hurt), 100)
        self.assertEqual([l for l in hurt if " from " not in l], [])
        self.assertTrue(any("from the Debt" in l for l in hurt))

    def test_the_log_speaks_as_the_cards_do(self):
        self.assertEqual(C.shown("Boots: Cook +1/+0 until end of turn."), "Boots: Cook +1 strike until the turn ends.")
        self.assertEqual(C.shown("gets -3/-0."), "gets -3 strike.")
        self.assertEqual(C.shown("+2/+1"), "+2 strike and +1 guard")
        self.assertEqual(C.shown("Goat token (2/2)"), "Goat token (2/2)")


class Kept(unittest.TestCase):
    """GEM-585: the seed and the answers rebuild the game."""

    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.old = os.environ.get("RADFALL_SAVES")
        os.environ["RADFALL_SAVES"] = self.dir

    def tearDown(self):
        if self.old is None:
            os.environ.pop("RADFALL_SAVES")
        else:
            os.environ["RADFALL_SAVES"] = self.old
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_a_game_comes_back_at_the_same_question(self):
        """One and two players, own dice and the game's, all three settings, stopped at many places."""
        for s in range(12):
            g = new(KEYS[s % 8], KEYS[(s + 3) % 8], seed=s, humans=(True, s % 2 == 0), dice="own" if s % 3 else "game", difficulty=("story", "thick", "master")[s % 3])
            for _ in range(7 * s + 3):
                if g.pending is not None:
                    g.answer(B.choose(g))
            if g.over:
                continue
            self.assertTrue(S.save(g))
            back, why = S.rebuild(S.peek(), CARDS, FAC)
            self.assertEqual(why, "")
            self.assertEqual(back.log, g.log)
            self.assertEqual([o["label"] for o in back.pending["options"]], [o["label"] for o in g.pending["options"]])
            B.play_out(g)
            B.play_out(back)
            self.assertEqual(back.log, g.log)                # and it goes on the same way

    def test_two_games_in_one_sitting_never_mix(self):
        a, b, c = new(seed=3), new("ring", "rust", seed=4), new(seed=3)
        while a.pending is not None:
            a.answer(B.choose(a))
            if b.pending is not None:
                b.answer(B.choose(b))
        B.play_out(c)
        self.assertEqual(a.log, c.log)

    def test_half_a_file_falls_back_to_the_one_before(self):
        g = to(new(humans=(True, False)), "main")
        S.save(g)
        g.answer(0)
        S.save(g)
        with open(S.path(), "w", encoding="utf-8") as f:
            f.write('{"format": 1, "answers": [0, 1')
        d = S.peek()
        self.assertEqual(len(d["answers"]), len(g.answers) - 1)
        self.assertIsNotNone(S.rebuild(d, CARDS, FAC)[0])
        S.clear()
        self.assertIsNone(S.peek())

    def test_changed_cards_or_rules_are_said_not_guessed(self):
        g = to(new(humans=(True, False)), "main")
        S.save(g)
        d = S.peek()
        got, why = S.rebuild(dict(d, cards={"version": "0.1", "print": "x"}), CARDS, FAC)
        self.assertIsNone(got)
        self.assertIn("cards have changed", why)
        got, why = S.rebuild(dict(d, stands="x"), CARDS, FAC)
        self.assertIsNone(got)
        self.assertIn("rules have changed", why)
        got, why = S.rebuild(dict(d, answers=[99]), CARDS, FAC)
        self.assertIsNone(got)


class Decks(unittest.TestCase):
    """GEM-580, second part."""

    def test_a_damaged_deck_is_left_out_and_named(self):
        data, tmp = C.DATA, tempfile.mkdtemp()
        try:
            shutil.copytree(data, os.path.join(tmp, "data"))
            C.DATA = os.path.join(tmp, "data")
            good = dict(DECKS["hollow"], key="my-hollow")
            whole = json.dumps(good)
            for name, text in (("my_road.json", whole[:len(whole) // 2]), ("my_rust.json", ""), ("my_hollow.json", whole),
                               ("my_ring.json", json.dumps(dict(DECKS["ring"], key="my-ring", main=["rf_gone_001"] * 50))), ("my_choir.json", "[]")):
                with open(os.path.join(C.DATA, "decks", name), "w", encoding="utf-8") as f:
                    f.write(text)
            trouble = []
            decks = C.load_decks(CARDS, FAC, trouble)
            self.assertIn("my-hollow", decks)
            self.assertEqual([k for k in decks if k.startswith("my-")], ["my-hollow"])
            self.assertEqual(len([k for k in decks if not k.startswith("my-")]), 8)
            self.assertEqual(len(trouble), 4)
            self.assertTrue(any("my_ring.json" in l and "doesn't have" in l for l in trouble))
            self.assertTrue(os.path.exists(os.path.join(C.DATA, "decks", "my_road.json")))
        finally:
            C.DATA = data
            shutil.rmtree(tmp, ignore_errors=True)


class Why(unittest.TestCase):
    """GEM-584: the table explains itself, and what it says is so."""

    def test_reasons_numbers_and_fights_over_whole_games(self):
        blows = 0
        for s in range(10):
            g = new(KEYS[s % 8], KEYS[(s * 3 + 1) % 8], seed=600 + s)
            while g.pending is not None:
                d = g.pending
                pid, me = d["pid"], g.p[d["pid"]]
                for x in g.board:                            # the parts add up to the number on the card
                    if "power" in x.card:
                        p, t = int(x.card["power"]), int(x.card["toughness"])
                        for _, a, b in g.stat_parts(x):
                            p, t = p + a, t + b
                        self.assertEqual((max(0, p), t), g.stats(x), (x.name, g.stat_parts(x)))
                if d["kind"] in ("main", "respond", "counter"):   # every card that isn't lit has a reason, and no lit card has one
                    spots = ([(CARDS[c], "hand", None) for c in me.hand] + [(CARDS[v["id"]], "vault", None) for v in me.vault if not v["used"]]
                             + [(CARDS[st["id"]], "citadel", slot) for slot, st in me.cit.items() if st["state"] == "zone"])
                    for c, where, slot in spots:
                        lit = any(o.get("card") is c for o in d["options"])
                        self.assertEqual(bool(X.why_not(g, pid, c, where, slot)), not lit, (c["name"], d["kind"]))
                if d["kind"] == "respond" and d["prompt"].startswith("Blocks are set"):      # what the preview says is what happens
                    told = []
                    for a in [x for x in g.board if x.attacking]:
                        bs = [b for b in g.board if b.blocking == a.uid]
                        if bs:
                            down, downs = X.clash(g, a, bs)
                            told += [(x, f and not X._saved(g, x)) for x, f in [(a, down)] + list(zip(bs, downs))]
                    n0 = len(g.log)
                    g.answer(0)
                    asked = False
                    while g.pending is not None and g.phase == "fight":
                        asked = True
                        g.answer(B.choose(g))
                    if not g.over and not asked and not any(" takes " in l and "Life" not in l for l in g.log[n0:]):
                        for x, f in told:
                            blows += 1
                            self.assertEqual(x not in g.board, f, (x.name, g.log[n0:]))
                    continue
                g.answer(B.choose(g))
        self.assertGreater(blows, 20)

    def test_a_cost_that_changed_names_who_changed_it(self):
        g = bare(to(new(), "main"))
        icon = next(c for c in CARDS.values() if any(e["do"] == "text" and C.TEXT["tactic_tax"].match(" ".join(e["args"])) for e in c["effects"]))
        g.enter(icon, 1)
        tactic = next(c for c in CARDS.values() if c["kind"] == "Tactic" and not c["vault"])
        self.assertTrue(any(icon["name"] in l and "more" in l for l in X.cost_notes(g, 0, tactic)))

    def test_the_line_under_send_names_who_one_blocker_could_bring_down(self):
        g = bare(new())
        me = body(g, 0, "Chiefly", 8, 8)
        body(g, 1, "Titan", 9, 7)
        self.assertTrue(any("Chiefly falls" in l for l in X.attack_notes(g, 0, [me.uid])))
        me.card["toughness"] = "10"
        self.assertFalse(any("falls" in l for l in X.attack_notes(g, 0, [me.uid])))

    def test_the_lines_know_a_fight_the_chief_wins(self):
        g = bare(new())
        me = body(g, 0, "Bossly", 7, 7)
        me.slot = "chief"
        g.p[1].reck = 8
        self.assertTrue(X.attack_notes(g, 0, [me.uid])[0].startswith("Nobody can block, Bossly wins it by the Reckoning"))
        body(g, 1, "Wall", 0, 9)
        self.assertTrue(X.attack_notes(g, 0, [me.uid])[0].startswith("If nobody blocks, Bossly wins it"))
        g.p[1].reck = 2
        self.assertIn("Unblocked, Bossly takes the Reckoning to 9 of 15.", X.attack_notes(g, 0, [me.uid]))
        g.p[1].reck, me.attacking = 8, True
        self.assertIn("Bossly, their Chief, has dealt you 8 of 15: unblocked, that ends it.", X.block_notes(g, 1))

    def test_the_debt_question_says_one_comes_off_either_way(self):
        g = new()
        g.p[0].debt = 3
        self.assertEqual(X.debt_notes(g, 0), ["Either way 1 Debt comes off, and you still owe 2."])

    def test_every_keyword_has_a_line(self):
        for c in CARDS.values():
            for k in c["keywords"]:
                word = C.shown(k.split(" ")[0])
                self.assertTrue(any(l.startswith(word) for l in X.keyword_notes(c)), (c["name"], k))


def window(code):
    """Runs code in the window. Every deal in it has a fixed seed: with a new one each run, a game now and then ended before the test had left it (NetRunner, 0.4.15)."""
    try:
        import pygame  # noqa: F401
    except ImportError:
        raise unittest.SkipTest("no pygame on this machine")
    head = ("import os,sys;ROOT=%r;sys.path.insert(0,ROOT);sys.path.insert(0,os.path.join(ROOT,'view'));sys.argv=['play.py','--seed','415']\n"
            "os.environ['SDL_VIDEODRIVER']='dummy';os.environ['SDL_AUDIODRIVER']='dummy'\n"
            "import play as V\nfrom radfall import engine as E, bots as B, saves as S\n"
            "app=V.App();app.ASK_GUARD_MS=0;app.END_GUARD_MS=0\n"
            "ks=sorted(k for k in app.decks if not k.startswith('my-'))\n"
            "def go(n):\n"
            "    for _ in range(n):\n"
            "        if app.g is None or app.g.pending is None: return\n"
            "        if app.curtain is not None: app.click(('uncurtain',)); continue\n"
            "        if app.acting: app.next_at=0; app.tick(); continue\n"
            "        w=B.choose(app.g)\n"
            "        if app.g.pending['multi']:\n"
            "            app.multi=set(w); app.click(('confirm',))\n"
            "        else:\n"
            "            app.click(('opt',w))\n"
            "            if isinstance(app.sub,tuple): app.click(('sure',w))\n") % ROOT
    tmp = tempfile.mkdtemp()
    try:
        r = subprocess.run([sys.executable, "-c", head + code], capture_output=True, text=True, timeout=115, env=dict(os.environ, RADFALL_SAVES=tmp))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if r.returncode:
        raise AssertionError(r.stdout[-600:] + r.stderr[-1500:])
    return r.stdout


class Window(unittest.TestCase):
    def test_leave_and_go_on_in_the_window(self):
        """One player and two, own dice and the game's: leave at a question, start the program again, and Go on opens at that question."""
        out = window(
            "for hot,dice,n in ((False,'game',60),(False,'own',70),(True,'own',80),(True,'game',41)):\n"
            "    app.hot=hot;app.pick.update(diff='thick',dice=dice,you=ks[2],rival=ks[5]);app.start();go(n)\n"
            "    assert app.g.pending is not None,'the game ended before anyone could leave it'\n"
            "    g=app.g\n"
            "    while app.acting: app.next_at=0;app.tick()\n"
            "    q=[o['label'] for o in g.pending['options']];log=list(g.log)\n"
            "    app.click(('leave',));app.click(('quit_yes',));assert app.stage=='welcome'\n"
            "    two=V.App();assert two.waiting is not None;two.draw();two.click(('resume',));two.draw()\n"
            "    assert two.g.log==log and [o['label'] for o in two.g.pending['options']]==q and two.hot==hot\n"
            "    if hot: assert two.curtain==two.g.pending['pid']\n"
            "    print('back at', two.g.pending['kind'])\n")
        self.assertEqual(out.count("back at"), 4, out)

    def test_a_finished_game_is_not_offered_again_and_a_new_one_opens_clean(self):
        out = window(
            "app.hot=True;app.pick.update(diff='thick',dice='game',you=ks[0],rival=ks[1]);app.start();app.curtain=1;app.hot=False;app.start()\n"
            "assert app.curtain is None and app.viewer==0,'a one-player game opened behind the curtain'\n"
            "app.quick=True;go(3000);assert app.g.over;app.draw();assert S.peek() is None\n"
            "app.click(('look',));app.draw();app.click(('look',));app.click(('redeal',));assert app.g.over is None;print('clean')\n")
        self.assertIn("clean", out)

    def test_the_rivals_turn_comes_a_step_at_a_time_and_plays_the_same(self):
        out = window(
            "app.pick.update(diff='thick',dice='game',you=ks[3],rival=ks[4]);sys.argv[2]='9';app.start();go(700);a=list(app.g.log);n=len(app.g.answers)\n"
            "app.start();app.quick=True;go(4000);b=list(app.g.log)\n"
            "assert b[:len(a)-1]==a[:-1],'the pace changed the game'\n"
            "app.quick=False;app.start()\n"
            "steps=0\n"
            "while app.g.pending and app.g.round_no()<6:\n"
            "    if app.acting:\n"
            "        k=len(app.g.log);app.next_at=0;app.tick();app.draw();steps+=len(app.g.log)>k\n"
            "    else: go(1)\n"
            "print('steps',steps);assert steps>12\n"
            "while not app.acting: go(1)\n"
            "app.click(('skip',));assert not app.acting;app.click(('recap',));app.draw();app.press((5,5));assert not app.recap;print('ok')\n")
        self.assertIn("ok", out)

    def test_every_word_can_be_read(self):
        """GEM-583: whole games over all eight factions, every word against what is behind it."""
        try:
            import pygame  # noqa: F401
        except ImportError:
            self.skipTest("no pygame on this machine")
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "contrast.py"), "8"], capture_output=True, text=True, timeout=115)
        self.assertEqual(r.returncode, 0, r.stdout[-1500:] + r.stderr[-800:])

    def test_an_error_leaves_a_note_and_the_game(self):
        out = window(
            "V.CRASH=os.path.join(os.environ['RADFALL_SAVES'],'crash.txt');app.pick.update(diff='thick',dice='game',you=ks[3],rival=ks[4]);app.start();go(30)\n"
            "V.pygame.display.message_box=lambda *a,**k:None\n"
            "try: raise KeyError('made up')\n"
            "except Exception: V.stopped(app)\n"
            "t=open(V.CRASH,encoding='utf-8').read();assert 'made up' in t and 'seed' in t and S.peek() is not None;print('noted')\n")
        self.assertIn("press Go on", out)
        self.assertIn("noted", out)


if __name__ == "__main__":
    unittest.main()

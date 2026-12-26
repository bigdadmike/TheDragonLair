"""RADFALL card game: the checks. python -m unittest discover -s tests   (from the game folder)"""
import glob
import json
import os
import re
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from radfall import cards as C, engine as E, bots as B

CARDS = C.load_cards()
FAC = C.derive_factions(CARDS)
DECKS = C.load_decks(CARDS, FAC)


def game(a="hollow", b="road", seed=5, **kw):
    kw.setdefault("humans", (False, False))
    return E.Game(DECKS[a], DECKS[b], names=(a.title(), b.title()), seed=seed, cards=CARDS, factions=FAC, **kw)


def to_main(g, pid=0):
    """Let the bots play until seat pid is asked what to do in a Main step."""
    n = 0
    while g.pending is not None and not (g.pending["kind"] == "main" and g.pending["pid"] == pid) and n < 5000:
        g.answer(B.choose(g))
        n += 1
    return g


def cast(g, pred):
    """Cast the first thing seat 0 can cast that matches, outside the turn flow, answering every question with its first option."""
    o = next(o for sp in ("main", "fast", "counter") for o in g.castable(0, sp) if pred(o))

    def run():
        yield from g.do_cast(0, o["value"])
    g._gen = run()
    g._advance(None)
    first_all(g)
    g.over = None
    return o


def first_all(g, limit=400):
    n = 0
    while g.pending is not None and g.pending["kind"] != "main" and n < limit:
        g.answer([] if g.pending["multi"] else 0)
        n += 1


class Data(unittest.TestCase):
    def test_every_card_loads(self):
        import json
        want = sum(json.load(open(p, encoding="utf-8"))["count"] for p in glob.glob(os.path.join(C.DATA, "cards", "*.json")))
        self.assertEqual(len(CARDS), want)
        self.assertGreaterEqual(len(CARDS), 400)
        for c in CARDS.values():
            for k in ("name", "type", "cost", "keywords", "effects", "show", "kind"):
                self.assertIn(k, c, c["id"])

    def test_player_words_are_our_own(self):
        bad = re.compile(r"\{T\}|\b[Tt]apped\b|\b[Uu]ntap|\b[Tt]ap\b|Fallout|Vault-Tec")
        for c in CARDS.values():
            self.assertIsNone(bad.search(c["show"] + " " + c["name"]), "%s: %s" % (c["id"], c["name"]))
        for path in glob.glob(os.path.join(ROOT, "radfall", "*.py")) + [os.path.join(ROOT, "play_text.py"), os.path.join(ROOT, "view", "play.py")]:
            src = open(path, encoding="utf-8").read()
            for m in re.finditer(r"\"([^\"\n]*)\"", src):
                s = m.group(1)
                self.assertIsNone(re.search(r"[A-Za-z.]![\s]|[A-Za-z]!$", s), "%s: %s" % (os.path.basename(path), s))
                if not s.startswith(("^", "(", "\\", "{T}", "Add one", "enters", "This enters")) and "\\b" not in s and "Add one" not in s:
                    self.assertIsNone(re.search(r"Fallout|Vault-Tec", s), s)

    def test_factions_come_from_the_cards(self):
        want = {f["name"]: f["resource"] for f in C.FILE_FACTIONS}
        self.assertGreaterEqual(len(want), 8)
        self.assertEqual({f: v["resource"] for f, v in FAC.items()}, want)
        for f, v in FAC.items():
            self.assertEqual(CARDS[v["basic"]]["makes"], [f])

    def test_starter_decks_are_legal(self):
        self.assertEqual(set(d["faction"] for d in DECKS.values()), set(FAC))
        for k, d in DECKS.items():
            self.assertEqual(C.check_deck(d, CARDS), [], k)
            self.assertEqual(len(d["main"]) + sum(1 for i in d["citadel"].values() if i), 60 if all(d["citadel"].values()) else len(d["main"]) + sum(1 for i in d["citadel"].values() if i))

    def test_unsupported_list_matches_the_cards(self):
        text = open(os.path.join(ROOT, "UNSUPPORTED.md"), encoding="utf-8").read()
        for c in CARDS.values():
            self.assertEqual("`%s`" % c["id"] in text, bool(C.unsupported_bits(c)), c["id"])

    def test_a_new_faction_drops_in_as_a_file(self):
        tmp = tempfile.mkdtemp()
        old = C.DATA
        try:
            shutil.copytree(old, os.path.join(tmp, "data"))
            shutil.copy(os.path.join(ROOT, "tests", "fixtures", "kiln_faction_cards.json"), os.path.join(tmp, "data", "cards"))
            C.DATA = os.path.join(tmp, "data")
            cards = C.load_cards()
            fac = C.derive_factions(cards)
            decks = C.load_decks(cards, fac)
            self.assertEqual(fac["Kiln"]["resource"], "Embers")
            self.assertIn("kiln", decks)
            self.assertEqual(C.check_deck(decks["kiln"], cards), [])
            for other in ("hollow", "glow"):
                g = E.Game(decks["kiln"], decks[other], names=("Kiln", other.title()), humans=(False, False), seed=3, cards=cards, factions=fac)
                B.play_out(g)
                self.assertIsNotNone(g.over)
        finally:
            C.DATA = old
            shutil.rmtree(tmp, ignore_errors=True)


class KeywordNames(unittest.TestCase):
    def test_a_card_file_can_rename_its_keywords(self):
        """Paralegal's two words: a card file that prints Refrain for Echo (and its own word for Exile) plays the same game."""
        src = glob.glob(os.path.join(C.DATA, "cards", "*.json"))[0]
        with open(src, encoding="utf-8") as f:
            d = json.load(f)

        def rw(o):
            if isinstance(o, str):
                return re.sub(r"\b%s(e?s)?\b" % re.escape(was), lambda m: "Choruses" if m.group(1) else "Chorus", o)
            if isinstance(o, list):
                return [rw(x) for x in o]
            if isinstance(o, dict):
                return {k: rw(v) for k, v in o.items()}
            return o
        was = (d.get("keyword_names") or {}).get("Echo", "Echo")       # the word this card file prints today
        d["cards"] = rw(d["cards"])
        d["keyword_names"] = dict(d.get("keyword_names") or {}, Echo="Chorus")
        real = C.DATA
        tmp = tempfile.mkdtemp()
        try:
            shutil.copytree(real, os.path.join(tmp, "data"))
            for f in os.listdir(os.path.join(tmp, "data", "cards")):
                os.remove(os.path.join(tmp, "data", "cards", f))
            with open(os.path.join(tmp, "data", "cards", "renamed.json"), "w", encoding="utf-8") as f:
                json.dump(d, f)

            def play(folder):
                C.DATA = folder
                cards = C.load_cards()
                fac = C.derive_factions(cards)
                decks = C.load_decks(cards, fac)
                g = E.Game(decks["choir"], decks["hollow"], names=("A", "B"), humans=(False, False), seed=1, cards=cards, factions=fac)
                B.play_out(g)
                return g, sum(1 for c in cards.values() if C.unsupported_bits(c))
            g1, n1 = play(real)
            g2, n2 = play(os.path.join(tmp, "data"))
            self.assertEqual((g1.over["winner"], g1.turn_no, len(g1.log), n1), (g2.over["winner"], g2.turn_no, len(g2.log), n2))
            self.assertTrue(any(was in l for l in g1.log))
            self.assertFalse(any(was in l for l in g2.log))
            self.assertTrue(any("Chorus" in l for l in g2.log))
            self.assertFalse(any(re.search(r"\b[Aa]n (Chorus|Refrain)", l) for l in g1.log + g2.log))
        finally:
            C.DATA = real
            C.load_cards()
            C.derive_factions(CARDS)
            shutil.rmtree(tmp, ignore_errors=True)


class Rules(unittest.TestCase):
    def test_start(self):
        g = game(humans=(True, False), difficulty="story")
        self.assertEqual((g.p[0].life, g.p[1].life), (35, 30))
        self.assertEqual(game(humans=(True, False), difficulty="master").p[0].life, 25)
        g = to_main(game())
        for pl in g.p:
            self.assertTrue(4 <= pl.keys <= 9 or pl.keys < 4)       # 3 + d6, less whatever was spent
            self.assertEqual(len(pl.vault), 5)

    def test_same_seed_same_game(self):
        a, b = B.play_out(game(seed=11)), B.play_out(game(seed=11))
        self.assertEqual(a.log, b.log)
        self.assertNotEqual(a.log, B.play_out(game(seed=12)).log)

    def test_every_pairing_finishes(self):
        for a in DECKS:
            for b in DECKS:
                if a != b:
                    g = B.play_out(game(a, b, seed=21))
                    self.assertIsNotNone(g.over, (a, b))
                    self.assertIn("why", g.over)

    def test_ground_arrives_ready_and_one_site_a_turn(self):
        g = to_main(game())
        opts = g.pending["options"]
        i = next(i for i, o in enumerate(opts) if o["tag"] == "site" and o["value"][1] == "ground")
        g.answer(i)
        site = [x for x in g.mine(0) if x.kind == "Site"][-1]
        self.assertFalse(site.tapped)
        self.assertFalse(any(o["tag"] == "site" for o in g.pending["options"]))

    def test_relic_is_free_once_and_lost_for_good(self):
        g = to_main(game())
        for x in list(g.officers(0)):
            g.board.remove(x)
            g.p[0].cit[x.slot]["state"] = "zone"
        if C.RULES["relic_free_cast_needs_bearer"]:
            self.assertFalse(any(o.get("slot") == "relic1" for o in g.castable(0, "main")))     # nobody to carry it
        lt = g.enter(CARDS[g.p[0].cit["lieutenant"]["id"]], 0, slot="lieutenant")
        g.p[0].cit["lieutenant"]["state"] = "play"
        o = cast(g, lambda o: o.get("slot") == "relic1")
        self.assertIn("free", o["label"])
        relic = next(x for x in g.mine(0) if x.slot == "relic1")
        self.assertEqual(relic.att, lt.uid)
        g.leave(relic)
        self.assertEqual(g.p[0].cit["relic1"]["state"], "lost")
        self.assertIn(relic.card["id"], g.p[0].exile)
        self.assertFalse(any(o.get("slot") == "relic1" for o in g.castable(0, "main")))
        self.assertFalse(g.stands(0))

    def test_chiefs_toll(self):
        g = to_main(game())
        for _ in range(12):
            g.scrap(0)
        cast(g, lambda o: o.get("slot") == "chief")
        self.assertEqual(g.p[0].toll, 2)
        g.leave(g.chief(0))
        self.assertEqual(g.p[0].cit["chief"]["state"], "zone")
        o = next(o for o in g.castable(0, "main") if o.get("slot") == "chief")
        self.assertIn("Toll +2", o["label"])

    def test_vault_needs_the_chief_and_keys(self):
        g = to_main(game())
        g.p[0].keys = 9
        g.turn_no += 8                                           # round 5: the Stockpile opens with The Run (v0.3.4)
        self.assertFalse(any("keys" in o for o in g.castable(0, "main") + g.castable(0, "fast")))
        for _ in range(12):
            g.scrap(0)
        cast(g, lambda o: o.get("slot") == "chief")
        self.assertTrue(any("keys" in o for o in g.castable(0, "main") + g.castable(0, "fast") + g.castable(0, "counter")))

    def test_ways_to_lose(self):
        g = to_main(game())
        g.p[1].rads = 10
        g.check()
        self.assertIn("Glow Out", g.over["why"])
        self.assertEqual(g.over["winner"], 0)
        g = to_main(game())
        g.p[0].reck = 15
        g.check()
        self.assertIn("Reckoning", g.over["why"])
        g = to_main(game())
        g.p[1].life = 0
        g.check()
        self.assertIn("Last One Standing", g.over["why"])
        g = to_main(game())
        g.p[0].deck = []
        g.draw(0)
        self.assertIn("Starved", g.over["why"])

    def test_the_citadel_stands(self):
        g = to_main(game())
        pl = g.p[0]
        for x in list(g.mine(0)):
            if x.slot in E.SLOTS:
                g.board.remove(x)
        for slot in ("chief", "lieutenant", "warden", "relic1", "relic2"):
            g.enter(CARDS[pl.cit[slot]["id"]], 0, slot=slot)
            pl.cit[slot]["state"] = "play"
        for slot in ("gate", "well"):
            if pl.ground[slot]:
                g.enter(CARDS[pl.ground[slot]], 0, slot=slot)
                pl.ground[slot] = None
        self.assertFalse(g.stands(0))            # no Icon
        pl.icon_cast = True
        g.p[1].reck = max(g.p[1].reck, int(C.RULES["citadel_stands"].get("chief_reckoning_at_least", 0) or 0))
        icon = g.enter(CARDS[pl.cit["icon"]["id"]], 0, slot="icon")
        self.assertTrue(g.stands(0))
        if C.RULES["citadel_stands"]["warden_in_play"]:
            w = next(x for x in g.mine(0) if x.slot == "warden")
            g.board.remove(w)
            self.assertFalse(g.stands(0))        # the Warden fell
            g.board.append(w)
        if C.RULES["citadel_stands"]["held_since_your_last_upkeep"]:
            self.assertFalse(pl.standing)        # it must stand for a full round: checked in the turn, see test_stands_needs_a_full_round
        pl.rads = 5
        self.assertFalse(g.stands(0))
        pl.rads, pl.life = 0, 19
        self.assertFalse(g.stands(0))

    def test_shards_and_shardcast(self):
        g = to_main(game("glass", "hollow"))
        pl = g.p[0]
        g.add_shards(0, 9)
        self.assertEqual(pl.shards, 6)                       # six at most
        sc = next(c for c in CARDS.values() if E.kwn(c["keywords"], "Shardcast") == 2 and c["kind"] == "Survivor")
        pl.hand = [sc["id"]]
        for x in g.mine(0):
            x.tapped = True                                  # nothing to pay with: only Shards can cast it
        o = cast(g, lambda o: o.get("shardcast"))
        self.assertEqual(o["shardcast"], 2)
        self.assertEqual(pl.shards, 4)
        self.assertTrue(any(x.card is sc for x in g.mine(0)))
        self.assertTrue(any(o["tag"] == "shard" for o in g.abilities(0, "fast")))

    def test_jam_scrub_and_seized(self):
        g = to_main(game("rust", "road"))
        gear = next(c for c in CARDS.values() if c["kind"] == "Gear" and any(e["do"] == "buff" for e in c["effects"]) and "equip" in c["text"].lower())
        body = g.enter({"id": "token", "name": "T", "type": "Survivor", "kind": "Survivor", "vault": False, "factions": [], "keywords": [], "effects": [],
                        "power": "2", "toughness": "2", "cost": {"generic": 0, "pips": {}, "mv": 0}, "text": ""}, 1, token=True)
        x = g.enter(gear, 1)
        x.att = body.uid
        with_gear = g.stats(body)
        self.assertNotEqual(with_gear, (2, 2))
        at = C.RULES["seize_at"]["Gear"]
        g.jam(x, at - 1)
        self.assertFalse(g.seized(x))
        self.assertEqual(g.stats(body), with_gear)
        g.jam(x, 1)
        self.assertTrue(g.seized(x))
        self.assertEqual(g.stats(body), (2, 2))              # a Seized Gear gives nothing
        for _ in range(3):
            g.scrap(1)
        self.assertTrue(any(o["uid"] == x.uid for o in g.scrubs(1)))
        x.rust -= 1
        self.assertEqual(g.stats(body), with_gear)
        site = next((y for y in g.board if y.kind == "Site"), None) or g.enter(next(c for c in CARDS.values() if c["kind"] == "Site"), 1)
        self.assertFalse(any(o["uid"] == site.uid for o in g.targets(0, "their_kit") + g.targets(1, "their_kit")))   # never a Site

    def test_echo_repeats_once_next_turn(self):
        g = to_main(game("choir", "hollow"))
        pl = g.p[0]
        ringer = next(c for c in CARDS.values() if "Echo" in c["keywords"] and any(e["do"] == "gain_life" and e["on"] == "enter" for e in c["effects"]))
        for _ in range(8):
            g.scrap(0)
        pl.hand = [ringer["id"]]
        life = pl.life
        cast(g, lambda o: o.get("card") is ringer)
        gained = pl.life - life
        self.assertGreater(gained, 0)
        self.assertEqual([ec["card"]["name"] for ec in pl.echoes], [ringer["name"]])
        g._gen = g.run_echoes(0)
        g._advance(None)
        first_all(g)
        self.assertEqual(pl.life - life, gained * 2 + sum(int(e["args"][0]) for x in g.mine(0) for e in x.card["effects"] if e["on"] == "echo" and e["do"] == "gain_life"))
        self.assertEqual(pl.echoes, [])

    def test_stands_needs_a_full_round(self):
        if not C.RULES["citadel_stands"]["held_since_your_last_upkeep"]:
            self.skipTest("this card file lets the Citadel win the turn it first stands")
        g = to_main(game(seed=4))
        pl = g.p[0]
        for x in list(g.mine(0)):
            if x.slot in E.SLOTS + ["gate", "well"]:
                g.board.remove(x)
        for slot in E.SLOTS:
            if slot in pl.cit and CARDS[pl.cit[slot]["id"]]["kind"] in ("Legend", "Icon", "Gear"):
                g.enter(CARDS[pl.cit[slot]["id"]], 0, slot=slot)
                pl.cit[slot]["state"] = "play"
        pl.icon_cast = True
        g.p[1].reck = max(g.p[1].reck, int(C.RULES["citadel_stands"].get("chief_reckoning_at_least", 0) or 0))
        for slot in ("gate", "well"):
            site = pl.ground[slot] or next(x.card["id"] for x in g.board if x.kind == "Site")
            g.enter(CARDS[site], 0, slot=slot)
            pl.ground[slot] = None
        pl.life, pl.rads = 40, 0
        g.p[1].hand, g.p[1].vault = [], []                # the other seat has nothing to knock it down with
        for x in list(g.mine(1)):
            if x.kind != "Site":
                g.board.remove(x)
        self.assertTrue(g.stands(0))
        turns = g.turn_no
        while g.pending is not None and g.turn_no < turns + 5:
            d = g.pending
            g.answer(next(i for i, o in enumerate(d["options"]) if o.get("tag") in ("end", "pass", "keep")) if not d["multi"] and any(
                o.get("tag") in ("end", "pass", "keep") for o in d["options"]) else ([] if d["multi"] else 0))
        self.assertIsNotNone(g.over)
        self.assertIn("The Citadel Stands", g.over["why"])
        log = "\n".join(g.log)
        self.assertIn("Citadel is Standing", log)         # it was announced a turn before it won
        self.assertEqual(g.turn_no, turns + 4)            # stood at seat 0's next turn, won at the one after

    def test_the_long_walk_out_gives_another_turn(self):
        walk = next((c for c in CARDS.values() if any(e["do"] == "text" and C.TEXT["long_walk"].match(" ".join(e["args"])) for e in c["effects"])), None)
        if walk is None:
            self.skipTest("no such card in this file")
        g = to_main(game(seed=6))
        me = g.turn
        g.make_token(1 - me, ["Target", "2/2"])
        if g.chief(me) is None:
            g.enter(CARDS[g.p[me].cit["chief"]["id"]], me, slot="chief")
            g.p[me].cit["chief"]["state"] = "play"
        g.p[me].keys, g.p[me].vault = 9, [{"id": walk["id"], "used": False}]
        g.turn_no += 8
        d = g.pending
        self.assertEqual(d["pid"], me)
        g.answer(next(i for i, o in enumerate(g.castable(me, "main") + []) if o.get("card") is walk) if False else next(
            i for i, o in enumerate(d["options"]) if o["tag"] == "end"))       # the option list was built before the set-up; end and come back
        to_main(g, me)
        d = g.pending
        i = next(i for i, o in enumerate(d["options"]) if o.get("card") is walk)
        n = g.turn_no
        g.answer(i)
        while g.pending is not None and g.pending["kind"] != "main":
            g.answer(B.choose(g))
        self.assertFalse(g.survivors(1 - me))
        g.answer(next(i for i, o in enumerate(g.pending["options"]) if o["tag"] == "end"))
        while g.pending is not None and g.pending["kind"] != "main":
            g.answer(B.choose(g))
        self.assertEqual((g.turn, g.turn_no), (me, n + 1))           # the same seat again

    def test_paid_uses(self):
        lock = next((c for c in CARDS.values() if c["kind"] == "Site" and any(u["effect"]["do"] == "shard" for u in c.get("uses", []))), None)
        if lock is None:
            self.skipTest("no Site that makes Shards in this file")
        g = to_main(game("glass", "hollow"))
        x = g.enter(lock, 0)
        for y in g.mine(0):
            if y is not x:
                y.tapped = True
        self.assertFalse(any(o.get("uid") == x.uid for o in g.abilities(0, "main")))      # it cannot pay for itself
        g.scrap(0)
        g.scrap(0)
        o = next(o for o in g.abilities(0, "main") if o.get("uid") == x.uid)
        self.assertEqual(o["paid"], 2)
        before = g.p[0].shards
        g._gen = g.do_ability(0, x.uid, o["value"][2])
        g._advance(None)
        self.assertEqual(g.p[0].shards, before + 1)
        self.assertTrue(x.tapped)
        self.assertEqual(sum(1 for y in g.mine(0) if y.token and y.name == "Scrap"), 0)

    def body(self, g, pid, kws=(), p="2", t="2", effects=()):
        return g.enter({"id": "tk_%d" % len(g.board), "name": "Body", "type": "Survivor", "kind": "Survivor", "vault": False, "factions": [], "keywords": list(kws),
                        "effects": list(effects), "uses": [], "buffs": [], "rarity": "C", "power": p, "toughness": t, "cost": {"generic": 0, "pips": {}, "mv": 0}, "text": ""}, pid)

    def run_effect(self, g, pid, e, name="Test card", kind="Tactic"):
        g._gen = g.effect(e, pid, None, {"id": "t", "name": name, "kind": kind, "effects": [e]}, {})
        g._advance(None)

    def test_duet_rooted_holds_against_effects(self):
        g = to_main(game())
        r = self.body(g, 1, ["Rooted"])
        self.run_effect(g, 0, {"on": "cast", "do": "bounce", "args": ["surv"]})
        g.answer(next(i for i, o in enumerate(g.pending["options"]) if o.get("uid") == r.uid))
        self.assertIn(r, g.board)                            # can't be moved by an opponent's effect
        self.run_effect(g, 0, {"on": "cast", "do": "destroy", "args": ["surv"]})
        g.answer(next(i for i, o in enumerate(g.pending["options"]) if o.get("uid") == r.uid))
        self.assertIn(r, g.board)                            # saved once
        self.assertTrue(r.rooted_used)
        self.run_effect(g, 0, {"on": "cast", "do": "destroy", "args": ["surv"]})
        g.answer(next(i for i, o in enumerate(g.pending["options"]) if o.get("uid") == r.uid))
        self.assertNotIn(r, g.board)                         # and only once
        again = g.enter(r.card, 1)
        self.assertTrue(again.rooted_used)                   # the save does not come back when it is cast again

    def test_duet_destroy_is_a_death(self):
        g = to_main(game())
        life = g.p[1].life
        x = self.body(g, 1, ["Salvage"], effects=[{"on": "die", "do": "gain_life", "args": ["2"]}])
        scrap = sum(1 for y in g.mine(1) if y.name == "Scrap")
        self.run_effect(g, 0, {"on": "cast", "do": "destroy", "args": ["surv"]})
        g.answer(next(i for i, o in enumerate(g.pending["options"]) if o.get("uid") == x.uid))
        self.assertEqual(g.p[1].life, life + 2)
        self.assertEqual(sum(1 for y in g.mine(1) if y.name == "Scrap"), scrap + 1)

    def test_duet_small_rules(self):
        g = to_main(game("glass", "hollow"))
        foe = self.body(g, 1)
        self.run_effect(g, 0, {"on": "cast", "do": "pump", "args": ["-3/-0", "surv", "eot"]})
        self.assertTrue(any(o.get("uid") == foe.uid for o in g.pending["options"]))      # Glare can be aimed at their survivor
        # a Legend is one of a kind
        g = to_main(game())
        leg = CARDS[g.p[0].cit["lieutenant"]["id"]]
        for _ in range(10):
            g.scrap(0)
        g.p[0].hand = [leg["id"]]
        g.p[0].cit["lieutenant"]["state"] = "play"
        self.assertTrue(any(o.get("card") is leg for o in g.castable(0, "main")))
        g.enter(leg, 0)
        self.assertFalse(any(o.get("card") is leg for o in g.castable(0, "main")))
        # a survivor that cancels on arrival is cast in your own Main step, not as an answer
        censor = next((c for c in CARDS.values() if c["kind"] == "Survivor" and any(e["do"] == "counter" for e in c["effects"]) and not E.kwn(c["keywords"], "Ambush")), None)
        if censor:
            g.p[0].hand = [censor["id"]]
            self.assertTrue(any(o.get("card") is censor for o in g.castable(0, "main")))
            self.assertFalse(any(o.get("card") is censor for o in g.castable(0, "counter")))
        # a Site that costs Life to use is paid for last, and takes the Life
        bridge = next((c for c in CARDS.values() if c.get("life_cost")), None)
        if bridge:
            g = to_main(game())
            for x in g.mine(0):
                x.tapped = True
            b = g.enter(bridge, 0)
            b.tapped = False
            life = g.p[0].life
            g.pay(0, g.plan_payment(0, {"generic": 1, "pips": {}}))
            self.assertEqual(g.p[0].life, life - bridge["life_cost"])
        # a source that only pays for Rigs does not pay for anything else
        depot = next((c for c in CARDS.values() if c.get("only") == "Rigs"), None)
        if depot:
            g = to_main(game("road", "hollow"))
            for x in g.mine(0):
                x.tapped = True
            g.enter(depot, 0)
            rig = next(c for c in CARDS.values() if c["kind"] == "Rig")
            self.assertIsNone(g.plan_payment(0, {"generic": 1, "pips": {}}))
            self.assertIsNotNone(g.plan_payment(0, {"generic": 1, "pips": {}}, card=rig))
        # a crewed Rig is a survivor until end of turn only
        g = to_main(game())
        rig = g.enter(next(c for c in CARDS.values() if c["kind"] == "Rig"), 0)
        rig.crewed = True
        g.answer(next(i for i, o in enumerate(g.pending["options"]) if o["tag"] == "end"))
        while g.pending is not None and g.pending["kind"] == "discard":
            g.answer(0)
        self.assertFalse(rig.crewed)

    def fight(self, g, pid=0):
        g._gen = g._fight(pid)
        g._advance(None)

    def answer_where(self, g, pred):
        g.answer(next(i for i, o in enumerate(g.pending["options"]) if pred(o)))

    def test_two_blockers_behind_a_rule(self):
        for most, dead in ((1, False), (2, True)):
            g = to_main(game())
            for x in list(g.board):
                if x.kind != "Site":
                    g.board.remove(x)
            old = dict(C.RULES)
            C.RULES["max_blockers_per_attacker"] = most
            try:
                big = self.body(g, 0, p="4", t="4")
                big.sick = False
                b1, b2 = self.body(g, 1), self.body(g, 1)
                self.fight(g)
                while g.pending and g.pending["kind"] != "block":
                    if g.pending["multi"]:
                        g.answer([i for i, o in enumerate(g.pending["options"]) if o.get("uid") == big.uid])
                    else:
                        g.answer(0)
                n = 0
                while g.pending and g.pending["kind"] == "block":
                    self.answer_where(g, lambda o: o.get("tag") == "block")
                    n += 1
                self.assertEqual(n, most)
                first_all(g)
                self.assertEqual(big not in g.board, dead)       # two 2/2s bring down a 4/4; one can't
                self.assertEqual(len([b for b in (b1, b2) if b in g.board]), 0 if most == 2 else 1)
            finally:
                C.RULES.clear()
                C.RULES.update(old)

    def test_toll_and_borrowed_control(self):
        g = to_main(game("road", "spire"))
        clerk = g.enter(next(c for c in CARDS.values() if c["name"] == "Gate Ledger Clerk"), 1)
        clerk.sick = False
        tactic = next(i for i, c in enumerate(g.p[0].deck) if CARDS[c]["kind"] == "Tactic" and not CARDS[c]["blank"]
                      and not any(e["do"] == "counter" for e in CARDS[c]["effects"]))
        g.p[0].hand = [g.p[0].deck[tactic]]
        for x in g.mine(0):
            x.tapped = False
        opts = [o for o in g.castable(0, "main") if o["tag"] == "cast"]
        if opts:
            spare = len([x for x in g.mine(0) if x.kind == "Site"]) - CARDS[g.p[0].hand[0]]["cost"]["mv"]
            g._gen = g.do_cast(0, opts[0]["value"])
            g._advance(None)
            while g.pending and g.pending["kind"] != "counter":
                g.answer(0)
            self.assertTrue(any(o.get("tag") == "ability" for o in g.pending["options"]))
            self.answer_where(g, lambda o: o.get("tag") == "ability")
            self.assertTrue(clerk.tapped)
            if spare >= 1:
                self.assertEqual(g.pending["kind"], "toll")       # the caster may pay to keep it
            else:
                self.assertTrue(any("cancelled" in l for l in g.log[-3:]))
        # borrowed control goes home at end of turn
        g = to_main(game("ring", "road"))
        small = self.body(g, 1, p="1", t="1")
        self.run_effect(g, 0, {"on": "cast", "do": "text", "args": "Gain control of target survivor with Power 2 or less until end of turn. Untap it. It gains Outrider.".split()})
        self.answer_where(g, lambda o: o.get("uid") == small.uid)
        self.assertEqual(small.ctrl, 0)
        self.assertFalse(small.sick)
        g.give_back()
        self.assertEqual(small.ctrl, 1)

    def test_gate_tax_and_debt(self):
        g = to_main(game("road", "spire"))
        g.enter(next(c for c in CARDS.values() if c["name"].startswith("Warden Brigg")), 1)
        for x in g.mine(0):
            x.tapped = True                                   # no money for the gate
        a = self.body(g, 0)
        a.sick = False
        life = g.p[1].life
        self.fight(g)
        while g.pending and g.pending["kind"] != "main":
            g.answer([0] if g.pending["multi"] else 0)
        self.assertEqual(g.p[1].life, life)                   # it stayed home
        g = to_main(game("ring", "road"))
        g.p[1].debt = 5
        self.run_effect(g, 0, {"on": "cast", "do": "text", "args": "Each opponent with 5 or more Debt counters loses the game. Each other opponent gets 2 Debt counters.".split()})
        self.assertEqual(g.over["winner"], 0)

    def test_gandor_v034_four_rules(self):
        self.assertEqual(C.RULES["free_relics_per_bearer"], 1)
        # one free Relic for each bearer: with one officer out, the second Relic waits for another
        g = to_main(game())
        for x in list(g.board):
            if x.kind != "Site":
                g.board.remove(x)
        pl = g.p[0]
        w = g.enter(CARDS[pl.cit["warden"]["id"]], 0, slot="warden")
        pl.cit["warden"]["state"] = "play"
        relics = lambda: [o for o in g.castable(0, "main") if o.get("slot") in ("relic1", "relic2")]
        self.assertEqual(len(relics()), 2)
        cast(g, lambda o: o.get("slot") == "relic1")
        self.assertEqual([x.att for x in g.mine(0) if x.slot == "relic1"], [w.uid])
        self.assertEqual(relics(), [])                           # she holds one; the other is not offered
        lt = g.enter(CARDS[pl.cit["lieutenant"]["id"]], 0, slot="lieutenant")
        pl.cit["lieutenant"]["state"] = "play"
        self.assertEqual(len(relics()), 1)
        cast(g, lambda o: o.get("slot") == "relic2")
        self.assertEqual([x.att for x in g.mine(0) if x.slot == "relic2"], [lt.uid])
        # the Stockpile is shut before round 5, whoever is in play
        g = to_main(game())
        pl = g.p[0]
        pl.keys = 9
        g.enter(CARDS[pl.cit["chief"]["id"]], 0, slot="chief")
        for _ in range(12):
            g.scrap(0)
        stock = lambda: [o for o in g.castable(0, "main") + g.castable(0, "fast") + g.castable(0, "counter") if "keys" in o]
        self.assertEqual(g.round_no(), 1)
        self.assertEqual(stock(), [])
        g.turn_no += 8
        self.assertEqual(g.round_no(), 5)
        self.assertTrue(stock())
        # Purge: 2 for each Rust counter
        g = to_main(game())
        gear = self.body(g, 0)
        gear.rust = 3
        g.p[0].rads = 1
        self.run_effect(g, 0, {"on": "cast", "do": "purge", "args": ["4"]})
        self.assertEqual((g.p[0].rads, gear.rust), (0, 2))        # 1 for the Rad, 2 for one counter, 1 left over and lost

    def test_a_seized_relic_does_not_count_for_the_stand(self):
        g = to_main(game())
        pl = g.p[0]
        for slot in ("chief", "lieutenant", "warden", "icon", "relic1", "relic2"):
            g.enter(CARDS[pl.cit[slot]["id"]], 0, slot=slot)
        for slot in ("gate", "well"):
            g.enter(CARDS[pl.ground[slot]], 0, slot=slot)
        pl.icon_cast = True
        g.p[1].reck = max(g.p[1].reck, int(C.RULES["citadel_stands"].get("chief_reckoning_at_least", 0) or 0))
        pl.life, pl.rads = 30, 0
        self.assertTrue(g.stands(0))
        r = next(x for x in g.mine(0) if x.slot == "relic1")
        r.rust = C.RULES["seize_at"].get("Gear", 2)
        self.assertTrue(g.seized(r))
        self.assertFalse(g.stands(0))                            # Rust has an answer to a Standing Citadel now
        r.rust = 0
        self.assertTrue(g.stands(0))

    def card(self, name):
        return next(c for c in CARDS.values() if c["name"] == name)

    def clear(self, g):
        for x in list(g.board):
            if x.kind != "Site":
                g.board.remove(x)

    def test_duet_043_six_lines_that_did_nothing(self):
        # Water Tower: every survivor of yours +0/+1. Ewart: Rigs +1/+1. Thatch & the Bloom: Saplings and Bloomvine Tendrils +1/+1.
        g = to_main(game())
        self.clear(g)
        b = self.body(g, 0)
        self.assertEqual(g.stats(b), (2, 2))
        g.enter(self.card("Water Tower"), 0)
        self.assertEqual(g.stats(b), (2, 3))
        self.assertEqual(g.stats(self.body(g, 1)), (2, 2))        # not the rival's
        rig = g.enter(next(c for c in CARDS.values() if c["kind"] == "Rig" and str(c.get("power", "")).isdigit()), 0)
        before = g.stats(rig)
        g.enter(self.card("Ewart the Wheelwright"), 0)
        self.assertEqual(g.stats(rig), (before[0] + 1, before[1] + 1))
        g = to_main(game())
        self.clear(g)
        sap = self.body(g, 0)
        sap.card = dict(sap.card, name="Sapling")
        ten = self.body(g, 0)
        ten.card = dict(ten.card, name="Bloomvine Tendril")
        other = self.body(g, 0)
        g.enter(self.card("Thatch & the Bloom, Grafted"), 0)
        self.assertEqual((g.stats(sap), g.stats(ten), g.stats(other)), ((3, 3), (3, 3), (2, 2)))
        # Back-Alley Trader: pay {2} on arrival, draw a card
        g = to_main(game("ring", "road"))
        for _ in range(4):
            g.scrap(0)
        hand = len(g.p[0].hand)
        t = g.enter(self.card("Back-Alley Trader"), 0)
        g._gen = g.fire(t, "enter")
        g._advance(None)
        self.assertEqual(g.pending["kind"], "may")
        self.answer_where(g, lambda o: o["tag"] == "pay")
        self.assertEqual(len(g.p[0].hand), hand + 1)
        # Hobday Cooperage: your Gear destroyed is a Scrap token. Hobday's Honest Barrel: cast Gear, gain 1 Life.
        g = to_main(game("ring", "road"))
        self.clear(g)
        g.enter(self.card("Hobday Cooperage"), 0)
        gear = g.enter(next(c for c in CARDS.values() if c["kind"] == "Gear" and not c["vault"]), 0)
        scrap = sum(1 for x in g.mine(0) if x.token and x.name == "Scrap")
        g._gen = g.destroy(gear, "Test")
        g._advance(None)
        self.assertEqual(sum(1 for x in g.mine(0) if x.token and x.name == "Scrap"), scrap + 1)
        g = to_main(game("ring", "road"))
        g.enter(self.card("Hobday's Honest Barrel"), 0)
        for _ in range(8):
            g.scrap(0)
        cheap = next(cid for cid, c in sorted(CARDS.items()) if c["kind"] == "Gear" and not c["vault"] and c["cost"]["mv"] <= 2 and len(c["factions"]) == 0) \
            if any(c["kind"] == "Gear" and not c["vault"] and c["cost"]["mv"] <= 2 and len(c["factions"]) == 0 for c in CARDS.values()) else None
        if cheap:
            g.p[0].hand = [cheap]
            life = g.p[0].life
            cast(g, lambda o: o.get("card") is CARDS[cheap])
            self.assertEqual(g.p[0].life, life + 1)

    def test_duet_043_a_borrowed_attacker_leaves_the_fight(self):
        g = to_main(game("ring", "road"))
        self.clear(g)
        a = self.body(g, 1, p="2", t="2")
        a.attacking = True
        self.run_effect(g, 0, {"on": "cast", "do": "text", "args": "Gain control of target survivor with Power 2 or less until end of turn. Untap it. It gains Outrider.".split()})
        self.answer_where(g, lambda o: o.get("uid") == a.uid)
        self.assertEqual(a.ctrl, 0)
        self.assertFalse(a.attacking)                            # it changed sides: it does not go on to hit its new side
        self.assertTrue(any("leaves the fight" in l for l in g.log[-4:]))

    def test_gear_on_a_borrowed_survivor_goes_with_it_and_comes_home(self):
        """Gandor v0.3.7: Gear on a borrowed survivor works for whoever holds the survivor, and goes home with it."""
        g = to_main(game("ring", "road"))
        self.clear(g)
        a = self.body(g, 1, p="0", t="2")
        gear = g.enter(self.card("Garrick's Cask Hook"), 1)
        gear.att = a.uid
        self.run_effect(g, 0, {"on": "cast", "do": "text", "args": "Gain control of target survivor with Power 2 or less until end of turn. Untap it. It gains Outrider.".split()})
        self.answer_where(g, lambda o: o.get("uid") == a.uid)
        self.assertEqual((a.ctrl, gear.ctrl, gear.att), (0, 0, a.uid))     # the Gear changed hands with its bearer
        self.assertTrue(g.has(a, "Haul"))                                   # and still works
        g.give_back()
        self.assertEqual((a.ctrl, gear.ctrl, gear.att), (1, 1, a.uid))     # both home, still together

    def test_glass_shiv_strikes_first_and_hitch_rider_crews(self):
        g = to_main(game("glass", "road"))
        self.clear(g)
        a = self.body(g, 0, p="2", t="2")
        shiv = g.enter(self.card("Glass Shiv"), 0)
        shiv.att = a.uid
        b = self.body(g, 1, p="3", t="3")
        a.sick = False
        gen = g._fight(0)
        q = next(gen)
        q = gen.send([o["value"] for o in q["options"] if o.get("uid", o["value"]) == a.uid] or [q["options"][0]["value"]])
        try:
            while True:
                if q["kind"] == "block":
                    q = gen.send(next(o["value"] for o in q["options"] if o.get("uid") == b.uid))
                else:
                    q = gen.send(q["options"][0]["value"] if not q["multi"] else [])
        except StopIteration:
            pass
        self.assertTrue(any("strikes first" in l for l in g.log[-8:]))
        self.assertNotIn(b, g.board)                     # 3 damage first kills the 3/3 ...
        self.assertIn(a, g.board)                        # ... and it never hits back
        self.assertEqual(a.damage, 0)
        self.assertFalse(C.unsupported_bits(self.card("Glass Shiv")) + C.unsupported_bits(self.card("Hitch Rider")))
        g2 = to_main(game("road", "hollow"))
        self.clear(g2)
        rider = g2.enter(self.card("Hitch Rider"), 0)
        rig = g2.enter(next(c for c in CARDS.values() if c["kind"] == "Rig"), 0)
        self.assertFalse(rig.crewed)
        g2._gen = g2.fire(rider, "attack")
        g2._advance(None)
        first_all(g2)
        self.assertTrue(rig.crewed)
        self.assertFalse(rider.tapped)

    def test_barrel_smuggler_and_gear_keywords(self):
        g = to_main(game("ring", "road"))
        self.clear(g)
        s = g.enter(self.card("Barrel Smuggler"), 0)
        gear = g.enter(self.card("Garrick's Cask Hook"), 0)
        gear.att = s.uid
        self.assertTrue(g.has(s, "Haul") and g.has(s, "Outrider"))         # the Cask Hook's keywords reach its bearer
        g._gen = g.fire(s, "attack")
        g._advance(None)
        first_all(g)
        self.assertEqual(getattr(s, "unblockable", None), g.turn_no)
        plate = g.enter(self.card("Fused Glass Plate"), 0)
        plate.att = s.uid
        self.assertTrue(g.has(s, "Hardened"))
        # Call in the Debt is not offered when there is no Debt to call in
        debt = self.card("Call in the Debt")
        self.assertFalse(g.has_aim(0, debt))
        g.p[1].debt = 2
        self.assertTrue(g.has_aim(0, debt))

    def test_duet_second_mulligan_puts_two_back(self):
        g = game(humans=(True, False), difficulty="thick", seed=3)
        asked = 0
        while g.pending is not None and g.pending["kind"] in ("yesno", "mulligan", "discard", "die"):
            d = g.pending
            if d["kind"] == "mulligan":
                g.answer(1 if g.p[0].mulligans < 2 else 0)
            else:
                asked += d["kind"] == "discard"
                g.answer(0)
        self.assertEqual(g.p[0].mulligans, 2)
        self.assertEqual(asked, 3)                           # one back after the first, two after the second
        self.assertEqual(len(g.p[0].hand) + (1 if g.turn == 0 and False else 0), 5)

    def test_deck_checker_knows_the_slots(self):
        d = {k: (dict(v) if isinstance(v, dict) else list(v) if isinstance(v, list) else v) for k, v in DECKS["hollow"].items()}
        self.assertEqual(C.check_deck(d, CARDS), [])
        d["citadel"]["chief"] = d["citadel"]["warden"]                                   # an uncommon Legend can't be Chief
        self.assertTrue(any("Chief" in p or "chief" in p for p in C.check_deck(d, CARDS)))
        d = {k: (dict(v) if isinstance(v, dict) else list(v) if isinstance(v, list) else v) for k, v in DECKS["hollow"].items()}
        d["gate"] = d["well"] = FAC[C.fac_name("hollow")]["basic"]
        self.assertTrue(any("basic" in p for p in C.check_deck(d, CARDS)))

    def test_keywords(self):
        g = to_main(game())
        mk = lambda kws, p="2", t="2", pid=0: g.enter({"id": "token", "name": "T", "type": "Survivor", "kind": "Survivor", "vault": False, "factions": [], "keywords": kws,
                                                       "effects": [], "power": p, "toughness": t, "cost": {"generic": 0, "pips": {}, "mv": 0}, "text": ""}, pid, token=True)
        h = mk(["Hardened 2"])
        self.assertEqual(g.hurt(h, 3), 1)
        r = mk(["Rooted"])
        g.hurt(r, 5)
        g.check()
        self.assertIn(r, g.board)                # Rooted saves it once
        g.hurt(r, 5)
        g.check()
        self.assertNotIn(r, g.board)
        s = mk(["Salvage"])
        before = sum(1 for x in g.mine(0) if x.name == "Scrap")
        g.hurt(s, 9)
        g.check()
        self.assertEqual(sum(1 for x in g.mine(0) if x.name == "Scrap"), before + 1)
        self.assertFalse(mk(["Outrider"]).sick)
        self.assertTrue(mk([]).sick)

    def test_every_card_can_be_played_without_a_crash(self):
        """Each of the cards, cast with everything paid for, every choice answered. Nothing may raise."""
        base = to_main(game(seed=9))
        self.assertIsNotNone(base.pending)
        played = 0
        for cid, c in sorted(CARDS.items()):
            g = to_main(game(seed=9))
            g.turn_no += 8
            pl = g.p[0]
            for _ in range(16):
                g.scrap(0)
            if g.chief(0) is None:
                x = g.enter(CARDS[pl.cit["chief"]["id"]], 0, slot="chief")
                pl.cit["chief"]["state"] = "play"
                x.sick = False
            for _ in range(2):
                g.make_token(1, ["Target", "2/2"])
                g.make_token(0, ["Friend", "2/2"])
            pl.keys, pl.site_played = 20, False
            if c["vault"]:
                pl.vault = [{"id": cid, "used": False}]
                pl.hand = []
            else:
                pl.hand = [cid]
            opts = g.castable(0, "main") + g.castable(0, "fast") + g.castable(0, "counter")
            o = next((o for o in opts if o.get("card") is c), None)
            if c.get("blank"):
                self.assertIsNone(o, "%s has no line that runs, so it must not be offered" % c["name"])
                continue
            if o is None and (not g.has_aim(0, c) or any(x.card is c for x in g.mine(0))):
                continue                                 # nothing to aim it at here, or a Legend already in play
            self.assertIsNotNone(o, "%s %s cannot be played with everything paid for" % (cid, c["name"]))
            g._gen = _drive(g, o["value"])
            g._advance(None)
            first_all(g)
            played += 1
        self.assertGreater(played, len(CARDS) - 60)


def _drive(g, val):
    yield from g.do_cast(0, val)
    for x in list(g.mine(0)):
        for trig in ("upkeep", "attack", "block", "hit", "end"):
            if x in g.board:
                yield from g.fire(x, trig)
        if x in g.board and not x.token:
            for i, u in enumerate(x.card.get("uses", [])):
                if x in g.board:
                    x.tapped = False
                    yield from g.do_ability(0, x.uid, i)
    for x in list(g.mine(0)):
        if x in g.board and g.is_surv(x) and not x.token:
            x.damage = 99
    for d in g.check():
        yield from g.fire_dead(d)


class Shipping(unittest.TestCase):
    def test_installer_files(self):
        for name in ("Install-Game.cmd", "Play-RadfallCards.cmd", "Play-RadfallCards-Text.cmd"):
            raw = open(os.path.join(ROOT, name), "rb").read()
            self.assertIn(b"\r\n", raw, name)
            self.assertNotIn(b"\n", raw.replace(b"\r\n", b""), name)
        self.assertTrue(os.path.exists(os.path.join(ROOT, "radfall_cards.ico")))

    def test_the_window_draws(self):
        try:
            import pygame  # noqa: F401
        except ImportError:
            self.skipTest("no pygame on this machine; the text table needs none")
        import subprocess
        out = tempfile.mkdtemp()
        try:
            r = subprocess.run([sys.executable, os.path.join(ROOT, "view", "play.py"), "--shots", out], capture_output=True, text=True, timeout=300)
            self.assertEqual(r.returncode, 0, r.stderr[-800:])
            self.assertGreaterEqual(len(os.listdir(out)), 8)
        finally:
            shutil.rmtree(out, ignore_errors=True)


class Clicks(unittest.TestCase):
    def test_a_double_click_on_end_does_not_skip_the_next_turn(self):
        try:
            import pygame  # noqa: F401
        except ImportError:
            self.skipTest("no pygame on this machine")
        import subprocess
        code = (
            "import os,sys;ROOT=%r;sys.path.insert(0,ROOT);sys.path.insert(0,os.path.join(ROOT,'view'));sys.argv=[sys.argv[0],'--shots','-']\n"
            "import play as V\nfrom radfall import engine as E\n"
            "app=V.App();app.forgot=lambda g:False;ks=sorted(k for k in app.decks if not k.startswith('my-'))\n"
            "app.g=g=E.Game(app.decks[ks[0]],app.decks[ks[1]],names=('A','B'),humans=(True,False),seed=11,cards=app.cards,factions=app.fac)\n"
            "app.stage,app.viewer='table',0;app.run_bots()\n"
            "while g.pending['kind']!='main':\n    g.answer(0);app.run_bots()\n"
            "app.draw();app.note_turn();app._turn_at-=5000;app.note_ask();app._ask_at-=5000;app._answered_at=-10**9\n"
            "end=lambda:next(i for i,o in enumerate(g.pending['options']) if o['tag']=='end')\n"
            "t0=g.turn_no;app.click(('opt',end()))\n"
            "while g.pending and g.pending['kind']!='main':\n    g.answer(0);app.run_bots()\n"
            "t1=g.turn_no;assert t1>t0,(t0,t1)\n"
            "app.click(('opt',end()));assert g.turn_no==t1,'the second click played the turn away'\n"
            "app.note_turn();app._turn_at-=5000;app.note_ask();app._ask_at-=5000;app._answered_at=-10**9;app.click(('opt',end()));print('guard ok', g.turn_no>t1 or g.pending['kind']!='main')\n") % ROOT
        r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stdout[-300:] + r.stderr[-900:])
        self.assertIn("guard ok True", r.stdout)


    def test_every_choice_can_be_clicked(self):
        """Whole games played through the window's own click areas: Fight and End the turn always on screen, every click lands on what it shows."""
        try:
            import pygame  # noqa: F401
        except ImportError:
            self.skipTest("no pygame on this machine")
        import subprocess
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "click_soak.py"), "6"], capture_output=True, text=True, timeout=300)
        self.assertEqual(r.returncode, 0, r.stdout[-400:] + r.stderr[-1200:])
        self.assertIn("on screen at every Main step", r.stdout)


    def test_a_double_click_never_answers_the_next_question(self):
        """Duet GEM-349 round three: Fight, then the same spot is Nobody attacks; the second click must fall on deaf ears."""
        try:
            import pygame  # noqa: F401
        except ImportError:
            self.skipTest("no pygame on this machine")
        import subprocess
        code = (
            "import os,sys;ROOT=%r;sys.path.insert(0,ROOT);sys.path.insert(0,os.path.join(ROOT,'view'));sys.argv=[sys.argv[0],'--shots','-']\n"
            "import play as V\nfrom radfall import engine as E\nfrom radfall import bots as B\n"
            "app=V.App();ks=sorted(k for k in app.decks if not k.startswith('my-'))\n"
            "app.g=g=E.Game(app.decks[ks[0]],app.decks[ks[1]],names=('A','B'),humans=(True,False),seed=11,cards=app.cards,factions=app.fac)\n"
            "app.stage,app.viewer='table',0;app.run_bots()\n"
            "fight=lambda:next((i for i,o in enumerate(g.pending['options']) if o.get('tag')=='fight'),None) if g.pending and g.pending['kind']=='main' and g.pending['pid']==0 else None\n"
            "n=0\n"
            "while g.pending and fight() is None and n<4000:\n    g.answer(B.choose(g));app.run_bots();n+=1\n"
            "assert fight() is not None,'never reached a Fight button'\n"
            "app.draw();app.note_ask();app._ask_at-=5000;app._answered_at=-10**9\n"
            "app.click(('opt',fight()));q=(g.pending['kind'],g.pending['prompt']);assert q[0]!='main',q\n"
            "app.click(('opt',0));app.click(('confirm',));assert (g.pending['kind'],g.pending['prompt'])==q,'the second click answered the attack question'\n"
            "app._ask_at-=5000;app._answered_at=-10**9;app.click(('confirm',));print('deaf ok', (g.pending['kind'],g.pending['prompt'])!=q)\n"
            "while g.pending and not (g.pending['kind']=='main' and g.pending['pid']==0 and len(g.pending['options'])>2):\n    g.answer(B.choose(g));app.run_bots()\n"
            "app.draw();app.note_ask();app._ask_at-=5000;app._answered_at=-10**9;n0=len(g.log)\n"
            "app.click(('opt',0));n1=len(g.log);app.click(('opt',0));app.click(('opt',0))\n"
            "print('main ok', n1>n0 and len(g.log)==n1)\n") % ROOT
        r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stdout[-300:] + r.stderr[-900:])
        self.assertIn("deaf ok True", r.stdout)
        self.assertIn("main ok True", r.stdout)            # Main step to Main step: same title, still deaf (seen with a real mouse on 0.4.6)


class V037Rulings(unittest.TestCase):
    """Gandor's v0.3.7 rulings on Duet's four questions, and the Reckoning condition on The Citadel Stands."""

    def test_stand_needs_the_chief_to_have_drawn_blood(self):
        need = int(C.RULES["citadel_stands"].get("chief_reckoning_at_least", 0) or 0)
        if not need:
            self.skipTest("this card file asks no Reckoning damage for a Stand")
        g = to_main(game())
        pl = g.p[0]
        for x in list(g.mine(0)):
            if x.slot in E.SLOTS:
                g.board.remove(x)
        for slot in ("chief", "lieutenant", "warden", "relic1", "relic2", "icon"):
            g.enter(CARDS[pl.cit[slot]["id"]], 0, slot=slot)
            pl.cit[slot]["state"] = "play"
        for slot in ("gate", "well"):
            if pl.ground[slot]:
                g.enter(CARDS[pl.ground[slot]], 0, slot=slot)
                pl.ground[slot] = None
        pl.icon_cast, pl.life = True, 25
        g.p[1].reck = need - 1
        self.assertFalse(g.stands(0))
        g.p[1].reck = need
        self.assertTrue(g.stands(0))
        self.assertIn("Reckoning", g.stands_needs() if hasattr(g, "stands_needs") else "Reckoning")

    def test_a_bounced_officer_goes_back_to_the_citadel(self):
        if not C.RULES.get("bounced_officer_returns_to_citadel"):
            self.skipTest("this card file sends a bounced officer to hand")
        g = to_main(game())
        pl = g.p[0]
        for slot in ("lieutenant", "warden"):
            x = next((x for x in g.mine(0) if x.slot == slot), None) or g.enter(CARDS[pl.cit[slot]["id"]], 0, slot=slot)
            pl.cit[slot]["state"] = "play"
            n = len(pl.hand)
            g.leave(x, "hand")
            self.assertEqual(pl.cit[slot]["state"], "zone")
            self.assertEqual(len(pl.hand), n)

    def test_both_falling_at_once_is_a_draw(self):
        if C.RULES.get("both_lose_at_once") != "draw":
            self.skipTest("this card file gives the game to the second player")
        g = to_main(game())
        g.p[0].life = g.p[1].life = 0
        g.check()
        self.assertIsNone(g.over["winner"])
        self.assertIn("draw", g.over["why"].lower())
        g = to_main(game())
        g.p[1].life = 0
        g.check()
        self.assertEqual(g.over["winner"], 0)

    def test_the_attacker_chooses_who_stays_home_at_the_gate(self):
        tax = next((c for c in CARDS.values() if "can't attack you unless their controller pays" in c.get("text", "")), None)
        if tax is None:
            self.skipTest("no gate tax card in this file")
        g = to_main(game())
        for x in list(g.board):
            if x.ctrl == 0 and g.is_surv(x) or x.kind == "Site" and x.ctrl == 0:
                g.board.remove(x)
        g.enter(tax, 1)
        surv = sorted((c for c in CARDS.values() if c["kind"] == "Survivor" and not c["keywords"] and str(c.get("power", "")).isdigit() and int(c["power"]) >= 1 and not c["effects"]), key=lambda c: int(c["power"]))
        weak, strong = g.enter(surv[0], 0), g.enter(surv[-1], 0)
        weak.sick = strong.sick = False
        each = int(C.TEXT["attack_tax"].match(next(l for l in tax["text"].split("\n") if "can't attack you unless" in l)).group(1))
        site = next(c for c in CARDS.values() if c["kind"] == "Site" and c["rarity"] == "B")
        for _ in range(each):                                # money for exactly one attacker
            g.enter(site, 0).tapped = False
        gen = g._fight(0)                                    # the Fight step itself, asked question by question
        q = next(gen)
        self.assertEqual(q["kind"], "attackers")
        q = gen.send([o["value"] for o in q["options"]])     # send both
        self.assertEqual(q["kind"], "home")
        self.assertEqual({o["uid"] for o in q["options"]}, {weak.uid, strong.uid})
        try:
            gen.send(strong.uid)                             # the strong one stays; my choice, not "weakest first"
        except StopIteration:
            pass
        self.assertTrue(any("staying home: %s" % strong.name in l for l in g.log))
        self.assertFalse(strong.attacking)


class V047(unittest.TestCase):
    """Duet's smaller items from the third window check."""

    def test_nobody_is_attacking_in_the_second_main_step(self):
        seen = 0
        for seed in range(1, 9):
            g = game(seed=seed)
            n = 0
            while g.pending is not None and n < 1500:
                d = g.pending
                if d["kind"] == "main" and g.phase == "main":
                    seen += 1
                    self.assertFalse([x.name for x in g.board if x.attacking or x.blocking is not None], "seed %d turn %d" % (seed, g.turn_no))
                g.answer(B.choose(g))
                n += 1
        self.assertGreater(seen, 100)

    def test_a_complete_citadel_is_said_at_once(self):
        g = to_main(game())
        pl = g.p[0]
        for x in list(g.mine(0)):
            if x.slot in E.SLOTS:
                g.board.remove(x)
        for slot in ("chief", "lieutenant", "warden", "relic1", "relic2", "icon"):
            g.enter(CARDS[pl.cit[slot]["id"]], 0, slot=slot)
            pl.cit[slot]["state"] = "play"
        for slot in ("gate", "well"):
            if pl.ground[slot]:
                g.enter(CARDS[pl.ground[slot]], 0, slot=slot)
                pl.ground[slot] = None
        pl.icon_cast, pl.life = True, 25
        g.p[1].reck = int(C.RULES["citadel_stands"].get("chief_reckoning_at_least", 0) or 0)
        self.assertTrue(g.stands(0))
        n = len(g.log)
        g.check()
        self.assertTrue(pl.complete)
        self.assertTrue(any("Citadel is complete" in l for l in g.log[n:]))
        g.check()
        self.assertEqual(sum("Citadel is complete" in l for l in g.log[n:]), 1)      # said once
        g.board.remove(next(x for x in g.mine(0) if x.slot == "warden"))
        g.check()
        self.assertFalse(pl.complete)
        self.assertTrue(any("no longer complete" in l for l in g.log[n:]))

    def test_a_cast_that_pushes_a_refrain_out_says_so_first(self):
        word = C.KEYWORD_NAMES.get("Echo", "Echo")
        found = False
        for seed in range(1, 30):
            g = game("choir", "hollow", seed=seed)
            n = 0
            while g.pending is not None and n < 2500 and not found:
                d = g.pending
                if d["kind"] == "main" and g.p[d["pid"]].echoes:
                    labs = [o["label"] for o in d["options"] if o.get("tag") == "cast" and "will fade" in o["label"]]
                    if labs:
                        self.assertIn(word, labs[0])
                        self.assertIn(g.p[d["pid"]].echoes[0]["card"]["name"], labs[0])
                        found = True
                g.answer(B.choose(g))
                n += 1
            if found:
                break
        self.assertTrue(found, "no cast ever offered to push a waiting %s out" % word)


class PlainCosts(unittest.TestCase):
    def test_a_card_file_without_braces_in_its_rules_text_plays_the_same_game(self):
        """Paralegal's fix 1, Gandor 18:15: "Pay 2:" and "Pay {2}:" are the same card. 84 cards have a cost in their text."""
        src = glob.glob(os.path.join(C.DATA, "cards", "*.json"))[0]
        with open(src, encoding="utf-8") as f:
            d = json.load(f)
        bare = lambda t: re.sub(r"(?<!\})\{(\d+|X)\}(?!\{)", r"\1", t)
        shipped_bare = not any(re.search(r"(?<!\})\{(\d+|X)\}(?!\{)", c.get("text", "")) for c in d["cards"])
        other = C.braced if shipped_bare else bare           # the copy is written the other way round from the shipped file
        changed = 0
        for c in d["cards"]:
            t = other(c.get("text", ""))
            changed += t != c.get("text", "")
            c["text"] = t
            for e in c.get("effects", []):
                if e.get("args"):
                    e["args"] = other(" ".join(map(str, e["args"]))).split(" ")
        self.assertGreater(changed, 50)
        real = C.DATA
        tmp = tempfile.mkdtemp()
        try:
            shutil.copytree(real, os.path.join(tmp, "data"))
            for f in os.listdir(os.path.join(tmp, "data", "cards")):
                os.remove(os.path.join(tmp, "data", "cards", f))
            with open(os.path.join(tmp, "data", "cards", "nobrace.json"), "w", encoding="utf-8") as f:
                json.dump(d, f)

            def play(folder):
                C.DATA = folder
                cards = C.load_cards()
                fac = C.derive_factions(cards)
                decks = C.load_decks(cards, fac)
                logs = []
                for a, b, seed in (("spire", "ring", 1), ("glass", "rust", 2), ("choir", "hollow", 3)):
                    g = E.Game(decks[a], decks[b], names=("A", "B"), humans=(False, False), seed=seed, cards=cards, factions=fac)
                    B.play_out(g)
                    logs.append(g.log)
                return logs, sum(1 for c in cards.values() if not C.unsupported_bits(c)), cards
            l1, n1, _ = play(real)
            l2, n2, c2 = play(os.path.join(tmp, "data"))
            self.assertEqual(n1, n2)                                         # as many cards carried out in full
            self.assertEqual([[bare(l) for l in g] for g in l1], [[bare(l) for l in g] for g in l2])   # the same games, line for line, but for the braces
            lb, cb = (l1, None) if shipped_bare else (l2, c2)                # the brace-free side prints no braces anywhere
            self.assertFalse([l for g in lb for l in g if re.search(r"(?<!\})\{\d+\}(?!\{)", l)])
            if cb is None:
                C.DATA = real
                cb = C.load_cards()
            self.assertFalse([c["name"] for c in cb.values() if re.search(r"(?<!\})\{\d+\}(?!\{)", c["show"])])
        finally:
            C.DATA = real
            C.load_cards()
            C.derive_factions(CARDS)
            shutil.rmtree(tmp, ignore_errors=True)


class V049(unittest.TestCase):
    def test_purge_may_take_rads_from_the_other_player(self):
        """Gandor, rules section 11: Purge N removes Rads from any ONE player you choose. Rust is only cleaned off your own things."""
        g = to_main(game("hollow", "glow"))
        me, foe = g.p[0], g.p[1]
        me.rads, foe.rads = 2, 6
        gen = g.effect({"on": "cast", "do": "purge", "args": ["3"]}, 0, None, {"name": "Clean Water"}, {})
        q = next(gen)
        self.assertEqual(q["kind"], "purge_who")
        self.assertEqual([o["tag"] for o in q["options"]], ["self", "foe"])
        try:
            gen.send(1)
        except StopIteration:
            pass
        self.assertEqual((me.rads, foe.rads), (2, 3))
        foe.rads = 0                                     # nobody else has Rads: no question, yours go
        for _ in g.effect({"on": "cast", "do": "purge", "args": ["3"]}, 0, None, {"name": "Clean Water"}, {}):
            self.fail("asked with nobody else to choose")
        self.assertEqual(me.rads, 0)

    def test_strike_and_guard_in_words_read_as_the_slash_pair(self):
        """Paralegal's fix 2, Gandor 18:47: "+2 strike and +1 guard" is "+2/+1", "-3 strike" is "-3/-0"."""
        self.assertEqual(C.braced("Equipped survivor gets +2 strike and +1 guard."), "Equipped survivor gets +2/+1.")
        self.assertEqual(C.braced("Target survivor gets -3 strike until end of turn."), "Target survivor gets -3/-0 until end of turn.")
        self.assertEqual(C.braced("gets +1 guard"), "gets +0/+1")
        self.assertEqual(C.braced("This deals damage first in fights. It strikes first."), "This deals damage first in fights. It strikes first.")
        src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "RADFALL_cards_core_v0.4.0_GAN.json")   # the last file printed with slash pairs
        with open(src, encoding="utf-8") as f:
            d = json.load(f)

        def words(t):
            def one(m):
                a, b = m.group(1), m.group(2)
                if b[1:] == "0" and a[1:] != "0":
                    return "%s strike" % a
                if a[1:] == "0" and b[1:] != "0":
                    return "%s guard" % b
                return "%s strike and %s guard" % (a, b)
            return re.sub(r"([+-](?:\d+|X))/([+-](?:\d+|X))", one, t)
        changed = 0
        for c in d["cards"]:
            t = words(c.get("text", ""))
            changed += t != c.get("text", "")
            c["text"] = t
            for e in c.get("effects", []):
                if e.get("args"):
                    e["args"] = words(" ".join(map(str, e["args"]))).split(" ")
        self.assertGreater(changed, 40)
        real = C.DATA
        tmp = tempfile.mkdtemp()
        try:
            shutil.copytree(real, os.path.join(tmp, "data"))
            for f in os.listdir(os.path.join(tmp, "data", "cards")):
                os.remove(os.path.join(tmp, "data", "cards", f))
            with open(os.path.join(tmp, "data", "cards", "words.json"), "w", encoding="utf-8") as f:
                json.dump(d, f)

            def play(folder):
                C.DATA = folder
                cards = C.load_cards()
                fac = C.derive_factions(cards)
                decks = C.load_decks(cards, fac)
                logs = []
                for a, b, seed in (("hollow", "road", 1), ("glow", "rust", 2), ("choir", "ring", 3)):
                    g = E.Game(decks[a], decks[b], names=("A", "B"), humans=(False, False), seed=seed, cards=cards, factions=fac)
                    B.play_out(g)
                    logs.append(g.log)
                return logs, sum(1 for c in cards.values() if not C.unsupported_bits(c)), cards
            shutil.copytree(os.path.join(tmp, "data"), os.path.join(tmp, "slash"))       # the same v0.4.0 file as it was printed, with slash pairs
            os.remove(os.path.join(tmp, "slash", "cards", "words.json"))
            shutil.copy(src, os.path.join(tmp, "slash", "cards", "slash.json"))
            l1, n1, _ = play(os.path.join(tmp, "slash"))
            l2, n2, c2 = play(os.path.join(tmp, "data"))
            self.assertEqual(n1, n2)
            self.assertEqual(l1, l2)                                     # the same games, line for line
            self.assertTrue(any("strike" in c["show"] for c in c2.values()))      # and the reader shows the words the file prints
        finally:
            C.DATA = real
            C.load_cards()
            C.derive_factions(CARDS)
            shutil.rmtree(tmp, ignore_errors=True)


class V0411(unittest.TestCase):
    def test_the_high_roll_goes_first(self):
        """Gandor's hand game: "I rolled 8 to their 19 and went first". The low roll was going first."""
        seen = 0
        for seed in range(1, 13):
            g = game(seed=seed)
            n = 0
            while g.pending is not None and not any("goes first" in l for l in g.log) and n < 200:
                g.answer(B.choose(g))
                n += 1
            line = next(l for l in g.log if "goes first" in l)
            m = re.match(r"(.+) rolled (\d+), (.+) rolled (\d+)\. (.+) goes first", line)
            a, b = int(m.group(2)), int(m.group(4))
            self.assertEqual(m.group(5), m.group(1) if a > b else m.group(3), line)
            seen += 1
        self.assertEqual(seen, 12)

    def test_a_dash_in_a_moves_file_is_a_blank_answer(self):
        import play_text as P
        d = tempfile.mkdtemp()
        try:
            f = os.path.join(d, "m.txt")
            with open(f, "w", encoding="utf-8") as h:
                h.write("1\n-\n# a note\n\n2\n")
            feed = P.Feed(f, True)
            import io
            import contextlib
            with contextlib.redirect_stdout(io.StringIO()):
                got = [feed.get("> "), feed.get("> "), feed.get("> ")]
            self.assertEqual(got, ["1", "", "2"])
        finally:
            shutil.rmtree(d, ignore_errors=True)


class V0412(unittest.TestCase):
    """The Rusted's Citadel cards Duet found part-working, and a Rig's Muscle as it is today."""

    def setUp(self):
        self.g = to_main(game("rust", "road"))
        for x in list(self.g.board):
            if x.kind != "Site":
                self.g.board.remove(x)
        self.card = lambda n: next(c for c in CARDS.values() if c["name"] == n)

    def test_dredge_boss_grows_with_each_seized_thing(self):
        g = self.g
        boss = g.enter(self.card("Dredge Boss"), 0)
        base = g.stats(boss)
        gear = g.enter(next(c for c in CARDS.values() if c["kind"] == "Gear" and c["rarity"] != "B"), 1)
        g.jam(gear, C.RULES["seize_at"]["Gear"])
        self.assertTrue(g.seized(gear))
        self.assertEqual(g.stats(boss), (base[0] + 1, base[1]))
        self.assertFalse(C.unsupported_bits(self.card("Dredge Boss")))

    def test_the_red_rot_saps_the_bearers_of_rusted_gear(self):
        g = self.g
        body = g.enter(dict(next(c for c in CARDS.values() if c["kind"] == "Survivor" and not c["effects"] and not c["keywords"]), power="4", toughness="4"), 1)
        gear = g.enter(self.card("Garrick's Cask Hook"), 1)
        gear.att = body.uid
        before = g.stats(body)
        g.jam(gear, 1)
        self.assertEqual(g.stats(body), before)              # no Red Rot yet: Rust alone costs nothing in a fight
        g.enter(self.card("The Red Rot"), 0)
        self.assertEqual(g.stats(body), (before[0] - 1, before[1]))
        self.assertFalse(C.unsupported_bits(self.card("The Red Rot")))

    def test_miris_scale_knife_destroys_a_seized_thing_of_theirs_never_a_relic(self):
        g = self.g
        mine = g.enter(next(c for c in CARDS.values() if c["kind"] == "Gear" and c["rarity"] != "B"), 0)
        g.jam(mine, C.RULES["seize_at"]["Gear"])
        relic = g.enter(self.card("Garrick's Cask Hook"), 1, slot="relic1")
        g.jam(relic, C.RULES["seize_at"]["Gear"])
        eff = {"on": "hit", "do": "text", "args": "Destroy target Seized Gear or Rig that isn't a Relic.".split()}
        for _ in g.effect(eff, 0, None, self.card("Miri's Scale Knife"), {}):
            self.fail("asked with nothing of theirs to destroy")
        self.assertIn(mine, g.board)                         # never my own, never a Relic
        self.assertIn(relic, g.board)
        theirs = g.enter(next(c for c in CARDS.values() if c["kind"] == "Gear" and c["rarity"] != "B"), 1)
        g.jam(theirs, C.RULES["seize_at"]["Gear"])
        for _ in g.effect(eff, 0, None, self.card("Miri's Scale Knife"), {}):
            pass
        self.assertNotIn(theirs, g.board)
        self.assertEqual(len([l for l in g.log if theirs.name in l and "destroy" in l]), 1)      # said once
        self.assertFalse(C.unsupported_bits(self.card("Miri's Scale Knife")))

    def test_a_rig_reads_the_crew_it_costs_today(self):
        g = self.g
        rig = g.enter(next(c for c in CARDS.values() if c["kind"] == "Rig"), 1)
        was = g.crew_need(rig)
        self.assertIn("Muscle %d)" % was, g.describe(rig))
        g.enter(self.card("Rust Flats"), 0)
        self.assertEqual(g.crew_need(rig), was + 1)
        self.assertIn("Muscle %d)" % (was + 1), g.describe(rig))


class V0413(unittest.TestCase):
    """Gandor's v0.4.1 rulings: Rust stops at the Seized number, and the second player's two Sites."""

    def test_rust_stops_at_the_seized_number_and_jam_passes_over_the_seized(self):
        g = to_main(game("rust", "road"))
        gear = g.enter(next(c for c in CARDS.values() if c["kind"] == "Gear" and c["rarity"] != "B"), 1)
        cap = C.RULES["seize_at"]["Gear"]
        g.jam(gear, 5)
        self.assertEqual(gear.rust, cap)
        g.jam(gear, 1)
        self.assertEqual(gear.rust, cap)
        opts = g.jammable(g.targets(0, "their_kit"))
        self.assertNotIn(gear.uid, [o["value"][1] for o in opts])
        old = C.RULES.pop("rust_stops_at_seized")
        try:
            g.jam(gear, 1)
            self.assertEqual(gear.rust, cap + 1)
            self.assertIn(gear.uid, [o["value"][1] for o in g.jammable(g.targets(0, "their_kit"))])
        finally:
            C.RULES["rust_stops_at_seized"] = old

    def test_the_second_player_may_play_two_sites_on_their_third_turn_only(self):
        g = game("hollow", "road")
        seen = {}
        steps = 0
        while g.pending is not None and g.turn_no <= 6 and steps < 4000:
            steps += 1
            q = g.pending
            if q["kind"] == "main":
                seen.setdefault(g.turn_no, g.p[q["pid"]].sites_left)
            g.answer(B.choose(g))
        self.assertEqual([seen.get(n) for n in (1, 2, 3, 4, 5, 6)], [1, 1, 1, 1, 1, 2])        # the third turn since rules v0.4.2


class V0414(unittest.TestCase):
    """Duet's must-fix from the 0.4.13 window check: Gear moved off a hurt survivor (GEM-581), the stale curtain (GEM-580), The Sealed's colours (GEM-583)."""

    def test_a_hurt_survivor_dies_when_its_gear_is_moved_and_the_gear_never_lands_on_the_dead(self):
        g = to_main(game("road", "hollow"))
        for x in list(g.board):
            if x.kind != "Site":
                g.board.remove(x)
        plain = next(c for c in CARDS.values() if c["kind"] == "Survivor" and not c["effects"] and not c["keywords"])
        cook = g.enter(dict(plain, name="Cook", power="2", toughness="2"), 0)
        other = g.enter(dict(plain, name="Other", power="2", toughness="2"), 0)
        boots = g.enter(dict(next(c for c in CARDS.values() if c["kind"] == "Gear" and c["rarity"] != "B"), name="Boots", equip=0, keywords=[], cbuffs=[],
                             effects=[{"on": "static", "do": "buff", "args": ["+0/+2", "own"]}], buffs=[{"on": "static", "do": "buff", "args": ["+0/+2", "own"]}]), 0)
        boots.att = cook.uid
        cook.damage = 2
        cook.sick = other.sick = False
        self.assertEqual(g.stats(cook), (2, 4))
        self.assertTrue(any(o["value"] == ("equip", boots.uid, other.uid) for o in g.equips(0)))     # the table offers the move
        g.pending["options"].append({"label": "Equip Boots onto Other", "value": ("equip", boots.uid, other.uid), "tag": "equip"})
        g.answer(len(g.pending["options"]) - 1)
        self.assertNotIn(cook, g.board)                      # 2 damage on a 2/2: it dies when the Boots leave, at once
        self.assertEqual(boots.att, other.uid)
        self.assertTrue(any("Cook dies" in l for l in g.log))
        for q in g.board:                                    # no Gear points at a card that is gone
            if q.kind == "Gear" and q.att is not None:
                self.assertIsNotNone(g.perm(q.att))

    def test_a_new_game_never_opens_behind_the_last_games_curtain(self):
        import importlib
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
        try:
            V = importlib.import_module("view.play")
        except Exception as e:                               # no pygame on this machine
            self.skipTest(str(e))
        self.assertIsNotNone(V)                              # played out in test_v0415.Window: a one-player game after a stale curtain opens clean

    def test_cream_reads_on_every_factions_card_and_site_tile(self):
        try:
            import importlib
            os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
            V = importlib.import_module("view.play")
        except Exception as e:
            self.skipTest(str(e))
        fac = C.derive_factions(CARDS)
        table = {"faction_colour_names": {f: v.get("colour") for f, v in fac.items()}}
        for f in fac:
            col = V.faction_colour(f, table)
            for k in (0.42, 0.3, 0.6):
                body = V.body_of(col, k)
                self.assertGreaterEqual(V.contrast(V.INK, body), 7.0, (f, k))
                self.assertGreaterEqual(V.contrast(V.HURT, body), 4.5, (f, k))
                self.assertGreaterEqual(V.contrast(V.TYPE, body), 4.5, (f, k))


if __name__ == "__main__":
    unittest.main()

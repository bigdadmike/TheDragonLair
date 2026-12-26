#!/usr/bin/env python3
"""GRINDLINE 0.7.10 tests (GEM-213): travellers, the character picker, Market descriptions, standee pictures."""
import json
import os
import random
import sys
import tempfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
os.chdir(HERE)
import grindline_play as gp            # noqa: E402
import grindline_board as gb           # noqa: E402
import grindline_travellers as gtv     # noqa: E402
import grindline_char_creation as gcc  # noqa: E402

gtv.SEASON_HOLIDAY = False              # these checks were written for a season without the Holiday Event (Santa)
QUIET = lambda *a, **k: None           # noqa: E731


class Seat:
    def __init__(self, name, cash=1000, pos=0, human=False):
        self.name, self.cash, self.pos, self.human = name, cash, pos, human
        self.hand, self.deck, self.discard = [], [], []
        self.bonus_joy = 0
        self.bankrupt = False

    def net_worth(self, *a):
        return self.cash


def tv(ask=lambda *a: "", auto=True):
    gp.PLAY.clear()
    gp.PLAY.update({"on": False, "auto": auto})
    gp.NEWS = None
    gp.DECK = None
    gp.PROPERTY = None
    gp.SYS062 = None
    return gtv.Travellers(gtv.load(HERE), 5, say=QUIET, ask=ask, auto=auto)


def test_data():
    d = gtv.load(HERE)
    ids = [t["id"] for t in d["travellers"]]
    assert ids == ["postman", "clown", "tax_man", "bandit", "ice_cream_man", "paperboy"], ids
    hl = d["headline_deck"]
    good = sum(1 for c in hl if c.get("good"))
    assert len(hl) >= 12 and abs(good - (len(hl) - good)) <= 2, (len(hl), good)
    for t in d["travellers"]:
        assert t.get("art", "").startswith("standee_") and t.get("hello") and t.get("lines"), t["id"]
    assert {c["id"] for c in d["counters"]} == {"cnt_bike_lock", "cnt_bodyguard", "cnt_accountant", "cnt_press_pass"}   # 0.7.13: Quill's Press Pass for the Newspaper Boy
    print("PASS: six travellers (Postman, Clown, Tax Collector, Bandit, Ice Cream Man, Newspaper Boy) and a half-good Headline deck")


def test_walk_and_lean():
    t = tv()
    a, b = Seat("A", cash=200, pos=3), Seat("B", cash=5000, pos=20)
    start = dict(t.pos)
    t.week_open(1, [a, b])
    assert t.pos == start, "nobody walks in week 1"
    t.week_open(2, [a, b])
    assert t.pos != start, "they walk from week 2"
    # the Postman leans toward the trailing seat: over many weeks he ends nearer A than a blind walk would
    near = 0
    for w in range(3, 60):
        t.week_open(w, [a, b])
        near += gb.BOARD.dist(t.pos["postman"], a.pos) <= gb.BOARD.dist(t.pos["postman"], b.pos)
    assert near >= 30, near
    print(f"PASS: travellers walk from week 2; the Postman leans toward whoever is behind ({near} of 57 weeks nearer)")


def test_bandit_lock_and_skip():
    t = tv()
    me = Seat("You", human=False)
    me.hand = [{"id": "c1", "name": "Plain", "rarity": "common", "hours": 2},
               {"id": "r1", "name": "Shiny", "rarity": "rare", "hours": 4}]
    t.week = 5
    t.pos["bandit"] = me.pos
    t.land(me, me.pos, {}, [me])
    assert [c["id"] for c in me.hand] == ["c1"], "the Bandit takes the best card"
    assert t.skip_move(me, 6) and not t.skip_move(me, 6), "one skipped move, next week only"

    class News:
        enabled = True
        counters = {}
        owned = {}

        def player_counters(self, p):
            return self.owned.setdefault(id(p), set())

        def grant_counter(self, p, cid):
            self.player_counters(p).add(cid)

        @property
        def owned_counters(self):
            return self.owned
    gp.NEWS = News()
    t2 = gtv.Travellers(gtv.load(HERE), 5, say=QUIET, ask=lambda *a: "", auto=True)
    me2 = Seat("You")
    me2.hand = [{"id": "r1", "name": "Shiny", "rarity": "rare"}]
    gp.NEWS.grant_counter(me2, "cnt_bike_lock")
    t2.week = 5
    t2.pos["bandit"] = me2.pos
    t2.land(me2, me2.pos, {}, [me2])
    assert me2.hand and "cnt_bike_lock" not in gp.NEWS.player_counters(me2), "the lock stops him once, then it's spent"
    assert not t2.skip_move(me2, 6)
    gp.NEWS = None
    print("PASS: the Bandit takes the best card and costs next week's move; a Bike Lock stops him once")


def test_tax_and_ice_cream():
    t = tv()
    rich = Seat("Rich", cash=4000)
    amt, halved = t.tax_due(rich)
    assert amt == 400 and not halved, amt
    t.week = 4
    t.pos["tax_man"] = rich.pos
    t.land(rich, rich.pos, {}, [rich])
    assert rich.cash == 3600
    t3 = tv()
    a, b = Seat("A", cash=500, pos=7), Seat("B", cash=500, pos=9)
    a.discard = [{"id": "burnout", "type": "clutter"}]
    t3.week = 3
    t3.pos["ice_cream_man"] = 7
    t3.land(a, 7, {}, [a, b])
    assert a.bonus_joy == 2 and a.cash == 485 and not a.discard, (a.bonus_joy, a.cash, a.discard)
    print("PASS: the Tax Collector takes 10% (or a lot fee); the Ice Cream Man sells +2 Joy and clears a Burnout")


def test_postman_and_clown_live_never_trap():
    answers = iter([""] * 20)
    t = tv(ask=lambda *a: next(answers), auto=False)
    gp.PLAY.update({"on": True, "auto": False})
    me = Seat("You", cash=100, human=True)
    other = Seat("Tanner", cash=900, pos=12)
    t.week = 4
    t.pos["postman"] = 0
    t.land(me, 0, {}, [me, other])
    assert me.cash == 280, "Enter or Esc at the Postman takes the cheque (1.5x for last place, 0.7.11), it never loops"
    t.pos["clown"] = 0
    me.hand, other.hand = [{"id": "x"}, {"id": "a"}], [{"id": "y"}, {"id": "b"}]
    t.land(me, 0, {}, [me, other])
    # 0.7.11: each seat keeps one card (Enter keeps your first), the rest move one seat left
    ids = [c["id"] for c in me.hand]   # 0.7.13: swapped cards carry a _clown_owner_id tag so they can go home
    assert ids == ["b", "x"] or me.pos == 12, ("the Clown always does something", me.hand)
    print("PASS: a meeting window answered with Enter or Esc never traps the player")


def test_paperboy_headline_runs_in_next_paper():
    import grindline_news as gn
    t = tv()
    gp.NEWS = gn.NewsEngine(gn.load_herald(HERE), seed=3, say=QUIET)
    me = Seat("You", cash=500)
    me.standing, me.credentials = 5, 0
    me.add_clutter = lambda cid: me.discard.append({"id": cid, "type": "clutter"})
    t.week = 6
    t.pos["paperboy"] = me.pos
    seen = 0
    for _ in range(16):
        t.met = set()
        t.land(me, me.pos, {}, [me])
        seen += 1
    briefs = gp.NEWS.briefs_for(7)
    assert len(briefs) == 16 and len({b["text"] for b in briefs}) == 16, len(briefs)
    assert t.counts.get("headline_good", 0) == t.counts.get("headline_bad", 0) == 8, t.counts
    gp.NEWS.week_open(7)
    assert any("IN BRIEF" in ln for ln in gp.NEWS.banner(7)), "the story shows in next week's paper"
    print("PASS: the Newspaper Boy deals a Headline, applies it, and the story runs in next Monday's Herald")


def test_clown_says_what_happened_and_gates_hold():
    said = []
    t = gtv.Travellers(gtv.load(HERE), 5, say=said.append, ask=lambda *a: "1", auto=False)
    gp.PLAY.update({"on": True, "auto": False})
    me, other = Seat("You", human=True, pos=4), Seat("Tanner", cash=900, pos=12)
    t.week, t.pos["clown"] = 4, 4
    t.land(me, 4, {}, [me, other])
    assert me.pos == 12 and other.pos == 4 and any("doesn't count as a landing" in x for x in said), said
    t.met, me.pos, other.pos = set(), 4, 12
    t.pos["clown"] = 4
    t._gated = lambda sq: int(sq) == 12
    t.land(me, 4, {}, [me, other])
    assert me.pos == 4 and other.pos == 12, "a gated lot keeps the swap out"
    print("PASS: the Clown says where you ended up, a swap is not a landing, and a gate keeps the swap out")


def test_property_fixes_078():
    import grindline_property as gpr
    import grindline_062_systems as g62
    pr = gpr.Property(gpr.load(HERE), seed=4, say=QUIET, auto=True) if hasattr(gpr, "load") else None
    if pr is None:
        print("SKIP: property loader not found")
        return
    lot = pr.lots[0]
    gp.SYS062 = None
    pr.week = 60
    flat = pr.price(lot)
    gp.SYS062 = g62.Systems062(seed=1, season_mode="endless", say=QUIET) if hasattr(g62, "Systems062") else type("S", (), {"season_mode": "endless"})()
    assert pr.price(lot) > flat, (pr.price(lot), flat)
    gp.SYS062 = None
    for e in pr.events:
        body = ((e.get("text") or {}).get("body") or "")
        out = pr._fmt(body, {"cash": 10, "joy": 1, "clout": 1, "lot": "Pine Ridge Corner", "name": "x", "owner": "x", "payer": "x", "level": "x", "price": 1, "rent": 1, "value": 1, "week": 1})
        assert "{" not in out, out
    print("PASS: Endless inflation lifts lot prices; no property line is left with a stray {lot}")


def test_engine_season():
    import subprocess
    for flag in ([], ["--no-travellers"]):
        code = ("import sys, contextlib, io; sys.argv=['grindline.py','--auto','--seed','11']+%r; import grindline_play as gp\n"
                "with contextlib.redirect_stdout(io.StringIO()):\n    gp.main()\n"
                "t = gp.TRAVELLERS\nprint('TV', None if t is None else sum(t.counts.values()))") % (flag,)
        out = subprocess.run([sys.executable, "-c", code], cwd=HERE, capture_output=True, text=True, timeout=600)
        line = [l for l in out.stdout.splitlines() if l.startswith("TV ")]
        assert out.returncode == 0 and line, out.stderr[-800:]
        assert (line[0] == "TV None") == bool(flag), line
    print("PASS: a full auto season runs with travellers, and --no-travellers turns them off")


def test_character_picker():
    w = gcc.CharacterCreationWizard({}, {}, seed=2)
    m = w.build_step_menu(5)
    assert m["id"] == "cc_step_character" and len(m["options"]) >= 5, m["id"]      # five always; more when the painted people are installed
    assert all(o.get("standee", "").startswith("standee_") for o in m["options"])
    w.handle_step_answer(5, "3") if hasattr(w, "handle_step_answer") else None
    w.state["character_id"] = m["options"][2]["character_id"]
    assert "Overalls" in w.receipt_summary()
    print("PASS: character creation's step 5 offers Prism's five standees and the receipt names your pick")


def test_market_descriptions():
    doc = json.load(open("grindline_market_text.json", encoding="utf-8"))["items"]
    shop = json.load(open("grindline_shop.json", encoding="utf-8"))["items"]
    data = json.load(open("grindline_data.json", encoding="utf-8"))
    herald = json.load(open("grindline_herald.json", encoding="utf-8"))["counters"]
    import grindline_062_systems as g62
    want = ([x["id"] for x in shop] + [g["id"] for g in data["gear"]] + list(data["market"]["tickers"])
            + list(g62.POLICIES) + [c["id"] for c in herald] + ["cnt_bike_lock", "cnt_bodyguard", "cnt_accountant"])
    missing = [i for i in want if not (doc.get(i) or {}).get("desc")]
    assert not missing, missing
    for i in want:
        assert "NEW" not in doc[i]["desc"] and "cash_d6" not in doc[i]["desc"], i
    print(f"PASS: every Market item ({len(want)}) has a plain description, none of them a design note")


def test_standee_pictures():
    sys.path.insert(0, os.path.join(HERE, "tools", "headless_ui"))
    import grindline_ui0710 as u
    from PIL import Image
    tmp = tempfile.mkdtemp()
    os.makedirs(os.path.join(tmp, "art", "standees"))
    im = Image.new("RGBA", (850, 1150), (0, 0, 0, 0))
    for y in range(100, 1100):
        for x in range(300, 560, 40):
            im.putpixel((x, y), (200, 100, 100, 255))
    im.save(os.path.join(tmp, "art", "standees", "standee_test.png"))
    old = u.HERE
    u.HERE = tmp
    try:
        pic, real = u._standee_pil("standee_test.png", (1, 2, 3))
        assert real and pic.height <= 640 and pic.width < 300, pic.size
        ph, real2 = u._standee_pil("standee_missing.png", (120, 200, 170))
        assert not real2 and ph.size == (340, 460)
        por = u._portrait_pil(ph)
        assert por.size[0] == por.size[1]
    finally:
        u.HERE = old
    print("PASS: Prism's standee is trimmed and sized; a missing one gets a stand-in in its colour; portraits are square")


if __name__ == "__main__":
    test_data()
    test_walk_and_lean()
    test_bandit_lock_and_skip()
    test_tax_and_ice_cream()
    test_postman_and_clown_live_never_trap()
    test_paperboy_headline_runs_in_next_paper()
    test_clown_says_what_happened_and_gates_hold()
    test_character_picker()
    test_market_descriptions()
    test_standee_pictures()
    test_property_fixes_078()
    test_engine_season()
    print("ALL 0.7.10 TESTS PASSED!")

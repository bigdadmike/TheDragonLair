"""Bot games with decks nobody made by hand: legal ones put together at random from all the cards, so that every card gets played (0.4.25, Duet).
    python tools/any_deck_soak.py [games] [--seed 1] [--out file] [--one]
The ready-made decks hold 218 of the 520 cards, and the other soak plays only those. Along the way every line that explains a card or a fight is read too.
A crash, a game that never ends or an empty line is a fault, and the seed that made it is printed."""
import collections
import multiprocessing
import os
import random
import sys
import traceback
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from radfall import cards as C, engine as E, bots as B, explain as X, saves as S

MOST = 6000                                                  # answers in one game; the longest real one is far under it
_kit = {}


def ready():
    if not _kit:
        _kit["cards"] = C.load_cards()
        _kit["fac"] = C.derive_factions(_kit["cards"])
    return _kit["cards"], _kit["fac"]


def random_deck(r, faction, cards, fac, second=None):
    """A legal deck: Citadel of 32 or less, 50 cards, 2 of each at most, about 22 Sites. second: another faction whose cards may be in it."""
    fs = {faction} | ({second} if second else set())
    ok = [c for c in cards.values() if set(c["factions"]) <= fs and not c["vault"] and not c.get("blank")]
    own = [c for c in ok if faction in c["factions"]]
    of = lambda pool, *types: [c for c in pool if c["type"] in types]
    for _ in range(400):
        legends = of(own, "Legend")
        rare = lambda rar: [c for c in legends if c["rarity"] in rar]
        cit = {"chief": r.choice(rare("RM")), "lieutenant": r.choice(rare("R")), "warden": r.choice(rare("U"))}
        gear, posts = r.sample(of(ok, "Gear"), 2), r.sample(of(ok, "Outpost"), 2)
        cit.update(relic1=gear[0], relic2=gear[1], kit=r.choice(of(ok, "Gear", "Outpost")), rig=r.choice(of(ok, "Rig")), banner1=posts[0], banner2=posts[1], icon=r.choice(of(ok, "Icon")))
        if len({c["id"] for c in cit.values()}) == 10 and sum(C.mv(c) for c in cit.values()) <= 32:
            break
    else:
        return None
    used = {c["id"] for c in cit.values()}
    basics = [fac[f]["basic"] for f in sorted(fs)]
    lands = [c["id"] for c in cards.values() if c["kind"] == "Site" and c["id"] not in basics and (not c.get("makes") or set(c["makes"]) & fs)]
    ground = r.sample(lands, 2)
    pool = [c for c in ok if c["id"] not in used and c["kind"] != "Site"]
    r.shuffle(pool)
    pool.sort(key=lambda c: C.mv(c) > 4 and r.random() < .5)
    main = []
    for c in pool:
        n = 1 if c["type"] in ("Legend", "Icon") else r.choice((1, 2, 2))
        main += [c["id"]] * min(n, 28 - len(main))
        if len(main) == 28:
            break
    left = [i for i in lands if i not in ground]
    main += r.sample(left, min(4, len(left)))
    main += [basics[i % len(basics)] for i in range(50 - len(main))]
    vault = [c["id"] for c in cards.values() if c["vault"] and not c.get("blank") and (not c["factions"] or set(c["factions"]) & fs)]
    return {"name": "%s at random" % faction, "faction": faction, "factions": sorted(fs), "key": "any", "citadel": {k: c["id"] for k, c in cit.items()}, "gate": ground[0], "well": ground[1],
            "vault_chosen": r.sample(vault, 2), "main": main}


def read_all(g):
    """Every line the window could be asked for at this moment. An empty one where a word is due is a fault."""
    d = g.pending
    pid = d["pid"]
    for o in d["options"]:
        assert str(o["label"]).strip(), ("a choice with no words", d["prompt"])
    X.clock_notes(g, pid), X.left_undone(g, pid)
    for q in (0, 1):
        X.side_notes(g, pid, q)
    for x in g.board:
        X.perm_notes(g, x)
        X.stat_notes(g, x)
    if d["kind"] == "main":
        lit = {o["card"]["id"] for o in d["options"] if o.get("card")}
        for i in set(g.p[pid].hand):
            X.cost_notes(g, pid, g.cards[i]), X.toll_notes(g, pid, g.cards[i])
            if i not in lit and g.cards[i]["kind"] != "Site":
                assert X.why_not(g, pid, g.cards[i]), ("no reason why not", g.cards[i]["name"])
    if d["kind"] == "attackers":
        X.attack_notes(g, pid, [o["value"] for o in d["options"]])
    if d["kind"] == "block":
        X.block_notes(g, pid)
        for o in d["options"]:
            if o.get("uid") is not None:
                assert X.block_words(g, g.perm(o["attacker"]), g.perm(o["uid"]))
    if d["kind"] == "x":
        for o in d["options"]:
            X.x_words(g, pid, o["value"])


def play(seed):
    cards, fac = ready()
    r = random.Random(seed)
    names = sorted(f for f in fac if fac[f]["basic"])
    decks = []
    while len(decks) < 2:
        f = r.choice(names)
        k = random_deck(r, f, cards, fac, r.choice([None, None] + [n for n in names if n != f]))
        if k:
            decks.append(k)
    log, g, cast = [], None, set()
    bad = [p for k in decks for p in C.check_deck(k, cards)]
    if bad:
        return seed, "deck", bad, set(), 0, None
    try:
        g = E.Game(decks[0], decks[1], names=(decks[0]["faction"], decks[1]["faction"]), humans=(False, False), seed=seed, cards=cards, factions=fac)
        g.brains = ("thick", "thick")
        n = 0
        while g.pending is not None:
            read_all(g)
            i = B.choose(g)
            o = g.pending["options"][i] if isinstance(i, int) else {}
            if o.get("card") and (o.get("tag") in ("cast", "site") or g.pending["kind"] in ("counter", "respond")):
                cast.add(o["card"]["id"])
            g.answer(i)
            n += 1
            assert n < MOST, "it never ends"
        return seed, None, g.over["why"].split(":")[0], cast, (g.turn_no + 1) // 2, g.over["winner"]
    except Exception:
        return seed, "crash", traceback.format_exc().strip().splitlines()[-7:] + ([g.pending["prompt"]] if g and g.pending else []) + (g.log[-5:] if g else []), cast, 0, None


def main():
    arg = lambda name, d=None: sys.argv[sys.argv.index(name) + 1] if name in sys.argv else d
    n = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 200
    first = int(arg("--seed", "1"))
    jobs = range(first, first + n)
    if "--one" in sys.argv:
        got = [play(s) for s in jobs]
    else:
        with multiprocessing.Pool() as pool:
            got = pool.map(play, jobs, chunksize=2)
    cards, _ = ready()
    faults = [x for x in got if x[1]]
    seen = set().union(*[x[3] for x in got])
    never = sorted(c["name"] for c in cards.values() if c["id"] not in seen and not c.get("blank"))
    rounds = sorted(x[4] for x in got if not x[1])
    say = ["%d games with random legal decks, seeds %d to %d." % (n, first, first + n - 1),
           "How they ended: " + ", ".join("%s %d" % x for x in collections.Counter(x[2] for x in got if not x[1]).most_common()),
           "Rounds: shortest %d, middle %d, longest %d." % (rounds[0], rounds[len(rounds) // 2], rounds[-1]) if rounds else "",
           "Cards played at least once: %d of %d." % (len(seen), len(cards)), "Never played: " + (", ".join(never) or "none"), "Faults: %d" % len(faults)]
    for f in faults[:12]:
        say += ["", "seed %d: %s" % (f[0], f[1])] + ["  " + str(l) for l in f[2]]
    print("\n".join(say))
    if arg("--out"):
        open(arg("--out"), "w", encoding="utf-8").write("\n".join(say) + "\n")
    return 1 if faults else 0


if __name__ == "__main__":
    sys.exit(main())

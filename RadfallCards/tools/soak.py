"""Bots play RADFALL against each other and journal in shorthand.
    python tools/soak.py [games] [--out file] [--brains thick,thick] [--rule name=value] [--seed 1000] [--one]
--brains gives each seat a rival's setting (story, thick, master). --rule tries a rule without editing the card file. --one uses one core."""
import collections
import itertools
import multiprocessing
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from radfall import cards as C, engine as E, bots as B

HARM = ("damage", "destroy", "tapx", "jam", "bounce", "steal")
_kit = {}


def ready(rules):
    if not _kit:
        _kit["cards"] = C.load_cards()
        _kit["fac"] = C.derive_factions(_kit["cards"])
        _kit["decks"] = {k: v for k, v in C.load_decks(_kit["cards"], _kit["fac"]).items() if not k.startswith("my-")}
        _kit["pairs"] = list(itertools.permutations(sorted(_kit["decks"]), 2))
        C.RULES.update(rules)
    return _kit


def play(job):
    s, seed, brains, rules = job
    k = ready(rules)
    a, b = k["pairs"][s % len(k["pairs"])]
    g = E.Game(k["decks"][a], k["decks"][b], names=(k["decks"][a]["faction"], k["decks"][b]["faction"]), humans=(False, False), seed=seed + s, cards=k["cards"], factions=k["fac"])
    g.brains = brains
    first, own = None, 0
    while g.pending is not None:
        if first is None and g.turn_no:
            first = g.turn
        d = g.pending
        i = B.choose(g)
        if d["kind"] == "target":
            o = d["options"][i]
            if (o.get("effect") or {}).get("do") in HARM and isinstance(o["value"], tuple):
                kind, ref = o["value"]
                own += (ref if kind == "player" else g.perm(ref).ctrl) == d["pid"]
        g.answer(i)
    w = g.over["winner"]
    return a, b, w, g.over["why"].split(":")[0], (g.turn_no + 1) // 2, first is not None and w == first, own, B.journal(g)


def main():
    arg = lambda name, d=None: sys.argv[sys.argv.index(name) + 1] if name in sys.argv else d
    n = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 100
    out, brains, seed, rules = arg("--out"), tuple(arg("--brains", "thick,thick").split(",")), int(arg("--seed", "1000")), {}
    for i, w in enumerate(sys.argv):
        if w == "--rule":
            k, v = sys.argv[i + 1].split("=", 1)
            rules[k] = int(v) if v.lstrip("-").isdigit() else v
            print("Rule for this run: %s = %s" % (k, v))
    jobs = [(s, seed, brains, rules) for s in range(n)]
    if "--one" in sys.argv:
        got = [play(j) for j in jobs]
    else:
        with multiprocessing.Pool() as pool:
            got = pool.map(play, jobs, chunksize=4)
    why, wins, played = collections.Counter(), collections.Counter(), collections.Counter()
    for a, b, w, how, _, _, _, _ in got:
        why[how] += 1
        played[a] += 1
        played[b] += 1
        if w is not None:
            wins[(a, b)[w]] += 1
    turns = sorted(x[4] for x in got)
    name = lambda k: ready(rules)["decks"][k]["faction"]
    head = ["RADFALL card game soak: %d games, every pairing in turn, rivals set to %s and %s, seeds %d up." % (n, brains[0], brains[1], seed),
            "How games ended: " + ", ".join("%s %d" % kv for kv in why.most_common()),
            "Wins by deck: " + ", ".join("%s %d of %d (%d%%)" % (name(k), wins[k], played[k], round(100.0 * wins[k] / max(1, played[k]))) for k in sorted(played, key=lambda k: -wins[k] / max(1, played[k]))),
            "First seat won %d, second seat %d. Whoever went first won %d of %d (%d%%)." % (sum(x[2] == 0 for x in got), sum(x[2] == 1 for x in got), sum(x[5] for x in got), n, round(100.0 * sum(x[5] for x in got) / n)),
            "Length in rounds: shortest %d, middle %d, longest %d." % (turns[0], turns[len(turns) // 2], turns[-1]),
            "Shots, Jams and blows aimed at its own side: %d." % sum(x[6] for x in got), ""]
    if out:
        with open(out, "w", encoding="utf-8") as f:
            f.write("\n".join(head + [x[7] for x in got]) + "\n")
    print("\n".join(head))
    return 0


if __name__ == "__main__":
    sys.exit(main())

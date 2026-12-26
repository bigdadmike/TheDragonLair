"""Looks for good deals for "Your first game" (0.4.26, Duet).
    python tools/first_game.py [from] [to]
Each deal is played twice against the easy rival, by a careful player and by a careless one (the bots' two brains). A deal is good when both of them win,
the first hand has three Sites, and most of the tips come up. The best go into SEEDS in radfall/coach.py."""
import multiprocessing
import os
import sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from radfall import bots as B, cards as C, coach, engine as E

_kit = {}


def table(seed, brain="thick"):
    if not _kit:
        cards = C.load_cards()
        fac = C.derive_factions(cards)
        _kit.update(cards=cards, fac=fac, decks=C.load_decks(cards, fac, []))
    f = coach.FIRST
    d = _kit["decks"]
    g = E.Game(d[f["you"]], d[f["rival"]], names=("You", "Raiders"), humans=(True, False), seed=seed, difficulty=f["diff"], dice=f["dice"], cards=_kit["cards"], factions=_kit["fac"])
    g.brains = (brain, "story")
    return g


def play(seed, brain="thick"):
    """(won, rounds, [(round, tip)], Sites in the first hand)"""
    g, seen, sites = table(seed, brain), [], None
    while g.pending is not None:
        if g.pending["pid"] == 0:
            if g.pending["kind"] == "mulligan" and sites is None:
                sites = sum(1 for i in g.p[0].hand if g.cards[i]["kind"] == "Site")
            t = coach.tip(g, 0, {k for _, k in seen})
            if t:
                seen.append((g.round_no(), t[0]))
        g.answer(B.choose(g))
    return g.over["winner"] == 0, g.round_no(), seen, sites


def look(seed):
    a, b = play(seed), play(seed, "story")
    return seed, a[0] and b[0], a[1], b[1], len(a[2]), len(b[2]), a[3], [k for _, k in a[2]]


if __name__ == "__main__":
    lo, hi = (int(x) for x in (sys.argv[1:3] + ["1", "121"][len(sys.argv) - 1:]))
    with multiprocessing.Pool() as p:
        rows = p.map(look, range(lo, hi), chunksize=4)
    print("both win %d of %d" % (sum(1 for r in rows if r[1]), len(rows)))
    good = sorted((r for r in rows if r[1] and r[6] in (3, 4) and 6 <= r[3] <= 12), key=lambda r: -(r[4] + r[5]))
    for r in good[:12]:
        print("seed %d: rounds %d and %d, tips %d and %d, %d Sites in the first hand. %s" % (r[0], r[2], r[3], r[4], r[5], r[6], ", ".join(r[7])))

#!/usr/bin/env python3
"""0.7.18: does every card pay what it prints? Bots play seasons; each play's Clout, Joy and Credentials are held against
the card's own numbers. python3 tools/cards_pay_0718.py [seasons] -> one line for each card that paid something else in\n40 of 100 plays or more. (Keepsakes, purses and earbuds add a point now and then; those are not the card's.)"""
import collections, multiprocessing as mp, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path[:0] = [ROOT, HERE]


def watch(gp, out):
    import grindline_rulings0717 as RL
    C = RL.Rulings
    if getattr(C, "_watched", None) is not None:
        C._watched = out
        return
    C._watched = out
    room0, used0 = C.room, C.card_used
    snap = {}

    def room(self, p, kind):
        if kind == "cred" and sys._getframe(1).f_code.co_name in ("_run_season", "<dictcomp>"):     # the moment just before a card pays; a square or a gift asks too
            snap[id(p)] = {"clout": int(p.standing), "joy": int(p.bonus_joy), "cred": int(p.credentials), "tier": p.tier}
        return room0(self, p, kind)

    def card_used(self, p, card, *a, **k):
        b = snap.pop(id(p), None)
        if b is not None and isinstance(card, dict) and card.get("type") not in ("rival", "move", "clutter", "item"):
            c = self.gp.DECK.eff(p, card) if self.gp.DECK else card
            t = card.get("type")
            now = {"clout": int(p.standing), "joy": int(p.bonus_joy), "cred": int(p.credentials)}
            say = {"clout": int(c.get("clout", 0) or 0) + (t == "shift"), "joy": int(c.get("joy", 0) or 0), "cred": int(c.get("cred", 0) or 0)}
            top, low = {"clout": 30, "joy": 25, "cred": 100}, {"clout": 0, "joy": -25, "cred": 0}
            for kind in ("clout", "joy", "cred"):
                if t == "study" and kind == "cred":
                    continue
                want = max(low[kind], min(top[kind], b[kind] + say[kind])) - b[kind]
                got = now[kind] - b[kind]
                C._watched[(card.get("id"), card.get("name"), t, kind)].append((say[kind], want, got))
        snap.clear()
        return used0(self, p, card, *a, **k)
    C.room, C.card_used = room, card_used


def one(seed):
    import bots_0717 as B
    gp = B.load_engine(ROOT) or sys.modules["grindline_play"]
    out = collections.defaultdict(list)
    watch(gp, out)
    for i, (style, mode) in enumerate((("careful", "standard_36"), ("casual", "extended_48"))):
        B.season(seed + 1000 * i, style, "thick", mode, folder=ROOT, build="off")      # a skill or a feat adds to what a card prints, on purpose
    return dict(out)


def run(n=40, procs=4):
    tot = collections.defaultdict(list)
    with mp.Pool(procs) as pool:
        for o in pool.imap_unordered(one, range(7000, 7000 + n)):
            for k, v in o.items():
                tot[k] += v
    return tot


if __name__ == "__main__":
    tot = run(int(sys.argv[1]) if len(sys.argv) > 1 else 40)
    cards = {k[0] for k in tot}
    print(f"{sum(len(v) for v in tot.values()) // 3} plays of {len(cards)} cards")
    for k, v in sorted(tot.items(), key=str):
        off = [x for x in v if x[1] != x[2]]
        sure = [x for x in v if x[1]]                       # plays with room on the meter for what the card says
        if off and (len(off) >= .4 * len(v) or sum(x[1] != x[2] for x in sure) >= .4 * max(1, len(sure)) and sure):
            m = collections.Counter((x[1], x[2]) for x in off).most_common(4)
            print(f"{k[0]:24} {k[1]:28} {k[2]:10} {k[3]:6} says {v[0][0]:+d}: {len(off)} of {len(v)} differ, (should, did): {m}")

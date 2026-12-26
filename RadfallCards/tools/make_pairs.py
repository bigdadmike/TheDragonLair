"""The ten pair decks, two factions working together, put together by rule from Gandor's eight starters and the thirty pair cards (0.4.25, Duet).
    python tools/make_pairs.py [--show]        writes pairs_ten_by-rule.json where you stand; the game's own list is Gandor's, radfall/data/pairs/pairs_ten_GAN_v0.3.json
The rule: the pair's own Chief leads. The Lieutenant, the Warden, the Relics, the Kit, the Rig, the Banners and the Icon come from the two starters, weight 32 or less.
The pair's survivor and its Tactic or Plan are in twice. The other fourteen cards are seven from each starter, twice each, five survivors and two Tactics or Plans, the ones that ask for the least of their own
resource first. The Ground and the main deck take the Sites that make both. The lists are Gandor's to change: edit the file, and the game takes it as it is."""
import itertools
import json
import os
import random
import sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from radfall import cards as C

cards = C.load_cards()
fac = C.derive_factions(cards)
decks = {d["faction"]: d for k, d in C.load_decks(cards, fac).items() if not k.startswith("my-")}
OUT = os.path.join(os.getcwd(), "pairs_ten_by-rule.json")


def pips(c, f):
    return c["cost"].get("pips", {}).get(f, 0)


def make(a, b, r=None):
    """r: a random.Random, for a variant of the same rule: other cards of the two starters in the same places."""
    two = {a, b}
    own = [c for c in cards.values() if set(c["factions"]) == two]
    chief = next(c for c in own if c["type"] == "Legend")
    ca, cb = decks[a]["citadel"], decks[b]["citadel"]
    slots = [("lieutenant", [ca["lieutenant"], cb["lieutenant"]]), ("warden", [cb["warden"], ca["warden"]]), ("relic1", [ca["relic1"], ca["relic2"]]), ("relic2", [cb["relic1"], cb["relic2"]]),
             ("kit", [ca["kit"], cb["kit"]]), ("rig", [cb["rig"], ca["rig"]]), ("banner1", [ca["banner1"], ca["banner2"]]), ("banner2", [cb["banner2"], cb["banner1"]]), ("icon", [ca["icon"], cb["icon"]])]
    best = None
    for pick in itertools.product(*[range(2)] * len(slots)):
        ids = [s[1][i] for s, i in zip(slots, pick)]
        w = C.mv(chief) + sum(C.mv(cards[i]) for i in ids if i)
        officers = {cards[ids[0]]["factions"][0], cards[ids[1]]["factions"][0]}
        if None in ids or len(set(ids)) < len(ids) or w > 32 or officers != two:
            continue
        score = (sum(pick), -w) if r is None else (r.random(),)      # as the rule names them, and the fullest Citadel among equals
        if best is None or score < best[0]:
            best = (score, dict(zip([s[0] for s in slots], ids)))
    cit = dict({"chief": chief["id"]}, **best[1])
    main = [c for c in own if c is not chief]
    for f in (a, b):
        pool = sorted({i for i in decks[f]["main"] if cards[i]["kind"] != "Site" and i not in cit.values()})
        pool = [cards[i] for i in pool]
        pool.sort(key=lambda c: (max(0, pips(c, f) - 1), C.mv(c) > 4, c["id"]))
        if r is not None:
            r.shuffle(pool)
        got, high = [], 0
        for c in [c for c in pool if c["type"] == "Survivor"]:      # a curve: no more than two of them cost 4 or more
            if C.mv(c) >= 4 and high == 2:
                continue
            high += C.mv(c) >= 4
            got.append(c)
            if len(got) == 5:
                break
        got += [c for c in pool if c["type"] in ("Tactic", "Plan")][:2]
        got += [c for c in pool if c not in got][:7 - len(got)]
        main += got
    both = [c for c in cards.values() if c["kind"] == "Site" and set(c.get("makes", [])) == two]
    lone = [decks[a]["gate"], decks[b]["gate"], decks[a]["well"], decks[b]["well"]]
    lone = [i for i in lone if i and set(cards[i].get("makes", [])) <= two and cards[i]["rarity"] != "B" and i not in [c["id"] for c in both]]
    both.sort(key=lambda c: (c["enters_tapped"], c["id"]))
    ground = ([both[0]["id"]] if both else []) + lone
    ground = (ground + [c["id"] for c in both[1:]] + ["rf_site_020"])[:2]
    sites = [c["id"] for c in both] * 2 + ["rf_site_020"] * (0 if both else 2)
    sites = sites[:4]
    sites += [fac[(a, b)[i % 2]]["basic"] for i in range(18 - len(sites))]
    vault = [decks[a]["vault_chosen"][0], next(i for i in decks[b]["vault_chosen"] + decks[a]["vault_chosen"] if i != decks[a]["vault_chosen"][0])]
    n = lambda i: cards[i]["name"]
    count = lambda ids: [{"name": n(i), "count": ids.count(i)} for i in dict.fromkeys(ids)]
    return {"faction": a, "factions": [a, b], "faction_id": "%s+%s" % (C.fac_id(fac, a), C.fac_id(fac, b)),
            "citadel": {"chief": n(cit["chief"]), "lieutenant": n(cit["lieutenant"]), "warden": n(cit["warden"]), "relics": [n(cit["relic1"]), n(cit["relic2"])], "kit": n(cit["kit"]), "rig": n(cit["rig"]),
                        "banners": [n(cit["banner1"]), n(cit["banner2"])], "icon": n(cit["icon"]), "weight": sum(C.mv(cards[i]) for i in cit.values())},
            "ground": [n(i) for i in ground], "vault": [n(i) for i in vault], "main": count([c["id"] for c in main for _ in range(2)] + sites)}


# Of twelve lists made by the rule for each pair (45 for Raiders & The Sealed), the one that won nearest to half its games against the eight ready-made decks (0.4.25). 0 is the plain rule.
PICKED = {("Collectors", "Raiders"): 3,
          ("Collectors", "The Changed"): 0,
          ("Collectors", "The Sealed"): 2,
          ("Collectors", "Weirborn"): 9,
          ("Raiders", "The Changed"): 3,
          ("Raiders", "The Sealed"): 34,
          ("Raiders", "Weirborn"): 1,
          ("The Changed", "The Sealed"): 11,
          ("The Changed", "Weirborn"): 0,
          ("The Sealed", "Weirborn"): 7}


if __name__ == "__main__":
    pairs = sorted({tuple(c["factions"]) for c in cards.values() if len(c["factions"]) == 2})
    got = [make(a, b, random.Random("%s %s %s" % (a, b, PICKED[a, b])) if PICKED.get((a, b)) else None) for a, b in pairs]
    json.dump({"format": "radfall_decks/1", "version": "0.1", "made_by": "tools/make_pairs.py (Duet), for Gandor to rule on", "decks": got}, open(OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    for d in got:
        print("%s: %s, weight %d, %d cards" % (" & ".join(d["factions"]), d["citadel"]["chief"], d["citadel"]["weight"], sum(m["count"] for m in d["main"])))
        if "--show" in sys.argv:
            print("   ", ", ".join("%d %s" % (m["count"], m["name"]) for m in d["main"]), "| Ground:", d["ground"], "| Stockpile:", d["vault"])

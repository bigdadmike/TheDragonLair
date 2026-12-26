"""Write a starter deck file into radfall/data/decks/ for every faction that has none. python tools/make_decks.py [--force]

A deck file is plain data: edit it, or drop a new one in, and the game offers it. Gandor's two sample Citadels
(checks-and-hand-play v0.1) are used for Hollow and Road; the rest are built by the game's own deck builder.
"""
import json
import os
import sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from radfall import cards as C

GANDOR = {
    "Hollow": {"chief": "Wenna, Keeper of the Terraces", "lieutenant": "Doc Sallow, Hollow Medic", "warden": "Mags of the Limewash Gate", "relic1": "Wenna's Pruning Hook",
               "relic2": "The Mended Pail", "kit": "Rain Barrel", "rig": "Hay Wain", "banner1": "Clinic Tent", "banner2": None, "icon": "Terrace Titan",
               "gate": "The Limewash Gate", "well": "Cinder Hollow Well"},
    "Road": {"chief": "Garrick Salt, Old Drover", "lieutenant": "Ma Malcolm, Clan Mother", "warden": "Cutter, Glass Road Scout", "relic1": "Garrick's Cask Hook",
             "relic2": "Malcolm Clan Banner", "kit": "Wind Goggles", "rig": "Sand Skiff", "banner1": "Roadhouse Stable", "banner2": None, "icon": "Sunset Wagon Train"},
}


def main():
    cards = C.load_cards()
    fac = C.derive_factions(cards)
    by_name = {c["name"]: c["id"] for c in cards.values()}
    out_dir = os.path.join(C.DATA, "decks")
    for f in sorted(fac):
        path = os.path.join(out_dir, f.lower() + ".json")
        if os.path.exists(path) and "--force" not in sys.argv:
            continue
        d = C.build_deck(f, cards, fac)
        note = "Built by the game's deck builder."
        g = GANDOR.get(f)
        if g:
            missing = [n for n in g.values() if n and n not in by_name and not any(k.startswith(n.split(",")[0]) for k in by_name)]
            if not missing:
                find = lambda n: by_name.get(n) or next(i for k, i in by_name.items() if k.startswith(n.split(",")[0]))
                for slot, n in g.items():
                    if slot in ("gate", "well"):
                        d[slot] = find(n)
                    else:
                        d["citadel"][slot] = find(n) if n else None
                used = set(d["citadel"].values())
                basic = fac[f]["basic"]
                keep = [i for i in d["main"] if i not in used]
                d["main"] = keep + [basic] * (50 - len(keep))
                note = "Citadel from Gandor's sample (checks and hand-play v0.1); main deck by the game's deck builder."
            else:
                note += " Gandor's sample Citadel was not used; names not found: " + ", ".join(missing)
        d["note"] = note
        d["key"] = f.lower()
        d["built_by"] = "tools/make_decks.py"
        probs = C.check_deck(d, cards)
        d["names"] = {"citadel": {s: cards[i]["name"] for s, i in d["citadel"].items() if i}, "ground": [cards[d["gate"]]["name"], cards[d["well"]]["name"]]}
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(d, fh, indent=1)
        print(f, "weight", sum(C.mv(cards[i]) for i in d["citadel"].values() if i), probs or "legal", "|", note)
    return 0


if __name__ == "__main__":
    sys.exit(main())

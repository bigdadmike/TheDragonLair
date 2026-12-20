#!/usr/bin/env python3
"""Card Library and Help: data tests (no Ursina needed).

    py -3 grindline_libhelp/tests/test_libhelp.py          (from the Grindline folder)

Checks that every card, item, square and headline in the game's data files is in the Library, that search and the
filters work, that every Help number token resolves against the real data, that Help's links all land, and that
the 0.7.10 adapters pick up Quill's traveller and Market files when they are present.
"""
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, HERE)
from grindline_libhelp import catalog as cat          # noqa: E402
from grindline_libhelp import helpdex as hx           # noqa: E402

RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))


def J(fn):
    with open(os.path.join(HERE, fn), encoding="utf-8") as f:
        return json.load(f)


def main():
    lib = cat.Catalog(HERE)
    ids = {e["id"] for e in lib.entries}
    uids = [e["uid"] for e in lib.entries]
    check("catalog builds", len(lib.entries) > 500, f"{len(lib.entries)} entries")
    check("no duplicate entries", len(uids) == len(set(uids)))
    check("every entry has a kind from the list", all(e["kind"] in cat.KINDS for e in lib.entries))
    check("every entry says where it comes from", all(e["deck"] and e["deck_group"] for e in lib.entries))
    empty = [e["uid"] for e in lib.entries if not e["effect"].strip()]
    check("every entry has words for what it does", not empty, ", ".join(empty[:8]))
    raw = [e["uid"] for e in lib.entries if "{" in e["effect"] + e["flavor"]]
    check("no raw {tokens} left in any text", not raw, ", ".join(raw[:8]))
    bang = [e["uid"] for e in lib.entries if "!" in e["effect"] + e["flavor"] + e["name"]]
    check("no exclamation marks (studio style)", not bang, ", ".join(bang[:8]))

    # coverage: every id in every data file is in the Library
    d = J("grindline_deck.json")
    want = set()
    for b in ("starter", "common", "uncommon", "rare", "path", "interaction", "movement"):
        want |= {c["id"] for c in d.get(b) or []}
    want |= set((d.get("clutter_play") or {}).keys())
    data = J("grindline_data.json")
    for p in data["paths"].values():
        want |= {s["id"] for s in p["signature_cards"].values()}
    for k in ("gear", "credentials", "housing", "subscriptions", "deeds", "events"):
        want |= {x["id"] for x in data[k]}
    want |= set(data["market"]["tickers"])
    want |= {c["id"] for c in J("grindline_role_decks.json")["cards"]}
    sh = J("grindline_shop.json")
    want |= {i["id"] for i in sh["items"]} | {s["id"] for s in sh["sets"]}
    he = J("grindline_herald.json")
    want |= {h["id"] for h in he["headlines"]} | {c["id"] for c in he["counters"]}
    ht = J("grindline_heart.json")
    want |= {a["id"] for a in ht["ambitions"]} | {d_["id"] for d_ in ht["dilemmas"]}
    for c in ht["cast"]:
        want |= {a["id"] for a in c.get("asks") or []}
    pr = J("grindline_property.json")
    want |= {x["id"] for x in pr["lots"]} | {x["id"] for x in pr["events"]}
    want |= {s["id"] for s in J("grindline_squares.json")["squares"]}
    cc = J("grindline_char_creation.json")
    for k in ("job_offers", "starter_gear", "tokens"):
        want |= {x["id"] for x in cc[k]}
    nm = J("exp_nightmarket.json")
    want |= {s["exp_idx"] for s in nm["spaces"]} | {x["id"] for x in nm["barnaby_exclusive_deals"]}
    missing = sorted(want - ids)
    check("every id in the data files is in the Library", not missing, f"{len(want)} ids; missing {missing[:10]}")

    # the card's own text is what the Library shows (no second copy)
    c0 = d["common"][0]
    check("a deck card shows its own text", lib.get(c0["id"])["effect"] == c0["text"].replace("!", "."))
    r0 = J("grindline_role_decks.json")["cards"][0]
    check("a role card shows its own effect line and flavour",
          lib.get(r0["id"])["effect"] == r0["effect_line"] and lib.get(r0["id"])["flavor"] == r0["flavor"])

    # search and filters
    check("search by name", lib.search("double back")[0]["id"] == "c_doubleback")
    check("search by effect words", any(e["id"] == "c_doubleback" for e in lib.search("machines rust")))
    check("search is case- and order-proof", lib.search("SHIFT standard")[0]["name"] == "Standard Shift")
    check("filter by kind", all(e["kind"] == "Headline" for e in lib.search("", kind="Headline")) and
          len(lib.search("", kind="Headline")) == len(he["headlines"]))
    check("filter by deck group", len(lib.search("", deck_group="Role decks")) == len(J("grindline_role_decks.json")["cards"]))
    check("search inside a filter", all(e["kind"] == "Item" for e in lib.search("umbrella", kind="Item")))
    check("nonsense finds nothing", lib.search("zzqx") == [])
    check("counts add up", sum(lib.kind_counts().values()) == len(lib.entries))
    sq = lib.get("bridge_toll_plaza")
    check("squares spell out their roll", sq and sq["effect"].startswith("Roll a d6.") and "the die" not in sq["effect"])

    # help
    h = hx.Help(HERE)
    check("help loads", len(h.topics) >= 35, f"{len(h.topics)} topics")
    check("every help number resolves from the data", not h.unresolved, str(h.unresolved[:5]))
    topic_ids = set(h.by_id)
    bad_rel = [(t["id"], r) for t in h.topics for r in t.get("related") or [] if r not in topic_ids]
    check("every Related link lands on a topic", not bad_rel, str(bad_rel[:5]))
    dead = []
    for t in h.topics:
        for ref in t.get("cards") or []:
            if ref.startswith(("group:", "kind:", "uid:")) and not h.related_cards(t["id"], lib):
                dead.append((t["id"], ref))
            if ref.startswith("group:") and not lib.search("", deck_group=ref[6:]) and t["status"] == "in_build":
                dead.append((t["id"], ref))
            if ref.startswith("uid:") and not lib.get(ref[4:]):
                dead.append((t["id"], ref))
    check("every Card Library link opens on cards", not dead, str(dead[:5]))
    check("every group has topics", all(h.group_topics(g) for g in h.groups))
    check("every topic is in a group", all(t.get("group") in h.groups for t in h.topics))
    check("help search: rent", h.search("rent")[0]["id"] in ("sunday", "property"))
    check("help search: bandit", h.search("bandit")[0]["id"] == "travellers")
    check("help search: villa", h.search("villa")[0]["id"] == "improvements")
    az = h.index()
    check("A to Z index is in order", [x[0] for x in az] == sorted(x[0] for x in az) and len(az) >= 20)
    nb = {t["id"]: t["status"] for t in h.not_in_build()}
    check("0.7.11 features are in the build", "travellers" not in nb and "market_hub" not in nb
          and "character_picker" not in nb and "improvements" not in nb and "lottery" not in nb
          and "visits" not in nb, str(nb))   # 0.7.11: improvements, visits and the Weekly Draw are in the build
    num = h.get("property")["paras"][2]
    cap = J("grindline_property.json")["rules"]["rent"]["cap_per_landing"]
    check("help reads the rent cap from the data", f"${cap}" in num)

    # 0.7.10 adapters: drop Quill's files in, travellers and Market words appear; a travellers.json flips Help
    tmp = tempfile.mkdtemp()
    try:
        design = os.environ.get("GRINDLINE_DESIGN_DIR", os.path.join(HERE, "grindline_libhelp", "tests", "preview"))
        for fn in ("grindline_travellers_text.json", "grindline_market_text.json"):
            if os.path.exists(os.path.join(design, fn)):
                shutil.copy(os.path.join(design, fn), tmp)
        if os.path.exists(os.path.join(tmp, "grindline_travellers_text.json")):
            lib2 = cat.Catalog(HERE, extra_dirs=[tmp])
            tr = lib2.search("", kind="Traveller")
            check("0.7.10.1: six travellers and Barnaby, once each", len(tr) == 7 and len({e["id"] for e in tr}) == 7,
                  str([e["name"] for e in tr]))
            check("0.7.10.1: travellers are in the build and each says what it does",
                  all(e["status"] == "in_build" and "walks the board a few squares" not in e["effect"]
                      for e in tr if e["id"] != "barnaby"))
            check("0.7.10: Market words replace the design notes",
                  "NEW" not in lib2.get("energy_six")["effect"] and lib2.get("care") is not None)
            with open(os.path.join(tmp, "grindline_travellers.json"), "w") as f:
                json.dump({"travellers": {"postman": {"desc": "Test"}}}, f)
            h2 = hx.Help(HERE, extra_dirs=[tmp])
            check("0.7.10: Help flips Travellers to in-build once grindline_travellers.json exists",
                  h2.get("travellers")["status"] == "in_build")
        else:
            check("0.7.10 preview files present (copy them into tests/preview)", False, design)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    bad = [r for r in RESULTS if not r[1]]
    for name, ok, det in RESULTS:
        print(("PASS: " if ok else "FAIL: ") + name + (f"  ({det})" if det and not ok else ""))
    print(f"{len(RESULTS) - len(bad)}/{len(RESULTS)} passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

"""The wall: what you've won, kept in saves/wall.json (0.4.33, Duet).

One line for each finished game that one person played against the rival, and one for each story told to its end.
Everything on the page is counted from those lines, so a new mark also counts the games from before it.
"""
import json
import os

from . import cards as C, saves as S

QUICK, LATE, WHISKER, KEEP = 6, 15, 3, 3000


def book():
    with open(os.path.join(C.DATA, "wall.json"), encoding="utf-8") as f:
        return json.load(f)


def load():
    for name in ("wall", "wall.bak"):
        try:
            with open(S.path(name), encoding="utf-8") as f:
                d = json.load(f)
            if isinstance(d.get("games"), list) and isinstance(d.get("stories"), list):
                return {"format": 1, "games": [x for x in d["games"] if isinstance(x, dict) and "id" in x], "stories": [x for x in d["stories"] if isinstance(x, dict) and "id" in x]}
        except (OSError, ValueError, AttributeError):
            continue
    return {"format": 1, "games": [], "stories": []}


def put(kind, line):
    """Add a line once. Returns the marks it earned, by name; [] if it was there already or can't be written."""
    d = load()
    if any(x["id"] == line["id"] for x in d[kind]):
        return []
    was = {m["key"] for m in marks(d) if m["got"]}
    d[kind] = (d[kind] + [line])[-KEEP:]
    try:
        S.write_json(S.path("wall"), d, keep=S.path("wall.bak"))
    except OSError:
        return []
    return [m["name"] for m in marks(d) if m["got"] and m["key"] not in was]


def note_game(g, setting=None, story=None):
    """A game is over: one line on the wall, if exactly one person sat at the table. setting: story, thick or master."""
    people = [i for i, p in enumerate(g.p) if p.human]
    if not g.over or len(people) != 1:
        return []
    me, d = people[0], g.p[people[0]].deckinfo
    key = str(d.get("key") or "")
    line = {"id": "%s:%s:%d" % (g.seed, g.p[1 - me].name, len(g.answers)), "me": sorted(d.get("factions") or [d["faction"]]), "won": g.over["winner"] == me, "way": g.over["why"].split(":")[0],
            "life": g.p[me].life, "round": g.round_no(), "set": setting or g.difficulty, "own": key.startswith("my-")}
    if story is not None:
        line["at"] = story
    return put("games", line)


def note_story(st):
    """A story has come to its last page."""
    s = st.s
    return put("stories", {"id": "%s:%s:%s" % (s["seed"], s["key"], s["end"]), "me": s["key"], "end": s["end"], "friends": len(st.friends()),
                           "chair": bool(s.get("beside")) and s["met"].get(s["order"][-1], {}).get("how") in ("share", "toll")})


def tally(d):
    """{people: {setting: games won}}. A deck of two peoples counts for neither: it has a mark of its own."""
    out = {}
    for x in d["games"]:
        if x.get("won") and len(x.get("me") or ()) == 1:
            row = out.setdefault(x["me"][0], {})
            row[x.get("set")] = row.get(x.get("set"), 0) + 1
    return out


def marks(d):
    """Every mark of the book with what is known of it: got, and how many of how many where it takes more than one."""
    won = [x for x in d["games"] if x.get("won")]
    way = {x.get("way") for x in won}
    t = tally(d)
    n = {"first": won, "quick": [x for x in won if x.get("round", 99) <= QUICK], "long": [x for x in won if x.get("round", 0) >= LATE],
         "whisker": [x for x in won if x.get("life", 99) <= WHISKER], "stands": "The Citadel Stands" in way, "rads": "Glow Out" in way, "reck": "The Reckoning" in way,
         "starved": "Starved" in way, "ledger": "The Ledger Closes" in way, "two": [x for x in won if len(x.get("me") or ()) == 2], "own": [x for x in won if x.get("own")],
         "all": len(t), "master": [x for x in won if x.get("set") == "master"], "all_master": sum(1 for r in t.values() if r.get("master")),
         "story": d["stories"], "six": [x for x in d["stories"] if x.get("friends", 0) >= 6], "ends": len({x.get("end") for x in d["stories"]}), "chair": [x for x in d["stories"] if x.get("chair")]}
    out = []
    for m in book()["marks"]:
        v, of = n.get(m["key"]), m.get("of", 1)
        have = v if type(v) is int else 1 if v else 0
        out.append(dict(m, got=have >= of, have=min(have, of), of=of))
    return out

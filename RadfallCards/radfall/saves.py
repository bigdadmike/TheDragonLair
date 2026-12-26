"""RADFALL: the Card Game - a game kept as its seed and its answers (GEM-585, Duet).

The rules use one seeded dice roller and stop only at questions, so the seed, the two decks and the list of answers rebuild
a game exactly, own dice included. One file, written after every answer: saves/table.json. The one before it stays as table.bak.json.
"""
import glob
import hashlib
import json
import os

from . import cards as C, engine as E

ROOT = os.path.dirname(C.HERE)
FORMAT = 1


def folder():
    return os.environ.get("RADFALL_SAVES") or os.path.join(ROOT, "saves")


def path(name="table"):
    return os.path.join(folder(), name + ".json")


def write_json(where, data, keep=None):
    """Write beside it, then swap it in: a power cut leaves the old file or the new one, never half of one. keep: where the one before goes."""
    os.makedirs(os.path.dirname(where), exist_ok=True)
    tmp = where + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, separators=(",", ":"))
        f.flush()
        os.fsync(f.fileno())
    if keep and os.path.exists(where):
        os.replace(where, keep)
    os.replace(tmp, where)


def cards_stamp():
    """The card file's version, and a print of every card file, so a changed card is noticed even under an old number."""
    ver, h = [], hashlib.md5()
    for p in sorted(glob.glob(os.path.join(C.DATA, "cards", "*.json")) + glob.glob(os.path.join(C.DATA, "overlays", "*.json"))):
        with open(p, "rb") as f:
            raw = f.read()
        h.update(raw.replace(b"\r\n", b"\n"))
        try:
            ver.append(str(json.loads(raw.decode("utf-8")).get("version", "")))
        except ValueError:
            pass
    return {"version": ", ".join(v for v in ver if v), "print": h.hexdigest()[:12]}


# Card files that differ from this one in names alone: a game left on one of these opens here. print of the old file -> {name now: name then}
# "a54f62da72dc" is v0.4.9 with that ruling in an overlay (0.4.26); v0.4.10 has it on the card itself. "bde19b4962e4" is v0.4.9 before the toll of Ma Malcolm & Brigg was ruled on: those games are played out the old way (Game.ways)
SAME_CARDS = {"c6ee965e60e4": {"Lantern Carrier": "Lantern Kid", "Loan Shark's Clerk": "Loan Shark Kid", "Roof Listener": "Signal Kid", "Glow-Touched Drifter": "Glow-Touched Kid"},
              "bde19b4962e4": {}, "a54f62da72dc": {}, "0b08b764cef4": {}}
# And all of those are from before card file v0.4.11, which changed two Icons: a game left on one is played out with the Icons it was dealt (0.4.32)
OLD_ICONS = {"version": "0.4.10", "print": "0b08b764cef4"}
_before = []


def cards_before(cards):
    """The same cards, with the ones that have changed since v0.4.10 as they were then."""
    if not _before:
        was = C.load_cards(before=True)
        _before.append({i: c for i, c in was.items() if i in cards and c["print"] != cards[i]["print"]})
    return dict(cards, **_before[0])


def where_it_stands(g, then=None):
    """A short print of the table. If a rebuilt game does not show the same one, it is not the same game. then: {name now: name the card had when the game was left}."""
    d = g.pending
    bits = [g.turn_no, g.turn, g.phase] + [[p.life, p.rads, p.keys, p.reck, p.debt, p.shards, len(p.hand), len(p.deck), len(p.discard)] for p in g.p]
    bits += [len(g.board), [d["pid"], d["kind"], [o["label"] for o in d["options"]]] if d else None]
    words = json.dumps(bits)
    for now, was in (then or {}).items():
        words = words.replace(now, was)
    return hashlib.md5(words.encode("utf-8")).hexdigest()[:12]


def record(g, extra=None):
    keep = ("faction", "factions", "citadel", "gate", "well", "vault_chosen", "main", "key", "name")
    return dict({"ways": g.ways, "format": FORMAT, "game": "RADFALL the Card Game", "cards": getattr(g, "dealt_on", None) or cards_stamp_cached(), "seed": g.seed, "difficulty": g.difficulty, "dice": g.dice,
                 "names": [p.name for p in g.p], "humans": [p.human for p in g.p], "round": g.round_no(), "life": [p.life for p in g.p],
                 "decks": [{k: v for k, v in p.deckinfo.items() if k in keep} for p in g.p],
                 "answers": g.answers, "stands": where_it_stands(g)}, **dict({"terms": g.terms} if any(g.terms) else {}, **(extra or {})))


_stamp = []


def cards_stamp_cached():
    if not _stamp:
        _stamp.append(cards_stamp())
    return _stamp[0]


def save(g, extra=None, name="table"):
    """True when it is on the disk. A folder that can't be written must not stop the game."""
    try:
        write_json(path(name), record(g, extra), keep=path(name + ".bak"))
        return True
    except OSError:
        return False


def clear(name="table"):
    for p in (path(name), path(name + ".bak")):
        try:
            os.remove(p)
        except OSError:
            pass


def peek(name="table"):
    """The waiting game's record, or None. A file that won't read falls back to the one before it."""
    for p in (path(name), path(name + ".bak")):
        try:
            with open(p, encoding="utf-8") as f:
                d = json.load(f)
            if d.get("format") == FORMAT and isinstance(d.get("answers"), list) and len(d.get("decks", [])) == 2:
                return d
        except (OSError, ValueError, AttributeError):
            continue
    return None


def back_to(g, n, cards, factions):
    """The same game with only its first n answers: a step taken back. Whether it may be is for the caller to say."""
    was = E.Game(g.p[0].deckinfo, g.p[1].deckinfo, names=tuple(p.name for p in g.p), humans=tuple(p.human for p in g.p), seed=g.seed,
                 difficulty=g.difficulty, dice=g.dice, cards=g.cards, factions=factions, terms=g.terms, ways=g.ways)
    if hasattr(g, "dealt_on"):
        was.dealt_on = g.dealt_on
    for a in g.answers[:n]:
        was.answer(a)
    return was


def rebuild(d, cards, factions):
    """(game, "") or (None, why it can't be opened, in words for the player)."""
    then = SAME_CARDS.get(d["cards"].get("print"))
    if then is None and d["cards"].get("print") != cards_stamp_cached()["print"]:
        return None, "The cards have changed since you left this game (it was played on %s, this is %s), so it can't be picked up. Your decks are fine: deal a new one." % (
            d["cards"].get("version") or "older cards", cards_stamp_cached()["version"])
    if then is not None:
        cards = cards_before(cards)
    try:
        g = E.Game(d["decks"][0], d["decks"][1], names=tuple(d["names"]), humans=tuple(d["humans"]), seed=d["seed"], difficulty=d["difficulty"], dice=d["dice"],
                   cards=cards, factions=factions, terms=d.get("terms"), ways=d.get("ways", 25))
        for a in d["answers"]:
            g.answer(a)
        same = where_it_stands(g, then) == d["stands"]
        if then is not None:
            g.dealt_on = OLD_ICONS                           # when it is kept again, it is still a game on those cards
    except Exception:                                        # an answer that no longer fits its question
        same = False
    if not same:
        return None, "The rules have changed since you left this game, so it would not come back the way you left it. Deal a new one."
    return g, ""

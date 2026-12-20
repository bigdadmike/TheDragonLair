#!/usr/bin/env python3
"""GRINDLINE board: how many squares there are and in what order you walk them (0.7.5).

The board lives in data, not code. grindline_squares.json carries a "board" block:
    {"board": {"order": [0, 1, ..., 13, 28, ..., 33, 14, ..., 27, 34, ..., 39]}}
Square ids never change meaning (0-27 are the original squares; new squares get new ids), so every file keyed by a
square id stays valid when squares are added. The track order says where each id sits on the road. With no board
block the order is 0..board_size-1 (the classic 28-square board).

Expansions add squares from their own data, with no code change: an expansion file may carry
    {"board_add": [{"insert_after": 27, "squares": [40, 41]}]}
and grindline_squares.json-style "squares" entries for those ids (see merge_squares). from_doc(base, extra_docs)
builds the order with every enabled expansion's additions in the order given.

Every module asks this one for steps, paths and laps, so nothing else assumes a board size:
    BOARD.size                 number of squares
    BOARD.step(sq, k)          the square k steps along the road from sq (k may be negative)
    BOARD.path(sq, k)          the squares walked, in order, not counting sq
    BOARD.ahead(a, b)          steps forward from a to b (0..size-1)
    BOARD.dist(a, b)           shortest steps either way
    BOARD.passes_start(sq, k)  True when a forward walk of k from sq reaches or passes START
    BOARD.ids                  every square id in road order
"""
from __future__ import annotations

import json
import os


class Board:
    def __init__(self, order=None, size=28, start=0):
        if order:
            order = [int(x) for x in order]
            if len(set(order)) != len(order):
                raise ValueError("board order lists a square twice")
        else:
            order = list(range(int(size)))
        self.order = order
        self.size = len(order)
        self.pos_of = {sq: i for i, sq in enumerate(order)}
        self.start = int(start)
        self.ids = list(order)
        self.max_id = max(order) if order else 0

    def norm(self, sq):
        """A square id as given (ids are not reduced modulo the size; unknown ids fall back to START)."""
        sq = int(sq)
        return sq if sq in self.pos_of else self.start

    def step(self, sq, k):
        i = self.pos_of.get(int(sq), 0)
        return self.order[(i + int(k)) % self.size]

    def path(self, sq, k):
        k = int(k)
        if k >= 0:
            return [self.step(sq, j) for j in range(1, k + 1)]
        return [self.step(sq, -j) for j in range(1, -k + 1)]

    def ahead(self, a, b):
        return (self.pos_of.get(int(b), 0) - self.pos_of.get(int(a), 0)) % self.size

    def dist(self, a, b):
        d = self.ahead(a, b)
        return min(d, self.size - d)

    def passes_start(self, sq, k):
        if int(k) <= 0:
            return False
        i = self.pos_of.get(int(sq), 0)
        s = self.pos_of.get(self.start, 0)
        to_start = (s - i) % self.size or self.size
        return int(k) >= to_start

    def index(self, sq):
        return self.pos_of.get(int(sq), 0)


def apply_additions(order, additions):
    """Insert expansion squares into a road order. additions: [{"insert_after": id, "squares": [ids]}]."""
    order = list(order)
    for add in additions or []:
        after = int(add.get("insert_after", order[-1]))
        ids = [int(x) for x in add.get("squares") or []]
        if after not in order:
            raise ValueError(f"board_add: square {after} is not on the board")
        clash = [x for x in ids if x in order]
        if clash:
            raise ValueError(f"board_add: squares {clash} are already on the board")
        i = order.index(after) + 1
        order[i:i] = ids
    return order


def from_doc(doc, extra_docs=()):
    b = (doc or {}).get("board") or {}
    order = b.get("order") or list(range(int((doc or {}).get("board_size", 28))))
    for ex in extra_docs or ():
        order = apply_additions(order, (ex or {}).get("board_add"))
    return Board(order=order, start=int(b.get("start", 0)))


def merge_squares(base_doc, extra_docs=()):
    """A squares doc with every expansion's squares appended (ids must be new) and the board order extended."""
    import copy
    out = copy.deepcopy(base_doc)
    have = {int(s["idx"]) for s in out.get("squares", [])}
    for ex in extra_docs or ():
        for s in (ex or {}).get("squares", []) or []:
            if int(s["idx"]) in have:
                raise ValueError(f"expansion square {s['idx']} already exists")
            out.setdefault("squares", []).append(copy.deepcopy(s))
            have.add(int(s["idx"]))
    brd = from_doc(base_doc, extra_docs)
    out.setdefault("board", {})["order"] = brd.order
    out["board_size"] = brd.size
    return out


def load(here):
    p = os.path.join(here, "grindline_squares.json")
    try:
        with open(p, encoding="utf-8") as f:
            return from_doc(json.load(f))
    except (OSError, ValueError):
        return Board()


_HERE = os.path.dirname(os.path.abspath(__file__))
BOARD = load(_HERE)


def set_board(b):
    """Swap the shared board (tests, or a game folder with its own squares file)."""
    global BOARD
    BOARD = b
    return b


def expansion_docs(here, ids):
    """The data files of the ticked expansions that add to the board (board_add / squares / property). 0.7.5.

    Each expansion in grindline_expansions.json names its data file; any of these keys in it extend the base game:
      board_add  [{"insert_after": square id, "squares": [new ids]}]   new stops on the road
      squares    [square entries, same format as grindline_squares.json]
      property   {"lots": [...], "events": [...], "districts": {...}}   same format as grindline_property.json
    Files without them (Night Market) add nothing here."""
    out = []
    try:
        import grindline_expansions as _gx
    except Exception:
        return out
    for eid in ids or []:
        e = _gx.get(eid)
        if not e or not e.get("data"):
            continue
        try:
            with open(os.path.join(here, e["data"]), encoding="utf-8") as f:
                doc = json.load(f)
        except (OSError, ValueError):
            continue
        if isinstance(doc, dict) and any(k in doc for k in ("board_add", "squares", "property")):
            out.append(doc)
    return out


def use_expansions(here, ids):
    """Set the shared board for a new game with these expansions ticked. Returns the expansion docs used."""
    docs = expansion_docs(here, ids)
    p = os.path.join(here, "grindline_squares.json")
    try:
        with open(p, encoding="utf-8") as f:
            base = json.load(f)
    except (OSError, ValueError):
        base = {}
    set_board(from_doc(base, docs))
    return docs


def shortcut_rule(here):
    """Clock GEM-191: the #5 -> #21 and #7 -> #14 shortcuts resolve the square first, then offer the ride.
    Returns the rule dict from grindline_squares.json (board.shortcuts) or None."""
    try:
        with open(os.path.join(here, "grindline_squares.json"), encoding="utf-8") as f:
            r = (json.load(f).get("board") or {}).get("shortcuts")
        return r if isinstance(r, dict) and r.get("rule") == "resolve_then_optional_choice" else None
    except (OSError, ValueError):
        return None

#!/usr/bin/env python3
"""GRINDLINE 0.7.17: one switchboard for every rule that is new in this version.

Saved games are a list of answers that is played back through the rules, so a season must be continued with the rules
it was started with. Everything new in 0.7.17 therefore hangs on one object, grindline_play.R17:
    R17 is None        a legacy game, or a season saved by 0.7.16: the old rules, exactly
    R17 is an object   a new 0.7.17 season
The parts (market, projects, rulings) live in their own files and register here. The engine calls the hooks below and
knows nothing about the parts. A part only defines the hooks it needs.

Hooks:  start_season(players, prices)       players are dealt, before week 1
        week_open(week, players)            Monday, before prices move
        after_prices(week, players, prices) Monday, prices and the Herald's push are in
        land(p, pos, ctx) -> hours          a piece stopped on a square
        shift_paid(p, amount, week)         a shift was paid (also the Career Desk's extra shift)
        card_played(p, act, card, week)     a seat played a card; the engine's own effects are already in
        sunday(p, week, ctx)                Sunday, one seat, before food and rent
        week_close(week, players)           Sunday, every seat is done
        net_worth(p) -> dollars             what the part adds to a seat's net worth
        desk(p, kind, ctx) -> hours or None a window the part owns
        desk_options(p, ctx) -> [option]    buttons for the Market and the desk
        sunday_lines(p) -> [str]            plain lines for the Week Closed window
"""
from __future__ import annotations

import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
EDITION = "0.8.1"             # 0.8.1: two to four people, a copied shift pays half (Gandor, 19:31)
S3_0800 = "0.8.0-3"            # 0.8.0 step 3: true and fair (Gandor 11:53, 12:46, 12:47)
S2_0800 = "0.8.0-2"            # 0.8.0 step 2: a skill's points never turn into money, Commuter after the roll, $26,000 (Gandor, 14:49)
S1_0800 = "0.8.0"              # 0.8.0 step 1
R0718 = "0.7.18"              # 0.7.18: the story, Finish My Season and the 0.7.18 marks, without skills and feats
R2 = "0.7.17r2"                # 0.7.17 r2: Gandor's r2 rulings, without the story, Finish My Season and the 0.7.18 marks
FIRST_0717 = "0.7.17"          # the first 0.7.17: same parts, but the numbers before Gandor's r2 rulings


def edition_of_save(doc):
    """Which rules a save was played with. Saves before 0.7.17 carry no edition."""
    o = (doc or {}).get("options") or {}
    return str(o.get("rules") or ".".join(str((doc or {}).get("game_version") or "").split("-")[0].split(".")[:3]))


OLD_SAVES_WE_CAN_PLAY = ("0.7.16", FIRST_0717, R2, R0718, S1_0800, S2_0800, S3_0800)
NEW_RULES = (FIRST_0717, R2, R0718, S1_0800, S2_0800, S3_0800, EDITION)       # oldest first


def at_least(edition, since):
    """True when a season's edition is `since` or newer. A season keeps the edition it was started with."""
    e = edition or EDITION
    return e in NEW_RULES and NEW_RULES.index(e) >= NEW_RULES.index(since)


def can_continue(doc, game_version):
    ed = edition_of_save(doc)
    gv = str((doc or {}).get("game_version") or "")
    return ed == EDITION and gv.startswith(("0.8.1", "0.8.2", "0.8.3", "0.8.4")) or ed in OLD_SAVES_WE_CAN_PLAY


def has_new_rules(edition):
    """True when a season is played with R17 (0.7.17 and later), False for the older rules."""
    return edition in NEW_RULES


def load_json(name, here=None):
    with open(os.path.join(here or HERE, name), encoding="utf-8") as f:
        return json.load(f)


class Rules0717:
    def __init__(self, gp, data, seed, diff="thick", family=False, auto=False, say=print, ask=input, here=None, edition=None):
        self.edition = edition or EDITION
        self.gp, self.data, self.seed, self.diff, self.family = gp, data, int(seed or 0), diff, bool(family)
        self.auto, self.say, self.ask, self.here = auto, say, ask, here or HERE
        self.parts = {}

    def add(self, name, part):
        if part is not None:
            self.parts[name] = part
        return part

    def get(self, name):
        return self.parts.get(name)

    def _each(self, hook):
        for part in self.parts.values():
            fn = getattr(part, hook, None)
            if fn is not None:
                yield fn

    def start_season(self, players, prices):
        for fn in self._each("start_season"):
            fn(players, prices)

    def week_open(self, week, players):
        t81 = self.gp.PLAY.get("table")
        for name, part in list(self.parts.items()):
            fn = getattr(part, "week_open", None)
            if fn is None or (t81 is not None and name == "story"):          # 0.8.1: at a table for more, a scene waits for its own player's turn
                continue
            if t81 is not None and name in ("brink", "finish", "seasons"):
                with t81.everyone():
                    fn(week, players)
            else:
                fn(week, players)

    def after_prices(self, week, players, prices):
        for fn in self._each("after_prices"):
            fn(week, players, prices)

    def land(self, p, pos, ctx):
        return sum(int(fn(p, pos, ctx) or 0) for fn in self._each("land"))

    def shift_paid(self, p, amount, week):
        for fn in self._each("shift_paid"):
            fn(p, amount, week)

    def card_played(self, p, act, card, week):
        for fn in self._each("card_played"):
            fn(p, act, card, week)

    def sunday(self, p, week, ctx):
        for fn in self._each("sunday"):
            fn(p, week, ctx)

    def week_close(self, week, players):
        for fn in self._each("week_close"):
            fn(week, players)

    def net_worth(self, p):
        return sum(float(fn(p) or 0) for fn in self._each("net_worth"))

    def desk(self, p, kind, ctx):
        for fn in self._each("desk"):
            r = fn(p, kind, ctx)
            if r is not None:
                return int(r)
        return None

    def desk_options(self, p, ctx=None):
        out = []
        for fn in self._each("desk_options"):
            out += list(fn(p, ctx) or [])
        return out

    def sunday_lines(self, p):
        out = []
        for fn in self._each("sunday_lines"):
            out += list(fn(p) or [])
        return out


def install(gp, data, seed, diff="thick", family=False, auto=False, say=print, ask=input, here=None, on=True, edition=None):
    """Build R17 for a new season, or clear it for the old rules. Called last, after grindline076.install()."""
    gp.R17 = None
    import grindline_market0717
    if not on:
        grindline_market0717.event_words(gp)
        return None
    r = Rules0717(gp, data, seed, diff, family, auto, say, ask, here, edition)
    r.add("market", grindline_market0717.build(r))
    for mod in ("grindline_projects0717", "grindline_rulings0717", "grindline_brink0717", "grindline_finish0718", "grindline_story0718",
                "grindline_skills080", "grindline_paper080", "grindline_seasons083"):
        try:
            m = __import__(mod)
        except ModuleNotFoundError as exc:
            if exc.name != mod:
                raise
            continue
        part = m.build(r)
        if part is not None or mod != "grindline_seasons083":
            r.add(mod.replace("grindline_", "").replace("0717", "").replace("0718", "").replace("080", "").replace("083", ""), part)
    gp.R17 = r
    return r

#!/usr/bin/env python3
"""GRINDLINE 0.7.6: the six quick wins Michael picked (GEM-184), on Clock's numbers (GEM-185) and Quill's words (GEM-186).

  Role decks     Every career has a 14-card role deck (Quill GEM-59, Archimedes GEM-61, Clock GEM-58/77). Experience
                 (0-100) grows with weeks worked, shifts, role cards and promotions; job tier + credentials +
                 experience unlock the cards; a Role Draft lets you add one when new ones open (6 at most).
  Grudges        A rival you hit, aim at or bump remembers it for 4 weeks or until it pays you back, and Roz says so.
  Race strip     Each seat's progress toward its nearest open win, Clock's formulas (standings + text game).
  Family Table   A house rule ticked on the new-game screen: no sabotage, no bumps, no grudges, softer news,
                 a cushion and a sabbatical instead of the Burnout Clinic.
  You buy        The game no longer buys gear, insurance, the gym, homes or deeds for a human seat (Move House is in
                 the City Desk's Shop window instead).
  GRL-10         Anvil's measured levers that Clock signed off: the Burnout Clinic check works again, Corner Office
                 gates, Heart closeness pacing, dream milestones gated by act, and two ending fixes.

Everything here stays off under --legacy-053 / --legacy-061 (and --no-role-decks for the role decks), so the parity
checks keep their numbers. It keeps its own dice (self.rng), so the season's other dice never move because of it.
"""
from __future__ import annotations

import copy
import json
import os
import random
import re
import sys

import grindline_rulings0717 as RL  # 0.7.17 rules fixes; RL.on() is None under older rules

HERE = os.path.dirname(os.path.abspath(__file__))
RULES_FILE = "grindline_076_rules.json"      # Clock, GEM-185
TEXT_FILE = "grindline_076_text.json"        # Quill, GEM-186
ROLES_FILE = "grindline_role_decks.json"     # Quill GEM-59 + Archimedes GEM-61, with Clock's GEM-77/185 fixes
BALANCE_FILE = "grindline_077_balance.json"  # 0.7.7: Clock's GEM-182 whole-game balance (data, modes, difficulty)
BALANCE_078 = "grindline_078_balance.json"   # 0.7.12: Clock's P1_GEM-207 retune, on top of 0.7.7's

WIN_IDS = ("four_meter", "early_retirement", "corner_office", "polymath", "market_singularity")
WIN_NAMES = {"four_meter": "Four-Meter Finish", "early_retirement": "Early Retirement", "corner_office": "Corner Office",
             "polymath": "Polymath", "market_singularity": "Market Singularity"}


def _load(name, here=None):
    try:
        with open(os.path.join(here or HERE, name), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _gp():
    return sys.modules.get("grindline_play")


def _human(p):
    return bool(getattr(p, "human", False))


def _short(p):
    gp = _gp()
    if _human(p):
        return "You"
    try:
        return gp._short_seat_name(p)
    except Exception:
        return str(getattr(p, "name", "?")).split()[0]


def _fmt(t, **kw):
    try:
        return str(t).format(**kw)
    except (KeyError, IndexError, ValueError):
        return str(t)


# ======================================================================================================== race strip
def race(p, data, prices, deeds_by_id, week, market_swing=6, rules=None, chase=None):
    """Clock's GEM-185 race strip for one seat: {"paths": {id: {"pct", "badge", "closed"}}, "best": id}."""
    rules = rules or _load(RULES_FILE).get("race_strip") or {}
    gp = _gp()
    try:
        m = p.meters(data, prices, deeds_by_id)
    except Exception:
        m = {"bankroll": 0, "clout": 0, "credentials": 0, "joy": 0, "net_worth": getattr(p, "cash", 0)}
    bank, clout, cred, joy = (max(0, min(100, int(m.get(k, 0)))) for k in ("bankroll", "clout", "credentials", "joy"))
    wc = data.get("win_conditions") or {}
    out = {}
    # 1. Four-Meter Finish
    out["four_meter"] = {"pct": 0.25 * bank + 0.25 * clout + 0.25 * cred + 0.25 * joy, "badge": None, "closed": False}
    # 2. Early Retirement
    loft = bool(getattr(p, "loft_owned", False))
    debt = float(getattr(p, "debt", 0) or 0)
    try:
        clutter = int(p.count_clutter())
    except Exception:
        clutter = 0
    er = 0.25 * bank + 0.25 * joy + 0.25 * (100 if loft else 0) + 0.15 * max(0.0, 100 - debt / 10.0) \
        + 0.10 * max(0.0, 100 - clutter * 20)
    erp = (rules.get("paths") or {}).get("early_retirement") or {}
    if not (loft and debt <= 0 and clutter == 0):
        er = min(er, float(erp.get("cap_if_hard_req_unmet", 99)))
    out["early_retirement"] = {"pct": er, "badge": None if loft else erp.get("gate_badge", "LOFT + $0 DEBT"), "closed": False}
    # 3. Corner Office
    co = wc.get("corner_office") or {}
    c_req, b_req, j_req = float(co.get("clout", 100) or 100), float(co.get("bankroll", 100) or 100), \
        float(co.get("min_joy", 1) or 1)
    cop = 0.35 * (min(6, int(getattr(p, "tier", 1))) / 6.0 * 100) + 0.30 * min(100.0, clout / c_req * 100) \
        + 0.20 * min(100.0, bank / b_req * 100) + 0.15 * min(100.0, joy / j_req * 100)
    max_week = int(co.get("max_week", 23) or 23)
    dirty = int(getattr(p, "fired_count", 0) or 0) > 0 or int(getattr(p, "evicted_count", 0) or 0) > 0
    closed = week > max_week or dirty
    out["corner_office"] = {"pct": cop, "badge": "CLOSED" if closed else f"Wk <= {max_week}" if max_week < 999 else None,
                            "closed": closed}
    # 4. Polymath
    pm = wc.get("polymath") or {}
    pmp = 0.40 * min(100, cred) + 0.30 * min(100.0, bank / max(1.0, float(pm.get("min_bankroll", 85) or 85)) * 100) \
        + 0.15 * min(100.0, clout / 80.0 * 100) + 0.15 * min(100.0, joy / max(1.0, float(pm.get("joy", 80) or 80)) * 100)
    badge = None
    try:
        bh = int(p.count_burnout_hangry())
    except Exception:
        bh = 0
    tracks = len(getattr(p, "completed_tracks", []) or [])
    need_tracks = int(pm.get("min_tracks", 0) or 0)
    need_tier = int(pm.get("min_tier", 0) or 0)
    if tracks < need_tracks or bh > int(pm.get("max_burnout_hangry", 0) or 0) or int(getattr(p, "tier", 1)) < need_tier:
        pmp = min(pmp, 99.0)               # 0.7.7 (Tally GEM-188): never 100% while a hard gate is open
        _rl80 = RL.on()
        if tracks < need_tracks and _rl80 is not None and _rl80.is_on("polymath_marks"):
            pmp = min(pmp, float(_rl80.m["polymath_marks"]["at_most"][min(tracks, 3)]))      # 0.8.0 (Gandor): "95%" with no track done was a promise nobody could keep
        badge = (f"TRACKS {tracks}/{need_tracks}" if tracks < need_tracks else
                 ("CLEAR BURNOUT" if bh > int(pm.get("max_burnout_hangry", 0) or 0) else f"TIER {need_tier}"))
    out["polymath"] = {"pct": pmp, "badge": badge, "closed": False}
    # 5. Market Singularity
    ms = wc.get("market_singularity") or {}
    nw_req = float(ms.get("net_worth", 19500) or 19500)
    try:
        nw = float(p.net_worth(prices, deeds_by_id))
    except Exception:
        nw = float(m.get("net_worth", 0) or 0)
    _tks = ((data.get("market") or {}).get("tickers") or {})
    held = sum(1 for t, q in (getattr(p, "portfolio", {}) or {}).items() if q > 0)
    msp = 0.70 * min(100.0, max(0.0, nw) / nw_req * 100) + 0.30 * min(100.0, held / 4.0 * 100)
    boom = market_swing >= 10
    gate = ((rules.get("paths") or {}).get("market_singularity") or {}).get("boom_gate") or {}
    if not boom:
        msp = min(msp, float(gate.get("cap_when_not_boom", 95)))
    boom_badge = gate.get("badge_when_boom", "BOOM LIVE")
    if boom:
        _rl94 = RL.on()
        if _rl94 is not None and hasattr(_rl94, "mends_094") and _rl94.mends_094():
            _mode94 = ((data.get("meta") or {}).get("mode_id")) or getattr(_rl94, "mode", "standard_36")
            if _mode94 != "endless" and not (data.get("meta") or {}).get("endless"):
                _gp94 = sys.modules.get("grindline_play")
                _g94 = getattr(_gp94, "G076", None) if _gp94 is not None else None
                _mww = int((getattr(_g94, "min_win_week", None) or {}).get(_mode94) or 0)
                if not _mww and _rl94.is_on("win_hold"):
                    _wh = _rl94.m["win_hold"]
                    _mww = int(_rl94.by_mode(_wh[_wh.get("use") or "first_week_a_win_counts"]))
                _rwait = int(_rl94.rival_must_wait(p, week) or 0) if hasattr(_rl94, "rival_must_wait") else 0
                _first_wk = max(_mww, _rwait)
                if _first_wk and int(week) < _first_wk:
                    boom_badge = f"{boom_badge} (counts from week {_first_wk})"
    out["market_singularity"] = {"pct": msp, "badge": boom_badge if boom
                                 else gate.get("badge_when_not_boom", "WAIT: BOOM"), "closed": False}
    for v in out.values():
        v["pct"] = int(round(max(0.0, min(100.0, v["pct"]))))
    order = list(rules.get("tie_break") or ["active_chase_path"] + list(WIN_IDS))
    open_ids = [k for k in WIN_IDS if not out[k]["closed"]] or list(WIN_IDS)

    def _key(k):
        tb = order.index(k) if k in order else 99
        return (out[k]["pct"], 1 if (chase and k == chase) else 0, -tb)
    best = max(open_ids, key=_key)
    return {"paths": out, "best": best}


def race_rows(players, data, prices, deeds_by_id, week, market_swing=6, text=None):
    """One row per seat for the standings and the text game: name, label, pct, badge, and all five."""
    text = text if text is not None else (_load(TEXT_FILE).get("race_strip") or {})
    wins = text.get("wins") or {}
    rows = []
    for p in players:
        if getattr(p, "burnout_lost", False):
            continue
        r = race(p, data, prices, deeds_by_id, week, market_swing)
        b = r["best"]
        rows.append({"seat": _short(p), "is_you": _human(p), "best": b,
                     "label": (wins.get(b) or {}).get("label") or WIN_NAMES[b],
                     "pct": r["paths"][b]["pct"], "badge": r["paths"][b]["badge"],
                     "tooltip": _fmt((wins.get(b) or {}).get("tooltip", ""), pct=r["paths"][b]["pct"], target=100,
                                     max_week=(data.get("win_conditions") or {}).get("corner_office", {}).get("max_week", ""),
                                     net_worth=f"${int((data.get('win_conditions') or {}).get('market_singularity', {}).get('net_worth', 0)):,}"),
                     "all": {k: r["paths"][k]["pct"] for k in WIN_IDS},
                     "closed": {k: r["paths"][k]["closed"] for k in WIN_IDS}})
    rows.sort(key=lambda x: x["pct"], reverse=True)
    return rows


# ======================================================================================================== grudges
class Grudges:
    """Clock GEM-185 section 1. One grudge per rival at a time; humans never get forced targeting."""

    def __init__(self, game, rules, text):
        self.g = game
        self.r = rules
        self.t = text
        self.hold = {}          # id(rival) -> {"target": seat, "since": week, "why": card}
        self.cool = {}          # (id(rival), id(target)) -> week the pair may grudge again
        self.human_last = {}    # id(human) -> seat that last hit them (Ticker only)
        self.log = []

    def _line(self, key, **kw):
        pool = self.t.get(key) or []
        return _fmt(self.g.vrng.choice(pool), **kw) if pool else ""

    def _caption(self, rival, **kw):
        caps = self.t.get("rival_captions") or {}
        pool = caps.get(getattr(rival, "name", "")) or caps.get("generic") or []
        return _fmt(self.g.vrng.choice(pool), rival=_short(rival), **kw) if pool else ""

    def holder_count(self, target):
        return sum(1 for h in self.hold.values() if h["target"] is target)

    def grudge_of(self, rival):
        h = self.hold.get(id(rival))
        return h["target"] if h else None

    def on_hit(self, src, t, why, week, kind="card"):
        """src hit t (an aimed steal/sabotage/move card, a bump, or a lot bought from under them)."""
        if src is None or t is None or src is t:
            return
        # 1) did src just pay back its own grudge?
        h = self.hold.get(id(src))
        if h and h["target"] is t:
            self.hold.pop(id(src), None)
            self.cool[(id(src), id(t))] = week + int((self.r.get("caps") or {}).get("same_pair_cooldown_weeks", 8))
            ln = self._line("ticker_acts_on_grudge", rival=_short(src), target=_short(t), card=why)
            self.g.ticker(ln)
            cap = self._caption(src, target=("you" if _human(t) else _short(t)), card=why)
            if cap:
                self.g.ticker(f"{_short(src)}: \"{cap}\"")
            self.log.append((week, "payback", _short(src), _short(t)))
            return
        # 2) a human hitting back the seat that last hit them: Ticker only
        if _human(src) and self.human_last.get(id(src)) is t:
            self.human_last.pop(id(src), None)
            self.g.ticker(f"Roz Tuttle: Payback, Crosstown style. You answered {_short(t)} with {why}.")
        if _human(t):
            if self.r.get("human_grudges_ticker_only", True):
                self.human_last[id(t)] = src
            return
        # 3) the rival t takes a grudge against src
        caps = self.r.get("caps") or {}
        if self.cool.get((id(t), id(src)), 0) > week:
            return
        if self.holder_count(src) >= int(caps.get("max_rivals_grudging_same_target", 2)) and self.grudge_of(t) is not src:
            return
        old = self.hold.get(id(t))
        if old and not caps.get("new_grudge_overwrites_existing", True):
            return
        self.hold[id(t)] = {"target": src, "since": week, "why": why}
        self.g.ticker(self._line("ticker_takes_grudge", rival=_short(t), target=_short(src), card=why))
        self.log.append((week, "takes", _short(t), _short(src)))

    def week_open(self, week):
        import grindline_city091 as CI
        dur = int(self.r.get("duration_weeks", 4)) - (CI.on().grudge_weeks() if CI.on() is not None else 0)      # 0.9.1: the Year of the Arts & Press
        for rid, h in list(self.hold.items()):
            if week - h["since"] >= dur:
                riv = next((q for q in (self.g.players or []) if id(q) == rid), None)
                self.hold.pop(rid, None)
                if riv is not None:
                    self.cool[(rid, id(h["target"]))] = week + int((self.r.get("caps") or {}).get("same_pair_cooldown_weeks", 8))
                    self.g.ticker(self._line("ticker_lets_go_grudge", rival=_short(riv), target=_short(h["target"]),
                                             weeks=dur))
                    self.log.append((week, "lets_go", _short(riv), _short(h["target"])))

    def allowed_on(self, rival, target):
        tb = self.r.get("targeting_bias") or {}
        if (_human(target) or getattr(target, "person", False)) and tb.get("never_target_human_on_story", True) and self.g.diff in ("story", "easy"):
            return False
        return True

    def weight(self, rival, target):
        if self.grudge_of(rival) is target and self.allowed_on(rival, target):
            return float((self.r.get("targeting_bias") or {}).get("aimed_card_weight_mult", 2.0))
        return 1.0

    def wants_bump(self, rival, target):
        tb = self.r.get("targeting_bias") or {}
        return bool(tb.get("prefer_bump_grudge_target", True)) and self.grudge_of(rival) is target \
            and self.allowed_on(rival, target)

    def badge(self, p):
        """For the standings: whom this rival holds a grudge against (or None)."""
        t = self.grudge_of(p)
        return _short(t) if t is not None else None


# ======================================================================================================== role decks
class Roles:
    """Clock GEM-58 design with GEM-77's locked Experience rates and card fixes, GEM-185 (tech_r03/r05, default on)."""

    def __init__(self, game, doc, text):
        self.g = game
        self.doc = doc
        self.t = text or {}
        meta = doc.get("meta") or {}
        self.max_cards = int(meta.get("max_role_cards", 6))
        xr = dict(meta.get("experience_rules") or {})
        xr.update(meta.get("experience_rules_gem77") or {})
        self.xr = xr
        self.cards = {}
        for c in doc.get("cards") or []:
            self.cards.setdefault(c["role_path"], []).append(c)
        for k in self.cards:
            self.cards[k].sort(key=lambda c: c["slot"])
        self.st = {}

    def S(self, p):
        if id(p) not in self.st:
            self.st[id(p)] = {"exp": 0, "week": 0, "shift_x": 0, "role_x": 0, "seen": set(), "owned": [],
                              "path": getattr(p, "path_id", None), "once": {}, "shift_bonus": (0, 0), "log": []}
        return self.st[id(p)]

    def exp(self, p):
        return int(self.S(p)["exp"])

    def add_exp(self, p, n, why=""):
        s = self.S(p)
        s["exp"] = max(0, min(100, s["exp"] + int(n)))

    def _week_reset(self, p, week):
        s = self.S(p)
        if s["week"] != week:
            s["week"], s["shift_x"], s["role_x"] = week, 0, 0

    def interview_bonus(self, p):
        return int(self.xr.get("passive_interview_bonus_at_exp_50", 1)) if self.exp(p) >= 50 else 0

    # ---- unlocks
    def unlocked(self, p, week):
        s = self.S(p)
        out = []
        for c in self.cards.get(getattr(p, "path_id", ""), []):
            u = c.get("unlock") or {}
            if int(getattr(p, "tier", 1)) >= int(u.get("tier", 1)) and self.exp(p) >= int(u.get("exp", 0)) \
                    and int(getattr(p, "credentials", 0)) >= int(u.get("cred", 0)) and week >= int(u.get("min_week", 1)):
                out.append(c)
        return out

    def next_locked(self, p, week):
        have = {c["id"] for c in self.unlocked(p, week)}
        for c in self.cards.get(getattr(p, "path_id", ""), []):
            if c["id"] not in have:
                return c
        return None

    def engine_card(self, c):
        """The role card as the deck engine plays it: a perk with hours, cash, Clout, Joy, Credentials, shred."""
        e = c.get("effect") or {}
        out = {"id": c["id"], "name": c["name"], "type": "perk", "rarity": "role", "act": 1, "role": True,
               "role_path": c["role_path"], "slot": c["slot"], "band": c["band"], "role_type": c.get("type"),
               "hours": int(c.get("cost_h", 0)), "text": c.get("effect_line", ""), "flavor": c.get("flavor", ""),
               "role_effect": copy.deepcopy(e)}
        for k in ("cash", "clout", "joy", "cred", "draw"):
            if e.get(k):
                out[k] = e[k]
        sh = int(e.get("shred_clutter", 0)) + int(e.get("shred_burnout", 0))
        if sh:
            out["shred"] = sh
        if c.get("cost_cash"):
            out["cash"] = out.get("cash", 0) - int(c["cost_cash"])
            out["role_cash_cost"] = int(c["cost_cash"])          # 0.7.7: you need this much in hand to play it
        if e.get("add_burnout"):
            out["burnout_cost"] = int(e["add_burnout"])
        bh = int(e.get("regular_hours_week", 0)) + abs(int(e.get("next_study_h_delta", 0))) \
            + abs(int(e.get("next_shift_h_delta", 0))) + abs(int(e.get("next_card_h_delta", 0)))
        if bh:
            out["bonus_hours"] = bh
        if any(e.get(k) for k in ("ignore_ot_burnout_h", "free_ot_burnout_h", "zero_ot_burnout_week", "no_ot_burnout_if_ot")):
            out["no_ot_burnout"] = True
        if e.get("retire_plain_card"):
            out["retire"] = int(e["retire_plain_card"])
        if e.get("interview_bonus_week"):
            out["interview_bonus"] = int(e["interview_bonus_week"])
        if e.get("block_aimed"):
            # 0h Reactions play as counters: held in hand and answered when something is aimed at you
            out.update({"type": "rival", "aim": "counter", "counter": "cancel", "hours": 0, "role_counter": True})
            for k in ("cash", "clout", "joy"):
                out.pop(k, None)
        return out

    def owned_ids(self, p):
        return [c.get("id") for c in p.deck + p.discard + p.hand if c.get("role")]

    def week_close(self, p, week, players):
        """Sunday: +2 Experience for a week worked, then the Role Draft if anything new opened."""
        if getattr(p, "burnout_lost", False):
            return
        self._week_reset(p, week)
        s = self.S(p)
        if s["path"] != getattr(p, "path_id", None):          # career pivot: half the experience carries over
            pct = int(self.xr.get("path_change_carryover_pct", 50))
            s["exp"] = s["exp"] * pct // 100
            s["path"] = getattr(p, "path_id", None)
            s["seen"] = set()
        if int(getattr(p, "fired_week", -1) or -1) != week:
            self.add_exp(p, int(self.xr.get("week_worked", 2)))
        avail = self.unlocked(p, week)
        new = [c for c in avail if c["id"] not in s["seen"]]
        if not new:
            return
        for c in new:
            s["seen"].add(c["id"])
        own = set(self.owned_ids(p))
        offer = [c for c in avail if c["id"] not in own]
        offer.sort(key=lambda c: (c["band"], c["slot"]), reverse=True)
        offer = offer[:3]
        if offer:
            self.draft(p, offer, week)

    def draft(self, p, offer, week):
        g = self.g
        live = _human(p) and not g.auto
        rt = self.t
        role = getattr(p, "path", {}).get("name", getattr(p, "path_id", "")) if isinstance(getattr(p, "path", None), dict) else getattr(p, "path_id", "")
        held = [c for c in p.deck + p.discard + p.hand if c.get("role")]
        out, pick = None, None
        while live:                              # 0.7.18 (Dexter): from the retire window you can come back here
            opts = [{"key": str(i), "label": c["name"], "cost": f"{c.get('cost_h', 0)}h",
                     "effect": re.sub(r"^\d+h\.\s*", "", str(c.get("effect_line", ""))), "detail": c.get("flavor", ""),
                     "button_label": f"{c['name']} [{c['band']}] · {c.get('effect_line', '')}",
                     "disabled": False, "disabled_reason": None, "card_id": c["id"], "category": "role"}
                    for i, c in enumerate(offer, 1)]
            opts.append({"key": "s", "label": "Stay lean", "cost": "", "effect": "+$40 and +2 Joy instead", "category": "action",
                         "button_label": "Stay lean · +$40, +2 Joy", "disabled": False, "disabled_reason": None})
            g.say("")
            g.say(f" ROLE DRAFT  New {role} cards are open (Experience {self.exp(p)}/100). Keep one, or stay lean.")
            for o in opts:
                g.say(f"   {o['key']}. {o['button_label']}")
            a = g.menu({"id": "role_draft", "title": "Role Draft" if getattr(_gp(), "R17", None) is None else "A new card for your job",
                        "subtitle": _fmt(rt.get("unlock_toast_multi", "New {role} cards unlocked ({count})."),
                                         role=role, count=len(offer)) + " Keep one, or stay lean for +$40 and +2 Joy.",
                        "input_mode": "buttons", "options": opts}, " Keep which? ")
            if a.isdigit() and 1 <= int(a) <= len(offer):
                pick = offer[int(a) - 1]
            elif a in ("s", "lean"):
                pick = None
            else:
                pick = offer[0]
            if pick is None or len(held) < self.max_cards:
                break
            out = self._choose_retire(p, held, True, pick)
            if out is not None:
                break
        if not live:
            pick = offer[0]                      # bots take their highest unlocked band
        if pick is None:
            p.cash += 40
            RL.over(p, joy=2)
            p.bonus_joy = min(25, p.bonus_joy + 2)
            if live:
                g.say("   You stay lean: +$40, +2 Joy.")
            return
        if len(held) >= self.max_cards:
            out = out or self._choose_retire(p, held, live, pick)
            for pile in (p.discard, p.deck, p.hand):
                if out in pile:
                    pile.remove(out)
                    break
        p.add_card_to_deck(self.engine_card(pick))
        line = _fmt(rt.get("unlock_toast", "New {role} card unlocked: {card}."), role=role, card=pick["name"])
        self.S(p)["log"].append((week, pick["id"]))
        if live:
            g.say("   " + line)
        gp = _gp()
        if gp and hasattr(gp, "record_event"):
            try:
                gp.record_event(p, {"type": "card", "act": "role_draft", "card_id": pick["id"], "name": pick["name"],
                                    "cost_hours": 0, "cost_cash": 0, "cost": "", "effect_text": "into the deck",
                                    "caption": f"{_short(p)} drafted {pick['name']} ({role})."})
            except Exception:
                pass

    def _choose_retire(self, p, held, live, new=None):
        """The card that goes, or None when the player goes back to choose again. new: the card room is made for."""
        held = sorted(held, key=lambda c: (c.get("band", "B1"), c.get("slot", "R01")))
        if not live:
            return held[0]
        opts = [{"key": str(i), "label": c["name"], "cost": c.get("band", ""), "effect": c.get("text", ""),
                 "button_label": f"Retire {c['name']} [{c.get('band', '')}]", "disabled": False, "disabled_reason": None, "card_id": str(c.get("id") or "")}
                for i, c in enumerate(held, 1)]
        if new:
            opts.append({"key": "b", "label": "Go back", "cost": "", "effect": "", "button_label": "Go back and choose again",
                         "disabled": False, "disabled_reason": None, "category": "leave"})
        a = self.g.menu({"id": "role_retire", "new_card": {"id": new["id"], "name": new["name"], "effect": new.get("effect_line", "")} if new else None, "title": "Make Room for a Card",
                         "subtitle": (f"{new['name']} is joining your deck. Pick one to let go. " if new else "Pick one to let go. ") + "Your deck has no room for one more card from your job.", "input_mode": "buttons",
                         "options": opts}, " Retire which? ")
        if new and a == "b":
            return None
        return held[int(a) - 1] if a.isdigit() and 1 <= int(a) <= len(held) else held[0]

    # ---- plays
    def after_play(self, p, act, card, ctx):
        """Experience for shifts and role cards, then the role card's own extras."""
        week = int(getattr(self.g, "week", 0) or 0)
        self._week_reset(p, week)
        s = self.S(p)
        if act == "shift" and s["shift_x"] < int(self.xr.get("shift_weekly_cap", 4)):
            n = min(int(self.xr.get("shift_card", 1)), int(self.xr.get("shift_weekly_cap", 4)) - s["shift_x"])
            s["shift_x"] += n
            self.add_exp(p, n)
        if not (isinstance(card, dict) and card.get("role")):
            return 0
        if s["role_x"] < int(self.xr.get("role_weekly_cap", 2)):
            n = min(int(self.xr.get("role_card", 1)), int(self.xr.get("role_weekly_cap", 2)) - s["role_x"])
            s["role_x"] += n
            self.add_exp(p, n)
        e = card.get("role_effect") or {}
        rng = self.g.rng
        say = self.g.say if (_human(p) and not self.g.auto) else (lambda *a, **k: None)
        if e.get("exp"):
            self.add_exp(p, int(e["exp"]))
        if card.get("role_cash_cost") and not card.get("cash"):
            pass
        if isinstance(e.get("roll_d6"), dict):
            r = RL.roll(p, rng, 6, card.get("name", "Roll"), "Roll your d6. " + str(card.get("text", "")))
            for band, out in e["roll_d6"].items():
                lo, _, hi = band.partition("-")
                if int(lo) <= r <= int(hi or lo):
                    p.cash += int(out.get("cash", 0))
                    RL.over(p, clout=int(out.get("clout", 0)))
                    p.standing = max(0, min(30, p.standing + int(out.get("clout", 0))))
                    say(f"   d6 = {r}: +${int(out.get('cash', 0))}" + (f", +{out['clout']} Clout" if out.get("clout") else "") + ".")
                    _g16 = _gp()                  # r2: the roll was only in the console
                    if _g16 is not None and hasattr(_g16, "tell"):
                        _g16.tell(p, f"{card.get('name', 'Role card')}: you rolled {r}",
                                  [f"+${int(out.get('cash', 0))}" + (f" and +{out['clout']} Clout" if out.get("clout") else "") + "."], menu_id="notice_r2")
                    break
        if e.get("roll_d6_cash_mult"):
            r = RL.roll(p, rng, 6, card.get("name", "Tips"), f"Roll your d6. Tips are ${int(e['roll_d6_cash_mult'])} for each point.")
            p.cash += r * int(e["roll_d6_cash_mult"])
            say(f"   Tips: d6 = {r}, +${r * int(e['roll_d6_cash_mult'])}.")
            _g16 = _gp()
            if _g16 is not None and hasattr(_g16, "tell"):
                _g16.tell(p, f"{card.get('name', 'Role card')}: you rolled {r}", [f"Tips: +${r * int(e['roll_d6_cash_mult'])}."], menu_id="notice_r2")
        if e.get("ctse_dividend_pct"):
            try:
                pv = float(p.portfolio_value(ctx.get("prices") or {}))
            except Exception:
                pv = 0.0
            p.cash += int(min(float(e.get("ctse_dividend_cap", 999999)), pv * float(e["ctse_dividend_pct"]) / 100.0))
        if e.get("cash_per_clout"):
            p.cash += int(min(float(e.get("cash_per_clout_cap", 9999)), float(e["cash_per_clout"]) * p.standing))
        if e.get("clear_all_hangry") or e.get("clear_hangry"):
            n = 99 if e.get("clear_all_hangry") else int(e.get("clear_hangry", 1))
            for pile in (p.hand, p.discard, p.deck):
                i = 0
                while i < len(pile) and n > 0:
                    if pile[i].get("id") == "hangry":
                        pile.pop(i)
                        n -= 1
                    else:
                        i += 1
        if e.get("rival_leader_clout"):
            others = [q for q in (self.g.players or []) if q is not p and not getattr(q, "burnout_lost", False)]
            _gp18 = sys.modules.get("grindline_play")
            if not _human(p) and hasattr(_gp18, "finishing") and _gp18.finishing():
                others = [q for q in others if not _human(q)]
            if others:
                lead = max(others, key=lambda q: q.standing)
                lead.standing = max(0, lead.standing + int(e["rival_leader_clout"]))
        if e.get("shift_pay_bonus_week"):
            s["shift_bonus"] = (week, int(e["shift_pay_bonus_week"]))
        for k, v in (("upkeep_discount_week", 1), ("next_food_or_shop_discount", 1), ("next_deed_or_gear_discount", 1)):
            if e.get(k):
                p.cash += int(e[k])                       # paid as a credit straight away
        if e.get("strip_bargain_flaw_or_cash"):
            if not getattr(p, "ignore_flaws_unlocked", False) and any(g.get("bargain") for g in getattr(p, "gear", {}).values()):
                p.ignore_flaws_unlocked = True
            else:
                p.cash += int(e["strip_bargain_flaw_or_cash"])
        if e.get("ctse_buy_discount_pct"):
            prices = ctx.get("prices") or {}
            if prices:
                _tks = ((ctx.get("data") or {}).get("market") or {}).get("tickers") or {}
                tk = min((k for k in prices if _tks.get(k, {}).get("kind") != "fund"), key=lambda k: prices[k])
                price = prices[tk] * (1 - float(e["ctse_buy_discount_pct"]) / 100.0)
                if p.cash >= price:
                    p.cash -= price
                    p.portfolio[tk] = p.portfolio.get(tk, 0) + int(e.get("ctse_buy_count", 1))
        if e.get("zero_debt_interest_week") and float(getattr(p, "debt", 0) or 0) > 0:
            p.cash += int(min(float(p.debt), 100.0))          # this month's debt payment, covered
        # 0.7.7: the three hooks 0.7.6 left unwired (fin_r11, ent_r07, hlth_r13)
        if e.get("shield_ctse_drops_week"):
            s["shield"] = week
            pay = self.g.ctse_shield_payout(p, ctx.get("prices") or {})
            if pay > 0:
                p.cash += pay
                say(f"   The collar pays out: +${pay} for this week's drops on your CTSE shares.")
        if e.get("immune_firing_layoff_week"):
            s["nofire"] = week
        if e.get("immune_clutter_penalties_week"):
            s["noclutter"] = week
        return 0

    def flag(self, p, key):
        """True while a role card's this-week protection is on for this seat."""
        return self.S(p).get(key) == int(getattr(self.g, "week", -1) or -1)

    def shift_bonus(self, p, week):
        wk, n = self.S(p)["shift_bonus"]
        return n if wk == week else 0


# ======================================================================================================== the game layer
class Game076:
    def __init__(self, gp, here=None, seed=1, diff="thick", auto=False, say=print, ask=input,
                 family=False, roles=True, grudges=True):
        self.gp = gp
        self.here = here or HERE
        self.rules = _load(RULES_FILE, self.here)
        self.text = _load(TEXT_FILE, self.here)
        self.diff = diff or "thick"
        self.auto = bool(auto)
        self.say, self.ask = say, ask
        self.rng = random.Random(int(seed) * 1103 + 76)
        self.vrng = random.Random(int(seed) * 67 + 19)
        self.family = bool(family)
        self.fam = self.rules.get("family_table") or {}
        self.week = 0
        self.players = []
        self.ticker_lines = []
        gr = self.rules.get("grudges") or {}
        self.grudges = Grudges(self, gr, self.text.get("grudges") or {}) \
            if (grudges and gr.get("enabled", True) and not (self.family and not self.fam.get("grudges_enabled", False))) else None
        rd = _load(ROLES_FILE, self.here)
        self.roles = Roles(self, rd, self.text.get("role_decks")) if (roles and rd.get("cards")) else None
        self.sabbatical = {}      # id(seat) -> week of a Family Table sabbatical
        self.clinic_stay = {}     # 0.7.11 (Gandor fix 2): id(seat) -> last week of a two-week Clinic Stay
        self.iron_grind = False   # 0.7.11: opt-in on Master; only then does the Clinic end a season
        self.clinic_log = []
        self.last_close = {}      # CTSE prices at last Sunday's close (fin_r11's shield)
        self.balance = _load(BALANCE_FILE, self.here)
        self.balance078 = _load(BALANCE_078, self.here) or {}
        self.dmod = dict(((self.balance.get("difficulty_modifiers") or {}).get(self.diff)) or {})
        self.dmod.update((self.balance078.get("difficulty_modifiers") or {}).get(self.diff) or {})   # 0.7.13 Clock
        self.endless = None       # set by install() in Endless mode

    # ---- plumbing
    def ticker(self, line):
        if not line:
            return
        dk = getattr(self.gp, "DECK", None)
        if dk is not None:
            dk.ticker.append(line)
        else:
            self.ticker_lines.append(line)

    def menu(self, menu, prompt):
        gp = self.gp
        if gp and hasattr(gp, "set_menu"):
            gp.set_menu(menu)
        try:
            try:
                a = self.ask(prompt)
            except EOFError:
                a = ""
            return str(a or "").strip().lower()
        finally:
            if gp and hasattr(gp, "set_menu"):
                gp.set_menu(None)

    # ---- quick win 3: the game doesn't buy for a human seat
    def human_buys_own(self, p):
        return _human(p) and not (self.gp.PLAY.get("auto") if self.gp else False)

    # ---- season hooks
    def week_open(self, week, players):
        self.week = week
        self.players = list(players)
        if self.grudges is not None:
            self.grudges.week_open(week)

    def week_close(self, week, players, ctx):
        self.week = week
        if self.roles is not None:
            for p in players:
                self.roles.week_close(p, week, players)
        self.sunday_clinic(players, week)
        ctx = ctx or {}
        if self.endless and ctx.get("prices") is not None:
            self.endless_tax(players, week, ctx["prices"], ctx.get("deeds_by_id") or {})
        if ctx.get("prices") is not None:
            self.last_close = dict(ctx["prices"])

    def interview_bonus(self, p):
        n = self.roles.interview_bonus(p) if self.roles is not None else 0
        if _human(p):
            n += int(self.dmod.get("human_interview_bonus", 0) or 0)     # 0.7.7 difficulty promise (GEM-182)
        return n

    def on_promo(self, p):
        if self.roles is not None:
            self.roles.add_exp(p, int(self.roles.xr.get("promotion_pass", 5)))

    def after_play(self, p, act, card, ctx):
        if self.roles is not None:
            self.roles.after_play(p, act, card, ctx or {})

    def shift_bonus(self, p, pay=0):
        n = self.roles.shift_bonus(p, self.week) if self.roles is not None else 0
        mult = float(self.dmod.get("rival_shift_mult", 1.0) or 1.0)   # 0.7.7 Clock GEM-182 difficulty promise
        if not _human(p):                                                # 0.7.12 Clock GEM-207: Tanner eases off
            for rid, rt in (getattr(self, "rival_tune", None) or {}).items():
                if rid.split("_")[0] in str(getattr(p, "name", "")).lower():
                    mult *= float(rt.get("shift_efficiency_mult", 1.0) or 1.0)
        if mult != 1.0 and not _human(p) and pay:
            n += int(round(pay * (mult - 1.0)))
        return n

    # ---- 0.7.7: the three role-card protections
    def ctse_shield_payout(self, p, prices):
        """fin_r11: pay back this week's drops on the seat's CTSE shares (price now vs last Sunday's close)."""
        base = self.last_close or {}
        pay = 0.0
        for tk, n in (getattr(p, "portfolio", {}) or {}).items():
            if n > 0 and tk in base and tk in prices and prices[tk] < base[tk]:
                pay += (base[tk] - prices[tk]) * n
        return int(min(pay, float((self.rules.get("role_hooks_077") or {}).get("ctse_shield_cap", 600))))

    def no_layoff(self, p, out, orig, *a, **k):
        """ent_r07: this week, layoff and firing headlines can't take anything from you (their good parts stay)."""
        news = getattr(self.gp, "NEWS", None)
        active = list(getattr(news, "active", []) or [])
        bad = [en for en in active if any(w in str(en["item"].get("id", "")) for w in ("layoff", "fire", "furlough"))]
        if not bad:
            return out
        k2 = dict(k)
        k2["entries"] = [en for en in active if en not in bad]
        base = orig(p, *a, **k2)
        for key, v in list(out.items()):
            if isinstance(v, (int, float)) and not isinstance(v, bool) and key not in ("tuition_mult", "deed_income_mult"):
                b = base.get(key) or 0
                if v - b < 0:
                    out[key] = b             # drop the layoff's losses, keep the rest of the week
        if _human(p) and not self.auto:
            self.say("   Your own badge holds: the layoff news doesn't touch you this week.")
        return out

    def clutter_immune(self, p):
        """hlth_r13: no clutter penalties for this seat this week (Joy loss, the Burnout Clinic)."""
        return self.roles is not None and self.roles.flag(p, "noclutter")

    # ---- 0.7.7: Clock's GEM-182 difficulty promise and Endless wealth drag
    def food_delta(self, p):
        return float(self.dmod.get("weekly_food_cost_delta", 0) or 0) if _human(p) else 0.0

    def endless_tax(self, players, week, prices, deeds_by_id):
        tax = self.endless or {}
        if not tax.get("enabled") or week <= int(tax.get("start_week", 37)):
            return
        b1, p1 = float(tax.get("bracket_1_nw", 40000)), float(tax.get("bracket_1_weekly_pct", 0.015))
        b2, p2 = float(tax.get("bracket_2_nw", 100000)), float(tax.get("bracket_2_weekly_pct", 0.025))
        for p in players:
            if getattr(p, "burnout_lost", False):
                continue
            try:
                nw = float(p.net_worth(prices, deeds_by_id))
            except Exception:
                continue
            owe = max(0.0, min(nw, b2) - b1) * p1 + max(0.0, nw - b2) * p2
            owe = int(round(min(owe, max(0.0, p.cash))))
            if owe > 0:
                p.cash -= owe
                if _human(p) and not self.auto:
                    self.say(f"   Crosstown's wealth assessment: -${owe:,} (Year 2 and on, on net worth over ${int(b1):,}).")

    # ---- grudges: hooks the deck and the squares call
    def on_hit(self, src, t, why, kind="card"):
        if self.grudges is not None:
            self.grudges.on_hit(src, t, why, self.week, kind)

    def target_weight(self, rival, target):
        return self.grudges.weight(rival, target) if self.grudges is not None else 1.0

    def wants_bump(self, rival, target):
        return self.grudges.wants_bump(rival, target) if self.grudges is not None else False

    # ---- GRL-10 lever 1: the Burnout Clinic (Clock GEM-185)
    def _lever1(self):
        return (self.rules.get("grl10_watch_list") or {}).get("lever_1_burnout_clinic") or {}

    def monday_clinic(self, p, week):
        """Monday hand: 5+ clutter cards in the hand sends you to the Clinic. Returns 'lost', 'sabbatical' or None."""
        n = sum(1 for c in p.hand if c.get("type") == "clutter")
        if n < int(self._lever1().get("monday_hand_clutter_trigger", 5)) or self.clutter_immune(p):
            return None
        return self._clinic(p, week, "monday")

    def sunday_clinic(self, players, week):
        thr = (self._lever1().get("sunday_untreated_burnout_hangry_threshold") or {}).get(self.diff)
        if not thr:
            return
        for p in players:
            if getattr(p, "burnout_lost", False) or self.clutter_immune(p):
                continue
            if self.in_clinic(p, week + 1):
                continue
            if p.count_burnout_hangry() >= int(thr):
                res = self._clinic(p, week + 1, "sunday")
                gp = self.gp
                if res == "lost" and gp and hasattr(gp, "record_event"):
                    gp.record_event(p, {"type": "bankrupt", "kind": "burnout_lost",
                                        "caption": f"{_short(p)} burned out completely and checked into the Clinic."})
                elif res == "clinic" and gp and hasattr(gp, "record_event"):
                    gp.record_event(p, {"type": "event", "kind": "clinic_stay", "caption": self.clinic_caption(p)})

    def _clinic(self, p, week, when):
        story_sab = self.dmod.get("burnout_clinic_mode") == "sabbatical"     # 0.7.7 Clock GEM-182: Story never ends a season here
        if (self.family and not self.fam.get("burnout_clinic_hard_loss", False)) or story_sab:
            rep = self.fam.get("burnout_clinic_replacement") or {}
            self.sabbatical[id(p)] = week
            for pile in (p.hand, p.discard, p.deck):
                pile[:] = [c for c in pile if c.get("id") != "burnout"] if rep.get("shred_all_burnout", True) else pile
            self.clinic_log.append((week, _short(p), "sabbatical", when))
            self.ticker(f"{_short(p)} took a Mandatory Sabbatical: one quiet week, no fee, and every Burnout card shredded.")
            return "sabbatical"
        _fin18 = _human(p) and hasattr(self.gp, "finishing") and self.gp.finishing()      # 0.7.18: Burnout can't end these weeks
        if not self.iron_grind or _fin18:
            # 0.7.11, Gandor fix 2 (Clock GEM-217 approved): a two-week Clinic Stay instead of losing the seat.
            # Skip two weeks, pay 15% of cash, lose 5 Clout, every Burnout card cleared. The people in your life visit.
            cs = (self.rules.get("clinic_stay") or {}) if isinstance(getattr(self, "rules", None), dict) else {}
            weeks = int(cs.get("weeks", 2))
            import grindline_skills080 as SK
            sk = SK.of(p)
            if sk is not None:
                weeks = sk.clinic_weeks(p, weeks, self.family)          # Fast Recovery
            p.clinic_weeks = weeks
            self.clinic_stay[id(p)] = int(week) + weeks - 1
            fee = int(round(max(0.0, float(p.cash)) * float(cs.get("cash_pct", 0.15))))
            if sk is not None:
                fee = sk.clinic_bill(p, fee)
            p.cash -= fee
            if sk is None or not sk.clout_safe(p, cs.get("clout", 5)):
                p.standing = max(0, int(getattr(p, "standing", 0)) - int(cs.get("clout", 5)))
            for pile in (p.hand, p.discard, p.deck):
                pile[:] = [c for c in pile if c.get("id") not in ("burnout", "hangry")]
            p.clinic_fee = fee
            self.clinic_log.append((week, _short(p), "clinic", when))
            self.ticker(self.clinic_caption(p))
            if _fin18:
                self.gp.R17.get("finish").worn_out(p)
            return "clinic"
        p.burnout_lost = True
        self.clinic_log.append((week, _short(p), "lost", when))
        return "lost"

    def in_clinic(self, p, week):
        return int(self.clinic_stay.get(id(p), -1)) >= int(week)

    def clinic_caption(self, p):
        return (f"{_short(p)} checked into the Crosstown Clinic for a {'two' if getattr(p, 'clinic_weeks', 2) == 2 else 'one'}-week stay: {int(getattr(p, 'clinic_fee', 0)):,} "
                f"dollars and 5 Clout, every Burnout card cleared. Family and friends came by with soup.")

    # ---- Family Table
    def family_deck(self, deck):
        """Take the sabotage, steal, counter, harsh pay and aimed movement cards out of every pool."""
        off = set(self.fam.get("interaction_cards_off") or []) | set(self.fam.get("movement_cards_off") or [])
        for pools in (deck.rivalp, deck.movep):
            for r in list(pools):
                pools[r] = [c for c in pools[r] if c.get("id") not in off]
        deck.D = dict(deck.D, interaction=[c for c in deck.D.get("interaction", []) if c.get("id") not in off],
                      movement=[c for c in deck.D.get("movement", []) if c.get("id") not in off])

    def family_squares(self, squares):
        squares.bump_rule = dict(squares.bump_rule, enabled=bool(self.fam.get("bump_enabled", False)))

    def family_news(self, eff):
        """Cap a Herald week's hour penalty at -1 and halve its cash hits."""
        h = self.fam.get("herald") or {}
        if not isinstance(eff, dict):
            return eff
        cap = int(h.get("max_hour_penalty", -1))
        if (eff.get("hours") or 0) < cap:
            eff["hours"] = cap
        mult = float(h.get("cash_penalty_mult", 0.5))
        if (eff.get("cash") or 0) < 0:
            eff["cash"] = int(eff["cash"] * mult)
        if (eff.get("rent") or 0) > 0:
            eff["rent"] = int(eff["rent"] * mult)
        if (eff.get("joy") or 0) < 0:                 # 0.7.7 (Tally GEM-188): Quill's text says Joy stays steady
            eff["joy"] = 0
        return eff

    # ---- status for the HUD and the stat sheet
    def role_line(self, p, week=None):
        if self.roles is None:
            return ""
        week = week or self.week or 1
        rt = self.roles.t
        role = (getattr(p, "path", {}) or {}).get("name", getattr(p, "path_id", "")) if isinstance(getattr(p, "path", None), dict) else getattr(p, "path_id", "")
        line = _fmt(rt.get("stat_sheet_role_line", "Role: {role} (Tier {tier} · Exp {exp}/100)"),
                    role=role, tier=getattr(p, "tier", 1), exp=self.roles.exp(p))
        nx = self.roles.next_locked(p, week)
        if nx is None:
            return line + "  " + _fmt(rt.get("stat_sheet_all_unlocked", "All {role} career cards unlocked."), role=role)
        return line + "  " + _fmt(rt.get("stat_sheet_next_unlock", "Next {role} unlock: {card} ({gate})."),
                                  role=role, card=nx["name"], gate=(nx.get("unlock") or {}).get("label", ""))


# ======================================================================================================== install
def install(gp, data=None, here=None, seed=1, diff="thick", auto=False, say=print, ask=input, legacy=False,
            family=False, roles=True):
    """Switch 0.7.6 on for a game: called by grindline_play.main and grindline3d after the expansions start."""
    gp.G076 = None
    if legacy:
        return None
    g = Game076(gp, here=here, seed=seed, diff=diff, auto=auto, say=say, ask=ask, family=family, roles=roles)
    gp.G076 = g
    lev = (g.rules.get("grl10_watch_list") or {})
    # GRL-10 lever 2: Corner Office gates (Clock GEM-185)
    co_new = (lev.get("lever_2_sloane_corner_office") or {}).get("corner_office_requirements") or {}
    if co_new and data is not None:
        co = data["win_conditions"]["corner_office"]
        co["clout"] = co_new.get("clout", co.get("clout"))
        co["bankroll"] = co_new.get("bankroll", co.get("bankroll"))
        co["min_joy"] = co_new.get("min_joy", co.get("min_joy"))
        co["min_tier"] = co_new.get("min_tier", co.get("min_tier"))
    apply_balance_077(gp, g, data)
    # GRL-10 levers 3 and 4: the Heart
    hr = getattr(gp, "HEART", None)
    if hr is not None and not family:
        l3 = lev.get("lever_3_heart_closeness_pacing") or {}
        l4 = lev.get("lever_4_dreams_and_endings") or {}
        hr.tune076 = {
            "act_cap": int(l3.get("act_1_2_closeness_cap", 4)),
            "parent_cap": int(l3.get("pr_parent_call_closeness_cap", 2)),
            "parent_joy": int(l3.get("pr_parent_call_after_cap_joy", 2)),
            "ms2_act": 2 if l4.get("dream_milestone_2_gate") else 1,
            "ms3_act": 3 if l4.get("dream_milestone_3_gate") else 1,
            "lwh_sam_only": bool(l4.get("long_way_home_only_for_followed_sam", True)),
            "full_table_min": int(l4.get("full_table_closeness_total_min", 15)),
            "act_fn": (lambda wk: gp.DECK.act(wk)) if getattr(gp, "DECK", None) is not None else (lambda wk: min(4, 1 + (wk - 1) // 6)),
        }
        for cid, v in (l3.get("cast_start") or {}).items():
            if cid in hr.close:
                hr.close[cid] = int(v)
    elif hr is not None and family:
        hr.diff = "story"
    news = getattr(gp, "NEWS", None)
    if news is not None:
        g._wrap_news(news)                  # Family Table's gentle Herald; ent_r07's layoff immunity (0.7.7)
    # Family Table
    if family:
        if getattr(gp, "DECK", None) is not None:
            g.family_deck(gp.DECK)
        if getattr(gp, "SQUARES", None) is not None:
            g.family_squares(gp.SQUARES)
        if getattr(gp, "PROPERTY", None) is not None:
            try:
                gp.PROPERTY.rent_mult_to_human = float(g.fam.get("property_rival_rent_mult_to_human", 0.5))
            except Exception:
                pass
        try:
            gp.PLAY["start_bonus"] = int(gp.PLAY.get("start_bonus", 0) or 0) + int(g.fam.get("starting_cash_bonus", 150))
        except Exception:
            pass
        line = (g.text.get("family_table") or {}).get("welcome_line")
        if line and not auto:
            say(" " + line)
    return g


def apply_balance_077(gp, g, data):
    """0.7.7 (GEM-202): Clock's GEM-182 numbers onto this game's data. Non-legacy games only (install returns early)."""
    bal = g.balance or {}
    if data is None or not bal:
        return
    meta = data.get("meta") or {}
    mode_id = meta.get("mode_id") or ""
    wc = data.get("win_conditions") or {}
    for wid, vals in (bal.get("win_conditions") or {}).items():
        if wid in wc:
            wc[wid].update(vals)
    for path_id, pv in (bal.get("paths") or {}).items():
        path = (data.get("paths") or {}).get(path_id)
        if not path:
            continue
        for k in ("shift_pay", "shift_hours"):
            if pv.get(k):
                path[k][:] = list(pv[k])            # in place: seats already hold this list
        for tier, sv in (pv.get("signature") or {}).items():
            sig = (path.get("signature_cards") or {}).get(tier)
            if sig is not None:
                sig.update(sv)
    loft = (bal.get("loft_buyout_by_mode") or {}).get(mode_id)
    if loft:
        for h in data.get("housing") or []:
            if h.get("id") == "loft":
                h["buyout"] = int(loft)
    b8 = getattr(g, "balance078", None) or {}           # 0.7.12: Clock's GEM-207 numbers win over 0.7.7's
    if b8:
        md = (b8.get("modes") or {}).get(mode_id) or {}     # Clock v2: this file's mode numbers win over grindline_modes.json
        if md.get("bankdiv"):
            gp.TUNE["bankdiv"] = md["bankdiv"]
        if md.get("singularity_nw") and "market_singularity" in wc:
            wc["market_singularity"]["net_worth"] = md["singularity_nw"]
        if md.get("corner_office_max_week") and "corner_office" in wc:
            wc["corner_office"]["max_week"] = md["corner_office_max_week"]
        g.dmod.update(((b8.get("difficulty_modifiers") or {}).get(g.diff)) or {})
        wc.setdefault("four_meter", {})
        for wid, vals in (b8.get("win_conditions") or {}).items():
            if wid in wc:
                v = dict(vals)
                if mode_id == "extended_48" and "min_liquid_after_loft_48w" in v:
                    v["min_liquid_after_loft"] = v["min_liquid_after_loft_48w"]
                wc[wid].update(v)
        for path_id, pv in (b8.get("paths") or {}).items():
            path = (data.get("paths") or {}).get(path_id)
            if path:
                for k in ("shift_pay", "shift_hours"):
                    if pv.get(k):
                        path[k][:] = list(pv[k])
        loft8 = ((b8.get("modes") or {}).get(mode_id) or {}).get("loft_buyout")
        if loft8:
            for h in data.get("housing") or []:
                if h.get("id") == "loft":
                    h["buyout"] = int(loft8)
        g.rival_tune = dict(b8.get("rivals") or {})
        g.min_win_week = dict(((b8.get("win_pacing") or {}).get("hold_it_till_act_4") or {}).get("min_win_week_by_mode") or {})
    if mode_id == "endless":
        en = bal.get("endless") or {}
        g.endless = en.get("wealth_tax") or None
        sysm = sys.modules.get("grindline_062_systems")
        if sysm is not None and en.get("inflation"):
            sysm.INFLATION.update(en["inflation"])
    g.balance_applied = True


def _wrap_news(self, news):
    """Family Table: soften the Herald (Clock: hours capped at -1, cash hits halved; Quill's gentle headlines)."""
    gentle = (self.text.get("family_table") or {}).get("gentle_herald_headlines") or {} if self.family else {}
    try:
        for it in getattr(news, "headlines", []) or []:
            g2 = gentle.get(it.get("id"))
            if g2:
                for k in ("headline", "dek", "roz_ticker_line"):
                    if g2.get(k):
                        it[k] = g2[k]
                if g2.get("tooltip"):              # 0.7.7 (Tally GEM-188): the EFFECT line is gentle too
                    it["tooltip"] = _gentle_tip(g2["tooltip"], it.get("effect") or {}, self.fam.get("herald") or {})
    except Exception:
        pass
    orig = news.eff

    def _eff(p, *a, **k):
        out = orig(p, *a, **k)
        if self.roles is not None and self.roles.flag(p, "nofire"):
            out = self.no_layoff(p, out, orig, *a, **k)
        return self.family_news(out) if self.family else out
    news.eff = _eff


def _gentle_tip(tip, e, h):
    """Fill Quill's gentle tooltip from the headline's numbers after the Family Table caps."""
    cap = int(h.get("max_hour_penalty", -1))
    mult = float(h.get("cash_penalty_mult", 0.5))
    vals = {}
    for k, v in e.items():
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            if k.endswith("_pct_all") or k.endswith("_pct"):
                vals[k] = f"{v * 100:+.0f}%"
            elif k in ("hours_delta", "hours"):
                vals[k] = str(max(int(v), cap))
            elif k == "cash":
                vals[k] = (f"-${int(abs(v) * mult)}" if v < 0 else f"+${int(v)}")
            else:
                vals[k] = str(v)
    try:
        return tip.format(**vals)
    except (KeyError, IndexError, ValueError):
        return re.sub(r"\{[^}]*\}", "", tip).replace("()", "").strip()


Game076._wrap_news = _wrap_news


def is_family(ids):
    return "family_table" in set(ids or [])


class FamilyTable:
    """The Family Table house rule as the expansions list builds it. Its rules live in Game076 (install(family=True));
    this object only marks the game as a Family Table game."""
    id = "family_table"

    def __init__(self, here=None, seed=1, desk=None, squares=None, say=print, ask=input, auto=False, **kw):
        self.here = here

#!/usr/bin/env python3
"""GRINDLINE 0.7.4 game modes (grindline_modes.json): Standard 36 weeks, Extended 48, Endless and the classic 24-week season.
Expansions such as Night Market are ticked separately (grindline_expansions.py). The 3D title screen lists them; apply_mode() sets the engine up for one.

Endless: no final week. A win becomes a milestone (recorded once per player and condition) and the season goes on;
the HUD shows Year/Week and a running score (the four meters added up, 0-400).
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ENDLESS_WEEKS = 9999
_DOC = None
ACTIVE = {"mode": None, "milestones": []}


def load():
    global _DOC
    if _DOC is None:
        try:
            with open(os.path.join(HERE, "grindline_modes.json"), encoding="utf-8") as f:
                _DOC = json.load(f)
        except Exception:
            _DOC = {"default": "classic_24", "modes": [{"id": "classic_24", "label": "Classic Short Season", "weeks": 24,
                                                         "act_len": 6, "sys_mode": "standard", "blurb": ""}]}
    return _DOC


def modes():
    return list(load().get("modes") or [])


def get(mode_id):
    for m in modes():
        if m["id"] == mode_id:
            return m
    return None


def default_id():
    return load().get("default") or modes()[0]["id"]


def weeks(mode):
    w = int((mode or {}).get("weeks") or 0)
    return w if w > 0 else ENDLESS_WEEKS


def is_endless(mode):
    return bool(mode) and int(mode.get("weeks") or 0) <= 0


def menu(selected=None):
    """The title screen's game choice."""
    opts = []
    for i, m in enumerate(modes(), 1):
        opts.append({"key": m["id"], "label": m["label"],
                     "button_label": f"{m['label']} · {m.get('short', '')}".strip(" ·"),
                     "cost": m.get("short", ""), "effect": m.get("blurb", ""), "category": "season",
                     "disabled": False, "primary": m["id"] == (selected or default_id())})
    opts.append({"key": "", "label": "Back", "button_label": "Back", "cost": "", "effect": "", "disabled": False})
    return {"id": "title_mode", "title": "New Game: Season Length", "subtitle": "Pick how long this run of Crosstown lasts. Expansions come next.",
            "input_mode": "buttons", "options": opts}


def act_of(mode, week):
    al = max(1, int((mode or {}).get("act_len") or 6))
    if is_endless(mode):
        return 1 + ((int(week) - 1) // al) % 4
    return min(4, 1 + (int(week) - 1) // al)


def year_week(week):
    """Endless runs count years; a year is the mode's year_len (36 weeks from 0.7.5, Clock GEM-178)."""
    w = max(1, int(week))
    yl = max(1, int(((ACTIVE.get("mode") or {}).get("year_len")) or 24))
    return 1 + (w - 1) // yl, 1 + (w - 1) % yl


def label_week(mode, week):
    if is_endless(mode):
        y, yw = year_week(week)
        return f"Year {y} · Wk {yw}"
    return f"Wk {int(week)}/{weeks(mode)}"


def score(p, data, prices, deeds_by_id):
    try:
        m = p.meters(data, prices, deeds_by_id)
        return int(m.get("bankroll", 0) + m.get("clout", 0) + m.get("credentials", 0) + m.get("joy", 0))
    except Exception:
        return 0


def apply_mode(gp, data, mode_id):
    """Set data/TUNE/modules for this mode. Call after apply_060_rules() and before run_season()."""
    mode = get(mode_id) or get(default_id())
    ACTIVE["mode"] = mode
    ACTIVE["milestones"] = []
    wk = weeks(mode)
    al = max(1, int(mode.get("act_len") or 6))
    meta = data["meta"]
    meta["max_weeks"] = wk
    meta["mode_id"] = mode["id"]
    base_acts = list(meta.get("acts_024") or meta.get("acts") or [])
    meta["acts_024"] = base_acts
    names = {a["act"]: a.get("name", "") for a in base_acts}
    acts = []
    n_acts = 4 if not is_endless(mode) else (ENDLESS_WEEKS // al + 1)
    for k in range(n_acts):
        a_no = (k % 4) + 1
        lo = k * al + 1
        hi = wk if (not is_endless(mode) and a_no == 4) else (k + 1) * al
        acts.append({"act": a_no, "weeks": [lo, hi], "name": names.get(a_no, "")})
    meta["acts"] = acts
    gp.TUNE["bankdiv"] = mode.get("bankdiv", gp.TUNE.get("bankdiv", 130))
    wc = data.get("win_conditions") or {}
    if "market_singularity" in wc:
        wc["market_singularity"]["net_worth"] = mode.get("singularity_nw", wc["market_singularity"].get("net_worth"))
    if "corner_office" in wc:
        wc["corner_office"]["max_week"] = mode.get("corner_office_max_week", wc["corner_office"].get("max_week"))
    if meta.get("rules_060") and mode.get("tier_open_week"):
        meta["rules_060"]["tier_open_week"] = dict(mode["tier_open_week"])
    # act lengths inside the deck and heart modules
    if getattr(gp, "DECK", None) is not None:
        gp.DECK.act = lambda week, _m=mode: act_of(_m, week)
    gh = sys.modules.get("grindline_heart")
    if gh is not None and hasattr(gh, "ACT_WEEKS"):
        gh.ACT_WEEKS.clear()
        for a in acts[:4]:
            gh.ACT_WEEKS[a["act"]] = tuple(a["weeks"])
    if getattr(gp, "SYS062", None) is not None:
        gp.SYS062.season_mode = mode.get("sys_mode", "standard")
    # Endless: wins become milestones, the season never stops
    if is_endless(mode) and not getattr(gp, "_check_win_074", None):
        gp._check_win_074 = gp.check_win

        def _check_win_endless(p, data_, prices, deeds_by_id, week, market_swing, layers, include_legacy=False):
            hit, m = gp._check_win_074(p, data_, prices, deeds_by_id, week, market_swing, layers, include_legacy=False)
            if hit:
                key = (p.name, str(hit))
                if key not in {(a, b) for a, b, _ in ACTIVE["milestones"]}:
                    ACTIVE["milestones"].append((p.name, str(hit), int(week)))
                    try:
                        gp.say(f" MILESTONE  {p.name} reached {hit} in week {week}. Crosstown keeps going.")
                    except Exception:
                        pass
            return None, m

        gp.check_win = _check_win_endless
    elif not is_endless(mode) and getattr(gp, "_check_win_074", None):
        gp.check_win = gp._check_win_074
        gp._check_win_074 = None
    return mode

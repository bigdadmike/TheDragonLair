#!/usr/bin/env python3
"""GRINDLINE 0.7.4 expansions: the player ticks which ones to include when starting a new game (Talisman style).

The list comes from grindline_expansions.json, so later expansions drop in by adding an entry plus their own module
and data file. start() builds each ticked expansion and returns {id: object}; saves record the ticked ids.
"""
from __future__ import annotations

import importlib
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
_DOC = None


def load(here=None):
    global _DOC
    if _DOC is None or here:
        try:
            with open(os.path.join(here or HERE, "grindline_expansions.json"), encoding="utf-8") as f:
                _DOC = json.load(f)
        except Exception:
            _DOC = {"expansions": []}
    return _DOC


def available(here=None):
    out = []
    for e in load(here).get("expansions") or []:
        data = e.get("data")
        if data and not os.path.exists(os.path.join(here or HERE, data)):
            continue                      # its data file is missing from this install: leave it off the list
        out.append(e)
    return sorted(out, key=lambda e: int(e.get("n", 99)))


def get(eid):
    return next((e for e in available() if e["id"] == eid), None)


def defaults():
    return [e["id"] for e in available() if e.get("default_on")]


def parse(text):
    """'nightmarket,foo' -> ['nightmarket'] (unknown ids dropped)."""
    ids = [t.strip().lower() for t in str(text or "").replace(";", ",").split(",") if t.strip()]
    known = {e["id"] for e in available()}
    return [i for i in ids if i in known]


def labels(ids):
    return [(get(i) or {}).get("label", i) for i in (ids or [])]


def menu(selected, season_label=""):
    """The new-game screen's expansion list: one toggle per expansion, then Start."""
    sel = set(selected or [])
    opts = []
    for e in available():
        on = e["id"] in sel
        kind = "House rule" if e.get("kind") == "house_rule" else f"Expansion {e.get('n', '')}"   # 0.7.6: Family Table
        opts.append({"key": "x:" + e["id"], "label": f"{'[x]' if on else '[ ]'}  {e['label']}",
                     "button_label": f"{'[x]' if on else '[ ]'}  {kind}: {e['label']}",
                     "cost": "Included: tap to remove" if on else "Not included: tap to add", "effect": e.get("tagline", ""),
                     "detail": e.get("adds", ""),
                     "checked": on, "toggle": True, "disabled": False, "category": "expansion"})
    n = len([e for e in available() if e["id"] in sel and e.get("kind") != "house_rule"])
    fam = any(e["id"] in sel and e.get("kind") == "house_rule" for e in available())
    opts.append({"key": "go", "label": "Start the game", "button_label": "Start the game", "primary": True,
                 "cost": "", "effect": (f"{season_label} · " if season_label else "")
                 + (f"{n} expansion{'s' if n != 1 else ''}" if n else "base game") + (" · Family Table" if fam else ""),
                 "disabled": False})
    opts.append({"key": "", "label": "Back", "button_label": "Back", "cost": "", "effect": "", "disabled": False})
    return {"id": "title_expansions", "title": "Choose Expansions",
            "subtitle": "Tick the expansions and house rules for this game. You can't change them once it starts.",
            "input_mode": "buttons", "options": opts}


def choose(ask_menu, selected=None, season_label=""):
    """Loop the toggle menu. Returns the ticked ids, or None for Back."""
    sel = list(selected if selected is not None else defaults())
    while True:
        a = str(ask_menu(menu(sel, season_label)) or "").strip()
        if a == "go":
            return [e["id"] for e in available() if e["id"] in sel]
        if a.startswith("x:"):
            eid = a[2:]
            if eid in sel:
                sel.remove(eid)
            elif get(eid):
                sel.append(eid)
            continue
        if a == "":
            return None


def start(ids, here=None, seed=1, desk=None, squares=None, say=print, ask=input, auto=False):
    out = {}
    for eid in ids or []:
        e = get(eid)
        if not e:
            continue
        try:
            mod = importlib.import_module(e["module"])
            cls = getattr(mod, e["class"])
            out[eid] = cls(here=here, seed=seed, desk=desk, squares=squares, say=say, ask=ask, auto=auto)
        except Exception as exc:
            print(f"[grindline] expansion {eid} not started: {exc}")
    return out

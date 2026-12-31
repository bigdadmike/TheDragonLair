#!/usr/bin/env python3
"""GRINDLINE 0.7.5 property: lots on the empty stretches of road that seats buy, improve and rent out.

Everything lives in grindline_property.json (format grindline_lots/1, the GM's values, Clock GEM-178). A text-only file,
grindline_property_text.json (same lot and event ids, plus a "ui" block), is laid over it if present (Quill GEM-179).
No lot, price or event is hard-coded here; the defaults below are only the words used when a file says nothing.

Rules this module carries out (all numbers from the file):
  - First lap locked (Michael's fixed rule): a seat may not buy a lot until it has passed or landed on START once.
  - Each lot sits in a road gap (between [i, i+1]) and fronts one square; landing on that square opens the lot
    after the square's own effect: buy it (unowned), upgrade it (yours), or pay rent (someone else's).
  - Max lots per seat, max level, one buy or upgrade a week, tier / credential gates per district. With
    upgrade_from_window, a seat may also build on a lot it owns from its Properties window (bots: on Sunday).
  - Rent is capped per landing (flat and a share of the payer's cash), halved for the last-place seat, x set bonus
    when the owner holds the whole district, and cut on Easy when a rival charges the human.
  - Sunday: tenants pay the lot's weekly income for its level, then upkeep per level + property tax on value, repairs (their own dice), good-tenant bonuses, and one-time
    tax events. A seat that cannot pay sells its cheapest lot back to the bank.
  - Town events move one value multiplier (fair week up, a wobble down); rent never moves with it.
Its own random stream (seed * 419 + 23), so property never shifts the season's other dice.
"""
from __future__ import annotations

import json
import os
import random
import sys

import grindline_rulings0717 as RL  # 0.7.17 rules fixes; RL.on() is None under older rules
import grindline_skills080 as SK
import grindline_coop089 as CP


def _seasons083():
    import grindline_seasons083 as SE
    return SE.on()

try:
    import grindline_board as _GB
except ImportError:          # pragma: no cover
    _GB = None

FORMAT = "grindline_lots/1"

UI_DEFAULTS = {
    "buy": "Buy for {price}",
    "upgrade": "Build the {level} for {price}",
    "walk_on": "Walk on",
    "sell": "Sell {lot} for {value}",
    "locked": "Opens after your first lap",
    "locked_toast": "{lot} is for sale, but lots open after your first lap.",
    "no_cash": "Not enough cash",
    "gate_tier": "Needs tier {n}",
    "gate_cred": "Needs a degree or license",
    "gate_cred_min": "Needs {n} Credentials",
    "max_lots": "You own {n} lots already (the most anyone can hold)",
    "bought_week": "One property deal a week",
    "max_level": "Fully built",
    "own_lot": "Your {level}. The tenants wave. Or they're shooing a pigeon.",
    "rent": ["{payer} paid {owner} {rent} rent at {lot}."],
    "rent_capped": "(The most a lot can ask of you.)",
    "rent_half": "(half rent, last place)",
    "rent_set": "(whole district: x{mult})",
    "bill_line": "Property: upkeep {upkeep} + tax {tax} on {n} lots.",
    "forced_sale": "The bank sold {lot} for {value} to cover the property bill.",
    "good_week": "Rent this week: +{cash}.",
    "tenant_line": "Tenants paid +{cash}.",
    "bot_buy": ["{owner} bought {lot}."],
    "bot_upgrade": ["{owner} built a {level} on {lot}."],
    "title_window": "Property",
    "title_list": "Your Properties",
    "stretch_title": "For sale on this road",
    "list_empty": "You don't own any property yet.",
}

LEVEL_DEFAULTS = ["Empty lot", "Fixer-upper rental", "Nice place"]


def _gp():
    return sys.modules.get("grindline_play")


def money(v):
    v = int(round(v))
    return f"-${-v:,}" if v < 0 else f"${v:,}"


def load(here):
    """Load grindline_property.json (+ the text overlay) from the game folder. Returns the dict or None."""
    p = os.path.join(here, "grindline_property.json")
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as f:
        doc = json.load(f)
    tp = os.path.join(here, "grindline_property_text.json")
    if os.path.exists(tp):
        try:
            with open(tp, encoding="utf-8") as f:
                over = json.load(f)
            overlay_text(doc, over)
        except (OSError, ValueError, KeyError, TypeError):
            pass
    return doc


def merge_expansions(doc, extra_docs=()):
    """Lots and events an expansion adds (by new id), laid on the base property file. Rules stay the base game's."""
    import copy
    out = copy.deepcopy(doc)
    for ex in extra_docs or ():
        pe = (ex or {}).get("property") or {}
        have = {l["id"] for l in out.get("lots", [])}
        for l in pe.get("lots", []) or []:
            if l.get("id") not in have:
                out.setdefault("lots", []).append(copy.deepcopy(l))
        have_e = {e["id"] for e in out.get("events", [])}
        for e in pe.get("events", []) or []:
            if e.get("id") not in have_e:
                out.setdefault("events", []).append(copy.deepcopy(e))
        for k, v in (pe.get("districts") or {}).items():
            out.setdefault("districts", {}).setdefault(k, v)
    return out


def overlay_text(doc, over):
    """Lay a writer's text over the GM's file, by id. Text only: numbers never come from the text file."""
    lots = {l["id"]: l for l in doc.get("lots", [])}
    for l in over.get("lots", []) or []:
        tgt = lots.get(l.get("id"))
        if tgt is not None and isinstance(l.get("text"), dict):
            t = dict(tgt.get("text") or {})
            t.update({k: v for k, v in l["text"].items() if v})
            tgt["text"] = t
            if l["text"].get("title"):
                tgt["name"] = l["text"]["title"]
    evs = {e["id"]: e for e in doc.get("events", [])}
    for e in over.get("events", []) or []:
        tgt = evs.get(e.get("id"))
        if tgt is not None and isinstance(e.get("text"), dict):
            t = dict(tgt.get("text") or {})
            t.update({k: v for k, v in e["text"].items() if v})
            tgt["text"] = t
    if isinstance(over.get("ui"), dict):
        doc["ui"] = {**(doc.get("ui") or {}), **over["ui"]}


def validate(doc, board=None):
    """Return a list of problems (empty when the file is usable)."""
    bad = []
    if not doc or doc.get("format") != FORMAT:
        bad.append(f"format is not {FORMAT}")
        return bad
    if board is None and _GB is not None:
        board = _GB.BOARD
    rules = doc.get("rules") or {}
    trig = rules.get("trigger", "fronts")
    if trig == "property_square":
        trig = "square"
    maxl = int(rules.get("max_level", 2))
    seen = set()
    fronts = {}
    for l in doc.get("lots", []):
        lid = l.get("id")
        if not lid or lid in seen:
            bad.append(f"lot id missing or repeated: {lid}")
        seen.add(lid)
        if l.get("district") not in (doc.get("districts") or {}):
            bad.append(f"{lid}: district {l.get('district')} not in districts")
        if trig == "square":
            sq = l.get("square")
            if sq is None or (board is not None and int(sq) not in board.pos_of):
                bad.append(f"{lid}: square {sq} is not on the board")
            else:
                fronts.setdefault(int(sq), []).append(lid)
        else:
            b = l.get("between") or []
            if len(b) != 2 or (board is not None and board.step(int(b[0]), 1) != int(b[1])):
                bad.append(f"{lid}: between must be two neighbouring squares")
            fr = l.get("fronts")
            if trig == "fronts":
                if fr is None or int(fr) not in [int(x) for x in b]:
                    bad.append(f"{lid}: fronts must be one of its two squares")
                else:
                    fronts.setdefault(int(fr), []).append(lid)
            elif not 0.0 < float(l.get("along", 0.5)) < 1.0:
                bad.append(f"{lid}: along must be between 0 and 1")
        if len(l.get("upgrade_cost") or []) != maxl:
            bad.append(f"{lid}: needs {maxl} upgrade costs")
        if len(l.get("rent") or []) != maxl + 1:
            bad.append(f"{lid}: needs {maxl + 1} rents")
        if int(l.get("price", 0)) <= 0:
            bad.append(f"{lid}: price must be above 0")
    for fr, ids in fronts.items():
        if len(ids) > 1:
            bad.append(f"square {fr} has more than one lot: {ids}")
    if rules.get("first_lap_locked") is not True:
        bad.append("first_lap_locked must be true (Michael's fixed rule)")
    return bad


class Property:
    def __init__(self, doc, seed=1, say=print, ask=input, auto=False, difficulty="thick", board_size=None, board=None):
        self.doc = doc or {"lots": [], "events": [], "rules": {}}
        self.rules = dict(self.doc.get("rules") or {})
        self.rules["first_lap_locked"] = True          # fixed rule, whatever a file says
        self.lots = list(self.doc.get("lots", []))
        self.by_id = {l["id"]: l for l in self.lots}
        if board is None and _GB is not None:
            board = _GB.BOARD if board_size is None else _GB.Board(size=board_size)
        self.board = board
        board_size = board.size if board is not None else int(board_size or 28)
        self.trigger = str(self.rules.get("trigger", "fronts"))
        if self.trigger == "property_square":       # Clock's name for the same layout
            self.trigger = "square"
        if self.trigger == "square":
            self.by_front = {int(l["square"]): l for l in self.lots if l.get("square") is not None}
        elif self.trigger == "fronts":
            self.by_front = {int(l["fronts"]): l for l in self.lots if l.get("fronts") is not None}
        else:
            self.by_front = {}
        self.by_gap = {}         # crossing mode: first square of a road stretch -> its lots, in road order
        if self.trigger == "crossing":
            for l in self.lots:
                self.by_gap.setdefault(int(l["between"][0]), []).append(l)
            for g in self.by_gap.values():
                g.sort(key=lambda x: float(x.get("along", 0.5)))
        self.pending = {}        # id(seat) -> [gap start squares crossed this walk]
        self.districts = dict(self.doc.get("districts") or {})
        self.events = list(self.doc.get("events", []))
        self.ui = {**UI_DEFAULTS, **(self.doc.get("ui") or {})}
        self.size = int(board_size)
        self.rng = random.Random(int(seed if seed is not None else 1) * 419 + 23)
        self.say, self.ask, self.auto = say, ask, bool(auto)
        self.difficulty = difficulty
        self.week = 0
        self.owner = {}          # lot id -> seat
        self.level = {}          # lot id -> 0..max_level
        self.unlocked = set()    # id(seat)
        self.dealt_week = {}     # id(seat) -> week of last buy/upgrade
        self.market = float((self.rules.get("market") or {}).get("value_multiplier_start", 1.0))
        self.ledger = {}         # id(seat) -> {"rent_in", "rent_out", "bills", "repairs", "bought", "sold"}
        self.log = []            # (week, text)
        self.last = None
        self.week_events = []    # town events fired this week (for the UI)
        self.tax_due = {}        # id(seat) -> one-time tax pct due on Sunday
        self._seats = []
        self.permit = {}         # id(seat) -> (week, share off) from the Builder Permit Holiday
        self.discount = {}       # id(seat) -> share off the next lot bought (property-event deck)
        self.ext = None          # 0.7.11: grindline_improve.Improvements (add-ons, signature builds, visits)
        if self.doc.get("lots") and not self.doc.get("_no_improvements"):
            try:
                import grindline_improve as _gi
                _d = _gi.load()
                if _d:
                    self.ext = _gi.Improvements(self, _d)
            except Exception:
                self.ext = None

    # ------------------------------------------------------------------ small helpers
    def _live(self, p):
        gp = _gp()
        return bool(getattr(p, "human", False) and not self.auto and (gp is None or not gp.PLAY.get("auto")))

    def _set_menu(self, menu):
        gp = _gp()
        if gp and hasattr(gp, "set_menu"):
            gp.set_menu(menu)

    def _record(self, p, ev):
        gp = _gp()
        if gp and hasattr(gp, "record_event"):
            try:
                gp.record_event(p, ev)
            except Exception:
                pass

    def _who(self, p):
        if getattr(p, "human", False):
            return "You"
        return str(getattr(p, "name", "Someone")).split()[0]

    def _pick(self, key, vals):
        t = self.ui.get(key, UI_DEFAULTS.get(key, ""))
        if isinstance(t, list):
            t = t[self.rng.randrange(len(t))] if t else ""
        return self._fmt(t, vals)

    def _fmt(self, text, vals):
        out = str(text or "")
        for k, v in vals.items():
            if k in ("cash", "price", "rent", "value", "upkeep", "tax") and isinstance(v, (int, float)):
                v = money(v)
            out = out.replace("{" + k + "}", str(v))
        out = out.replace("+-", "-").replace("--$", "-$")   # 0.7.8: "-{cash}" with a negative amount read "--$55"
        if vals.get("payer") == "You":                          # 0.7.11: "as You drops" -> "as you drop"
            import re as _re
            for v3, v1 in (("drops", "drop"), ("pauses", "pause"), ("hands", "hand"), ("settles", "settle"),
                           ("admires", "admire"), ("wires", "wire"), ("pays", "pay")):
                out = _re.sub(r"\bYou " + v3 + r"\b", "You " + v1, out)
            out = _re.sub(r"(?<=[a-z,] )You\b", "you", out)
            out = out.replace("costs You", "costs you")
            for v3, v1 in (("pays", "pay"), ("wires", "wire"), ("hands", "hand")):
                out = out.replace(" and " + v3 + " ", " and " + v1 + " ")
        return out

    def _ask(self, menu, prompt):
        self._set_menu(menu)
        try:
            for o in menu["options"]:
                if o.get("key"):
                    self.say(f"   {o['key']}. {o.get('button_label') or o.get('label')}"
                             + (f" - {str(o['effect']).replace(chr(10), ', ')}" if o.get("effect")
                                and menu.get("id", "").startswith("property_")
                                and str(o["effect"]).split(chr(10))[0] not in str(o.get("button_label") or "") else "")
                             + (f"  [{o['disabled_reason']}]" if o.get("disabled") else ""))
            try:
                return (self.ask(prompt) or "").strip().lower()
            except EOFError:
                return ""
        finally:
            self._set_menu(None)

    def L(self, p):
        return self.ledger.setdefault(id(p), {"rent_in": 0, "rent_out": 0, "bills": 0, "repairs": 0, "bought": 0,
                                              "sold": 0, "week_rent_in": 0, "week_rent_out": 0})

    def level_name(self, lot, lv):
        names = (lot.get("text") or {}).get("level_names") or []
        if 0 <= lv < len(names) and names[lv]:
            return names[lv]
        lvls = self.doc.get("levels") or []
        if 0 <= lv < len(lvls):
            return lvls[lv].get("name") or LEVEL_DEFAULTS[min(lv, 2)]
        return LEVEL_DEFAULTS[min(lv, 2)]

    def lot_name(self, lot):
        return (lot.get("text") or {}).get("title") or lot.get("name") or lot["id"]

    # ------------------------------------------------------------------ state queries
    def week_open(self, week, players=None):
        if self.ext is not None:
            self.ext.week_open(week)
        self.week = int(week)
        self.week_events = []
        if players:
            self._seats = list(players)
        for p in players or []:
            led = self.L(p)
            led["week_rent_in"] = 0
            led["week_rent_out"] = 0
        self._town_events(players or [])

    def is_unlocked(self, p):
        return id(p) in self.unlocked

    def unlock(self, p, why="lap"):
        if id(p) in self.unlocked:
            return False
        self.unlocked.add(id(p))
        self._record(p, {"type": "property", "kind": "unlock", "caption":
                         f"{self._who(p)} finished a lap: property is open{' to you' if getattr(p, 'human', False) else ''}."})
        return True

    def note_walk(self, p, start, steps):
        """Called on every forward walk. Passing or landing on START (#0) unlocks buying for that seat.
        In crossing mode it also notes each lot stretch the walk drives along (handled after the landing)."""
        try:
            start, steps = int(start), int(steps)
        except (TypeError, ValueError):
            return
        if steps <= 0:
            return
        crossed = []
        ok = self.is_unlocked(p)
        b = self.board
        here = start
        walked = []
        for k in range(steps):
            nxt = b.step(here, 1) if b is not None else (here + 1) % self.size
            if k < steps - 1:
                walked.append(nxt)
            if here in self.by_gap:
                crossed.append((here, ok))       # the road into START is still part of the first lap
            if nxt == (b.start if b is not None else 0):
                ok = True
            here = nxt
        if (b.passes_start(start, steps) if b is not None else start % self.size + steps >= self.size):
            self.unlock(p)
        if crossed:
            self.pending.setdefault(id(p), []).extend(crossed)
        if self.ext is not None and walked:
            self.ext.note_pass(p, walked)

    def is_gated(self, sq):
        """0.7.11: a Security Gate keeps the Bandit and the Clown's swaps off this square."""
        return bool(self.ext is not None and self.ext.is_gated(sq))

    def lots_of(self, p):
        return [l for l in self.lots if self.owner.get(l["id"]) is p]

    def infl(self):
        """0.7.10 (design-thread note): in Endless seasons lot prices, upgrades and values follow the same cost
        inflation as everything else (grindline_062_systems.endless_inflation_mult). Rent stays put."""
        gp = _gp()
        s62 = getattr(gp, "SYS062", None) if gp is not None else None
        if s62 is None or getattr(s62, "season_mode", "standard") != "endless":
            return 1.0
        try:
            import grindline_062_systems as g62
            return float(g62.endless_inflation_mult(int(self.week or 1)))
        except Exception:
            return 1.0

    def lot_value(self, lot):
        lv = int(self.level.get(lot["id"], 0))
        base = float(lot.get("price", 0)) + sum(float(x) for x in (lot.get("upgrade_cost") or [])[:lv])
        add = self.ext.value_add(lot) if self.ext is not None else 0.0
        v = base * self.market * self.infl() + add * self.market
        return v if RL.on() is None else v * RL.on().district_value(lot)      # 0.7.17: murals lift their district

    def seat_value(self, p):
        return sum(self.lot_value(l) for l in self.lots_of(p))

    def _gate(self, p, lot):
        d = self.districts.get(lot.get("district"), {}) or {}
        tg = int(d.get("tier_gate", 0) or 0)
        if tg and int(getattr(p, "tier", 1)) < tg:
            return self._fmt(self.ui["gate_tier"], {"n": tg})
        cmin = int(d.get("credential_min", 0) or 0)
        if cmin and int(getattr(p, "credentials", 0)) < cmin:
            return self._fmt(self.ui["gate_cred_min"], {"n": cmin})
        cg = d.get("credential_gate")
        if cg:
            creds = int(getattr(p, "credentials", 0))
            tracks = getattr(p, "completed_tracks", set()) or set()
            ok = (creds >= int(cg)) if isinstance(cg, (int, float)) else (bool(tracks) or creds >= 40)
            if not ok:
                return self.ui["gate_cred"]
        return None

    def buy_block(self, p, lot):
        """Why p cannot buy this lot now (None = can buy)."""
        if not self.is_unlocked(p):
            return self.ui["locked"]
        if self.owner.get(lot["id"]) is not None:
            return "Owned"
        g = self._gate(p, lot)
        if g:
            return g
        mx = int(self.rules.get("max_lots_per_seat", 4))
        if len(self.lots_of(p)) >= mx:
            return self._fmt(self.ui["max_lots"], {"n": mx})
        if self.rules.get("buy_once_per_week", True) and self.dealt_week.get(id(p)) == self.week:
            return self.ui["bought_week"]
        if p.cash < self.price(lot, p):
            return self._fmt(self.ui["no_cash"], {"price": self.price(lot, p), "lot": self.lot_name(lot)})
        return None

    def price(self, lot, p=None):
        base = float(lot.get("price", 0)) * self.market * self.infl()
        if p is not None and self.discount.get(id(p)):
            base *= (1.0 - float(self.discount[id(p)]))
        if p is not None and SK.of(p) is not None:
            base = SK.of(p).lot_price(p, base)           # 0.8.0: Fine Print
        return int(round(base))

    def upgrade_price(self, lot):
        lv = int(self.level.get(lot["id"], 0))
        costs = lot.get("upgrade_cost") or []
        if lv >= len(costs):
            return None
        wk, off = self.permit.get(id(self.owner.get(lot["id"])), (None, 0.0))
        return int(round(float(costs[lv]) * self.market * self.infl() * (1.0 - (off if wk == self.week else 0.0))))

    def upgrade_block(self, p, lot):
        if self.owner.get(lot["id"]) is not p:
            return "Not yours"
        lv = int(self.level.get(lot["id"], 0))
        if lv >= int(self.rules.get("max_level", 2)):
            return self.ui["max_level"]
        if self.rules.get("buy_once_per_week", True) and self.dealt_week.get(id(p)) == self.week:
            return self.ui["bought_week"]
        cost = self.upgrade_price(lot)
        if cost is None:
            return self.ui["max_level"]
        if p.cash < cost:
            return f"Need {money(cost - p.cash)} more"
        return None

    # ------------------------------------------------------------------ rent
    def _last_place(self, payer, players, ctx):
        live = [q for q in players or [] if not getattr(q, "burnout_lost", False)]
        if len(live) < 2:
            return False
        prices = (ctx or {}).get("prices") or {}
        dbi = (ctx or {}).get("deeds_by_id") or {}

        def nw(q):
            try:
                return q.net_worth(prices, dbi)
            except Exception:
                return getattr(q, "cash", 0)
        return min(live, key=nw) is payer

    def _rent_said(self, lot, k):
        """The rent a page names for a level: what a visitor would be asked today, add-ons and rising prices included. It
        said $15 and took $18 (Oracle, week 12)."""
        rents = lot.get("rent") or [0]
        if k >= len(rents):
            return 0
        if self.ext is None or RL.on() is None:
            return int(rents[k])
        add = self.ext.rent_add(lot) if k == int(self.level.get(lot["id"], 0)) else 0
        return int(round((float(rents[k]) + add) * self.infl()))

    def rent_for(self, lot, payer, players=None, ctx=None):
        """(amount, notes) the payer owes on landing. Never more than the caps allow."""
        owner = self.owner.get(lot["id"])
        if owner is None or owner is payer:
            return 0, []
        r = dict(self.rules.get("rent") or {})
        lv = int(self.level.get(lot["id"], 0))
        rents = lot.get("rent") or [0]
        amt = float(rents[min(lv, len(rents) - 1)])
        if self.ext is not None:
            amt = (amt + self.ext.rent_add(lot)) * self.infl()
        notes = []
        sb = r.get("district_set_bonus") or {}
        mult = float(sb.get("all_lots_in_district", 1.0) if isinstance(sb, dict) else 1.0)
        if mult != 1.0:
            dist = [l for l in self.lots if l.get("district") == lot.get("district")]
            if dist and all(self.owner.get(l["id"]) is owner for l in dist):
                amt *= mult
                notes.append(self._fmt(self.ui["rent_set"], {"mult": mult}))
        if r.get("half_rent_if_payer_is_last_in_networth", True) and self._last_place(payer, players, ctx):
            amt *= 0.5
            notes.append(self.ui["rent_half"])
        easy_pct = (self.rules.get("bots") or {}).get("easy_mode_rival_rent_to_human_pct")
        if easy_pct is not None and getattr(payer, "human", False) and not (getattr(owner, "human", False) or getattr(owner, "person", False)) \
                and self.difficulty in ("story", "easy"):
            amt *= float(easy_pct)
        fam = getattr(self, "rent_mult_to_human", None)          # 0.7.6 Family Table (Clock GEM-185): half rent
        if fam is not None and getattr(payer, "human", False) and not (getattr(owner, "human", False) or getattr(owner, "person", False)):
            amt *= float(fam)
        dk = getattr(_gp(), "DECK", None)                 # Toll Road / Peak-Season Surcharge: double rent on your lots
        if dk is not None and dk.toll(owner) > 1:
            amt *= dk.toll(owner)
            notes.append("Double rent this week.")
        cap = float(r.get("cap_per_landing", 1e9))
        cap_pct = r.get("cap_pct_of_payer_cash")
        if cap_pct is not None:
            cap = min(cap, max(0.0, float(payer.cash)) * float(cap_pct))
        if amt > cap:
            amt = cap
            notes.append(self.ui["rent_capped"])
        return int(max(0, round(amt))), notes

    def pay_rent(self, payer, lot, players=None, ctx=None):
        amt, notes = self.rent_for(lot, payer, players, ctx)
        owner = self.owner.get(lot["id"])
        if owner is None or amt <= 0:
            return 0
        payer.cash -= amt
        owner.cash += amt
        lp, lo = self.L(payer), self.L(owner)
        lp["rent_out"] += amt
        lp["week_rent_out"] += amt
        lo["rent_in"] += amt
        lo["week_rent_in"] += amt
        line = self._pick("rent", {"payer": self._who(payer), "owner": self._who(owner), "rent": amt,
                                   "lot": self.lot_name(lot)})
        if notes:
            line += " " + " ".join(notes)
        self.log.append((self.week, line))
        ev = {"type": "property", "kind": "rent", "lot": lot["id"], "amount": amt, "owner": getattr(owner, "name", "?"),
              "payer": getattr(payer, "name", "?"), "caption": line}
        self._record(payer, ev)
        if getattr(owner, "human", False) or getattr(payer, "human", False) or getattr(owner, "person", False):
            if not self._live(payer) and not self.auto:
                self.say(" " + line)
            if getattr(owner, "human", False) or getattr(owner, "person", False):
                self._record(owner, dict(ev, side="in"))
        return amt

    # ------------------------------------------------------------------ deals
    def buy(self, p, lot):
        if self.buy_block(p, lot):
            return False
        cost = self.price(lot, p)
        self.discount.pop(id(p), None)
        p.cash -= cost
        self.owner[lot["id"]] = p
        self.level[lot["id"]] = 0
        self.dealt_week[id(p)] = self.week
        self.L(p)["bought"] += cost
        line = (f"You bought {self.lot_name(lot)} for {money(cost)}." if getattr(p, "human", False)
                else self._pick("bot_buy", {"owner": self._who(p), "name": self._who(p), "lot": self.lot_name(lot)}))
        self.log.append((self.week, line))
        self._record(p, {"type": "property", "kind": "buy", "lot": lot["id"], "amount": cost, "caption": line})
        return True

    def upgrade(self, p, lot):
        if self.upgrade_block(p, lot):
            return False
        cost = self.upgrade_price(lot)
        sig = None
        if self.ext is not None and int(self.level.get(lot["id"], 0)) + 1 == 2:
            sig = self.ext.choose_signature(p, lot, cost)       # 0.7.11: Nice Place, Villa or Bed & Breakfast
            cost = int(round(cost * self.ext.signature_mult(sig)))
            if p.cash < cost:
                return False
        p.cash -= cost
        self.level[lot["id"]] = int(self.level.get(lot["id"], 0)) + 1
        if sig is not None:
            self.ext.on_level2(p, lot, sig)
        self.dealt_week[id(p)] = self.week
        self.L(p)["bought"] += cost
        lvn = self.ext.name(sig) if sig is not None else self.level_name(lot, self.level[lot["id"]])
        line = (f"You built the {lvn} on {self.lot_name(lot)} for {money(cost)}." if getattr(p, "human", False)
                else self._pick("bot_upgrade", {"owner": self._who(p), "name": self._who(p), "lot": self.lot_name(lot), "level": lvn}))
        self.log.append((self.week, line))
        self._record(p, {"type": "property", "kind": "upgrade", "lot": lot["id"], "level": self.level[lot["id"]],
                         "amount": cost, "caption": line})
        return True

    def sell_value(self, lot):
        return int(round(self.lot_value(lot) * float(self.rules.get("sell_back_pct", 0.7))))

    def sell(self, p, lot, forced=False):
        if self.owner.get(lot["id"]) is not p:
            return 0
        v = self.sell_value(lot)
        p.cash += v
        self.owner.pop(lot["id"], None)
        self.level.pop(lot["id"], None)
        if self.ext is not None:
            self.ext.clear_lot(lot)
        self.L(p)["sold"] += v
        if forced:
            import grindline_city091 as CI
            if CI.on() is not None:
                CI.on().foreclosed(lot)                      # 0.9.1: in Endless it goes to an auction
        line = (self._fmt(self.ui["forced_sale"], {"lot": self.lot_name(lot), "value": v, "name": self._who(p)}) if forced
                else f"{self._who(p)} sold {self.lot_name(lot)} back to the bank for {money(v)}.")
        self.log.append((self.week, line))
        self._record(p, {"type": "property", "kind": "forced_sale" if forced else "sell", "lot": lot["id"],
                         "amount": v, "caption": line})
        if forced and getattr(p, "human", False) and not self.auto:
            self.say(" " + line)
        return v

    # ------------------------------------------------------------------ bots
    def _reserve(self, p, ctx, weeks):
        wb = float((ctx or {}).get("weekly_bills", 150.0))
        return wb * float(weeks)

    def bot_buy(self, p, lot, ctx):
        if self.buy_block(p, lot):
            return False
        b = self.rules.get("bots") or {}
        need = self.price(lot, p) + self._reserve(p, ctx, b.get("buy_if_cash_after_at_least_weeks_of_bills", 3))
        return p.cash >= need

    def bot_upgrade(self, p, lot, ctx):
        if self.upgrade_block(p, lot):
            return False
        b = self.rules.get("bots") or {}
        need = self.upgrade_price(lot) + self._reserve(p, ctx, b.get("upgrade_if_cash_after_at_least_weeks_of_bills", 4))
        return p.cash >= need

    # ------------------------------------------------------------------ landing
    def land(self, p, idx=None, ctx=None, players=None, off_turn=False):
        """Resolve the lot fronting the square p stands on. Returns the change to p's hours (always 0)."""
        ctx = ctx or {}
        idx = int(p.pos if idx is None else idx)
        if self.trigger == "crossing":
            gaps = self.pending.pop(id(p), [])
            if not off_turn:
                for g, ok in gaps:
                    self._cross(p, g, ctx, players, open_to_buy=ok)
            return 0
        lot = self.by_front.get(idx)
        if lot is None:
            if self.ext is not None and not off_turn:
                return self.ext.after_walk(p, players, ctx)
            return 0
        owner = self.owner.get(lot["id"])
        live = self._live(p) and not off_turn
        result = ""
        if owner is not None and owner is not p:
            amt = self.pay_rent(p, lot, players, ctx)
            result = f"rent {money(amt)}"
            if live:
                self._show(p, lot, [self.log[-1][1]] if amt else [])
        elif owner is p:
            if off_turn:
                result = "own lot"
            elif live:
                result = self._ask_own(p, lot)
            elif self.bot_upgrade(p, lot, ctx):
                self.upgrade(p, lot)
                result = "upgraded"
        else:
            if off_turn:
                result = "walked past"
            elif not self.is_unlocked(p):
                result = "locked"
                if live or (getattr(p, "human", False) and not self.auto):
                    line = self._fmt(self.ui["locked_toast"], {"lot": self.lot_name(lot)})
                    self._record(p, {"type": "property", "kind": "locked", "lot": lot["id"], "caption": line})
                    if live:
                        self._show(p, lot, [line])   # every square opens a window; this one says when it opens
                    else:
                        self.say(" " + line)
            elif live:
                result = self._ask_buy(p, lot)
            elif self.bot_buy(p, lot, ctx):
                self.buy(p, lot)
                result = "bought"
        self.last = {"lot": lot["id"], "idx": idx, "seat": getattr(p, "name", "?"), "result": result,
                     "off_turn": off_turn}
        if self.ext is not None and not off_turn and result not in ("sold",):
            return self.ext.after_land(p, lot, players, ctx)
        return 0

    def _cross(self, p, gap, ctx, players, open_to_buy=True):
        """Crossing mode: p drove along a lot stretch. Pay rent on others' lots (capped per stretch), then may buy one."""
        lots = self.by_gap.get(gap) or []
        live = self._live(p)
        lines = []
        r = self.rules.get("rent") or {}
        stretch_cap = r.get("cap_per_crossing")
        total = 0
        for lot in lots:
            ow = self.owner.get(lot["id"])
            if ow is None or ow is p:
                continue
            if stretch_cap is not None and total >= float(stretch_cap):
                break
            amt0, _ = self.rent_for(lot, p, players, ctx)
            if stretch_cap is not None and total + amt0 > float(stretch_cap):
                # trim to the stretch cap by paying through pay_rent with a temporary cap
                keep = dict(r)
                r2 = dict(r, cap_per_landing=min(float(r.get("cap_per_landing", 1e9)), float(stretch_cap) - total))
                self.rules["rent"] = r2
                amt = self.pay_rent(p, lot, players, ctx)
                self.rules["rent"] = keep
            else:
                amt = self.pay_rent(p, lot, players, ctx)
            total += amt
            if amt:
                lines.append(self.log[-1][1])
        open_lots = [l for l in lots if self.owner.get(l["id"]) is None]
        mine = [l for l in lots if self.owner.get(l["id"]) is p]
        res = "drove past"
        if open_lots and not (open_to_buy and self.is_unlocked(p)):
            if live or (getattr(p, "human", False) and not self.auto):
                line = self._fmt(self.ui["locked_toast"], {"lot": self.lot_name(open_lots[0])})
                self.say(" " + line)
                self._record(p, {"type": "property", "kind": "locked", "lot": open_lots[0]["id"], "caption": line})
            res = "locked"
        elif live and (open_lots or mine):
            res = self._ask_stretch(p, gap, open_lots, mine, lines)
        elif live and lines:
            self._show(p, lots[0], lines)
        elif not live:
            buy = sorted([l for l in open_lots if self.bot_buy(p, l, ctx)], key=lambda x: float(x.get("price", 0)))
            if buy:
                self.buy(p, buy[0])
                res = "bought"
        self.last = {"gap": gap, "seat": getattr(p, "name", "?"), "result": res, "rent": total}
        return total

    def stretch_menu(self, p, gap, open_lots, mine, lines=None):
        opts = []
        for n, l in enumerate(open_lots[:4], 1):
            why = self.buy_block(p, l)
            lbl = f"{self.lot_name(l)}: " + self._fmt(self.ui["buy"], {"price": self.price(l)})
            opts.append({"key": f"b{n}", "label": lbl, "button_label": lbl, "cost": money(self.price(l)),
                         "disabled": bool(why), "disabled_reason": why, "category": "buy", "lot_id": l["id"]})
        for n, l in enumerate(mine[:4], 1):
            up = self.upgrade_price(l)
            if up is None:
                continue
            why = self.upgrade_block(p, l)
            lv = int(self.level.get(l["id"], 0))
            lbl = f"{self.lot_name(l)}: " + self._fmt(self.ui["upgrade"], {"level": self.level_name(l, lv + 1), "price": up})
            opts.append({"key": f"u{n}", "label": lbl, "button_label": lbl, "cost": money(up),
                         "disabled": bool(why), "disabled_reason": why, "category": "upgrade", "lot_id": l["id"]})
        opts.append({"key": "", "label": self.ui["walk_on"], "button_label": self.ui["walk_on"], "disabled": False,
                     "disabled_reason": None, "category": "leave"})
        allots = sorted(open_lots + mine, key=lambda x: float(x.get("along", 0.5)))
        first = allots[0] if allots else None
        rows = [{"lot_id": l["id"], "name": self.lot_name(l), "district": l.get("district"), "price": self.price(l),
                 "rent": list(l.get("rent") or []), "income": list(l.get("income") or []),
                 "level": int(self.level.get(l["id"], 0)), "owner_is_you": self.owner.get(l["id"]) is p,
                 "sale": (l.get("text") or {}).get("sale", "")} for l in allots]
        sub = " ".join(x for x in list(lines or []) + ([(first.get("text") or {}).get("sale")] if first is not None and open_lots else []) if x)
        return {"id": "property_lot", "title": self.ui.get("stretch_title", "For sale on this road"), "subtitle": sub,
                "input_mode": "buttons", "options": opts, "mode": "stretch", "gap": gap, "rows": rows,
                "lot_id": first["id"] if first is not None else None,
                "district": first.get("district") if first is not None else None,
                "levels": [], "market": round(self.market, 3),
                "sunday_bill_after": self.weekly_bill_preview(p, extra_lot=open_lots[0] if open_lots else None),
                "title_kind": self.ui["title_window"]}

    def _ask_stretch(self, p, gap, open_lots, mine, lines):
        menu = self.stretch_menu(p, gap, open_lots, mine, lines)
        self.say(f" {menu['title']}: {menu['subtitle']}")
        a = self._ask(menu, " Buy or build? ")
        hit = next((o for o in menu["options"] if o.get("key") and o["key"] == a and not o.get("disabled")), None)
        if hit and hit.get("lot_id") in self.by_id:
            l = self.by_id[hit["lot_id"]]
            if hit["category"] == "buy" and self.buy(p, l):
                return "bought"
            if hit["category"] == "upgrade" and self.upgrade(p, l):
                return "upgraded"
        return "walked on"

    def _lot_menu(self, p, lot, mode, lines=None):
        lv = int(self.level.get(lot["id"], 0))
        owner = self.owner.get(lot["id"])
        rents = lot.get("rent") or []
        maxl = int(self.rules.get("max_level", 2))
        rows = []
        for k in range(maxl + 1):
            incs = list(lot.get("income") or []) + [0, 0, 0]
            rows.append({"level": k, "name": self.level_name(lot, k),
                         "rent": self._rent_said(lot, k), "income": int(incs[k]),
                         "upkeep": int((((self.rules.get("sunday_bill") or {}).get("upkeep_per_level") or [0, 0, 0])
                                        + [0, 0, 0])[k]),
                         "current": (owner is not None and k == lv)})
        opts = []
        if mode == "buy":
            why = self.buy_block(p, lot)
            lbl = self._fmt(self.ui["buy"], {"price": self.price(lot, p), "lot": self.lot_name(lot)})
            opts.append({"key": "b", "label": lbl, "button_label": lbl, "cost": money(self.price(lot, p)),
                         "disabled": bool(why), "disabled_reason": why, "category": "buy"})
        elif mode == "own":
            why = self.upgrade_block(p, lot)
            nxt = min(lv + 1, maxl)
            up = self.upgrade_price(lot)
            lbl = self._fmt(self.ui["upgrade"], {"level": self.level_name(lot, nxt), "price": up or 0, "lot": self.lot_name(lot)}) \
                if up is not None else self.ui["max_level"]
            opts.append({"key": "u", "label": lbl, "button_label": lbl, "cost": money(up or 0),
                         "disabled": bool(why), "disabled_reason": why, "category": "upgrade"})
            if self.ext is not None:
                opts.extend(self.ext.addon_options(p, lot))
            sv = self.sell_value(lot)
            sl = self._fmt(self.ui["sell"], {"lot": self.lot_name(lot), "value": sv})
            opts.append({"key": "s", "label": sl, "button_label": sl, "cost": "+" + money(sv), "disabled": False,
                         "disabled_reason": None, "category": "sell"})
        opts.append({"key": "", "label": self.ui["walk_on"], "button_label": self.ui["walk_on"] if mode != "show" else "Continue",
                     "disabled": False, "disabled_reason": None, "category": "leave"})
        tx = lot.get("text") or {}
        sub = " ".join(x for x in ([tx.get("sale")] if mode == "buy" else []) + list(lines or []) if x)
        if mode == "own" and not lines:
            sub = self._fmt(self.ui["own_lot"], {"level": self.level_name(lot, lv), "lot": self.lot_name(lot)})
        bill = self.weekly_bill_preview(p, extra_lot=lot if mode == "buy" else None)
        return {"id": "property_lot", "title": self.lot_name(lot), "subtitle": sub, "input_mode": "buttons",
                "options": opts, "lot_id": lot["id"], "district": lot.get("district"), "mode": mode,
                "level": lv, "levels": rows, "owner": getattr(owner, "name", None) if owner else None,
                "owner_is_you": bool(owner is p), "price": self.price(lot, p), "value": int(round(self.lot_value(lot))),
                "market": round(self.market, 3), "between": list(lot.get("between") or []),
                "fronts": int(lot.get("fronts", 0)), "sunday_bill_after": bill,
                "title_kind": self.ui["title_window"]}

    def weekly_bill_preview(self, p, extra_lot=None):
        lots = self.lots_of(p) + ([extra_lot] if extra_lot is not None else [])
        sb = self.rules.get("sunday_bill") or {}
        ups = list(sb.get("upkeep_per_level") or [0, 0, 0]) + [0, 0, 0]
        up = sum(int(ups[int(self.level.get(l["id"], 0))]) for l in lots)
        tax = sum(self.lot_value(l) for l in lots) * float(sb.get("property_tax_pct_of_value", 0.0))
        return int(round(up + tax))

    def _ask_buy(self, p, lot):
        menu = self._lot_menu(p, lot, "buy")
        self.say(f" {menu['title']}: {menu['subtitle']}")
        a = self._ask(menu, " Buy it? ")
        if a == "b" and self.buy(p, lot):
            return "bought"
        return "walked on"

    def _ask_own(self, p, lot):
        menu = self._lot_menu(p, lot, "own")
        self.say(f" {menu['title']}: {menu['subtitle']}")
        a = self._ask(menu, " Your lot. ")
        if a == "u" and self.upgrade(p, lot):
            return "upgraded"
        if self.ext is not None and (a in ("a", "x") or str(a).startswith(("a:", "x:"))):
            return self.ext.answer_addon(p, lot, a)
        if a == "s" and self.sell(p, lot):
            return "sold"
        return "walked on"

    def _show(self, p, lot, lines):
        menu = self._lot_menu(p, lot, "show", lines)
        self.say(f" {menu['title']}: {menu['subtitle']}")
        self._ask(menu, " Continue? ")

    # ------------------------------------------------------------------ manage (Properties window)
    def _lot_upkeep(self, lot):
        ups = list((self.rules.get("sunday_bill") or {}).get("upkeep_per_level") or [0, 0, 0]) + [0, 0, 0]
        base = ups[int(self.level.get(lot["id"], 0))]
        return float(self.ext.upkeep_for(lot, base)) if self.ext is not None else float(base)

    def maintain_saving(self, lot):
        return int(round(self._lot_upkeep(lot) * 0.5))

    @staticmethod
    def maintain_hours(p):
        """0.8.0: Handy saves an hour, and Fix It Myself does the week's work for nothing."""
        h = SK.of(p).maintenance_hours(p) if SK.of(p) is not None else 2
        return CP.on().maintain_hours(p, h) if CP.on() is not None else h       # 0.8.9: a partner at the Tool Library

    def maintain_block(self, p, lot, rem=None):
        """0.7.13 Hands-On Maintenance (Clock core overhaul v2): 2h, one chosen lot a week."""
        if getattr(p, "maint_week", 0) == self.week:
            return "Done this week"
        h = self.maintain_hours(p)
        if rem is not None and int(rem) < h:
            return f"Needs {h}h"
        return None

    def list_menu(self, p, rem=None):
        opts = []
        mine = self.lots_of(p)
        anywhere = bool(self.rules.get("upgrade_from_window", True))
        here = self._lot_here(p)
        if here is not None:
            why = self.buy_block(p, here)
            bl = f"Buy {self.lot_name(here)}, where you stand · {money(self.price(here, p))}"
            opts.append({"key": "b", "label": bl, "button_label": bl, "cost": money(self.price(here, p)), "disabled": bool(why),
                         "disabled_reason": why, "category": "buy", "lot_id": here["id"]})
        for n, l in enumerate(mine[:9], 1):
            if anywhere:
                lv = int(self.level.get(l["id"], 0))
                up = self.upgrade_price(l)
                why = self.upgrade_block(p, l)
                ul = (self._fmt(self.ui["upgrade"], {"level": self.level_name(l, lv + 1), "price": up}) + f" ({self.lot_name(l)})"
                      if up is not None else f"{self.lot_name(l)}: {self.ui['max_level']}")
                opts.append({"key": f"u{n}", "label": ul, "button_label": ul, "cost": money(up or 0),
                             "disabled": bool(why), "disabled_reason": why, "category": "upgrade", "lot_id": l["id"]})
            if self.ext is not None:
                ao = self.ext.addon_options(p, l)[0]
                opts.append({"key": f"a{n}", "label": f"Add-ons at {self.lot_name(l)}: {ao['label']}",
                             "button_label": f"Add-ons · {self.lot_name(l)}", "disabled": False, "disabled_reason": None,
                             "category": "addon", "lot_id": l["id"]})
            hw = self.maintain_block(p, l, rem)
            save = self.maintain_saving(l)
            mh = self.maintain_hours(p)
            hl = f"Maintain {self.lot_name(l)} ({mh}h): save {money(save)} upkeep, no repairs this week, +1 Joy"
            opts.append({"key": f"h{n}", "label": hl, "button_label": f"Maintain ({mh}h) · {self.lot_name(l)}", "cost": f"{mh}h",
                         "disabled": bool(hw), "disabled_reason": hw, "category": "maintain", "lot_id": l["id"]})
            sv = self.sell_value(l)
            lbl = self._fmt(self.ui["sell"], {"lot": self.lot_name(l), "value": sv})
            opts.append({"key": f"s{n}", "label": lbl, "button_label": lbl, "cost": "+" + money(sv),
                         "disabled": False, "disabled_reason": None, "category": "sell", "lot_id": l["id"]})
        if RL.on() is not None:                      # 0.7.17: the rooftop party and the Villa weekend, once an act
            opts += RL.on().party_options(p, rem)
        opts.append({"key": "", "label": "Close", "button_label": "Close", "disabled": False,
                     "disabled_reason": None, "category": "leave"})
        led = self.L(p)
        rows = [{"lot_id": l["id"], "name": self.lot_name(l), "district": l.get("district"),
                 "level": int(self.level.get(l["id"], 0)), "level_name": self.level_name(l, int(self.level.get(l["id"], 0))),
                 "value": int(round(self.lot_value(l))), "rent": self._rent_said(l, int(self.level.get(l["id"], 0)))}
                for l in mine]
        sub = (self.ui["list_empty"] + self._for_sale_hint(p) if not mine else
               f"Worth {money(self.seat_value(p))}. Rent this week +{money(led['week_rent_in'])} in, "
               f"{money(led['week_rent_out'])} out. Sunday bill about {money(self.weekly_bill_preview(p))}.")
        if not self.is_unlocked(p):
            sub += " " + self.ui["locked"] + "."
        return {"id": "property_list", "title": self.ui["title_list"], "subtitle": sub, "input_mode": "buttons",
                "options": opts, "rows": rows, "market": round(self.market, 3), "unlocked": self.is_unlocked(p)}

    def _for_sale_hint(self, p):
        """0.7.11: with nothing owned, say how to buy and which lots for sale are next along the road."""
        if not self.is_unlocked(p):
            return ""
        here = int(getattr(p, "pos", 0) or 0)
        ahead = []
        for l in self.lots:
            if self.owner.get(l["id"]) is not None:
                continue
            sq = l.get("fronts", l.get("square"))
            if sq is None:
                continue
            here_i, d = here, 0
            if self.board is not None:
                while d < 80 and here_i != sq:
                    here_i = self.board.step(here_i, 1)
                    d += 1
            else:
                d = (int(sq) - here) % self.size
            if 0 < d < 80 and here_i == sq:
                ahead.append((d, l))
        ahead.sort(key=lambda x: x[0])
        if not ahead:
            return " Every lot in town is taken."
        bits = [f"{self.lot_name(l)} ({l.get('district')}, {money(self.price(l, p))}) {d} square{'s' if d != 1 else ''} ahead"
                for d, l in ahead[:3]]
        here = self._lot_here(p)
        if here is not None:
            return f" You are standing on one for sale: {self.lot_name(here)}. Next along the road: " + "; ".join(bits) + "."
        return " Land on a lot for sale to buy it. Next along the road: " + "; ".join(bits) + "."

    def _lot_here(self, p):
        """0.8.0 step 3 (Oracle, weeks 6 and 9): the lot for sale you stand on, however you came there, also after you sold a
        share for it. None when it is taken, or before lots go on sale."""
        rl = RL.on()
        if rl is None or not rl.is_on("buy_where_you_stand") or not self.is_unlocked(p):
            return None
        i = int(getattr(p, "pos", 0) or 0)
        lot = self.by_front.get(i) or next((l for l in self.lots if l.get("fronts", l.get("square")) == i), None)
        return lot if lot is not None and self.owner.get(lot["id"]) is None else None

    def manage(self, p, ctx=None):
        """The human's Properties window (0h). Returns hours spent (0)."""
        menu = self.list_menu(p, (ctx or {}).get("rem"))
        self.say(f" {menu['title']}: {menu['subtitle']}")
        a = self._ask(menu, " Build or sell? " if self.lots_of(p) else " (Enter to close) ")
        hit = next((o for o in menu["options"] if o.get("key") and o["key"] == a and not o.get("disabled")), None)
        if hit and hit.get("lot_id") in self.by_id:
            if hit["category"] == "buy":
                self.buy(p, self.by_id[hit["lot_id"]])
            elif hit["category"] == "upgrade":
                self.upgrade(p, self.by_id[hit["lot_id"]])
            elif hit["category"] == "sell":
                self.sell(p, self.by_id[hit["lot_id"]])
            elif hit["category"] == "party":
                return RL.on().host_party(p)
            elif hit["category"] == "villa_weekend":
                return RL.on().villa_weekend(p, self.by_id[hit["lot_id"]])
            elif hit["category"] == "maintain":
                import grindline_overhaul0713 as _ov
                lot = self.by_id[hit["lot_id"]]
                ok, msg = _ov.hands_on_maintenance_lot(p, lot["id"], self.week, self.lot_name(lot))
                self.say("  " + msg)
                if ok:
                    self._record(p, {"type": "property", "kind": "maintain", "lot": lot["id"], "caption": msg})
                    mh = self.maintain_hours(p)
                    if mh == 0:
                        SK.of(p).fix_it(p, "the property work")
                    return mh
            elif hit["category"] == "addon" and self.ext is not None:
                lot = self.by_id[hit["lot_id"]]
                have = self.ext.lot_addons(lot)
                if have and self.ext.addon_options(p, lot)[0]["disabled"]:
                    self.ext.addon_window(p, lot, selling=True)
                else:
                    self.ext.addon_window(p, lot, selling=False)
        return 0

    def options(self, p):
        return {"key": "property", "label": "Property", "hours": 0, "unlocked": self.is_unlocked(p),
                "owned": len(self.lots_of(p)), "value": int(round(self.seat_value(p))),
                "note": (f"{len(self.lots_of(p))} owned" if self.is_unlocked(p) else self.ui["locked"]),
                "disabled": False}

    # ------------------------------------------------------------------ Sunday
    def week_close(self, p, week=None, ctx=None):
        """Upkeep + tax + repairs + good tenants for one seat. Returns the cash paid (positive)."""
        mine = self.lots_of(p)
        if not mine:
            self.tax_due.pop(id(p), None)
            return 0
        if self.rules.get("upgrade_from_window", True) and not self._live(p) and not getattr(p, "human", False) and not getattr(p, "person", False):
            for l in sorted(mine, key=lambda x: -float(x.get("price", 0))):
                if self.bot_upgrade(p, l, ctx):
                    self.upgrade(p, l)
                    break
            if self.ext is not None:
                self.ext.bot_build(p, ctx, reserve=self._reserve(p, ctx, (self.ext.rules.get("bots") or {}).get(
                    "build_if_cash_after_weeks_of_bills", 3)))
        sb = self.rules.get("sunday_bill") or {}
        ups = list(sb.get("upkeep_per_level") or [0, 0, 0]) + [0, 0, 0]
        upkeep = sum(int(ups[int(self.level.get(l["id"], 0))]) for l in mine)
        if self.ext is not None:
            upkeep = int(round(sum(apply_0713_lot_maintenance(p, l, self.week, self.ext.upkeep_for(
                l, ups[int(self.level.get(l["id"], 0))]))[0] for l in mine)))
        tax_pct = float(sb.get("property_tax_pct_of_value", 0.0)) + float(self.tax_due.pop(id(p), 0.0))
        tax = int(round(sum(self.lot_value(l) for l in mine) * tax_pct))
        repairs = 0
        rep_lines = []
        rp = self.rules.get("repairs") or {}
        chances = list(rp.get("weekly_chance_per_lot_by_level") or [0, 0, 0]) + [0, 0, 0]
        for l in mine:
            lv = int(self.level.get(l["id"], 0))
            roll = self.rng.random()
            ch = float(chances[lv]) * (self.ext.repair_mult(l) if self.ext is not None else 1.0)
            _s83 = _seasons083()
            if _s83 is not None and ch > 0:
                ch += _s83.repair()               # 0.8.3: winter is hard on a lot nobody maintains
            if apply_0713_lot_maintenance(p, l, self.week, 0)[1]:
                ch = 0.0                      # 0.7.13: a maintained lot skips its repair roll this Sunday
            if roll < ch:
                pool = [e for e in self.events if e.get("kind") == "repair" and lv in (e.get("levels") or [0, 1, 2])]
                if self.ext is not None:
                    pool = [e for e in pool if not self.ext.repair_blocked(l, e.get("id"))]
                if pool:
                    e = pool[self.rng.randrange(len(pool))]
                    cost, cover_note = self._insured(p, int(e.get("cost", 0))) if not (SK.of(p) is not None and SK.of(p).fix_it(p, "the repair")) \
                        else (0, " You mended it yourself, so it costs nothing.")
                    repairs += cost
                    tx = e.get("text") or {}
                    rep_lines.append((l, e, cost, self._fmt(f"{tx.get('title', 'Repair')} at {self.lot_name(l)}: "
                                                            f"{tx.get('body', '')}", {"cash": -cost, "lot": self.lot_name(l)})
                                      + cover_note))
            else:
                good = [e for e in self.events if e.get("kind") == "bonus" and lv in (e.get("levels") or [1, 2])]
                if good and self.rng.random() < float(rp.get("good_tenant_chance", 0.05)):
                    e = good[self.rng.randrange(len(good))]
                    do = e.get("do") or {}
                    p.cash += int(do.get("cash", 0))
                    if do.get("joy"):
                        RL.over(p, joy=int(do["joy"]))
                        p.bonus_joy = max(-25, min(25, p.bonus_joy + int(do["joy"])))
                    if do.get("clout"):
                        RL.over(p, clout=int(do["clout"]))
                        p.standing = max(0, min(30, p.standing + int(do["clout"])))
                    if do.get("upgrade_discount_pct"):          # fires on Sunday, so it is good for the coming week
                        self.permit[id(p)] = (self.week + 1, float(do["upgrade_discount_pct"]))
                    tx = e.get("text") or {}
                    line = self._fmt(f"{tx.get('title', 'Good week')}: {tx.get('body', '')}",
                                     {"cash": int(do.get("cash", 0)), "joy": int(do.get("joy", 0)),
                                      "clout": int(do.get("clout", 0)), "lot": self.lot_name(l)})
                    self._record(p, {"type": "property", "kind": "bonus", "lot": l["id"], "caption": line})
                    self.log.append((self.week, line))
        income = 0
        for l in mine:
            inc = list(l.get("income") or []) + [0, 0, 0]
            base_inc = int(inc[int(self.level.get(l["id"], 0))])
            if RL.on() is not None and RL.on().income_mult(l) == 0.0:
                continue                      # 0.7.17: you spent the weekend at the Villa yourself
            income += int(round(self.ext.income_for(l, base_inc))) if self.ext is not None else base_inc
        if self.ext is not None:
            self.ext.sunday(p, mine)          # the bank pays B&B guests; owner Joy and Clout (capped)
        if income:
            p.cash += income
            led0 = self.L(p)
            led0["rent_in"] += income
            led0["week_rent_in"] += income
            led0["tenants"] = led0.get("tenants", 0) + income
        bill = upkeep + tax + repairs
        # force-sell cheapest lots until the bill can be paid
        while self.ext is not None and p.cash < bill and any(self.ext.addons.get(l["id"]) for l in self.lots_of(p)):
            opts = [(self.ext.addon_cost(l, a), l, a) for l in self.lots_of(p) for a in self.ext.addons.get(l["id"], [])]
            _, l0, a0 = min(opts, key=lambda x: x[0])
            self.ext.sell_addon(p, l0, a0)
        if CP.on() is not None and self.lots_of(p) and p.cash < bill:
            CP.on().cover(p, bill - p.cash)            # 0.8.9: Co-Op shares go before a lot does
        while p.cash < bill and self.lots_of(p):
            cheapest = min(self.lots_of(p), key=self.lot_value)
            self.sell(p, cheapest, forced=True)
            mine = self.lots_of(p)
        paid = min(bill, max(0, int(p.cash))) if p.cash < bill else bill
        p.cash -= paid
        short = bill - paid
        if short > 0 and hasattr(p, "add_clutter"):
            p.add_clutter("overdue_bill")
        led = self.L(p)
        led["bills"] += upkeep + tax
        led["repairs"] += repairs
        line = self._fmt(self.ui["bill_line"], {"upkeep": upkeep, "tax": tax, "n": len(self.lots_of(p)) or len(mine),
                                                "week": self.week, "cash": income - upkeep - tax})
        if income and "{cash}" not in str(self.ui.get("bill_line", "")):
            line = self._fmt(self.ui["tenant_line"], {"cash": income}) + " " + line
        for l, e, cost, rl in rep_lines:
            self._record(p, {"type": "property", "kind": "repair", "lot": l["id"], "event": e["id"], "amount": cost,
                             "caption": rl})
            self.log.append((self.week, rl))
        self._record(p, {"type": "property", "kind": "bill", "upkeep": upkeep, "tax": tax, "repairs": repairs,
                         "income": income,
                         "amount": bill, "caption": line + (f" Repairs {money(repairs)}." if repairs else "")})
        if getattr(p, "human", False) and not self.auto:
            self.say(" " + line + (f" Repairs {money(repairs)}." if repairs else ""))
            for _, _, _, rl in rep_lines:
                self.say(" " + rl)
        return paid

    def _insured(self, p, cost):
        """A repair bill after the property policy (Clock: Harborline Shield covers repairs). Returns (cost, note)."""
        hp = (self.rules.get("repairs") or {}).get("home_policy_covers")
        gp = _gp()
        sysm = getattr(gp, "SYS062", None) if gp is not None else None
        if not isinstance(hp, dict) or sysm is None or not getattr(sysm, "enabled", False) or cost <= 0:
            return cost, ""
        try:
            pols = sysm.S(p)["policies"]
        except Exception:
            return cost, ""
        pid = hp.get("policy_id")
        if pid not in pols:
            pid = "shield" if "shield" in pols else None       # renters_property is Harborline Shield's id in GEM-126
        if pid is None:
            return cost, ""
        tier = pols[pid]
        if tier == "standard":
            paid = int(round(cost * (1 - float(hp.get("standard_cover_pct", 0.75)))))
            return paid, f" Harborline Shield paid {money(cost - paid)}."
        if not (SK.of(p) is not None and SK.of(p).claim_always_pays(p)) and RL.roll(p, self.rng, 6, "Harborline Shield (Cut-Rate)", f"A repair costs {money(cost)}. Roll your d6: on a 1 your claim is refused.") \
                <= int(hp.get("cut_rate_section_4b_denial_d6", 1)):
            fee = int(hp.get("cut_rate_denial_fee", 35))
            return cost + fee, f" Cut-Rate claim denied under Section 4B (+{money(fee)} fee)."
        paid = int(round(cost * (1 - float(hp.get("cut_rate_cover_pct", 0.5)))))
        return paid, f" Cut-Rate cover paid {money(cost - paid)}."

    # ------------------------------------------------------------------ town events
    def _town_events(self, players):
        mk = self.rules.get("market") or {}
        lo, hi = float(mk.get("value_multiplier_min", 0.7)), float(mk.get("value_multiplier_max", 1.4))
        act = 1 + max(0, self.week - 1) // 6
        for e in self.events:
            if e.get("kind") not in ("market", "tax"):
                continue
            fire = False
            if self.week in [int(w) for w in e.get("weeks") or []]:
                fire = True
            elif e.get("chance_per_week") and act >= int(e.get("act_min", 1)):
                fire = self.rng.random() < float(e["chance_per_week"])
            if not fire:
                continue
            do = e.get("do") or {}
            if do.get("value_multiplier"):
                self.market = max(lo, min(hi, self.market + float(do["value_multiplier"])))
            if do.get("one_time_tax_pct_of_value"):
                for q in players:
                    if self.lots_of(q):
                        self.tax_due[id(q)] = self.tax_due.get(id(q), 0.0) + float(do["one_time_tax_pct_of_value"])
            tx = e.get("text") or {}
            line = f"{tx.get('title', e['id'])}: {tx.get('body', '')}".strip()
            self.week_events.append({"id": e["id"], "kind": e.get("kind"), "line": line, "market": round(self.market, 3)})
            self.log.append((self.week, line))
            gp = _gp()
            me = gp.PLAY.get("me") if gp is not None else None
            if me is not None and any(self.owner.values()):
                self._record(me, {"type": "property", "kind": "town", "event": e["id"], "market": self.market,
                                  "caption": line})
                if not self.auto and not (gp and gp.PLAY.get("auto")):
                    self.say(" " + line)

    # ------------------------------------------------------------------ event squares
    def draw(self, p):
        """An event square's draw from the property-event deck (events of kind "draw"). Returns the line shown."""
        owns = bool(self.lots_of(p))
        pool = [e for e in self.events if e.get("kind") == "draw" and
                (e.get("for", "any") == "any" or (e.get("for") == "owner") == owns)]
        if not pool:
            return ""
        e = pool[self.rng.randrange(len(pool))]
        do = e.get("do") or {}
        vals = {"lot": self.lot_name(max(self.lots_of(p), key=self.lot_value))} if owns else {}
        cash = int(do.get("cash", 0))
        if RL.on() is not None:
            cash *= RL.on().draw_mult(p, e.get("id"))       # 0.7.17: a Solar Roof doubles the utility credit
        if do.get("repair_worst_lot") and owns:
            worst = max(self.lots_of(p), key=self.lot_value)
            cash -= int(do["repair_worst_lot"])
            self.L(p)["repairs"] += int(do["repair_worst_lot"])
            vals["lot"] = self.lot_name(worst)
        if cash:
            p.cash += cash
            vals["cash"] = cash
        if do.get("joy"):
            RL.over(p, joy=int(do["joy"]))
            p.bonus_joy = max(-25, min(25, p.bonus_joy + int(do["joy"])))
            vals["joy"] = int(do["joy"])
        if do.get("clout"):
            RL.over(p, clout=int(do["clout"]))
            p.standing = max(0, min(30, p.standing + int(do["clout"])))
            vals["clout"] = int(do["clout"])
        if do.get("value_multiplier"):
            mk = self.rules.get("market") or {}
            self.market = max(float(mk.get("value_multiplier_min", 0.7)),
                              min(float(mk.get("value_multiplier_max", 1.4)), self.market + float(do["value_multiplier"])))
        if do.get("discount_next_lot_pct"):
            self.discount[id(p)] = float(do["discount_next_lot_pct"])
        tx = e.get("text") or {}
        line = self._fmt(f"{tx.get('title', 'Town news')}: {tx.get('body', '')}".strip(), vals)
        self.log.append((self.week, line))
        self._record(p, {"type": "property", "kind": "draw", "event": e["id"], "caption": line})
        return line

    # ------------------------------------------------------------------ save / load
    def to_state(self):
        """Everything a save needs, with seats by name (JSON-safe)."""
        def nm(p):
            return getattr(p, "name", None)
        by_id = {}
        for lid, ow in self.owner.items():
            by_id[lid] = nm(ow)
        names = {id(q): nm(q) for q in list(self.owner.values())}
        gp = _gp()
        for q in (gp.PLAY.get("players") or []) if gp is not None else []:
            names[id(q)] = nm(q)
        for q in getattr(self, "_seats", []):
            names[id(q)] = nm(q)

        def by_name(d):
            return {names[k]: v for k, v in d.items() if k in names}
        return {"format": "grindline_property_state/1", "week": self.week, "market": self.market,
                "owner": by_id, "level": dict(self.level), "unlocked": sorted(n for k, n in names.items() if k in self.unlocked),
                "dealt_week": by_name(self.dealt_week), "ledger": by_name(self.ledger), "tax_due": by_name(self.tax_due),
                "discount": by_name(self.discount), "rng": list(self.rng.getstate()[1]) + [self.rng.getstate()[2]],
                "rng_v": self.rng.getstate()[0], "log": self.log[-60:],
                "improvements": self.ext.to_state() if self.ext is not None else None}

    def from_state(self, state, players):
        by = {getattr(q, "name", None): q for q in players}
        self._seats = list(players)
        self.week = int(state.get("week", 0))
        self.market = float(state.get("market", 1.0))
        self.owner = {lid: by[n] for lid, n in (state.get("owner") or {}).items() if n in by and lid in self.by_id}
        self.level = {lid: int(v) for lid, v in (state.get("level") or {}).items() if lid in self.owner}
        self.unlocked = {id(by[n]) for n in state.get("unlocked") or [] if n in by}
        self.dealt_week = {id(by[n]): v for n, v in (state.get("dealt_week") or {}).items() if n in by}
        self.ledger = {id(by[n]): dict(v) for n, v in (state.get("ledger") or {}).items() if n in by}
        self.tax_due = {id(by[n]): v for n, v in (state.get("tax_due") or {}).items() if n in by}
        self.discount = {id(by[n]): v for n, v in (state.get("discount") or {}).items() if n in by}
        r = state.get("rng")
        if r:
            self.rng.setstate((state.get("rng_v", 3), tuple(int(x) for x in r[:-1]), r[-1]))
        self.log = [tuple(x) for x in state.get("log") or []]
        if self.ext is not None:
            self.ext.from_state(state.get("improvements"))
        return self

    def remember_seats(self, players):
        """Called once a season starts so a save can name every seat (even ones that own nothing yet)."""
        self._seats = list(players)

    # ------------------------------------------------------------------ summaries
    def standings(self, players):
        out = []
        for q in players:
            led = self.L(q)
            out.append({"seat": getattr(q, "name", "?"), "lots": len(self.lots_of(q)),
                        "value": int(round(self.seat_value(q))), "rent_in": led["rent_in"], "rent_out": led["rent_out"],
                        "bills": led["bills"], "repairs": led["repairs"], "unlocked": self.is_unlocked(q)})
        return out

def apply_0713_lot_maintenance(player, lot, week, upkeep):
    if getattr(player, 'maint_week', 0) == int(week) and getattr(player, 'maint_lot_id', None) == lot.get('id'):
        return upkeep * 0.5, True
    return upkeep, False

def notify_living0714_forced_sale(lots):
    try:
        import grindline_play as _gp
        if getattr(_gp, 'LIVING', None) is not None:
            _gp.LIVING.on_forced_sale(lots)
    except Exception:
        pass

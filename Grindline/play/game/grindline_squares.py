#!/usr/bin/env python3
"""GRINDLINE 0.7.3 squares: what happens when you land, and the 1d6 bump.

Everything about a square lives in grindline_squares.json (format grindline_squares/1). A text-only overlay,
grindline_squares_text.json (format grindline_squares_text/1), replaces the text blocks if present, so the GM's
values (Clock, GEM-165) and the writer's text (Quill, GEM-166) can ship separately. No square is hard-coded here.

Effect vocabulary (see the file's own notes):
  flat     cash, cash_per_tier, joy, clout, cred, hours, shred, burnout, move
  roll     {"die": 6, "results": [{"on": [1, 2], "do": {...}, "text": "..."}]}
  choice   [{"key", "label", "pay": {cash, hours}, "do": {...}, "bot_weight", "text"}]  (a "Walk on" is always added)
  opens    "exchange" | "insurance" | "shop:<name>"  (offers a free visit to that desk window)
  keeps_built_in  the square's older rule (payday, family, audit, trap, shop counter, deed toll) still runs too

Landing rolls use their own RNG (seed * 307 + 11), so squares never shift the season's other dice.
The bump: the seat that just landed may push each other seat on that square back 1d6 squares (once per target per
week, never off a protected square); the bumped seat then resolves the square it lands on, off its own turn
(hours it gains or loses carry into its next week).
"""
from __future__ import annotations

import json
import os
import random
import grindline_board as _GB  # 0.7.5 board: size and road order come from grindline_squares.json
import grindline_rulings0717 as RL  # 0.7.17 rules fixes; RL.on() is None under older rules
import grindline_skills080 as SK
import sys


def _gp():
    return sys.modules.get("grindline_play")


def money(v):
    return f"-${-v:,.0f}" if v < 0 else f"${v:,.0f}"


def load(here):
    """Load grindline_squares.json (+ the text overlay) from the game folder. Returns the dict or None."""
    p = os.path.join(here, "grindline_squares.json")
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as f:
        doc = json.load(f)
    tp = os.path.join(here, "grindline_squares_text.json")
    if os.path.exists(tp):
        try:
            with open(tp, encoding="utf-8") as f:
                over = json.load(f)
            by = {int(s["idx"]): s for s in doc.get("squares", [])}
            for s in over.get("squares", []):
                tgt = by.get(int(s.get("idx", -1)))
                if tgt is not None and isinstance(s.get("text"), dict):
                    _merge_text(tgt, s["text"])
            if isinstance(over.get("bump"), dict):
                doc["bump_text"] = {**doc.get("bump_text", {}), **over["bump"]}
        except (OSError, ValueError, KeyError, TypeError):
            pass
    return doc


_TOKEN_KEYS = ("cash", "joy", "clout", "cred", "hours", "shred", "burnout", "move")


def _tokens(text):
    return {k for k in _TOKEN_KEYS if "{" + k + "}" in str(text or "")}


def _merge_text(tgt, t):
    """Lay a writer's text block over a square. Title and flavour always win. A choice or roll line is used only
    when it fits the GM's numbers: same choice key / same faces, and every number token it shows is one the
    effect really changes (so a line never promises cash on a Joy result). Anything else keeps the GM's line."""
    cur = dict(tgt.get("text") or {})
    if t.get("title"):
        cur["title"] = t["title"]
    if t.get("flavor"):
        cur["flavor"] = list(t["flavor"])
    eff = tgt.get("effect") or {}
    has_roll = isinstance(eff.get("roll"), dict)
    has_choice = isinstance(eff.get("choice"), list)
    flat_keys = {k for k in _TOKEN_KEYS if k in eff}
    if t.get("result"):
        need = _tokens(t["result"])
        if (has_roll or has_choice) and "{roll}" in str(t["result"]):
            cur["result"] = t["result"]
        elif not has_roll and not has_choice and need <= flat_keys:
            cur["result"] = t["result"]
    for qc in t.get("choices") or []:
        for c in eff.get("choice") or []:
            if str(c.get("key")) == str(qc.get("key")) and _tokens(qc.get("text")) <= set((c.get("do") or {}).keys()) \
                    and _tokens(qc.get("text")):
                c["text"] = qc["text"]
                if qc.get("label"):
                    c["label"] = qc["label"]
    for qr in t.get("roll_results") or []:
        for r in ((eff.get("roll") or {}).get("results") or []):
            if sorted(r.get("on") or []) == sorted(qr.get("on") or []) and \
                    _tokens(qr.get("text")) <= set((r.get("do") or {}).keys()) and _tokens(qr.get("text")):
                r["text"] = qr["text"]
    tgt["text"] = cur


class Squares:
    FLAT = ("cash", "cash_per_tier", "joy", "clout", "cred", "hours", "shred", "burnout", "move")

    def __init__(self, doc, seed=1, say=print, ask=input, auto=False, difficulty="thick", desk=None):
        self.doc = doc or {"squares": []}
        self.by_idx = {int(s["idx"]): s for s in self.doc.get("squares", [])}
        self.board = _GB.from_doc(self.doc) if (self.doc.get("board") or {}).get("order") else _GB.BOARD
        self.size = self.board.size
        self.bump_rule = dict((self.doc.get("rules") or {}).get("bump") or {})
        self.bump_text = self.doc.get("bump_text") or {}
        self.rng = random.Random(int(seed if seed is not None else 1) * 307 + 11)
        self.say, self.ask, self.auto = say, ask, bool(auto)
        self.difficulty = difficulty
        self.desk = desk
        self.week = 0
        self.bumped_week = {}        # id(seat) -> week last bumped
        self.log = []                # (week, seat name, text)
        self.last = None             # the last landing result (for the UI and tests)

    # ------------------------------------------------------------------ helpers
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

    def _ask(self, menu, prompt):
        self._set_menu(menu)
        try:
            for o in menu["options"]:
                if o.get("key"):
                    self.say(f"   {o['key']}. {o.get('button_label') or o.get('label')}"
                             + (f"  [{o['disabled_reason']}]" if o.get("disabled") else ""))
            try:
                return (self.ask(prompt) or "").strip().lower()
            except EOFError:
                return ""
        finally:
            self._set_menu(None)

    def _fmt(self, text, vals):
        """Fill {tokens}. Cash shows as $; write "+{cash}" in text for gains and "{cash}" for losses."""
        if not text:
            return ""
        out = str(text)
        for k, v in vals.items():
            if k == "cash" and isinstance(v, (int, float)):
                v = money(v)
            out = out.replace("{" + k + "}", str(v))
        return out.replace("+-", "-")

    def week_open(self, week):
        self.week = int(week)

    def square(self, idx):
        return self.by_idx.get(int(idx))

    # ------------------------------------------------------------------ effects
    def can_pay(self, p, pay, rem_hours):
        if not pay:
            return True
        if pay.get("cash", 0) and p.cash < pay["cash"]:
            return False
        if pay.get("hours", 0) and rem_hours is not None and rem_hours < pay["hours"]:
            return False
        return True

    def gain_words(self, do, p=None):
        """Plain words for a flat effect, with the same numbers apply() will use."""
        out = []
        cash = int(do.get("cash", 0)) + int(do.get("cash_per_tier", 0)) * int(getattr(p, "tier", 1) or 1)
        if cash:
            out.append(f"{'+' if cash > 0 else '-'}${abs(cash)}")
        for key, word in (("joy", "Joy"), ("clout", "Clout"), ("cred", "Credentials")):
            v = int(do.get(key, 0) or 0)
            if v:
                out.append(f"{v:+d} {word}")
        if do.get("shred"):
            out.append(f"clears {int(do['shred'])} clutter card{'s' if int(do['shred']) != 1 else ''}")
        if do.get("burnout"):
            out.append(f"adds {int(do['burnout'])} Burnout card{'s' if int(do['burnout']) != 1 else ''}")
        if do.get("hours"):
            out.append(f"{int(do['hours']):+d}h")
        if do.get("move"):
            out.append(f"move {int(do['move'])} spaces")
        return ", ".join(out)

    def apply(self, p, do, off_turn=False):
        """Apply a flat effect dict. Returns (hours_delta, applied_values)."""
        vals = {}
        hours = 0
        if not do:
            return 0, vals
        if RL.on() is not None and RL.on().is_on("bought_pays_nothing") and hasattr(p, "meters"):
            RL.on().unfit(p, {k: do.get(k, 0) for k in ("joy", "clout", "cred")}, keep=True)
        elif RL.on() is not None and RL.on().pays_when_full() and hasattr(p, "meters"):
            RL.on().spill(p, {k: do.get(k, 0) for k in ("joy", "clout", "cred")})
        cash = int(do.get("cash", 0)) + int(do.get("cash_per_tier", 0)) * int(getattr(p, "tier", 1))
        if cash:
            p.cash += cash
            vals["cash"] = cash
        if do.get("joy"):
            p.bonus_joy = max(-25, min(25, p.bonus_joy + int(do["joy"])))
            vals["joy"] = int(do["joy"])
        if do.get("clout"):
            p.standing = max(0, min(30, p.standing + int(do["clout"])))
            vals["clout"] = int(do["clout"])
        if do.get("cred"):
            p.credentials = max(0, min(100, p.credentials + int(do["cred"])))
            vals["cred"] = int(do["cred"])
        if do.get("shred"):
            if hasattr(p, "shred_clutter"):
                p.shred_clutter(int(do["shred"]))
            vals["shred"] = int(do["shred"])
        if do.get("burnout"):
            for _ in range(int(do["burnout"])):
                if hasattr(p, "add_clutter"):
                    p.add_clutter("burnout")
            vals["burnout"] = int(do["burnout"])
        if do.get("hours"):
            hours += int(do["hours"])
            vals["hours"] = int(do["hours"])
        if do.get("move"):
            p.pos = self.board.step(p.pos, int(do["move"]))
            vals["move"] = int(do["move"])
        if off_turn and hours:
            p.carry_hours = int(getattr(p, "carry_hours", 0)) + hours
            hours = 0
        return hours, vals

    def pay(self, p, pay):
        hours = 0
        if pay.get("cash"):
            p.cash -= int(pay["cash"])
        if pay.get("hours"):
            hours -= int(pay["hours"])
        return hours

    def _bot_choice(self, p, choices, rem_hours):
        best, best_w = None, 0.0
        for c in choices:
            if not self.can_pay(p, c.get("pay") or {}, rem_hours):
                continue
            w = float(c.get("bot_weight", 1.0))
            if w > best_w:
                best, best_w = c, w
        return best

    # ------------------------------------------------------------------ landing
    def land(self, p, idx=None, ctx=None, off_turn=False):
        """Resolve the square p stands on. Returns the change to p's hours this week (off-turn: 0, carried)."""
        ctx = ctx or {}
        idx = int(p.pos if idx is None else idx)
        sq = self.square(idx)
        if not sq:
            return 0
        if sq.get("type") == "property":
            return 0          # 0.7.5: a property square; grindline_property.py handles buy / build / rent
        eff = sq.get("effect") or {}
        sk = SK.of(p)
        if sk is not None:
            eff = sk.square(p, idx, eff)            # 0.8.0: the square as this player gets it
        txt = sq.get("text") or {}
        live = self._live(p) and not off_turn
        rem = ctx.get("rem")
        hours = 0
        lines = []
        vals = {"name": sq.get("name", ""), "square": sq.get("name", "")}
        flavor_l = txt.get("flavor") or []
        flavor = flavor_l[self.rng.randrange(len(flavor_l))] if flavor_l else ""
        # flat part
        flat = {k: eff[k] for k in self.FLAT if k in eff}
        h, v = self.apply(p, flat, off_turn=off_turn)
        hours += h
        vals.update(v)
        # roll table
        roll_n = None
        if isinstance(eff.get("roll"), dict):
            die = int(eff["roll"].get("die", 6))
            _t80 = (f"You were moved to {sq.get('name')}. " if off_turn else "") + f"Roll your d{die} to see what happens here."
            if sk is not None:
                roll_n = sk.square_roll(p, idx, die, sq.get("name", "Roll"), _t80)
                if roll_n is None:
                    roll_n = sk.two_outcomes(p, idx, die, eff["roll"].get("results", []), sq.get("name", "Roll"), _t80)
                if roll_n is None and idx == 24 and sk.rank(p, "street_smarts"):       # a 1 here is trouble on the street
                    roll_n = RL.roll(p, self.rng, die, sq.get("name", "Roll"), _t80)
                    if roll_n == 1 and sk.escape(p, "wildcard", "get out of trouble: a 1 becomes a 2"):
                        roll_n = 2
            if roll_n is None:
                roll_n = RL.roll(p, self.rng, die, sq.get("name", "Roll"), _t80)
            vals["roll"] = roll_n
            for res in eff["roll"].get("results", []):
                if roll_n in res.get("on", []):
                    h, v = self.apply(p, res.get("do") or {}, off_turn=off_turn)
                    hours += h
                    rv = dict(vals)
                    rv.update(v)
                    lines.append(self._fmt(res.get("text", ""), rv))
                    break
        if eff.get("property_draw"):
            _gpm = _gp()
            _prop = getattr(_gpm, "PROPERTY", None) if _gpm is not None else None
            if _prop is not None:
                _dl = _prop.draw(p)     # 0.7.5 event square: a card from the property-event deck
                if _dl:
                    lines.append(_dl)
        res_line = self._fmt(txt.get("result", ""), vals)
        # hand play: nine squares gave or took something their words left out (Pawn & Refurb's $15, the Boardwalk's Joy)
        _t16 = str(txt.get("result", "")).lower()
        _left16 = {k: v2 for k, v2 in flat.items() if k != "move" and v2 and not any(
            w in _t16 for w in {"cash": ("{cash}", "$"), "cash_per_tier": ("{cash}", "$"), "shred": ("clutter", "shred", "clear"),
                                "hours": ("{hours}", "hour"), "cred": ("cred",)}.get(k, (k,)))}
        if _left16:
            res_line = (res_line + " " + self.gain_words(_left16, p) + ".").strip()
        if ctx.get("built_in") and not off_turn:
            lines.append(str(ctx.get("built_in")))      # 0.7.16 r2: what the square's built-in rule just did
        if live and RL.on() is not None:
            _lost81 = RL.on().take_over()[1]            # 0.8.1: what the square gave past the limit; 0.8.4 (Oracle): and what it paid instead
            if _lost81:
                lines.append(_lost81)
        # choice
        picked = None
        choices = eff.get("choice") if isinstance(eff.get("choice"), list) else None
        opens = eff.get("opens")
        shop_obj = getattr(self.desk, "shop", None) if self.desk is not None else None
        if isinstance(opens, str) and opens.startswith("shop:") and shop_obj is not None and idx in shop_obj.by_space:
            opens = None        # the store's own counter already opened on landing (built-in rule): no second visit
        if choices or opens:
            if live:
                picked, open_now = self._ask_landing(p, sq, flavor, res_line, lines, choices or [], opens, rem)
            else:
                picked, open_now = (self._bot_choice(p, choices or [], rem) if not off_turn else None), False
                if off_turn and choices:
                    picked = None   # an off-turn landing never spends the bumped seat's time or money
            if picked:
                hours += self.pay(p, picked.get("pay") or {})
                h, v = self.apply(p, picked.get("do") or {}, off_turn=off_turn)
                hours += h
                cv = dict(vals)
                cv.update(v)
                lines.append(self._fmt(picked.get("text", ""), cv))
                if sk is not None and idx == 2 and (picked.get("pay") or {}).get("cash"):
                    sk.latte(p)
            if live and open_now and self.desk is not None and opens:
                if opens.startswith("shop:") and shop_obj is not None and opens[5:] in shop_obj.shops:
                    shop_obj._visit(p, opens[5:])
                else:
                    kind = "stocks" if opens == "exchange" else ("insurance" if opens == "insurance" else "shop")
                    hours -= int(self.desk.run(p, kind, {"week": self.week, "prices": ctx.get("prices") or {},
                                                         "rem": (rem if rem is not None else 99)}) or 0)
        elif live:
            self._show_landing(p, sq, flavor, res_line, lines)
        result = " ".join(x for x in ([res_line] if (res_line and not choices) else []) + lines if x)
        if not result and (choices or opens):
            result = "Walked on."
        self.last = {"idx": idx, "name": sq.get("name"), "type": sq.get("type"), "roll": roll_n,
                     "choice": (picked or {}).get("key"), "result": result, "hours": hours, "off_turn": off_turn,
                     "seat": getattr(p, "name", "?")}
        self.log.append((self.week, getattr(p, "name", "?"), result))
        self._record(p, {"type": "square", "idx": idx, "name": sq.get("name"), "square_type": sq.get("type"),
                         "roll": roll_n, "choice": (picked or {}).get("label"), "result": result,
                         "off_turn": off_turn,
                         "caption": f"{self._who(p)} landed on {sq.get('name')}: {result}".strip()})
        if not live and getattr(p, "human", False) and result and not self.auto:
            self.say(f" {sq.get('name')}: {result}")
        return hours

    def _landing_menu(self, sq, flavor, res_line, lines, choices, opens, p, rem):
        txt = sq.get("text") or {}
        opts = []
        for c in choices:
            pay = c.get("pay") or {}
            ok = self.can_pay(p, pay, rem)
            cost = " + ".join(([money(pay["cash"])] if pay.get("cash") else []) + ([f"{pay['hours']}h"] if pay.get("hours") else [])) or "free"
            # 0.7.16 r2 (a 12-year-old asks "why would I buy a latte?"): the button says what you get, not only the price.
            gain = self.gain_words(c.get("do") or {}, p)
            if RL.on() is not None and RL.on().is_on("bought_pays_nothing") and gain:        # hand play: $6 for +2 Joy with no room for it
                for k81, w81 in (("joy", "Joy"), ("clout", "Clout"), ("cred", "Credentials")):
                    if int((c.get("do") or {}).get(k81, 0) or 0) > 0 and RL.on().room(p, k81) <= 0:
                        gain = gain.replace(f" {w81}", f" {w81}, but {'yours is' if w81 != 'Credentials' else 'yours are'} full", 1)
            opts.append({"key": c.get("key", ""), "label": c.get("label", ""), "cost": cost,
                         "effect": c.get("text", ""),
                         "button_label": f"{c.get('label', '')} · {cost}" + (f" · {gain}" if gain else ""),
                         "disabled": not ok, "disabled_reason": None if ok else "Not enough cash or hours",
                         "category": "choice"})
        if opens:
            lbl = {"exchange": "Trade at the exchange (free here)", "insurance": "Visit the Insurance Desk (free)"}.get(
                opens, "Go into the shop (free)")
            opts.append({"key": "o", "label": lbl, "cost": "free", "effect": "", "button_label": lbl,
                         "disabled": False, "disabled_reason": None, "category": "open"})
        opts.append({"key": "", "label": "Walk on", "button_label": "Walk on" if (choices or opens) else "Continue",
                     "disabled": False, "disabled_reason": None, "category": "leave"})
        body = " ".join(x for x in [flavor] + lines + ([res_line] if res_line and not choices else []) if x)
        return {"id": "square_land", "title": txt.get("title") or sq.get("name", "Crosstown"),
                "subtitle": body, "input_mode": "buttons", "options": opts,
                "square_idx": int(sq["idx"]), "square_type": sq.get("type"), "district": sq.get("district"),
                "flavor": flavor, "result_lines": lines + ([res_line] if res_line and not choices else [])}

    def _ask_landing(self, p, sq, flavor, res_line, lines, choices, opens, rem):
        menu = self._landing_menu(sq, flavor, res_line, lines, choices, opens, p, rem)
        self.say(f" {menu['title']}: {menu['subtitle']}")
        a = self._ask(menu, " Your move? ")
        if a == "o" and opens:
            return None, True
        hit = next((c for c in choices if str(c.get("key", "")).lower() == a), None)
        if hit and not self.can_pay(p, hit.get("pay") or {}, rem):
            hit = None
        return hit, False

    def _show_landing(self, p, sq, flavor, res_line, lines):
        menu = self._landing_menu(sq, flavor, res_line, lines, [], None, p, None)
        self.say(f" {menu['title']}: {menu['subtitle']}")
        self._ask(menu, " Continue? ")

    # ------------------------------------------------------------------ bump
    def bump_allowed(self, mover, target):
        r = self.bump_rule
        if not r.get("enabled", True) or target is mover:
            return False
        if int(target.pos) in set(int(x) for x in r.get("protected_squares", [0])):
            return False
        if self.bumped_week.get(id(target)) == self.week and int(r.get("max_bumps_per_target_per_week", 1)) <= 1:
            return False
        if getattr(target, "bankrupt", False) or getattr(target, "burnout_lost", False):
            return False
        _gp18 = sys.modules.get("grindline_play")
        if getattr(target, "human", False) and not getattr(mover, "human", False) and hasattr(_gp18, "finishing") and _gp18.finishing():
            return False                                  # 0.7.18: the season is won; nobody bumps you
        return True

    def bot_wants_bump(self, mover, target, ctx):
        pol = self.bump_rule.get("bot_policy") or {}
        if (getattr(target, "human", False) or getattr(target, "person", False)) and self.difficulty in ("story", "easy") and not pol.get("bump_human_on_easy", False):
            return False
        _g = getattr(sys.modules.get("grindline_play"), "G076", None)
        if _g is not None and _g.wants_bump(mover, target):
            return True                                   # 0.7.6: a rival with a grudge bumps its target
        prices = ctx.get("prices") or {}
        dbi = ctx.get("deeds_by_id") or {}
        try:
            mine = mover.net_worth(prices, dbi)
            theirs = target.net_worth(prices, dbi)
        except Exception:
            mine, theirs = getattr(mover, "cash", 0), getattr(target, "cash", 0)
        return theirs >= float(pol.get("bump_if_target_networth_at_least", 0.9)) * max(1.0, mine)

    def bump(self, mover, players, ctx=None):
        """Offer/decide bumps for every other seat on mover's square. Returns [(target, n, new_idx)]."""
        ctx = ctx or {}
        out = []
        here = int(mover.pos)
        for t in players:
            if t is mover or int(getattr(t, "pos", -99)) != here or not self.bump_allowed(mover, t):
                continue
            if self._live(mover):
                want = self._ask_bump(mover, t)
            else:
                want = self.bot_wants_bump(mover, t, ctx)
            if not want:
                continue
            _die = int(self.bump_rule.get("die", 6))
            _gp16 = _gp()
            if self._live(mover) and _gp16 is not None and hasattr(_gp16, "own_roll"):
                n = _gp16.own_roll(mover, self.rng, _die, f"Bump {self._who(t)}",
                                   f"Roll your d{_die}: {self._who(t)} goes back that many squares.")
            else:
                n = self.rng.randint(1, _die)
            frm = here
            t.pos = self.board.step(here, -n)
            self.bumped_week[id(t)] = self.week
            sq_to = self.square(t.pos) or {"name": f"square {t.pos}"}
            path = self.board.path(here, -n)
            vals = {"mover": self._who(mover), "target": self._who(t) if not getattr(t, "human", False) else "you",
                    "n": n, "square": sq_to.get("name")}
            bl = self.bump_text.get("bumper") or ["{mover} bumped {target} back {n} squares to {square}."]
            line = self._fmt(bl[self.rng.randrange(len(bl))], vals)
            if getattr(t, "human", False):
                bd = self.bump_text.get("bumped") or ["{mover} bumped you back {n} squares to {square}."]
                line = self._fmt(bd[self.rng.randrange(len(bd))], dict(vals, square=(self.square(frm) or sq_to).get("name")))      # 0.8.0 (Oracle): the spot that was taken, not where you were sent
                line += f" You are at {sq_to.get('name')} now."
            elif not getattr(mover, "human", False):
                line = f"{self._who(mover)} bumped {self._who(t)} back {n} squares to {sq_to.get('name')}."
            else:                                       # 0.7.8: "You bumps Sloane" read wrong; your own bump in your words
                line = f"You bumped {self._who(t)} back {n} squares to {sq_to.get('name')}."
            line = line.replace("back 1 squares", "back 1 square")
            self._record(t, {"type": "move", "kind": "bump", "from_sq": frm, "to_sq": t.pos, "path": path,
                             "space": sq_to.get("name"), "by": getattr(mover, "name", "?"), "n": n,
                             "caption": line})
            self._record(mover, {"type": "bump", "target": getattr(t, "name", "?"), "n": n, "from_sq": frm,
                                 "to_sq": t.pos, "caption": line})
            self.log.append((self.week, getattr(mover, "name", "?"), line))
            if getattr(mover, "human", False) or getattr(t, "human", False):
                self.say(" " + line)
            # 0.7.16 (GEM-385): a bump is never silent. Your own bump shows its roll at once; a rival's bump on
            # you is kept and shown in a window before your next move (it used to be one line on the ticker).
            if self._live(mover) and _gp16 is not None and hasattr(_gp16, "tell"):
                _gp16.tell(mover, f"You rolled {n}", [line])
            elif self._live(t):
                if not hasattr(self, "pending_bumped"):
                    self.pending_bumped = []
                self.pending_bumped.append((self.week, line))
            out.append((t, n, t.pos))
            _g = getattr(sys.modules.get("grindline_play"), "G076", None)
            if _g is not None:
                _g.on_hit(mover, t, "a bump", kind="bump")   # 0.7.6: bumps start (or settle) grudges
            if self.bump_rule.get("bumped_seat_triggers_square", True):
                self.land(t, t.pos, ctx, off_turn=True)
        return out

    def tell_bumped(self, p):
        """0.7.16: before a live player's move, show every bump rivals landed on them since their last turn."""
        if not self._live(p):
            return
        gp = _gp()
        # 0.7.16 r2 (hand play): a rival's Clown swapped my piece twelve squares away and nothing said so. Moves by
        # travellers are told here too, as their own notice (id notice_r2: its Continue press is never stored, so
        # a save from the first 0.7.16 build still replays press for press).
        pend2 = list(getattr(self, "pending_moved_r2", []) or [])
        if pend2:
            self.pending_moved_r2 = []
            if gp is not None and hasattr(gp, "tell"):
                gp.tell(p, "Your piece was moved", [ln for _w, ln in pend2], menu_id="notice_r2")
        pend = list(getattr(self, "pending_bumped", []) or [])
        if not pend:
            return
        self.pending_bumped = []
        if gp is not None and hasattr(gp, "tell"):
            gp.tell(p, "Your piece was moved", [ln for _w, ln in pend], menu_id="square_bumped_notice")

    def _ask_bump(self, mover, t):
        nm = self._who(t)
        menu = {"id": "square_bump", "title": f"{nm} is on your square",
                "subtitle": f"Bump {nm} back 1 to 6 squares? The die says how far.",
                "input_mode": "buttons",
                "options": [{"key": "b", "label": f"Bump {nm}", "cost": "free", "effect": "back 1 to 6 squares",
                             "button_label": f"Bump {nm} back 1 to 6 squares", "disabled": False, "disabled_reason": None,
                             "category": "bump", "target": getattr(t, "name", "?")},
                            {"key": "", "label": "Leave them be", "button_label": "Leave them be",
                             "disabled": False, "disabled_reason": None, "category": "leave"}],
                "target": getattr(t, "name", "?")}
        return self._ask(menu, " Bump? ") == "b"

#!/usr/bin/env python3
"""GRINDLINE 0.7.10 travellers (GEM-213; Michael, Dec 20).

Five townsfolk walk the road a few squares every week, where everyone can see them coming:

  Postman        good news: draw 2 cards, or pick a cash bonus, a delivered shop item, or a tip on a rival's plans
  Clown          chaos: swap squares with another player, or pass every hand one seat to the left
  Tax Collector  the squeeze: 10% of cash or a fee per owned lot, whichever is more; insurance or an accountant halves it
  Bandit         takes your best card and you skip next week's move; a Bike Lock or a Bodyguard stops him
  Ice Cream Man  +2 Joy and one Burnout cleared for a small fee; anyone within 3 squares can pay for +1 Joy

Numbers and words live in grindline_travellers.json (Clock GEM-214 and Quill GEM-215 own them; the file in the
build holds Claude's placeholders). The engine calls week_open() on Monday, skip_move() before each commute and
land() after each landing. The 3D layer (grindline_ui0710.py) draws them from `pos` and shows each meeting's window.
"""
from __future__ import annotations

import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RARITY_RANK = {"rare": 5, "path": 4, "signature": 4, "uncommon": 3, "common": 2, "perk": 2, "starter": 1}


TEXT_IDS = {"tax_collector": "tax_man"}   # Quill's ids -> the game's


def load(here=None):
    """grindline_travellers.json (numbers, Clock GEM-214) with Quill's grindline_travellers_text.json (GEM-215) laid
    over it: each traveller gets a "text" block (names, hellos, landing lines and the rest) and the counters get
    Quill's names and descriptions. A missing text file leaves the placeholder words in place."""
    try:
        with open(os.path.join(here or HERE, "grindline_travellers.json"), "r", encoding="utf-8") as fh:
            doc = json.load(fh)
    except Exception:
        return None
    try:
        with open(os.path.join(here or HERE, "grindline_travellers_text.json"), "r", encoding="utf-8") as fh:
            tx = json.load(fh)
    except Exception:
        tx = {}
    by = {TEXT_IDS.get(k, k): v for k, v in (tx.get("travellers") or {}).items()}
    for t in doc.get("travellers") or []:
        q = by.get(t["id"])
        if not q:
            continue
        t["text"] = q
        if q.get("title"):
            t["name"] = q["title"]
        if q.get("name"):
            t["person"] = q["name"]
        if q.get("hello"):
            t["hello"] = q["hello"]
        if q.get("letters"):
            t["letters"] = list(q["letters"])
    shop = tx.get("shop_items") or {}
    for c in doc.get("counters") or []:
        q = shop.get(c["id"])
        if q:
            c.update({k: v for k, v in q.items() if k in ("name", "desc", "flavor")})
    return doc


def money(n):
    n = int(round(n))
    return f"-${abs(n):,}" if n < 0 else f"${n:,}"


def _gp():
    return sys.modules.get("grindline_play")


def _board():
    m = sys.modules.get("grindline_board")
    return getattr(m, "BOARD", None) if m is not None else None


class Travellers:
    def __init__(self, doc, seed=1, say=print, ask=input, auto=False, difficulty="thick"):
        self.doc = doc or {}
        self.rules = dict(self.doc.get("rules") or {})
        self.list = [dict(t) for t in (self.doc.get("travellers") or [])]
        self.by_id = {t["id"]: t for t in self.list}
        self.counters = {c["id"]: c for c in (self.doc.get("counters") or [])}
        self.rng = random.Random(int(seed if seed is not None else 1) * 733 + 41)
        self.say, self.ask, self.auto = say, ask, bool(auto)
        self.difficulty = difficulty
        self.week = 0
        b = _board()
        self.pos = {}
        for t in self.list:
            sq = int(t.get("start_square", 0))
            self.pos[t["id"]] = b.norm(sq) if b is not None else sq
        self.met = set()                 # (week, traveller id, id(seat)) already resolved this week
        self.skip = {}                   # id(seat) -> week whose move is skipped
        self.guard_until = {}            # id(seat) -> last week the Bodyguard works
        self.lock_seen = {}              # id(seat) -> True while an unspent Bike Lock is owned
        self.log = []                    # (week, text)
        self.counts = {t["id"]: 0 for t in self.list}
        self.blocked = 0
        self.last = None                 # last meeting, for the 3D window
        self._counters_added = False

    # ------------------------------------------------------------------ helpers
    def _live(self, p):
        gp = _gp()
        return bool(getattr(p, "human", False) and not self.auto and (gp is None or not gp.PLAY.get("auto")))

    def _who(self, p):
        return "You" if getattr(p, "human", False) else str(getattr(p, "name", "Someone")).split()[0]

    def _record(self, p, ev):
        gp = _gp()
        if gp is not None and hasattr(gp, "record_event"):
            try:
                gp.record_event(p, ev)
            except Exception:
                pass

    def _set_menu(self, menu):
        gp = _gp()
        if gp is not None and hasattr(gp, "set_menu"):
            gp.set_menu(menu)

    def _q(self, t, key, **vals):
        """One of Quill's lines for this traveller (GEM-215) with its {placeholders} filled, or "" if none."""
        v = (t.get("text") or {}).get(key)
        if isinstance(v, list):
            v = v[self.rng.randrange(len(v))] if v else ""
        out = str(v or "")
        for k, x in vals.items():
            out = out.replace("{" + k + "}", str(x))
        return out if "{" not in out else ""

    def _line(self, t, key="lines"):
        v = t.get(key)
        if isinstance(v, list):
            return v[self.rng.randrange(len(v))] if v else ""
        return str(v or "")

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

    def _news(self):
        gp = _gp()
        n = getattr(gp, "NEWS", None) if gp is not None else None
        return n if (n is not None and getattr(n, "enabled", True)) else None

    def add_counters_to_shops(self):
        """Bike Lock, Bodyguard and Accountant join the Herald's counters, so the shops sell them."""
        n = self._news()
        if n is None or self._counters_added:
            return
        for cid, c in self.counters.items():
            n.counters.setdefault(cid, dict(c))
        self._counters_added = True

    def owns(self, p, cid):
        n = self._news()
        return bool(n is not None and cid in n.player_counters(p))

    def _spend_counter(self, p, cid):
        n = self._news()
        if n is not None:
            n.owned_counters.get(id(p), set()).discard(cid)

    def _district(self, sq):
        try:
            sp = (getattr(self, "spaces", None) or [])[int(sq)]
        except Exception:
            sp = None
        return (sp or {}).get("district") or (sp or {}).get("name") or f"square {sq}"

    def _sqname(self, sq):
        try:
            sp = (getattr(self, "spaces", None) or [])[int(sq)]
        except Exception:
            sp = None
        return (sp or {}).get("name") or f"square {sq}"

    def _gate_line(self, key, sq, default):
        """0.7.12: Quill's Security Gate line for the lot on this square (GEM-225), or the default."""
        try:
            import json as _j
            with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "grindline_visits_lottery_text.json"),
                      encoding="utf-8") as fh:
                line = ((_j.load(fh).get("visits") or {}).get("security_gate") or {}).get(key)
            gp = _gp()
            pr = getattr(gp, "PROPERTY", None) if gp is not None else None
            lot = pr.by_front.get(int(sq)) if pr is not None else None
            if not line or lot is None:
                return default
            return line.replace("{lot}", pr.lot_name(lot)).replace("{owner}", pr._who(pr.owner.get(lot["id"])))
        except Exception:
            return default

    def _gated(self, sq):
        """A lot with a Gate add-on (0.7.11 improvements) keeps the Clown's and Bandit's swaps out."""
        gp = _gp()
        pr = getattr(gp, "PROPERTY", None) if gp is not None else None
        try:
            fn = getattr(pr, "is_gated", None)
            return bool(fn(int(sq))) if fn else False
        except Exception:
            return False

    def where_line(self):
        """Design note (Dec 20): each traveller reports where it ends its week. One line, not five."""
        bits = []
        for t in self.list:
            bits.append(f"{t.get('name', t['id'])} at {self._sqname(self.pos[t['id']])}")
        return "On the road: " + "; ".join(bits) + "."

    def at(self, sq):
        return [t for t in self.list if int(self.pos.get(t["id"], -1)) == int(sq)]

    def state(self):
        return {"week": self.week, "pos": dict(self.pos), "counts": dict(self.counts), "blocked": self.blocked}

    # ------------------------------------------------------------------ Monday
    def _steps(self, t):
        m = t.get("move") or {}
        kind = m.get("kind", "fixed")
        if kind == "d6":
            n = self.rng.randint(1, 6)
        elif kind == "2d4":
            n = self.rng.randint(1, 4) + self.rng.randint(1, 4)
        else:
            n = int(m.get("n", 3))
        d = m.get("dir", 1)
        if d == "either":
            d = self.rng.choice((-1, 1))
        return n * (1 if int(d) >= 0 else -1)

    def week_open(self, week, players=None):
        self.week = int(week)
        self.add_counters_to_shops()
        for p in players or []:
            # a Bodyguard bought last week starts its four weeks now
            if self.owns(p, "cnt_bodyguard") and id(p) not in self.guard_until:
                self.guard_until[id(p)] = self.week + int(self.counters.get("cnt_bodyguard", {}).get("weeks", 4)) - 1
            if id(p) in self.guard_until and self.week > self.guard_until[id(p)]:
                self._spend_counter(p, "cnt_bodyguard")
                self.guard_until.pop(id(p), None)
            if not getattr(p, "human", False):
                self._bot_shop(p)
        if self.week < int(self.rules.get("start_week", 2)):
            return
        b = _board()
        live = [q for q in (players or []) if not getattr(q, "bankrupt", False)]
        gp0 = _gp()
        g76 = getattr(gp0, "G076", None) if gp0 is not None else None
        if g76 is not None and hasattr(g76, "in_clinic"):       # 0.7.11: nobody chases a seat in a Clinic Stay
            live = [q for q in live if not g76.in_clinic(q, self.week)] or live
        ranked = sorted(live, key=self._worth)
        trailer = ranked[0] if len(ranked) >= 2 else None
        leader = ranked[-1] if len(ranked) >= 2 else None
        lean = self.rules.get("lean", {"postman": "trailer", "ice_cream_man": "trailer", "tax_man": "leader",
                                       "bandit": "leader"})
        brink = [q for q in (getattr(self, "brink", None) or []) if q in live]
        for t in self.list:
            k = self._steps(t)
            here = self.pos[t["id"]]
            # Gandor's fix 3 (Michael, Dec 20): the good ones drift toward whoever is behind, the squeeze toward the
            # leader. A traveller may stop one square short or one long of its roll to get closer.
            aim = {"trailer": trailer, "leader": leader}.get(lean.get(t["id"]))
            if brink and t["id"] == "tax_man":
                aim = brink[0]            # 0.7.11 Gandor fix 1: the Tax Collector heads for whoever is On the Brink
            if aim is not None and b is not None and k != 0:
                sgn = 1 if k > 0 else -1
                cands = [k - sgn, k, k + sgn] if abs(k) > 1 else [k, k + sgn]
                taken = [v for kk, v in self.pos.items() if kk != t["id"]]
                # 0.7.11: no more than two travellers end the week on one square
                k = min(cands, key=lambda c: (taken.count(b.step(here, c)) >= 2,
                                              b.dist(b.step(here, c), int(getattr(aim, "pos", 0))), abs(c - k)))
            self.pos[t["id"]] = b.step(here, k) if b is not None else (here + k) % 40
            self.log.append((self.week, f"{t['id']} -> {self.pos[t['id']]}"))
        gp = _gp()
        if gp is not None and getattr(gp, "PLAY", {}).get("on") and self.list:
            self.say(f" Ticker: {self.where_line()}")

    def _worth(self, p):
        gp = _gp()
        try:
            return float(p.net_worth(gp.PLAY.get("prices") or {}, gp.PLAY.get("deeds_by_id") or {}))
        except Exception:
            return float(getattr(p, "cash", 0))

    def _bot_shop(self, p):
        """Bots can't visit the Herald's counter, so they buy a Bike Lock when the Bandit is near and cash is easy."""
        n = self._news()
        if n is None:
            return
        lock = self.counters.get("cnt_bike_lock")
        if not lock or self.owns(p, "cnt_bike_lock") or self.owns(p, "cnt_bodyguard"):
            return
        bandit = self.pos.get("bandit")
        b = _board()
        near = bandit is not None and b is not None and b.dist(int(getattr(p, "pos", 0)), int(bandit)) <= 8
        if near and getattr(p, "cash", 0) >= lock["retail"] * 5:
            p.cash -= lock["retail"]
            n.grant_counter(p, "cnt_bike_lock")
            self.log.append((self.week, f"{self._who(p)} bought a lock"))

    # ------------------------------------------------------------------ the commute
    def skip_move(self, p, week=None):
        wk = int(self.week if week is None else week)
        if self.skip.get(id(p)) == wk:
            self.skip.pop(id(p), None)
            self._record(p, {"type": "event", "kind": "traveller_skip", "caption": f"{self._who(p)} stayed put this week (the Bandit)."})
            if self._live(p):
                self.say(" You spend the week sorting out the police report. Your piece stays put.")
            return True
        return False

    def land(self, p, sq=None, ctx=None, players=None):
        """Meet every traveller on this square once a week. Returns the change in hours (always 0 for now)."""
        sq = int(p.pos if sq is None else sq)
        players = list(players or [])
        hours = 0
        for t in self.at(sq):
            key = (self.week, t["id"], id(p))
            if key in self.met:
                continue
            self.met.add(key)
            self.counts[t["id"]] = self.counts.get(t["id"], 0) + 1
            fn = getattr(self, "_meet_" + t["id"], None)
            if callable(fn):
                try:
                    hours += int(fn(p, t, players, ctx or {}) or 0)
                except Exception as exc:          # a traveller must never stop a turn
                    self.log.append((self.week, f"error {t['id']}: {exc}"))
        return hours

    def _open(self, p, t, lines, options, prompt, default=None):
        """Show one meeting. Live seats get a window (3D) or a numbered list (text); bots pick on their own."""
        self.last = {"traveller": t["id"], "name": t.get("name"), "who": self._who(p), "lines": list(lines), "week": self.week}
        if not self._live(p):
            return None
        who = f"{t['person']}, {t.get('name', '')}" if t.get("person") else t.get("name", "A traveller")
        self.say(f" ON THE ROAD  {who}")
        for ln in lines:
            if ln:
                self.say(f" {ln}")
        if not options:
            menu = {"id": "traveller_meet", "traveller": t["id"], "title": t.get("name", "Traveller"),
                    "subtitle": " ".join(x for x in lines if x), "input_mode": "buttons", "art": t.get("art"),
                    "options": [{"key": "", "label": "Carry on", "button_label": "Carry on", "disabled": False,
                                 "disabled_reason": None, "category": "leave"}]}
            self._ask(menu, " (Enter to carry on) ")
            return ""
        menu = {"id": "traveller_meet", "traveller": t["id"], "title": t.get("name", "Traveller"),
                "subtitle": " ".join(x for x in lines if x), "input_mode": "buttons", "art": t.get("art"),
                "options": options}
        keys = [o["key"] for o in options if o.get("key") and not o.get("disabled")]
        for _try in range(6):
            a = self._ask(menu, prompt)
            if a in keys:
                return a
            if a == "":
                # Enter or Esc never traps you: it takes the window's own leave option, else its gentle default
                if "" in [o.get("key") for o in options]:
                    return ""
                return default if default in keys else (keys[0] if keys else "")
            if not keys:
                return ""
            self.say("   Pick one of the numbers.")
        return default if default in keys else (keys[0] if keys else "")

    # ------------------------------------------------------------------ Postman
    def _rival_tip(self, p, players):
        rivals = [q for q in players if q is not p and not getattr(q, "bankrupt", False)]
        if not rivals:
            return "No one else is on the road this week."
        q = max(rivals, key=lambda r: getattr(r, "cash", 0))
        cards = [c for c in (q.hand or []) if c.get("type") != "clutter"]
        if cards:
            best = max(cards, key=lambda c: (RARITY_RANK.get(str(c.get("rarity", "")).lower(), 2), int(c.get("hours", 0) or 0)))
            tip = self._q(self.by_id.get("postman") or {}, "rival_tip_patterns", rival=self._who(q),
                          plan=f"play {best.get('name', 'something good')} this week")
            return tip or f"{self._who(q)} is holding {best.get('name', 'something good')} and plans to play it this week."
        return f"{self._who(q)} has an empty hand this week. Now's your chance."

    def _meet_postman(self, p, t, players, ctx):
        gp = _gp()
        letter = self._line(t, "letters")
        bonus = int(t.get("bonus_cash", 120))
        try:                                    # 0.7.11 Gandor fix 3 (Clock): last place gets a bigger cheque
            live = [q for q in players if not getattr(q, "bankrupt", False)]
            if len(live) >= 2 and min(live, key=self._worth) is p:
                bonus = int(round(bonus * float(self.rules.get("postman_last_place_mult", 1.5))))
        except Exception:
            pass
        n_draw = int(t.get("draw", 2))
        opts = [
            {"key": "1", "label": f"Open the parcel: draw {n_draw} cards", "button_label": f"Draw {n_draw} cards",
             "effect": "two more cards this week", "disabled": False, "disabled_reason": None},
            {"key": "2", "label": f"Cash the cheque: +{money(bonus)}", "button_label": f"Bonus cheque +{money(bonus)}",
             "effect": "cash now", "disabled": False, "disabled_reason": None},
            {"key": "3", "label": "Read the note about a rival", "button_label": "A tip on a rival's plans",
             "effect": "see what the leader is holding", "disabled": False, "disabled_reason": None},
        ]
        a = self._open(p, t, [t.get("hello", ""), letter], opts, " Which part of the letter? ", default="2")
        if a is None:                                   # bots take cards when the hand is thin, else the cash
            a = "1" if len(getattr(p, "hand", []) or []) <= 4 else "2"
        if a == "1":
            deck = getattr(gp, "DECK", None) if gp is not None else None
            before = len(p.hand)
            if deck is not None and hasattr(deck, "draw"):
                deck.draw(p, n_draw)
            else:
                for _ in range(n_draw):
                    if p.deck:
                        p.hand.append(p.deck.pop())
            cap = f"{self._who(p)} met the Postman and drew {len(p.hand) - before} cards."
        elif a == "3":
            tip = self._rival_tip(p, players)
            if self._live(p):
                self.say(f"   The note says: {tip}")
            cap = f"{self._who(p)} met the Postman and read a tip: {tip}"
        else:
            p.cash += bonus
            cap = f"{self._who(p)} met the Postman and cashed a cheque (+{money(bonus)})."
            note = self._q(t, "bonus_notes", cash=money(bonus))
            if note and self._live(p) and "{item}" not in note:
                self.say(f"   {note}")
        self._record(p, {"type": "event", "kind": "traveller", "traveller": "postman", "caption": cap})
        return 0

    # ------------------------------------------------------------------ Clown
    def _meet_clown(self, p, t, players, ctx):
        others = [q for q in players if q is not p and not getattr(q, "bankrupt", False)]
        if not others:
            return 0
        opts = []
        for i, q in enumerate(others, 1):
            gated = self._gated(getattr(q, "pos", 0)) or self._gated(getattr(p, "pos", 0))
            where = self._sqname(getattr(q, "pos", 0))
            opts.append({"key": str(i), "label": f"Swap squares with {self._who(q)} (at {where}, ${int(getattr(q, 'cash', 0)):,})",
                         "button_label": f"Swap with {self._who(q)}", "effect": f"you move to {where}; no landing",
                         "disabled": gated, "disabled_reason": "behind a gate" if gated else None})
        sh = str(len(others) + 1)
        opts.append({"key": sh, "label": "Pass every hand one seat to the left", "button_label": "Pass every hand left",
                     "effect": "everyone gets a new hand", "disabled": False, "disabled_reason": None})
        a = self._open(p, t, [t.get("hello", ""), self._line(t)], opts, " What does the Clown do? ", default=sh)
        if a is None:
            # bots: behind the leader, swap with the leader; otherwise pass the hands (harmless chaos)
            gp = _gp()
            try:
                lead = max(others, key=lambda q: q.cash)
                a = str(others.index(lead) + 1) if lead.cash > p.cash * 1.25 else sh
            except Exception:
                a = sh
        if a == sh:
            seats = [q for q in players if not getattr(q, "bankrupt", False)]
            # 0.7.11 Gandor fix 3 (Clock): everyone keeps one card of their choice before the hands move
            kept = {}
            for q in seats:
                hand = [c for c in (q.hand or [])]
                if not hand:
                    continue
                if self._live(q):
                    kopts = [{"key": str(i), "label": str(c.get("name", c.get("id", "card"))),
                              "button_label": str(c.get("name", c.get("id", "card"))), "effect": "you keep this one",
                              "disabled": False, "disabled_reason": None} for i, c in enumerate(hand[:9], 1)]
                    ka = self._open(q, t, ["Before the hands move, keep one card."], kopts, " Keep which card? ", default="1")
                    try:
                        kc = hand[int(ka) - 1]
                    except Exception:
                        kc = hand[0]
                else:
                    good = [c for c in hand if c.get("type") not in ("clutter",) and c.get("id") not in ("burnout", "hangry")]
                    kc = max(good or hand, key=lambda c: float(c.get("pay", c.get("cash", 0)) or 0))
                kept[id(q)] = kc
                q.hand = [c for c in hand if c is not kc]
            hands = [list(q.hand) for q in seats]
            for i, q in enumerate(seats):
                q.hand = hands[i - 1]               # each seat gets the hand on its right: passed left
                if id(q) in kept:
                    q.hand.append(kept[id(q)])
            cap = f"The Clown passed every hand one seat to the left ({self._who(p)}'s doing)."
            if self._live(p):
                src = seats[seats.index(p) - 1]
                ql = self._q(t, "shuffle_lines")
                if ql:
                    self.say(f" {ql}")
                self.say(f" Every hand moves one seat left. You now hold {self._who(src)}'s {len(p.hand)} cards.")
        else:
            q = others[int(a) - 1]
            if self._gated(q.pos) or self._gated(p.pos):
                if self._live(p):
                    self.say(" " + self._gate_line("clown_turned_away", p.pos if self._gated(p.pos) else q.pos,
                                                   "The Clown tries the gate, shrugs and honks off."))
                return 0
            # a swap is not a landing: nobody resolves the square they are moved onto
            p.pos, q.pos = q.pos, p.pos
            cap = f"The Clown swapped {self._who(p)} and {self._who(q)}."
            if self._live(p):
                ql = self._q(t, "swap_lines", player="You", other=self._who(q), square=self._sqname(p.pos))
                if ql:
                    self.say(f" {ql}")
                self.say(f" You and {self._who(q)} trade places. You're now at {self._sqname(p.pos)}; it doesn't count as a landing.")
            self._record(q, {"type": "move", "kind": "traveller_swap", "from_sq": p.pos, "to_sq": q.pos, "path": [q.pos],
                             "caption": cap})
            self._record(p, {"type": "move", "kind": "traveller_swap", "from_sq": q.pos, "to_sq": p.pos, "path": [p.pos],
                             "caption": cap})
        self._record(p, {"type": "event", "kind": "traveller", "traveller": "clown", "caption": cap})
        return 0

    # ------------------------------------------------------------------ Tax Collector
    def _lots_owned(self, p):
        gp = _gp()
        pr = getattr(gp, "PROPERTY", None) if gp is not None else None
        if pr is None:
            return 0
        if getattr(pr, "ext", None) is not None:
            return pr.ext.tax_lots(p)          # 0.7.11: a Villa counts as two lots
        return sum(1 for o in pr.owner.values() if o is p)

    def _insured(self, p):
        gp = _gp()
        s62 = getattr(gp, "SYS062", None) if gp is not None else None
        try:
            return bool(s62 is not None and s62.S(p).get("policies"))
        except Exception:
            return False

    def tax_due(self, p, t=None):
        t = t or self.by_id.get("tax_man") or {}
        amt = max(float(t.get("pct_cash", 0.10)) * max(0.0, float(p.cash)), float(t.get("per_lot", 40)) * self._lots_owned(p))
        amt = min(amt, float(t.get("cap", 600)))
        halved = self._insured(p) or self.owns(p, "cnt_accountant")
        if halved:
            amt *= 0.5
        return int(round(amt)), halved

    def _meet_tax_man(self, p, t, players, ctx):
        amt, halved = self.tax_due(p, t)
        lines = [t.get("hello", ""), self._q(t, "landing_lines", cash=money(amt)) or self._line(t)]
        if halved:
            lines.append(self._q(t, "halved_lines", cash=money(amt)) or t.get("halved_line", ""))
        lines.append(f"He takes {money(amt)}" + (" (halved)." if halved else "."))
        self._open(p, t, lines, [], "")
        p.cash -= amt
        self._record(p, {"type": "event", "kind": "traveller", "traveller": "tax_man", "amount": -amt,
                         "caption": f"The Tax Collector took {money(amt)} from {self._who(p)}" + (" (halved)." if halved else ".")})
        return 0

    # ------------------------------------------------------------------ Bandit
    def best_card(self, p):
        best, where = None, None
        for pile_name in ("hand", "deck", "discard"):
            for c in getattr(p, pile_name, []) or []:
                if c.get("type") == "clutter" or c.get("id") in ("burnout", "hangry"):
                    continue
                k = (RARITY_RANK.get(str(c.get("rarity", "")).lower(), 2), int(c.get("hours", 0) or 0))
                if best is None or k > best[0]:
                    best, where = (k, c), pile_name
        return (best[1], where) if best else (None, None)

    def _meet_bandit(self, p, t, players, ctx):
        if self.guard_until.get(id(p), -1) >= self.week or self.owns(p, "cnt_bodyguard"):
            self.blocked += 1
            self._open(p, t, [t.get("hello", ""), self._q(t, "blocked_bodyguard") or t.get("guard_line", "")], [], "")
            self._record(p, {"type": "event", "kind": "traveller", "traveller": "bandit", "blocked": "bodyguard",
                             "caption": f"{self._who(p)}'s Bodyguard sent the Bandit packing."})
            return 0
        if self._gated(getattr(p, "pos", 0)):
            self.blocked += 1
            self._open(p, t, [t.get("hello", ""), self._gate_line("bandit_turned_away", getattr(p, "pos", 0),
                                                                  "He rattles the gate, thinks better of it and slinks off.")], [], "")
            self._record(p, {"type": "event", "kind": "traveller", "traveller": "bandit", "blocked": "gate",
                             "caption": f"A gate kept the Bandit away from {self._who(p)}."})
            return 0
        if self.owns(p, "cnt_bike_lock"):
            self.blocked += 1
            self._spend_counter(p, "cnt_bike_lock")
            self._open(p, t, [t.get("hello", ""), self._q(t, "blocked_bike_lock") or t.get("lock_line", "")], [], "")
            self._record(p, {"type": "event", "kind": "traveller", "traveller": "bandit", "blocked": "lock",
                             "caption": f"{self._who(p)}'s Bike Lock stopped the Bandit (the lock is spent)."})
            return 0
        card, pile = self.best_card(p)
        name = card.get("name", "a card") if card else None
        if card is not None:
            getattr(p, pile).remove(card)
        self.skip[id(p)] = self.week + 1
        ql = self._q(t, "landing_lines", card=name) if name else ""
        lines = [t.get("hello", ""), ql or self._line(t)]
        if not ql:
            lines.append(f"He took {name}." if name else "Your pockets were empty, so he took your afternoon instead.")
        lines.append(t.get("skip_line", ""))
        self._open(p, t, lines, [], "")
        self._record(p, {"type": "event", "kind": "traveller", "traveller": "bandit", "card": name,
                         "caption": f"The Bandit took {name or 'nothing'} from {self._who(p)}; they skip next week's move."})
        return 0

    # ------------------------------------------------------------------ Ice Cream Man
    def _clear_burnout(self, p, n=1):
        removed = 0
        for pile in (p.hand, p.discard, p.deck):
            i = 0
            while i < len(pile) and removed < n:
                if pile[i].get("id") == "burnout":
                    pile.pop(i)
                    removed += 1
                else:
                    i += 1
        return removed

    # ------------------------------------------------------------------ Newspaper Boy (Michael, Dec 20)
    def _apply_headline(self, p, card):
        bits = []
        c = int(card.get("cash", 0) or 0)
        if c:
            p.cash += c
            bits.append(("+" if c > 0 else "-") + money(abs(c)))
        j = int(card.get("joy", 0) or 0)
        if j:
            p.bonus_joy = max(-10, getattr(p, "bonus_joy", 0) + j)
            bits.append(f"{j:+d} Joy")
        k = int(card.get("clout", 0) or 0)
        if k:
            p.standing = max(0, getattr(p, "standing", 0) + k)
            bits.append(f"{k:+d} Clout")
        cr = int(card.get("credentials", 0) or 0)
        if cr:
            p.credentials = min(100, getattr(p, "credentials", 0) + cr)
            bits.append(f"+{cr} Credentials")
        for _ in range(int(card.get("burnout", 0) or 0)):
            if hasattr(p, "add_clutter"):
                p.add_clutter("burnout")
            bits.append("a Burnout card")
        if card.get("clear_burnout") and self._clear_burnout(p, int(card["clear_burnout"])):
            bits.append("a Burnout gone")
        n = int(card.get("draw", 0) or 0)
        if n:
            gp = _gp()
            deck = getattr(gp, "DECK", None) if gp is not None else None
            before = len(p.hand)
            if deck is not None and hasattr(deck, "draw"):
                deck.draw(p, n)
            else:
                for _ in range(n):
                    if p.deck:
                        p.hand.append(p.deck.pop())
            bits.append(f"drew {len(p.hand) - before}")
        return ", ".join(bits) or "no change"

    def _meet_paperboy(self, p, t, players, ctx):
        deck = self.doc.get("headline_deck") or []
        if not deck:
            return 0
        if not getattr(self, "_hl_pile", None):
            self._hl_pile = list(deck)
            self.rng.shuffle(self._hl_pile)
        card = self._hl_pile.pop()
        what = self._apply_headline(p, card)
        self.counts["headline_good" if card.get("good") else "headline_bad"] = \
            self.counts.get("headline_good" if card.get("good") else "headline_bad", 0) + 1
        lines = [t.get("hello", ""), f"HEADLINE: {card.get('title', '')}", str(card.get("text", "")), f"({what})",
                 t.get("headline_line", "")]
        self._open(p, t, lines, [], "")
        # the story runs in next Monday's Herald
        gp = _gp()
        news = getattr(gp, "NEWS", None) if gp is not None else None
        if news is not None and hasattr(news, "queue_brief"):
            news.queue_brief(self.week + 1, f"{card.get('title', '').title()}: {self._who(p)} ({what}).", good=bool(card.get("good")))
        self._record(p, {"type": "event", "kind": "traveller", "traveller": "paperboy", "headline": card.get("id"),
                         "good": bool(card.get("good")), "caption": f"Newspaper Boy: {card.get('title', '')} for {self._who(p)} ({what})."})
        return 0

    def _meet_ice_cream_man(self, p, t, players, ctx):
        fee, joy = int(t.get("fee", 15)), int(t.get("joy", 2))
        can = p.cash >= fee
        opts = [{"key": "1", "label": f"Buy a cone ({money(fee)}): +{joy} Joy, clears a Burnout",
                 "button_label": f"Buy a cone · {money(fee)} · +{joy} Joy", "effect": "and one Burnout card goes",
                 "disabled": not can, "disabled_reason": None if can else "Not enough cash"},
                {"key": "", "label": "Wave and walk on", "button_label": "Wave and walk on", "disabled": False,
                 "disabled_reason": None, "category": "leave"}]
        a = self._open(p, t, [self._q(t, "jingle") or t.get("hello", ""), t.get("hello", "") if self._q(t, "jingle") else self._line(t)],
                       opts, " A cone? (1, or Enter to walk on) ")
        if a is None:
            a = "1" if can else ""
        if a == "1" and can:
            p.cash -= fee
            p.bonus_joy = getattr(p, "bonus_joy", 0) + joy
            gone = self._clear_burnout(p, int(t.get("clear_burnout", 1)))
            self._record(p, {"type": "event", "kind": "traveller", "traveller": "ice_cream_man",
                             "caption": f"{self._who(p)} bought a cone (+{joy} Joy" + (", a Burnout gone)." if gone else ").")})
        # the crowd: everyone else close by can buy one too
        b = _board()
        rad, cfee, cjoy = int(t.get("crowd_radius", 3)), int(t.get("crowd_fee", 10)), int(t.get("crowd_joy", 1))
        here = int(self.pos.get(t["id"], p.pos))
        for q in players:
            if q is p or getattr(q, "bankrupt", False) or b is None:
                continue
            if b.dist(int(q.pos), here) > rad or q.cash < cfee:
                continue
            if self._live(q):
                menu = {"id": "traveller_crowd", "traveller": t["id"], "title": t.get("name", "Ice Cream Man"),
                        "subtitle": self._q(t, "crowd_line", cash=money(cfee), joy=cjoy)
                                    or f"The jingle carries. A cone for {money(cfee)}? (+{cjoy} Joy)", "input_mode": "buttons",
                        "art": t.get("art"),
                        "options": [{"key": "1", "label": f"Run over ({money(cfee)}, +{cjoy} Joy)", "button_label": f"Run over · {money(cfee)}",
                                     "disabled": False, "disabled_reason": None},
                                    {"key": "", "label": "Not today", "button_label": "Not today", "disabled": False,
                                     "disabled_reason": None, "category": "leave"}]}
                want = self._ask(menu, " Run over for a cone? (1, or Enter) ") == "1"
            else:
                want = q.cash >= cfee * 20
            if want:
                q.cash -= cfee
                q.bonus_joy = getattr(q, "bonus_joy", 0) + cjoy
                self._record(q, {"type": "event", "kind": "traveller", "traveller": "ice_cream_man",
                                 "caption": str(t.get("crowd_line", "{who} ran over for a cone.")).replace("{who}", self._who(q))})
        return 0

#!/usr/bin/env python3
"""GRINDLINE 0.7.13 travellers (Wave 3d: 100% of 0.7.12 preserved + 0.7.12 Tally Playtest Fixes + Santa Holiday Event)."""
from __future__ import annotations

import datetime
import json
import os
import grindline_rulings0717 as RL  # 0.7.17 rules fixes; RL.on() is None under older rules
import grindline_skills080 as SK
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RARITY_RANK = {"rare": 5, "path": 4, "uncommon": 3, "common": 2, "perk": 2}
TEXT_IDS = {"tax_collector": "tax_man"}
SEASON_HOLIDAY = None      # True/False when Continue restores a season: Santa stays exactly as the season began


def holiday_event_enabled(here=None):
    base = here or HERE
    try:
        sp = os.path.join(base, "grindline_settings.json")
        if os.path.isfile(sp):
            with open(sp, "r", encoding="utf-8") as fh:
                st = json.load(fh) or {}
            if "holiday_event" in st and st["holiday_event"] is not None:
                return bool(st["holiday_event"])
    except Exception:
        pass
    today = datetime.date.today()
    return (today.month == 12 and today.day >= 1) or (today.month == 1 and today.day <= 6)


def _is_protected_card(c, include_role=True):
    if not isinstance(c, dict):
        return False
    rar = str(c.get("rarity", "")).lower()
    kind = str(c.get("kind", "")).lower()
    ctype = str(c.get("type", "")).lower()
    cid = str(c.get("id", "")).lower()
    if rar in ("signature", "starter", "keepsake") or kind in ("signature", "starter", "keepsake"):
        return True
    if c.get("is_starter") or c.get("starter") or c.get("keepsake") or c.get("signature"):
        return True
    if include_role and (rar == "role" or kind == "role" or ctype == "role" or c.get("role_card") or re.search(r"_r\d+$", cid)):
        return True
    return False


def load(here=None):
    base = here or HERE
    try:
        with open(os.path.join(base, "grindline_travellers.json"), "r", encoding="utf-8") as fh:
            doc = json.load(fh)
    except Exception:
        return None
    try:
        with open(os.path.join(base, "grindline_travellers_text.json"), "r", encoding="utf-8") as fh:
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
    cids = {c.get("id") for c in (doc.get("counters") or [])}
    if "cnt_press_pass" not in cids:
        doc.setdefault("counters", []).append({
            "id": "cnt_press_pass", "name": "Crosstown Press Pass", "retail": 110, "bargain": 75,
            "shop": "Corner Bodega", "tier": 1,
            "buy_tier": 1, "blunt_or_flip": "Halves what a bad Headline costs you and cancels its Burnout.",
            "desc": "Halves cash, Clout, and Joy losses from bad Newspaper Boy headlines and cancels Burnout.",
        })
    if (holiday_event_enabled(base) if SEASON_HOLIDAY is None else SEASON_HOLIDAY):
        for sfn in ("grindline_santa_traveller.json", "grindline_santa_traveller_CLOCK_v1.json"):
            sp = os.path.join(base, sfn)
            if os.path.isfile(sp):
                try:
                    with open(sp, "r", encoding="utf-8") as fh:
                        sdoc = json.load(fh)
                    st = dict(sdoc.get("traveller") or {})
                    if st.get("id") and all(x.get("id") != st["id"] for x in (doc.get("travellers") or [])):
                        st["gift_deck"] = list(sdoc.get("gift_deck") or [])
                        st["holiday_only"] = True
                        doc.setdefault("travellers", []).append(st)
                    break
                except Exception:
                    pass
    return doc


def money(n):
    n = int(round(n))
    return f"-${abs(n):,}" if n < 0 else f"${n:,}"


def _gp():
    return sys.modules.get("grindline_play")


def _board():
    m = sys.modules.get("grindline_board")
    return getattr(m, "BOARD", None) if m is not None else None


def _stop(line):
    """A headline or a gift stands in a row of sentences on the page, so it ends like one (Shakespeare)."""
    line = line.rstrip()
    return line if line[-1:] in ".!?:" else line + "."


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
        self.pos = {t["id"]: (b.norm(int(t.get("start_square", 0))) if b is not None else int(t.get("start_square", 0))) for t in self.list}
        self.met, self.skip, self.guard_until, self.lock_seen = set(), {}, {}, {}
        self.log, self.counts, self.blocked, self.last = [], {t["id"]: 0 for t in self.list}, 0, None
        self._counters_added = False
        self._clown_swapped_week = None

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
        v = (t.get("text") or {}).get(key)
        if isinstance(v, list):
            v = v[self.rng.randrange(len(v))] if v else ""
        out = str(v or "")
        for k, x in vals.items():
            out = out.replace("{" + k + "}", str(x))
        return out if "{" not in out else ""

    def _line(self, t, key="lines"):
        v = t.get(key)
        return (v[self.rng.randrange(len(v))] if v else "") if isinstance(v, list) else str(v or "")

    def _ask(self, menu, prompt):
        self._set_menu(menu)
        try:
            for o in menu["options"]:
                if o.get("key"):
                    self.say(f"    {o['key']}. {o.get('button_label') or o.get('label')}"
                             + (f" [{o['disabled_reason']}]" if o.get("disabled") else ""))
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
        try:
            with open(os.path.join(HERE, "grindline_visits_lottery_text.json"), encoding="utf-8") as fh:
                line = ((json.load(fh).get("visits") or {}).get("security_gate") or {}).get(key)
            gp = _gp()
            pr = getattr(gp, "PROPERTY", None) if gp is not None else None
            lot = pr.by_front.get(int(sq)) if pr is not None else None
            if not line or lot is None:
                return default
            return line.replace("{lot}", pr.lot_name(lot)).replace("{owner}", pr._who(pr.owner.get(lot["id"])))
        except Exception:
            return default

    def _gated(self, sq):
        gp = _gp()
        pr = getattr(gp, "PROPERTY", None) if gp is not None else None
        try:
            fn = getattr(pr, "is_gated", None)
            return bool(fn(int(sq))) if fn else False
        except Exception:
            return False

    def where_line(self):
        return "On the road: " + "; ".join(f"{t.get('name', t['id'])} at {self._sqname(self.pos[t['id']])}" for t in self.list) + "."

    def at(self, sq):
        return [t for t in self.list if int(self.pos.get(t["id"], -1)) == int(sq)]

    def state(self):
        return {"week": self.week, "pos": dict(self.pos), "counts": dict(self.counts), "blocked": self.blocked}

    def _steps(self, t):
        m = t.get("move") or {}
        kind = m.get("kind", "fixed")
        n = self.rng.randint(1, 6) if kind == "d6" else (self.rng.randint(1, 4) + self.rng.randint(1, 4) if kind == "2d4" else int(m.get("n", 3)))
        d = m.get("dir", 1)
        if d == "either":
            d = self.rng.choice((-1, 1))
        elif d == "lean_toward_trailing":
            return n
        if t.get("id") == "tax_man" and self._law() is not None:
            n += self._law().tax_step()                        # 0.8.8: the Transit Act gave him a pass too
        return (n + self._year()) * (1 if int(d) >= 0 else -1)

    @staticmethod
    def _year():
        """0.9.1: the Year of the Commute, in Endless: everybody who walks the ring walks 1 square further."""
        g = _gp()
        c = g.city_on() if g is not None and hasattr(g, "city_on") else None
        return c.traveller_step() if c is not None else 0

    @staticmethod
    def _law():
        """0.8.8: the Crosstown Council, when it is ticked for this season; else None."""
        g = _gp()
        return g.council_on() if g is not None and hasattr(g, "council_on") else None

    def week_open(self, week, players=None):
        self.week = int(week)
        if self._clown_swapped_week is not None and self._clown_swapped_week < self.week and players:
            self.week_close(players)
        self.add_counters_to_shops()
        for p in players or []:
            if self.owns(p, "cnt_bodyguard") and id(p) not in self.guard_until:
                self.guard_until[id(p)] = self.week + int(self.counters.get("cnt_bodyguard", {}).get("weeks", 4)) - 1
            if id(p) in self.guard_until and self.week > self.guard_until[id(p)]:
                self._spend_counter(p, "cnt_bodyguard")
                self.guard_until.pop(id(p), None)
                msg = "Gus's 4-week Bodyguard contract ended. Watch out for the Bandit."
                self._record(p, {"type": "event", "kind": "bodyguard_expired", "caption": msg})
                if self._live(p):
                    self.say(f"  Ticker: {msg}")
            if not getattr(p, "human", False):
                self._bot_shop(p)
        if self.week < int(self.rules.get("start_week", 2)):
            return
        b = _board()
        live = [q for q in (players or []) if not getattr(q, "bankrupt", False)]
        gp0 = _gp()
        g76 = getattr(gp0, "G076", None) if gp0 is not None else None
        if g76 is not None and hasattr(g76, "in_clinic"):
            live = [q for q in live if not g76.in_clinic(q, self.week)] or live
        ranked = sorted(live, key=self._worth)
        trailer = ranked[0] if len(ranked) >= 2 else None
        leader = ranked[-1] if len(ranked) >= 2 else None
        lean = self.rules.get("lean", {"postman": "trailer", "ice_cream_man": "trailer", "tax_man": "leader", "bandit": "leader", "santa": "trailer"})
        brink = [q for q in (getattr(self, "brink", None) or []) if q in live]
        for t in self.list:
            here = self.pos[t["id"]]
            if (t.get("move") or {}).get("dir") == "lean_toward_trailing":
                n = int((t.get("move") or {}).get("n", 4)) + self._year()
                if trailer is not None and b is not None:
                    k = n if b.dist(b.step(here, n), int(getattr(trailer, "pos", 0))) <= b.dist(b.step(here, -n), int(getattr(trailer, "pos", 0))) else -n
                else:
                    k = n
                self.pos[t["id"]] = b.step(here, k) if b is not None else (here + k) % 40
                self.log.append((self.week, f"{t['id']} -> {self.pos[t['id']]}"))
                continue
            k = self._steps(t)
            aim = brink[0] if (brink and t["id"] == "tax_man") else {"trailer": trailer, "leader": leader}.get(lean.get(t["id"]))
            if aim is not None and b is not None and k != 0:
                sgn = 1 if k > 0 else -1
                cands = [k - sgn, k, k + sgn] if abs(k) > 1 else [k, k + sgn]
                taken = [v for kk, v in self.pos.items() if kk != t["id"]]
                k = min(cands, key=lambda c: (taken.count(b.step(here, c)) >= 2, b.dist(b.step(here, c), int(getattr(aim, "pos", 0))), abs(c - k)))
            self.pos[t["id"]] = b.step(here, k) if b is not None else (here + k) % 40
            self.log.append((self.week, f"{t['id']} -> {self.pos[t['id']]}"))
        gp = _gp()
        if gp is not None and getattr(gp, "PLAY", {}).get("on") and self.list:
            self.say(f"  Ticker: {self.where_line()}")

    def week_close(self, players):
        if not players:
            return 0
        by_id = {id(q): q for q in players}
        reverted = 0
        for q in players:
            for pile_name in ("hand", "discard", "deck"):
                pile = getattr(q, pile_name, None)
                if not isinstance(pile, list):
                    continue
                keep = []
                for c in pile:
                    orig_id = c.pop("_clown_owner_id", None) if isinstance(c, dict) else None
                    if orig_id is not None and orig_id in by_id and orig_id != id(q):
                        by_id[orig_id].discard.append(c)
                        reverted += 1
                    else:
                        keep.append(c)
                setattr(q, pile_name, keep)
        self._clown_swapped_week = None
        return reverted

    def _worth(self, p):
        gp = _gp()
        try:
            return float(p.net_worth(gp.PLAY.get("prices") or {}, gp.PLAY.get("deeds_by_id") or {}))
        except Exception:
            return float(getattr(p, "cash", 0))

    def _bot_shop(self, p):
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

    def skip_move(self, p, week=None):
        wk = int(self.week if week is None else week)
        if self.skip.get(id(p)) == wk:
            self.skip.pop(id(p), None)
            self._record(p, {"type": "event", "kind": "traveller_skip", "caption": f"{self._who(p)} stayed put this week (the Bandit)."})
            if self._live(p):
                self.say("  You spend the week sorting out the police report. Your piece stays put.")
            return True
        return False

    def _clown_near(self, sq):
        """0.8.8: with the Neighborhood Watch Charter the Clown also reaches the squares next to his."""
        r = self._law().clown_reach() if self._law() is not None else 0
        c = self.by_id.get("clown") if r else None
        at = int(self.pos.get("clown", -99)) if c else -99
        return [c] if c and at >= 0 and 0 < min((at - int(sq)) % 40, (int(sq) - at) % 40) <= r else []

    def land(self, p, sq=None, ctx=None, players=None):
        sq = int(p.pos if sq is None else sq)
        players = list(players or [])
        hours = 0
        for t in self.at(sq) + self._clown_near(sq):
            key = (self.week, t["id"], id(p))
            if key in self.met:
                continue
            self.met.add(key)
            self.counts[t["id"]] = self.counts.get(t["id"], 0) + 1
            fn = getattr(self, "_meet_" + t["id"], None)
            if callable(fn):
                try:
                    hours += int(fn(p, t, players, ctx or {}) or 0)
                except Exception as exc:
                    self.log.append((self.week, f"error {t['id']}: {exc}"))
        return hours

    def _open(self, p, t, lines, options, prompt, default=None):
        self.last = {"traveller": t["id"], "name": t.get("name"), "who": self._who(p), "lines": list(lines), "week": self.week}
        if not self._live(p):
            return None
        who = f"{t['person']}, {t.get('name', '')}" if t.get("person") else t.get("name", "A traveler")
        self.say(f"  ON THE ROAD  {who}")
        for ln in lines:
            if ln:
                self.say(f"    {ln}")
        if not options:
            menu = {"id": "traveller_meet", "traveller": t["id"], "title": t.get("name", "Traveller"),
                    "subtitle": " ".join(x for x in lines if x), "input_mode": "buttons", "art": t.get("art"),
                    "options": [{"key": "", "label": "Carry on", "button_label": "Carry on", "disabled": False,
                                 "disabled_reason": None, "category": "leave"}]}
            self._ask(menu, "  (Enter to carry on) ")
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
                if "" in [o.get("key") for o in options]:
                    return ""
                return default if default in keys else (keys[0] if keys else "")
            if not keys:
                return ""
            self.say("  Pick one of the numbers.")
        return default if default in keys else (keys[0] if keys else "")

    def _rival_tip(self, p, players):
        rivals = [q for q in players if q is not p and not getattr(q, "bankrupt", False)]
        if not rivals:
            return "No one else is on the road this week."
        q = max(rivals, key=self._worth)
        cards = [c for c in (q.hand or []) if c.get("type") != "clutter"]
        if cards:
            best = max(cards, key=lambda c: (RARITY_RANK.get(str(c.get("rarity", "")).lower(), 2), int(c.get("hours", 0) or 0)))
            tip = self._q(self.by_id.get("postman") or {}, "rival_tip_patterns", rival=self._who(q),
                          plan=f"play {best.get('name', 'something good')} this week")
            return tip or f"{self._who(q)} (Net Worth leader) is holding {best.get('name', 'something good')} and plans to play it this week."
        return f"{self._who(q)} has an empty hand this week. Now's your chance."

    def _meet_postman(self, p, t, players, ctx):
        gp = _gp()
        letter = self._line(t, "letters")
        bonus = int(t.get("bonus_cash", 120))
        try:
            live = [q for q in players if not getattr(q, "bankrupt", False)]
            if len(live) >= 2 and min(live, key=self._worth) is p:
                bonus = int(round(bonus * float(self.rules.get("postman_last_place_mult", 1.5))))
        except Exception:
            pass
        if gp is not None and getattr(gp, "seasons_on", None) and gp.seasons_on() is not None:
            bonus += gp.seasons_on().postman()                 # 0.8.3: spring mail
        if self._law() is not None:
            bonus += self._law().postman()
        cp = gp.coop_on() if gp is not None and hasattr(gp, "coop_on") else None
        dues, dues_line = cp.postman(p) if cp is not None else (0, "")       # 0.8.9: a partner's check, whatever else you pick
        if dues:
            p.cash += dues
        n_draw = int(t.get("draw", 2))
        opts = [
            {"key": "1", "label": f"Open the parcel: draw {n_draw} cards", "button_label": f"Draw {n_draw} cards",
             "effect": "two more cards this week", "disabled": False, "disabled_reason": None},
            {"key": "2", "label": f"Cash the check: +{money(bonus)}", "button_label": f"Bonus check +{money(bonus)}",
             "effect": "cash now", "disabled": False, "disabled_reason": None},
            {"key": "3", "label": "Read the note about the Net Worth leader", "button_label": "A tip on a rival's plans",
             "effect": "see what the Net Worth leader is holding", "disabled": False, "disabled_reason": None},
        ]
        a = self._open(p, t, [t.get("hello", ""), letter] + ([dues_line] if dues else []), opts, "  Which part of the letter? ", default="2")
        if a is None:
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
                if gp is not None and hasattr(gp, "tell") and gp.PLAY.get("on"):        # hand play: you picked the note, and the window never showed it
                    gp.tell(p, "The note says", [tip], menu_id="notice_r2")
                else:
                    self.say(f"  The note says: {tip}")
            cap = f"{self._who(p)} met the Postman and read a tip: {tip}"
        else:
            p.cash += bonus
            cap = f"{self._who(p)} met the Postman and cashed a check (+{money(bonus)})."
            note = self._q(t, "bonus_notes", cash=money(bonus))
            if note and self._live(p) and "{item}" not in note:
                self.say(f"  {note}")
        self._record(p, {"type": "event", "kind": "traveller", "traveller": "postman", "caption": cap})
        if SK.of(p) is not None:
            SK.of(p).friendly_face(p, t.get("name", "The Postman"))
        return 0

    def _meet_clown(self, p, t, players, ctx):
        others = [q for q in players if q is not p and not getattr(q, "bankrupt", False)]
        if not others:
            return 0
        opts = []
        for i, q in enumerate(others, 1):
            gated = self._gated(getattr(q, "pos", 0)) or self._gated(getattr(p, "pos", 0))
            where = self._sqname(getattr(q, "pos", 0))
            opts.append({"key": str(i), "label": f"Trade places with {self._who(q)}, who is at {where}",
                         "button_label": f"Trade places with {self._who(q)}, who is at {where}", "effect": "You move there and they move here. It doesn't count as landing. Your cards stay with you",
                         "disabled": gated, "disabled_reason": "behind a gate" if gated else None})
        sh = str(len(others) + 1)
        opts.append({"key": sh, "label": "Pass every hand one seat to the left (for this week only)",
                     "button_label": "Pass every hand left (1 week)",
                     "effect": "keep 1 + Signature/Role/Starter cards; borrowed cards return Sunday",
                     "disabled": False, "disabled_reason": None})
        a = self._open(p, t, [t.get("hello", ""), self._line(t)], opts, "  What does the Clown do? ", default=sh)
        if a is None:
            try:
                lead = max(others, key=self._worth)
                a = str(others.index(lead) + 1) if self._worth(lead) > self._worth(p) * 1.25 else sh
            except Exception:
                a = sh
        if a == sh:
            seats = [q for q in players if not getattr(q, "bankrupt", False)]
            stayed, passable = {}, []
            for q in seats:
                hand = list(q.hand or [])
                protected = [c for c in hand if _is_protected_card(c, include_role=True)]
                pool = [c for c in hand if not _is_protected_card(c, include_role=True)]
                kept_one = None
                if pool:
                    # 0.7.17: only the one who met the Clown still has a hand to play. Everybody else draws a new one on
                    # their own turn, so asking them which card to keep was a question about nothing (hand play, week 15).
                    if self._live(q) and (q is p or RL.on() is None):
                        kopts = [{"key": str(i), "label": str(c.get("name", c.get("id", "card"))),
                                  "button_label": str(c.get("name", c.get("id", "card"))), "effect": "you keep this one",
                                  "disabled": False, "disabled_reason": None} for i, c in enumerate(pool[:9], 1)]
                        ka = self._open(q, t, ["Everybody passes their cards one seat to the left for this week. Pick one card to keep. The cards of your job and your starter cards stay with you anyway."],
                                        kopts, "  Keep which card? ", default="1")
                        try:
                            kept_one = pool[int(ka) - 1]
                        except Exception:
                            kept_one = pool[0]
                    else:
                        good = [c for c in pool if c.get("type") not in ("clutter",) and c.get("id") not in ("burnout", "hangry")]
                        kept_one = max(good or pool, key=lambda c: float(c.get("pay", c.get("cash", 0)) or 0))
                to_pass = [c for c in pool if c is not kept_one]
                for c in to_pass:
                    if isinstance(c, dict) and "_clown_owner_id" not in c:
                        c["_clown_owner_id"] = id(q)
                    if isinstance(c, dict) and getattr(_gp(), "R17", None) is not None:
                        c.pop("_played_week", None)      # 0.7.17: a card its owner used this week is fresh for the next seat
                stayed[id(q)] = protected + ([kept_one] if kept_one is not None else [])
                passable.append(to_pass)
            for i, q in enumerate(seats):
                q.hand = list(passable[i - 1]) + list(stayed[id(q)])
            self._clown_swapped_week = self.week
            cap = f"The Clown passed shared hand cards one seat left for the week ({self._who(p)}'s doing)."
            if self._live(p):
                ql = self._q(t, "shuffle_lines")
                if ql:
                    self.say(f"  {ql}")
                self.say("  Shared cards move one seat left for this week (your Signature, Role, and Starter cards stayed put; borrowed cards return Sunday).")
        else:
            q = others[int(a) - 1]
            if self._gated(q.pos) or self._gated(p.pos):
                if self._live(p):
                    self.say("  " + self._gate_line("clown_turned_away", p.pos if self._gated(p.pos) else q.pos,
                                                    "The Clown tries the gate, shrugs and honks off."))
                return 0
            p.pos, q.pos = q.pos, p.pos
            _a, _b = self._who(p), self._who(q)
            cap = f"The Clown swapped {'you' if _a == 'You' else _a} and {'you' if _b == 'You' else _b}."
            if self._live(p):
                ql = self._q(t, "swap_lines", player="You", other=self._who(q), square=self._sqname(p.pos))
                if ql:
                    self.say(f"  {ql}")
                self.say(f"  You and {self._who(q)} trade places. You're now at {self._sqname(p.pos)}; it doesn't count as a landing.")
            try:                                    # 0.7.16 r2: tell a live player a rival's Clown moved them
                _gpx = _gp()
                _sqx = getattr(_gpx, "SQUARES", None) if _gpx is not None else None
                if _sqx is not None and getattr(q, "person", False) and not getattr(q, "human", False) and _gpx.PLAY.get("table") is not None:
                    _gpx.tell(q, "Your piece was moved", [f"{self._who(p)} met the Clown, who swapped your two pieces. "
                                                          f"You are now on {self._sqname(q.pos)}. It does not count as landing there."])
                elif _sqx is not None and getattr(q, "human", False) and not getattr(p, "human", False):
                    if not hasattr(_sqx, "pending_moved_r2") or _sqx.pending_moved_r2 is None:
                        _sqx.pending_moved_r2 = []
                    _sqx.pending_moved_r2.append((self.week, f"{self._who(p)} met the Clown, who swapped your two pieces. "
                                                             f"You are now on {self._sqname(q.pos)}. It does not count as landing there."))
            except Exception:
                pass
            self._record(q, {"type": "move", "kind": "traveller_swap", "from_sq": p.pos, "to_sq": q.pos, "path": [q.pos], "caption": cap})
            self._record(p, {"type": "move", "kind": "traveller_swap", "from_sq": q.pos, "to_sq": p.pos, "path": [p.pos], "caption": cap})
        self._record(p, {"type": "event", "kind": "traveller", "traveller": "clown", "caption": cap})
        return 0

    def _lots_owned(self, p):
        gp = _gp()
        pr = getattr(gp, "PROPERTY", None) if gp is not None else None
        if pr is None:
            return 0
        if getattr(pr, "ext", None) is not None:
            return pr.ext.tax_lots(p)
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
        base = max(0.0, float(p.cash)) if RL.on() is None else RL.on().tax_base(p)      # 0.7.17: he counts shares too
        amt = max(float(t.get("pct_cash", 0.10)) * base, float(t.get("per_lot", 45)) * self._lots_owned(p))
        amt = min(amt, float(t.get("cap", 600)) if self._law() is None else self._law().tax_cap(t.get("cap", 600)))
        halved = self.owns(p, "cnt_accountant") or self._insured(p)
        if halved:
            amt *= 0.5
        if SK.of(p) is not None:
            amt *= 1 - SK.of(p).rank(p, "budgeting") * 0.10           # 0.8.0: Budgeting
        return int(round(amt)), halved

    def _on_the_platform(self, p, t):
        """0.9.0: the Sleeper Pass, at a stop of the train."""
        import grindline_rail090 as RA
        if RA.on() is None or not RA.on().safe(p):
            return False
        name = "The Bandit" if t["id"] == "bandit" else "The Tax Collector"
        self.blocked += 1
        self._open(p, t, [t.get("hello", ""), RA.on().safe_line(name)], [], "")
        self._record(p, {"type": "event", "kind": "traveller", "traveller": t["id"], "blocked": "rail", "amount": 0,
                         "caption": f"{name} walked past {self._who(p)} at the train."})
        return True

    def _meet_tax_man(self, p, t, players, ctx):
        if self._on_the_platform(p, t):
            return 0
        amt, halved = self.tax_due(p, t)
        slept = RL.on().tax_skipped(p) if RL.on() is not None else None       # 0.7.17: he stayed at your Bed & Breakfast
        if slept:
            self._open(p, t, [t.get("hello", ""), slept], [], "")
            self._record(p, {"type": "event", "kind": "traveller", "traveller": "tax_man", "amount": 0, "caption": slept if self._live(p)
                             else f"The Tax Collector walked past {self._who(p)} this time."})
            return 0
        if amt <= 0:
            msg = "Milton Ledger checks your empty pockets and moves along."
            self._open(p, t, [t.get("hello", ""), msg], [], "")
            self._record(p, {"type": "event", "kind": "traveller", "traveller": "tax_man", "amount": 0,
                             "caption": f"The Tax Collector checked {self._who(p)}'s empty pockets and moved along."})
            return 0
        lines = [t.get("hello", ""), self._q(t, "landing_lines", cash=money(amt)) or self._line(t)]
        if halved:
            if self.owns(p, "cnt_accountant"):
                lines.append(self._q(t, "halved_lines", cash=money(amt)) or "Your Accountant on Retainer trims the assessment in half.")
            else:
                lines.append(f"Your active insurance policy trims the assessment in half ({money(amt)}).")
        if halved or not any(money(amt) in str(x) for x in lines):           # 0.8.0 step 3 (Shakespeare): the same sum twice in one breath
            lines.append(f"He takes {money(amt)}" + (" (halved)." if halved else "."))
        self._open(p, t, lines, [], "")
        if RL.on() is not None and p.cash < amt:                              # 0.7.17: he counts shares, so shares can pay him
            RL.on().cover_rent(p, amt - p.cash, getattr(_gp(), "PLAY", {}).get("prices") or {}, "the Tax Collector")
        p.cash -= amt
        self._record(p, {"type": "event", "kind": "traveller", "traveller": "tax_man", "amount": -amt,
                         "caption": f"The Tax Collector took {money(amt)} from {self._who(p)}" + (" (halved)." if halved else ".")})
        return 0

    def best_card(self, p):
        best, where = None, None
        for pile_name in ("hand", "deck", "discard"):
            for c in getattr(p, pile_name, []) or []:
                if c.get("type") == "clutter" or c.get("id") in ("burnout", "hangry") or _is_protected_card(c, include_role=False):
                    continue
                k = (RARITY_RANK.get(str(c.get("rarity", "")).lower(), 2), int(c.get("hours", 0) or 0))
                if best is None or k > best[0]:
                    best, where = (k, c), pile_name
        return (best[1], where) if best else (None, None)

    def _meet_bandit(self, p, t, players, ctx):
        gp = _gp()
        g76 = getattr(gp, "G076", None) if gp is not None else None
        if g76 is not None and getattr(g76, "family", False) and getattr(p, "human", False):
            self.blocked += 1
            self._record(p, {"type": "event", "kind": "traveller", "traveller": "bandit", "blocked": "family_table",
                             "caption": f"Family Table: Ricky Slate waved and walked right past {self._who(p)}."})
            return 0
        if self._on_the_platform(p, t):
            return 0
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
        watch = RL.on().bandit_stopped(p) if RL.on() is not None else None     # 0.7.17: the neighbourhood watch, once an act
        if watch:
            self.blocked += 1
            self._open(p, t, [t.get("hello", ""), watch], [], "")
            self._record(p, {"type": "event", "kind": "traveller", "traveller": "bandit", "blocked": "watch",
                             "caption": f"The neighborhood watch sent the Bandit away from {self._who(p)}."})
            return 0
        watch = self._law().bandit_stopped(p) if self._law() is not None else None          # 0.8.8: the Neighborhood Watch Charter
        if watch:
            self.blocked += 1
            self._open(p, t, [t.get("hello", ""), watch], [], "")
            self._record(p, {"type": "event", "kind": "traveller", "traveller": "bandit", "blocked": "charter",
                             "caption": f"The Neighborhood Watch sent the Bandit away from {self._who(p)}."})
            return 0
        if SK.of(p) is not None and SK.of(p).escape(p, "bandit", "keep your card and your next move"):
            self.blocked += 1
            self._record(p, {"type": "event", "kind": "traveller", "traveller": "bandit", "blocked": "street_smarts",
                             "caption": f"{self._who(p)} saw the Bandit coming and crossed the street."})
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
        crate = gp.coop_on().bandit(p, self._insured(p)) if gp is not None and hasattr(gp, "coop_on") and gp.coop_on() is not None else ""
        if crate:
            lines.append(crate)                                              # 0.8.9: the Co-Op's crates
        lines.append(t.get("skip_line", ""))
        self._open(p, t, lines, [], "")
        self._record(p, {"type": "event", "kind": "traveller", "traveller": "bandit", "card": name,
                         "caption": f"The Bandit took {name or 'nothing'} from {self._who(p)}; they skip next week's move."})
        return 0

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

    def _apply_headline(self, p, card, players=None):
        bits = []
        is_bad = not bool(card.get("good"))
        has_pass = is_bad and self.owns(p, "cnt_press_pass")
        live = [q for q in (players or []) if not getattr(q, "bankrupt", False)]
        is_last = is_bad and len(live) >= 2 and min(live, key=self._worth) is p
        c = int(card.get("cash", 0) or 0)
        if c < 0 and (has_pass or is_last):
            c = int(round(c * 0.5))
        if c:
            p.cash += c
            bits.append(("+" if c > 0 else "-") + money(abs(c)))
        j = int(card.get("joy", 0) or 0)
        if j < 0 and has_pass:
            j = int(round(j * 0.5))
        if j:
            if RL.on() is None or not RL.on().give(p, joy=j):          # 0.7.18: one ceiling for Joy, and the rest is paid out
                p.bonus_joy = max(-10, getattr(p, "bonus_joy", 0) + j)
            bits.append(f"{j:+d} Joy")
        k = int(card.get("clout", 0) or 0)
        if card.get("good"):
            g91 = _gp()
            c91 = g91.city_on() if g91 is not None and hasattr(g91, "city_on") else None
            k += c91.headline_clout() if c91 is not None else 0          # 0.9.1: the Year of the Arts & Press
        if k < 0 and has_pass:
            k = int(round(k * 0.5))
        if k:
            if RL.on() is None or not RL.on().give(p, clout=k):
                p.standing = max(0, getattr(p, "standing", 0) + k)
            bits.append(f"{k:+d} Clout")
        cr = int(card.get("credentials", 0) or 0)
        if cr:
            p.credentials = min(100, getattr(p, "credentials", 0) + cr)
            bits.append(f"+{cr} Credentials")
        b_cnt = int(card.get("burnout", 0) or 0)
        if is_bad and (has_pass or is_last):
            b_cnt = 0
        for _ in range(b_cnt):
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
        if has_pass:
            bits.append("softened by Press Pass")
        elif is_last and is_bad:
            bits.append("softened for last place")
        return ", ".join(bits) or "no change"

    def _meet_paperboy(self, p, t, players, ctx):
        deck = self.doc.get("headline_deck") or []
        if not deck:
            return 0
        if not getattr(self, "_hl_pile", None):
            self._hl_pile = list(deck)
            self.rng.shuffle(self._hl_pile)
        card = self._hl_pile.pop()
        what = self._apply_headline(p, card, players=players)
        self.counts["headline_good" if card.get("good") else "headline_bad"] = \
            self.counts.get("headline_good" if card.get("good") else "headline_bad", 0) + 1
        lines = [t.get("hello", ""), _stop(f"HEADLINE: {card.get('title', '')}"), str(card.get("text", "")), f"({what})",
                 t.get("headline_line", "")]
        self._open(p, t, lines, [], "")
        gp = _gp()
        news = getattr(gp, "NEWS", None) if gp is not None else None
        if news is not None and hasattr(news, "queue_brief"):
            news.queue_brief(self.week + 1, f"{card.get('title', '').title()}: {self._who(p)} ({what}).", good=bool(card.get("good")))
        self._record(p, {"type": "event", "kind": "traveller", "traveller": "paperboy", "headline": card.get("id"),
                         "good": bool(card.get("good")), "caption": f"Newspaper Boy: {card.get('title', '')} for {self._who(p)} ({what})."})
        if SK.of(p) is not None:
            if not card.get("good"):
                SK.of(p).bad_headline(p)
            SK.of(p).friendly_face(p, t.get("name", "The Newspaper Boy"))
        return 0

    def _meet_ice_cream_man(self, p, t, players, ctx):
        off = RL.on().ice_cream_off(self.pos.get(t["id"], p.pos)) if RL.on() is not None else 0     # 0.7.17: near a Community Garden
        _g83 = _gp()
        _su = _g83.seasons_on().ice_cream() if _g83 is not None and getattr(_g83, "seasons_on", None) and _g83.seasons_on() is not None else 0
        fee, joy = max(0, (self._law().ice_cream(t.get("fee", 15)) if self._law() is not None else int(t.get("fee", 15))) - off - _su), int(t.get("joy", 2))
        can = p.cash >= fee
        opts = [{"key": "1", "label": f"Buy a cone ({money(fee)}): +{joy} Joy, clears a Burnout",
                 "button_label": f"Buy a cone · {money(fee)} · +{joy} Joy, and one Burnout is gone", "effect": "and one Burnout card goes",
                 "disabled": not can, "disabled_reason": None if can else f"Need {money(fee - p.cash)} more"},
                {"key": "", "label": "Wave and walk on", "button_label": "Wave and walk on", "disabled": False,
                 "disabled_reason": None, "category": "leave"}]
        a = self._open(p, t, [self._q(t, "jingle") or t.get("hello", ""), t.get("hello", "") if self._q(t, "jingle") else self._line(t)]
                       + ([f"A Community Garden is close by, so a cone is {money(off)} cheaper."] if off else []),
                       opts, "  A cone? (1, or Enter to walk on) ")
        if a is None:
            a = "1" if can else ""
        if a == "1" and can:
            p.cash -= fee
            if RL.on() is None or not RL.on().give(p, joy=joy):
                p.bonus_joy = getattr(p, "bonus_joy", 0) + joy
            gone = self._clear_burnout(p, int(t.get("clear_burnout", 1)))
            self._record(p, {"type": "event", "kind": "traveller", "traveller": "ice_cream_man",
                             "caption": f"{self._who(p)} bought a cone (+{joy} Joy" + (", a Burnout gone)." if gone else ").")})
        if SK.of(p) is not None:
            SK.of(p).friendly_face(p, t.get("name", "The Ice Cream Man"))
        b = _board()
        rad, cfee, cjoy = int(t.get("crowd_radius", 3)), max(0, int(t.get("crowd_fee", 10)) - off), int(t.get("crowd_joy", 1))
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
                want = self._ask(menu, "  Run over for a cone? (1, or Enter) ") == "1"
            else:
                want = q.cash >= cfee * 20
            if want:
                q.cash -= cfee
                if RL.on() is None or not RL.on().give(q, joy=cjoy):
                    q.bonus_joy = getattr(q, "bonus_joy", 0) + cjoy
                self._record(q, {"type": "event", "kind": "traveller", "traveller": "ice_cream_man",
                                 "caption": str(t.get("crowd_line", "{who} ran over for a cone.")).replace("{who}", self._who(q))})
        return 0

    def _meet_santa(self, p, t, players, ctx):
        gifts = t.get("gift_deck") or []
        if not gifts:
            return 0
        weights = [max(1, int(g.get("weight", 10))) for g in gifts]
        gift = self.rng.choices(gifts, weights=weights, k=1)[0]
        live = [q for q in players if not getattr(q, "bankrupt", False)]
        is_last = len(live) >= 2 and min(live, key=self._worth) is p
        bits = []
        c = int(gift.get("cash", 0) or 0)
        if c:
            if is_last:
                c = int(round(c * float(t.get("trailing_cash_bonus_mult", 1.25))))
            p.cash += c
            bits.append(f"+{money(c)}")
        j = int(gift.get("joy", 0) or 0)
        if j:
            if RL.on() is None or not RL.on().give(p, joy=j):
                p.bonus_joy = getattr(p, "bonus_joy", 0) + j
            bits.append(f"+{j} Joy")
        k = int(gift.get("clout", 0) or 0)
        if k:
            if RL.on() is None or not RL.on().give(p, clout=k):
                p.standing = getattr(p, "standing", 0) + k
            bits.append(f"+{k} Clout")
        cr = int(gift.get("credentials", 0) or 0)
        if cr:
            p.credentials = min(100, getattr(p, "credentials", 0) + cr)
            bits.append(f"+{cr} Credentials")
        if gift.get("clear_burnout") and self._clear_burnout(p, int(gift["clear_burnout"])):
            bits.append("cleared 1 Burnout")
        if gift.get("draw"):
            gp = _gp()
            deck = getattr(gp, "DECK", None) if gp is not None else None
            if deck is not None and hasattr(deck, "draw"):
                deck.draw(p, int(gift["draw"]))
            elif p.deck:
                p.hand.append(p.deck.pop())
            bits.append(f"drew {int(gift['draw'])}")
        if gift.get("free_lottery_ticket"):
            gp = _gp()
            lt = getattr(gp, "LOTTERY", None) if gp is not None else None
            if lt is not None:
                lt.tickets[id(p)] = lt.tickets.get(id(p), 0) + int(gift["free_lottery_ticket"])
                lt.names[id(p)] = getattr(p, "name", "?")
                bits.append("1 free Weekly Draw ticket")
        what = ", ".join(bits) or "holiday cheer"
        lines = [t.get("hello", ""), _stop(f"GIFT: {gift.get('title', '')}"), str(gift.get("text", "")), f"({what})"]
        self._open(p, t, lines, [], "")
        self._record(p, {"type": "event", "kind": "traveller", "traveller": "santa", "gift": gift.get("id"),
                         "caption": f"Santa gave {self._who(p)} {gift.get('title', 'a gift')} ({what})."})
        return 0

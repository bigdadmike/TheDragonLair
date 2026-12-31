"""GRINDLINE 0.7.4 Night Market mode: Lantern Alley, a late-night market off Pawn & Refurb.

The 0.6.1 Night Market build was a separate program. 0.7.4 folds it into the one game as a mode picked on the
title screen. The market is a fourth City Desk window ("Night Market [L]") that opens on your turn:

* Entry: free while you stand on Pawn & Refurb (square 4); from anywhere else it is a 1 hour errand. One visit a
  week (exp_nightmarket.json entry_rule). The entrance itself lifts your mood (+2 Joy, once a week).
* Inside, each stall is a choice with its own hours and cash (from exp_nightmarket.json):
  - The Midnight Dumpling Cart: $35, +6 Joy, shreds a Hangry card (or any clutter).
  - Benny's Back-Room Crate: 2h and $120, once a week, roll 1d6 for a resale lot worth $20 to $280.
  - The Neon Repair Bench: 2h and $40, strips the bargain flaw off one gear item you own.
  - Alleyway Swap Meet: 2h, retire a clutter or plain shift card and draw one random Uncommon card.
  - Barnaby's Velvet Stall: two one-time exclusives (Velvet Portfolio, Second-Best Felt Hat).
* Hours spent inside come out of the week like a card's hours. Everything rolls from the seeded game RNG, so a
  saved game replays the same.

The rest of the season is the 36-week standard game.
"""
import json
import os
import random
import sys

import grindline_rulings0717 as RL  # 0.7.17 rules fixes; RL.on() is None under older rules

HERE = os.path.dirname(os.path.abspath(__file__))
ENTRY_SQUARE_DEFAULT = 4


def load(here=None):
    path = os.path.join(here or HERE, "exp_nightmarket.json")
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return None


def _off(n):
    """0.9.1: the Year of Small Business, in Endless, takes a tenth off every stall."""
    c = getattr(sys.modules.get("grindline_play"), "city_on", lambda: None)()
    return c.night_price(int(n)) if c is not None else int(n)


def money(n):
    n = int(n)
    return f"-${abs(n):,}" if n < 0 else f"${n:,}"


def _gp():
    import sys
    return sys.modules.get("grindline_play")


class NightMarket:
    def __init__(self, here=None, seed=1, desk=None, squares=None, say=print, ask=input, auto=False, doc=None):
        self.doc = doc or load(here) or {}
        self.rng = random.Random(int(seed or 1) * 7919 + 61)
        self.desk = desk
        self.squares = squares
        self.say = say
        self.ask = ask
        self.auto = bool(auto)
        rule = self.doc.get("entry_rule", {})
        self.entry_square = int(rule.get("from_space_idx", ENTRY_SQUARE_DEFAULT))
        self.entry_hours = int(rule.get("cost_hours", 1))
        self.stalls = {s["exp_idx"]: s for s in self.doc.get("spaces", [])}
        self.deals = {d["id"]: d for d in self.doc.get("barnaby_exclusive_deals", [])}
        self.state = {}                # per player name: week entered, crate week, deals bought, hat
        if desk is not None:
            desk.nightmarket = self
        self._hook_shop()

    # ------------------------------------------------------------------ state
    def S(self, p):
        key = getattr(p, "name", str(id(p)))
        return self.state.setdefault(key, {"entered_week": None, "crate_week": None, "deals": [], "hat": False,
                                           "visits": 0, "spent_cash": 0, "won_cash": 0})

    def _week(self, ctx):
        gp = _gp()
        return int((ctx or {}).get("week") or (gp.PLAY.get("week") if gp else 0) or 0)

    def _hook_shop(self):
        """The felt hat's +2 interview bonus rides on the shop's interview bonus (read once per interview)."""
        gp = _gp()
        shop = getattr(gp, "SHOP", None) if gp else None
        if shop is None or getattr(shop, "_nm_hooked", False):
            return
        orig = shop.interview_bonus
        nm = self

        def interview_bonus(p, _orig=orig):
            return int(_orig(p)) + (2 if nm.S(p).get("hat") else 0)

        shop.interview_bonus = interview_bonus
        shop._nm_hooked = True

    # ------------------------------------------------------------------ desk button
    def entry_cost(self, p, ctx):
        """(hours, reason_if_blocked)."""
        wk = self._week(ctx)
        s = self.S(p)
        if wk and s.get("entered_week") == wk:
            return 0, None                       # already inside this week: the alley stays open to you
        h = 0 if int(getattr(p, "pos", -1)) == self.entry_square else self.entry_hours
        if h and int((ctx or {}).get("rem", 99)) < h:
            return h, "No hours left this week"
        return h, None

    def option(self, p, ctx):
        h, why = self.entry_cost(p, ctx)
        s = self.S(p)
        wk = self._week(ctx)
        if wk and s.get("entered_week") == wk:
            note = "You're in for the week: stalls only"
        elif h == 0:
            note = "You're at Pawn & Refurb: free"
        else:
            note = "1h errand from Pawn & Refurb, once a week"
        return {"key": "night", "label": "Night Market", "hours": h, "disabled": bool(why), "reason": why, "note": note}

    # ------------------------------------------------------------------ helpers
    def _ask(self, menu, prompt):
        if self.desk is not None and hasattr(self.desk, "_ask"):
            return self.desk._ask(menu, prompt)
        a = self.ask(prompt)
        return (a or "").strip().lower()

    def _record(self, p, ev):
        if self.desk is not None and hasattr(self.desk, "_record"):
            self.desk._record(p, ev)

    def _deck(self):
        gp = _gp()
        return getattr(gp, "DECK", None) if gp else None

    def _act(self, ctx):
        dk = self._deck()
        try:
            return int(dk.act(self._week(ctx))) if dk is not None else 1
        except Exception:
            return 1

    def flawed_gear(self, p):
        out = []
        for gid, g in (getattr(p, "gear", {}) or {}).items():
            if isinstance(g, dict) and g.get("bargain"):
                out.append(gid)
        return out

    def swappable(self, p):
        cards = []
        for pile in (getattr(p, "deck", []), getattr(p, "discard", [])):
            for c in pile:
                if c.get("type") == "clutter" or (c.get("type") == "shift" and c.get("rarity") in (None, "starter")):
                    cards.append(c)
        return cards

    # ------------------------------------------------------------------ the visit
    def run(self, p, ctx=None):
        """Open Lantern Alley for p. Returns the hours used (entry errand + stalls)."""
        ctx = dict(ctx or {})
        wk = self._week(ctx)
        s = self.S(p)
        h, why = self.entry_cost(p, ctx)
        if why:
            self.say(f" Lantern Alley will have to wait: {why.lower()}.")
            return 0
        used = 0
        if s.get("entered_week") != wk:
            used += h
            s["entered_week"] = wk
            s["visits"] += 1
            hub = self.stalls.get("nm_01", {})
            joy = int((hub.get("effect") or {}).get("joy", 0))
            if joy:
                _w81 = RL.over(p, joy=joy, bought=True)
                p.bonus_joy = max(-25, min(25, p.bonus_joy + joy))
            self.say(f" NIGHT MARKET  {hub.get('flavor', 'Lantern Alley is open.')}"
                     + (f" (+{joy} Joy){_w81}" if joy else ""))
            self._record(p, {"type": "nightmarket", "stall": "nm_01", "line": hub.get("roz_line", "")})
        rem = int(ctx.get("rem", 99)) - used
        while True:
            menu = self.menu(p, ctx, rem)
            a = self._ask(menu, " Which stall? ")
            if not a:
                break
            spent = self.stall(p, a, ctx, rem)
            if spent is None:
                break
            used += spent
            rem -= spent
        return used

    def menu(self, p, ctx, rem):
        wk = self._week(ctx)
        s = self.S(p)
        opts = []

        def add(key, sid, label, cost, effect, why=None, do=None, words=None):
            st = self.stalls.get(sid, {})
            opts.append({"key": key, "label": label, "cost": cost, "effect": effect,
                         "button_label": f"{label} · {cost} · {effect}", "flavor": st.get("flavor", ""),
                         "art": (os.path.join("art", "exp_nightmarket", st["art_file"]) if st.get("art_file") else None), "disabled": bool(why), "disabled_reason": why,
                         "category": "stall", "do": do, "words": words or effect})

        d = (self.stalls.get("nm_02") or {}).get("effect", {})
        price = _off(-int(d.get("cash", -35)))
        add("1", "nm_02", "Midnight Dumpling Cart", money(price), f"+{d.get('joy', 6)} Joy, shreds a Hangry card",
            ("One plate a week" if (d.get("max_uses_per_week") and s.get("dumpling_week") == wk) else
             (None if p.cash >= price else "Not enough cash")), do=f"Eat, {money(price)}")
        c = (self.stalls.get("nm_03") or {}).get("effect", {})
        why = None
        if s.get("crate_week") == wk:
            why = "One crate a week"
        elif rem < int(c.get("hours", 2)):
            why = "Not enough hours"
        elif p.cash < _off(int(c.get("buy_in_cash", 120))):
            why = "Not enough cash"
        lo, hi = min(c.get("flip_d6_cash", [20])), max(c.get("flip_d6_cash", [280]))
        add("2", "nm_03", "Benny's Back-Room Crate", f"{c.get('hours', 2)}h, {money(_off(c.get('buy_in_cash', 120)))}",
            f"roll 1d6: {money(lo)} to {money(hi)} back", why, do=f"Open one, {money(_off(c.get('buy_in_cash', 120)))}",
            words=f"Takes {c.get('hours', 2)} hours. Roll a die: what's in it sells for {money(lo)} to {money(hi)}.")
        r = (self.stalls.get("nm_04") or {}).get("effect", {})
        flawed = self.flawed_gear(p)
        why = ("No bargain gear to fix" if not flawed else
               ("Not enough hours" if rem < int(r.get("hours", 2)) else
                ("Not enough cash" if p.cash < _off(-int(r.get("cash", -40))) else None)))
        add("3", "nm_04", "Neon Repair Bench", f"{r.get('hours', 2)}h, {money(-int(r.get('cash', -40)))}",
            "fixes the flaw on one bargain gear item", why, do=f"Fix it, {money(-int(r.get('cash', -40)))}",
            words=f"Takes {r.get('hours', 2)} hours. Fixes the flaw on one bargain you own.")
        w = (self.stalls.get("nm_05") or {}).get("effect", {})
        fee = _off(-int(w.get("cash", 0) or 0))
        why = ("One swap a week" if (w.get("max_uses_per_week") and s.get("swap_week") == wk) else
               ("No clutter or plain shift to swap" if not self.swappable(p) else
                ("Not enough hours" if rem < int(w.get("hours", 2)) else
                 ("Not enough cash" if p.cash < fee else
                  ("Swap meet needs the full deck rules" if self._deck() is None else None)))))
        add("4", "nm_05", "Alleyway Swap Meet", f"{w.get('hours', 2)}h" + (f", {money(fee)}" if fee else ""),
            "trade a clutter or plain shift for an Uncommon card", why, do="Swap" + (f", {money(fee)}" if fee else ""),
            words=f"Takes {w.get('hours', 2)} hours. Trade a clutter card or a plain shift for a random Uncommon card.")
        left = [dd for did, dd in self.deals.items() if did not in s["deals"]]
        add("5", "nm_06", "Barnaby's Velvet Stall", "browse",
            (f"{len(left)} midnight exclusive{'s' if len(left) != 1 else ''}" if left else "sold out to you"),
            None if left else "You bought both exclusives", do="Have a look",
            words="Two things he sells nowhere else." if len(left) == 2 else "One thing left that he sells nowhere else.")
        opts.append({"key": "", "label": "Leave the market", "button_label": "Leave the market", "disabled": False,
                     "disabled_reason": None, "category": "leave"})
        return {"id": "desk_nightmarket", "title": "Lantern Alley Night Market",
                "subtitle": f"String lights and sizzling oil. You have {max(0, rem)} hours left, overtime included.",
                "input_mode": "buttons", "options": opts}

    def stall(self, p, a, ctx, rem):
        """Run one stall. Returns hours used, or None to leave."""
        menu = self.menu(p, ctx, rem)
        o = next((x for x in menu["options"] if x["key"] == a), None)
        if o is None or not o["key"]:
            return None
        if o.get("disabled"):
            self.say(f" {o['label']}: {(o.get('disabled_reason') or 'not now').lower()}.")
            return 0
        wk = self._week(ctx)
        s = self.S(p)
        if a == "1":
            e = self.stalls["nm_02"]["effect"]
            s["dumpling_week"] = wk
            p.cash -= _off(-int(e.get("cash", -35)))
            s["spent_cash"] += _off(-int(e.get("cash", -35)))
            _w81 = RL.over(p, joy=int(e.get("joy", 6)), bought=True)
            p.bonus_joy = max(-25, min(25, p.bonus_joy + int(e.get("joy", 6))))
            gone = self._shred_hangry(p) or (p.shred_clutter(int(e.get("shred", 1))) if hasattr(p, "shred_clutter") else 0)
            cp = getattr(sys.modules.get("grindline_play"), "coop_on", lambda: None)()
            back = 5 if cp is not None and cp.partner(p, "coop_harborline_market") else 0       # 0.8.9: once a week, as the dumplings are
            if back:
                p.cash += back
                _w81 += f" You are a partner at Harborline Fresh Market, so {money(back)} comes back."
            self.say(f" Dumplings, folded by hand. +{e.get('joy', 6)} Joy" + (", and a clutter card is gone." if gone else ".") + _w81)
            self._record(p, {"type": "nightmarket", "stall": "nm_02", "line": self.stalls["nm_02"].get("roz_line", "")})
            return int(e.get("hours", 0))
        if a == "2":
            e = self.stalls["nm_03"]["effect"]
            buy = _off(int(e.get("buy_in_cash", 120)))
            p.cash -= buy
            s["spent_cash"] += buy
            s["crate_week"] = wk
            roll = RL.roll(p, self.rng, 6, "Benny's crate", "Roll your d6: " + ", ".join(
                f"{i} = {money(v)}" for i, v in enumerate(e["flip_d6_cash"], 1)) + ".")
            win = int(e["flip_d6_cash"][roll - 1])
            what = e.get("flip_d6_labels", [""] * 6)[roll - 1]
            p.cash += win
            s["won_cash"] += win
            self.say(f" Benny cracks the crate. You roll a {roll}: {what}, resold for {money(win)} "
                     f"({'+' if win - buy >= 0 else ''}{money(win - buy)} on the night).")
            self._record(p, {"type": "nightmarket", "stall": "nm_03", "roll": roll, "cash": win - buy,
                             "line": self.stalls["nm_03"].get("roz_line", "")})
            return int(e.get("hours", 2))
        if a == "3":
            e = self.stalls["nm_04"]["effect"]
            flawed = self.flawed_gear(p)
            gid = flawed[0]
            if len(flawed) > 1 and not self.auto:
                names = self.desk.gear if self.desk is not None else {}
                sub = {"id": "nm_repair", "title": "Neon Repair Bench", "subtitle": "Which item gets the fix?",
                       "input_mode": "buttons",
                       "options": [{"key": str(i), "label": (names.get(g) or {}).get("name", g),
                                    "button_label": (names.get(g) or {}).get("name", g), "disabled": False,
                                    "disabled_reason": None} for i, g in enumerate(flawed, 1)]
                       + [{"key": "", "label": "Never mind", "button_label": "Never mind", "disabled": False,
                           "disabled_reason": None}]}
                b = self._ask(sub, " Fix which item? ")
                if not b.isdigit() or not 1 <= int(b) <= len(flawed):
                    return 0
                gid = flawed[int(b) - 1]
            p.gear[gid]["bargain"] = False
            p.cash -= _off(-int(e.get("cash", -40)))
            s["spent_cash"] += _off(-int(e.get("cash", -40)))
            nm = ((self.desk.gear if self.desk is not None else {}).get(gid) or {}).get("name", gid)
            self.say(f" The soldering iron hisses. Your {nm} is as good as full price now.")
            self._record(p, {"type": "nightmarket", "stall": "nm_04", "gear": gid,
                             "line": self.stalls["nm_04"].get("roz_line", "")})
            return int(e.get("hours", 2))
        if a == "4":
            e = self.stalls["nm_05"]["effect"]
            cards = self.swappable(p)
            pick = None
            if self.auto or len(cards) == 1:
                pick = cards[0]
            else:
                seen, uniq = set(), []
                for c in cards:
                    k = (c.get("id"), c.get("name"))
                    if k not in seen:
                        seen.add(k)
                        uniq.append(c)
                sub = {"id": "nm_swap", "title": "Alleyway Swap Meet", "subtitle": "Trade which card away?",
                       "input_mode": "buttons",
                       "options": [{"key": str(i), "label": c.get("name", c.get("id", "")),
                                    "button_label": f"Trade away {c.get('name', c.get('id', ''))}", "disabled": False,
                                    "disabled_reason": None} for i, c in enumerate(uniq, 1)]
                       + [{"key": "", "label": "Never mind", "button_label": "Never mind", "disabled": False,
                           "disabled_reason": None}]}
                b = self._ask(sub, " Trade which card? ")
                if not b.isdigit() or not 1 <= int(b) <= len(uniq):
                    return 0
                pick = uniq[int(b) - 1]
            for pile in (p.discard, p.deck):
                if pick in pile:
                    pile.remove(pick)
                    break
            s["swap_week"] = wk                         # 0.7.7 (Clock GEM-199): once a week, $20 booth fee
            fee = _off(-int(e.get("cash", 0) or 0))
            if fee:
                p.cash -= fee
                s["spent_cash"] += fee
            dk = self._deck()
            pool = [c for c in (getattr(dk, "pool", {}) or {}).get("uncommon", []) if int(c.get("act", 1)) <= self._act(ctx)]
            if not pool:
                pool = (getattr(dk, "pool", {}) or {}).get("uncommon", [])
            got = None
            if pool:
                import copy
                got = copy.deepcopy(self.rng.choice(pool))
                if hasattr(dk, "norm"):
                    try:
                        got = dk.norm(got)
                    except Exception:
                        pass
                p.add_card_to_deck(got)
            self.say(f" You trade away {pick.get('name', 'a card')}"
                     + (f" and walk off with {got.get('name')}." if got else "."))
            self._record(p, {"type": "nightmarket", "stall": "nm_05", "gave": pick.get("id"),
                             "got": (got or {}).get("id"), "line": self.stalls["nm_05"].get("roz_line", "")})
            return int(e.get("hours", 2))
        if a == "5":
            self.barnaby(p, ctx)
            return 0
        return 0

    def _shred_hangry(self, p):
        for pile in (getattr(p, "hand", []), getattr(p, "discard", []), getattr(p, "deck", [])):
            for i, c in enumerate(pile):
                if c.get("id") == "hangry":
                    pile.pop(i)
                    return 1
        return 0

    def deal_text(self, d):
        e = d.get("effects", {})
        bits = []
        if e.get("clout"):
            bits.append(f"+{e['clout']} Clout")
        if e.get("joy"):
            bits.append(f"+{e['joy']} Joy")
        if e.get("interview_bonus"):
            bits.append(f"+{e['interview_bonus']} on interviews")
        if e.get("peek_market"):
            bits.append("a look at next week's prices")
        if e.get("peek_herald"):
            bits.append("Monday's Herald early")
        return ", ".join(bits) or "a rare find"

    def barnaby(self, p, ctx):
        s = self.S(p)
        left = [d for did, d in self.deals.items() if did not in s["deals"]]
        if not left:
            return
        opts = [{"key": str(i), "label": d["name"], "cost": money(_off(d.get("cost_cash", 0))), "effect": self.deal_text(d),
                 "button_label": f"{d['name']} · {money(_off(d.get('cost_cash', 0)))} · {self.deal_text(d)}",
                 "disabled": p.cash < _off(d.get("cost_cash", 0)),
                 "disabled_reason": None if p.cash >= _off(d.get("cost_cash", 0)) else "Not enough cash",
                 "category": "deal"} for i, d in enumerate(left, 1)]
        opts.append({"key": "", "label": "Just looking", "button_label": "Just looking", "disabled": False,
                     "disabled_reason": None, "category": "leave"})
        menu = {"id": "nm_barnaby", "title": "Barnaby's Velvet Stall",
                "subtitle": f"Two midnight exclusives under a velvet lamp. Cash: {money(p.cash)}",
                "input_mode": "buttons", "options": opts}
        a = self._ask(menu, " Buy which exclusive? ")
        if not a.isdigit() or not 1 <= int(a) <= len(left):
            return
        d = left[int(a) - 1]
        cost = _off(d.get("cost_cash", 0))
        if p.cash < cost:
            self.say(" Barnaby smiles politely. You can't cover it tonight.")
            return
        p.cash -= cost
        s["spent_cash"] += cost
        s["deals"].append(d["id"])
        e, _l81 = d.get("effects", {}), ""
        if e.get("clout"):
            _l81 = RL.over(p, clout=int(e["clout"]), bought=True)
            p.standing = max(0, min(30, p.standing + int(e["clout"])))
        if e.get("joy"):
            _l81 += RL.over(p, joy=int(e["joy"]), bought=True)
            p.bonus_joy = max(-25, min(25, p.bonus_joy + int(e["joy"])))
        if e.get("interview_bonus"):
            s["hat"] = True
        if e.get("peek_market"):
            s["peek"] = True
            dk = self._deck()
            if dk is not None:
                dk.peek_pending = True        # 0.7.8 (GEM-196): next week's prices land in Sunday's ticker
        if e.get("peek_herald"):
            s["peek_herald"] = self._peek_herald(ctx)
        self.say(f" Barnaby wraps the {d['name']} in tissue. {self.deal_text(d)}.{_l81}")
        if s.get("peek_herald"):
            self.say(f" Tucked inside is Monday's Herald, still warm: \"{s['peek_herald']}\"")
        self._record(p, {"type": "nightmarket", "stall": "nm_06", "deal": d["id"],
                         "line": self.stalls.get("nm_06", {}).get("roz_line", "")})

    def _peek_herald(self, ctx):
        gp = _gp()
        news = getattr(gp, "NEWS", None) if gp else None
        if news is None or not getattr(news, "enabled", False):
            return ""
        try:
            item = news.peek_next(self._week(ctx))
        except Exception:
            return ""
        return (item or {}).get("headline", "") if item else ""

    def summary(self, p):
        s = self.S(p)
        return {"visits": s["visits"], "spent_cash": s["spent_cash"], "won_cash": s["won_cash"], "deals": list(s["deals"])}

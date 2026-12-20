#!/usr/bin/env python3
"""GRINDLINE 0.7.3 City Desk: the player's own Shop, Insurance and Stocks windows.

0.6.2 (GEM-121 / GEM-127) added the rules for a remote shop errand, the CTSE exchange unlock and three insurance
policies, but no way for the player to use them: the human seat could only shop by landing on a store square, and
with Auto-Invest off by default it could never buy a share. This module is that way in.

  Shop       -1h, once a week (free while you stand on a store square or Auto & Tech for gear).
             Pick one of the four stores (its full shop window) or Gear & Big Buys (the gear list from
             grindline_data.json: E-Scooter, Tailored Suit, Dual-Monitor Rig...).
  Insurance  0h. Buy or cancel Crosstown Care / Harborline Shield / Crosstown Continuity, Standard or Cut-Rate.
             Premiums are billed every Sunday after rent (grindline_062_systems), so buying costs nothing today.
  Stocks     -1h the first time each week (0h on #16 CTSE Exchange, on the finance path, with an unmortgaged
             Dual-Monitor Rig, or on a Flash Boom week). Buy and sell any CTSE ticker at this week's price,
             and switch Auto-Invest on or off.

The engine calls Desk.run() when the player's card pick comes back as ("desk", kind); the hours it returns are
spent like a card's. Every window is a structured menu (set_menu + ask), so the text game and the 3D game share it.
No numbers are hard-coded here: prices come from grindline_data.json, grindline_shop.json and grindline_062_systems.
"""
from __future__ import annotations

import os
import sys

DESK_KINDS = ("shop", "insurance", "stocks")
DESK_LABELS = {"shop": "Shop", "insurance": "Insurance", "stocks": "Stocks", "night": "Night Market"}


def _gp():
    return sys.modules.get("grindline_play")


def money(v):
    return f"-${-v:,.0f}" if v < 0 else f"${v:,.0f}"


SELL_FEE_PCT = 0.02          # 0.7.4 (Clock GEM-175): 2% on a manual sale, $5 minimum, none on the finance path
SELL_FEE_MIN = 5


def sell_fee(p, total):
    if total <= 0 or getattr(p, "path_id", "") == "finance":
        return 0
    return int(max(SELL_FEE_MIN, round(total * SELL_FEE_PCT)))


def desk_pick(kind):
    """The candidate tuple a UI hands back to the engine to open a desk window."""
    return (0.0, -1, "desk", {"desk": kind, "name": DESK_LABELS.get(kind, kind.title()), "type": "desk"}, 0, 0)


def is_desk_pick(pick):
    return isinstance(pick, tuple) and len(pick) >= 3 and pick[2] == "desk"


class Desk:
    def __init__(self, data, sys062=None, shop=None, say=print, ask=input, auto=False):
        self.data = data
        self.nightmarket = None
        self.sys = sys062
        self.shop = shop
        self.say = say
        self.ask = ask
        self.auto = bool(auto)
        self.gear = {g["id"]: g for g in data.get("gear", [])}
        self.tickers = data.get("market", {}).get("tickers", {})
        self.bargain_mode = False

    # ------------------------------------------------------------------ helpers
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

    def _ask(self, menu, prompt):
        self._set_menu(menu)
        try:
            for o in menu["options"]:
                if o.get("key"):
                    self.say(f"   {o['key']}. {o.get('button_label') or o.get('label')}"
                             + (f"  [{o['disabled_reason']}]" if o.get("disabled") else ""))
            try:
                a = self.ask(prompt)
            except EOFError:
                a = ""
            return (a or "").strip().lower()
        finally:
            self._set_menu(None)

    def _S(self, p):
        return self.sys.S(p) if self.sys is not None else {}

    def _week(self, ctx):
        return int((ctx or {}).get("week") or (self.sys.week if self.sys else 0) or 0)

    def shop_here(self, p):
        if self.shop is None:
            return None
        return self.shop.by_space.get(int(getattr(p, "pos", -1)))

    def errand_cost(self, p, ctx):
        """1 hour for the weekly errand, 0 once it has been run this week."""
        s = self._S(p)
        wk = self._week(ctx)
        return 0 if (wk and s.get("shop_errand_week") == wk) else 1

    def shop_cost(self, p, ctx):
        """(hours, reason_if_blocked) for opening the Shop window."""
        if self.shop_here(p):
            return 0, None
        s = self._S(p)
        wk = self._week(ctx)
        if s.get("shop_errand_week") == wk and wk:
            return 0, None          # errand already run this week: the window reopens free
        rem = int((ctx or {}).get("rem", 99))
        if rem < 1:
            return 1, "No hours left this week"
        return 1, None

    def stocks_cost(self, p, ctx):
        if self.sys is None:
            return 0, None
        h = self.sys.exchange_cost_hours(p, (ctx or {}).get("nx"))
        if h and int((ctx or {}).get("rem", 99)) < h:
            return h, "No hours left this week"
        return h, None

    def options(self, p, ctx=None):
        """Buttons for the main screen: [{key, label, hours, disabled, reason, note}]."""
        out = []
        sh, sr = self.shop_cost(p, ctx)
        here = self.shop_here(p)
        out.append({"key": "shop", "label": "Shop", "hours": sh, "disabled": bool(sr), "reason": sr,
                    "note": (f"You're at {here}: free" if here else ("Errand paid: free" if sh == 0 else "Errand: 1h, once a week"))})
        held = len(self._S(p).get("policies", {})) if self.sys else 0
        out.append({"key": "insurance", "label": "Insurance", "hours": 0, "disabled": self.sys is None,
                    "reason": None if self.sys else "Not in this rules edition",
                    "note": f"{held} of 3 policies" if self.sys else ""})
        th, tr = self.stocks_cost(p, ctx)
        owned = sum(1 for v in getattr(p, "portfolio", {}).values() if v > 0)
        out.append({"key": "stocks", "label": "Stocks", "hours": th, "disabled": bool(tr), "reason": tr,
                    "note": ("Exchange open: free" if th == 0 else "Opens for 1h this week") + (f" · {owned} held" if owned else "")})
        nm = getattr(self, "nightmarket", None)          # 0.7.4: Night Market expansion adds a fourth window
        if nm is not None:
            out.append(nm.option(p, ctx))
        return out

    # ------------------------------------------------------------------ entry point
    def run(self, p, kind, ctx=None):
        """Open one desk window for p. Returns the hours it used (0 or 1)."""
        ctx = dict(ctx or {})
        if kind == "shop":
            return self.run_shop(p, ctx)
        if kind == "insurance":
            self.run_insurance(p, ctx)
            return 0
        if kind == "stocks":
            return self.run_stocks(p, ctx)
        if kind == "night" and getattr(self, "nightmarket", None) is not None:
            return int(self.nightmarket.run(p, ctx) or 0)
        return 0

    # ------------------------------------------------------------------ shop
    def run_shop(self, p, ctx):
        cost, why = self.shop_cost(p, ctx)
        if why:
            self.say(f" The shops will have to wait: {why.lower()}.")
            return 0
        here = self.shop_here(p)
        names = list(self.shop.shops.keys()) if self.shop else []
        opts = []
        for i, nm in enumerate(names, 1):
            specials = [self.shop.items[iid]["name"] for iid in self.shop.specials.get(nm, []) if iid in self.shop.items]
            tag = "you're here, free" if nm == here else ("1h errand" if self.errand_cost(p, ctx) else "free")
            opts.append({"key": str(i), "label": nm, "cost": tag, "effect": ", ".join(specials[:3]) or "Browse",
                         "button_label": f"{nm} · {tag} · " + (", ".join(specials[:3]) or "browse"),
                         "disabled": False, "disabled_reason": None, "category": "store", "shop": nm})
        g_tag = "free" if (here == "Auto & Tech" or not self.errand_cost(p, ctx)) else "1h errand"
        opts.append({"key": "g", "label": "Gear & Big Buys", "cost": g_tag, "effect": "Scooter, Suit, Monitors and more",
                     "button_label": f"Gear & Big Buys · {g_tag} · scooter, suit, monitors and more",
                     "disabled": False, "disabled_reason": None, "category": "store"})
        _gpm = _gp()
        if getattr(_gpm, "G076", None) is not None:          # 0.7.6: you choose your home and memberships yourself
            hm = self.data.get("housing") or []
            cur = hm[int(getattr(p, "housing_idx", 0))]["name"] if hm else ""
            opts.append({"key": "h", "label": "Move House", "cost": "free", "effect": f"Now: {cur}. Homes, Loft buyout, gym and insurance",
                         "button_label": f"Move House · free · now {cur}",
                         "disabled": False, "disabled_reason": None, "category": "store"})
        opts.append({"key": "", "label": "Close", "button_label": "Close", "disabled": False, "disabled_reason": None,
                     "category": "leave"})
        menu = {"id": "desk_shop", "title": "Crosstown Shops",
                "subtitle": (f"You're standing at {here}, so it's free. " if here else
                             ("Running errands costs 1 hour, once a week. " if cost else "Your errand is paid for this week. "))
                            + f"Cash: {money(p.cash)}",
                "input_mode": "buttons", "options": opts}
        self.say(" SHOPS  Pick a store, or Gear & Big Buys.")
        a = self._ask(menu, " Which store? ")
        if not a:
            return 0
        errand = self.errand_cost(p, ctx)
        if a == "h":
            self.run_home(p, ctx)
            return 0
        if a == "g":
            free_gear = (here == "Auto & Tech")
            used = 0 if free_gear else errand
            if used and int(ctx.get("rem", 99)) < used:
                self.say(" No hours left for an errand this week.")
                return 0
            if used:
                self._S(p)["shop_errand_week"] = self._week(ctx)
            self.run_gear(p, ctx)
            return used
        if a.isdigit() and 1 <= int(a) <= len(names):
            nm = names[int(a) - 1]
            used = 0 if nm == here else errand
            if used and int(ctx.get("rem", 99)) < used:
                self.say(" No hours left for an errand this week.")
                return 0
            if used:
                self._S(p)["shop_errand_week"] = self._week(ctx)
            self.shop._visit(p, nm)
            return used
        return 0

    def gear_effect(self, g):
        bits = []
        if g.get("bonus_hours"):
            bits.append(f"+{g['bonus_hours']}h a week")
        if g.get("joy"):
            bits.append(f"+{g['joy']} Joy")
        if g.get("clout"):
            bits.append(f"+{g['clout']} Clout")
        if g.get("interview_bonus"):
            bits.append(f"+{g['interview_bonus']} interviews")
        if g.get("study_bonus"):
            bits.append(f"+{g['study_bonus']} study")
        if g.get("zero_trade"):
            bits.append("free trades")
        if g.get("ot_discount"):
            bits.append(f"{g['ot_discount']} free overtime h")
        if g.get("ignore_hangry"):
            bits.append("no Hangry")
        if g.get("extra_draw"):
            bits.append(f"+{g['extra_draw']} card draw")
        if g.get("immune_strike"):
            bits.append("strike-proof")
        return ", ".join(bits) or "Nice to have"

    def run_gear(self, p, ctx):
        while True:
            opts = []
            for gid, g in self.gear.items():
                owned = gid in getattr(p, "gear", {})
                bargain = self.bargain_mode and g.get("bargain") is not None
                price = g["bargain"] if bargain else g["retail"]
                eff = self.gear_effect(g)
                dis = "Already yours" if owned else (f"Need {money(price - p.cash)} more" if p.cash < price else None)
                opts.append({"key": gid, "label": g["name"], "cost": money(price), "effect": eff,
                             "button_label": f"{g['name']} · {money(price)}{' bargain' if bargain else ''} · {eff}",
                             "disabled": bool(dis), "disabled_reason": dis, "category": "buy", "item_id": gid})
            opts.append({"key": "t", "label": "Bargain bin", "cost": "",
                         "effect": "half price, 1-in-6 flaw" if not self.bargain_mode else "back to full price",
                         "button_label": ("Show bargain prices · half price, 1-in-6 flaw" if not self.bargain_mode
                                          else "Show full prices · no flaws"),
                         "disabled": False, "disabled_reason": None, "category": "action"})
            opts.append({"key": "", "label": "Done", "button_label": "Done shopping", "disabled": False,
                         "disabled_reason": None, "category": "leave"})
            menu = {"id": "desk_gear", "title": "Gear & Big Buys",
                    "subtitle": "Gear works every week you own it. Bargains are half price but sometimes act up. "
                                + f"Cash: {money(p.cash)}",
                    "input_mode": "buttons", "options": opts}
            a = self._ask(menu, " Buy which? ")
            if not a:
                return
            if a == "t":
                self.bargain_mode = not self.bargain_mode
                continue
            if a in self.gear and a not in getattr(p, "gear", {}):
                g = self.gear[a]
                bargain = self.bargain_mode and g.get("bargain") is not None
                price = g["bargain"] if bargain else g["retail"]
                if p.cash < price:
                    self.say(f" Not enough cash for the {g['name']}.")
                    continue
                p.cash -= price
                p.gear[a] = {"bargain": bargain, "mortgaged": False}
                self.say(f" You bought the {g['name']} for {money(price)}.")
                self._record(p, {"type": "buy", "category": "gear", "item_id": a, "item": g["name"], "price": price,
                                 "bargain": bargain, "manual": True,
                                 "caption": f"You bought {g['name']} (-{money(price)})."})

    # ------------------------------------------------------------------ 0.7.6 Move House
    HOME_ART = {"walkup": "apt_tier1_studio", "studio": "apt_tier2_flat", "condo": "apt_tier2_flat",
                "loft": "apt_tier3_penthouse"}

    def run_home(self, p, ctx):
        """Quill GEM-186 words. Pick a home (rent is billed every four weeks), buy the Loft out, and switch the
        Gym & Sauna Pass or FinePrint Mutual on or off. The game no longer does any of this for you."""
        gpm = _gp()
        tx = ((getattr(gpm, "G076", None).text if getattr(gpm, "G076", None) is not None else {}) or {}).get("move_house") or {}
        homes = tx.get("homes") or {}
        subs = {sx["id"]: sx for sx in self.data.get("subscriptions", [])}
        while True:
            hm = self.data.get("housing") or []
            cur = int(getattr(p, "housing_idx", 0))
            opts = []
            for i, h in enumerate(hm):
                ht = homes.get(h["id"]) or {}
                here_now = (i == cur)
                need = h["rent"] - p.cash if p.cash < h["rent"] else 0
                dis = tx.get("already_here", "You already live here.") if here_now else (
                    str(tx.get("not_enough_cash", "Need {cash} more to cover the move.")).replace("{cash}", money(need)) if need > 0 else None)
                if h["id"] == "loft" and getattr(p, "loft_owned", False):
                    dis = "You own it"
                eff = f"+{h.get('joy', 0)} Joy, saves {h.get('commute_save', 0)}h a week" + (", shreds 1 clutter a month" if h.get("monthly_shred") else "")
                opts.append({"key": f"m{i}", "label": ht.get("name") or h["name"],
                             "cost": f"{money(h['rent'])} a month", "effect": eff,
                             "flavor": str(ht.get("flavor", "")).replace("{commute_save}", str(h.get("commute_save", 0))),
                             "button_label": f"{ht.get('name') or h['name']} · {money(h['rent'])}/mo · {eff}",
                             "disabled": bool(dis), "disabled_reason": dis, "category": "buy",
                             "art": os.path.join("art", "homes", self.HOME_ART.get(h["id"], "apt_tier1_studio") + ".png")})
            loft = next((h for h in hm if h.get("buyout")), None)
            if loft and not getattr(p, "loft_owned", False):
                need = loft["buyout"] - p.cash
                opts.append({"key": "bl", "label": str(tx.get("buyout_button", "Buy Out Loft ({buyout})")).replace("{buyout}", money(loft["buyout"])),
                             "cost": money(loft["buyout"]), "effect": "Own the Loft: no rent, and Early Retirement needs it",
                             "button_label": f"Buy the Harborline Loft · {money(loft['buyout'])}",
                             "disabled": need > 0, "disabled_reason": (f"Need {money(need)} more" if need > 0 else None),
                             "category": "buy", "art": os.path.join("art", "homes", "apt_tier3_penthouse.png")})
            for sid, label, eff in (("gym", "Gym & Sauna Pass", "a weekly sauna session shreds clutter"),
                                    ("insurance", "FinePrint Mutual", "covers insurable bad events")):
                if sid in subs:
                    on = sid in getattr(p, "subscriptions", set())
                    opts.append({"key": f"s:{sid}", "label": f"{'Cancel' if on else 'Join'} {label} · {money(subs[sid]['monthly'])}/mo",
                                 "cost": f"{money(subs[sid]['monthly'])} a month", "effect": "", "detail": eff,
                                 "button_label": f"{'Cancel' if on else 'Join'} {label} · {money(subs[sid]['monthly'])}/mo",
                                 "disabled": False, "disabled_reason": None, "category": "action"})   # 0.7.6: subscriptions sit on the bottom row
            opts.append({"key": "", "label": tx.get("cancel_button", "Stay Put"), "button_label": tx.get("cancel_button", "Stay Put"),
                         "disabled": False, "disabled_reason": None, "category": "leave"})
            menu = {"id": "desk_home", "title": tx.get("title", "Move House"),
                    "subtitle": tx.get("subtitle", "Pick a Crosstown home that fits your budget and commute.") + f" Cash: {money(p.cash)}",
                    "input_mode": "buttons", "options": opts}
            a = self._ask(menu, " Which home? ")
            if not a:
                return
            if a.startswith("m") and a[1:].isdigit() and int(a[1:]) < len(hm):
                i = int(a[1:])
                h = hm[i]
                if i == cur or p.cash < h["rent"] or (h["id"] == "loft" and getattr(p, "loft_owned", False)):
                    continue
                p.housing_idx = i
                nm = (homes.get(h["id"]) or {}).get("name") or h["name"]
                self.say(" " + str(tx.get("moved_toast", "Welcome home to {home}.")).replace("{home}", nm))
                self._record(p, {"type": "buy", "category": "housing", "item_id": h["id"], "item": h["name"],
                                 "price": h["rent"], "manual": True, "caption": f"You moved into {h['name']}."})
                continue
            if a == "bl" and loft and not getattr(p, "loft_owned", False) and p.cash >= loft["buyout"]:
                p.cash -= loft["buyout"]
                p.loft_owned = True
                p.housing_idx = hm.index(loft)
                self.say(f" The Harborline Loft is yours. No more rent.")
                self._record(p, {"type": "buy", "category": "loft", "item_id": "loft", "item": loft["name"],
                                 "price": loft["buyout"], "manual": True, "caption": f"You bought {loft['name']} (-{money(loft['buyout'])})."})
                continue
            if a.startswith("s:"):
                sid = a[2:]
                subset = getattr(p, "subscriptions", None)
                if subset is None:
                    continue
                if sid in subset:
                    subset.discard(sid)
                    self.say(f" Cancelled {subs[sid]['name']}.")
                else:
                    subset.add(sid)
                    self.say(f" Joined {subs[sid]['name']}: {money(subs[sid]['monthly'])} a month.")
                continue

    # ------------------------------------------------------------------ insurance
    def run_insurance(self, p, ctx):
        if self.sys is None:
            return
        import grindline_062_systems as s62
        pols = s62.POLICIES
        while True:
            held = self._S(p).setdefault("policies", {})
            opts = []
            n = 0
            for pk, info in pols.items():
                tier = held.get(pk)
                if tier:
                    n += 1
                    opts.append({"key": f"c{n}", "label": f"Cancel {info['name']}", "cost": "",
                                 "effect": f"{tier.replace('_', '-').title()} now",
                                 "button_label": f"Cancel {info['name']} · you have {tier.replace('_', '-').title()} ({money(info[tier])}/wk)",
                                 "disabled": False, "disabled_reason": None, "category": "cancel", "policy": pk})
                else:
                    for t in ("standard", "cut_rate"):
                        n += 1
                        tname = "Standard" if t == "standard" else "Cut-Rate"
                        note = "always pays" if t == "standard" else "1-in-6 claims denied"
                        opts.append({"key": f"{'s' if t == 'standard' else 'r'}{list(pols).index(pk) + 1}",
                                     "label": f"{info['name']} {tname}", "cost": f"{money(info[t])}/wk",
                                     "effect": info["covers"],
                                     "button_label": f"{info['name']} {tname} · {money(info[t])} a week · {note} · {info['domain']}",
                                     "disabled": False, "disabled_reason": None, "category": "buy", "policy": pk,
                                     "tier": t})
            opts.append({"key": "", "label": "Close", "button_label": "Close", "disabled": False,
                         "disabled_reason": None, "category": "leave"})
            menu = {"id": "desk_insurance", "title": "FinePrint Mutual · Insurance Desk",
                    "subtitle": "No hours. Premiums come out every Sunday after rent; if you can't pay, the policy "
                                "lapses quietly. Cut-Rate is cheaper, but 1 claim in 6 is denied with a $35 fee. "
                                + f"Cash: {money(p.cash)}",
                    "input_mode": "buttons", "options": opts}
            a = self._ask(menu, " Insurance? ")
            if not a:
                return
            hit = next((o for o in opts if o["key"] == a and o.get("policy")), None)
            if not hit:
                continue
            info = pols[hit["policy"]]
            if hit["category"] == "cancel":
                held.pop(hit["policy"], None)
                self.say(f" You cancelled {info['name']}.")
                self._record(p, {"type": "buy", "category": "insurance", "item_id": hit["policy"], "item": info["name"],
                                 "price": 0, "action": "cancel", "caption": f"You cancelled {info['name']}."})
            else:
                held[hit["policy"]] = hit["tier"]
                tname = "Standard" if hit["tier"] == "standard" else "Cut-Rate"
                self.say(f" You signed up for {info['name']} ({tname}), {money(info[hit['tier']])} a week from Sunday.")
                self._record(p, {"type": "buy", "category": "insurance", "item_id": hit["policy"],
                                 "item": f"{info['name']} ({tname})", "price": info[hit["tier"]], "action": "buy",
                                 "caption": f"You insured yourself with {info['name']} ({tname})."})

    # ------------------------------------------------------------------ stocks
    def run_stocks(self, p, ctx):
        cost, why = self.stocks_cost(p, ctx)
        if why:
            self.say(f" The exchange will have to wait: {why.lower()}.")
            return 0
        prices = (ctx or {}).get("prices") or {}
        if not prices:
            self.say(" The exchange is closed: no prices this week.")
            return 0
        if cost and self.sys is not None:
            self.sys.S(p)["exchange_unlocked_week"] = self.sys.week
        tks = [t for t in self.tickers if t in prices]
        while True:
            opts = []
            for i, tk in enumerate(tks, 1):
                pr = prices[tk]
                base = self.tickers[tk].get("base", pr)
                mv = (pr - base) / float(base) * 100 if base else 0
                own = int(p.portfolio.get(tk, 0))
                dis = f"Need {money(pr - p.cash)} more" if p.cash < pr else None
                opts.append({"key": f"b{i}", "label": f"Buy {tk}", "cost": money(pr), "effect": self.tickers[tk]["name"],
                             "button_label": f"Buy {tk} · {money(pr)} ({mv:+.0f}% vs base) · {self.tickers[tk]['name']}",
                             "disabled": bool(dis), "disabled_reason": dis, "category": "buy", "ticker": tk})
                opts.append({"key": f"s{i}", "label": f"Sell {tk}", "cost": money(pr), "effect": f"you own {own}",
                             "button_label": f"Sell {tk} · {money(pr)} each · you own {own} · 2% fee, $5 min",
                             "disabled": own <= 0, "disabled_reason": None if own > 0 else "You own none",
                             "category": "sell", "ticker": tk})
            auto = bool(self._S(p).get("auto_invest"))
            opts.append({"key": "a", "label": "Auto-Invest", "cost": "", "effect": "on" if auto else "off",
                         "button_label": f"Auto-Invest is {'ON' if auto else 'OFF'} · switch it {'off' if auto else 'on'}",
                         "disabled": self.sys is None, "disabled_reason": None, "category": "action"})
            opts.append({"key": "", "label": "Close", "button_label": "Leave the exchange", "disabled": False,
                         "disabled_reason": None, "category": "leave"})
            hold = sum(int(q) * prices.get(t, 0) for t, q in p.portfolio.items())
            menu = {"id": "desk_stocks", "title": "CTSE Exchange",
                    "subtitle": f"This week's prices. Your shares are worth {money(hold)}. "
                                "Dividends pay every 4th Sunday; selling costs 2% (at least $5, free on the Finance path); prices move with the Herald and Market Pulse. "
                                + f"Cash: {money(p.cash)}",
                    "input_mode": "buttons", "options": opts}
            a = self._ask(menu, " Trade? ")
            if not a:
                return cost
            if a == "a" and self.sys is not None:
                self.sys.S(p)["auto_invest"] = not auto
                self.say(f" Auto-Invest is now {'on' if not auto else 'off'}.")
                continue
            hit = next((o for o in opts if o["key"] == a and o.get("ticker") and not o.get("disabled")), None)
            if not hit:
                continue
            tk = hit["ticker"]
            pr = prices[tk]
            if hit["category"] == "buy":
                mx = int(p.cash // pr)
                q = self._ask_qty(p, f"Buy {tk}", pr, mx, buying=True)
                if q > 0:
                    tot = q * pr
                    p.cash -= tot
                    p.portfolio[tk] = int(p.portfolio.get(tk, 0)) + q
                    self.say(f" You bought {q} {tk} for {money(tot)}.")
                    self._record(p, {"type": "stock", "action": "buy", "ticker": tk, "qty": q, "price": pr,
                                     "total": tot, "manual": True, "caption": f"You bought {q} {tk} (-{money(tot)})."})
            else:
                own = int(p.portfolio.get(tk, 0))
                q = self._ask_qty(p, f"Sell {tk}", pr, own, buying=False)
                if q > 0:
                    tot = q * pr
                    fee = sell_fee(p, tot)          # 0.7.4: Clock GEM-175 brokerage fee on manual sales
                    p.cash += tot - fee
                    p.portfolio[tk] = own - q
                    self.say(f" You sold {q} {tk} for {money(tot)}" + (f" ({money(fee)} brokerage fee)." if fee else "."))
                    self._record(p, {"type": "stock", "action": "sell", "ticker": tk, "qty": q, "price": pr,
                                     "total": tot - fee, "fee": fee, "manual": True,
                                     "caption": f"You sold {q} {tk} (+{money(tot - fee)})."})

    def _ask_qty(self, p, title, price, most, buying=True):
        if most <= 0:
            return 0
        opts = []
        for q in (1, 5, 10):
            if q < most:
                opts.append({"key": str(q), "label": f"{q} share{'s' if q > 1 else ''}", "cost": money(q * price),
                             "effect": "", "button_label": f"{q} share{'s' if q > 1 else ''} · {money(q * price)}",
                             "disabled": False, "disabled_reason": None, "category": "qty", "qty": q})
        opts.append({"key": "m", "label": "All I can" if buying else "All of them", "cost": money(most * price),
                     "effect": f"{most} shares", "button_label": f"{'All I can afford' if buying else 'All of them'} · "
                                                                  f"{most} share{'s' if most > 1 else ''} · {money(most * price)}",
                     "disabled": False, "disabled_reason": None, "category": "qty", "qty": most})
        opts.append({"key": "", "label": "Back", "button_label": "Back", "disabled": False, "disabled_reason": None,
                     "category": "leave"})
        menu = {"id": "desk_qty", "title": title, "subtitle": f"{money(price)} a share. Cash: {money(p.cash)}",
                "input_mode": "buttons", "options": opts}
        a = self._ask(menu, " How many? ")
        hit = next((o for o in opts if o["key"] == a and o.get("qty")), None)
        return int(hit["qty"]) if hit else 0

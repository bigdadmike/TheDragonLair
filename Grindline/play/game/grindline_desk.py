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

import grindline_rulings0717 as RL  # 0.7.17 rules fixes; RL.on() is None under older rules

DESK_KINDS = ("shop", "insurance", "stocks")
DESK_LABELS = {"career": "Career Desk", "shop": "Shop", "insurance": "Insurance", "stocks": "Stocks", "night": "Night Market"}


def _gp():
    return sys.modules.get("grindline_play")


def money(v):
    return f"-${-v:,.0f}" if v < 0 else f"${v:,.0f}"


SELL_FEE_PCT = 0.02          # 0.7.4 (Clock GEM-175): 2% on a manual sale, $5 minimum, none on the finance path
SELL_FEE_MIN = 5


def sell_fee(p, total):
    if total <= 0 or getattr(p, "path_id", "") == "finance":
        return 0
    return int(max(SELL_FEE_MIN, round(total * (SELL_FEE_PCT + _law_fee()))))


def _law():
    """0.8.8: the Crosstown Council, when it is ticked for this season; else None."""
    g = _gp()
    return g.council_on() if g is not None and hasattr(g, "council_on") else None


def _law_fee():
    return _law().sell_fee() if _law() is not None else 0.0


def fee_pct():
    """"2%", or "3%" while the Small-Holder Tax Cap is the law."""
    return f"{round((SELL_FEE_PCT + _law_fee()) * 100)}%"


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
        if _law() is not None and _law().errand_free(p):
            return 0                    # 0.8.8: the Chair's sash
        return 0 if (wk and s.get("shop_errand_week") == wk) else 1

    def shop_cost(self, p, ctx):
        """(hours, reason_if_blocked) for opening the Shop window."""
        if self.shop_here(p):
            return 0, None
        s = self._S(p)
        wk = self._week(ctx)
        if (s.get("shop_errand_week") == wk and wk) or self.errand_cost(p, ctx) == 0:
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
        out.append({
            "key": "career",
            "label": "Career Desk",
            "hours": 0,
            "disabled": False,
            "reason": None,
            "note": f"Tier {getattr(p, 'tier', 1)} - Apply (4h), Extra Shift, Night Study, Pivot",
        })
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
        if kind == "career":
            return self.run_career(p, ctx)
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
                             ("Running errands costs 1 hour, once a week. " if cost else ("The Chair's sash: your errand is free. " if _law() is not None and _law().errand_free(p) else "Your errand is paid for this week. ")))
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
        import grindline_overhaul0713 as _ov
        import grindline_ux0713 as _ux
        while True:
            opts = []
            for gid, g in self.gear.items():
                owned = gid in getattr(p, "gear", {})
                bargain = self.bargain_mode and g.get("bargain") is not None
                price = g["bargain"] if bargain else g["retail"]
                eff = self.gear_effect(g)
                ride = _ux.transport_note(p, gid, self.gear)      # 0.7.17: "Replaces your E-Scooter. You get $X back."
                have_h = _ov.transport_bonus_hours(p)
                _, credit = _ov.transport_tradein_credit(p, gid, self.gear)
                price = max(0, price - credit)
                dis = "Already yours" if owned else (
                    "You already own better" if 0 < _ov.TRANSPORT_BONUS.get(gid, 99) <= have_h else
                    (f"Need {money(price - p.cash)} more" if p.cash < price else None))
                opts.append({"key": gid, "label": g["name"], "cost": money(price), "effect": eff,
                             "button_label": f"{g['name']} · {money(price)}{' bargain' if bargain else ''} · {eff}",
                             "disabled": bool(dis), "disabled_reason": dis, "category": "buy", "item_id": gid,
                             "ride_note": ride if not dis or not str(dis).startswith("You already own better") else ""})
            opts.append({"key": "t", "label": "Bargain bin", "cost": "",
                         "effect": "half price, 1-in-6 flaw" if not self.bargain_mode else "back to full price",
                         "button_label": ("Show bargain prices · half price, 1-in-6 flaw" if not self.bargain_mode
                                          else "Show full prices · no flaws"),
                         "disabled": False, "disabled_reason": None, "category": "action"})
            opts.append({"key": "", "label": "Done", "button_label": "Done shopping", "disabled": False,
                         "disabled_reason": None, "category": "leave"})
            menu = {"id": "desk_gear", "title": "Gear & Big Buys",
                    "subtitle": "Gear works every week you own it, but you use one ride at a time. Bargains are half price but sometimes act up. "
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
                if a in _ov.TRANSPORT_BONUS and _ov.transport_bonus_hours(p) >= _ov.TRANSPORT_BONUS[a]:
                    self.say(" Your ride already saves more hours than that one.")
                    continue
                old_tr, credit = _ov.transport_tradein_credit(p, a, self.gear)
                price = max(0, (g["bargain"] if bargain else g["retail"]) - credit)
                if p.cash < price:
                    self.say(f" Not enough cash for the {g['name']}.")
                    continue
                if old_tr:
                    p.gear.pop(old_tr, None)
                    self.say(f"  Trade-in credit for your {self.gear[old_tr]['name']}: -{money(credit)}.")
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
                # 0.7.17: a partner pays half the rent, and the window showed the whole of it ($250 for a $125 bill)
                rent_you = h["rent"] * (0.5 if RL.on() is not None and getattr(p, "partner", False) else 1)
                need = max(0, rent_you - p.cash)       # 0.8.0: your half is what you must have, not the whole rent (Dexter)
                dis = tx.get("already_here", "You already live here.") if here_now else (
                    str(tx.get("not_enough_cash", "Need {cash} more to cover the move.")).replace("{cash}", money(need)) if need > 0 else None)
                if h["id"] == "loft" and getattr(p, "loft_owned", False):
                    dis = "You own it"
                eff = f"+{h.get('joy', 0)} Joy, saves {h.get('commute_save', 0)}h a week" + (", shreds 1 clutter a month" if h.get("monthly_shred") else "")
                opts.append({"key": f"m{i}", "label": ht.get("name") or h["name"],
                             "cost": f"{money(rent_you)} a month", "effect": eff,
                             "flavor": str(ht.get("flavor", "")).replace("{commute_save}", str(h.get("commute_save", 0))),
                             "button_label": f"{ht.get('name') or h['name']} · {money(rent_you)}/mo · {eff}",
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
                if sid in subs and not (sid == "insurance" and RL.on() is not None and RL.on().is_on("one_insurance_desk")):
                    on = sid in getattr(p, "subscriptions", set())
                    opts.append({"key": f"s:{sid}", "label": f"{'Cancel' if on else 'Join'} {label} · {money(subs[sid]['monthly'])}/mo",
                                 "cost": f"{money(subs[sid]['monthly'])} a month", "effect": "", "detail": eff,
                                 "button_label": f"{'Cancel' if on else 'Join'} {label} · {money(subs[sid]['monthly'])}/mo",
                                 "disabled": False, "disabled_reason": None, "category": "action"})   # 0.7.6: subscriptions sit on the bottom row
            opts.append({"key": "", "label": tx.get("cancel_button", "Stay Put"), "button_label": tx.get("cancel_button", "Stay Put"),
                         "disabled": False, "disabled_reason": None, "category": "leave"})
            menu = {"id": "desk_home", "title": tx.get("title", "Move House"),
                    "subtitle": tx.get("subtitle", "Pick a Crosstown home that fits your budget and commute.")
                    + (" Your partner pays half; these prices are your half." if RL.on() is not None and getattr(p, "partner", False) else "") + f" Cash: {money(p.cash)}",
                    "input_mode": "buttons", "options": opts}
            a = self._ask(menu, " Which home? ")
            if not a:
                return
            if a.startswith("m") and a[1:].isdigit() and int(a[1:]) < len(hm):
                i = int(a[1:])
                h = hm[i]
                if i == cur or p.cash < h["rent"] * (0.5 if RL.on() is not None and getattr(p, "partner", False) else 1) or (h["id"] == "loft" and getattr(p, "loft_owned", False)):
                    continue
                p.housing_idx = i
                if RL.on() is not None:                 # 0.7.17: rent is for the dearest home of these four weeks
                    RL.on().note_home(p)
                    if RL.on().rent_home(p) > i:
                        self.say(f" This month's rent is still {money(hm[RL.on().rent_home(p)]['rent'])}, for the dearest home you had.")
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
                    self.say(f" Cancelled {subs[sid]['name']}." + ("" if RL.on() is None else " This month is still billed."))
                else:
                    subset.add(sid)
                    if RL.on() is not None:
                        RL.on().note_subs(p)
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
            whole = RL.on() is not None and RL.on().is_on("one_insurance_desk")
            sub80 = next((x for x in self.data.get("subscriptions", []) if x["id"] == "insurance"), None) if whole else None
            if sub80 is not None:                       # 0.8.0 step 3 (Oracle): the plan for everything was sold on another page, under the same name
                on = "insurance" in p.subscriptions
                cost = f"{money(sub80['monthly'])} every 4 weeks"
                opts.append({"key": "m", "label": f"{'Cancel the' if on else 'The'} Everything Plan", "cost": "" if on else cost,
                             "effect": f"You have it now, {cost}" if on else "Any bad luck that costs you money, hours or Joy. Roll a 1 on a d6 and it does not pay.",
                             "button_label": (f"Cancel the Everything Plan · you have it ({cost})" if on else
                                              f"The Everything Plan · {cost} · pays for any bad luck, but not on a 1 on a d6"),
                             "disabled": False, "disabled_reason": None, "category": "plan_off" if on else "plan_on", "plan": True})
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
            if a == "m" and sub80 is not None:
                if "insurance" in p.subscriptions:
                    p.subscriptions.discard("insurance")
                    self.say(" You cancelled the Everything Plan. This month is still billed.")
                else:
                    p.subscriptions.add("insurance")
                    RL.on().note_subs(p)
                    self.say(f" You have the Everything Plan now: {money(sub80['monthly'])} every 4 weeks.")
                continue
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
        _gpm = sys.modules.get("grindline_play")
        _r17 = getattr(_gpm, "R17", None)
        if _r17 is not None and _r17.get("market") is not None:
            self._exchange_0717(p, prices, _r17.get("market"), cost)
            return cost
        while True:
            opts = []
            for i, tk in enumerate(tks, 1):
                pr = prices[tk]
                base = self.tickers[tk].get("base", pr)
                mv = (pr - base) / float(base) * 100 if base else 0
                own = int(p.portfolio.get(tk, 0))
                dis = f"Need {money(pr - p.cash)} more" if p.cash < pr else None
                # 0.7.16 r2 (Michael: "stock market stuff is not updated"): each card says how the price moved this
                # week and what your shares are worth now, from the same numbers the ticker reads.
                chg = _gpm.price_change_words(tk, prices) if _gpm is not None else ""
                dch = _gpm.price_change(tk, prices) if _gpm is not None else 0
                opts.append({"key": f"b{i}", "label": f"Buy {tk}", "cost": money(pr),
                             "effect": self.tickers[tk]["name"],
                             "change": (chg[:1].upper() + chg[1:]) if chg else "",
                             "change_dir": (1 if dch > 0.5 else (-1 if dch < -0.5 else 0)),
                             "button_label": f"Buy {tk} · {money(pr)} ({chg or f'{mv:+.0f}% vs base'}) · {self.tickers[tk]['name']}",
                             "disabled": bool(dis), "disabled_reason": dis, "category": "buy", "ticker": tk})
                opts.append({"key": f"s{i}", "label": f"Sell {tk}", "cost": money(pr),
                             "effect": (f"You own {own}, worth {money(own * pr)}." if own else "You own none."),
                             "button_label": f"Sell {tk} · {money(pr)} each · you own {own} (worth {money(own * pr)}) · {fee_pct()} fee, $5 min",
                             "disabled": own <= 0, "disabled_reason": None if own > 0 else "You own none",
                             "category": "sell", "ticker": tk})
            auto = bool(self._S(p).get("auto_invest"))
            opts.append({"key": "a", "label": "Auto-Invest", "cost": "", "effect": "on" if auto else "off",
                         "button_label": f"Auto-Invest is {'ON' if auto else 'OFF'} · switch it {'off' if auto else 'on'}",
                         "disabled": self.sys is None, "disabled_reason": None, "category": "action"})
            opts.append({"key": "", "label": "Close", "button_label": "Leave the exchange", "disabled": False,
                         "disabled_reason": None, "category": "leave"})
            hold = sum(int(q) * prices.get(t, 0) for t, q in p.portfolio.items())
            menu = {"id": "desk_stocks", "title": "Crosstown Stock Exchange",
                    "subtitle": f"This week on the exchange: {_gpm.market_mood() if _gpm is not None else 'prices below'}. "
                                f"Your shares are worth {money(hold)}. Prices change every Monday. "
                                f"Dividends pay every 4th Sunday; selling costs {fee_pct()} (at least $5, free on the Finance path).",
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

    def _exchange_0717(self, p, prices, mk, cost=0):
        """0.7.17: 8 companies, 4 funds and Auto-Invest. The menu comes from grindline_market0717, the trades are booked here."""
        free = sell_fee(p, 1000) <= 0
        while True:
            menu = mk.exchange_menu(p, prices, "Selling is free for you." if free else f"Selling costs {fee_pct()}, at least $5.")
            if cost:                                                     # 0.8.0 (Oracle): 25 hours were 24, and the page kept quiet
                menu["took"] = f"Coming in took {cost} hour{'' if cost == 1 else 's'}, once a week."
                menu["subtitle"] += " " + menu["took"]
            _gp8 = _gp()
            _sk8 = _gp8.skills_of(p) if hasattr(_gp8, "skills_of") else None
            menu["lean"] = _sk8.lean_line(p) if _sk8 is not None else ""       # Market Sense
            if menu["lean"]:
                self.say(" " + menu["lean"])
            a = self._ask(menu, " Trade? ")
            if a == "a":
                mk.run_auto(p)
                continue
            hit = next((o for o in menu["options"] if o["key"] == a and o.get("ticker") and not o.get("disabled")), None)
            if hit is None:
                if a:
                    continue
                return
            tk, pr, buy = hit["ticker"], hit["price"], hit["category"] == "buy"
            own = int(p.portfolio.get(tk, 0))
            q = self._ask_qty(p, f"{'Buy' if buy else 'Sell'} {tk}", pr, int(p.cash // pr) if buy else own, buying=buy)
            if q <= 0:
                continue
            tot = q * pr
            fee = 0 if buy else sell_fee(p, tot)
            p.cash += -tot if buy else tot - fee
            p.portfolio[tk] = own + (q if buy else -q)
            line = (f"You bought {q} {tk} for {money(tot)}." if buy else
                    f"You sold {q} {tk} for {money(tot)}" + (f". The fee was {money(fee)}." if fee else "."))
            self.say(" " + line)
            self._record(p, {"type": "stock", "action": "buy" if buy else "sell", "ticker": tk, "qty": q, "price": pr, "total": tot - fee,
                             "fee": fee, "manual": True, "caption": line})

    def _ask_qty(self, p, title, price, most, buying=True):
        if most <= 0:
            return 0
        opts = []
        gets = (lambda q: money(q * price)) if buying else (lambda q: money(q * price - sell_fee(p, q * price)))      # a sale says what you get, after the fee
        for q in (1, 5, 10):
            if q < most:
                opts.append({"key": str(q), "label": f"{q} share{'s' if q > 1 else ''}", "cost": gets(q),
                             "effect": "", "button_label": f"{q} share{'s' if q > 1 else ''} · {'' if buying else 'you get '}{gets(q)}",
                             "disabled": False, "disabled_reason": None, "category": "qty", "qty": q})
        opts.append({"key": "m", "label": "All I can" if buying else "All of them", "cost": gets(most),
                     "effect": f"{most} shares", "button_label": f"{'All I can afford' if buying else 'All of them'} · "
                                                                  f"{most} share{'s' if most > 1 else ''} · {'' if buying else 'you get '}{gets(most)}",
                     "disabled": False, "disabled_reason": None, "category": "qty", "qty": most})
        opts.append({"key": "", "label": "Back", "button_label": "Back", "disabled": False, "disabled_reason": None,
                     "category": "leave"})
        menu = {"id": "desk_qty", "title": title, "subtitle": f"{money(price)} a share." + ("" if buying or sell_fee(p, 1000) <= 0 else f" Selling costs {fee_pct()}, at least $5.") + f" Cash: {money(p.cash)}",
                "input_mode": "buttons", "options": opts}
        a = self._ask(menu, " How many? ")
        hit = next((o for o in opts if o["key"] == a and o.get("qty")), None)
        return int(hit["qty"]) if hit else 0

    @staticmethod
    def _add_exp(p, n):
        g = getattr(_gp(), 'G076', None)
        if g is not None and g.roles is not None:
            g.roles.add_exp(p, n)

    @staticmethod
    def _gain_words(p, cl, jy):
        """What +8 Clout and +3 Joy are really worth to this player today: a full meter pays $10 a point instead."""
        if not (cl or jy):
            return ""
        rl = RL.on()
        full = rl is not None and rl.pays_when_full()          # the first 0.7.17 paid nothing for a full meter here
        pays = full and rl.is_on("offer_pays")
        c, j = (min(cl, rl.room(p, "clout")), min(jy, rl.room(p, "joy"))) if full else (cl, jy)
        over = (cl - c + jy - j) * int(rl.m["full_meter_pays"]["dollars_a_point"]) if pays else 0
        parts = ([f"+{c} Clout"] if c else []) + ([f"+{j} Joy"] if j else []) + ([money(over)] if over else [])
        if not parts:
            return ""
        words = parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]
        return f" You get {words} now" + (", because a meter is full." if over else ".")

    def offer_menu(self, p):
        """The Tier 3 and Tier 5 offer: two buttons that say what each does, with this career's own numbers."""
        import grindline_overhaul0713 as _ov
        i = p.tier - 1
        pay, h = int(p.path['shift_pay'][i]), int(p.path['shift_hours'][i])
        fo, po = _ov.OFFERS['fast_track'], _ov.OFFERS['prestige_track']
        had = p.tier in (getattr(p, 'milestone_bonus_claimed', None) or ())
        cash = 0 if had else fo['signing_bonus_by_tier'].get(p.tier, 0)
        cl = 0 if had else po['clout_bonus_by_tier'].get(p.tier, 0)
        jy = 0 if had else po['joy_bonus_by_tier'].get(p.tier, 0)
        fast_h, slow_h = h + fo['shift_hours_delta'], max(po['min_shift_hours'], h + po['shift_hours_delta'])
        f_eff = f"More money, longer shifts. A shift pays {money(round(pay * fo['shift_pay_mult']))} and takes {fast_h} hours." + (f" You get {money(cash)} now." if cash else "")
        p_eff = f"Same money, {'shorter shifts' if slow_h < h else 'same hours'}. A shift pays {money(pay)} and takes {slow_h} hours." + self._gain_words(p, cl, jy)
        opts = [{'key': k, 'label': n, 'cost': '', 'effect': e, 'button_label': f'{n}: {e}', 'disabled': False, 'disabled_reason': None}
                for k, n, e in (('f', 'Fast Track', f_eff), ('p', 'Prestige Track', p_eff))]
        rl = RL.on()
        until = 'until your next offer, at Tier 5' if rl is not None and rl.is_on('offer_once') and p.tier < 5 else 'for the rest of the season'
        return {'id': 'career_offer', 'title': 'Two Offers', 'input_mode': 'buttons', 'options': opts,
                'subtitle': f'Two bosses want you. A shift pays {money(pay)} and takes {h} hours today. This holds {until}.'}

    def _offer_again(self, p):
        """0.8.0 step 3 (Gandor): a tier asks once. Who loses it and wins it back keeps the answer given then, and is told so."""
        rl, had = RL.on(), (getattr(p, 'offers80', None) or {}).get(p.tier)
        if rl is None or not rl.is_on('offer_once') or had is None:
            return None
        gpm = _gp()
        name = {'f': 'Fast Track', 'p': 'Prestige Track'}[had]
        if hasattr(gpm, 'tell'):
            gpm.tell(p, name, [f'You are back at Tier {p.tier}, and what you chose there still holds: {name}.'], menu_id='notice_r2')
        return had

    @staticmethod
    def _interview_line(h, p):
        """0.7.17 (Dexter): what the interview asks and what you bring, before you spend the four hours."""
        job = p.path['titles'][p.tier]
        if h['sure']:
            return f" The interview for {job}: the recruiter has already told them yes."
        need = 21 - h['passes']
        bring = ', '.join(f'{n} ({v:+d})' for n, v in h['parts'])
        return f" The interview for {job}: roll {need} or more on a d20." + (f' You bring {bring}.' if bring else '')

    def run_career(self, p, ctx):
        import grindline_overhaul0713 as _ov
        gpm = _gp()
        wk = int((ctx or {}).get('week') or 1)
        rem = int((ctx or {}).get('rem', 0))
        rtitle = getattr(p, 'role_title', p.path['titles'][max(0, p.tier - 1)])
        opts = []
        can_p = False
        if p.tier < 6:
            nt = self.data['tiers'][p.tier]
            gpm = _gp()
            nx = (ctx or {}).get('nx')
            h17 = gpm.interview_helps(p, nx, nt)           # 0.7.17: the same count the roll uses
            pct = h17['passes'] * 5
            open_wk = int(((self.data['meta'].get('rules_060') or {}).get('tier_open_week') or {}).get(str(p.tier + 1), 0))
            is_open = gpm.tier_open(self.data, p.tier + 1, wk)
            can_p = is_open and p.credentials >= nt['cred_floor'] and rem >= 4 and getattr(p, 'promo_attempt_week', 0) != wk
            why = None if can_p else (f"Opens in week {open_wk}" if not is_open else 'Already applied this week' if getattr(p, 'promo_attempt_week', 0) == wk else (f"Need {nt['cred_floor']} Credentials" if p.credentials < nt['cred_floor'] else 'Need 4h'))
            _m80 = min(2, RL.on().room(p, 'clout')) if RL.on() is not None and RL.on().new080 else 2        # 0.8.0: a full meter gets none
            opts.append({'key': '1', 'label': f'Apply for Promotion (4h) · {pct}% odds', 'cost': '4h', 'effect': f"Next job: {p.path['titles'][p.tier]}. If you miss: +2 Clout and +1 on the next try", 'button_label': f'Apply for Promotion · 4 hours, {pct}% chance.' + (f' A miss still gives +{_m80} Clout' if _m80 else ' A miss still gives +1 on the next try'), 'disabled': not can_p, 'disabled_reason': why})
        _x88 = _law().extra_shift() if _law() is not None else 1.0          # 0.8.8: what the city's law changes here
        _ns88 = _law().night_study(25) if _law() is not None else 25
        can_es = rem >= 4 and getattr(p, 'extra_shift_week', 0) != wk
        opts.append({'key': '2', 'label': 'Pick Up Extra Shift (4h)', 'cost': '4h', 'effect': 'Half a shift of pay, +1 Experience', 'button_label': f"Extra Shift · 4 hours. +{money(int(round(p.path['shift_pay'][p.tier - 1] * 0.5 * _x88)))}, +1 Experience", 'disabled': not can_es, 'disabled_reason': None if can_es else ('done this week' if rem >= 4 else 'needs 4 hours')})
        can_ns = rem >= 3 and p.cash >= _ns88 and getattr(p, 'night_study_week', 0) != wk
        opts.append({'key': '3', 'label': 'Night Study Session (3h' + (f', ${_ns88})' if _ns88 else ')'), 'cost': '3h' + (f', ${_ns88}' if _ns88 else ''), 'effect': '+3 Credentials, +1 Experience', 'button_label': 'Night Study · 3 hours' + (f', ${_ns88}' if _ns88 else ', free') + '. +3 Credentials, +1 Experience', 'disabled': not can_ns, 'disabled_reason': None if can_ns else ('done this week' if getattr(p, 'night_study_week', 0) == wk else 'needs 3 hours' + (f' and ${_ns88}' if _ns88 else ''))})
        act2 = next((int(a['weeks'][0]) for a in self.data['meta'].get('acts') or [] if a['act'] == 2), 10)
        can_pv = wk >= act2 and rem >= 4 and getattr(p, 'career_pivots_used', 0) < 1
        opts.append({'key': '4', 'label': 'Mid-Game Career Pivot (4h)', 'cost': '4h', 'effect': 'Once a season. You start up to 2 tiers lower and keep half your Experience', 'button_label': 'Career Pivot · 4 hours. Change to another career, up to 2 tiers lower', 'disabled': not can_pv, 'disabled_reason': None if can_pv else (f'opens in week {act2}' if wk < act2 else 'done this season' if getattr(p, 'career_pivots_used', 0) else 'needs 4 hours')})
        opts.append({'key': '', 'label': 'Close Career Desk', 'button_label': 'Close', 'disabled': False, 'disabled_reason': None, 'category': 'leave'})
        a = self._ask({'id': 'desk_career', 'title': 'Career Desk', 'subtitle': f"Your job: {rtitle}, Tier {p.tier}. You can use {rem} more hour{'' if rem == 1 else 's'} this week, overtime included." + (self._interview_line(h17, p) if p.tier < 6 else ''), 'input_mode': 'buttons', 'options': opts}, '  Career Desk? ')
        if a == '1' and p.tier < 6 and can_p:
            p.promo_attempt_week = wk
            gpm.PLAY["desk_hours84"] = (wk, 4)                 # 0.8.4 (Oracle, week 6): the top bar said 9 hours left all through the interview
            if gpm.promotion_interview(p, self.sys.rng if self.sys else gpm.SC_RNG, self.data, nx):
                p.promo_pity_bonus = 0
                new_title = getattr(p, 'role_title', p.path['titles'][max(0, p.tier - 1)])
                self.say(f'  PROMOTED to Tier {p.tier}: {new_title}.')
                if p.tier in (3, 5):
                    # 0.7.16 r2 (Dexter; hand play): two boxes marked "TF" and "TP" with the choice in the smallest print
                    # in the game. Two plain buttons now, with the numbers this tier really pays.
                    _ft, _pt = _ov.OFFERS['fast_track'], _ov.OFFERS['prestige_track']
                    _bn = int(_ft['signing_bonus_by_tier'].get(p.tier, 0))
                    _cl, _jy = int(_pt['clout_bonus_by_tier'].get(p.tier, 0)), int(_pt['joy_bonus_by_tier'].get(p.tier, 0))
                    _fl = f"Fast Track · 10% more pay, shifts 1 hour longer, {money(_bn)} signing bonus"
                    _pl = f"Prestige Track · same pay, shifts 1 hour shorter, +{_cl} Clout" + (f" and +{_jy} Joy" if _jy else "")
                    oc = self._offer_again(p) or self._ask(self.offer_menu(p) if RL.on() is not None else {'id': 'career_offer', 'title': f'Tier {p.tier}: two offers', 'subtitle': 'Two employers want you. Which do you take?', 'input_mode': 'buttons', 'options': [{'key': 'f', 'label': 'Fast Track', 'button_label': _fl, 'disabled': False}, {'key': 'p', 'label': 'Prestige Track', 'button_label': _pl, 'disabled': False}]}, '  Offer (f/p)? ')
                    p.offers80 = {**(getattr(p, 'offers80', None) or {}), p.tier: 'f' if oc == 'f' else 'p'}
                    if oc != 'f' and RL.on() is not None and RL.on().is_on('offer_pays') and p.tier not in (getattr(p, 'milestone_bonus_claimed', None) or ()):
                        RL.on().spill(p, {"clout": _cl, "joy": _jy})       # a full meter pays, here as everywhere
                    self.say('  ' + _ov.apply_milestone_offer(p, p.tier, 'fast_track' if oc == 'f' else 'prestige_track'))
            else:
                _ov.apply_promotion_fail_pity(p)
                self.say('  Not this time (+2 Standing, +1 pity bonus on next attempt).')
            return 4
        if a == '2' and can_es:
            p.extra_shift_week = wk
            pay = int(round(p.path['shift_pay'][p.tier - 1] * 0.5 * _x88))
            p.cash += pay
            self._add_exp(p, 1)
            if getattr(gpm, 'R17', None) is not None:
                gpm.R17.shift_paid(p, pay, wk)
            self.say(f'  Extra shift worked: +{money(pay)}, +1 Experience.')
            if hasattr(gpm, 'tell'):          # r2: results were console-only; the window showed nothing
                gpm.tell(p, 'Extra shift worked', [f'+{money(pay)} and +1 Experience.'], menu_id='notice_r2')
            return 4
        if a == '3' and can_ns:
            p.night_study_week = wk
            p.cash -= _ns88
            if RL.on() is not None:
                RL.on().spill(p, {"cred": 3})
            p.credentials = min(100, p.credentials + 3)
            _x83 = gpm.seasons_on().night_exp(p) if gpm is not None and getattr(gpm, 'seasons_on', None) and gpm.seasons_on() is not None else 0
            self._add_exp(p, 1 + _x83)
            import grindline_skills080 as SK
            _n80 = SK.of(p).night_study(p) if SK.of(p) is not None else 0             # Night Owl, rank 3
            p.credentials = min(100, p.credentials + _n80)
            self.say(f'  Night study: +{3 + _n80} Credentials, +{1 + _x83} Experience.')
            if hasattr(gpm, 'tell'):
                gpm.tell(p, 'Night study done', [f'+{3 + _n80} Credentials and +{1 + _x83} Experience.'], menu_id='notice_r2')
            return 3
        if a == '4' and can_pv:
            paths = [k for k in self.data.get('paths', {}) if k != p.path_id]
            popts = [{'key': str(i), 'label': self.data['paths'][k]['name'], 'button_label': self.data['paths'][k]['name'], 'disabled': False} for i, k in enumerate(paths, 1)]
            import grindline_skills080 as SK
            _sk80 = SK.of(p) is not None and SK.of(p).has(p, 'transferable_skills')
            pa = self._ask({'id': 'career_pivot', 'title': 'Choose New Career Path', 'subtitle': f"You keep {'75%' if _sk80 else 'half'} of your Experience, and start 2 tiers lower.", 'input_mode': 'buttons', 'options': popts}, '  Path? ')
            if pa.isdigit() and 1 <= int(pa) <= len(paths):
                ok, msg = _ov.apply_career_pivot(p, paths[int(pa) - 1], self.data)
                self.say('  ' + msg)
                return 4 if ok else 0
        return 0

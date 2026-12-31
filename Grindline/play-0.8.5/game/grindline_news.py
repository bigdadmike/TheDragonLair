"""GRINDLINE News: The Crosstown Herald (GEM-17 deck by Quill, GEM-18 module by Coro, wired for 0.6.0 by Anvil).

Shared module imported by grindline_play.py (text) and grindline3d.py (3D), so both games read the same paper.
- Its own random stream, random.Random(seed * 97 + 31): drawing the paper never moves the engine's dice.
- enabled=False (--no-news / --legacy-053): every hook is a no-op and the engine runs exactly as without it.
- One headline a week (weighted by `weight`, filtered by act >= min_act, no repeated id in a season, no same
  category two weeks running). duration-2 headlines stay up alongside the next paper (max 2 active).
- Counters (12 items, 3 per shop) are sold at the four shops beside the specials. Owning a counter that matches
  an active headline cancels that headline's bad effects for you and keeps the good ones (Coro's blunt rule),
  and the paper prints your "saved" line.

Coro's GEM-21 Living City Ripples hooks are kept but inert in 0.6.0: no ripples file is loaded (not on the card).
"""
import collections
import json
import os
import random
import sys

import grindline_rulings0717 as RL  # 0.7.17 rules fixes; RL.on() is None under older rules


def _gp():
    return sys.modules.get("grindline_play")


def _set_menu(menu):
    gp = _gp()
    if gp and hasattr(gp, "set_menu"):
        gp.set_menu(menu)


def load_herald(here=None):
    here = here or os.path.dirname(os.path.abspath(__file__))
    p = os.path.join(here, "grindline_herald.json")
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def _act(week):
    return min(4, 1 + (week - 1) // 6)


# What a counter adds on top of cancelling the bad part, as its blunt_or_flip line says. Weekly keys as in eff().
COUNTER_FLIPS = {
    "cnt_umbrella": {"news_wx_heat_wave": {"joy": 2}},
    "cnt_bike_pass": {"news_gos_clock_tower_anniversary": {"hours": 1}},
    "cnt_index_fund": {"news_mkt_bull_run": {"cash": 90}, "news_mkt_flash_boom": {"cash": 90}, "news_mkt_dividend_day": {"cash": 50}},
    "cnt_rubber_boots": {"news_wx_civic_snow_day": {"joy": 1}},
    "cnt_cooling_fan": {"news_wx_heat_wave": {"joy": 1}},
    "cnt_thermos_flask": {"news_wrk_night_school_grant": {"study_cred": 1}},
    "cnt_backup_power_bank": {"news_mkt_cloudbox_outage": {"cash": 40}},
    "cnt_side_gig_rolodex": {"news_wrk_overtime_ban": {"cash": 60}, "news_wrk_startup_grant_week": {"cash": 40}},
    "cnt_pr_coffee_tab": {"news_gos_sloane_profile": {"clout": 2}, "news_gos_devon_boat_rumor": {"clout": 2}},
}
PUNCH_CARD, PUNCH_PCT = "cnt_barnaby_punch_card", 0.15


class NewsEngine:
    def __init__(self, herald_data=None, ripples_data=None, seed=1, enabled=True, say=print, ask=input, auto=False):
        self.enabled = bool(enabled) and bool(herald_data)
        self.rng = random.Random((seed or 1) * 97 + 31)
        self.herald_data = herald_data or {}
        self.ripples_data = ripples_data or {}
        self.say, self.ask, self.auto = say, ask, auto

        self.headlines = list(self.herald_data.get("headlines", []))
        self.counters = {c["id"]: c for c in self.herald_data.get("counters", [])}
        self.ripples = list(self.ripples_data.get("ripples", []))

        self.used_ids = set()
        self.last_category = None
        self.active = []           # list of {"item": dict, "weeks_left": int, "is_ripple": bool}
        self.queued_ripple = None
        self.peeked = None         # 0.7.8: next week's headline, drawn early for a Velvet Portfolio peek
        self.cooldowns = {}
        self.week_telemetry = self._blank_telemetry()
        self.owned_counters = {}   # id(player) -> set of counter_ids
        self.week = 0
        self.log = []              # (week, headline id) for journals / bot reports
        self.ticker = []           # lines for Roz's Sunday Ticker
        self.briefs = {}           # 0.7.10: week -> [{"text", "good"}] from the Newspaper Boy (and later the lottery)

    @staticmethod
    def _blank_telemetry():
        return {
            "stock_sells": collections.defaultdict(set),
            "stock_buys": collections.defaultdict(set),
            "housing_bought": collections.defaultdict(set),
            "career_shifts": collections.Counter(),
            "overtime_hours": 0,
            "deeds_bought": 0,
            "shop_items_bought": 0,
            "aimed_cards_played": 0,
        }

    # ---------- counters ----------
    def grant_counter(self, player, counter_id):
        if counter_id in self.counters:
            self.owned_counters.setdefault(id(player), set()).add(counter_id)

    def punch_card_on(self, player):
        """Barnaby's Preferred-Customer Card: 15% off and no bargain fizzle while one of its headlines runs."""
        if not self.enabled or PUNCH_CARD not in self.player_counters(player):
            return False
        ids = set((self.counters.get(PUNCH_CARD) or {}).get("counters_headlines") or [])
        return any(en["item"].get("id") in ids for en in self.active)

    def player_counters(self, player):
        return self.owned_counters.get(id(player), set())

    # ---------- Monday: draw the paper ----------
    def week_open(self, week):
        if not self.enabled:
            return []
        self.week = week
        self.ticker = []
        kept = []
        for entry in self.active:
            entry["weeks_left"] -= 1
            if entry["weeks_left"] > 0:
                kept.append(entry)
        self.active = kept

        is_ripple = False
        if self.queued_ripple is not None:
            drawn, self.queued_ripple, is_ripple = self.queued_ripple, None, True
        elif self.peeked is not None:
            drawn, self.peeked = self.peeked, None
        else:
            drawn = self._draw_herald(week)
        if drawn is not None:
            dur = max(1, int(drawn.get("duration", 1)))
            self.active.append({"item": drawn, "weeks_left": dur, "is_ripple": is_ripple})
            if len(self.active) > 2:
                self.active = self.active[-2:]
            if not is_ripple:
                self.used_ids.add(drawn["id"])
                self.last_category = drawn.get("category")
                self.log.append((week, drawn["id"]))
                if drawn.get("roz_ticker_line"):
                    self.ticker.append(drawn["roz_ticker_line"])
        return list(self.active)

    def queue_brief(self, week, text, good=True, kind="headline"):
        """0.7.10: a small story for the paper of the given week (the Newspaper Boy's Headline cards)."""
        self.briefs.setdefault(int(week), []).append({"text": str(text), "good": bool(good), "kind": kind})

    def briefs_for(self, week=None):
        return list(self.briefs.get(int(self.week if week is None else week), []))

    def peek_next(self, week):
        """0.7.8 (GEM-196, Velvet Portfolio): the headline that will open next week, decided now and kept,
        so the peek is the real paper and not a guess."""
        if not self.enabled:
            return None
        if self.queued_ripple is not None:
            return self.queued_ripple
        if self.peeked is None:
            self.peeked = self._draw_herald(int(week) + 1)
        return self.peeked

    def _draw_herald(self, week):
        act = _act(week)
        _gpm = sys.modules.get("grindline_play")
        _lotto = getattr(_gpm, "LOTTERY", None) is not None if _gpm is not None else False
        pool = [h for h in self.headlines
                if h["id"] not in self.used_ids and h.get("min_act", 1) <= act and h.get("category") != self.last_category
                and (_lotto or not (h.get("effect") or {}).get("lottery_special_draw"))]   # 0.7.12: no draw, no Jackpot Fever
        if not pool:
            pool = [h for h in self.headlines if h["id"] not in self.used_ids and h.get("min_act", 1) <= act]
        if not pool and self.headlines:
            # 0.7.4: seasons longer than the paper (48 weeks, Endless) reshuffle the headlines instead of going silent
            self.used_ids.clear()
            if RL.on() is not None:                    # 0.7.17: never one of the last four again
                self.used_ids |= RL.on().last_headlines(self)
            pool = [h for h in self.headlines if h["id"] not in self.used_ids and h.get("min_act", 1) <= act and h.get("category") != self.last_category] \
                or [h for h in self.headlines if h["id"] not in self.used_ids and h.get("min_act", 1) <= act]
        if _gpm is not None and _gpm.PLAY.get("table") is not None:        # 0.8.1: the paper writes about no rival who isn't playing
            here = _gpm.PLAY["table"].rivals(["Tanner", "Sloane", "Devon"])
            gone = [r for r in ("Tanner", "Sloane", "Devon") if r not in here]
            fine = [h for h in self.headlines if h.get("min_act", 1) <= act and not any(r in json.dumps(h) for r in gone)]
            late = RL.on().last_headlines(self) if RL.on() is not None else set()
            pool = [h for h in pool if h in fine] or [h for h in fine if h["id"] not in late] or pool         # late in a long season an old story comes round again
        if not pool:
            return None
        mk17 = _gpm.R17.get("market") if _gpm is not None and getattr(_gpm, "R17", None) is not None else None
        if mk17 is not None and mk17.is_boom_week(week):       # 0.7.17, hand play week 22: "Exchange falls down the stairs" on the boom week
            pool = [h for h in pool if float((h.get("effect") or {}).get("ticker_pct_all") or 0) >= 0] or pool
        weights = [max(1, int(h.get("weight", 2))) for h in pool]
        return self.rng.choices(pool, weights=weights, k=1)[0]

    # ---------- effects ----------
    def eff(self, player, entries=None):
        """The active headlines' effects for one seat, after that seat's counters. Every value is additive except
        the multipliers (dividend_mult, deed_income_mult) and the flags."""
        agg = collections.defaultdict(float)
        agg["saved_lines"] = []
        agg["max_ot"] = None
        entries = self.active if entries is None else entries
        if not self.enabled or not entries:
            return agg
        owned = self.player_counters(player)
        career = getattr(player, "path_id", "")
        name = getattr(player, "name", "")
        human = getattr(player, "human", False)
        role_t = getattr(player, "role_title", None)
        if not role_t:
            path = getattr(player, "path", None)
            tier = getattr(player, "tier", 0)
            titles = path.get("titles") if isinstance(path, dict) else None
            role_t = titles[tier - 1] if titles and 1 <= tier <= len(titles) else "commuter"
        for entry in entries:
            item = entry["item"]
            e = item.get("effect", {})
            hid = item.get("id")
            scope = item.get("scope") or ""
            cands = list(item.get("counter_ids", [])) + [
                cid for cid, c in self.counters.items()
                if hid and hid in (c.get("counters_headlines") or []) and cid not in item.get("counter_ids", [])
            ]
            countered = next((cid for cid in cands if cid in owned), None)
            if countered is None and RL.on() is not None and RL.on().headline_blocked(player, hid):
                countered = "solar_roof"               # 0.7.17: a Solar Roof laughs at the blackout
            blocked_negative = False

            def add(key, v):
                nonlocal blocked_negative
                if v:
                    if countered and v < 0:
                        blocked_negative = True
                    if not countered or v > 0:
                        agg[key] += v
            add("hours", e.get("hours_delta", 0))
            add("joy", e.get("joy", 0))
            add("clout", e.get("clout", 0))
            add("cash", e.get("cash", 0))
            add("shred", e.get("shred", 0))
            add("shift_pay", (e.get("career_shift_pay_bonus") or {}).get(career, 0))
            add("clout", (e.get("career_clout_bonus") or {}).get(career, 0))
            add("clout", (e.get("rival_clout_delta") or {}).get(name, 0))
            add("interview", (e.get("career_interview_bonus") or {}).get(career, 0))
            if not scope.startswith("career:") or scope == f"career:{career}":
                add("interview", -e.get("interview_dc_delta", 0))
            add("rest_joy", e.get("rest_joy_bonus", 0))
            add("study_cred", e.get("study_cred_bonus", 0))
            add("hustle_cash", e.get("hustle_cash_bonus", 0))
            if human:
                add("network_clout", e.get("player_network_clout_bonus", 0))

            mv_h = e.get("move_hours_delta", 0)
            sh_h = e.get("shift_hours_delta", 0)
            r_sur = e.get("rent_surcharge", 0)
            ot_b = e.get("extra_ot_burnout", 0) if career != "healthcare" else 0
            dist_h = e.get("district_extra_move_hours") or {}
            rot = (e.get("rival_ot_delta") or {}).get(name) or 0
            if countered and (
                mv_h > 0 or sh_h > 0 or r_sur > 0 or ot_b > 0
                or any(h > 0 for h in dist_h.values())
                or "max_overtime_hours" in e or rot < 0
            ):
                blocked_negative = True

            if sh_h < 0:
                agg["shift_hours"] += sh_h       # 0.7.4 (Clock GEM-48): shorter shifts always apply; counters only stop longer ones
            if not countered:
                add("move_hours", mv_h)
                if sh_h > 0:
                    add("shift_hours", sh_h)
                add("rent", r_sur)
                if ot_b:
                    add("extra_ot_burnout", ot_b)
                for dist, h in dist_h.items():
                    agg["move_hours_" + dist] += h
                if "max_overtime_hours" in e:
                    agg["max_ot"] = e["max_overtime_hours"] if agg["max_ot"] is None else min(agg["max_ot"], e["max_overtime_hours"])
                if rot:
                    agg["ot_delta"] += rot
            if e.get("tuition_discount"):
                agg["tuition_mult"] = (agg["tuition_mult"] or 1.0) * (1.0 - float(e["tuition_discount"]))
            if e.get("free_trade_hours"):
                agg["free_trade"] = 1
            if e.get("deed_income_mult"):
                agg["deed_income_mult"] = (agg["deed_income_mult"] or 1.0) * float(e["deed_income_mult"])
            for cid in owned:
                for k, v in (COUNTER_FLIPS.get(cid, {}).get(hid) or {}).items():
                    agg[k] += v
            pf = getattr(player, "portfolio", {})
            for tk, n in (e.get("clout_if_holding") or {}).items():
                alt = {"XTWN": "CTIX", "CTIX": "XTWN", "CRSC": "BYTC", "BYTC": "CRSC"}.get(tk, tk)
                if pf.get(tk, 0) > 0 or pf.get(alt, 0) > 0:
                    agg["clout"] += n
            if countered and blocked_negative:
                line = self.counters.get(countered, {}).get("saved_paper_line", "")
                if line:
                    agg["saved_lines"].append(line.format(role=role_t))
        return agg

    def week_open_effects(self, week, players, prices, data, layers):
        """One-time effects at the start of the week, after the market roll: prices, then each seat's
        Joy / Cash / Clout / shred, and Dividend Day."""
        if not self.enabled or not self.active:
            return
        swap = {"XTWN": "CTIX", "CTIX": "XTWN", "CRSC": "BYTC", "BYTC": "CRSC"}
        fresh = [en for en in self.active if en["weeks_left"] == max(1, int(en["item"].get("duration", 1)))]
        if "market" in layers:
            tickers = data["market"]["tickers"]
            resolve_tk = lambda k: k if k in tickers else swap.get(k, k)
            for en in fresh:
                e = en["item"].get("effect", {})
                pct = {resolve_tk(k): v for k, v in (e.get("ticker_pct") or {}).items()}
                if e.get("ticker_pct_all"):
                    for tk in tickers:
                        pct[tk] = pct.get(tk, 0.0) + float(e["ticker_pct_all"])
                for tk, v in pct.items():
                    _r17 = getattr(_gp(), "R17", None)
                    if _r17 is not None and _r17.get("market") is not None:
                        _r17.get("market").news(tk, v, prices, en["item"].get("headline", ""))      # 0.7.17: moves once, then fades
                    elif tk in prices:
                        base = tickers[tk]["base"]
                        prices[tk] = max(round(base * 0.25), min(round(base * 3.2), round(prices[tk] * (1.0 + float(v)))))
        gp = _gp()
        _paper80 = getattr(getattr(gp, "R17", None), "get", lambda n: None)("paper") if gp is not None else None
        if _paper80 is not None and "market" in layers:
            _paper80.settle(week, fresh, prices)       # 0.8.0: the words follow the prices, once both are in
        for p in players:
            if getattr(p, "burnout_lost", False):
                continue
            a = self.eff(p, fresh)     # only this week's new paper pays one-time effects; a 2-week story pays once
            if a["joy"]:
                RL.over(p, joy=int(a["joy"]))
                p.bonus_joy = max(-10, min(25, p.bonus_joy + int(a["joy"])))
            if a["cash"]:
                p.cash += a["cash"]
            _sk80 = getattr(getattr(gp, "R17", None), "get", lambda n: None)("skills") if gp is not None else None
            if _sk80 is not None and _sk80.of(p) is not None:
                if a["clout"] < 0 and _sk80.clout_safe(p, a["clout"]):
                    a = __import__("copy").copy(a)
                    a["clout"] = 0
                if fresh and min(int(a.get(k) or 0) for k in ("joy", "cash", "clout", "hours", "shift_pay")) < 0:
                    _sk80.bad_headline(p)
            if a["clout"]:
                RL.over(p, clout=int(a["clout"]))
                p.standing = max(0, min(30, p.standing + int(a["clout"])))
            if a["shred"]:
                p.shred_clutter(int(a["shred"]))
            div_cash = 0.0
            if "market" in layers:
                tickers = data["market"]["tickers"]
                for en in fresh:
                    e = en["item"].get("effect", {})
                    if e.get("dividend_mult"):
                        for raw_tk in e.get("tickers", []):
                            tk = raw_tk if raw_tk in tickers else swap.get(raw_tk, raw_tk)
                            q = p.portfolio.get(tk, 0)
                            if q > 0 and tk in tickers:
                                add_div = q * tickers[tk]["dividend"] * (float(e["dividend_mult"]) - 1.0)
                                p.cash += add_div
                                div_cash += add_div
            if gp and hasattr(gp, "record_event"):
                w_eff = self.eff(p)
                deltas = {k: v for k, v in w_eff.items() if k not in ("saved_lines", "max_ot") and v}
                if div_cash:
                    deltas["cash"] = deltas.get("cash", 0.0) + div_cash
                if w_eff.get("max_ot") is not None:
                    deltas["max_ot"] = w_eff["max_ot"]
                if deltas or w_eff.get("saved_lines"):
                    eff_short = gp._summarize_news_effect(w_eff, self.active) if hasattr(gp, "_summarize_news_effect") else ""
                    if div_cash and "cash" not in w_eff:
                        eff_short = (eff_short + ", " if eff_short and eff_short != "No direct effect" else "") + f"+${div_cash:,.0f} dividend"
                    latest = self.active[-1]["item"]
                    who = gp._short_seat_name(p)
                    cap = f"{who} felt the Herald: {eff_short}." if eff_short else f"{who} read {latest.get('headline', 'the Herald')}."
                    gp.record_event(p, {
                        "type": "news",
                        "headline_id": latest.get("id", ""),
                        "headline": latest.get("headline", ""),
                        "effect_short": eff_short,
                        "shielded": bool(w_eff.get("saved_lines")),
                        "saved_lines": list(w_eff.get("saved_lines", [])),
                        "deltas": deltas,
                        "caption": cap,
                    })

    # ---------- shops: the counters ----------
    def shop_visit(self, p, shop_name):
        """Counters for sale at this shop, beside the specials. Human seat only."""
        if not self.enabled or not getattr(p, "human", False):
            return
        owned = self.player_counters(p)
        here = [c for c in self.counters.values() if c.get("shop") == shop_name and c["id"] not in owned
                and p.tier >= c.get("buy_tier", 1)]
        if not here:
            return
        gp = _gp()
        if self.auto:
            active_ids = {en["item"]["id"] for en in self.active}
            active_cids = {cid for en in self.active for cid in en["item"].get("counter_ids", [])}
            for c in here:
                if (active_ids & set(c.get("counters_headlines", []))) or c["id"] in active_cids or p.cash >= c["retail"] * 6:
                    if p.cash >= c["retail"] * 4:
                        p.cash -= c["retail"]
                        self.grant_counter(p, c["id"])
                        self.log.append((self.week, "bought " + c["id"]))
                        if gp and hasattr(gp, "record_event"):
                            gp.record_event(p, {"type": "buy", "category": "counter", "item_id": c["id"], "item": c["name"], "price": c["retail"], "caption": f"You bought {c['name']} (-${c['retail']:,})."})
                        return
            return
        self.say(" THE HERALD'S COUNTER (keeps the bad news off you, for good):")
        for i, c in enumerate(here, 1):
            self.say(f"   {i}. {c['name']}, ${c['retail']}: {c.get('blunt_or_flip', '')}")
        try:
            while True:
                opts = []
                for i, c in enumerate(here, 1):
                    eff = c.get("blunt_or_flip", "")
                    price = c["retail"] if RL.on() is None else RL.on().counter_price(p, c["retail"])
                    cant = p.cash < price
                    opts.append({
                        "key": str(i),
                        "label": f"Buy {c['name']}",
                        "cost": f"${price:,}",
                        "effect": eff,
                        "button_label": f"Buy {c['name']} · ${price:,} · {eff}",
                        "disabled": cant,
                        "disabled_reason": (f"Need ${price - p.cash:,.0f} more" if cant else None),
                        "item_id": c["id"],
                    })
                opts.append({
                    "key": "",
                    "label": "Pass",
                    "cost": "",
                    "effect": "Keep walking",
                    "button_label": "Pass",
                    "disabled": False,
                    "disabled_reason": None,
                })
                _set_menu({
                    "id": "news_counter_shop",
                    "title": "The Herald's Counter",
                    "subtitle": f"Each of these keeps you safe from certain bad news in the Herald. Cash: ${p.cash:,.0f}",
                    "input_mode": "buttons",
                    "options": opts,
                })
                a = self.ask(" Buy one? (number, or Enter to pass) ").strip().lower()
                if not a:
                    return
                if a.isdigit() and 1 <= int(a) <= len(here):
                    c = here[int(a) - 1]
                    price = c["retail"] if RL.on() is None else RL.on().counter_price(p, c["retail"])
                    if p.cash < price:
                        self.say("   You can't cover that this week.")
                        continue
                    p.cash -= price
                    self.grant_counter(p, c["id"])
                    self.log.append((self.week, "bought " + c["id"]))
                    self.say(f"   {c['name']}: yours. {c.get('joke', '')}")
                    if gp and hasattr(gp, "record_event"):
                        gp.record_event(p, {"type": "buy", "category": "counter", "item_id": c["id"], "item": c["name"], "price": price, "caption": f"You bought {c['name']} (-${price:,})."})
                    return
                self.say(" Type the number of a counter, or press Enter.")
        finally:
            _set_menu(None)

    # ---------- the page ----------
    def banner(self, week, player=None):
        if not self.enabled or not self.active:
            return []
        latest = self.active[-1]
        item = latest["item"]
        tag = "RIPPLE EXTRA" if latest["is_ripple"] else "THE CROSSTOWN HERALD"
        lines = [f"================ {tag} (WEEK {week}) ================",
                 f"  {item.get('headline', '')}",
                 f"  \"{item.get('dek', '')}\"",
                 f"  EFFECT: {item.get('tooltip', '')}"]
        for en in self.active[:-1]:
            lines.append(f"  STILL RUNNING: {en['item'].get('headline', '')} ({en['weeks_left']} more week)")
        for b in self.briefs_for(week):
            lines.append(f"  IN BRIEF: {b['text']}")
        if player is not None:
            for sl in self.eff(player)["saved_lines"]:
                lines.append(f"  [COUNTER SAVED YOU] {sl}")
        lines.append("=" * 62)
        return lines

    def short(self):
        """One line per active headline for the 3D top bar / ticker."""
        if not self.enabled:
            return []
        return [f"HERALD: {en['item'].get('headline', '')} | {en['item'].get('tooltip', '')}" for en in reversed(self.active)]

    # ---------- GEM-21 Living City Ripples (inert in 0.6.0: no ripples data loaded) ----------
    def reset_week_telemetry(self):
        self.week_telemetry = self._blank_telemetry()

    def sunday_upkeep_ripples(self, week):
        if not self.enabled or not self.ripples:
            return None
        return None

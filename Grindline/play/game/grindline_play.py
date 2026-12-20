#!/usr/bin/env python3
# GRINDLINE play edition: Coro's v3 engine (v0.3.0) + Doc's play layer. One human seat vs three rivals.
#!/usr/bin/env python3
"""
GRINDLINE Phase 2 (v0.3.0) - Hand-Driven Headless Simulator & 5-Layer Tactical Rival Engine
Single-file Python 3 (standard library only), strictly deterministic.
"""

import argparse
import copy
import json
import os
import random
import grindline_board as _GB  # 0.7.5 board: size and road order come from grindline_squares.json
import statistics
import sys

if __name__ == "__main__":     # 0.7.7: run as a script, the other modules still find this one as grindline_play
    sys.modules.setdefault("grindline_play", sys.modules[__name__])


VALID_LAYERS = {"core", "market", "deeds", "crossroads", "detours"}


def load_data(data_path=None):
    if data_path is None:
        here = os.path.dirname(os.path.abspath(__file__))
        data_path = os.path.join(here, "grindline_data.json")
    with open(data_path, "r", encoding="utf-8") as f:
        return json.load(f)


def parse_layers(layers_str):
    s = layers_str.strip().lower()
    if s == "all":
        return set(VALID_LAYERS)
    parts = {p.strip() for p in s.split(",") if p.strip()}
    parts.add("core")
    bad = parts - VALID_LAYERS
    if bad:
        raise ValueError(f"Unknown layer(s): {sorted(bad)}. Valid: {sorted(VALID_LAYERS)}")
    return parts


TUNE = {}    # Gandor's deck v0.2 tuning (GRL_deck-system_GAN_v0.2.json, tuning_v02); set only when the deck is on

NEWS = None  # 0.6.0: The Crosstown Herald
DESK = None    # 0.7.3: the player's Shop / Insurance / Stocks windows (grindline_desk.py)
SQUARES = None # 0.7.3: landing effects and the 1d6 bump (grindline_squares.py, grindline_squares.json)
SHORTCUT_RULE = None   # 0.7.5 (Clock GEM-191): resolve #5/#7 first, then offer the shortcut; None = legacy order
SC_RNG = random.Random(0)
G076 = None      # 0.7.6 quick wins (grindline076.py): role decks, grudges, race strip, Family Table, GRL-10; None = off
LOTTERY = None  # 0.7.11: the Crosstown Weekly Draw (grindline_lottery.py)
BRINK = {}        # 0.7.11 Gandor fix 1: id(seat) -> (win, week first met) while On the Brink
BRINK_ON = True   # off for legacy rules and the old tests that expect an instant win
TRAVELLERS = None  # 0.7.10 travellers: Postman, Clown, Tax Collector, Bandit, Ice Cream Man (grindline_travellers.py)
PROPERTY = None  # 0.7.5 property: lots you buy, improve and rent out (grindline_property.py, grindline_property.json)
SYS062 = None  # 0.6.2: Shop/Exchange -1h, Insurance, $5/hr Idle Pay, Redraw -5h, 36w/Endless


def apply_060_rules(data, on=True):
    """0.6.0 rules from Clock's GEM-20 ruling (12-17 20:25 PT), lever_a_actgate: tier 5 opens week 13, tier 6 opens
    week 19, -1 standing for a week with no Network or Signature-Clout card (floor 0); the Bodega cat gives +2 Joy.
    on=False (--legacy-053) leaves 0.5.3's rules exactly (the GEM-09 Heart fixes are separate and always on)."""
    if on:
        data["meta"]["rules_060"] = {"tier_open_week": {"5": 13, "6": 19}, "clout_decay": 1, "cat_joy": 2}
    else:
        data["meta"].pop("rules_060", None)


def tier_open(data, next_tier, week):
    r = data["meta"].get("rules_060")
    if not r:
        return True
    return week >= r["tier_open_week"].get(str(next_tier), 0)


CLUTTER_NAME = {"knockoff": "Counterfeit Watch, Loudly Ticking", "couch_surfing": "Couch Surfing", "overdue_bill": "Overdue Bill", "parking_boot": "Parking Boot", "spam_inbox": "400 Unread Alerts", "jury_duty": "Civic Summons"}


class RivalState:
    def __init__(self, cfg, data):
        self.name = cfg["name"]
        self.archetype = cfg["archetype"]
        self.cfg = cfg
        self.path_id = cfg["path"]
        self.path = data["paths"][self.path_id]
        self.reckless_card_bias = float(cfg.get("reckless_card_bias", 0.2))
        self.reckless = self.reckless_card_bias >= 1.0

        self.cash = 350.0 + (PLAY["start_bonus"] if (PLAY["on"] and cfg.get("name") == "You") else 0)
        self.debt = 0.0
        self.tier = 1
        self.standing = 4
        self.credentials = 0
        self.completed_tracks = set()
        self.track_counts = {}
        self.housing_idx = 0
        self.loft_owned = False
        self.gear = {}
        self.subscriptions = set()
        self.portfolio = {t: 0 for t in data["market"]["tickers"]}
        self.deeds = {}
        self.partner = False
        self.kids = 0
        self.pets = 0
        self.legacy_tiles = []
        self.rest_streak = 0
        self.bonus_joy = 5 if self.path_id == "creator" else 0
        self.pos = 0
        self.audit_locked = False
        self.fired_count = 0
        self.evicted_count = 0
        self.missed_rent_streak = 0
        self.burnout_lost = False
        self.bankruptcies = 0
        self.dividend_boost = 1.0
        self.passive_weekly = 0.0
        self.ignore_flaws_unlocked = False

        self.deck = [copy.deepcopy(c) for c in data["starter_deck"]]
        self.discard = []
        self.hand = []

    @property
    def role_title(self):
        return self.path["titles"][self.tier - 1]

    def count_clutter(self):
        all_cards = self.deck + self.discard + self.hand
        return sum(1 for c in all_cards if c.get("type") == "clutter")

    def count_burnout_hangry(self):
        all_cards = self.deck + self.discard + self.hand
        return sum(1 for c in all_cards if c.get("id") in ("burnout", "hangry"))

    def total_deck_size(self):
        return max(1, len(self.deck) + len(self.discard) + len(self.hand))

    def clutter_ratio(self):
        return self.count_clutter() / self.total_deck_size()

    def add_clutter(self, kind):
        self.discard.append({"id": kind, "type": "clutter", "name": CLUTTER_NAME.get(kind, kind.replace("_", " ").title())})

    def add_card_to_deck(self, card):
        self.discard.append(copy.deepcopy(card))

    def shred_clutter(self, n=1):
        removed = 0
        for pile in (self.hand, self.discard, self.deck):
            i = 0
            while i < len(pile) and removed < n:
                if pile[i].get("type") == "clutter":
                    pile.pop(i)
                    removed += 1
                else:
                    i += 1
        return removed

    def draw_hand(self, rng, size):
        self.discard.extend(self.hand)
        self.hand = []
        for _ in range(size):
            if not self.deck:
                if not self.discard:
                    break
                self.deck = self.discard
                self.discard = []
                rng.shuffle(self.deck)
            self.hand.append(self.deck.pop())

    def portfolio_value(self, prices):
        return sum(qty * prices[t] for t, qty in self.portfolio.items())

    def deed_equity(self, deeds_by_id):
        val = 0.0
        for did, meta in self.deeds.items():
            cost = deeds_by_id[did]["cost"]
            val += cost * (0.45 if meta["mortgaged"] else 0.90)
        return val

    def net_worth(self, prices, deeds_by_id, include_legacy=False):
        nw = self.cash + self.portfolio_value(prices) + self.deed_equity(deeds_by_id) - self.debt
        if PROPERTY is not None:
            nw += PROPERTY.seat_value(self)
        if self.loft_owned:
            nw += 8000.0
        if include_legacy:
            nw += sum(v for k, v in self.legacy_tiles if k == "cash")
        return nw

    def meters(self, data, prices, deeds_by_id, include_legacy=False):
        nw = self.net_worth(prices, deeds_by_id, include_legacy=include_legacy)
        bankroll = max(0, min(100, int(nw // TUNE.get("bankdiv", 100))))

        clout_floor = data["tiers"][self.tier - 1]["clout_floor"]
        gear_clout = sum(
            g.get("clout", 0)
            for g in data["gear"]
            if g["id"] in self.gear and not self.gear[g["id"]]["mortgaged"]
        )
        clout = max(0, min(100, clout_floor + min(30, self.standing) + gear_clout))

        creds = max(0, min(100, self.credentials))

        housing_joy = data["housing"][self.housing_idx]["joy"]
        gear_joy = sum(
            g.get("joy", 0)
            for g in data["gear"]
            if g["id"] in self.gear and not self.gear[g["id"]]["mortgaged"]
        )
        gear_joy = min(30, gear_joy)
        family_joy = (10 if self.partner else 0) + (self.kids * 8) + (self.pets * 6)
        legacy_joy = sum(v for k, v in self.legacy_tiles if k == "joy") if include_legacy else 0
        clutter_pen = 5 * self.count_burnout_hangry()
        if G076 is not None and G076.clutter_immune(self):     # 0.7.7 hlth_r13: no clutter penalties this week
            clutter_pen = 0
        joy = 20 + housing_joy + gear_joy + family_joy + min(15, self.rest_streak * 3) + self.bonus_joy + legacy_joy - clutter_pen
        joy = max(0, min(100, joy))

        return {"bankroll": bankroll, "clout": clout, "credentials": creds, "joy": joy, "net_worth": nw}

    def monthly_rent(self, data, loft_sold_count):
        if self.loft_owned:
            return 0.0
        h = data["housing"][self.housing_idx]
        rent = float(h["rent"])
        if h["id"] == "walkup" and loft_sold_count > 0:
            rent += 50.0 * loft_sold_count
        if self.partner:
            rent *= 0.5
        return rent

    def monthly_fixed(self, data, loft_sold_count):
        tot = self.monthly_rent(data, loft_sold_count)
        tot += self.kids * 150.0 + self.pets * 50.0
        if TUNE.get("creep"):
            tot += TUNE["creep"] * (self.tier - 1)          # deck v0.2: bills grow with the job
        if self.debt > 0:
            tot += min(self.debt, 100.0)
        for sid in self.subscriptions:
            for s in data["subscriptions"]:
                if s["id"] == sid:
                    tot += s["monthly"]
        return tot

    def weekly_food(self, data):
        if "mealkit" in self.subscriptions:
            return 90.0
        base = float(data["meta"]["weekly_food_cost"])
        if TUNE.get("foodt"):
            base = base * (1 + TUNE["foodt"] * (self.tier - 1))   # deck v0.2: food grows with the job
        if self.path_id == "hospitality":
            base = base * 0.5
        if G076 is not None:
            base += G076.food_delta(self)        # 0.7.7: Master adds $15 a week to your groceries (Clock GEM-182)
        return base


def roll_market(rng, data, prices, is_boom_week=False):
    swing = 12 if is_boom_week else rng.randint(1, 12)
    tickers = data["market"]["tickers"]
    for t, cfg in tickers.items():
        base = cfg["base"]
        if swing == 1:
            mult = 1.0 + cfg["crash_drop"]
        elif swing in (2, 3):
            mult = 1.0 - rng.uniform(0.10, 0.20)
        elif swing in (10, 11):
            mult = 1.0 + rng.uniform(0.15, 0.25)
        elif swing == 12:
            mult = 1.50 if t in ("CLBX", "BYTC", "CRSC") else 1.20
        else:
            d6 = rng.randint(1, 6)
            mult = 0.90 if d6 <= 2 else (1.0 if d6 <= 4 else 1.10)
        new_p = max(round(base * 0.25), min(round(base * 3.2), round(prices[t] * mult)))
        prices[t] = new_p
    return swing


def check_win(p, data, prices, deeds_by_id, week, market_swing, layers, include_legacy=False):
    m = p.meters(data, prices, deeds_by_id, include_legacy=include_legacy)
    wc = data["win_conditions"]
    tgt = wc["standard_target"]

    if m["bankroll"] >= tgt and m["clout"] >= tgt and m["credentials"] >= tgt and m["joy"] >= tgt:
        return "Four-Meter Finish", m

    er = wc["early_retirement"]
    liquid_after_loft = p.cash + p.portfolio_value(prices)
    if (
        m["bankroll"] >= er["bankroll"]
        and m["joy"] >= er["joy"]
        and p.debt <= er["max_debt"]
        and p.loft_owned
        and liquid_after_loft >= er.get("min_liquid_after_loft", 0)
    ):
        return "Early Retirement", m

    co = wc["corner_office"]
    if (
        p.tier >= co["min_tier"]
        and m["clout"] >= co["clout"]
        and m["bankroll"] >= co["bankroll"]
        and m["joy"] >= co.get("min_joy", 0)
        and p.housing_idx >= co.get("min_housing_idx", 0)
        and week <= co["max_week"]
        and p.fired_count == 0
        and p.evicted_count == 0
    ):
        return "Corner Office", m

    pm = wc["polymath"]
    if (
        m["credentials"] >= pm["credentials"]
        and len(p.completed_tracks) >= pm["min_tracks"]
        and p.tier >= pm.get("min_tier", 0)
        and m["joy"] >= pm["joy"]
        and m["bankroll"] >= pm.get("min_bankroll", 0)
        and p.count_burnout_hangry() <= pm["max_burnout_hangry"]
    ):
        return "Polymath", m

    if "market" in layers:
        ms = wc["market_singularity"]
        held = sum(1 for q in p.portfolio.values() if q > 0)
        if m["net_worth"] >= ms["net_worth"] and market_swing >= 10 and held >= ms["min_tickers_held"]:
            return "Market Singularity", m

    return None, m


def run_season(data, layers, rng):
    deeds_by_id = {d["id"]: d for d in data["deeds"]}
    gear_by_id = {g["id"]: g for g in data["gear"]}
    prices = {t: cfg["base"] for t, cfg in data["market"]["tickers"].items()}
    deed_owners = {}
    loft_sold_count = 0

    players = [RivalState(r, data) for r in data["rivals"]]
    PLAY["players"] = list(players)
    PLAY["data"] = data
    PLAY["prices"] = prices
    PLAY["deeds_by_id"] = deeds_by_id
    PLAY["week"] = 1
    PLAY["week_events"] = {}
    PLAY["week_events_by_week"] = {}
    PLAY["play_history"] = {p.name: [] for p in players}
    PLAY["menu"] = None
    PLAY["last_roll"] = None
    if PLAY["on"]:
        tmpl = dict(data["rivals"][0]); tmpl.update({"name": "You", "archetype": "The Newcomer", "path": PLAY["path"], "ot_tolerance": 8, "risk_bias": "steady", "reckless_card_bias": 0.5, "family_bias": 0.5, "bargain_bias": 0.3, "deed_affinity": 1.0, "fast_track_w1": False})
        if HEART:
            tmpl["family_bias"] = 0.0       # the Heart's Sam and Robin are your partner and kid; no second set at the Crossroads
        me = RivalState(tmpl, data); me.human = True; players.append(me); PLAY["me"] = me
        PLAY["players"] = list(players)
        PLAY["play_history"][me.name] = []
        if HEART:
            me.partner, me.kids = True, 1
        PLAY["prices"], PLAY["deeds_by_id"] = prices, deeds_by_id
        if HEART:
            HEART.ctx = {"data": data, "prices": prices, "deeds_by_id": deeds_by_id, "deed_owners": deed_owners, "players": players}
            HEART.intake(me)
        if SHOP:
            SHOP.ctx = {"data": data, "prices": prices, "deeds_by_id": deeds_by_id}
            SHOP.me = me
    if DECK:
        DECK.setup(players)
        DECK.ctx = {"data": data, "prices": prices, "deeds_by_id": deeds_by_id, "deed_owners": deed_owners}
    for p in players:
        rng.shuffle(p.deck)

    winner = None
    win_cond = None
    win_week = None
    BRINK.clear()
    PLAY["brink"] = {}

    for week in range(1, data["meta"]["max_weeks"] + 1):
        PLAY["week"] = week
        PLAY["week_events"] = {p.name: [] for p in players}
        PLAY["week_events_by_week"][week] = PLAY["week_events"]
        if LOTTERY is not None and week >= 2:
            # 0.7.11: Monday's draw comes before the Herald, which prints it under IN BRIEF
            _infl = 1.0
            try:
                if SYS062 is not None and getattr(SYS062, "season_mode", "") == "endless":
                    _infl = grindline_062_systems.endless_inflation_mult(week)
            except Exception:
                _infl = 1.0
            _hl = NEWS.peek_next(week - 1) if NEWS is not None and hasattr(NEWS, "peek_next") else None   # 0.7.12
            _forced = bool(_hl and _hl.get("id") == "news_jackpot_fever")
            _res = LOTTERY.monday(week, players, forced_special=_forced, infl=_infl)
            if NEWS:
                NEWS.queue_brief(week, LOTTERY.headline(_res), good=bool(_res.get("winner")), kind="lottery")
            if PLAY["on"] and not PLAY["auto"]:
                _rl = LOTTERY.roz_line(_res)                   # 0.7.12: Quill's Monday lines (GEM-225)
                if _rl or not NEWS:
                    say(" " + (_rl or LOTTERY.headline(_res)))
            if _res.get("winner") and PLAY["on"]:
                for _q in players:
                    if _q.name == _res["winner"]:
                        record_event(_q, {"type": "event", "kind": "lottery", "amount": _res["pot"],
                                          "caption": f"{_short_seat_name(_q)} won {_res['pot']:,} dollars in the Weekly Draw."})
            try:
                _gp_w = lambda q: q.net_worth(prices, deeds_by_id)
                _ft = LOTTERY.free_ticket(players, _gp_w)
                if _ft is not None and PLAY["on"] and not PLAY["auto"] and getattr(_ft, "human", False):
                    _fl = str((LOTTERY.text or {}).get("free_last_place_ticket") or
                              "The Crosstown Community Fund slips you a free Weekly Draw ticket for being at the back of the pack.")
                    say(" " + _fl.replace("{ticket_no}", str(LOTTERY.rng.randint(1000, 9999))).replace("{player}'s", "your")
                        .replace("{player}", "you"))
            except Exception:
                pass
            LOTTERY.bots_buy(players, infl=_infl)
        if NEWS:
            NEWS.week_open(week)
            if PLAY["on"] and not PLAY["auto"]:
                for l in NEWS.banner(week, PLAY.get("me")):
                    say(l)
            elif PLAY["on"] and NEWS.enabled and NEWS.active:
                say(f" HERALD wk{week}: {NEWS.active[-1]['item'].get('headline', '')}")
        PLAY["snap"] = {id(p): snap(p, data, prices, deeds_by_id) for p in players}
        if PLAY["on"]:
            ticker_open(week, data)
            if HEART:
                HEART.week_open(week, PLAY["me"], {"data": data, "prices": prices, "deeds_by_id": deeds_by_id, "deed_owners": deed_owners, "players": players})
            if SHOP:
                SHOP.week_open(week, PLAY["me"])
        if DECK:
            DECK.week_open(week)
        if SYS062 and SYS062.enabled:
            SYS062.week_open(week)
        if SQUARES is not None:
            SQUARES.week_open(week)
        if PROPERTY is not None:
            PROPERTY.week_open(week, players)
        if TRAVELLERS is not None:
            TRAVELLERS.spaces = data.get("board_spaces")
            TRAVELLERS.week_open(week, players)
        if G076 is not None:
            G076.week_open(week, players)
        market_swing = 6
        if "market" in layers:
            is_singularity = (week == 22)
            market_swing = roll_market(rng, data, prices, is_boom_week=is_singularity)
        if NEWS:
            NEWS.week_open_effects(week, players, prices, data, layers)

        events_this_week = []
        PLAY["events"] = events_this_week
        if "crossroads" in layers and week in (1, 7, 13, 19):
            for p in players:
                if p.burnout_lost:
                    continue
                who = _short_seat_name(p)
                if week == 1:
                    if p.cfg["fast_track_w1"]:
                        p.credentials = min(100, p.credentials + 20)
                        p.track_counts["Business"] = 2
                        p.completed_tracks.add("Business")
                        p.debt += 1500.0
                        record_event(p, {"type": "event", "event_id": "crossroads_w1", "name": "Fast Track", "effect_short": "+20 Cred, +$1,500 debt", "caption": f"{who} took the fast track (+20 Cred, +$1,500 debt)."})
                    else:
                        p.cash += 500.0
                        record_event(p, {"type": "event", "event_id": "crossroads_w1", "name": "Crossroads Grant", "effect_short": "+$500", "caption": f"{who} started with a $500 cushion."})
                elif week == 7:
                    if rng.random() < p.cfg["family_bias"]:
                        p.partner = True
                        p.passive_weekly += 90.0
                        p.legacy_tiles.append(("joy", rng.randint(4, 10)))
                        record_event(p, {"type": "event", "event_id": "crossroads_w7", "name": "Partner", "effect_short": "rent halved, +$90/wk", "caption": f"{who} moved in with a partner."})
                elif week == 13:
                    if rng.random() < p.cfg["family_bias"]:
                        p.kids += 1
                        p.legacy_tiles.append(("cash", rng.randint(400, 1100)))
                        p.legacy_tiles.append(("joy", rng.randint(5, 12)))
                        record_event(p, {"type": "event", "event_id": "crossroads_w13", "name": "New Kid", "effect_short": "+1 Kid, +Joy", "caption": f"{who} welcomed a kid."})
                    else:
                        p.cash += 450.0
                        p.standing = min(30, p.standing + 3)
                        record_event(p, {"type": "event", "event_id": "crossroads_w13", "name": "Promotion Push", "effect_short": "+$450, +3 Clout", "caption": f"{who} leaned into work (+$450, +3 Clout)."})
                elif week == 19:
                    if p.cfg["risk_bias"] == "speculative" and "market" in layers:
                        p.cash += 2000.0
                        p.debt += 2000.0
                        record_event(p, {"type": "event", "event_id": "crossroads_w19", "name": "Margin Line", "effect_short": "+$2,000 cash, +$2,000 debt", "caption": f"{who} opened a $2,000 margin line."})
                    else:
                        p.dividend_boost = 1.15
                        record_event(p, {"type": "event", "event_id": "crossroads_w19", "name": "Dividend Boost", "effect_short": "+15% dividends", "caption": f"{who} locked in +15% dividends."})
        else:
            pool = [e for e in data["events"] if e["kind"] != "detour" or "detours" in layers]
            n_ev = 2 if week >= 19 else 1
            for _ in range(n_ev):
                events_this_week.append(rng.choice(pool))

        scores = []
        for p in players:
            m = p.meters(data, prices, deeds_by_id)
            avg_m = (m["bankroll"] + m["clout"] + m["credentials"] + m["joy"]) / 4.0
            scores.append((avg_m, p))
        scores.sort(key=lambda x: x[0], reverse=True)
        leader_score, leader = scores[0]
        spoiler_active = (leader_score >= 78.0)

        for p in players:
            if p.burnout_lost:
                record_event(p, {"type": "quiet", "caption": f"{_short_seat_name(p)} is resting at the Crosstown Clinic."})
                continue
            if G076 is not None and G076.in_clinic(p, week):
                record_event(p, {"type": "quiet", "kind": "clinic_stay",
                                 "caption": f"{_short_seat_name(p)} is on a Clinic Stay this week (back soon)."})
                continue

            who = _short_seat_name(p)
            p.cash += p.passive_weekly
            if week % 4 == 1 and p.path_id == "healthcare":
                p.shred_clutter(1)
            if week % 4 == 1 and data["housing"][p.housing_idx].get("monthly_shred"):
                p.shred_clutter(1)
            if week % 4 == 1 and p.pets > 0:
                p.shred_clutter(1)

            hand_sz = data["meta"]["hand_size"] + (1 if "smarthome" in p.gear and not p.gear["smarthome"]["mortgaged"] else 0)
            if DECK:
                DECK.packs(p, week)
                hand_sz += DECK.hand_bonus(p)
            if SHOP and getattr(p, "human", False) and hasattr(SHOP, "hand_cap_bonus"):
                hand_sz += SHOP.hand_cap_bonus()
            _hand_overflow_h = 0
            if SYS062 and SYS062.enabled and hand_sz > 8:
                _hand_overflow_h = hand_sz - 8
                hand_sz = 8
            p.draw_hand(rng, hand_sz)
            if DECK:
                DECK.bot_aims(p)
            if SHOP and getattr(p, "human", False):
                for _ in range(SHOP.extra_draw()):
                    if not p.deck and p.discard:
                        p.deck, p.discard = p.discard, []
                        SHOP.rng.shuffle(p.deck)
                    if p.deck:
                        p.hand.append(p.deck.pop())

            if G076 is not None:
                # 0.7.6 (GRL-10 lever 1, Clock GEM-185): 5+ clutter cards in the Monday hand. The old check wanted the
                # whole hand to be clutter, which a 7-card hand almost never is, so nobody ever burned out.
                _cl = G076.monday_clinic(p, week)
                if _cl == "lost":
                    record_event(p, {"type": "bankrupt", "kind": "burnout_lost", "caption": f"{who} burned out completely and checked into the Clinic."})
                    continue
                if _cl == "clinic":
                    record_event(p, {"type": "event", "kind": "clinic_stay", "caption": G076.clinic_caption(p)})
                    if getattr(p, "human", False) and PLAY["on"] and not PLAY["auto"]:
                        say(" " + G076.clinic_caption(p))
                    continue
                if _cl == "sabbatical":
                    record_event(p, {"type": "quiet", "kind": "sabbatical", "caption": f"{who} took a Mandatory Sabbatical (Family Table): a quiet week, Burnout shredded."})
                    continue
            elif len(p.hand) >= 5 and all(c.get("type") == "clutter" for c in p.hand):
                p.burnout_lost = True
                record_event(p, {"type": "bankrupt", "kind": "burnout_lost", "caption": f"{who} burned out completely and checked into the Clinic."})
                continue

            hours = data["meta"]["base_hours_per_week"] + _hand_overflow_h
            hours += data["housing"][p.housing_idx]["commute_save"]
            if getattr(p, "carry_hours", 0):
                hours += int(p.carry_hours)          # 0.7.3: hours won or lost on a square while bumped, off-turn
                p.carry_hours = 0
            for gid, gmeta in p.gear.items():
                if not gmeta["mortgaged"]:
                    g = gear_by_id[gid]
                    if g.get("bonus_hours"):
                        if gmeta["bargain"] and p.path_id != "trades" and not p.ignore_flaws_unlocked and rng.randint(1, 6) == 1:
                            hours -= g.get("flaw_hours", 0)
                            p.cash -= g.get("flaw_cash", 0)
                        else:
                            hours += g["bonus_hours"]

            if HEART and getattr(p, "human", False):
                hours += HEART.hours_mod(p, week)
            if SHOP and getattr(p, "human", False):
                hours += SHOP.hours_mod()
            if DECK:
                hours += DECK.hours_mod(p)
            NX = NEWS.eff(p) if (NEWS and NEWS.enabled) else None
            if NX:
                hours += int(NX["hours"])
            if p.audit_locked:
                p.audit_locked = False
                if p.cash >= 600:
                    p.cash -= 300
                else:
                    roll = rng.randint(1, 20) + (p.credentials // 10)
                    if roll < 14:
                        hours -= 16

            for ev in events_this_week:
                ek = ev["kind"]
                if ek == "curveball":
                    blocked = False
                    if SYS062 and SYS062.enabled:
                        _pk = SYS062.policy_for_event(ev)
                        if _pk:
                            blocked, _ = SYS062.try_cover_claim(p, _pk, label=ev.get("name", "curveball"))
                    if not blocked and ev.get("insurable") and "insurance" in p.subscriptions:
                        if rng.randint(1, 6) != 1:
                            blocked = True
                    if not blocked:
                        if ev.get("cash"):
                            p.cash += ev["cash"]
                        if ev.get("hours"):
                            if not (ev["id"] == "ev_strike" and "suv" in p.gear) and not (ev["id"] == "ev_flu" and p.path_id == "healthcare"):
                                hours += ev["hours"]
                        if ev.get("joy"):
                            p.bonus_joy = max(-10, p.bonus_joy + ev["joy"])
                    record_event(p, {
                        "type": "event", "event_id": ev["id"], "name": ev["name"], "blocked": blocked,
                        "caption": f"{who} {'insured against' if blocked else 'hit'} {ev['name']}.",
                    })
                    if ev.get("ticker_boost") and "market" in layers:
                        tk, pct = ev["ticker_boost"]
                        prices[tk] = round(prices[tk] * (1.0 + pct))
                elif ek == "windfall":
                    w_cash = 0
                    if ev.get("spin_mult"):
                        r1 = rng.randint(1, 12)
                        if p.path_id in ("creator", "tech"):
                            r1 = max(r1, rng.randint(1, 12))
                        w_cash += r1 * ev["spin_mult"]
                        p.cash += w_cash
                    if ev.get("cash"):
                        add_c = ev["cash"] + ev.get("per_legacy", 0) * len(p.legacy_tiles)
                        p.cash += add_c
                        w_cash += add_c
                    if ev.get("clout"):
                        p.standing = min(30, p.standing + ev["clout"])
                    if ev.get("legacy") and "crossroads" in layers:
                        p.legacy_tiles.append(("cash", rng.randint(300, 900)))
                    record_event(p, {
                        "type": "event", "event_id": ev["id"], "name": ev["name"],
                        "caption": f"{who} got {ev['name']}" + (f" (+${w_cash:,.0f})" if w_cash else "") + ".",
                    })
                elif ek == "rival" and spoiler_active and p is not leader and not (SHOP and SHOP.shielded(leader)):
                    if ev["id"] == "ev_claims":
                        r_p = rng.randint(1, 20) + p.credentials // 10
                        r_l = rng.randint(1, 20) + leader.credentials // 10
                        if r_p > r_l:
                            amt = min(ev["stake"], max(0, leader.cash))
                            leader.cash -= amt
                            p.cash += amt
                            record_event(p, {"type": "event", "event_id": ev["id"], "name": ev["name"], "caption": f"{who} won ${amt:,.0f} from {_short_seat_name(leader)} in Small Claims."})
                        else:
                            p.audit_locked = True
                            record_event(p, {"type": "event", "event_id": ev["id"], "name": ev["name"], "caption": f"{who} lost Small Claims against {_short_seat_name(leader)}."})
                    elif ev["id"] == "ev_hr":
                        r_p = rng.randint(1, 20) + p.tier * 2
                        r_l = rng.randint(1, 20) + leader.tier * 2
                        if r_p > r_l:
                            leader.standing = max(0, leader.standing - ev["clout_hit"])
                            leader.add_clutter("burnout")
                            record_event(p, {"type": "event", "event_id": ev["id"], "name": ev["name"], "caption": f"{who} dragged {_short_seat_name(leader)} to HR Mediation (-{ev['clout_hit']} Clout)."})
                elif ek == "detour" and "detours" in layers:
                    if ev["id"] == "ev_train" and ("hatchback" in p.gear or "suv" in p.gear):
                        pass
                    else:
                        old_pos = p.pos
                        if "target_space" in ev:
                            p.pos = ev["target_space"]
                        elif "offset" in ev:
                            p.pos = _GB.BOARD.step(p.pos, ev["offset"])
                        hours += ev.get("hours", 0)
                        if ev.get("joy"):
                            p.bonus_joy += ev["joy"]
                        if ev.get("clout"):
                            p.standing = min(30, p.standing + ev["clout"])
                        if ev.get("legacy") and "crossroads" in layers:
                            p.legacy_tiles.append(("joy", rng.randint(5, 10)))
                        sp_nm = data["board_spaces"][p.pos]["name"]
                        if p.pos != old_pos:
                            record_event(p, {
                                "type": "move", "kind": "detour", "event_id": ev["id"],
                                "from_sq": old_pos, "to_sq": p.pos, "path": [p.pos], "space": sp_nm,
                                "caption": f"{who} detoured ({ev['name']}) to {sp_nm}.",
                            })
                        else:
                            record_event(p, {"type": "event", "event_id": ev["id"], "name": ev["name"], "caption": f"{who} hit {ev['name']}."})

            _tv_skip = TRAVELLERS is not None and TRAVELLERS.skip_move(p, week)   # 0.7.10: the Bandit made you skip this move
            if not _tv_skip:
                spin = commute_roll(p, rng, data)
                PLAY["last_roll"] = {"seat": p.name, "roll": spin, "from_sq": p.pos, "to_sq": _GB.BOARD.step(p.pos, spin)}
                record_event(p, {
                    "type": "roll",
                    "roll": spin,
                    "from_sq": p.pos,
                    "to_sq": _GB.BOARD.step(p.pos, spin),
                    "space": data["board_spaces"][_GB.BOARD.step(p.pos, spin)]["name"],
                    "source": PLAY["dice"] if (getattr(p, "human", False) and PLAY["on"] and not PLAY["auto"]) else "system",
                    "caption": f"{who} rolled {spin}.",
                })
                space, mv_h_delta = commute_move(p, spin, rng, data, layers, nx=NX)
                hours += mv_h_delta

                if "detours" in layers:
                    if space.get("shortcut_to") is not None:
                        pass  # handled inside commute_move
                    elif space["kind"] == "sticky_trap" and SHOP and getattr(p, "human", False) and SHOP.use_skip():
                        if PLAY["on"] and not PLAY["auto"]:
                            say(f" You skip the {space['name']} line. Somebody else can stand in it.")
                    elif space["kind"] == "sticky_trap":
                        if space["trap_id"] == "dmv":
                            if p.meters(data, prices, deeds_by_id)["clout"] < 50:
                                hours -= 6
                        elif space["trap_id"] == "gridlock":
                            if p.cash >= 300:
                                p.cash -= 40
                            else:
                                hours -= 6

                if space["kind"] == "payday":
                    p.cash += 80 * p.tier
                elif space["kind"] == "family" and "crossroads" in layers:
                    if hours >= 4 and p.cash >= 75:
                        hours -= 4
                        p.cash -= 75
                        p.bonus_joy = min(25, p.bonus_joy + 5)
                        p.legacy_tiles.append(("joy", rng.randint(4, 10)))
                elif space["kind"] == "audit":
                    p.cash += 110 * (1 + p.kids)

                if "deeds" in layers and space.get("deed"):
                    owner = deed_owners.get(space["deed"])
                    if owner is not None and owner is not p and not owner.deeds[space["deed"]]["mortgaged"]:
                        fee = 25.0 * (DECK.toll(owner) if DECK else 1)
                        p.cash -= fee
                        owner.cash += fee

                if PLAY["on"] and getattr(p, "human", False) and not PLAY["auto"]:
                    landed(p, space)
                if SHOP and space["kind"] != "stay_in":
                    SHOP.land(p, p.pos, players)
                    if NEWS and getattr(p, "human", False) and p.pos in SHOP.by_space:
                        NEWS.shop_visit(p, SHOP.by_space[p.pos])
                if DECK:
                    DECK.vance_visit(p, DECK.ctx)
                if SQUARES is not None and space.get("kind") != "stay_in":
                    # 0.7.3: every square does something on landing (grindline_squares.json), then the 1d6 bump
                    _sq_ctx = {"week": week, "prices": prices, "deeds_by_id": deeds_by_id, "rem": hours}
                    hours += SQUARES.land(p, p.pos, _sq_ctx)
                    _bumped075 = SQUARES.bump(p, players, _sq_ctx) or []
                    if PROPERTY is not None:
                        for _bt, _bn, _bpos in _bumped075:
                            PROPERTY.land(_bt, _bpos, _sq_ctx, players, off_turn=True)
                if PROPERTY is not None and space.get("kind") != "stay_in":
                    _pr_ctx = {"week": week, "prices": prices, "deeds_by_id": deeds_by_id,
                               "weekly_bills": p.monthly_fixed(data, loft_sold_count) / 4.0 + p.weekly_food(data)}
                    hours += PROPERTY.land(p, p.pos, _pr_ctx, players)
                if (SHORTCUT_RULE is not None and "detours" in layers and space.get("shortcut_to") is not None
                        and space.get("kind") != "stay_in"):
                    shortcut_after_landing(p, space, data)   # 0.7.5, Clock GEM-191: the square ran; now the ride is optional
                if TRAVELLERS is not None and space.get("kind") != "stay_in":
                    hours += TRAVELLERS.land(p, p.pos, {"week": week, "prices": prices, "deeds_by_id": deeds_by_id}, players)   # 0.7.10

            # LAYER 1: Survival & Rent Guardrail
            weeks_to_rent = (4 - (week % 4)) % 4
            m_fixed = p.monthly_fixed(data, loft_sold_count)
            w_food = p.weekly_food(data)
            if p.reckless:
                protected_reserve = (m_fixed * 0.25 if weeks_to_rent <= 1 else 0.0) + w_food
            else:
                protected_reserve = (m_fixed if weeks_to_rent <= 1 else m_fixed * 0.5) + w_food * 2

            # LAYER 3: Contrarian Stock Market Brain (gated by SYS062.should_auto_invest for human seat in 0.6.2)
            if "market" in layers and (not (SYS062 and SYS062.enabled) or SYS062.should_auto_invest(p)):
                trade_cost = 0 if (p.path_id == "finance" or "monitors" in p.gear or (NX and NX["free_trade"])) else 2
                did_trade = False
                for tk, qty in list(p.portfolio.items()):
                    if qty <= 0:
                        continue
                    base = data["market"]["tickers"][tk]["base"]
                    if prices[tk] >= base * 1.30 or (not p.reckless and p.cash < protected_reserve and prices[tk] >= base * 0.90):
                        if hours >= trade_cost or did_trade:
                            if not did_trade:
                                hours -= trade_cost
                                did_trade = True
                            total_sale = qty * prices[tk]
                            p.cash += total_sale
                            p.portfolio[tk] = 0
                            record_event(p, {
                                "type": "stock", "action": "sell", "ticker": tk, "qty": qty,
                                "price": prices[tk], "total": total_sale,
                                "caption": f"{who} sold {qty} {tk} (+${total_sale:,.0f}).",
                            })
                surplus = p.cash - protected_reserve
                if surplus >= 150:
                    buy_order = sorted(
                        data["market"]["tickers"].keys(),
                        key=lambda tk: (prices[tk] / data["market"]["tickers"][tk]["base"]) - (0.12 if tk in p.cfg["preferred_tickers"] else 0.0)
                    )
                    for tk in buy_order:
                        base = data["market"]["tickers"][tk]["base"]
                        thresh = 1.05 if (p.cfg["risk_bias"] == "speculative" and tk in ("BYTC", "CRSC", "CLBX")) else 0.82
                        need_spread = (p.cfg["risk_bias"] == "speculative" and p.portfolio[tk] == 0 and week >= 10)
                        if (prices[tk] <= base * thresh or need_spread) and surplus >= prices[tk]:
                            if hours >= trade_cost or did_trade:
                                if not did_trade:
                                    hours -= trade_cost
                                    did_trade = True
                                budget = surplus * (0.85 if p.reckless else 0.45)
                                shares = int(budget // prices[tk])
                                if shares > 0:
                                    total_buy = shares * prices[tk]
                                    p.portfolio[tk] += shares
                                    p.cash -= total_buy
                                    surplus = p.cash - protected_reserve
                                    record_event(p, {
                                        "type": "stock", "action": "buy", "ticker": tk, "qty": shares,
                                        "price": prices[tk], "total": total_buy,
                                        "caption": f"{who} bought {shares} {tk} (-${total_buy:,.0f}).",
                                    })

            # LAYER 4: Gym & Sauna Burnout Shredding
            if not p.reckless and p.clutter_ratio() > 0.20 and "gym" in p.subscriptions and hours >= 4:
                hours -= 4
                p.shred_clutter(1)
                p.rest_streak = min(5, p.rest_streak + 1)

            # LAYER 2: Promotion Sniping
            if p.tier < 6 and not tier_open(data, p.tier + 1, week):
                if getattr(p, "human", False) and PLAY["on"] and not PLAY["auto"] and p.credentials >= data["tiers"][p.tier]["cred_floor"] and hours >= 4:
                    _pg = ((VOICE.get("ingame_060") or {}).get("promotion_gates") or {}).get("locked") or {}
                    _ow = data["meta"]["rules_060"]["tier_open_week"].get(str(p.tier + 1), 13)
                    say("   " + (_pg.get(str(p.tier + 1)) or _pg.get("generic", "Tier {tier} interviews open in week {week}.")).format(tier=p.tier + 1, week=_ow))
            if p.tier < 6 and tier_open(data, p.tier + 1, week):
                next_t = data["tiers"][p.tier]
                if p.credentials >= next_t["cred_floor"] and hours >= 4:
                    hours -= 4
                    bonus = (p.credentials // 10) + (int(NX["interview"]) if NX else 0)
                    if p.path_id == "corporate":
                        bonus += 2
                    if "suit" in p.gear and not p.gear["suit"]["mortgaged"]:
                        bonus += 3
                    if G076 is not None:
                        bonus += G076.interview_bonus(p)          # 0.7.6: Experience 50+ (Clock GEM-58)
                    roll = interview_roll(p, rng, bonus, next_t)
                    if DECK:
                        roll = DECK.interview_mod(p, roll, bonus, next_t)
                    if roll == 20 or (roll != 1 and roll + bonus >= next_t["interview_dc"]):
                        old_tier = p.tier
                        p.tier += 1
                        p.standing = min(30, p.standing + 4)
                        sig = p.path["signature_cards"].get(str(p.tier))
                        if sig:
                            p.add_card_to_deck(sig)
                        if DECK:
                            DECK.promo(p)
                        if G076 is not None:
                            G076.on_promo(p)                        # 0.7.6: +5 Experience
                        record_event(p, {
                            "type": "promo", "from_tier": old_tier, "tier": p.tier, "job": p.role_title,
                            "caption": f"{who} promoted to Tier {p.tier}: {p.role_title}.",
                        })

            # Strategic Purchases
            m_now = p.meters(data, prices, deeds_by_id)
            gaps = {
                "bankroll": max(0, 100 - m_now["bankroll"]),
                "clout": max(0, 100 - m_now["clout"]),
                "credentials": max(0, 100 - m_now["credentials"]),
                "joy": max(0, 100 - m_now["joy"]),
            }
            surplus = p.cash - protected_reserve
            # 0.7.6 quick win 3: the game no longer buys for a human seat (gear, gym, insurance, homes, deeds);
            # the City Desk's Shop window has Gear & Big Buys and Move House instead. Bots and --auto are unchanged.
            _you_buy = G076 is not None and G076.human_buys_own(p)
            if _you_buy:
                surplus = -10**9
            if "insurance" not in p.subscriptions and surplus >= 400 and week >= 5:
                p.subscriptions.add("insurance")
                record_event(p, {"type": "buy", "category": "subscription", "item_id": "insurance", "item": "FinePrint Mutual Insurance", "price": 0, "caption": f"{who} subscribed to FinePrint Mutual."})
            if "gym" not in p.subscriptions and surplus >= 500 and p.count_clutter() >= 2 and not p.reckless:
                p.subscriptions.add("gym")
                record_event(p, {"type": "buy", "category": "subscription", "item_id": "gym", "item": "Gym & Sauna Membership", "price": 0, "caption": f"{who} joined the Gym & Sauna."})

            if "suit" not in p.gear and surplus >= 500 and (gaps["clout"] >= 35 or p.cfg["risk_bias"] == "clout"):
                bargain = (rng.random() < p.cfg["bargain_bias"])
                cost = gear_by_id["suit"]["bargain" if bargain else "retail"]
                if surplus >= cost:
                    p.cash -= cost
                    p.gear["suit"] = {"bargain": bargain, "mortgaged": False}
                    surplus = p.cash - protected_reserve
                    gname = gear_by_id["suit"]["name"]
                    record_event(p, {"type": "buy", "category": "gear", "item_id": "suit", "item": gname, "price": cost, "bargain": bargain, "caption": f"{who} bought {gname} (-${cost:,.0f})."})

            for gid in ("escooter", "monitors", "espresso", "cans", "smarthome", "hatchback"):
                if gid in p.gear:
                    continue
                g = gear_by_id[gid]
                bargain = (rng.random() < p.cfg["bargain_bias"]) and (g["bargain"] is not None)
                cost = g["bargain"] if bargain else g["retail"]
                if surplus >= cost + 250 and (gaps["joy"] >= 20 or gid in ("escooter", "monitors", "espresso")):
                    p.cash -= cost
                    p.gear[gid] = {"bargain": bargain, "mortgaged": False}
                    surplus = p.cash - protected_reserve
                    record_event(p, {"type": "buy", "category": "gear", "item_id": gid, "item": g["name"], "price": cost, "bargain": bargain, "caption": f"{who} bought {g['name']} (-${cost:,.0f})."})
                    break

            if not p.loft_owned and surplus >= 8000 and (gaps["joy"] >= 8 or p.cfg["risk_bias"] == "steady"):
                p.cash -= 8000
                p.housing_idx = 3
                p.loft_owned = True
                loft_sold_count += 1
                surplus = p.cash - protected_reserve
                record_event(p, {"type": "buy", "category": "loft", "item_id": "loft", "item": "Harborline Loft", "price": 8000, "caption": f"{who} bought Harborline Loft (-$8,000)."})
            elif not p.loft_owned and p.housing_idx < 2 and (gaps["joy"] >= 18 or (p.cfg["risk_bias"] == "clout" and p.tier >= 4)):
                nxt_h = data["housing"][p.housing_idx + 1]
                h_mult = TUNE["shark_house"] if (TUNE.get("shark_house") and p.cfg["risk_bias"] == "clout" and p.tier >= 5) else 2.0
                if surplus >= nxt_h["rent"] * h_mult and p.path["shift_pay"][p.tier - 1] >= 210:
                    p.housing_idx += 1
                    record_event(p, {"type": "buy", "category": "housing", "item_id": nxt_h["id"], "item": nxt_h["name"], "price": nxt_h["rent"], "caption": f"{who} moved into {nxt_h['name']}."})

            if "deeds" in layers and surplus >= 850:
                avail_deeds = [d for d in data["deeds"] if d["id"] not in deed_owners]
                if avail_deeds:
                    avail_deeds.sort(key=lambda d: d["cost"])
                    pick = avail_deeds[0]
                    if surplus >= pick["cost"] / p.cfg["deed_affinity"] and p.cash - pick["cost"] >= protected_reserve * 1.15 and len(p.deeds) < 4:
                        p.cash -= pick["cost"]
                        p.deeds[pick["id"]] = {"mortgaged": False}
                        deed_owners[pick["id"]] = p
                        surplus = p.cash - protected_reserve
                        record_event(p, {"type": "buy", "category": "deed", "item_id": pick["id"], "item": pick["name"], "price": pick["cost"], "caption": f"{who} bought {pick['name']} (-${pick['cost']:,.0f})."})

            # HAND-DRIVEN PLAY
            ot_cap = p.cfg["ot_tolerance"] if (p.reckless or p.clutter_ratio() <= 0.18) else 0
            if NX:
                ot_cap = max(0, ot_cap + int(NX["ot_delta"]))
                if NX["max_ot"] is not None:
                    ot_cap = min(ot_cap, int(NX["max_ot"]))
            max_spendable = hours + ot_cap
            hours_spent = 0

            shift_h = p.path["shift_hours"][p.tier - 1]
            shift_pay = p.path["shift_pay"][p.tier - 1]
            if NX:
                if NX["shift_hours"]:
                    shift_h = max(3, shift_h + int(NX["shift_hours"]))
                shift_pay = shift_pay + int(NX["shift_pay"])
            study_disc = 2 if p.path_id == "tech" else 0
            study_bonus = 2 if "monitors" in p.gear else 0
            studied_this_week = False
            no_ot_burnout_this_week = False

            used_card_ids = set()
            played_clout = False         # GEM-20: a Network or Signature-Clout card this week

            while True:
                rem = max_spendable - hours_spent
                m_cur = p.meters(data, prices, deeds_by_id)
                b_gap = max(0, 100 - m_cur["bankroll"])
                c_gap = max(0, 100 - m_cur["clout"])
                k_gap = max(0, 100 - m_cur["credentials"])
                j_gap = max(0, 100 - m_cur["joy"])

                candidates = []
                for idx, card in enumerate(p.hand):
                    if card.get("type") == "clutter" or id(card) in used_card_ids:
                        continue
                    ctype = card.get("type")

                    if ctype == "signature" or (DECK and ctype == "perk"):
                        ch = card.get("hours", 0)
                        ccash = max(0, -card.get("cash", 0), int(card.get("role_cash_cost", 0) or 0))   # 0.7.7: up-front cost
                        if rem >= ch and p.cash >= ccash:
                            val = 12.0 + (card.get("cash", 0) / 80.0) + card.get("clout", 0) * 0.8 + card.get("joy", 0) * 0.8
                            if card.get("shred") and p.count_clutter() > 0:
                                val += 8.0
                            if card.get("crash_profit") and market_swing <= 3:
                                val += 10.0
                            candidates.append((val, idx, "signature", card, ch, ccash))

                    elif ctype == "study" and not studied_this_week and p.credentials < 100:
                        best_cred = None
                        best_score = -1.0
                        for cred in data["credentials"]:
                            if p.tier < cred.get("min_tier", 1):
                                continue
                            c_h = max(4, cred["hours"] - study_disc)
                            tuition = 0 if (p.path_id == "trades" and p.tier <= 3 and cred["track"] == "Trade") else cred["tuition"]
                            if DECK:
                                c_h, tuition = DECK.study_mod(card, c_h, tuition)
                            if NX and NX["tuition_mult"]:
                                tuition = round(tuition * NX["tuition_mult"])
                            if rem >= c_h and (p.cash - tuition >= protected_reserve * 0.55 or (p.tier <= 2 and p.cash >= tuition + 60)):
                                uncompleted = cred["track"] not in p.completed_tracks
                                track_mult = 1.45 if uncompleted else 0.75
                                tier_mult = 1.85 if (p.tier < 6 and p.credentials < data["tiers"][p.tier]["cred_floor"]) else 1.0
                                pers_mult = 1.45 if p.cfg["risk_bias"] == "clout" else (1.20 if p.cfg["risk_bias"] == "speculative" else (0.75 if p.tier >= 4 else 1.0))
                                eff_gain = min(k_gap, cred["cred"] + study_bonus)
                                sc = (eff_gain / c_h) * (1.2 + k_gap / 35.0) * track_mult * tier_mult * pers_mult
                                if sc > best_score:
                                    best_score = sc
                                    best_cred = (cred, c_h, tuition)
                        if best_cred:
                            candidates.append((best_score, idx, "study", best_cred[0], best_cred[1], best_cred[2]))

                    elif ctype == "shift":
                        sh_h = DECK.shift_hours(card, shift_h) if DECK else shift_h
                        if rem >= sh_h:
                            if p.cash < protected_reserve:
                                cash_mult = 4.2
                            elif b_gap > 0:
                                cash_mult = 1.2 + (b_gap / 45.0)
                            else:
                                wants_more = (not p.loft_owned and p.cfg["risk_bias"] == "steady") or (p.cfg["risk_bias"] == "speculative" and "market" in layers)
                                cash_mult = 0.85 if wants_more else 0.35
                            if DECK:
                                sc = ((DECK.shift_pay(p, card, shift_pay) / 100.0) / sh_h) * 3.8 * cash_mult + card.get("clout", 0) * 0.3
                            else:
                                sc = ((shift_pay / 100.0) / sh_h) * 3.8 * cash_mult
                            candidates.append((sc, idx, "shift", card, sh_h, 0))

                    elif ctype == "hustle":
                        ch = card.get("hours", 4)
                        if rem >= ch:
                            cash_mult = 3.5 if p.cash < protected_reserve else (1.0 + b_gap / 50.0)
                            sc = ((card.get("cash", 140) / 100.0) / ch) * 3.2 * cash_mult
                            candidates.append((sc, idx, "hustle", card, ch, 0))

                    elif ctype == "network" and p.standing < 30 and c_gap > 0:
                        ch = card.get("hours", 4)
                        if rem >= ch:
                            pers_mult = 1.45 if p.cfg["risk_bias"] == "clout" else 0.90
                            sc = (min(card.get("clout", 6), 30 - p.standing) / ch) * (1.0 + c_gap / 35.0) * pers_mult
                            candidates.append((sc, idx, "network", card, ch, 0))

                    elif ctype == "reckless":
                        ch = card.get("hours", 4)
                        if rem >= ch and p.clutter_ratio() < 0.55:
                            c_urg = 1.8 if p.cash < protected_reserve else 1.15
                            sc = ((card.get("cash", 360) / 100.0) / ch) * 3.4 * p.reckless_card_bias * c_urg
                            candidates.append((sc, idx, "reckless", card, ch, 0))

                    elif ctype == "rest" and (j_gap > 0 or p.count_clutter() > 0):
                        ch = card.get("hours", 4)
                        if rem >= ch:
                            clutter_urg = (1.6 if p.clutter_ratio() > 0.30 else 0.4) if p.reckless else (2.6 if p.count_clutter() >= 2 else (1.4 if p.count_clutter() == 1 else 0.0))
                            joy_gain = 3.0 + (5.0 if p.count_clutter() > 0 else 0.0)
                            sc = (joy_gain / ch) * (0.9 + j_gap / 35.0 + clutter_urg)
                            candidates.append((sc, idx, "rest", card, ch, 0))

                if HEART and getattr(p, "human", False):
                    HEART.extend(p, candidates, rem, week)
                if SHOP and getattr(p, "human", False):
                    SHOP.extend(p, candidates, rem, used_card_ids)
                if DECK and getattr(p, "human", False):
                    DECK.extend(p, candidates, rem, used_card_ids, max_spendable, hours, hours_spent)
                _desk_live = bool(DESK is not None and getattr(p, "human", False) and not PLAY["auto"])
                if not candidates and not _desk_live:
                    break
                candidates.sort(key=lambda x: x[0], reverse=True)
                if getattr(p, "human", False) and not PLAY["auto"]:
                    set_menu(build_pick_menu(p, candidates, hours, hours_spent, max_spendable, data, prices, deeds_by_id, shift_pay, used_card_ids=used_card_ids, studied_this_week=studied_this_week))
                    try:
                        pick = human_pick(p, candidates, hours, hours_spent, max_spendable, data, prices, deeds_by_id, shift_pay)
                    finally:
                        set_menu(None)
                    if pick is None:
                        break
                    if isinstance(pick, tuple) and len(pick) >= 4 and pick[2] == "desk" and PROPERTY is not None \
                            and isinstance(pick[3], dict) and pick[3].get("desk") == "property":
                        hours_spent += int(PROPERTY.manage(p, {"prices": prices, "week": week}) or 0)
                        continue
                    if isinstance(pick, tuple) and len(pick) >= 4 and pick[2] == "desk" and LOTTERY is not None \
                            and isinstance(pick[3], dict) and pick[3].get("desk") == "lottery":
                        LOTTERY.offer(p, set_menu)
                        continue
                    if isinstance(pick, tuple) and len(pick) >= 4 and pick[2] == "desk" and DESK is not None:
                        # 0.7.3: Shop / Insurance / Stocks window; its hours are spent like a card's, then the hand reopens
                        _dk = (pick[3] or {}).get("desk") if isinstance(pick[3], dict) else None
                        hours_spent += int(DESK.run(p, _dk, {"prices": prices, "week": week, "nx": NX,
                                                              "rem": max_spendable - hours_spent}) or 0)
                        continue
                    candidates = [pick]
                if not candidates:
                    break
                _, c_idx, act, payload, cost_h, cost_cash = candidates[0]
                card_obj = p.hand[c_idx] if c_idx >= 0 else payload
                card_id = card_obj.get("id", "") if isinstance(card_obj, dict) else ""
                card_name = card_obj.get("name", act.title()) if isinstance(card_obj, dict) else act.title()
                if act == "milestone" and isinstance(payload, dict) and isinstance(payload.get("ms"), dict):
                    card_id = f"ms_{payload['ms'].get('n', '')}"
                    card_name = payload["ms"].get("name", "Ambition Step")
                pre_cash, pre_stand, pre_cred, pre_joy, pre_spent = p.cash, p.standing, p.credentials, p.bonus_joy, hours_spent
                pre_clutter = p.count_clutter()
                if c_idx >= 0:
                    used_card_ids.add(id(p.hand[c_idx]))
                hours_spent += cost_h
                p.cash -= cost_cash

                if act == "network" or (act in ("signature", "perk") and payload.get("clout", 0) > 0):
                    played_clout = True
                if act == "signature":
                    if payload.get("cash", 0) > 0:
                        p.cash += payload["cash"]
                    if payload.get("clout"):
                        p.standing = min(30, p.standing + payload["clout"])
                    if payload.get("joy"):
                        p.bonus_joy = min(25, p.bonus_joy + payload["joy"])
                    if payload.get("cred"):
                        p.credentials = min(100, p.credentials + payload["cred"])
                    if payload.get("shred"):
                        p.shred_clutter(payload["shred"])
                    if payload.get("bonus_hours"):
                        max_spendable += payload["bonus_hours"]
                    if payload.get("ignore_flaws"):
                        p.ignore_flaws_unlocked = True
                    if payload.get("no_ot_burnout"):
                        no_ot_burnout_this_week = True
                    if payload.get("crash_profit") and market_swing <= 3:
                        p.cash += payload["crash_profit"]
                    if payload.get("passive_weekly"):
                        p.passive_weekly += payload["passive_weekly"]
                elif act == "study":
                    studied_this_week = True
                    p.credentials = min(100, p.credentials + payload["cred"] + study_bonus + (SHOP.study_extra() if SHOP and getattr(p, "human", False) else 0) + (int(NX["study_cred"]) if NX else 0))
                    tr = payload["track"]
                    p.track_counts[tr] = p.track_counts.get(tr, 0) + 1
                    if p.track_counts[tr] >= 2:
                        p.completed_tracks.add(tr)
                elif act == "shift":
                    pay = DECK.shift_pay(p, payload, shift_pay) if DECK else shift_pay
                    if p.path_id == "creator" and rng.randint(1, 6) == 6:
                        pay *= 2
                    p.cash += pay
                    p.standing = min(30, p.standing + 1)
                elif act == "hustle":
                    if payload.get("spend_remaining_hours"):
                        _reg_rem = max(payload.get("min_hours", 6), min(payload.get("max_hours", 16), max(0, hours - (hours_spent - cost_h))))
                        hours_spent = (hours_spent - cost_h) + _reg_rem
                        p.cash += _reg_rem * int(payload.get("cash_per_hour", 58)) + (NX["hustle_cash"] if NX else 0)
                    else:
                        p.cash += payload.get("cash", 140) + (NX["hustle_cash"] if NX else 0)
                elif act == "network":
                    p.standing = min(30, p.standing + payload.get("clout", 6) + (int(NX["network_clout"]) if NX else 0))
                elif act == "reckless":
                    p.cash += payload.get("cash", 360)
                    hours_spent += 4
                    for _ in range(payload.get("burnout_cost", 1)):
                        p.add_clutter("burnout")
                elif act == "rest":
                    p.shred_clutter(payload.get("shred", 1))
                    p.rest_streak = min(5, p.rest_streak + 1)
                    if NX and NX["rest_joy"]:
                        p.bonus_joy = min(25, p.bonus_joy + int(NX["rest_joy"]))
                elif HEART and act in ("promise", "milestone"):
                    HEART.play(p, act, payload, week)
                elif SHOP and act == "item":
                    bh, nob = SHOP.play(p, payload, SHOP.ctx)
                    max_spendable += bh
                    no_ot_burnout_this_week = no_ot_burnout_this_week or nob
                elif DECK and act == "aim":
                    hours_spent -= DECK.play_aim(p, payload, DECK.ctx)
                elif DECK and act == "clutter":
                    DECK.play_clutter(p, payload)
                if DECK and act not in ("promise", "milestone", "item"):
                    bh, cap = DECK.after_play(p, act, payload, DECK.ctx)
                    max_spendable += bh
                    if cap:
                        max_spendable = min(max_spendable, max(hours, hours_spent))
                if SHOP and getattr(p, "human", False):
                    SHOP.after_any(p)
                if HEART and getattr(p, "human", False):
                    HEART.after_play(p, act, payload, week)

                actual_h = max(0, hours_spent - pre_spent)
                dc, ds, dk, dj = p.cash - pre_cash, p.standing - pre_stand, p.credentials - pre_cred, p.bonus_joy - pre_joy
                dclut = p.count_clutter() - pre_clutter
                eff_bits = []
                if dc:
                    eff_bits.append(money(dc))
                if ds:
                    eff_bits.append(f"{ds:+d} Clout")
                if dk:
                    eff_bits.append(f"{dk:+d} Cred")
                if dj:
                    eff_bits.append(f"{dj:+d} Joy")
                if dclut < 0:
                    eff_bits.append(f"shred {-dclut}")
                elif dclut > 0:
                    eff_bits.append(f"+{dclut} clutter")
                aim_target = DECK.S(p).get("last_target").name if (act == "aim" and DECK and DECK.S(p).get("last_target")) else None
                if act == "aim" and aim_target:
                    eff_bits.insert(0, f"aimed at {_short_seat_name(DECK.S(p).get('last_target'))}")
                eff_short = ", ".join(eff_bits) if eff_bits else ("worked" if act != "skip" else "took week off")
                c_parts = ([f"{actual_h}h"] if actual_h else []) + ([f"${cost_cash:,.0f}"] if cost_cash else [])
                cost_label = ", ".join(c_parts) if c_parts else "0h"
                record_event(p, {
                    "type": "card",
                    "card_id": card_id,
                    "name": card_name,
                    "act": act,
                    "cost_hours": actual_h,
                    "cost_cash": cost_cash,
                    "cost": cost_label,
                    "effect_text": eff_short,
                    "target": aim_target,
                    "caption": f"{who} played {card_name} ({eff_short}).",
                })

            if DECK and not getattr(p, "human", False):
                DECK.bot_clutter(p, max_spendable - hours_spent, protected_reserve)
            ot_used = max(0, hours_spent - hours)
            if "espresso" in p.gear and not p.gear["espresso"]["mortgaged"]:
                ot_used = max(0, ot_used - 2)
            if not no_ot_burnout_this_week:
                burnouts = ot_used // data["meta"]["burnout_per_ot_hours"]
                if NX and ot_used > 0:
                    burnouts += int(NX["extra_ot_burnout"])
                PLAY["_ot_phase"] = True            # 0.7.4: starter earbuds can block the first overtime Burnout
                try:
                    for _ in range(burnouts):
                        p.add_clutter("burnout")
                finally:
                    PLAY["_ot_phase"] = False
            r060 = data["meta"].get("rules_060")
            if r060 and r060.get("clout_decay") and not played_clout:
                was_floor = (p.standing == 0)
                p.standing = max(0, p.standing - r060["clout_decay"])     # GEM-20: no Network/Signature-Clout card this week
                if getattr(p, "human", False) and PLAY["on"] and not PLAY["auto"]:
                    _cs = (((VOICE.get("ingame_060") or {}).get("promotion_gates") or {}).get("clout_slip") or {})
                    if was_floor:
                        say(" " + (_cs.get("at_floor") or "No Network or Clout card this week. Your Clout is already at the floor, so there's nothing left to lose."))
                    else:
                        _csl = _cs.get("lines") or ["No Network or Clout card this week, and the city noticed. Clout -1."]
                        say(" " + _csl[week % len(_csl)])

            if SYS062 and SYS062.enabled:
                _idle_cash, _ = SYS062.apply_week_close_idle_and_upkeep(p, hours, hours_spent, week)
            if PROPERTY is not None:
                PROPERTY.week_close(p, week, {"weekly_bills": p.monthly_fixed(data, loft_sold_count) / 4.0 + w_food})   # 0.7.5: tenants, upkeep, tax, repairs
            if p.cash >= w_food:
                p.cash -= w_food
            else:
                if not ("cans" in p.gear and not p.gear["cans"]["mortgaged"]) and p.path_id != "hospitality" and not (DECK and DECK.no_hangry(p)):
                    p.add_clutter("hangry")

            if week % 4 == 0:
                if "market" in layers:
                    for tk, qty in p.portfolio.items():
                        if qty > 0:
                            div = data["market"]["tickers"][tk]["dividend"] * p.dividend_boost
                            p.cash += qty * div

                if "deeds" in layers:
                    by_dist = {}
                    for did, meta in p.deeds.items():
                        if not meta["mortgaged"]:
                            dobj = deeds_by_id[did]
                            by_dist.setdefault(dobj["district"], []).append(dobj)
                    for dist, dobjs in by_dist.items():
                        mult = 2.0 if len(dobjs) >= 3 else 1.0
                        if len(dobjs) >= 3:
                            p.bonus_joy = min(25, p.bonus_joy + 2)
                        if NX and NX["deed_income_mult"]:
                            mult *= NX["deed_income_mult"]
                        for dobj in dobjs:
                            p.cash += dobj["passive_mo"] * mult

                rent_due = p.monthly_rent(data, loft_sold_count)
                other_due = p.monthly_fixed(data, loft_sold_count) - rent_due
                if DECK:
                    rent_due = max(0, rent_due + DECK.rent_delta(p))
                if NX and NX["rent"] and rent_due > 0:
                    rent_due += NX["rent"]
                total_due = rent_due + other_due

                if p.cash < total_due and "deeds" in layers:
                    for did, meta in p.deeds.items():
                        if not meta["mortgaged"]:
                            meta["mortgaged"] = True
                            p.cash += deeds_by_id[did]["cost"] * 0.50
                            if p.cash >= total_due:
                                break

                if p.cash >= total_due:
                    p.cash -= total_due
                    p.missed_rent_streak = 0
                    if p.debt > 0:
                        extra_pay = min(p.debt - 100.0, max(0.0, p.cash - protected_reserve * TUNE.get("reserve", 1.5))) if p.debt > 100 else 0.0
                        p.cash -= extra_pay
                        p.debt = max(0.0, p.debt - 100.0 - extra_pay)
                    if "deeds" in layers and rent_due > 0:
                        h_dist = data["housing"][p.housing_idx]["district"]
                        for did, dobj in deeds_by_id.items():
                            if dobj["district"] == h_dist and dobj["residential"]:
                                owner = deed_owners.get(did)
                                if owner is not None and owner is not p and not owner.deeds[did]["mortgaged"]:
                                    owner.cash += rent_due
                                break
                else:
                    p.missed_rent_streak += 1
                    p.add_clutter("overdue_bill")
                    if p.missed_rent_streak >= 2:
                        p.evicted_count += 1
                        p.bankruptcies += 1
                        p.housing_idx = 0
                        p.missed_rent_streak = 0
                        for did in list(p.deeds.keys()):
                            deed_owners.pop(did, None)
                        p.deeds.clear()
                        p.cash = 200.0
                        p.add_clutter("couch_surfing")
                        p.add_clutter("couch_surfing")
                        record_event(p, {"type": "bankrupt", "kind": "bankrupt", "caption": f"{who} went broke and landed on a friend's sofa."})

            if not any(ev.get("type") in ("card", "buy", "stock", "promo", "news", "bankrupt", "event") for ev in week_events(p)):
                record_event(p, {"type": "quiet", "caption": f"{who} kept their head down this week."})

        sunday_gear(players)               # 0.7.8 (GEM-196): starter earbuds' +1 Joy every Sunday
        if DECK and DECK.peek_pending:
            DECK.do_peek(rng, data, prices, week, roll_market)
        if SHOP and SHOP.peek_pending:
            SHOP.do_peek(rng, data, prices, week, roll_market)
        if G076 is not None:
            G076.week_close(week, players, {"data": data, "prices": prices, "deeds_by_id": deeds_by_id,
                                            "market_swing": market_swing})
        PLAY["market_swing"] = market_swing
        if HEART:
            HEART.week_close(week, PLAY["me"])
        if PLAY["on"]:
            if NEWS and NEWS.ticker and not PLAY["auto"]:
                for l in NEWS.ticker:
                    say(f" ROZ  {l}")
            ticker_close(week, players, data, prices, deeds_by_id, market_swing)
        include_leg = (week == data["meta"]["max_weeks"])
        candidates = []
        for p in players:
            if p.burnout_lost:
                continue
            wc_hit, m_val = check_win(p, data, prices, deeds_by_id, week, market_swing, layers, include_legacy=include_leg)
            if wc_hit:
                candidates.append((m_val["net_worth"], -p.count_clutter(), m_val["joy"], p, wc_hit))
        # 0.7.11, Gandor fix 1 (Clock GEM-217 approved): a win met before the last act starts puts the seat On the
        # Brink. Everyone sees it, the Tax Collector heads for them, and they win when the last act begins still meeting
        # the condition. Endless seasons and legacy rules keep the old instant win.
        _acts = (data.get("meta") or {}).get("acts") or []
        _last_act = int(_acts[-1]["weeks"][0]) if _acts and not data["meta"].get("endless") \
            and getattr(SYS062, "season_mode", "") != "endless" else 0
        _mw = (getattr(G076, "min_win_week", None) or {}).get(data["meta"].get("mode_id") or "") if G076 is not None else None
        if _mw:                                  # 0.7.12: Clock GEM-207 sets the first week a win can count, per mode
            _last_act = int(_mw)
        if candidates and BRINK_ON and week < _last_act:
            _now = {id(c[3]) for c in candidates}
            for c in candidates:
                q, wc_b = c[3], c[4]
                if id(q) not in BRINK:
                    BRINK[id(q)] = (wc_b, week)
                    _line = (f"{_short_seat_name(q)} is On the Brink: {wc_b} is in reach. Hold it until week {_last_act} "
                             f"and the season is theirs. Everyone else, it's a chase now.")
                    record_event(q, {"type": "event", "kind": "on_the_brink", "win": wc_b, "caption": _line})
                    if PLAY["on"] and not PLAY["auto"]:
                        say(" ROZ  " + _line)
            for k in [k for k in BRINK if k not in _now]:
                _q = next((x for x in players if id(x) == k), None)
                BRINK.pop(k, None)
                if _q is not None:
                    _line = f"{_short_seat_name(_q)} slipped off the Brink. The race is open again."
                    record_event(_q, {"type": "event", "kind": "off_the_brink", "caption": _line})
                    if PLAY["on"] and not PLAY["auto"]:
                        say(" ROZ  " + _line)
            PLAY["brink"] = {getattr(x, "name", "?"): BRINK[id(x)][0] for x in players if id(x) in BRINK}
            PLAY["brink_until"] = _last_act
            if TRAVELLERS is not None:
                TRAVELLERS.brink = [x for x in players if id(x) in BRINK]
            candidates = []
        elif BRINK_ON and week < _last_act and BRINK:
            for k in list(BRINK):
                _q = next((x for x in players if id(x) == k), None)
                BRINK.pop(k, None)
                if _q is not None:
                    record_event(_q, {"type": "event", "kind": "off_the_brink",
                                      "caption": f"{_short_seat_name(_q)} slipped off the Brink. The race is open again."})
            PLAY["brink"] = {}
            if TRAVELLERS is not None:
                TRAVELLERS.brink = []
        if candidates:
            candidates.sort(key=lambda x: (x[0], x[1], x[2]), reverse=True)
            _, _, _, win_p, wc_hit = candidates[0]
            winner = win_p.name
            PLAY["win"] = (win_p.name, wc_hit, week)
            win_cond = wc_hit
            win_week = week
            break
        _ret = endless_retire_offer(week, players, data, prices, deeds_by_id)
        if _ret:
            winner = _ret.name
            PLAY["win"] = (_ret.name, "Endless Retirement", week)
            win_cond = "Endless Retirement"
            win_week = week
            break

    end_meters = [p.meters(data, prices, deeds_by_id, include_legacy=True) for p in players]
    return {
        "winner": winner,
        "win_cond": win_cond,
        "win_week": win_week,
        "end_meters": end_meters,
        "burnout_losses": sum(1 for p in players if p.burnout_lost),
        "bankruptcies": sum(p.bankruptcies for p in players),
    }


def run_benchmark(seed, seasons, layers_str, data_path=None):
    data = load_data(data_path)
    layers = parse_layers(layers_str)
    rng = random.Random(seed)

    rival_wins = {r["name"]: 0 for r in data["rivals"]}
    cond_wins = {
        "Four-Meter Finish": 0,
        "Early Retirement": 0,
        "Corner Office": 0,
        "Polymath": 0,
        "Market Singularity": 0,
    }
    win_weeks = []
    no_winner = 0
    total_burnouts = 0
    total_bankruptcies = 0
    m_sums = {"bankroll": 0.0, "clout": 0.0, "credentials": 0.0, "joy": 0.0}
    m_count = 0

    for _ in range(seasons):
        res = run_season(data, layers, rng)
        if res["winner"] is None:
            no_winner += 1
        else:
            rival_wins[res["winner"]] += 1
            cond_wins[res["win_cond"]] += 1
            win_weeks.append(res["win_week"])
        total_burnouts += res["burnout_losses"]
        total_bankruptcies += res["bankruptcies"]
        for m in res["end_meters"]:
            for k in m_sums:
                m_sums[k] += m[k]
            m_count += 1

    avg_win_wk = statistics.mean(win_weeks) if win_weeks else 0.0
    med_win_wk = statistics.median(win_weeks) if win_weeks else 0.0
    no_win_pct = (no_winner / seasons) * 100.0
    avg_m = {k: m_sums[k] / max(1, m_count) for k in m_sums}

    lines = []
    lines.append("=" * 64)
    lines.append(f"GRINDLINE SIMULATION SUMMARY | seed={seed} | seasons={seasons} | layers={','.join(sorted(layers))}")
    lines.append("=" * 64)
    lines.append("Wins by Rival:")
    for name, cnt in rival_wins.items():
        pct = (cnt / seasons) * 100.0
        lines.append(f"  - {name:<18} {cnt:>3} / {seasons} ({pct:5.1f}%)")
    lines.append(f"  - {'No Winner (Wk 24)':<18} {no_winner:>3} / {seasons} ({no_win_pct:5.1f}%)")
    lines.append("-" * 64)
    lines.append("Wins by Win Condition:")
    for cond, cnt in cond_wins.items():
        pct = (cnt / max(1, len(win_weeks))) * 100.0 if win_weeks else 0.0
        lines.append(f"  - {cond:<20} {cnt:>3} ({pct:5.1f}% of wins)")
    lines.append("-" * 64)
    lines.append(f"Average Win Week:       {avg_win_wk:.2f} | Median Win Week: {med_win_wk:.1f} (across {len(win_weeks)} winning seasons)")
    lines.append(f"No Winner by Week 24:   {no_win_pct:.1f}%")
    lines.append(
        f"Avg End-of-Season Meters: Bankroll {avg_m['bankroll']:.1f} | "
        f"Clout {avg_m['clout']:.1f} | Credentials {avg_m['credentials']:.1f} | Joy {avg_m['joy']:.1f}"
    )
    lines.append(f"Total Burnout Losses:   {total_burnouts}")
    lines.append(f"Total Bankruptcies:     {total_bankruptcies}")
    lines.append("=" * 64)
    return chr(10).join(lines)



# =====================================================================
# PLAY LAYER (Doc, 2026-12-16). Adds one human seat to Coro's v3 engine.
# Nothing above this line changes the rivals' rules or balance; the only
# edits to her engine are hooks that hand the human's choices to this layer.
# =====================================================================

PLAY = {"on": False, "auto": False, "path": "corporate", "dice": "system", "start_bonus": 0,
        "me": None, "log": [], "events": [], "snap": {}, "win": None,
        "players": [], "prices": {}, "deeds_by_id": {}, "data": None, "week": 0,
        "week_events": {}, "week_events_by_week": {}, "play_history": {},
        "menu": None, "last_roll": None, "split_commute": False,
        "on_event": None, "on_menu": None}
DECK = None           # the deck system (grindline_deck.py, GRL-07), every seat; None = the classic deck
SHOP = None           # the shops (grindline_shop.py, GRL-05), human seat only; None = off
HEART = None          # the Heart layer (grindline_heart.py), human seat only; None = off
VOICE = {}            # Shakespeare's GRL-03 lines (grindline_voice.json)
VRNG = random.Random(0)   # the voice's own dice, so picking a line never moves the game's dice
_TEXT_061 = {"loaded": False, "window": {}, "cards": {}}


def _load_061_text(here=None):
    if _TEXT_061["loaded"]:
        return _TEXT_061
    _TEXT_061["loaded"] = True
    base = here or os.path.dirname(os.path.abspath(__file__))
    for fn in ("grindline_window_text.json", "GRL_0.6.1_window-text_ARCHIMEDES_v1.json"):
        p = os.path.join(base, fn)
        if os.path.exists(p):
            try:
                with open(p, encoding="utf-8") as f:
                    _TEXT_061["window"] = json.load(f)
                break
            except OSError:
                pass
    for fn in ("grindline_card_flavor.json", "GRL_0.6.1_card-flavor-and-effects_ARCHIMEDES_v1.json"):
        p = os.path.join(base, fn)
        if os.path.exists(p):
            try:
                with open(p, encoding="utf-8") as f:
                    _TEXT_061["cards"] = json.load(f)
                break
            except OSError:
                pass
    return _TEXT_061


def card_text_info(card_id, card_name=""):
    """Read-only flavor and effect_line lookup (0 RNG)."""
    t = _load_061_text()
    entry = (t.get("cards") or {}).get(card_id) or {}
    flavor = entry.get("flavor") or (VOICE.get("cards") or {}).get(card_name, "")
    return {"flavor": flavor, "effect_line": entry.get("effect_line", "")}


def window_text_061():
    """Read-only access to Archimedes' 0.6.1 window text JSON if present (0 RNG)."""
    return _load_061_text().get("window") or {}


def _short_seat_name(p):
    if p is None:
        return "You"
    return "You" if getattr(p, "human", False) else p.name.split()[0]


def _resolve_seat(seat):
    if seat is None:
        return PLAY.get("me")
    if hasattr(seat, "name") and hasattr(seat, "meters"):
        return seat
    players = PLAY.get("players") or []
    if isinstance(seat, int):
        return players[seat] if 0 <= seat < len(players) else None
    if isinstance(seat, str):
        key = seat.strip().lower()
        for p in players:
            if p.name.lower() == key:
                return p
        if key == "you":
            for p in players:
                if getattr(p, "human", False):
                    return p
        for p in players:
            if p.name.split()[0].lower() == key:
                return p
    return None


def record_event(seat, ev_dict):
    """Append a structured replay event for `seat` in the current week (0 RNG)."""
    p = _resolve_seat(seat)
    sname = p.name if p is not None else str(seat)
    ev = dict(ev_dict)
    ev.setdefault("week", int(PLAY.get("week") or 0))
    ev.setdefault("seat", sname)
    we = PLAY.setdefault("week_events", {})
    we.setdefault(sname, []).append(ev)
    if ev.get("type") == "card":
        ph = PLAY.setdefault("play_history", {})
        ph.setdefault(sname, []).append({
            "week": ev["week"],
            "card_id": ev.get("card_id", ""),
            "name": ev.get("name", ""),
            "act": ev.get("act", ""),
            "cost": ev.get("cost", ""),
            "effect_text": ev.get("effect_text", ""),
            "caption": ev.get("caption", ""),
        })
    cb = PLAY.get("on_event")
    if callable(cb):
        cb(sname, dict(ev))
    return ev


def week_events(seat, week=None):
    """Ordered list of replayable event dicts for `seat` (defaults to current/latest week)."""
    p = _resolve_seat(seat)
    if week is not None:
        ev_map = (PLAY.get("week_events_by_week") or {}).get(int(week), {})
    else:
        ev_map = PLAY.get("week_events") or {}
    if p is not None:
        return [dict(e) for e in ev_map.get(p.name, [])]
    if isinstance(seat, str):
        key = seat.strip().lower()
        for k, v in ev_map.items():
            if k.lower() == key or k.split()[0].lower() == key:
                return [dict(e) for e in v]
    return []


def all_week_events(week=None):
    """Dict of {seat_name: [event, ...]} for `week` (defaults to current/latest week)."""
    if week is not None:
        ev_map = (PLAY.get("week_events_by_week") or {}).get(int(week), {})
    else:
        ev_map = PLAY.get("week_events") or {}
    return {k: [dict(e) for e in v] for k, v in ev_map.items()}


def set_menu(menu_dict):
    """Store structured menu options for 3D UI consumption right before ask()."""
    PLAY["menu"] = menu_dict
    cb = PLAY.get("on_menu")
    if menu_dict is not None and callable(cb):
        cb(menu_dict)
    return menu_dict


def current_menu():
    """Return the active structured menu dict (or None)."""
    return PLAY.get("menu")


def _summarize_news_effect(nx, active_entries=()):
    parts = []
    if nx.get("hours"):
        parts.append(f"{int(nx['hours']):+d}h")
    if nx.get("joy"):
        parts.append(f"{int(nx['joy']):+d} Joy")
    if nx.get("clout"):
        parts.append(f"{int(nx['clout']):+d} Clout")
    if nx.get("cash"):
        parts.append(f"{money(nx['cash'])}")
    if nx.get("shred"):
        parts.append(f"shred {int(nx['shred'])}")
    if nx.get("shift_pay"):
        parts.append(f"{int(nx['shift_pay']):+d} shift pay")
    if nx.get("interview"):
        parts.append(f"{int(nx['interview']):+d} interview")
    if nx.get("move_hours"):
        parts.append(f"{-int(nx['move_hours']):+d}h commute")
    if nx.get("shift_hours"):
        parts.append(f"{int(nx['shift_hours']):+d}h shifts")
    if nx.get("rent"):
        parts.append(f"+${int(nx['rent']):,} rent")
    if nx.get("tuition_mult"):
        disc = round((1.0 - float(nx["tuition_mult"])) * 100)
        if disc:
            parts.append(f"-{disc}% tuition")
    if nx.get("free_trade"):
        parts.append("0h stock trades")
    if nx.get("max_ot") is not None:
        parts.append(f"max {int(nx['max_ot'])}h OT")
    if nx.get("saved_lines"):
        parts.append("shielded by counter")
    if not parts and active_entries:
        return "No direct effect"
    return ", ".join(parts) if parts else "No active Herald effect."


def stat_sheet(seat):
    """Return complete read-only stat sheet snapshot for any seat (0 RNG)."""
    p = _resolve_seat(seat)
    if p is None:
        return None
    data = PLAY.get("data") or load_data()
    prices = PLAY.get("prices") or {t: cfg["base"] for t, cfg in data["market"]["tickers"].items()}
    deeds_by_id = PLAY.get("deeds_by_id") or {d["id"]: d for d in data["deeds"]}
    gear_by_id = {g["id"]: g for g in data["gear"]}
    week = int(PLAY.get("week") or 1)
    m = p.meters(data, prices, deeds_by_id)
    snap_old = (PLAY.get("snap") or {}).get(id(p))
    old_m = snap_old["m"] if snap_old else m
    old_cash = snap_old["cash"] if snap_old else p.cash
    old_tier = snap_old["tier"] if snap_old else p.tier

    if p.tier < 6:
        nt = data["tiers"][p.tier]
        r060 = data["meta"].get("rules_060") or {}
        open_wk = int((r060.get("tier_open_week") or {}).get(str(p.tier + 1), 0))
        promo_targets = {
            "next_tier": p.tier + 1,
            "next_job": p.path["titles"][p.tier],
            "clout": int(nt.get("clout_floor", 0)),
            "credentials": int(nt.get("cred_floor", 0)),
            "interview_dc": int(nt.get("interview_dc", 0)),
            "open_week": open_wk,
            "gate_locked": bool(r060 and week < open_wk),
        }
    else:
        promo_targets = {
            "next_tier": None, "next_job": None,
            "clout": 100, "credentials": 100, "interview_dc": 0,
            "open_week": 0, "gate_locked": False,
        }

    items = []
    for gid, gmeta in p.gear.items():
        gobj = gear_by_id.get(gid, {})
        tag = " (mortgaged)" if gmeta.get("mortgaged") else (" (bargain)" if gmeta.get("bargain") else "")
        items.append({
            "id": gid, "name": gobj.get("name", gid), "kind": "gear",
            "bargain": bool(gmeta.get("bargain")), "mortgaged": bool(gmeta.get("mortgaged")),
            "label": gobj.get("name", gid) + tag,
        })
    if SHOP and getattr(p, "human", False):
        for iid, lvl in SHOP.upgrades.items():
            it = SHOP.items.get(iid, {})
            items.append({
                "id": iid, "name": it.get("name", iid), "kind": "upgrade", "level": lvl,
                "label": f"{it.get('name', iid)} (Lv {lvl})",
            })
        seen_shop = {}
        for c in p.hand + p.deck + p.discard:
            if c.get("type") == "item":
                cid = c.get("id")
                seen_shop[cid] = seen_shop.get(cid, 0) + 1
        for cid, cnt in seen_shop.items():
            it = SHOP.items.get(cid, {})
            nm = it.get("name", cid)
            items.append({
                "id": cid, "name": nm, "kind": "shop_card", "count": cnt,
                "label": f"{nm} x{cnt}" if cnt > 1 else nm,
            })
    if NEWS and NEWS.enabled:
        for cid in sorted(NEWS.player_counters(p)):
            cobj = NEWS.counters.get(cid, {})
            items.append({
                "id": cid, "name": cobj.get("name", cid), "kind": "counter",
                "label": f"{cobj.get('name', cid)} (Herald shield)",
            })

    deeds = []
    for did, meta in p.deeds.items():
        dobj = deeds_by_id.get(did, {})
        deeds.append({
            "id": did, "name": dobj.get("name", did),
            "mortgaged": bool(meta.get("mortgaged")), "district": dobj.get("district", ""),
        })
    holdings = {tk: int(qty) for tk, qty in p.portfolio.items() if qty > 0}

    if NEWS and NEWS.enabled and NEWS.active:
        nx = NEWS.eff(p)
        deltas = {k: v for k, v in nx.items() if k not in ("saved_lines", "max_ot") and v}
        news_effect = {
            "active": True,
            "headlines": [en["item"].get("headline", "") for en in reversed(NEWS.active)],
            "deltas": deltas,
            "max_ot": nx.get("max_ot"),
            "shielded": bool(nx.get("saved_lines")),
            "saved_lines": list(nx.get("saved_lines", [])),
            "summary": _summarize_news_effect(nx, NEWS.active),
        }
    else:
        news_effect = {
            "active": False, "headlines": [], "deltas": {}, "max_ot": None,
            "shielded": False, "saved_lines": [], "summary": "No active Herald effect.",
        }

    plays = list((PLAY.get("play_history") or {}).get(p.name, []))[-3:]
    sp_name = data["board_spaces"][p.pos]["name"] if 0 <= p.pos < len(data["board_spaces"]) else ""
    return {
        "name": p.name,
        "short_name": _short_seat_name(p),
        "human": bool(getattr(p, "human", False)),
        "path_id": p.path_id,
        "path_name": p.path["name"],
        "tier": int(p.tier),
        "job": p.role_title,
        "cash": float(p.cash),
        "debt": float(p.debt),
        "net_worth": float(m["net_worth"]),
        "pos": int(p.pos),
        "space_name": sp_name,
        "housing": "Harborline Loft" if p.loft_owned else HOUSE_NAME[p.housing_idx],
        "loft_owned": bool(p.loft_owned),
        "meters": {
            "bankroll": int(m["bankroll"]),
            "clout": int(m["clout"]),
            "credentials": int(m["credentials"]),
            "joy": int(m["joy"]),
            "net_worth": float(m["net_worth"]),
        },
        "promo_targets": promo_targets,
        "week_deltas": {
            "bankroll": int(m["bankroll"] - old_m["bankroll"]),
            "clout": int(m["clout"] - old_m["clout"]),
            "credentials": int(m["credentials"] - old_m["credentials"]),
            "joy": int(m["joy"] - old_m["joy"]),
            "cash": float(p.cash - old_cash),
            "tier": int(p.tier - old_tier),
        },
        "items": items,
        "item_names": [it["label"] for it in items],
        "deeds": deeds,
        "subscriptions": sorted(p.subscriptions),
        "holdings": holdings,
        "portfolio": dict(p.portfolio),
        "hand_count": len(p.hand),
        "deck_count": len(p.deck),
        "discard_count": len(p.discard),
        "clutter_count": p.count_clutter(),
        "burnout_count": p.count_burnout_hangry(),
        "burnout_lost": bool(p.burnout_lost),
        "bankruptcies": int(p.bankruptcies),
        "news_effect": news_effect,
        "last_plays": plays,
    }


def _dilemma_effect_summary(eff):
    if not eff:
        return "No change"
    bits = []
    if eff.get("tier_up"):
        bits.append("+1 Tier")
    if eff.get("job_lost"):
        bits.append("-1 Tier")
    if eff.get("cash"):
        bits.append(money(eff["cash"]))
    if eff.get("debt"):
        bits.append(f"+${eff['debt']:,} debt")
    if eff.get("clout"):
        bits.append(f"{eff['clout']:+d} Clout")
    if eff.get("joy"):
        bits.append(f"{eff['joy']:+d} Joy")
    if eff.get("cred"):
        bits.append(f"{eff['cred']:+d} Cred")
    if eff.get("burnout"):
        bits.append(f"+{eff['burnout']} Burnout")
    if eff.get("hours_weekly"):
        w = f" ({eff['weeks']}w)" if eff.get("weeks") else "/wk"
        bits.append(f"{eff['hours_weekly']:+d}h{w}")
    if eff.get("commute_hours"):
        bits.append(f"{-eff['commute_hours']:+d}h commute")
    if eff.get("interview_bonus"):
        bits.append(f"{eff['interview_bonus']:+d} Interview")
    if eff.get("milestone_progress"):
        bits.append(f"+{eff['milestone_progress']} Dream step")
    if eff.get("milestone_lock"):
        bits.append("lock dream")
    if eff.get("deed_half_price"):
        bits.append("buy deed half price")
    if eff.get("keep_promise"):
        bits.append("keep promise")
    if eff.get("break_promise"):
        bits.append("break promise")
    if eff.get("housing_down"):
        bits.append("downgrade home")
    if eff.get("legacy"):
        bits.append(f"+{eff['legacy']} Legacy")
    for cid, v in (eff.get("closeness") or {}).items():
        bits.append(f"{cid.title()} {v:+d}")
    return ", ".join(bits) if bits else "No change"


def _cand_cost_and_effect(p, act, card, payload, ch, cc, shift_pay):
    """Build structured (cost_str, effect_str, display_hours, text_str) for one candidate (0 RNG)."""
    display_h = ch + 4 if act == "reckless" else ch
    cost_parts = []
    if display_h:
        cost_parts.append(f"{display_h}h")
    if cc:
        cost_parts.append(f"${cc:,.0f}")
    cost_str = ", ".join(cost_parts) if cost_parts else "0h"
    name = card.get("name", act.title()) if isinstance(card, dict) else act.title()

    if act in ("promise", "milestone") and HEART:
        full_txt = HEART.label(act, payload, PLAY.get("week", 0))
        if act == "promise":
            keep = payload.get("keep", {})
            eff_bits = []
            if keep.get("joy"):
                eff_bits.append(f"+{keep['joy']} Joy")
            who_s = HEART.nm(payload["who"]).split(" (")[0]
            eff_bits.append(f"{who_s} closer")
            return cost_str, ", ".join(eff_bits), display_h, full_txt
        return cost_str, f"Dream step {payload['part']}/{payload['of']}", display_h, full_txt

    if act == "item" and SHOP:
        full_txt = SHOP.label(payload)
        eff_txt = full_txt.split(": ", 1)[1] if ": " in full_txt else full_txt
        return cost_str, eff_txt, display_h, full_txt

    if DECK:
        dlbl = DECK.label(p, act, card, ch, cc, shift_pay, payload)
        if dlbl:
            if act == "shift":
                return cost_str, f"+${DECK.shift_pay(p, card, shift_pay):,.0f}, +1 Clout", display_h, dlbl
            if act == "study" and isinstance(payload, dict):
                return cost_str, f"+{payload.get('cred', 0)} Cred ({payload.get('track', '')})", display_h, dlbl
            if act == "aim":
                return cost_str, "Aim at a rival", display_h, dlbl
            if act == "clutter":
                return cost_str, "Clear clutter", display_h, dlbl
            eff_txt = dlbl.split(": ", 1)[1] if ": " in dlbl else dlbl
            return cost_str, eff_txt, display_h, dlbl

    if act == "shift":
        return cost_str, f"+${shift_pay:,.0f}, +1 Clout", display_h, f"{name}: work a shift, {ch}h, +${shift_pay}"
    if act == "study":
        eff = f"+{payload['cred']} Cred ({payload['track']})"
        return cost_str, eff, display_h, f"{name}: {payload['name']} ({payload['track']}), {ch}h, ${cc} tuition, +{payload['cred']} Credentials"
    if act == "network":
        cl = card.get("clout", 6)
        return cost_str, f"+{cl} Clout", display_h, f"{name}: {ch}h, +{cl} workplace standing"
    if act == "rest":
        return cost_str, "+Joy, clear 1 clutter", display_h, f"{name}: {ch}h, clear a clutter card, +Joy"
    if act == "hustle":
        ca = card.get("cash", 140)
        return cost_str, f"+${ca:,}", display_h, f"{name}: {ch}h, +${ca}"
    if act == "reckless":
        n_b = card.get("burnout_cost", 1)
        ca = card.get("cash", 0)
        return cost_str, f"+${ca:,}, +{n_b} Burnout", display_h, f"{name}: {display_h}h, +${ca}, adds {n_b} Burnout (-{5 * n_b} Joy)"

    bits = []
    if card.get("cash"):
        bits.append(money(card["cash"]))
    if card.get("clout"):
        bits.append(f"+{card['clout']} Clout")
    if card.get("joy"):
        bits.append(f"+{card['joy']} Joy")
    if card.get("cred"):
        bits.append(f"+{card['cred']} Cred")
    if card.get("shred"):
        bits.append(f"shred {card['shred']}")
    if card.get("bonus_hours"):
        bits.append(f"+{card['bonus_hours']}h")
    eff = ", ".join(bits) if bits else "Card effect"
    return cost_str, eff, display_h, f"{name} (signature): {cost_str}, {eff}"


def _disabled_card_reason(p, card, hours, hours_spent, max_spendable, used_card_ids, studied_this_week, data, prices, deeds_by_id):
    if used_card_ids and id(card) in used_card_ids:
        return "Already played this week"
    rem = max_spendable - hours_spent
    ct = card.get("type")
    if ct == "move":
        return "Plays during commute roll"
    if ct == "rival" and card.get("aim") == "counter":
        return "Reaction: plays when targeted"
    if card.get("role_cash_cost") and p.cash < int(card["role_cash_cost"]):      # 0.7.7 (Tally GEM-188): paid up front
        return f"Need ${int(card['role_cash_cost']) - p.cash:,.0f} more"
    if ct == "rival":
        if DECK and DECK.S(p).get("aimed_week") == PLAY.get("week"):
            return "Already aimed a rival card this week"
        return "Not enough hours"
    if ct == "skip":
        if hours_spent > 0:
            return "Must play before spending hours"
        ch = hours
        cc = max(0, -card.get("cash", 0))
        if rem < ch:
            return "Not enough hours"
        if p.cash < cc:
            return f"Need ${cc - p.cash:,.0f} more"
        return "Cannot play right now"
    if ct == "clutter":
        k = card.get("id")
        if DECK:
            cp = DECK.cp.get(k) or ({"hours": 1} if k == "knockoff" else None)
            if cp:
                ch = cp.get("hours", 0)
                cc = cp.get("cash", 0)
                if rem < ch:
                    return "Not enough hours"
                if p.cash < cc:
                    return f"Need ${cc - p.cash:,.0f} more"
        return "Clutter card (clear with Rest)"
    if ct == "study":
        if p.credentials >= 100:
            return "Credentials already at 100"
        if studied_this_week:
            return "Already studied this week"
        return "Not enough hours or tuition"
    if ct == "shift":
        if HEART and "no_shift" in HEART.week_acts:
            return "Dream milestone: no shifts this week"
        return "Not enough hours"
    if ct == "network":
        if p.standing >= 30:
            return "Clout already at maximum"
        return "Not enough hours"
    if ct == "rest":
        m = p.meters(data, prices, deeds_by_id)
        if p.count_clutter() == 0 and m["joy"] >= 100:
            return "Joy max and no clutter"
        return "Not enough hours"
    ch = card.get("hours", 0)
    cc = max(0, -card.get("cash", 0))
    if rem < ch:
        return "Not enough hours"
    if p.cash < cc:
        return f"Need ${cc - p.cash:,.0f} more"
    return "Cannot play right now"


def build_pick_menu(p, candidates, hours, hours_spent, max_spendable, data, prices, deeds_by_id, shift_pay, used_card_ids=None, studied_this_week=False):
    """Build structured button/card options for human_pick and 3D card inspector (0 RNG)."""
    options = []
    hand_first_cand = {}
    special_cards = []
    for i, cand in enumerate(candidates, 1):
        _, idx, act, payload, ch, cc = cand
        card = p.hand[idx] if idx >= 0 else payload
        name = card.get("name", act.title()) if isinstance(card, dict) else act.title()
        cost_str, eff_str, display_h, full_txt = _cand_cost_and_effect(p, act, card, payload, ch, cc, shift_pay)
        overtime = (hours_spent + display_h > hours)
        info = card_text_info(card.get("id", "") if isinstance(card, dict) else "", name)
        if idx >= 0 and idx not in hand_first_cand:
            hand_first_cand[idx] = (i, cand, cost_str, eff_str, display_h, overtime, full_txt)
        btn_lbl = f"{name} · {cost_str} · {eff_str}" if cost_str else f"{name} · {eff_str}"
        opt = {
            "key": str(i),
            "label": name,
            "cost": cost_str,
            "effect": eff_str,
            "button_label": btn_lbl,
            "disabled": False,
            "disabled_reason": None,
            "act": act,
            "hand_idx": idx,
            "cost_hours": display_h,
            "cost_cash": cc,
            "overtime": overtime,
            "card_id": card.get("id", "") if isinstance(card, dict) else "",
            "flavor": info["flavor"],
            "effect_line": info["effect_line"] or eff_str,
            "cli_text": full_txt + ("   << overtime" if overtime else ""),
            "candidate": cand,
        }
        options.append(opt)
        if idx < 0:
            special_cards.append(dict(opt))

    options.append({
        "key": "e",
        "label": "End Week",
        "cost": "",
        "effect": "Finish week and watch rivals",
        "button_label": "End Week",
        "disabled": False,
        "disabled_reason": None,
        "act": "end_week",
        "hand_idx": -1,
        "cost_hours": 0,
        "cost_cash": 0,
        "overtime": False,
        "card_id": "",
        "flavor": "",
        "effect_line": "Finish your week",
        "cli_text": "End the week",
        "candidate": None,
    })

    hand_cards = []
    for idx, c in enumerate(p.hand):
        cid = c.get("id", "")
        cname = c.get("name", c.get("type", "?"))
        info = card_text_info(cid, cname)
        if idx in hand_first_cand:
            key_i, cand, cost_str, eff_str, display_h, overtime, _ = hand_first_cand[idx]
            hand_cards.append({
                "idx": idx, "card_id": cid, "name": cname, "type": c.get("type", ""),
                "playable": True, "disabled": False, "disabled_reason": None,
                "key": str(key_i), "cost": cost_str, "effect": eff_str,
                "cost_hours": display_h, "cost_cash": cand[5], "overtime": overtime,
                "flavor": info["flavor"], "effect_line": info["effect_line"] or eff_str,
                "candidate": cand,
            })
        else:
            reason = _disabled_card_reason(p, c, hours, hours_spent, max_spendable, used_card_ids, studied_this_week, data, prices, deeds_by_id)
            ch = c.get("hours", 0)
            if c.get("type") == "reckless":
                ch = ch + 4
            hand_cards.append({
                "idx": idx, "card_id": cid, "name": cname, "type": c.get("type", ""),
                "playable": False, "disabled": True, "disabled_reason": reason,
                "key": None, "cost": f"{ch}h" if ch else "0h", "effect": info["effect_line"],
                "cost_hours": ch, "cost_cash": max(0, -c.get("cash", 0)), "overtime": False,
                "flavor": info["flavor"], "effect_line": info["effect_line"] or c.get("text", ""),
                "candidate": None,
            })

    return {
        "id": "human_pick",
        "title": "Your Week",
        "subtitle": f"{max(0, hours - hours_spent)}h left (+{max(0, max_spendable - max(hours, hours_spent))}h overtime)",
        "input_mode": "buttons",
        "options": options,
        "hand_cards": hand_cards,
        "special_cards": special_cards,
        "desk": (DESK.options(p, {"week": PLAY.get("week"), "prices": prices,
                                  "rem": max_spendable - hours_spent}) if DESK is not None else []),
        "property": (PROPERTY.options(p) if PROPERTY is not None else None),
    }


def commute_roll(p, rng, data):
    """Split step 1 of weekly commute: roll d6 (or ask in own-dice / split_commute mode).
    When dice == 'system', draws rng.randint(1, 6) in the exact 0.6.0 RNG order."""
    human_live = bool(getattr(p, "human", False) and PLAY.get("on") and not PLAY.get("auto"))
    if human_live and PLAY.get("dice") == "own":
        board = data["board_spaces"]
        opts = [{
            "key": str(k),
            "label": f"Rolled {k}",
            "cost": "",
            "effect": board[_GB.BOARD.step(p.pos, k)]["name"],
            "button_label": f"{k} · {board[_GB.BOARD.step(p.pos, k)]['name']}",
            "disabled": False,
            "disabled_reason": None,
        } for k in range(1, 7)]
        set_menu({
            "id": "commute_roll",
            "title": "Your Commute Roll",
            "subtitle": "Roll your d6 (1-6) to walk Crosstown.",
            "input_mode": "number",
            "input_range": [1, 6],
            "mode": "own",
            "options": opts,
        })
        try:
            while True:
                try:
                    a = ask(" Your commute roll (1-6): ").strip()
                except EOFError:
                    return rng.randint(1, 6)
                if a.isdigit() and 1 <= int(a) <= 6:
                    return int(a)
                say(" Type a number from 1 to 6.")
        finally:
            set_menu(None)
    if human_live and PLAY.get("split_commute"):
        set_menu({
            "id": "commute_roll",
            "title": "Your Commute",
            "subtitle": "Spin the commute die to move this week.",
            "input_mode": "buttons",
            "mode": "system",
            "options": [{
                "key": "",
                "label": "Roll Commute",
                "cost": "d6",
                "effect": "Spin 1-6 and walk the ring",
                "button_label": "Roll Commute · d6",
                "disabled": False,
                "disabled_reason": None,
            }],
        })
        try:
            try:
                ask(" Press Enter to roll your commute die: ")
            except EOFError:
                pass
        finally:
            set_menu(None)
    return rng.randint(1, 6)


def commute_move(p, spin, rng, data, layers, nx=None):
    """Split step 2 of weekly commute: walk `spin` squares, resolve movement cards and shortcuts."""
    board = data["board_spaces"]
    start_sq = p.pos
    walked_sq = _GB.BOARD.step(start_sq, spin)
    walk_path = _GB.BOARD.path(start_sq, spin)
    p.pos = walked_sq
    hours_delta = 0
    if PROPERTY is not None:
        PROPERTY.note_walk(p, start_sq, spin)   # passing START opens property for this seat
    who = _short_seat_name(p)
    record_event(p, {
        "type": "move",
        "kind": "commute",
        "roll": spin,
        "from_sq": start_sq,
        "to_sq": walked_sq,
        "path": walk_path,
        "space": board[walked_sq]["name"],
        "caption": f"{who} rolled {spin} and walked to {board[walked_sq]['name']}.",
    })
    if DECK:
        p.pos = DECK.move(p, p.pos, spin, DECK.ctx)
        hours_delta -= DECK.move_hours(p)
    space = board[p.pos]
    if nx:
        hours_delta -= int(nx["move_hours"] + nx["move_hours_" + space.get("district", "")])
    if DECK and DECK.stayed(p):
        space = dict(space, kind="stay_in", deed=None, shortcut_to=None)   # Stay In: the space does nothing
    if "detours" in layers and space.get("shortcut_to") is not None and SHORTCUT_RULE is None:
        if rng.randint(1, 6) != 1:
            pre_sc = p.pos
            p.pos = space["shortcut_to"]
            space = board[p.pos]
            record_event(p, {
                "type": "shortcut",
                "from_sq": pre_sc,
                "to_sq": p.pos,
                "path": [p.pos],
                "space": space["name"],
                "failed": False,
                "caption": f"{who} cut across Crosstown Station to {space['name']}.",
            })
        else:
            hours_delta -= 4
            record_event(p, {
                "type": "shortcut",
                "from_sq": p.pos,
                "to_sq": p.pos,
                "path": [],
                "space": space["name"],
                "failed": True,
                "hours_delta": -4,
                "caption": f"{who} missed the Crosstown Station shortcut (-4h).",
            })
    return space, hours_delta


def endless_retire_offer(week, players, data, prices, deeds_by_id):
    """0.7.5 (Endless): at each act end from week 18 the player may keep going or retire. Retiring ends the run and
    prints the final Herald with the top Endless score as the winner. Bots and autopilot never retire."""
    me = PLAY.get("me")
    if not (PLAY["on"] and me is not None and not PLAY["auto"]):
        return None
    gm = sys.modules.get("grindline_modes")
    mode = (getattr(gm, "ACTIVE", {}) or {}).get("mode") if gm else None
    if not mode or not gm.is_endless(mode):
        return None
    al = max(1, int(mode.get("act_len") or 9))
    if week < int(mode.get("retire_min_week", 18)) or week % al:
        return None
    rows = sorted(((gm.score(p, data, prices, deeds_by_id), p) for p in players if not p.burnout_lost),
                  key=lambda t: t[0], reverse=True)
    lead = rows[0][1] if rows else me
    menu = {"id": "endless_retire", "title": f"Year {gm.year_week(week)[0]}, end of an act",
            "subtitle": f"Keep the run going, or retire now and print the final Herald. {lead.name} leads on score.",
            "input_mode": "buttons",
            "options": [{"key": "", "label": "Keep playing", "button_label": "Keep playing", "cost": "",
                         "effect": "Crosstown keeps going", "disabled": False, "primary": True},
                        {"key": "r", "label": "Retire and print the final Herald", "button_label": "Retire & print the Herald",
                         "cost": "", "effect": "Ends this run; the top score takes the front page", "disabled": False}]}
    set_menu(menu)
    say(f" {menu['title']}: Enter = keep playing, r = retire and print the final Herald")
    try:
        a = str(ask(" Keep playing? ") or "").strip().lower()
    except EOFError:
        a = ""
    finally:
        set_menu(None)
    if a not in ("r", "retire"):
        return None
    record_event(me, {"type": "event", "kind": "retire", "caption": f"You retired in week {week}. {lead.name} takes the front page."})
    return lead


def shortcut_after_landing(p, space, data):
    """Clock GEM-191: after #5 or #7 resolves, offer the shortcut. The human chooses; bots ride 35% of the time.
    Riding moves the piece without resolving the square it arrives on."""
    dest = int(space["shortcut_to"])
    rule = SHORTCUT_RULE or {}
    ent = next((e for e in rule.get("squares") or [] if int(e.get("from", -1)) == int(p.pos)), {})
    dname = data["board_spaces"][dest]["name"]
    label = ent.get("label") or f"Shortcut to {dname} (#{dest})"
    who = "You" if getattr(p, "human", False) else p.name
    live = PLAY["on"] and getattr(p, "human", False) and not PLAY["auto"]
    if live:
        menu = {"id": "shortcut_choice", "title": label,
                "subtitle": f"Ride straight to {dname}. You skip the squares in between and {dname} does not "
                            f"run this turn.", "input_mode": "buttons",
                "options": [{"key": "y", "label": f"Take it to {dname}", "button_label": f"Take it to {dname}",
                             "cost": "free", "effect": "Skip ahead; the square you arrive on waits until next time",
                             "disabled": False, "primary": True},
                            {"key": "", "label": "Stay on track", "button_label": "Stay on track", "cost": "",
                             "effect": "", "disabled": False}]}
        set_menu(menu)
        say(f" {label}: y = take it, Enter = stay on track")
        try:
            take = str(ask(" Take the shortcut? ") or "").strip().lower() in ("y", "yes", "1")
        except EOFError:
            take = False
        finally:
            set_menu(None)
    else:
        take = SC_RNG.random() < float(rule.get("bot_take_probability", 0.35))
    if not take:
        return False
    pre = p.pos
    p.pos = dest
    record_event(p, {"type": "shortcut", "from_sq": pre, "to_sq": dest, "path": [dest], "space": dname,
                     "failed": False, "caption": f"{who} took the shortcut to {dname}."})
    return True


def vline(*keys, default=""):
    """One of Shakespeare's lines by key path, picked by the voice dice."""
    node = VOICE
    for k in keys:
        if not isinstance(node, dict) or k not in node:
            return default
        node = node[k]
    if isinstance(node, list) and node:
        fresh = [x for x in node if x not in VUSED]
        if not fresh:                                  # the whole pool has been said: start it over
            VUSED.difference_update(node)
            fresh = list(node)
        x = VRNG.choice(fresh)
        VUSED.add(x)
        return x
    return node if isinstance(node, str) else default


VUSED = set()          # lines already said this season; a pool only repeats once every line in it has been used
SEEN = set()           # one-time flavour already shown this season (cards, places, credentials)


def vfmt(*keys, default="", **kw):
    line = vline(*keys, default="")
    if not line:
        return default
    try:
        return line.format(**kw)
    except (KeyError, IndexError):
        return default


def once(kind, name, line):
    """Show a flavour line the first time a card, place or credential comes up this season."""
    if not line or (kind, name) in SEEN or PLAY["auto"]:
        return
    SEEN.add((kind, name))
    say("   ~ " + line)


def apply_deck_tuning(data, diff="thick"):
    """Gandor's v0.2 tuning, measured in his sim with the deck on: draw 7, gambles at two-thirds, costs grow
    per tier, $130 a Bankroll point, Polymath needs Bankroll 85, Corner Office allowed to week 23."""
    TUNE.update({"bankdiv": 130, "foodt": 0.25, "creep": 75})
    data["meta"]["hand_size"] = 7
    for c in data["starter_deck"]:
        if c.get("type") == "reckless":
            c["cash"] = int(c["cash"] * 2 / 3)
    data["win_conditions"]["polymath"]["min_bankroll"] = 85
    data["win_conditions"]["corner_office"]["max_week"] = 23
    # GRL-09 (Gandor 12-17 12:12, measured at 500 seasons): the Corner Office gates were what stopped Sloane.
    data["win_conditions"]["corner_office"]["bankroll"] = 80
    data["win_conditions"]["corner_office"]["min_joy"] = 82
    # The bots' rules from the GRL-09 ruling (Coro's ai v3, ruled at 10:40, plus the 12:12 housing rule), built in:
    TUNE["shark_house"] = 0.8                       # the clout shark at tier 5+ moves up a home at 0.8x the next rent
    TUNE["diff"] = diff
    if diff in ("thick", "master"):
        TUNE["reserve"] = 1.8                       # keep 1.8x the reserve before paying extra loan principal


def landed(p, space):
    say("")
    if space.get("kind") == "stay_in":
        say(f" You stay in at {space['name']}. Nothing here touches you this week.")
        return
    say(f" You land on {space['name']}.")
    once("place", space["name"], vline("places", space["name"]))


def money(v):
    return "-$" + format(-v, ",.0f") if v < 0 else "$" + format(v, ",.0f")

def article(name):
    """'a Tailored Suit', 'an Espresso Rig', and no article for plurals ('Noise-Canceling Cans')."""
    last = name.split()[-1]
    if last.endswith("s") and not last.endswith("ss"):
        return name
    low = name.lower()
    vowel = low[:1] in "aeiou" and not low.startswith(("use", "uni", "eu", "one", "u-"))
    vowel = vowel or low.startswith(("hour", "honest", "heir"))
    return ("an " if vowel else "a ") + name

TIER_WORD = {1: "Tier 1", 2: "Tier 2", 3: "Tier 3", 4: "Tier 4", 5: "Tier 5", 6: "Tier 6"}
HOUSE = ["the Southside Walk-Up", "a Midtown Studio", "a Northgate Condo", "a Harborline Loft"]
HOUSE_NAME = ["Southside Walk-Up", "Midtown Studio", "Northgate Condo", "Harborline Loft"]

def say(t=""):
    print(t)

ask = input

def snap(p, data, prices, deeds_by_id):
    m = p.meters(data, prices, deeds_by_id)
    return {"tier": p.tier, "house": p.housing_idx, "loft": p.loft_owned, "bank": p.bankruptcies,
            "evict": p.evicted_count, "partner": getattr(p, "partner", False), "kids": getattr(p, "kids", 0),
            "pets": getattr(p, "pets", 0), "gear": set(p.gear.keys()), "deeds": len(p.deeds),
            "tracks": len(p.completed_tracks), "burnout_lost": p.burnout_lost, "m": m, "cash": p.cash,
            "bh": p.count_burnout_hangry()}

QUIP = {
    "crash": "Flash crash! Somewhere in Midtown a man is explaining to his cat that it's 'only on paper'.",
    "dip": "Markets dipped. Analysts blame the weather, the moon, and a guy named Gary.",
    "calm": "A quiet week on the Exchange. Even the ticker looks bored.",
    "bull": "Bull run! Everyone at QuickCup is suddenly an investor.",
    "boom": "MARKET SINGULARITY. CloudBox is up so much it has started a podcast.",
}

def ticker_open(week, data):
    PLAY["week"] = week
    if PLAY["auto"]:
        return
    act = next((a for a in data["meta"]["acts"] if a["weeks"][0] <= week <= a["weeks"][1]), None)
    say("")
    say("=" * 66)
    say(f" CROSSTOWN TICKER  |  Week {week} of {data['meta']['max_weeks']}" + (f"  |  Act {act['act']}: {act['name']}" if act else ""))
    say("=" * 66)
    _tow = (data["meta"].get("rules_060") or {}).get("tier_open_week") or {}
    _gate = next((t for t in ("5", "6") if int(_tow.get(t, 0) or 0) == week), None)
    if _gate:                          # 0.7.8: Roz names the week the gate really opens in this season length
        _op = (((VOICE.get("ingame_060") or {}).get("promotion_gates") or {}).get("open") or {})
        _ol = _op.get(_gate)
        if _ol:
            _words = {1: "One", 2: "Two", 3: "Three", 4: "Four", 5: "Five", 6: "Six"}
            say(" ROZ  " + _ol.format(week=week, act_word=_words.get(int(act["act"]) if act else 0, str(act["act"]) if act else "")))
    if act and week == act["weeks"][0]:
        op = vline("acts", str(act["act"]), "open")
        if op:
            say(" Roz: " + op)

def human_pick(p, candidates, hours, hours_spent, max_spendable, data, prices, deeds_by_id, shift_pay):
    m = p.meters(data, prices, deeds_by_id)
    base_left = max(0, hours - hours_spent)
    ot_left = max(0, max_spendable - max(hours, hours_spent))
    say("")
    say(f" YOU  {TIER_WORD[p.tier]} {p.path['titles'][p.tier-1]}  |  Cash {money(p.cash)}  |  Bankroll {m['bankroll']}  Clout {m['clout']}  Credentials {m['credentials']}  Joy {m['joy']}")
    bh = p.count_burnout_hangry()
    if bh:
        say(f" Your deck holds {bh} Burnout/Hangry card{'s' if bh > 1 else ''}: each costs 5 Joy until a Rest card clears it.")
    if HEART:
        say(HEART.hud())
    if DECK:
        say(DECK.hud(p, data))
    live = {c[1] for c in candidates}
    def lab(i, c):
        n = c.get("name", c.get("type", "?"))
        if c.get("type") == "clutter":
            return "[" + n + (": dead card]" if i not in live else ": clutter, playable]")
        if c.get("type") == "move" and DECK:
            return "(" + n + ": a movement card, played before your spin)"
        if c.get("type") == "rival" and c.get("aim") == "counter":
            return "(" + n + ": a reaction, held until someone aims at you)"
        return n if i in live else "(" + n + ": played or can't play now)"
    hand = ", ".join(lab(i, c) for i, c in enumerate(p.hand))
    if HEART:
        note = HEART.blocked_note()
        if note:
            hand += "\n" + note
    say(f" Hand: {hand}")
    say(f" Hours left: {base_left}  (+{ot_left} overtime; every 2 overtime hours shuffles a Burnout into your deck)")
    menu = build_pick_menu(p, candidates, hours, hours_spent, max_spendable, data, prices, deeds_by_id, shift_pay)
    set_menu(menu)
    opts = [(o["cli_text"], o["candidate"]) for o in menu["options"] if o["candidate"] is not None]
    for i, (txt, _) in enumerate(opts, 1):
        say(f"   {i}. {txt}")
    desk_keys = {}
    if DESK is not None:
        import grindline_desk as _gdk
        for dk, letter in (("shop", "s"), ("insurance", "i"), ("stocks", "x"), ("night", "l")):
            o = next((d for d in menu.get("desk", []) if d["key"] == dk), None)
            if o and not o.get("disabled"):
                desk_keys[letter] = dk
                say(f"   {letter}. {o['label']} ({o['hours']}h; {o['note']})")
    if PROPERTY is not None:
        _po = PROPERTY.options(p)
        say(f"   p. Property ({_po['note']})")
    if LOTTERY is not None:
        say(f"   w. Weekly Draw tickets (0h; {LOTTERY.price()} dollars each, pot {LOTTERY.pot_now():,})")
    say("   e. End the week")
    try:
        while True:
            try:
                a = ask(" Play which? ").strip().lower()
            except EOFError:
                return None
            if a in desk_keys:
                return _gdk.desk_pick(desk_keys[a])
            if a == "p" and PROPERTY is not None:
                return (0.0, -1, "desk", {"desk": "property", "name": "Property", "type": "desk"}, 0, 0)
            if a == "w" and LOTTERY is not None:
                return (0.0, -1, "desk", {"desk": "lottery", "name": "Weekly Draw", "type": "desk"}, 0, 0)
            if a == "" and PLAY.get("text_front") and opts and base_left > 0:
                # 0.7.8 (hand-play): a stray Enter ended whole weeks; in the text game only e ends the week early
                say(f" You still have {base_left} hours and {len(opts)} card{'s' if len(opts) != 1 else ''} to play. Type e to end the week, or a number.")
                continue
            if a in ("e", "end", ""):
                return None
            if a in ("q", "quit"):
                say("You clock out of Crosstown. Goodbye."); sys.exit(0)
            if a.isdigit() and 1 <= int(a) <= len(opts):
                pick = opts[int(a) - 1][1]
                nm = p.hand[pick[1]].get('name', pick[2]) if pick[1] >= 0 else pick[3].get("name", pick[2])
                PLAY["log"].append((None, f"played {nm}"))
                if pick[2] == "study":
                    once("cred", pick[3].get("name"), vline("credentials", pick[3].get("name", "")))
                elif pick[1] >= 0:
                    once("card", nm, vline("cards", nm))
                return pick
            say(" Type a number, or e to end the week.")
    finally:
        set_menu(None)

def interview_roll(p, rng, bonus, next_t):
    extra = HEART.interview_bonus() if (HEART and getattr(p, "human", False)) else 0
    if SHOP and getattr(p, "human", False):
        extra += SHOP.interview_bonus(p)
    r = _interview_roll(p, rng, bonus + extra, next_t)
    if extra and r not in (1, 20):
        r = max(2, min(19, r + extra))
    if getattr(p, "human", False) and PLAY["on"] and not PLAY["auto"]:
        ok = r == 20 or (r != 1 and r + bonus >= next_t["interview_dc"])
        line = vfmt("interview", "pass" if ok else "fail", title=p.path["titles"][p.tier])
        if line:
            say(" " + line)
    return r

def _interview_roll(p, rng, bonus, next_t):
    if getattr(p, "human", False) and PLAY["on"] and not PLAY["auto"] and PLAY["dice"] == "own":
        say(f"\n INTERVIEW for {p.path['titles'][p.tier]}: roll your d20 (you add +{bonus}; you need {next_t['interview_dc']}).")
        set_menu({
            "id": "interview_roll",
            "title": f"Interview: {p.path['titles'][p.tier]}",
            "subtitle": f"Roll your d20 (+{bonus} bonus vs DC {next_t['interview_dc']}).",
            "input_mode": "number",
            "input_range": [1, 20],
            "options": [{
                "key": str(k),
                "label": f"Rolled {k}",
                "cost": "",
                "effect": f"Total {k + bonus} vs DC {next_t['interview_dc']} ({'Pass' if (k == 20 or (k != 1 and k + bonus >= next_t['interview_dc'])) else 'Fail'})",
                "button_label": str(k),
                "disabled": False,
                "disabled_reason": None,
            } for k in range(1, 21)],
        })
        try:
            while True:
                try:
                    a = ask(" Your roll (1-20): ").strip()
                except EOFError:
                    break
                if a.isdigit() and 1 <= int(a) <= 20:
                    return int(a)
        finally:
            set_menu(None)
    r = rng.randint(1, 20)
    if getattr(p, "human", False) and PLAY["on"] and not PLAY["auto"]:
        say(f"\n INTERVIEW for {p.path['titles'][p.tier]}: rolled {r} +{bonus} vs {next_t['interview_dc']}.")
    return r

def sunday_gear(players):
    """0.7.8 (GEM-196): starter gear that pays out every Sunday, for the text game and 3D alike
    (Noise-Canceling Earbuds: +1 Joy every Sunday, as its card says)."""
    for p in players:
        sj = int((getattr(p, "starter_gear_item", None) or {}).get("sunday_joy_bonus", 0) or 0)
        if sj:
            p.bonus_joy = min(25, int(p.bonus_joy) + sj)


def news_for(p, old, new, week):
    human = getattr(p, "human", False)
    who = "You" if human else p.name.split()[0]
    out = []
    if new["tier"] > old["tier"]:
        title = p.path['titles'][new['tier']-1]
        out.append(vfmt("news", "promoted", who=who, title=title, default=f"{who} got promoted to {title}."))
        if not human and vline("rivals", p.name, "promoted"):
            out.append("  " + vline("rivals", p.name, "promoted"))
    if new["loft"] and not old["loft"]:
        out.append(vfmt("news", "loft", who=who, default=f"{who} bought out a Harborline Loft. The neighbors are already jealous."))
    elif new["house"] > old["house"]:
        out.append(vfmt("news", "moved", who=who, house=HOUSE[new['house']], default=f"{who} moved into {HOUSE[new['house']]}."))
        if human:
            hl = vline("housing", HOUSE_NAME[new["house"]])
            if hl:
                out.append("  " + hl)
    if new["bank"] > old["bank"]:
        out.append(vfmt("news", "bankrupt", who=who, default=f"{who} went bankrupt and " + ("are" if who == "You" else "is") + " couch-surfing."))
        if not human and vline("rivals", p.name, "fallen"):
            out.append("  " + vline("rivals", p.name, "fallen"))
    if new["partner"] and not old["partner"]:
        out.append(vfmt("news", "partner", who=who, default=f"{who} moved in with a partner. Rent: halved. Dishes: doubled."))
    if new["kids"] > old["kids"]:
        out.append(vfmt("news", "kid", who=who, default=f"{who} had a kid. Sleep: cancelled."))
    if new["pets"] > old["pets"]:
        out.append(vfmt("news", "pet", who=who, default=f"{who} adopted a rescue pet."))
    if new["burnout_lost"] and not old["burnout_lost"]:
        out.append(vfmt("news", "burnout", who=who, default=f"{who} burned out completely and checked into the Crosstown Clinic."))
        if not human and vline("rivals", p.name, "fallen"):
            out.append("  " + vline("rivals", p.name, "fallen"))
    for g in sorted(new["gear"] - old["gear"]):
        gn = PLAY.get('gear_names', {}).get(g, g)
        out.append(vfmt("news", "gear", who=who, gear=article(gn), default=f"{who} bought {article(gn)}."))
        if human and p.gear.get(g, {}).get("bargain") and vline("flaws", gn):      # flaw lines are for bargain gear
            out.append("  (" + vline("flaws", gn) + ")")
    if getattr(p, "human", False) and new.get("bh", 0) > old.get("bh", 0):
        d = new["bh"] - old["bh"]
        out.append(f"You picked up {d} Burnout/Hangry card{'s' if d > 1 else ''} this week (-{5 * d} Joy until you rest).")
    if new["deeds"] > old["deeds"]:
        out.append(vfmt("news", "deed", who=who, default=f"{who} bought a district deed. Landlord era."))
    if new["tracks"] > old["tracks"]:
        out.append(vfmt("news", "credential", who=who, default=f"{who} finished a credential track."))
    return out

def ticker_close(week, players, data, prices, deeds_by_id, market_swing):
    news = []
    for p in players:
        old = PLAY["snap"].get(id(p))
        if not old:
            continue
        new = snap(p, data, prices, deeds_by_id)
        lines = news_for(p, old, new, week)
        if getattr(p, "human", False):
            for l in lines:
                if not l.startswith("  "):
                    PLAY["log"].append((week, l))
        news += lines
    if PLAY["auto"]:
        return
    q = "crash" if market_swing <= 1 else "dip" if market_swing <= 3 else "calm" if market_swing <= 9 else "bull" if market_swing <= 11 else "boom"
    say("")
    say(" -- Sunday night on the Ticker --")
    say(" " + vline("ticker_host", "sign_on", default="This is the Crosstown Ticker."))
    for e in PLAY["events"]:
        say(" " + (vline("events", e.get("name", "?")) or f"This week: {e.get('name', '?')}."))
    say(" " + (vline("market", q) or QUIP[q]))
    for l in news:
        say((" " if l.startswith("  ") else " * ") + l)
    me = PLAY["me"]
    for r in players:
        if r is not me and not r.burnout_lost and me is not None and r.pos == me.pos:
            bump = vline("rivals", r.name, "street_bump")
            if bump:
                say(" " + bump)
            break
    if HEART:
        for l in HEART.ticker:
            say(" ~ " + l)
    if SHOP:
        for l in SHOP.ticker:
            say(" $ " + l)
        SHOP.ticker = []
    if DECK:
        for l in DECK.ticker:
            say(" ! " + l)
        DECK.ticker = []
        sp = data['board_spaces'][DECK.vance]['name']
        say(" " + (DECK.vl("salesman", "where_is_he", space=sp) or f"{DECK.sname} was last seen near {sp}."))
    say(f" {'':14}{'Tier':>5}{'Bank':>6}{'Clout':>6}{'Cred':>6}{'Joy':>6}{'Cash':>9}")
    for p in players:
        m = p.meters(data, prices, deeds_by_id)
        nm = "You" if getattr(p, "human", False) else p.name
        say(f" {nm:14}{p.tier:>5}{m['bankroll']:>6}{m['clout']:>6}{m['credentials']:>6}{m['joy']:>6}{p.cash:>9,.0f}")
    if G076 is not None:
        try:
            import grindline076 as _g076m
            _rt = (G076.text.get("race_strip") or {})
            _rows = _g076m.race_rows(players, data, prices, deeds_by_id, week, market_swing, text=_rt)
            say(" " + _rt.get("header_closest", "Closest to the Finish") + ": " + " · ".join(
                f"{r['seat']} {r['label']} {r['pct']}%" + (f" ({r['badge']})" if r.get("badge") else "") for r in _rows))
            if G076.roles is not None and PLAY.get("me") is not None:
                say(" " + G076.role_line(PLAY["me"], week))
        except Exception as _rx:
            say(f" (race strip unavailable: {_rx})")
    act = next((a for a in data["meta"]["acts"] if a["weeks"][1] == week), None)
    if act and vline("acts", str(act["act"]), "close"):
        say(" Roz: " + vline("acts", str(act["act"]), "close"))
    say(" " + vline("ticker_host", "sign_off", default=""))
    if not PLAY["auto"]:
        try:
            input(" (Enter for next week) ")
        except EOFError:
            pass

def herald(result):
    me = PLAY["me"]
    say("")
    say("=" * 66)
    say(" THE CROSSTOWN HERALD  |  A Life, Reviewed")
    say("=" * 66)
    op = vline("herald", "openings")
    if op:
        say(" " + op)
    title = me.path["titles"][me.tier - 1]
    say(f" You arrived in Crosstown with ${350 + PLAY['start_bonus']:,} and a {me.path['name']} badge.")
    weeks = [(w, t) for (w, t) in PLAY["log"] if w is not None and "Burnout/Hangry" not in t]
    if HEART:
        weeks = sorted(weeks + [(w, t) for (w, t) in HEART.life if w], key=lambda x: x[0])
    if SHOP:
        weeks = sorted(weeks + [(w, t) for (w, t) in SHOP.log if w], key=lambda x: x[0])
    if DECK:
        weeks = sorted(weeks + [(w, t) for (w, t) in DECK.log if w], key=lambda x: x[0])
    if weeks:
        for w, t in weeks:
            say(f"  Week {w:>2}: {t}")
    else:
        say("  " + vline("herald_result", "quiet", default="It was a quiet life, the kind nobody writes headlines about."))
    w = PLAY["win"]
    how = (VOICE.get("win_names") or {}).get(w[1], str(w[1])) if w else ""
    if w and w[0] == "You":
        line = ((VOICE.get("herald_result") or {}).get("win") or {}).get(w[1])
        say(" " + (line.format(week=w[2]) if line else f"And in week {w[2]}, you WON: {w[1]}. Crosstown will be talking about it for at least a week."))
    elif w:
        say(" " + vfmt("herald_result", "lost", week=w[2], winner=w[0], how=how, title=title,
                       default=f"But in week {w[2]}, {w[0]} took it with {w[1]}. You finished as {title}. There's always next season."))
    elif vline("herald_result", "none"):
        say(" " + vfmt("herald_result", "none", title=title))
    else:
        say(f" Week 24 came and went with nobody on top. You're still on the clock, as {title}.")
    if w and w[0] != "You":
        won = vline("rivals", w[0], "won")
        if won:
            say(" " + won)
    if HEART:
        nw = me.net_worth(PLAY["prices"], PLAY["deeds_by_id"]) if PLAY.get("prices") else me.cash
        HEART.ending(nw)
    w = PLAY.get("win")
    cl = vline("herald", "closings_win" if (w and w[0] == "You") else ("closings_lose" if w else "closings")) or vline("herald", "closings")
    if cl:
        say(" " + cl)
    say("=" * 66)

def main():
    import argparse
    ap = argparse.ArgumentParser(description="GRINDLINE: one human seat vs Tanner, Sloane and Devon")
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--layers", default="all")
    ap.add_argument("--path", default=None)
    ap.add_argument("--difficulty", choices=["story", "thick", "master"], default=None)
    ap.add_argument("--dice", choices=["own", "system"], default=None)
    ap.add_argument("--auto", action="store_true", help="autopilot your seat (for testing)")
    ap.add_argument("--data", default=None)
    ap.add_argument("--no-heart", action="store_true", help="play without the Heart layer (dream, people, promises)")
    ap.add_argument("--no-shop", action="store_true", help="play without the shops (GRL-05)")
    ap.add_argument("--no-property", action="store_true", help="0.7.5: no property lots")
    ap.add_argument("--no-lottery", action="store_true", help="0.7.11: no Weekly Draw")
    ap.add_argument("--iron-grind", action="store_true", help="0.7.11: Master only; the Burnout Clinic ends your season")
    ap.add_argument("--no-travellers", action="store_true", help="0.7.10: no Postman, Clown, Tax Collector, Bandit or Ice Cream Man")
    ap.add_argument("--no-role-decks", action="store_true", help="0.7.6: no role decks or Experience")
    ap.add_argument("--no-squares", action="store_true", help="0.7.3: squares only run their pre-0.7.3 rules (no landing events, no bump)")
    ap.add_argument("--classic-deck", action="store_true", help="play with the old 14-card deck, no packs, rival cards or Barnaby Quill (GRL-07 off)")
    ap.add_argument("--no-news", action="store_true", help="play without the Crosstown Herald (no weekly headlines)")
    ap.add_argument("--legacy-053", action="store_true", help="0.5.3 rules: no news and no GEM-20 tier gates, clout decay or cat Joy (GEM-09 Heart fixes stay on)")
    ap.add_argument("--legacy-061", action="store_true", help="0.6.1 rules: 138-card deck and no 0.6.2 idle-pay/insurance/4-card pack changes")
    ap.add_argument("--season-mode", choices=["standard", "extended", "endless"], default="standard", help="season length mode (24w standard, 36w extended, or endless)")
    ap.add_argument("--mode", default=None, help="0.7.4 season from grindline_modes.json: standard_36, extended_48, endless, classic_24")
    ap.add_argument("--expansions", default="", help="0.7.4 expansions to include, comma separated (e.g. nightmarket)")
    ap.add_argument("--players", type=int, default=None, help="number of local human players (1-4) for hot-seat multiplayer")
    ap.add_argument("--multiplayer", action="store_true", help="open welcome flow with hot-seat multiplayer selected")
    a = ap.parse_args()
    PLAY["text_front"] = not a.auto
    if a.mode is None and not any(x.startswith("--season-mode") for x in sys.argv[1:]) \
            and not (a.legacy_053 or a.legacy_061):
        import grindline_modes            # 0.7.8: the text game starts the same season as 3D (36 weeks), not the old 24
        a.mode = grindline_modes.default_id()
    data = load_data(a.data)
    layers = parse_layers(a.layers)
    PLAY["on"] = True
    PLAY["auto"] = a.auto
    PLAY["gear_names"] = {g["id"]: g["name"] for g in data["gear"]}
    global HEART, VOICE, VRNG, SHOP, DECK, NEWS, SYS062, DESK, SQUARES, PROPERTY, TRAVELLERS, LOTTERY, BRINK_ON
    here = os.path.dirname(os.path.abspath(__file__))
    try:
        with open(os.path.join(here, "grindline_voice.json"), encoding="utf-8") as f:
            VOICE = json.load(f)
    except OSError:
        VOICE = {}
    W = VOICE.get("welcome") or {}
    if W.get("roz") and not a.auto:
        for l in W["roz"]:
            say(l)
    else:
        hand_w = "five" if a.classic_deck else "seven"
        say(f"Welcome to Crosstown. Forty hours a week, {hand_w} cards in your hand, and three rivals who want your job.")
    paths = list(data["paths"].keys())
    path = a.path
    if not path and not a.auto:
        for i, k in enumerate(paths, 1):
            say(f"  {i}. {(W.get('path_pitch') or {}).get(k) or data['paths'][k]['name']}")
        c = input("Pick your career path (number): ").strip()
        path = paths[int(c) - 1] if c.isdigit() and 1 <= int(c) <= len(paths) else "corporate"
    PLAY["path"] = path or "corporate"
    diff = a.difficulty
    if not diff and not a.auto:
        if W.get("difficulty"):
            for i, k in enumerate(["story", "thick", "master"], 1):
                say(f"  {i}. {W['difficulty'][k]}")
            c = input("How hard? (1, 2 or 3): ").strip()
        else:
            c = input("How hard? 1 story-heavy, 2 in the thick of it, 3 master: ").strip()
        diff = {"1": "story", "3": "master"}.get(c, "thick")
    diff = diff or "thick"          # --auto with no --difficulty is thick everywhere (Doc 12-17 12:40: the GRL-09 rules saw None)
    _fam076 = False
    if not (a.legacy_053 or a.legacy_061) and getattr(a, "expansions", ""):
        import grindline_expansions as _gx076
        _fam076 = "family_table" in _gx076.parse(a.expansions)
        if _fam076:
            diff = "story"          # 0.7.6 Family Table plays at Story pace (Clock GEM-185)
    PLAY["start_bonus"] = {"story": 400, "thick": 0, "master": -200}[diff]     # 0.7.7: master -200 (Clock GEM-182)
    # 0.7.1 GEM-153: Ask "How many players at this computer?" right after difficulty
    hotseat_sess = None
    if (a.players is not None and a.players >= 2) or (not a.auto):
        import grindline_hotseat as _hs
        _hs_seed = a.seed if a.seed is not None else random.randrange(1, 10**6)
        if a.auto and a.players and a.players >= 2:
            _humans = [{"name": f"Player {i+1}", "color": _hs.PLAYER_COLORS[i]["id"], "path": PLAY["path"]} for i in range(min(4, a.players))]
            hotseat_sess = _hs.HotSeatSession(humans=_humans, fill_ai=(a.players < 4), difficulty=diff, dice_mode="system", seed=_hs_seed)
        elif not a.auto:
            hotseat_sess = _hs.prompt_cli_hotseat_setup(diff, _hs_seed, default_players=a.players, default_multiplayer=a.multiplayer, say=say, ask=input)
    if hotseat_sess is not None:
        if a.auto:
            while not hotseat_sess.finished:
                if hotseat_sess.handoff_active:
                    hotseat_sess.confirm_ready()
                hotseat_sess.play_turn_step()
                hotseat_sess.end_turn()
            ws = hotseat_sess.winner_screen()
            say(f"HOT-SEAT WINNER: {ws['winner']}")
            return
        while not hotseat_sess.finished:
            hc = hotseat_sess.handoff_card()
            if hc:
                say(f"\n=== {hc['prompt']} ({hc['color'].title()}) ===")
                input(f"  [{hc['button']}] Press Enter when ready: ")
                hotseat_sess.confirm_ready()
            step = hotseat_sess.play_turn_step()
            say(f"  Week {hotseat_sess.week} | {step['seat']} rolled {step['roll']} -> space {step['pos']} | Tier {step['tier']} | ${step['cash']:,}")
            hotseat_sess.end_turn()
        ws = hotseat_sess.winner_screen()
        say(f"\n=== SEASON WINNER: {ws['winner']} ===")
        for nm, hl in ws["headlines"]:
            say(f"  - {hl}")
        return
    dice = a.dice
    if not dice and not a.auto:
        if W.get("dice"):
            say(W["dice"])
        c = input("Roll your own dice for interviews (y), or let the game roll (n)? ").strip().lower()
        dice = "own" if c.startswith("y") else "system"
    PLAY["dice"] = dice or "system"
    seed = a.seed if a.seed is not None else random.randrange(1, 10**6)
    VRNG = random.Random(seed * 31 + 7)
    if not a.no_heart and os.path.exists(os.path.join(here, "grindline_heart.json")):
        import grindline_heart
        HEART = grindline_heart.Heart(grindline_heart.load(), seed, diff or "thick", say=say, ask=input, auto=a.auto)
    if not getattr(a, "no_shop", False) and os.path.exists(os.path.join(here, "grindline_shop.json")):
        import grindline_shop
        with open(os.path.join(here, "grindline_shop.json"), encoding="utf-8") as f:
            SHOP = grindline_shop.Shop(json.load(f), seed, say=say, ask=input, auto=a.auto, use_062=not (a.legacy_053 or a.legacy_061))
    if not a.classic_deck and os.path.exists(os.path.join(here, "grindline_deck.json")):
        import grindline_deck
        with open(os.path.join(here, "grindline_deck.json"), encoding="utf-8") as f:
            DECK = grindline_deck.Deck(json.load(f), data, seed, say=say, ask=input, auto=a.auto, use_062=not (a.legacy_053 or a.legacy_061))
        apply_deck_tuning(data, diff)
    try:
        with open(os.path.join(here, "grindline_voice_hd.json"), encoding="utf-8") as f:
            VHD = json.load(f)
    except OSError:
        VHD = {}
    if HEART:
        HEART.V = VHD
    if DECK:
        DECK.V = VHD
    sname = DECK.sname.split()[0] if DECK else "Barnaby"
    say(f"(Season seed {seed}. " + ("You buy your own gear, home and stocks at the City Desk; you play the cards"
        if not (a.legacy_053 or a.legacy_061) else "Gear, housing and stocks are on autopilot for now; you play the cards") + (", shop when you land on a store" if SHOP else "") + (f", open packs, aim at rivals, chase {sname}" if DECK else "") + (", keep your promises and chase your dream.)" if HEART else ".)"))
    apply_060_rules(data, on=not a.legacy_053)
    import grindline_news
    NEWS = grindline_news.NewsEngine(grindline_news.load_herald(here), None, seed,
                                     enabled=not (a.no_news or a.legacy_053), say=say, ask=input, auto=a.auto)
    if NEWS.enabled:
        _hi = ((VOICE.get("ingame_060") or {}).get("herald_intro") or {}).get("lines")
        if _hi and not a.auto:
            for _hl in _hi:
                say(" " + _hl)
        else:
            say("(The Crosstown Herald lands every Monday. Counters for its bad news are on sale at the four shops.)")
    import grindline_062_systems
    SYS062 = grindline_062_systems.Systems062(seed=seed, enabled=not (a.legacy_053 or a.legacy_061), season_mode=a.season_mode, say=say, ask=input, auto=a.auto)
    if SYS062 is not None and SYS062.enabled and not a.auto:
        import grindline_desk
        DESK = grindline_desk.Desk(data, sys062=SYS062, shop=SHOP, say=say, ask=input)
    SQUARES = None
    global SHORTCUT_RULE, SC_RNG
    SHORTCUT_RULE = None if (a.legacy_053 or a.legacy_061) else _GB.shortcut_rule(here)
    SC_RNG = random.Random(seed * 733 + 5)
    _XDOCS075 = []
    if a.legacy_053 or a.legacy_061:
        _GB.set_board(_GB.Board())          # 0.7.5: legacy rules keep the classic 28-square road
    if getattr(a, "expansions", "") and not (a.legacy_053 or a.legacy_061):
        import grindline_expansions as _gx075
        _XDOCS075 = _GB.use_expansions(here, _gx075.parse(a.expansions))   # 0.7.5: expansion squares join the road
    if not (a.legacy_053 or a.legacy_061 or getattr(a, "no_squares", False)):
        import grindline_squares
        _sq_doc = grindline_squares.load(here)
        if _sq_doc and _XDOCS075:
            _sq_doc = _GB.merge_squares(_sq_doc, _XDOCS075)   # 0.7.5: squares added by ticked expansions
        if _sq_doc:
            SQUARES = grindline_squares.Squares(_sq_doc, seed, say=say, ask=input, auto=a.auto,
                                                difficulty=diff, desk=DESK)
    PROPERTY = None
    if not (a.legacy_053 or a.legacy_061 or getattr(a, "no_property", False)):
        import grindline_property
        _pr_doc = grindline_property.load(here)
        if _pr_doc and _XDOCS075:
            _pr_doc = grindline_property.merge_expansions(_pr_doc, _XDOCS075)
        if _pr_doc:
            PROPERTY = grindline_property.Property(_pr_doc, seed, say=say, ask=input, auto=a.auto, difficulty=diff)
    TRAVELLERS = None
    if not (a.legacy_053 or a.legacy_061 or getattr(a, "no_travellers", False)):
        import grindline_travellers
        _tv_doc = grindline_travellers.load(here)
        if _tv_doc:
            TRAVELLERS = grindline_travellers.Travellers(_tv_doc, seed, say=say, ask=input, auto=a.auto, difficulty=diff)   # 0.7.10
    LOTTERY = None
    if not (a.legacy_053 or a.legacy_061 or getattr(a, "no_lottery", False)):
        import grindline_lottery
        _lt_doc = grindline_lottery.load(here)
        if _lt_doc:
            LOTTERY = grindline_lottery.Lottery(_lt_doc, seed, say=say, ask=input, auto=a.auto)   # 0.7.11
    if getattr(a, "mode", None) and not (a.legacy_053 or a.legacy_061):
        import grindline_modes
        grindline_modes.apply_mode(sys.modules[__name__], data, a.mode)
    elif a.season_mode in grindline_062_systems.SEASON_MODES and not (a.legacy_053 or a.legacy_061):
        _sm = grindline_062_systems.SEASON_MODES[a.season_mode]
        data["meta"]["max_weeks"] = _sm["max_weeks"]
        TUNE["bankdiv"] = _sm["bankdiv"]
        data["win_conditions"]["market_singularity"]["net_worth"] = _sm["singularity_nw"]
        data["win_conditions"]["corner_office"]["max_week"] = _sm["corner_office_max_week"]
        if data["meta"].get("rules_060"):
            data["meta"]["rules_060"]["tier_open_week"] = dict(_sm["tier_open_week"])
    if getattr(a, "expansions", "") and not (a.legacy_053 or a.legacy_061):
        import grindline_expansions
        globals()["EXPANSIONS"] = grindline_expansions.start(grindline_expansions.parse(a.expansions), here=here, seed=seed,
                                                             desk=DESK, squares=SQUARES, say=say, ask=input, auto=a.auto)
    global G076
    import grindline076
    G076 = grindline076.install(sys.modules[__name__], data=data, here=here, seed=seed, diff=diff, auto=a.auto,
                                say=say, ask=input, legacy=(a.legacy_053 or a.legacy_061), family=_fam076,
                                roles=not (a.classic_deck or getattr(a, "no_role_decks", False)))
    if G076 is not None:
        G076.iron_grind = bool(getattr(a, "iron_grind", False)) and diff == "master"   # 0.7.11: opt-in hard Clinic
    BRINK_ON = not (a.legacy_053 or a.legacy_061)
    res = run_season(data, layers, random.Random(seed))
    herald(res)

if __name__ == "__main__":
    main()


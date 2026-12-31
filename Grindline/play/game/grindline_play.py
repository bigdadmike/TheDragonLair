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
import re
import grindline_board as _GB  # 0.7.5 board: size and road order come from grindline_squares.json
import grindline_062_systems  # used by run_season (Endless inflation for the Weekly Draw)
import grindline_cashbook083 as CASHBOOK  # 0.8.3: writes down what changes a person's cash, and why
import grindline_rulings0717 as RL  # 0.7.17 rules fixes; RL.on() is None under older rules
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
R17 = None       # 0.7.17: every rule new in this version (grindline_rules0717.py); None = 0.7.16 rules or older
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
    cash = CASHBOOK.Cash()                    # 0.8.3: a sum like before; for a person each change also goes in the book

    def __init__(self, cfg, data):
        self.name = cfg["name"]
        self.archetype = cfg["archetype"]
        self.cfg = cfg
        self.path_id = cfg["path"]
        self.path = data["paths"][self.path_id]
        self.reckless_card_bias = float(cfg.get("reckless_card_bias", 0.2))
        self.reckless = self.reckless_card_bias >= 1.0

        self.cash = 350.0 + (PLAY["start_bonus"] if (PLAY["on"] and (cfg.get("name") == "You" or cfg.get("person"))) else 0)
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
            nw += RL.on().loft_price() if RL.on() is not None else 8000.0     # 0.7.17: the Loft counts at its price
        if R17 is not None:
            nw += R17.net_worth(self)        # 0.7.17: the 401k and whatever else the new parts hold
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
        _rl = RL.on()
        h = data["housing"][self.housing_idx if _rl is None else _rl.rent_home(self)]   # 0.7.17: the dearest home of these 4 weeks
        rent = float(h["rent"])
        if _rl is not None:
            rent *= _rl.rent_mult(self)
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
        for sid in (self.subscriptions if RL.on() is None else sorted(RL.on().bill_subs(self))):
            for s in data["subscriptions"]:
                if s["id"] == sid:
                    tot += s["monthly"]
        return tot

    def weekly_food(self, data):
        if "mealkit" in self.subscriptions:
            return 90.0 * (1.0 if RL.on() is None else RL.on().food_mult(self))
        base = float(data["meta"]["weekly_food_cost"])
        if TUNE.get("foodt"):
            base = base * (1 + TUNE["foodt"] * (self.tier - 1))   # deck v0.2: food grows with the job
        if self.path_id == "hospitality":
            base = base * 0.5
        if G076 is not None:
            base += G076.food_delta(self)        # 0.7.7: Master adds $15 a week to your groceries (Clock GEM-182)
        if RL.on() is not None:
            base = round(base * RL.on().food_mult(self), 2)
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


def market_mood(swing=None):
    """0.7.16 r2: one plain word for the week on the exchange, from the same roll that moved the prices."""
    try:
        sw = int(PLAY.get("market_swing", 6) if swing is None else swing)
    except Exception:
        sw = 6
    if sw == 1:
        return "crash week"
    if sw in (2, 3):
        return "prices slipped"
    if sw in (10, 11):
        return "prices rallied"
    if sw == 12:
        return "boom week"
    return "a normal week"


def price_change(tk, prices=None):
    """0.7.16 r2: this week's change for one stock in dollars against last week's close (0 when unknown)."""
    try:
        now = float((prices or PLAY.get("prices") or {}).get(tk, 0))
        was = float((PLAY.get("prices_prev") or {}).get(tk, now))
        return now - was
    except Exception:
        return 0.0


def price_change_words(tk, prices=None):
    d = price_change(tk, prices)
    if d > 0.5:
        return f"up ${d:,.0f} this week"
    if d < -0.5:
        return f"down ${-d:,.0f} this week"
    return "no change this week"


def check_win(p, data, prices, deeds_by_id, week, market_swing, layers, include_legacy=False):
    m = p.meters(data, prices, deeds_by_id, include_legacy=include_legacy)
    wc = data["win_conditions"]
    tgt = wc["standard_target"]

    fm = wc.get("four_meter") or {}
    fm_clean = not fm.get("clean_required") or (p.count_burnout_hangry() <= fm.get("max_burnout_hangry", 0)
                                                and p.debt <= fm.get("max_debt", 0))
    if m["bankroll"] >= tgt and m["clout"] >= tgt and m["credentials"] >= tgt and m["joy"] >= tgt and fm_clean:
        return "Four-Meter Finish", m

    er = wc["early_retirement"]
    liquid_after_loft = p.cash + p.portfolio_value(prices)
    if R17 is not None and R17.get("market") is not None:
        liquid_after_loft += R17.get("market").net_worth(p)      # retiring is what the 401k is for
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
        held = sum(1 for t, q in p.portfolio.items() if q > 0)
        if m["net_worth"] >= ms["net_worth"] and market_swing >= 10 and held >= ms["min_tickers_held"]:
            return "Market Singularity", m

    return None, m


HOURS_BEFORE_0713 = 40           # only seasons with the 0.5.3 and 0.6.1 rules still use the old week; everybody else has 28 (grindline_overhaul0713.py)


class StopYear(Exception):
    """0.7.18: "End the Year Here", in the weeks after somebody has won."""


def finishing():
    """0.7.18, Finish My Season: {week, winner, ...} once the season is won and the player plays on, else None."""
    return PLAY.get("finishing") if PLAY.get("on") else None


def run_season(data, layers, rng):
    PLAY["finishing"] = None
    try:
        return _run_season(data, layers, rng)
    except StopYear:
        f = PLAY["finishing"]
        f["stopped"] = int(PLAY.get("week") or f["week"])
        ps = PLAY["players"]
        return {"winner": f["winner"], "win_cond": f["cond"], "win_week": f["week"],
                "end_meters": [p.meters(PLAY["data"], PLAY["prices"], PLAY["deeds_by_id"], include_legacy=True) for p in ps],
                "burnout_losses": sum(1 for p in ps if p.burnout_lost), "bankruptcies": sum(p.bankruptcies for p in ps)}


def _run_season(data, layers, rng):
    deeds_by_id = {d["id"]: d for d in data["deeds"]}
    gear_by_id = {g["id"]: g for g in data["gear"]}
    prices = {t: cfg["base"] for t, cfg in data["market"]["tickers"].items()}
    deed_owners = {}
    loft_sold_count = 0

    T81 = PLAY.get("table") if PLAY["on"] else None            # 0.8.1: two to four people at one computer (grindline_table081.py), else None
    seated = (lambda ps: ps) if T81 is None else T81.seated
    players = [RivalState(r, data) for r in (data["rivals"] if T81 is None else T81.rivals(data["rivals"]))]
    PLAY["players"] = list(players)
    PLAY["data"] = data
    PLAY["prices"] = prices
    PLAY["deeds_by_id"] = deeds_by_id
    PLAY["week"] = 1
    PLAY["week_events"] = {}
    PLAY["week_events_by_week"] = {}
    PLAY["instead"], PLAY["instead_me"] = {}, {}
    PLAY["play_history"] = {p.name: [] for p in players}
    PLAY["menu"] = None
    PLAY["last_roll"] = None
    if PLAY["on"]:
        tmpl = dict(data["rivals"][0]); tmpl.update({"name": "You", "archetype": "The Newcomer", "path": PLAY["path"], "ot_tolerance": 8, "risk_bias": "steady", "reckless_card_bias": 0.5, "family_bias": 0.5, "bargain_bias": 0.3, "deed_affinity": 1.0, "fast_track_w1": False})
        if HEART:
            tmpl["family_bias"] = 0.0       # the Heart's Sam and Robin are your partner and kid; no second set at the Crossroads
        if T81 is not None:
            for _q81 in T81.make(RivalState, tmpl, data):
                players.append(_q81)
                PLAY["play_history"][_q81.name] = []
            PLAY["players"] = list(players)
        else:
            me = RivalState(tmpl, data); me.human = me.person = True; players.append(me); PLAY["me"] = me
            PLAY["players"] = list(players)
            PLAY["play_history"][me.name] = []
        if HEART and T81 is None:
            me.partner, me.kids = True, 1
        PLAY["prices"], PLAY["deeds_by_id"] = prices, deeds_by_id
        if T81 is not None:
            T81.start(players, {"data": data, "prices": prices, "deeds_by_id": deeds_by_id, "deed_owners": deed_owners, "players": players},
                      {"data": data, "prices": prices, "deeds_by_id": deeds_by_id})
        elif HEART:
            HEART.ctx = {"data": data, "prices": prices, "deeds_by_id": deeds_by_id, "deed_owners": deed_owners, "players": players}
            HEART.intake(me)
        if SHOP and T81 is None:
            SHOP.ctx = {"data": data, "prices": prices, "deeds_by_id": deeds_by_id}
            SHOP.me = me
    if DECK:
        DECK.setup(players)
        DECK.ctx = {"data": data, "prices": prices, "deeds_by_id": deeds_by_id, "deed_owners": deed_owners}
        if T81 is not None:
            T81.bags(players)
    for p in players:
        rng.shuffle(p.deck)

    if R17 is not None:
        R17.start_season(seated(players), prices)
        if T81 is not None:
            T81.stories(players, prices)

    winner = None
    win_cond = None
    win_week = None
    BRINK.clear()
    PLAY["brink"] = {}
    PLAY["near_win_told"] = set()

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
            _res = LOTTERY.monday(week, seated(players), forced_special=_forced, infl=_infl)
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
            LOTTERY.bots_buy(seated(players), infl=_infl)
        if NEWS:
            NEWS.week_open(week)
            if R17 is not None and R17.get("paper") is not None:
                pass                                   # 0.8.0: the paper is printed after Monday's prices, below
            elif PLAY["on"] and not PLAY["auto"]:
                for l in NEWS.banner(week, PLAY.get("me")):
                    say(l)
            elif PLAY["on"] and NEWS.enabled and NEWS.active:
                say(f" HERALD wk{week}: {NEWS.active[-1]['item'].get('headline', '')}")
        PLAY["snap"] = {id(p): snap(p, data, prices, deeds_by_id) for p in players}
        if PLAY["on"]:
            ticker_open(week, data)
            # what the top bar counts this week's change from (PC-Ops 3). 0.9.1: before Monday's scenes pay, so it says the same as Sunday's paper
            _me80 = PLAY.get("me")
            PLAY["monday_cash"] = (week, float(_me80.cash)) if _me80 is not None else None
            if HEART and T81 is None:                  # at a table for more, everybody's own Monday comes with their own turn
                HEART.week_open(week, PLAY["me"], {"data": data, "prices": prices, "deeds_by_id": deeds_by_id, "deed_owners": deed_owners, "players": players})
            if SHOP and T81 is None:
                SHOP.week_open(week, PLAY["me"])
        if DECK and T81 is not None:
            T81.deck_monday(week, players)
        elif DECK:
            DECK.week_open(week)
        if SYS062 and SYS062.enabled:
            SYS062.week_open(week)
        if SQUARES is not None:
            SQUARES.week_open(week)
        if PROPERTY is not None:
            PROPERTY.week_open(week, seated(players))
        if TRAVELLERS is not None:
            TRAVELLERS.spaces = data.get("board_spaces")
            TRAVELLERS.week_open(week, seated(players))
        if G076 is not None:
            G076.week_open(week, seated(players))
        if globals().get("EXPANSIONS"):
            import grindline_expansions as _gx_wk
            _gx_wk.week_open(EXPANSIONS, week, seated(players))
        if R17 is not None:
            R17.week_open(week, seated(players))
        market_swing = 6
        # 0.7.16 r2 (Michael: "stock market stuff is not updated"): keep last week's prices and this week's mood where
        # every screen can read them, so the ticker, the exchange and the stat sheet all show the same change.
        PLAY["prices_prev"] = dict(prices)
        PLAY["boost_done"] = None
        if "market" in layers:
            is_singularity = (week == 22)
            if R17 is not None and R17.get("market") is not None:
                market_swing = R17.get("market").roll(rng, prices, week)     # 0.7.17: 8 stocks, each with its own temper
            else:
                market_swing = roll_market(rng, data, prices, is_boom_week=is_singularity)
        PLAY["market_swing"] = market_swing
        if NEWS:
            NEWS.week_open_effects(week, seated(players), prices, data, layers)
        if R17 is not None and "market" in layers:
            R17.after_prices(week, seated(players), prices)
        if NEWS and R17 is not None and R17.get("paper") is not None and PLAY["on"]:
            if not PLAY["auto"]:
                for l in NEWS.banner(week, PLAY.get("me")):
                    say(l)
            elif NEWS.enabled and NEWS.active:
                say(f" HERALD wk{week}: {NEWS.active[-1]['item'].get('headline', '')}")

        events_this_week = []
        PLAY["events"] = events_this_week
        if "crossroads" in layers and week in (1, 7, 13, 19):
            for p in seated(players):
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
                        RL.over(p, clout=3)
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
                events_this_week.append(rng.choice(pool) if RL.on() is None else RL.on().city_event(rng, pool))

        scores = []
        for p in players:
            m = p.meters(data, prices, deeds_by_id)
            avg_m = (m["bankroll"] + m["clout"] + m["credentials"] + m["joy"]) / 4.0
            scores.append((avg_m, p))
        scores.sort(key=lambda x: x[0], reverse=True)
        leader_score, leader = scores[0]
        spoiler_active = (leader_score >= 78.0)

        for p in players:
            if T81 is not None:
                if getattr(p, "person", False) and not p.burnout_lost:
                    T81.turn(p, week, data, {"data": data, "prices": prices, "deeds_by_id": deeds_by_id, "deed_owners": deed_owners, "players": players})
                else:
                    T81.stand()
            if p.burnout_lost:
                record_event(p, {"type": "quiet", "caption": f"{_short_seat_name(p)} is resting at the Crosstown Clinic."})
                continue
            if G076 is not None and G076.in_clinic(p, week):
                record_event(p, {"type": "quiet", "kind": "clinic_stay",
                                 "caption": f"{_short_seat_name(p)} is on a Clinic Stay this week (back soon)."})
                continue

            who = _short_seat_name(p)
            if SQUARES is not None and hasattr(SQUARES, "tell_bumped") and RL.on() is not None and RL.on().is_on("moved_told_first"):
                SQUARES.tell_bumped(p)              # 0.8.0 step 3 (Oracle, week 4): the top bar had moved, and the word came three windows later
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
            if RL.on() is not None and DECK:
                DECK.draw(p, RL.on().monday_draw(p))        # a lodger's gift from Sunday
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

            import grindline_overhaul0713 as _ov0713
            hours = (_ov0713.effective_regular_hours(p, _hand_overflow_h) if BRINK_ON else (HOURS_BEFORE_0713 + _hand_overflow_h))
            hours += data["housing"][p.housing_idx]["commute_save"]
            _tb = _ov0713.transport_bonus_hours(p)       # already inside effective_regular_hours
            if BRINK_ON:
                hours = min(_ov0713.regular_ceiling(p), hours)
            if getattr(p, "carry_hours", 0):
                hours += int(p.carry_hours)          # 0.7.3: hours won or lost on a square while bumped, off-turn
                p.carry_hours = 0
            for gid, gmeta in p.gear.items():
                if not gmeta["mortgaged"]:
                    g = gear_by_id[gid]
                    # 0.7.13 rules: transport is one slot, already counted (once) in effective_regular_hours
                    _slot = BRINK_ON and gid in _ov0713.TRANSPORT_BONUS
                    if g.get("bonus_hours") or (BRINK_ON and (g.get("flaw_hours") or g.get("flaw_cash"))):
                        if gmeta["bargain"] and p.path_id != "trades" and not p.ignore_flaws_unlocked \
                                and RL.roll(p, rng, 6, f"Bargain check: {g['name']}",
                                            "It was half price. Roll your d6: on a 1 it acts up this week.") == 1 \
                                and not (skills_of(p) is not None and skills_of(p).flaw_stopped(p, g["name"])):
                            if BRINK_ON and SYS062 is not None and SYS062.try_cover_claim(p, "shield", f"your {g['name']} acting up")[0]:
                                if not _slot:
                                    hours += g.get("bonus_hours", 0)      # Harborline Shield covers bargain gear flaws
                            else:
                                _fh80, _fc80 = g.get("flaw_hours", 0), g.get("flaw_cash", 0)
                                if skills_of(p) is not None and (_fh80 or _fc80):
                                    _fh80, _fc80 = skills_of(p).flaw_cut(p, _fh80, _fc80)
                                hours -= _fh80
                                p.cash -= _fc80
                                if _slot and g["bonus_hours"] == _ov0713.transport_bonus_hours(p):
                                    hours -= g["bonus_hours"]             # it stayed home this week: no bonus either
                        elif not _slot:
                            hours += g.get("bonus_hours", 0)

            if HEART and getattr(p, "human", False):
                hours += HEART.hours_mod(p, week)
            if SHOP and getattr(p, "human", False):
                hours += SHOP.hours_mod()
            if DECK:
                hours += DECK.hours_mod(p)
            if RL.on() is not None:
                hours += RL.on().hours(p)            # Fiber Gig-Net
            if R17 is not None and R17.get("story") is not None:
                hours += R17.get("story").hours(p)   # 0.7.18: the rivals signed with Dawnwick Hours too
            if seasons_on() is not None:
                hours += seasons_on().hours(p)       # 0.8.3: one rainy Monday in spring, and a rival's visit to the fair
            if council_on() is not None:
                hours += council_on().hours(p)       # 0.8.8: a rival that gathers Pull from door to door
            if coop_on() is not None:
                hours += coop_on().hours(p)          # 0.8.9: a rival that buys a share or carries crates
            if rail_on() is not None:
                hours += rail_on().hours(p)          # 0.9.0: a rival that gets a pass or takes a trip
            if climb_on() is not None:
                hours += climb_on().hours(p)         # 0.9.1: what a scene of the Climb took this week
            NX = NEWS.eff(p) if (NEWS and NEWS.enabled) else None
            if getattr(p, "human", False):
                PLAY["nx_human"] = NX            # 0.7.16 r2: so a card can show this week's true study gain
            if NX:
                hours += int(NX["hours"])
            _sk = skills_of(p)                       # 0.8.0: your skills, feats and ability, or None (a rival, an older season, or off)
            if _sk is not None:
                hours += _sk.monday_hours(p)
            if p.audit_locked:
                p.audit_locked = False
                if p.cash >= 600:
                    _cb80 = 300 if _sk is None else _sk.halved(p, _sk.fine(p, 300))
                    p.cash -= _cb80
                    tell(p, "The court bill", [f"You lost in Small Claims Court last week. The bill is ${_cb80:,.0f}."], menu_id="notice_r2")
                else:
                    _ad80 = (p.credentials // 10) + (_sk.dispute(p) if _sk is not None else 0)
                    _aw80 = " and People Reading" if _sk is not None and _sk.dispute(p) else ""
                    _ch80 = 8 if _sk is not None and _sk.has(p, "calm_under_fire") else 16
                    _r16 = RL.roll(p, rng, 20, "Back in court",
                                   f"Roll your d20. You add {_ad80} for your Credentials{_aw80}. 14 or more clears last week's bill. "
                                   f"Less costs you {_ch80} hours this week.")
                    roll = _r16 + _ad80
                    if roll < 14:
                        hours -= _ch80 if _sk is None else _sk.halved(p, 16)
                        tell(p, "Back in court", [f"You lost in Small Claims Court last week and could not pay the bill. You rolled {_r16} and "
                                                  f"added {_ad80} for Credentials{_aw80}; you needed 14. The hearing takes {_ch80} of your hours."],
                             menu_id="notice_r2")
                    else:
                        tell(p, "Back in court", [f"You rolled {_r16} and added {_ad80} for Credentials{_aw80}. That is 14 or more, so the "
                                                  "judge lets last week's bill go."], menu_id="notice_r2")

            _evq80 = list(events_this_week)
            while _evq80:
                ev = _evq80.pop(0)
                ek = ev["kind"]
                if ek == "curveball":
                    blocked = False
                    if R17 is not None and R17.get("market") is not None:
                        R17.get("market").event_hit(p, ev, week)
                    if SYS062 and SYS062.enabled:
                        _pk = SYS062.policy_for_event(ev)
                        if _pk:
                            blocked, _ = SYS062.try_cover_claim(p, _pk, label=ev.get("name", "curveball"))
                    if not blocked and ev.get("insurable") and "insurance" in p.subscriptions:
                        if (_sk is not None and _sk.claim_always_pays(p)) or RL.roll(p, rng, 6, "FinePrint Mutual", f"{ev.get('name')}: roll your d6. "
                                   "On a 1 the small print wins and FinePrint does not pay.") != 1:
                            blocked = True
                    if not blocked:
                        if ev.get("cash"):
                            p.cash += ev["cash"] if _sk is None else _sk.sudden_bill(p, ev["cash"], ev)
                        if ev.get("hours"):
                            if not (ev["id"] == "ev_strike" and "suv" in p.gear) and not (ev["id"] == "ev_flu" and p.path_id == "healthcare"):
                                hours += ev["hours"]
                        if ev.get("joy") and not (RL.on() is not None and RL.on().give(p, joy=ev["joy"])):
                            p.bonus_joy = max(-10, p.bonus_joy + ev["joy"])
                    record_event(p, {
                        "type": "event", "event_id": ev["id"], "name": ev["name"], "blocked": blocked,
                        "caption": f"{who} {'insured against' if blocked else 'hit'} {ev['name']}.",
                    })
                    if blocked:                   # after the event's own window (record_event opens it)
                        tell(p, "Your insurance paid", [f"{ev['name']}: you are covered, so it costs you nothing."], menu_id="notice_r2")
                    if ev.get("ticker_boost") and "market" in layers:
                        # 0.7.16 r2 (hand play, week 5): this ran once for every seat, so with four players "MDLP +25%"
                        # took MDLP from $192 to $515. It moves the price once a week now. A season saved before r2
                        # keeps the old rule (boost_per_seat), or its replay would not land on the saved numbers.
                        _bk = f"{ev.get('id')}:{week}"
                        if (R17 is None and PLAY.get("boost_per_seat")) or PLAY.get("boost_done") != _bk:
                            PLAY["boost_done"] = _bk
                            tk, pct = ev["ticker_boost"]
                            if R17 is not None and R17.get("market") is not None:
                                R17.get("market").news(tk, pct, prices, ev.get("name", ""))
                            else:
                                prices[tk] = round(prices[tk] * (1.0 + pct))
                elif ek == "windfall":
                    w_cash, _roll16 = 0, None
                    _mult80 = RL.on().windfall(ev) if RL.on() is not None else ev.get("spin_mult")
                    if ev.get("spin_mult"):
                        r1 = RL.roll(p, rng, 12, ev.get("name", "Windfall"), _story_first(ev) + f"Roll your d12. You get ${_mult80} for each point.")
                        if p.path_id in ("creator", "tech"):
                            r1 = max(r1, RL.roll(p, rng, 12, ev.get("name", "Windfall"),
                                                 f"Your job gives you a second try: you had {r1}. Roll again and keep the best."))
                        w_cash += r1 * _mult80
                        p.cash += w_cash
                        _roll16 = (r1, w_cash)
                    if ev.get("cash"):
                        add_c = ev["cash"] + ev.get("per_legacy", 0) * len(p.legacy_tiles)
                        p.cash += add_c
                        w_cash += add_c
                    if ev.get("clout"):
                        RL.over(p, clout=ev["clout"])
                        p.standing = min(30, p.standing + ev["clout"])
                    if ev.get("legacy") and "crossroads" in layers:
                        p.legacy_tiles.append(("cash", rng.randint(300, 900)))
                    record_event(p, {
                        "type": "event", "event_id": ev["id"], "name": ev["name"],
                        "caption": f"{who} got {ev['name']}" + (f" (+${w_cash:,.0f})" if w_cash else "") + ".",
                    })
                    if _roll16 and PLAY.get("dice") != "own":                   # after the event's own window, whose button says "Roll for It"
                        tell(p, f"{ev['name']}: you rolled {_roll16[0]}", [f"{_roll16[0]} x ${_mult80} = ${_roll16[1]:,.0f} for you."],
                             menu_id="notice_r2")
                    elif ev.get("per_legacy") and w_cash:
                        _nl16 = len(p.legacy_tiles)
                        tell(p, ev["name"], [f"${ev['cash']:,.0f}" + (f", and ${ev['per_legacy']:,.0f} for each of your {_nl16} Legacy points" if _nl16 > 1 else
                                             (f", and ${ev['per_legacy']:,.0f} for your Legacy point" if _nl16 else "")) + f": ${w_cash:,.0f} for you."],
                             menu_id="notice_r2")
                elif ek == "rival" and spoiler_active and p is not leader and not (SHOP and SHOP.shielded(leader)):
                    if ev["id"] == "ev_claims":
                        _t0717 = "Roll your d20 and add {n} for your Credentials. The higher total wins ${s}."
                        _lk80 = skills_of(leader)
                        r_p = RL.roll(p, rng, 20, "Small Claims Court",
                                      _story_first(ev) + _t0717.format(n=p.credentials // 10, s=ev["stake"]) + (_sk.dispute_words(p) if _sk else "")) \
                            + p.credentials // 10 + (_sk.dispute(p) if _sk else 0)
                        r_l = RL.roll(leader, rng, 20, "Small Claims Court",
                                      f"{who} takes you to court. " + _t0717.format(n=leader.credentials // 10, s=ev["stake"]) + (_lk80.dispute_words(leader) if _lk80 else "")) \
                            + leader.credentials // 10 + (_lk80.dispute(leader) if _lk80 else 0)
                        _ln16 = _short_seat_name(leader)
                        if r_p > r_l:
                            amt = min(ev["stake"] if _lk80 is None else _lk80.halved(leader, ev["stake"]), max(0, leader.cash))
                            leader.cash -= amt
                            p.cash += amt
                            record_event(p, {"type": "event", "event_id": ev["id"], "name": ev["name"], "caption": f"{who} won ${amt:,.0f} from {_short_seat_name(leader)} in Small Claims."})
                            tell(p, "You won in court", [f"Your total was {r_p} and {_ln16}'s was {r_l}. {_ln16} pays you ${amt:,.0f}."], menu_id="notice_r2")
                            tell(leader, "You lost in court", [f"{who} took you to court. {who}'s total was {r_p} and yours was {r_l}. You pay ${amt:,.0f}."], menu_id="notice_r2")
                        else:
                            p.audit_locked = True
                            record_event(p, {"type": "event", "event_id": ev["id"], "name": ev["name"], "caption": f"{who} lost Small Claims against {_short_seat_name(leader)}."})
                            tell(p, "You lost in court", [f"Your total was {r_p} and {_ln16}'s was {r_l}. The court will send its bill next week."], menu_id="notice_r2")
                            tell(leader, "You won in court", [f"{who} took you to court. {who}'s total was {r_p} and yours was {r_l}. You pay nothing."], menu_id="notice_r2")
                    elif ev["id"] == "ev_hr":
                        _lk80 = skills_of(leader)
                        r_p = RL.roll(p, rng, 20, "HR Mediation", _story_first(ev) + f"Roll your d20 and add {p.tier * 2} for your job.{_sk.dispute_words(p) if _sk else ''} "
                                      f"Beat {_short_seat_name(leader)} and they lose {ev['clout_hit']} Clout.") + p.tier * 2 + (_sk.dispute(p) if _sk else 0)
                        r_l = RL.roll(leader, rng, 20, "HR Mediation", f"{who} filed a complaint about you. Roll your d20 and add "
                                      f"{leader.tier * 2} for your job.{_lk80.dispute_words(leader) if _lk80 else ''} Lose and it costs {ev['clout_hit']} Clout.") \
                            + leader.tier * 2 + (_lk80.dispute(leader) if _lk80 else 0)
                        if r_p > r_l:
                            _hit80 = ev["clout_hit"] if _lk80 is None else _lk80.halved(leader, ev["clout_hit"])
                            if _lk80 is not None and _lk80.clout_safe(leader, _hit80):
                                _hit80 = 0
                            leader.standing = max(0, leader.standing - _hit80)
                            leader.add_clutter("burnout")
                            record_event(p, {"type": "event", "event_id": ev["id"], "name": ev["name"], "caption": f"{who} dragged {_short_seat_name(leader)} to HR Mediation (-{ev['clout_hit']} Clout)."})
                            tell(p, "HR sided with you", [f"Your total was {r_p} and {_short_seat_name(leader)}'s was {r_l}. {_short_seat_name(leader)} loses "
                                                          f"{ev['clout_hit']} Clout and takes a Burnout card."], menu_id="notice_r2")
                            tell(leader, "HR sided against you", [f"{who} filed a complaint. {who}'s total was {r_p} and yours was {r_l}. You lose "
                                                                  f"{_hit80} Clout and take a Burnout card."], menu_id="notice_r2")
                        else:
                            record_event(p, {"type": "event", "event_id": ev["id"], "name": ev["name"], "caption": f"{who} went to HR Mediation with {_short_seat_name(leader)}. HR took no side.", "unsaved16": True})
                            tell(p, "HR took no side", [f"Your total was {r_p} and {_short_seat_name(leader)}'s was {r_l}. Nothing changes."], menu_id="notice_r2")
                            tell(leader, "HR took no side", [f"{who} filed a complaint about you. {who}'s total was {r_p} and yours was {r_l}. Nothing changes."], menu_id="notice_r2")
                elif ek == "rival" and RL.on() is not None and RL.on().is_on("another_event"):
                    # 0.8.0 (Gandor 12-22 11:35): nobody to face, so the week brings you something else. One draw a week, the same for everybody.
                    _in80 = PLAY.setdefault("instead", {})
                    _k80 = (week, ev["id"])
                    if _k80 not in _in80:
                        _in80[_k80] = RL.on().stand_in(rng, [e for e in data["events"] if e["kind"] != "rival" and (e["kind"] != "detour" or "detours" in layers)
                                                             and e["id"] not in [x["id"] for x in events_this_week]])
                    if getattr(p, "human", False):
                        PLAY.setdefault("instead_me", {})[_k80] = _in80[_k80]["name"]         # the paper names the one that came (Oracle, week 4)
                    tell(p, ev["name"], [("You are the one in front, so nobody is there to face you." if p is leader else
                                          "Nobody is far enough ahead yet to be worth the fight.") + " Something else comes up instead."], menu_id="notice_r2")
                    _evq80.insert(0, _in80[_k80])
                elif ek == "rival":
                    # r2: the window promised a $350 dispute and then nothing happened, with no word why
                    tell(p, ev["name"], ["You are the one in front, so nobody is there to face you. Nothing changes this week." if p is leader else
                                         "Nobody is far enough ahead yet to be worth the fight. Nothing changes this week."], menu_id="notice_r2")
                elif ek == "detour" and "detours" in layers:
                    if ev["id"] == "ev_train" and ("hatchback" in p.gear or "suv" in p.gear):
                        tell(p, ev["name"], ["You drove this week, so the wrong train left without you. Nothing changes."], menu_id="notice_r2")
                    else:
                        old_pos = p.pos
                        if "target_space" in ev:
                            p.pos = ev["target_space"]
                        elif "offset" in ev:
                            p.pos = _GB.BOARD.step(p.pos, ev["offset"])
                        if PROPERTY is not None and p.pos == 0 and old_pos != 0 and RL.on() is not None and RL.on().is_on("start_by_detour"):
                            PROPERTY.unlock(p)              # 0.8.0 step 3: "Mom Needs Help Moving" ends on START, and that is a landing too
                        hours += ev.get("hours", 0) if _sk is None else _sk.detour(p, ev.get("hours", 0))
                        if ev.get("joy") and not (RL.on() is not None and RL.on().give(p, joy=ev["joy"], low=-99)):
                            p.bonus_joy += ev["joy"]
                        if ev.get("clout"):
                            RL.over(p, clout=ev["clout"])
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
                if SQUARES is not None and hasattr(SQUARES, "tell_bumped"):
                    SQUARES.tell_bumped(p)          # 0.7.16: a rival moved your piece since your last turn: say so first
                _nb80 = _sk.nudge_before(p) if _sk is not None else 0            # Commuter: 1 or 2 squares more or fewer
                spin = _rolled80 = commute_roll(p, rng, data)
                if _sk is not None:
                    spin = max(1, spin + _nb80) if _nb80 else _sk.nudge(p, spin, _GB.BOARD.step, [s["name"] for s in data["board_spaces"]])
                if council_on() is not None and spin == _rolled80:
                    spin = council_on().nudge(p, spin, _GB.BOARD.step, [s["name"] for s in data["board_spaces"]])       # 0.8.8: the Transit Act
                if rail_on() is not None:
                    spin = rail_on().nudge(p, spin, _GB.BOARD.step, [s["name"] for s in data["board_spaces"]])          # 0.9.0: the Express Pass
                PLAY["last_roll"] = {"seat": p.name, "roll": spin, "from_sq": p.pos, "to_sq": _GB.BOARD.step(p.pos, spin)}
                record_event(p, {
                    "type": "roll",
                    "roll": spin,
                    "from_sq": p.pos,
                    "to_sq": _GB.BOARD.step(p.pos, spin),
                    "space": data["board_spaces"][_GB.BOARD.step(p.pos, spin)]["name"],
                    "source": PLAY["dice"] if (getattr(p, "human", False) and PLAY["on"] and not PLAY["auto"]) else "system",
                    "caption": f"{who} rolled {_rolled80}" + (f" and walked {spin}." if spin != _rolled80 else "."),
                    "rolled": _rolled80,
                })
                space, mv_h_delta = commute_move(p, spin, rng, data, layers, nx=NX)
                hours += mv_h_delta
                _built_note = ""

                if "detours" in layers:
                    if space.get("shortcut_to") is not None:
                        pass  # handled inside commute_move
                    elif space["kind"] == "sticky_trap" and SHOP and getattr(p, "human", False) and SHOP.use_skip():
                        if PLAY["on"] and not PLAY["auto"]:
                            say(f" You skip the {space['name']} line. Somebody else can stand in it.")
                    elif space["kind"] == "sticky_trap":
                        # 0.7.16 r2 (Dexter): these squares took hours or money that no window named ("-1h" on the
                        # screen, 7 hours gone). What the built-in rule did is now told in the square's own window.
                        if space["trap_id"] == "dmv":
                            if p.meters(data, prices, deeds_by_id)["clout"] < 50 and _sk is not None and _sk.escape(p, "dmv", "skip the long line"):
                                _built_note = "You found the short line, so you kept 6 hours."
                            elif p.meters(data, prices, deeds_by_id)["clout"] < 50:
                                hours -= 6
                                _built_note = "The queue cost 6 more hours. With 50 Clout or more you are waved through."
                            else:
                                _built_note = "Your name got you waved past the long line, so you kept 6 hours."
                        elif space["trap_id"] == "gridlock":
                            if _sk is not None and _sk.escape(p, "gridlock", "find a way around it"):
                                _built_note = "You knew a side street. No toll, and no hours lost."
                            elif p.cash >= 300:
                                p.cash -= 40
                                _built_note = "You paid the $40 toll to get out of the jam."
                            else:
                                _gh80 = 6 if _sk is None else _sk.gridlock(p, 6)
                                hours -= _gh80
                                _built_note = f"No $300 on hand for the toll lane, so you sat {_gh80} hours in traffic."

                if space["kind"] == "payday":
                    p.cash += 80 * p.tier
                    _built_note = f"And ${80 * p.tier:,} more for your Tier {p.tier} job."      # hand play: paid without a word
                    if _sk is not None:
                        _oj80 = _sk.payday(p)
                        _built_note += f" Odd Jobs: ${_oj80} more." if _oj80 else ""
                elif space["kind"] == "family" and "crossroads" in layers:
                    _fs80 = RL.on() is not None and RL.on().is_on("family_stop_asks")
                    if hours >= 4 and p.cash >= 75 and _fs80 and not family_stop_yes(p, space):
                        _built_note = "You walked on. No family stop this time."
                    elif hours >= 4 and p.cash >= 75:
                        hours -= 4
                        p.cash -= 75
                        _lost81 = ""
                        if RL.on() is not None and RL.on().is_on("bought_pays_nothing"):
                            _lost81 = RL.on().unfit(p, {"joy": 5})
                            p.bonus_joy = min(25, p.bonus_joy + 5)
                        elif not (_fs80 and RL.on().give(p, joy=5)):
                            p.bonus_joy = min(25, p.bonus_joy + 5)
                        p.legacy_tiles.append(("joy", rng.randint(4, 10)))
                        _built_note = "You stayed for the family stop: 4 hours and $75, and +5 Joy that lasts." + _lost81
                    else:
                        _built_note = "No family stop this time: it takes 4 hours and $75."
                elif space["kind"] == "audit":
                    p.cash += 110 * (1 + p.kids)
                    _built_note = f"The clerk finds a refund: +${110 * (1 + p.kids):,}."

                if "deeds" in layers and space.get("deed"):
                    owner = deed_owners.get(space["deed"])
                    if owner is not None and owner is not p and not owner.deeds[space["deed"]]["mortgaged"]:
                        fee = 25.0 * (DECK.toll(owner) if DECK else 1)
                        p.cash -= fee
                        owner.cash += fee
                        _dn16 = next((d.get("name") for d in data.get("deeds", []) if d.get("id") == space["deed"]), "the place on this square")
                        tell(p, "A visitor's fee", [f"{_dn16} belongs to {_short_seat_name(owner)}. You pay ${fee:,.0f} for stopping by."], menu_id="notice_r2")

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
                    if _built_note and not getattr(p, "human", False):
                        _built_note = _about_a_rival(_built_note, _short_seat_name(p))
                    _sq_ctx = {"week": week, "prices": prices, "deeds_by_id": deeds_by_id, "rem": hours,
                               "built_in": _built_note}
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
                    p.carry_now80 = 0
                    shortcut_after_landing(p, space, data)   # 0.7.5, Clock GEM-191: the square ran; now the ride is optional
                    hours += p.carry_now80                    # 0.8.0: Shortcut Runner
                if TRAVELLERS is not None and space.get("kind") != "stay_in":
                    hours += TRAVELLERS.land(p, p.pos, {"week": week, "prices": prices, "deeds_by_id": deeds_by_id}, players)   # 0.7.10
                if R17 is not None and space.get("kind") != "stay_in":
                    hours += R17.land(p, p.pos, {"week": week, "prices": prices, "deeds_by_id": deeds_by_id, "rem": hours})

            # LAYER 1: Survival & Rent Guardrail
            weeks_to_rent = (4 - (week % 4)) % 4
            m_fixed = p.monthly_fixed(data, loft_sold_count)
            w_food = p.weekly_food(data) + (seasons_on().food(p) if seasons_on() is not None else 0) + (council_on().food() if council_on() is not None else 0)
            if coop_on() is not None:
                w_food = coop_on().food(p, w_food)         # 0.8.9: a partner at Harborline Fresh Market
            if p.reckless:
                protected_reserve = (m_fixed * 0.25 if weeks_to_rent <= 1 else 0.0) + w_food
            else:
                protected_reserve = (m_fixed if weeks_to_rent <= 1 else m_fixed * 0.5) + w_food * 2

            # LAYER 3: Contrarian Stock Market Brain (gated by SYS062.should_auto_invest for human seat in 0.6.2)
            _mk17 = R17.get("market") if R17 is not None else None
            if "market" in layers and (not (SYS062 and SYS062.enabled) or SYS062.should_auto_invest(p)):
                trade_cost = 0 if (p.path_id == "finance" or "monitors" in p.gear or (NX and NX["free_trade"])) else 2
                did_trade = False
                for tk, qty in list(p.portfolio.items()):
                    if qty <= 0:
                        continue
                    base = data["market"]["tickers"][tk]["base"]
                    if prices[tk] >= base * (_mk17.m["rivals_sell_above"] if _mk17 is not None else 1.30) or (not p.reckless and p.cash < protected_reserve and prices[tk] >= base * 0.90):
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
                        if _mk17 is not None:
                            thresh = _mk17.m["rivals_buy_below_bold" if p.cfg["risk_bias"] == "speculative" else "rivals_buy_below"]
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
            if p.tier < 6 and tier_open(data, p.tier + 1, week) and not (getattr(p, "human", False) and not PLAY["auto"] and BRINK_ON):  # human_auto_promote_off_0713
                next_t = data["tiers"][p.tier]
                if p.credentials >= next_t["cred_floor"] and hours >= 4:
                    hours -= 4
                    promotion_interview(p, rng, data, NX)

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

            loft_price = next((int(h["buyout"]) for h in data["housing"] if h.get("buyout")), 8000)
            if not p.loft_owned and surplus >= loft_price and (gaps["joy"] >= 8 or p.cfg["risk_bias"] == "steady"):
                p.cash -= loft_price
                p.housing_idx = 3
                p.loft_owned = True
                loft_sold_count += 1
                surplus = p.cash - protected_reserve
                record_event(p, {"type": "buy", "category": "loft", "item_id": "loft", "item": "Harborline Loft", "price": loft_price, "caption": f"{who} bought Harborline Loft (-${loft_price:,})."})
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

            if _sk is not None and PLAY["auto"]:
                hours -= _sk.bot_turn(p, hours)          # an automatic player uses the once-a-week ability too

            # HAND-DRIVEN PLAY
            ot_cap = p.cfg["ot_tolerance"] if (p.reckless or p.clutter_ratio() <= 0.18) else 0
            if NX:
                ot_cap = max(0, ot_cap + int(NX["ot_delta"]))
                if NX["max_ot"] is not None:
                    ot_cap = min(ot_cap, int(NX["max_ot"]))
            if council_on() is not None and council_on().overtime_cap() is not None:
                ot_cap = min(ot_cap, int(council_on().overtime_cap()))         # 0.8.8: the Right to Unplug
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
            ot_cards = 0                 # Clock v2: cards (and desk jobs) that ran into Overtime this week
            ot_free = 2 if ("espresso" in p.gear and not p.gear["espresso"]["mortgaged"]) else 0
            if _sk is not None:
                ot_free += _sk.free_overtime(p)          # Night Owl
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
                    if card.get("type") == "clutter" or id(card) in used_card_ids or card.get("_played_week") == week:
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

                    elif ctype == "study" and not studied_this_week and p.credentials >= 100:
                        # 0.7.17: a full meter pays, so the card can be played: you help teach the class, no tuition
                        if RL.on() is not None and RL.on().pays_when_full() and getattr(p, "human", False):
                            for cred in sorted(data["credentials"], key=lambda c: -c["cred"] / float(c["hours"])):
                                c_h = max(4, cred["hours"] - study_disc)
                                if DECK:
                                    c_h, _ = DECK.study_mod(card, c_h, 0)
                                if _sk is not None:
                                    c_h = _sk.card_hours(p, "study", c_h, card=card)
                                if p.tier >= cred.get("min_tier", 1) and rem >= c_h:
                                    candidates.append((0.04, idx, "study", cred, c_h, 0))
                                    break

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
                            if _sk is not None:
                                c_h = _sk.card_hours(p, "study", c_h, card=card)
                            if NX and NX["tuition_mult"]:
                                tuition = round(tuition * NX["tuition_mult"])
                            if seasons_on() is not None:
                                tuition = seasons_on().tuition(p, tuition)
                            if council_on() is not None:
                                tuition = council_on().tuition(tuition)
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
                        if _sk is not None:
                            sh_h = _sk.card_hours(p, "shift", sh_h, card=card, spent=hours_spent, regular=hours)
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

                    elif ctype == "network" and (p.standing >= 30 or c_gap <= 0):
                        # 0.7.16 (GEM-613 item 14, Gandor's ruling 12-21 18:47): a Clout card can always be played.
                        # At maximum it adds nothing but counts as played, so the week's end takes nothing away.
                        # A live player may always play it; a rival plays one only while it still owes the week one.
                        ch = card.get("hours", 4)
                        if rem >= ch and (getattr(p, "human", False) or not played_clout):
                            candidates.append((0.05, idx, "network", card, ch, 0))

                    elif ctype == "network":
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

                    elif ctype == "rest" and (j_gap > 0 or p.count_clutter() > 0 or (
                            RL.on() is not None and RL.on().pays_when_full() and getattr(p, "human", False))):
                        ch = card.get("hours", 4)
                        if seasons_on() is not None:
                            ch = seasons_on().rest_hours(p, ch)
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
                    _law88 = council_on().free_overtime_cards() if council_on() is not None else 0
                    PLAY["overtime"] = {"cards": max(0, ot_cards - _law88), "free": ot_free, "off": no_ot_burnout_this_week}   # 0.7.17: for the signs
                    if _law88 > ot_cards:
                        PLAY["overtime"]["law"] = True               # 0.8.8: this one is covered by the Right to Unplug
                    set_menu(build_pick_menu(p, candidates, hours, hours_spent, max_spendable, data, prices, deeds_by_id, shift_pay, used_card_ids=used_card_ids, studied_this_week=studied_this_week))
                    try:
                        pick = human_pick(p, candidates, hours, hours_spent, max_spendable, data, prices, deeds_by_id, shift_pay)
                    finally:
                        set_menu(None)
                    if pick is None:
                        break
                    if R17 is not None and isinstance(pick, tuple) and len(pick) >= 4 and pick[2] == "desk" \
                            and isinstance(pick[3], dict):
                        _rh = R17.desk(p, pick[3].get("desk"), {"prices": prices, "week": week, "nx": NX, "players": players,
                                                                "rem": max_spendable - hours_spent, "data": data,
                                                                "deeds_by_id": deeds_by_id, "deed_owners": deed_owners,
                                                                "rem_regular": max(0, hours - hours_spent)})
                        if _rh is not None:                 # a window that belongs to a 0.7.17 part
                            hours_spent += _rh
                            if _rh > 0 and hours_spent > hours + ot_free:
                                ot_cards += 1
                            continue
                    if isinstance(pick, tuple) and len(pick) >= 4 and pick[2] == "desk" and PROPERTY is not None \
                            and isinstance(pick[3], dict) and pick[3].get("desk") == "property":
                        _ph = int(PROPERTY.manage(p, {"prices": prices, "week": week, "rem": max_spendable - hours_spent}) or 0)
                        hours_spent += _ph
                        if _ph > 0 and hours_spent > hours + ot_free:
                            ot_cards += 1
                        continue
                    if isinstance(pick, tuple) and len(pick) >= 4 and pick[2] == "desk" and LOTTERY is not None \
                            and isinstance(pick[3], dict) and pick[3].get("desk") == "lottery":
                        LOTTERY.offer(p, set_menu)
                        continue
                    if isinstance(pick, tuple) and len(pick) >= 4 and pick[2] == "desk" and DESK is not None:
                        # 0.7.3: Shop / Insurance / Stocks window; its hours are spent like a card's, then the hand reopens
                        _dk = (pick[3] or {}).get("desk") if isinstance(pick[3], dict) else None
                        _dh = int(DESK.run(p, _dk, {"prices": prices, "week": week, "nx": NX,
                                                    "rem": max_spendable - hours_spent,
                                                    "rem_regular": max(0, hours - hours_spent)}) or 0)
                        hours_spent += _dh
                        if _dh > 0 and hours_spent > hours + ot_free:
                            ot_cards += 1
                        shift_h = p.path["shift_hours"][p.tier - 1]       # a promotion, offer or pivot counts from today
                        shift_pay = p.path["shift_pay"][p.tier - 1]
                        if NX:
                            if NX["shift_hours"]:
                                shift_h = max(3, shift_h + int(NX["shift_hours"]))
                            shift_pay = shift_pay + int(NX["shift_pay"])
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
                _job18 = (p.tier, p.path_id)
                if c_idx >= 0:
                    used_card_ids.add(id(p.hand[c_idx]))
                    # 0.7.16 (GEM-613 item 12, Webz): the mark also rides on the card itself. id() alone is lost
                    # whenever the hand is copied (a save and resume, the browser copy), and the card then read
                    # "Not enough hours" instead of "Already played this week".
                    p.hand[c_idx]["_played_week"] = week
                _rl17 = RL.on()
                _rooms17 = {k: _rl17.room(p, k) for k in ("cred", "joy", "clout")} if _rl17 is not None and _rl17.pays_when_full() else None
                _study17 = 0
                if _sk is not None and c_idx >= 0:
                    _sk.card_hours_used(p, card_obj)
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
                        hours += payload["bonus_hours"] if BRINK_ON else 0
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
                    _study17 = payload["cred"] + study_bonus + (SHOP.study_extra() if SHOP and getattr(p, "human", False) else 0) + (int(NX["study_cred"]) if NX else 0)
                    p.credentials = min(100, p.credentials + _study17)
                    if _rl17 is not None and c_idx >= 0:
                        p.hand[c_idx]["_study17"] = _study17      # Lightning Twice copies a class too (it gave nothing for one)
                    tr = payload["track"]
                    p.track_counts[tr] = p.track_counts.get(tr, 0) + 1
                    if p.track_counts[tr] >= 2:
                        p.completed_tracks.add(tr)
                elif act == "shift":
                    pay = DECK.shift_pay(p, payload, shift_pay) if DECK else shift_pay
                    if p.path_id == "creator" and RL.roll(p, rng, 6, "Did it go viral?",
                                                          f"Roll your d6. On a 6 this shift pays double (${pay * 2:,}).") == 6:
                        # 0.7.16 r2 (hand play): the Creator path's double pay came with no word at all, so a card
                        # marked +$150 paid $300 and nothing said why.
                        tell(p, "Your shift went viral", [
                            f"A clip from this shift blew up. On the Creator path that doubles the pay: ${pay:,.0f} became ${pay * 2:,.0f}.",
                            "It happens on about one shift in six."], menu_id="notice_r2")
                        pay *= 2
                    p.cash += pay
                    if R17 is not None:
                        R17.shift_paid(p, pay, week)
                    p.standing = min(30, p.standing + 1)
                elif act == "hustle":
                    if payload.get("spend_remaining_hours"):
                        _reg_rem = max(payload.get("min_hours", 6), min(payload.get("max_hours", 16), max(0, hours - (hours_spent - cost_h))))
                        hours_spent = (hours_spent - cost_h) + _reg_rem
                        p.cash += _reg_rem * int(payload.get("cash_per_hour", 58)) + (NX["hustle_cash"] if NX else 0)
                    else:
                        p.cash += payload.get("cash", 140) + (NX["hustle_cash"] if NX else 0)
                elif act == "network":
                    _full_clout = p.standing >= 30
                    p.standing = min(30, p.standing + RL.clout_of(payload) + (int(NX["network_clout"]) if NX else 0))
                    if _full_clout and getattr(p, "human", False) and PLAY["on"] and not PLAY["auto"]:
                        say(" " + ((((VOICE.get("ingame_060") or {}).get("promotion_gates") or {}).get("clout_full"))
                                   or "You're already the name on everyone's lips. It still counts."))
                elif act == "reckless":
                    p.cash += payload.get("cash", 360)
                    hours_spent += 4
                    for _ in range(payload.get("burnout_cost", 1)):
                        p.add_clutter("burnout")
                elif act == "rest":
                    p.shred_clutter(payload.get("shred", 1) + (seasons_on().rest_clear(p) if seasons_on() is not None else 0)
                                    + (coop_on().rest_clear(p) if coop_on() is not None else 0))
                    p.rest_streak = min(5, p.rest_streak + 1)
                    if NX and NX["rest_joy"]:
                        p.bonus_joy = min(25, p.bonus_joy + int(NX["rest_joy"]))
                elif HEART and act in ("promise", "milestone"):
                    HEART.play(p, act, payload, week)
                elif SHOP and act == "item":
                    bh, nob = SHOP.play(p, payload, SHOP.ctx)
                    max_spendable += bh
                    hours += bh if BRINK_ON else 0          # card hours are Regular hours, not Overtime
                    no_ot_burnout_this_week = no_ot_burnout_this_week or nob
                elif DECK and act == "aim":
                    hours_spent -= DECK.play_aim(p, payload, DECK.ctx)
                elif DECK and act == "clutter":
                    DECK.play_clutter(p, payload)
                if DECK and act not in ("promise", "milestone", "item"):
                    # 0.7.18: a class card pays its own Clout and Joy too (the course was handed over, not the card)
                    _paid18 = card_obj if act == "study" and c_idx >= 0 and _rl17 is not None and _rl17.is_on("class_pays") else payload
                    bh, cap = DECK.after_play(p, act, _paid18, DECK.ctx)
                    max_spendable += bh
                    hours += bh if BRINK_ON else 0
                    if cap:
                        max_spendable = min(max_spendable, max(hours, hours_spent))
                if _rl17 is not None and c_idx >= 0 and act != "clutter":
                    if _rooms17 is not None:
                        _pts17 = _rl17.points_of(act, DECK.eff(p, card_obj) if DECK else card_obj, _study17, NX)
                        if act == "rest" and _rooms17["joy"] <= 0:
                            _pts17["joy"] += 3                  # what a rested week is worth on the Joy meter
                        _rl17.spill(p, _pts17, _rooms17)
                    _rl17.card_used(p, card_obj)
                if R17 is not None:
                    R17.card_played(p, act, card_obj, week)          # 0.7.17: what a keepsake does besides Clout and Joy
                if _rl17 is not None and _rl17.is_on("raise_now") and (p.tier, p.path_id) != _job18:
                    shift_h = p.path["shift_hours"][p.tier - 1]           # 0.7.18: the new job's pay and hours count from today
                    shift_pay = p.path["shift_pay"][p.tier - 1]
                    if NX:
                        if NX["shift_hours"]:
                            shift_h = max(3, shift_h + int(NX["shift_hours"]))
                        shift_pay = shift_pay + int(NX["shift_pay"])
                if SHOP and getattr(p, "human", False):
                    SHOP.after_any(p)
                if HEART and getattr(p, "human", False):
                    HEART.after_play(p, act, payload, week)

                actual_h = max(0, hours_spent - pre_spent)
                if actual_h > 0 and hours_spent > hours + ot_free:
                    ot_cards += 1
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
                if BRINK_ON:
                    burnouts = max(0, ot_cards - (council_on().free_overtime_cards() if council_on() is not None else 0))
                if NX and ot_used > 0:
                    burnouts += int(NX["extra_ot_burnout"])
                if BRINK_ON:
                    burnouts = min(burnouts, _ov0713.OT_BURNOUT_CAP_FAMILY if getattr(G076, "family", False)
                                   else _ov0713.OT_BURNOUT_CAP_NORMAL)
                PLAY["_ot_phase"] = True            # 0.7.4: starter earbuds can block the first overtime Burnout
                try:
                    for _ in range(burnouts):
                        p.add_clutter("burnout")
                finally:
                    PLAY["_ot_phase"] = False
            r060 = data["meta"].get("rules_060")
            if r060 and r060.get("clout_decay") and not played_clout and not (_sk is not None and _sk.no_decay(p, r060["clout_decay"])):
                was_floor = (p.standing == 0)
                p.standing = max(0, p.standing - r060["clout_decay"])     # GEM-20: no Network/Signature-Clout card this week
                if getattr(p, "human", False) and PLAY["on"] and not PLAY["auto"]:
                    _cs = (((VOICE.get("ingame_060") or {}).get("promotion_gates") or {}).get("clout_slip") or {})
                    if was_floor:
                        say(" " + (_cs.get("at_floor") or "No Network or Clout card this week. Your Clout is already at the floor, so there's nothing left to lose."))
                    else:
                        _csl = _cs.get("lines") or ["No Network or Clout card this week, and the city noticed. Clout -1."]
                        say(" " + _csl[week % len(_csl)])

            _bills16, _c16 = {}, p.cash               # r2: what Sunday took and gave, line by line (Week Closed shows it)
            if SYS062 and SYS062.enabled:
                _idle_cash, _prem16 = SYS062.apply_week_close_idle_and_upkeep(p, hours, hours_spent, week)
                _bills16["unused hours"], _bills16["insurance"] = float(_idle_cash or 0), -float(_prem16 or 0)
            _c16 = p.cash
            if R17 is not None:
                R17.sunday(p, week, {"prices": prices, "data": data, "deeds_by_id": deeds_by_id})     # payday: the 401k
                if climb_on() is not None:
                    _bills16["your food cart"] = float(climb_on().cart(p))
            _c16 = p.cash
            if PROPERTY is not None:
                PROPERTY.week_close(p, week, {"weekly_bills": p.monthly_fixed(data, loft_sold_count) / 4.0 + w_food})   # 0.7.5: tenants, upkeep, tax, repairs
            _bills16["property"] = p.cash - _c16
            if _sk is not None and p.cash >= _sk.food_shown(p, w_food):
                w_food = _sk.weekly_food_cost(p, w_food)
            if p.cash >= w_food:
                p.cash -= w_food
                _bills16["food"] = -w_food
            else:
                if not ("cans" in p.gear and not p.gear["cans"]["mortgaged"]) and p.path_id != "hospitality" and not (DECK and DECK.no_hangry(p)) \
                        and not (RL.on() is not None and RL.on().no_hangry(p)) and not (_sk is not None and _sk.check_meal_prepper(p)):
                    p.add_clutter("hangry")
                    if seasons_on() is not None and seasons_on().hangry(p):
                        p.bonus_joy = max(-10, int(p.bonus_joy) + seasons_on().hangry(p))

            if week % 4 == 0:
                _c16 = p.cash
                if "market" in layers:
                    for tk, qty in p.portfolio.items():
                        if qty > 0:
                            div = data["market"]["tickers"][tk]["dividend"] * p.dividend_boost
                            p.cash += qty * div
                    if _sk is not None:
                        _sk.dividends(p, p.cash - _c16)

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

                _bills16["dividends and shop income"] = p.cash - _c16
                _debt16 = min(p.debt, 100.0) if p.debt > 0 else 0.0
                rent_due = p.monthly_rent(data, loft_sold_count)
                other_due = p.monthly_fixed(data, loft_sold_count) - rent_due
                if DECK:
                    rent_due = max(0, rent_due + DECK.rent_delta(p))
                if NX and NX["rent"] and rent_due > 0:
                    rent_due += NX["rent"]
                total_due = rent_due + other_due

                if RL.on() is not None and p.cash < total_due and "market" in layers:
                    RL.on().cover_rent(p, total_due - p.cash, prices)      # 0.7.17: shares are sold before a rent is missed
                if coop_on() is not None and p.cash < total_due and coop_on().can_cover(p, total_due - p.cash):
                    coop_on().cover(p, total_due - p.cash)                 # 0.8.9: and Co-Op shares, when that is enough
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
                    if _sk is not None:
                        _sk.rent_paid(p, p.housing_idx)
                    _bills16["rent"], _bills16["debt"] = -rent_due, -_debt16
                    _fam16 = p.kids * 150.0 + p.pets * 50.0
                    _bills16["family"] = -_fam16
                    _subs80 = RL.on().big_sunday(p).get("memberships", 0) if RL.on() is not None else 0
                    _bills16["memberships"] = -float(_subs80)
                    _bills16["living costs that grow with your job"] = -(other_due - _debt16 - _fam16 - _subs80)
                    if p.debt > 0:
                        extra_pay = min(p.debt - 100.0, max(0.0, p.cash - protected_reserve * TUNE.get("reserve", 1.5))) if p.debt > 100 else 0.0
                        p.cash -= extra_pay
                        _bills16["debt"] -= extra_pay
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
                    if p.missed_rent_streak >= (2 if RL.on() is None else RL.on().rents_that_break(p)):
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
                if RL.on() is not None:
                    RL.on().rent_paid(p)

            p.sunday_bills16 = {k: int(round(v)) for k, v in _bills16.items() if abs(v) >= 0.5}
            if not any(ev.get("type") in ("card", "buy", "stock", "promo", "news", "bankrupt", "event") for ev in week_events(p)):
                record_event(p, {"type": "quiet", "caption": f"{who} kept their head down this week."})

        if T81 is not None:
            T81.stand()
            T81.turn_of = None
        sunday_gear(players)
        if R17 is not None:
            R17.week_close(week, seated(players))
        if globals().get("EXPANSIONS"):
            import grindline_expansions as _gx_wk
            _gx_wk.week_close(EXPANSIONS, week, seated(players))
        if TRAVELLERS is not None and hasattr(TRAVELLERS, 'week_close'): TRAVELLERS.week_close(players)               # 0.7.8 (GEM-196): starter earbuds' +1 Joy every Sunday
        _roll_fn = R17.get("market").peek_roll if (R17 is not None and R17.get("market") is not None) else roll_market
        if T81 is not None:
            T81.peeks(players, rng, data, prices, week, _roll_fn)
        elif DECK and DECK.peek_pending:
            DECK.do_peek(rng, data, prices, week, _roll_fn)
        if T81 is None and SHOP and SHOP.peek_pending:
            SHOP.do_peek(rng, data, prices, week, _roll_fn)
        if G076 is not None:
            G076.week_close(week, seated(players), {"data": data, "prices": prices, "deeds_by_id": deeds_by_id,
                                            "market_swing": market_swing})
        PLAY["market_swing"] = market_swing
        if T81 is not None:
            T81.sunday(week, players, lambda: ticker_close(week, players, data, prices, deeds_by_id, market_swing))
        elif HEART:
            HEART.week_close(week, PLAY["me"])
        if PLAY["on"] and T81 is None:
            if NEWS and NEWS.ticker and not PLAY["auto"]:
                for l in NEWS.ticker:
                    say(f" ROZ  {l}")
            ticker_close(week, players, data, prices, deeds_by_id, market_swing)
        if finishing():                          # 0.7.18: the season is won; this only looks whether you got there too
            R17.get("finish").sunday_check(week, prices, deeds_by_id, market_swing, layers)
            continue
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
        _brink17 = R17.get("brink") if R17 is not None and BRINK_ON else None
        if _brink17 is not None and T81 is not None:
            with T81.everyone():
                candidates = _brink17.sunday_wins(players, prices, deeds_by_id, week, market_swing, layers, candidates, _last_act,
                                                  RL.on().rival_must_wait if RL.on() is not None else (lambda p, w: 0))
        elif _brink17 is not None:               # 0.7.17: nobody wins without a week's warning (Gandor's rule)
            candidates = _brink17.sunday_wins(players, prices, deeds_by_id, week, market_swing, layers, candidates, _last_act,
                                              RL.on().rival_must_wait if RL.on() is not None else (lambda p, w: 0))
        _wait17 = {}                              # 0.7.17: on Story a rival has to wait longer than you
        if _brink17 is None and RL.on() is not None and candidates and BRINK_ON:
            _wait17 = {id(c[3]): RL.on().rival_must_wait(c[3], week) for c in candidates}
            if week >= _last_act:
                _ready17 = [c for c in candidates if not _wait17[id(c[3])]]
                if _ready17:
                    candidates = _ready17
        if _brink17 is None and candidates and BRINK_ON and (week < _last_act or all(_wait17.get(id(c[3])) for c in candidates)):
            _now = {id(c[3]) for c in candidates}
            for c in candidates:
                q, wc_b = c[3], c[4]
                if id(q) not in BRINK:
                    BRINK[id(q)] = (wc_b, week)
                    _line = (f"{_short_seat_name(q)} is On the Brink: {wc_b} is in reach. Hold it until week {max(_last_act, _wait17.get(id(q)) or 0)} "
                             f"and the season is theirs. Everyone else, it's a chase now.")
                    record_event(q, {"type": "event", "kind": "on_the_brink", "win": wc_b, "caption": _line})
                    if PLAY["on"] and not PLAY["auto"]:
                        say(" ROZ  " + _line)
                    if PLAY.get("me") is not None:          # r2 follow-up: this was only ever in the console
                        tell(PLAY["me"], ("You are" if q is PLAY["me"] else f"{_short_seat_name(q)} is") + " On the Brink",
                             [f"{wc_b} is in reach. " + (f"Hold it until week {_last_act} and you win the season." if q is PLAY["me"] else
                              f"If {_short_seat_name(q)} still has it in week {_last_act}, {_short_seat_name(q)} wins the season.")], menu_id="notice_r2")
            for k in [k for k in BRINK if k not in _now]:
                _q = next((x for x in players if id(x) == k), None)
                BRINK.pop(k, None)
                if _q is not None:
                    _line = f"{_short_seat_name(_q)} slipped off the Brink. The race is open again."
                    record_event(_q, {"type": "event", "kind": "off_the_brink", "caption": _line})
                    if PLAY["on"] and not PLAY["auto"]:
                        say(" ROZ  " + _line)
            PLAY["brink"] = {getattr(x, "name", "?"): BRINK[id(x)][0] for x in players if id(x) in BRINK}
            PLAY["brink_until"] = max([_last_act] + [int(v or 0) for v in _wait17.values()])
            if TRAVELLERS is not None:
                TRAVELLERS.brink = [x for x in players if id(x) in BRINK]
            candidates = []
        elif _brink17 is None and BRINK_ON and not candidates and BRINK:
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
            import grindline_overhaul0713 as _ov0713
            win_p, wc_hit = _ov0713.simultaneous_win_tie_break([(c[3], c[4]) for c in candidates], data, prices, deeds_by_id, BRINK,
                                                                     brink_first=RL.on() is not None and RL.on().is_on("first_on_the_brink_wins_ties"))
            winner = win_p.name
            PLAY["win"] = (win_p.name, wc_hit, week)
            PLAY["also_had"] = [(c[3].name, c[4]) for c in candidates if c[3] is not win_p]
            # r2: what the last page needs to say who won a tie, and why (the winner first)
            PLAY["tie"] = {"brink_first": RL.on() is not None and RL.on().is_on("first_on_the_brink_wins_ties"),
                           "rows": [(q.name, (BRINK.get(id(q)) or (0, 9999))[1], float(q.net_worth(prices, deeds_by_id)))
                                    for q in [win_p] + [c[3] for c in candidates if c[3] is not win_p]]}
            win_cond = wc_hit
            win_week = week
            _fin18 = R17.get("finish") if R17 is not None else None
            if _fin18 is not None and _fin18.offer(week, winner, win_cond, any(c[3] is PLAY.get("me") for c in candidates)):
                continue
            break
        if T81 is not None:
            with T81.everyone():
                _near_win_note_0716(players, data, prices, deeds_by_id, week, market_swing)
        else:
            _near_win_note_0716(players, data, prices, deeds_by_id, week, market_swing)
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
    eff = entry.get("effect_line", "")
    if eff and RL.on() is not None:                       # 0.7.17: cards that leave the deck say so
        eff = RL.on().leaves_line(card_id, RL.on().jackpot_line(card_id) or eff)
    return {"flavor": flavor, "effect_line": eff}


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
    if PLAY.get("table") is not None:
        PLAY["table"].heard(p, ev)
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
    if menu_dict is not None and PLAY.get("table") is not None:
        menu_dict = PLAY["table"].headed(menu_dict)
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


def _full_before(kind, n):
    """0.8.4 (Oracle, 12-23 00:10): a choice between two full meters was a choice between $50 and $20, and you learned it
    after choosing. What the button adds when some of these points won't fit: " (full: $50 instead)"."""
    rl, me = RL.on() if RL is not None else None, PLAY.get("me")
    if rl is None or me is None or not n or n < 0 or not rl.pays_when_full():
        return ""
    room = max(0, int(rl.room(me, kind)))
    if room >= n:
        return ""
    pay = money((n - room) * int(rl.m["full_meter_pays"]["dollars_a_point"]))
    return f" (full: {pay} instead)" if room == 0 else f" ({room} fit, and {pay})"


def _dilemma_effect_summary(eff):
    if not eff:
        return "No change"
    bits = []
    if eff.get("tier_up"):
        bits.append("+1 Tier")
    if eff.get("job_lost"):
        bits.append("you lose this job (-1 Tier, -6 Clout)")
    if eff.get("cash"):
        bits.append(money(eff["cash"]))
    if eff.get("debt"):
        bits.append(f"+${eff['debt']:,} debt")
    if eff.get("clout"):
        bits.append(f"{eff['clout']:+d} Clout" + _full_before("clout", eff["clout"]))
    if eff.get("joy"):
        bits.append(f"{eff['joy']:+d} Joy" + _full_before("joy", eff["joy"]))
    if eff.get("cred"):
        bits.append(f"{eff['cred']:+d} Cred" + _full_before("cred", eff["cred"]))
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


def _full_meter_line(p, act, card, payload):
    """0.7.17: what a card says when the meter it feeds is already full, or None."""
    rl = RL.on()
    d = int(rl.m["full_meter_pays"]["dollars_a_point"])
    if act == "study" and p.credentials >= 100:
        n = int((payload or {}).get("cred", 0)) + int((card or {}).get("cred", 0) or 0)
        tr = (payload or {}).get("track") if isinstance(payload, dict) else None
        k = p.track_counts.get(tr, 0) if tr else 2
        more = f". It is step {k + 1} of 2 on the {tr} study track" if tr and k < 2 else ""      # the Polymath needs three tracks
        return f"Credentials are full. You help teach the class: no fee, about +${n * d}{more}"
    if act == "rest" and rl.room(p, "joy") <= 0 and p.count_clutter() == 0:
        return f"Joy is full. A quiet evening pays +${(3 + int((card or {}).get('joy', 0) or 0)) * d}"
    if act == "network" and p.standing >= 30 and RL.clout_of(card):
        return rl.clout_line(p, RL.clout_of(card))
    return None


def _cand_cost_and_effect(p, act, card, payload, ch, cc, shift_pay):
    """0.8.0: the card's own words, plus what your skills and feats add to it."""
    cost_str, eff, display_h, txt = _cand_cost_and_effect_0718(p, act, card, payload, ch, cc, shift_pay)
    sk = skills_of(p)
    more = sk.card_words(p, act, card) if sk is not None else ""
    return (cost_str, f"{eff}, {more}", display_h, f"{txt}, {more}") if more else (cost_str, eff, display_h, txt)


def _cand_cost_and_effect_0718(p, act, card, payload, ch, cc, shift_pay):
    """Build structured (cost_str, effect_str, display_hours, text_str) for one candidate (0 RNG)."""
    display_h = ch + 4 if act == "reckless" else ch
    if RL.on() is not None and RL.on().pays_when_full() and act in ("study", "rest", "network"):      # 0.7.17: a full meter pays
        _full17 = _full_meter_line(p, act, card, payload)
        if _full17:
            return f"{display_h}h", _full17, display_h, f"{card.get('name', act.title())}: {display_h}h. {_full17}"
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
                _more18 = "".join(f", {int(card[k]):+d} {w}" for k, w in (("clout", "Clout"), ("joy", "Joy"))
                                  if card.get(k)) if RL.on() is not None and RL.on().is_on("class_pays") else ""
                return cost_str, f"+{study_gain_shown(p, payload)} Cred ({payload.get('track', '')}){_more18}", display_h, dlbl
            if act == "aim":
                return cost_str, "Aim at a rival", display_h, dlbl
            if act == "clutter":
                return cost_str, "Clear clutter", display_h, dlbl
            eff_txt = dlbl.split(": ", 1)[1] if ": " in dlbl else dlbl
            return cost_str, eff_txt, display_h, dlbl

    if act == "shift":
        return cost_str, f"+${shift_pay:,.0f}, +1 Clout", display_h, f"{name}: work a shift, {ch}h, +${shift_pay}"
    if act == "study":
        eff = f"+{study_gain_shown(p, payload)} Cred ({payload['track']})"
        return cost_str, eff, display_h, f"{name}: {payload['name']} ({payload['track']}), {ch}h, ${cc} tuition, +{study_gain_shown(p, payload)} Credentials"
    if act == "network":
        cl = RL.clout_of(card)
        if p.standing >= 30 and RL.on() is not None:
            _cl17 = RL.on().clout_line(p, cl)
            return cost_str, _cl17, display_h, f"{name}: {ch}h. {_cl17}"
        if p.standing >= 30:                         # 0.7.16: at maximum the card says what it will do
            return cost_str, "Clout is full: counts as played", display_h, f"{name}: {ch}h, Clout is full; it still counts as this week's Clout card"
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
    if (used_card_ids and id(card) in used_card_ids) or (
            card.get("_played_week") is not None and card.get("_played_week") == PLAY.get("week")):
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


def _line17(p, card, line, eff="", act=""):
    """0.7.17: the card's own words, with what is true today (plays left, a starting rare's pay, a full meter)."""
    rl = RL.on()
    if rl is None:
        return line
    if eff and act in ("study", "rest", "network") and rl.pays_when_full() and _full_meter_line(p, act, card, None):
        return eff
    return rl.card_line(p, card, line)


def build_pick_menu(p, candidates, hours, hours_spent, max_spendable, data, prices, deeds_by_id, shift_pay, used_card_ids=None, studied_this_week=False):
    """Build structured button/card options for human_pick and 3D card inspector (0 RNG)."""
    options = []
    hand_first_cand = {}
    special_cards = []
    for i, cand in enumerate(candidates, 1):
        _, idx, act, payload, ch, cc = cand
        card = p.hand[idx] if idx >= 0 else payload
        name = card.get("name", act.title()) if isinstance(card, dict) else act.title()
        ms_id = ""
        if act == "milestone" and isinstance(payload, dict) and isinstance(payload.get("ms"), dict):
            # 0.7.16 (GEM-613 item 13, Webz): the dream step carries its own name and id, as the played card does
            name = payload["ms"].get("name") or "Ambition Step"
            ms_id = f"ms_{payload['ms'].get('n', '')}"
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
            "card_id": ms_id or (card.get("id", "") if isinstance(card, dict) else ""),
            "flavor": info["flavor"],
            "effect_line": _line17(p, card, info["effect_line"] or eff_str, eff_str, act),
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
                "flavor": info["flavor"], "effect_line": _line17(p, c, info["effect_line"] or eff_str, eff_str, cand[2]),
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
                "flavor": info["flavor"], "effect_line": _line17(p, c, info["effect_line"] or c.get("text", "")),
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
                                  "rem": max_spendable - hours_spent}) if DESK is not None else [])
                + (R17.desk_options(p, {"rem": max_spendable - hours_spent, "rem_regular": max(0, hours - hours_spent)}) if R17 is not None else []),
        "property": (PROPERTY.options(p) if PROPERTY is not None else None),
    }


def study_gain_shown(p, payload):
    """0.7.16 r2 (Dexter: the hand said "+6 Cred" and the card gave +12): the Credentials a study card will really
    give this week: the course, plus the monitors, a shop item waiting for the next study, and the week's headline."""
    try:
        g = int((payload or {}).get("cred", 0) or 0)
        if DECK is not None and not (RL.on() is not None and RL.on().is_on("study_once")):
            # r2 hand play, traced in the running game: after the season adds the course's Credentials, the deck
            # layer's after_play() is handed the same course and adds its "cred" a second time (12 -> 18 -> 24 for a
            # +6 course). That is what the game does today, so that is what the card must say. Whether the double is
            # meant is a rules question for Gandor (0.7.17); the number shown follows the rule either way.
            g += int((payload or {}).get("cred", 0) or 0)
        if "monitors" in (getattr(p, "gear", None) or ()):
            g += 2
        if SHOP and getattr(p, "human", False):
            g += int(getattr(SHOP, "study", 0) or 0) + sum(SHOP._up(i).get("study_bonus", 0) for i in SHOP.upgrades)
        nx = PLAY.get("nx_human") if getattr(p, "human", False) else None
        if nx:
            g += int(nx["study_cred"] or 0)
        return max(0, min(g, 100 - int(getattr(p, "credentials", 0) or 0)))
    except Exception:
        return int((payload or {}).get("cred", 0) or 0)


def own_roll(p, rng, sides, title, subtitle, helps=None):
    """0.7.16 (GEM-385): a roll that belongs to the player (haggle d20, Prize Wheel d12, bump d6).
    With "I roll my own dice" the game asks for the number, as it does for the commute and the interview;
    otherwise it draws rng.randint(1, sides) exactly as before, so system dice and bots are unchanged."""
    sides = int(sides)
    human_live = bool(getattr(p, "human", False) and PLAY.get("on") and not PLAY.get("auto"))
    if human_live and PLAY.get("dice") == "own":
        set_menu({
            "id": "commute_roll" if sides == 6 else "interview_roll",
            "title": title, "subtitle": subtitle,
            "input_mode": "number", "input_range": [1, sides], "mode": "own", "plain_roll": True, "helps": helps,
            "options": [{"key": str(k), "label": f"Rolled {k}", "cost": "", "effect": "", "button_label": str(k),
                         "disabled": False, "disabled_reason": None} for k in range(1, sides + 1)],
        })
        try:
            while True:
                try:
                    a = ask(f" Your roll (1-{sides}): ").strip()
                except EOFError:
                    return rng.randint(1, sides)
                if a.isdigit() and 1 <= int(a) <= sides:
                    return int(a)
                say(f" Type a number from 1 to {sides}.")
        finally:
            set_menu(None)
    return rng.randint(1, sides)


def tell(p, title, lines, menu_id="notice_0716", button="Continue", own_lines=False, extra=None, over=False):
    """0.7.16 (GEM-385): something happened that the player must not miss (a rival bumped them, a roll they did
    not see). Live humans get a window with one Continue button; bots and the autopilot get nothing.
    0.7.16 r2: a notice added after the first 0.7.16 build uses menu_id="notice_r2". The save recorder neither
    stores nor replays the Continue press of that id, so a save made by the first 0.7.16 build still replays
    press for press (found in hand play: a new notice swallowed the next recorded answer and a card went unplayed)."""
    lines = [str(x).strip() for x in (lines or []) if str(x).strip()]
    _t81 = PLAY.get("table")                    # 0.8.1: news for the whole table shows once; news for somebody who isn't sitting waits for their turn
    if _t81 is not None and lines and not _t81.all and _t81.away(p):
        return _t81.post(p, title, lines)
    if not lines or not ((getattr(p, "human", False) or (_t81 is not None and _t81.all)) and PLAY.get("on") and not PLAY.get("auto")):
        return
    # 0.8.0 (Oracle): Joy over the top was paid in cash, and nobody said so. over=True: this window is about what just paid.
    # Anything else is told by a hint when your hand comes out (hand play: a court window spoke of Joy from the scene before).
    _over80 = RL.on().take_over()[1] if over and RL.on() is not None else ""
    if _over80:
        lines.append(_over80)
    set_menu({**(extra or {}), "id": menu_id, "title": title, "subtitle": " ".join(lines), "input_mode": "buttons",
              "story_lines": lines if own_lines else None,         # r2: each line on its own, for a window that lists things
              "options": [{"key": "", "label": button, "cost": "", "effect": "", "button_label": button,
                           "disabled": False, "disabled_reason": None}]})
    if PLAY.get("text_front"):                    # 0.8.9: the text edition asked for Enter and never said what had happened
        say("")
        say(f" {title.upper()}")
        for l in lines:
            say(f"  {l}")
    try:
        try:
            ask(" (Enter to go on) ")
        except EOFError:
            pass
    finally:
        set_menu(None)


def tell_promotion(p, old_tier, card=None, roll="", skipped=False):
    """0.7.18: the promotion as a big moment. Your new job, one line about it, what your shifts pay now, the card that comes with it."""
    global _PROMO_WORDS
    try:
        if _PROMO_WORDS is None:
            with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "grindline_windows0718.json"), encoding="utf-8") as f:
                _PROMO_WORDS = json.load(f)["promotion"]
        w, path = _PROMO_WORDS, p.path
        pid = str(path.get("id") or PLAY.get("path") or "")
        career = next((k for k, v in w["lines_by_career"].items() if p.role_title in v), pid)
        line = w["skipped_the_line"] if skipped else ((w["lines_by_career"].get(career) or {}).get(p.role_title) or {}).get("line", "")
        pay = w["what_changed"].format(new_pay=f"{path['shift_pay'][p.tier - 1]:,}", old_pay=f"{path['shift_pay'][old_tier - 1]:,}")
        if RL.on() is not None and TUNE.get("creep"):            # 0.8.0 step 3 (Oracle, week 8): the raise has a price, and nobody said so
            pay += f" Your living costs go from ${int(TUNE['creep'] * (old_tier - 1)):,} to ${int(TUNE['creep'] * (p.tier - 1)):,} every 4 weeks."
        new = w["new_card"].format(card=card["name"]) if card else ""
        tell(p, w["title"], [roll, f"You are {p.role_title} now, tier {p.tier}.", line, pay, new], menu_id="notice_r2", button=w["button"],
             extra={"promo": {"job": p.role_title, "tier": p.tier, "career": career, "line": line, "pay": pay, "card": new, "roll": roll}})
    except Exception as exc:
        print(f"[promotion window] {exc!r}")
        tell(p, f"Promoted: you are now {p.role_title}", [roll, f"Tier {p.tier}. Your shifts pay more from now on."], menu_id="notice_r2")
    if skills_of(p) is not None:
        skills_of(p).promoted(p)             # 0.8.0: a new job, and one new feat


_PROMO_WORDS = None


def _near_win_note_0716(players, data, prices, deeds_by_id, week, market_swing):
    """Hand play, a season lost in week 18: Tanner bought the Loft on the Sunday of week 17 and won the next one, and
    nothing on the screen had said that anyone was close. One notice per rival and way to win. It reads, never changes."""
    me = PLAY.get("me")
    _t81 = PLAY.get("table")
    if not (me is not None and (getattr(me, "human", False) or (_t81 is not None and _t81.all)) and PLAY.get("on") and not PLAY.get("auto")):
        return
    try:
        import grindline076 as _g076
        seen = PLAY.setdefault("near_win_told", set())
        for q in players:
            if (q is me and _t81 is None) or getattr(q, "burnout_lost", False):
                continue
            r = _g076.race(q, data, prices, deeds_by_id, week, market_swing)["paths"]
            for wid, v in r.items():
                gated = bool(v.get("badge")) and wid != "corner_office"
                loft = wid == "early_retirement" and getattr(q, "loft_owned", False)
                if v.get("closed") or gated or not (v["pct"] >= 95 or (loft and v["pct"] >= 80)) or (q.name, wid) in seen:
                    continue
                seen.add((q.name, wid))
                nm = _short_seat_name(q)
                tell(me, f"{nm} could win soon", [
                    (f"{nm} bought the Harborline Loft. " if loft else "") + f"{_g076.WIN_NAMES[wid]} is {min(99, v['pct'])}% done for {nm}, and the first "
                    f"to finish wins the season. The Goals button shows how close everyone is."], menu_id="notice_r2")
    except Exception:
        pass


def _story_first(ev):
    """0.8.0 (Oracle, own dice): the die was asked for before anybody said what had happened. The story comes first."""
    if PLAY.get("dice") != "own":
        return ""
    global _EV_WORDS
    if _EV_WORDS is None:
        try:
            with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "grindline_window_text.json"), encoding="utf-8") as f:
                _EV_WORDS = json.load(f)["events"]
        except Exception:
            _EV_WORDS = {}
    t = str((_EV_WORDS.get(ev.get("id")) or {}).get("caption") or "").strip()
    return t + " " if t else ""


_EV_WORDS = None


def _about_a_rival(note, name):
    """0.8.0 (Oracle): "Tanner landed on Gridlock Zone. You paid the $40 toll." Tanner paid it."""
    first = note.split(". ")[0].rstrip(".") + "."
    for a, b in (("You", name), ("you", name), ("Your", name + "'s"), ("your", "their")):
        first = re.sub(rf"\b{a}\b", b, first)
    return first


def skills_of(p):
    """0.8.0: the skills part when this seat has a build, else None (rivals, older seasons, legacy rules, switched off)."""
    s = R17.get("skills") if R17 is not None else None
    return s if s is not None and s.of(p) is not None else None


def family_stop_yes(p, space):
    """0.8.0 (Oracle, week 6): the family stop took 4 hours and $75 without a word. It asks now. Bots stop, as they did."""
    if not (getattr(p, "human", False) and PLAY["on"] and not PLAY["auto"]):
        return True
    import grindline_rulings0717 as _rl81
    _full = RL.on().room(p, "joy") <= 0
    set_menu({"id": "family_stop", "title": "A Family Stop", "input_mode": "buttons",
              "subtitle": f"{space['name']}. Stay a while? It takes 4 hours and $75, and gives +5 Joy that lasts" +
                          ((f". {_rl81.full_words(p, 'joy')}, so it would add nothing." if RL.on().is_on("bought_pays_nothing") else
                            ". Your Joy is full, so what doesn't fit is paid out.") if _full else "."),
              "options": [{"key": "y", "label": "Stay a While", "button_label": "Stay a While", "cost": "4h, $75", "effect": "+5 Joy", "disabled": False, "disabled_reason": None},
                          {"key": "n", "label": "Walk On", "button_label": "Walk On", "cost": "", "effect": "", "disabled": False, "disabled_reason": None}]})
    try:
        while True:
            a = str(ask(" Stay for a family stop? 4 hours and $75 for +5 Joy (y/n): ") or "").strip().lower()
            if a in ("y", "yes", "n", "no"):
                return a.startswith("y")
            say(" Type y or n.")
    except EOFError:
        return False
    finally:
        set_menu(None)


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
                "subtitle": f"Ride straight to {dname} for nothing. You skip the squares in between, and nothing happens at "
                            f"{dname} this time.", "input_mode": "buttons",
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
    if skills_of(p) is not None:
        p.carry_now80 = skills_of(p).shortcut(p)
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
            if "{weeks_left}" in op:
                _rl94 = RL.on()
                if _rl94 is not None and hasattr(_rl94, "mends_094") and _rl94.mends_094():
                    _n_left = max(1, int(act["weeks"][1]) - int(week) + 1)
                    _w_names = {1: "One", 2: "Two", 3: "Three", 4: "Four", 5: "Five", 6: "Six",
                                7: "Seven", 8: "Eight", 9: "Nine", 10: "Ten", 11: "Eleven", 12: "Twelve"}
                    _wl_str = _w_names.get(_n_left, str(_n_left))
                    op = op.replace("{weeks_left} weeks left", "One week left" if _n_left == 1 else f"{_wl_str} weeks left")
                else:
                    op = op.replace("{weeks_left}", "Six")
            say(" Roz: " + op)

def overtime_rule_words():
    """The Burnout rule for overtime in one line, from the numbers the engine uses."""
    if not BRINK_ON:
        return "every 2 overtime hours shuffles a Burnout into your deck"
    import grindline_overhaul0713 as _ov
    cap = _ov.OT_BURNOUT_CAP_FAMILY if getattr(G076, "family", False) else _ov.OT_BURNOUT_CAP_NORMAL
    return f"each card that runs into overtime adds 1 Burnout, at most {cap} a week"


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
    say(f" Hours left: {base_left}  (+{ot_left} overtime; {overtime_rule_words()})")
    menu = build_pick_menu(p, candidates, hours, hours_spent, max_spendable, data, prices, deeds_by_id, shift_pay)
    set_menu(menu)
    opts = [(o["cli_text"], o["candidate"]) for o in menu["options"] if o["candidate"] is not None]
    for i, (txt, _) in enumerate(opts, 1):
        say(f"   {i}. {txt}")
    desk_keys = {}
    if DESK is not None:
        import grindline_desk as _gdk
        for dk, letter in (("career", "j"), ("shop", "s"), ("insurance", "i"), ("stocks", "x"), ("night", "l"), ("projects", "o")):
            o = next((d for d in menu.get("desk", []) if d["key"] == dk), None)
            if o and not o.get("disabled"):
                desk_keys[letter] = dk
                say(f"   {letter}. {o['label']} ({o['hours']}h; {o['note']})")
    if PROPERTY is not None:
        _po = PROPERTY.options(p)
        say(f"   p. Property ({_po['note']})")
    if LOTTERY is not None:
        say(f"   w. Weekly Draw tickets (0h; {LOTTERY.price()} dollars each, pot {LOTTERY.pot_now():,})")
    r17_keys = {}
    if R17 is not None:
        for o in R17.desk_options(p, {"week": PLAY.get("week"), "prices": prices, "rem": max_spendable - hours_spent}):
            k = o.get("letter")
            if k and k not in desk_keys and k not in r17_keys and k not in ("p", "w", "e", "q") and not o.get("disabled"):
                r17_keys[k] = o
                say(f"   {k}. {o['label']} ({o.get('hours', 0)}h; {o.get('note', '')})")
    say("   e. End the week")
    try:
        while True:
            try:
                a = ask(" Play which? ").strip().lower()
            except EOFError:
                return None
            if a in desk_keys:
                return _gdk.desk_pick(desk_keys[a])
            if a in r17_keys:
                return (0.0, -1, "desk", {"desk": r17_keys[a]["key"], "name": r17_keys[a]["label"], "type": "desk"}, 0, 0)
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

def seasons_on():
    """0.8.3: the Seasons & Festivals part, when it is ticked for this season; else None."""
    return R17.get("seasons") if R17 is not None else None


def council_on():
    """0.8.8: the Crosstown Council part, when it is ticked for this season; else None."""
    return R17.get("council") if R17 is not None else None


def coop_on():
    """0.8.9: the Crosstown Co-Op part, when it is ticked for this season; else None."""
    return R17.get("coop") if R17 is not None else None


def rail_on():
    """0.9.0: the Crosstown Express part, when it is ticked for this season; else None."""
    return R17.get("rail") if R17 is not None else None


def climb_on():
    """0.9.1: the Crosstown Climb, the campaign in four acts; None when it isn't ticked."""
    return R17.get("climb") if R17 is not None else None


def city_on():
    """0.9.1: Living Crosstown (the city's years and plaques in Endless, and the four blocks); None in an older season."""
    return R17.get("city") if R17 is not None else None


def promotion_bonus(p, nx=None):
    """What a seat adds to its interview d20 (everything that is known before the roll)."""
    bonus = (p.credentials // 10) + (int(nx["interview"]) if nx else 0)
    if p.path_id == "corporate":
        bonus += 2
    if "suit" in p.gear and not p.gear["suit"]["mortgaged"]:
        bonus += 3
    if G076 is not None:
        bonus += G076.interview_bonus(p)          # 0.7.6: Experience 50+ (Clock GEM-58) and the difficulty bonus
    if skills_of(p) is not None:
        bonus += skills_of(p).interview(p)
    if seasons_on() is not None:
        bonus += seasons_on().interview(p)
    if coop_on() is not None:
        bonus += coop_on().interview(p)
    if city_on() is not None:
        bonus += city_on().crafts(p)
    # 0.7.17: next_interview_bonus is a promise from Press Clippings or Sloane's Warm Intro; it is spent on the next roll
    return bonus + int(getattr(p, "promo_pity_bonus", 0) or 0) + int(getattr(p, "next_interview_bonus", 0) or 0)


def interview_parts(p, nx=None):
    """0.7.17 (Dexter): everything the next interview roll will count, by name, read without using anything up.
    Returns (base, extra, cards, parts, sure): base is promotion_bonus; extra is what interview_roll adds; cards is what
    DECK.interview_mod adds; sure = a card has already won it. The Career desk's chance is counted from this, so the number on
    the button is the number you get (before, it left out the blazer, the clothing set, the first job offer and every card
    played for the next interview, and it said 100% when a 1 still fails)."""
    parts = []

    def add(name, n):
        if int(n or 0):
            parts.append((name, int(n)))
    add(f"Credentials {p.credentials}", p.credentials // 10)
    add("This week's news", nx["interview"] if nx else 0)
    add(p.path.get("name", "Your career"), 2 if p.path_id == "corporate" else 0)
    if "suit" in p.gear and not p.gear["suit"]["mortgaged"]:
        add(p.gear["suit"].get("name", "Your suit"), 3)
    add("Experience and difficulty", G076.interview_bonus(p) if G076 is not None else 0)
    add("You tried before", getattr(p, "promo_pity_bonus", 0))
    for _n80, _v80 in (skills_of(p).interview_list(p) if skills_of(p) is not None else []):
        add(_n80, _v80)
    if seasons_on() is not None:
        add("Autumn", seasons_on().interview(p))
    if coop_on() is not None:
        add("Midtown Print & Press", coop_on().interview(p))
    if city_on() is not None:
        add("Master of Crafts", city_on().crafts(p))
    base = promotion_bonus(p, nx)
    add("A favor", getattr(p, "next_interview_bonus", 0))      # promotion_bonus counts it; promotion_interview spends it
    rest = base - sum(n for _, n in parts)
    add("Other", rest)                                    # a module that wraps promotion_bonus still shows up
    extra = 0
    if getattr(p, "human", False):
        if HEART:
            add("Your people", getattr(HEART, "interview", 0)); extra += int(getattr(HEART, "interview", 0) or 0)
            add("Your word", getattr(HEART, "word_plus", 0)); extra += int(getattr(HEART, "word_plus", 0) or 0)
        if SHOP:
            keep = SHOP.interview                         # interview_bonus() empties this once a roll is made: put it back
            n = int(SHOP.interview_bonus(p) or 0)
            SHOP.interview = keep
            add("From the shops", keep); add("Your outfit and first offer", n - int(keep or 0)); extra += n
    cards, sure = 0, False
    if DECK:
        s = DECK.S(p)
        cards, sure = int(s["interview"] or 0), bool(s["interview_auto"])
        add("Cards" if cards > 0 else "A rival's trick", cards)
    return base, extra, cards, parts, sure


def interview_wins(roll, base, extra, cards, sure, dc):
    """Does this face of the d20 pass? The same steps, in the same order, as interview_roll and DECK.interview_mod."""
    r = roll
    for n in (extra, cards):
        if n and r not in (1, 20):
            r = max(2, min(19, r + n))
    return bool(sure or r == 20 or (r != 1 and r + base >= dc))


def interview_helps(p, nx, next_t):
    """The dice window's strip and the Career desk's line, from the same count."""
    base, extra, cards, parts, sure = interview_parts(p, nx)
    dc = int(next_t["interview_dc"])
    wins = [k for k in range(1, 21) if interview_wins(k, base, extra, cards, sure, dc)]
    return {"parts": parts, "target": dc, "die": 20, "passes": len(wins), "wins": wins, "sure": sure,
            "why_sure": "The recruiter has already told them yes."}


def _fail_words_080(p):
    """0.8.0 (Oracle): the page said "gain 2 Clout" with a full meter, and nothing came."""
    n = 2
    if RL.on() is not None and RL.on().new080:
        n = min(2, RL.on().room(p, "clout"))
    return "You keep your job" + (f", gain {n} Clout" if n else "") + " and get +1 on your next try. You can apply again next week."


def promotion_interview(p, rng, data, nx=None):
    """One interview for the next tier: the roll, and on a pass the raise, signature card, pack and Experience."""
    next_t = data["tiers"][p.tier]
    bonus = promotion_bonus(p, nx)
    _h17 = interview_helps(p, nx, next_t)
    PLAY["_int_helps17"] = _h17
    try:
        roll = interview_roll(p, rng, bonus, next_t)
    finally:
        PLAY.pop("_int_helps17", None)
    if DECK:
        roll = DECK.interview_mod(p, roll, bonus, next_t)
    _dc16 = int(next_t["interview_dc"])
    PLAY.pop("_int_extra16", None)
    _nat17 = int(PLAY.pop("_int_nat17", roll) or roll)    # 0.7.17: the face that was rolled; a card's +3 is "added", not a better die
    _add17 = sum(n for _, n in _h17["parts"])
    _sum16 = f"You rolled {_nat17}" + (f" and added {_add17}" if _add17 > 0 else f" and lost {-_add17}" if _add17 else "") + f". You needed {_dc16}."
    if _h17["sure"]:
        _sum16 = "The recruiter had already told them yes."
    if getattr(p, "next_interview_bonus", 0):
        p.next_interview_bonus = 0
    _won80 = roll == 20 or (roll != 1 and roll + bonus >= next_t["interview_dc"])
    if skills_of(p) is not None:
        skills_of(p).after_interview(p, _won80)
    if not _won80:
        # 0.7.16 r2 (hand play): the interview's result was only written to the console, so in the window a failed
        # interview looked like a button that ate four hours and did nothing.
        tell(p, "The interview: not this time", [
            _sum16 + (" A 1 always fails." if _nat17 == 1 else ""),
            _fail_words_080(p)],
            menu_id="notice_r2")
        return False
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
        "caption": f"{_short_seat_name(p)} promoted to Tier {p.tier}: {p.role_title}.",
    })
    tell_promotion(p, old_tier, sig, _sum16 + (" A 20 always passes." if _nat17 == 20 and not _h17["sure"] else ""))
    return True


def promo_ready(p, week=None):
    """0.7.16 r2: True when this seat could apply for its next job this week (the Career desk's own test, less the
    four hours). The window uses it to tell a player who has earned an interview where to go for one."""
    try:
        if p is None or p.tier >= 6:
            return False
        wk = int(week or PLAY.get("week") or 1)
        nt = PLAY["data"]["tiers"][p.tier]
        return bool(tier_open(PLAY["data"], p.tier + 1, wk) and p.credentials >= nt["cred_floor"]
                    and getattr(p, "promo_attempt_week", 0) != wk)
    except Exception:
        return False


def interview_roll(p, rng, bonus, next_t):
    extra = HEART.interview_bonus() if (HEART and getattr(p, "human", False)) else 0
    if SHOP and getattr(p, "human", False):
        extra += SHOP.interview_bonus(p)
    r = _interview_roll(p, rng, bonus + extra, next_t)
    _nat16 = PLAY["_int_nat17"] = r
    if extra and r not in (1, 20):
        r = max(2, min(19, r + extra))
    PLAY["_int_extra16"] = r - _nat16             # r2: socks and friends count as "added", not as a better die
    if getattr(p, "human", False) and PLAY["on"] and not PLAY["auto"]:
        ok = r == 20 or (r != 1 and r + bonus >= next_t["interview_dc"])
        line = vfmt("interview", "pass" if ok else "fail", title=p.path["titles"][p.tier])
        if line:
            say(" " + line)
    return r

def _interview_roll(p, rng, bonus, next_t):
    if getattr(p, "human", False) and PLAY["on"] and not PLAY["auto"] and PLAY["dice"] == "own":
        say(f"\n INTERVIEW for {p.path['titles'][p.tier]}: roll your d20 (you add +{bonus}; you need {next_t['interview_dc']}).")
        _h17 = PLAY.get("_int_helps17") or {"wins": [k for k in range(1, 21) if k == 20 or (k != 1 and k + bonus >= next_t["interview_dc"])]}
        set_menu({
            "id": "interview_roll",
            "title": f"Interview: {p.path['titles'][p.tier]}",
            "subtitle": f"Roll your own d20 and press its number. You need {next_t['interview_dc']}, and we add your {bonus:+d}.",
            "helps": _h17 if _h17.get("parts") is not None else None,
            "input_mode": "number",
            "input_range": [1, 20],
            "options": [{
                "key": str(k),
                "label": f"Rolled {k}",
                "cost": "",
                "effect": "Pass" if k in _h17["wins"] else "Fail",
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
    if R17 is not None and R17.get("paper") is not None:
        q = R17.get("paper").quip(prices)              # 0.8.0 (Shakespeare): by what the board did, not by the roll alone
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
    if R17 is not None and PLAY.get("me") is not None:
        for l in R17.sunday_lines(PLAY["me"]):
            say(" * " + l)
    say(" " + vline("ticker_host", "sign_off", default=""))
    if not PLAY["auto"]:
        try:
            input(" (Enter for next week) ")
        except EOFError:
            pass

def herald(result):
    if PLAY.get("table") is not None:                     # 0.8.1: a last page for everybody at the table
        for p in PLAY["table"].each(PLAY["table"].people()):
            say(f"\n {p.name.upper()}")
            _herald(result)
        return
    _herald(result)


def _herald(result):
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
    won81 = bool(w) and w[0] in ("You", me.name)
    if won81:
        line = ((VOICE.get("herald_result") or {}).get("win") or {}).get(w[1])
        say(" " + (line.format(week=w[2]) if line else f"And in week {w[2]}, you WON: {w[1]}. Crosstown will be talking about it for at least a week."))
    elif w:
        say(" " + vfmt("herald_result", "lost", week=w[2], winner=w[0], how=how, title=title,
                       default=f"But in week {w[2]}, {w[0]} took it with {w[1]}. You finished as {title}. There's always next season."))
    elif vline("herald_result", "none"):
        say(" " + vfmt("herald_result", "none", title=title))
    else:
        say(f" Week 24 came and went with nobody on top. You're still on the clock, as {title}.")
    if w and not won81:
        won = vline("rivals", w[0], "won")
        if won:
            say(" " + won)
    if HEART:
        nw = me.net_worth(PLAY["prices"], PLAY["deeds_by_id"]) if PLAY.get("prices") else me.cash
        HEART.ending(nw)
    w = PLAY.get("win")
    _lose_or_none94 = bool(w) or (RL.on() is not None and hasattr(RL.on(), "mends_094") and RL.on().mends_094())
    cl = vline("herald", "closings_win" if won81 else ("closings_lose" if _lose_or_none94 else "closings")) or vline("herald", "closings")
    if cl:
        say(" " + cl)
    say("=" * 66)

def main():
    import argparse
    ap = argparse.ArgumentParser(description="GRINDLINE: one human seat vs Tanner, Sloane and Devon")
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--layers", default="all")
    ap.add_argument("--path", default=None)
    ap.add_argument("--no-skills", action="store_true", dest="no_skills")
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
    ap.add_argument("--rules-0716", action="store_true", help="0.7.17: play with the rules of 0.7.16 (5 stocks, no 401k, no side projects)")
    ap.add_argument("--rules-0717", action="store_true", help="0.7.17 r2: play with the numbers of the first 0.7.17")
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
        say(f"Welcome to Crosstown. 28 hours a week, {hand_w} cards in your hand, and three rivals who want your job.")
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
    PLAY["start_bonus"] = {"story": 400, "thick": 0, "master": -100}[diff]     # 0.7.7: master -200 (Clock GEM-182)
    # 0.8.1 (GEM-153): two to four people pass the keyboard round. The same season, the same rules, a turn for each.
    PLAY["table"] = None
    n_people = max(1, min(4, int(a.players or (2 if a.multiplayer else 0) or 0))) if (a.players or a.multiplayer) else 0
    if not n_people:
        n_people = 1
        if not a.auto and not (a.legacy_053 or a.legacy_061 or a.rules_0716 or a.rules_0717):
            c = input("How many people at this computer? (1 to 4, Enter for 1): ").strip()
            n_people = int(c) if c in ("2", "3", "4") else 1
    people81, rivals81 = [], True
    if n_people > 1:
        import grindline_table081
        keys = list(data["paths"].keys())
        for i in range(n_people):
            who = {"name": f"Player {i + 1}", "path": keys[(keys.index(PLAY["path"]) + i) % len(keys)], "person": {"skills_on": not getattr(a, "no_skills", False)}}
            if not a.auto:
                who["name"] = input(f"  Player {i + 1}, your name: ").strip() or who["name"]
                if i == 0:
                    who["path"] = PLAY["path"]
                else:
                    c = input("  Your career (" + ", ".join(f"{k} {data['paths'][q]['name']}" for k, q in enumerate(keys, 1)) + "): ").strip()
                    who["path"] = keys[int(c) - 1] if c.isdigit() and 1 <= int(c) <= len(keys) else who["path"]
            people81.append(who)
        if n_people < 4:
            rivals81 = a.auto or not input("  Shall rivals take the empty chairs? (Enter for yes, n for no): ").strip().lower().startswith("n")
    dice = a.dice
    if people81:
        dice = "system"
        say("  The game rolls the dice for everybody.")
    if not dice and not a.auto:
        if W.get("dice"):
            say(W["dice"])
        c = input("Roll your own dice for interviews (y), or let the game roll (n)? ").strip().lower()
        dice = "own" if c.startswith("y") else "system"
    PLAY["dice"] = dice or "system"
    PLAY["person"] = {"skills_on": not getattr(a, "no_skills", False)}
    if not a.auto and not (a.legacy_053 or a.legacy_061) and PLAY["person"]["skills_on"]:
        import grindline_welcome080
        PLAY["week"] = 0                    # a second season in the same run: nothing here belongs to the last one
        for who in people81:
            say(f"\n {who['name']}, this part is yours.")
            who["person"] = grindline_welcome080.plain_questions(input, say, who["path"], family=_fam076, here=here)
        if not people81:
            PLAY["person"] = grindline_welcome080.plain_questions(input, say, PLAY["path"], family=_fam076, here=here)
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
    if people81:
        PLAY["rival_docs"] = data["rivals"]
        PLAY["table"] = grindline_table081.Table(sys.modules[__name__], grindline_table081.belongings(sys.modules[__name__], people81, seed, diff, say, input, a.auto, here, VHD),
                                                 rivals=rivals81)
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
                                                             desk=DESK, squares=SQUARES, say=say, ask=input, auto=a.auto,
                                                             season_mode=data["meta"].get("mode_id"))
    global G076
    import grindline076
    G076 = grindline076.install(sys.modules[__name__], data=data, here=here, seed=seed, diff=diff, auto=a.auto,
                                say=say, ask=input, legacy=(a.legacy_053 or a.legacy_061), family=_fam076,
                                roles=not (a.classic_deck or getattr(a, "no_role_decks", False)))
    if G076 is not None:
        G076.iron_grind = bool(getattr(a, "iron_grind", False)) and diff == "master"   # 0.7.11: opt-in hard Clinic
    BRINK_ON = not (a.legacy_053 or a.legacy_061)
    import grindline_rules0717
    grindline_rules0717.install(sys.modules[__name__], data, seed, diff, family=_fam076, auto=a.auto, say=say, ask=input, here=here,
                                on=not (a.legacy_053 or a.legacy_061 or a.rules_0716),
                                edition=grindline_rules0717.FIRST_0717 if a.rules_0717 else None)
    res = run_season(data, layers, random.Random(seed))
    herald(res)

if __name__ == "__main__":
    main()


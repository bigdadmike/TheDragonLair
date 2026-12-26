#!/usr/bin/env python3
"""GRINDLINE 0.7.17 bot seasons: bots that sit in the LIVE human seat and answer the game's own windows.

--auto in grindline_play.py is the autopilot, which plays by rival rules. These bots do not: PLAY["auto"] is False, every
window reaches set_menu() + ask() as it does for a person, and the bot reads the menu and answers with a key.

Styles
  careful           buys shares (never more than a quarter of its net worth in one company), keeps promises, no overtime,
                    buys the obvious gear, moves up a home when it can pay for it, applies for promotion
  careful_nocap     careful without its own quarter limit (only to compare with tables from before the limit)
  careful_noshares  the same player without shares
  careful_deeds     careful, and also buys District Deeds, a pet and the Meal-Kit when they are on sale
  casual            a sensible first-timer: plays the first card the game lists, no shares, no overtime, buys the obvious
                    gear, applies for promotion
Run   python3 tools/bots_0717.py --help
"""
import argparse
import collections
import json
import math
import multiprocessing as mp
import os
import random
import re
import statistics as st
import sys
import time

PATHS = ["corporate", "tech", "trades", "healthcare", "creator", "finance", "hospitality", "entrepreneur"]
STYLES = ("careful", "careful_nocap", "careful_noshares", "careful_deeds", "noshares_deeds", "casual")
MODES = {"36": "standard_36", "48": "extended_48", "24": "classic_24"}
EDITIONS = {"0800": None, "0800s1": "0.8.0", "0800s3": "0.8.0-3", "0800s2": "0.8.0-2", "0718": "0.7.18", "0717": "0.7.17r2", "0717first": "0.7.17"}      # None: the newest rules
FULL = ("maximum", "already at 100", "Joy max")
QUIET = lambda *a, **k: None


class Bot:
    """One player. answer() is the game's ask(); pick() is the game's human_pick()."""

    def __init__(self, gp, style, seed, trace=None):
        self.gp, self.style, self.seed = gp, style, seed
        self.careful = style != "casual"
        self.shares = style in ("careful", "careful_deeds", "careful_nocap")
        self.cap = 9.0 if style == "careful_nocap" else 0.25
        self.deeds = style in ("careful_deeds", "noshares_deeds")
        self.rng = random.Random(f"bot:{seed}:{style}")
        self.goal = None
        self.week = 0
        self.todo = []
        self.unknown = collections.Counter()
        self.asked = 0
        self.last_key = (None, 0)
        self.stat = {"dead": 0, "hand": 0, "unplay": 0, "tier_week": {}, "own_rolls": 0, "ot": 0}
        self.trace = trace

    # ------------------------------------------------------------ helpers
    def say(self, t=""):
        if self.trace is not None:
            self.trace.append(str(t))

    @property
    def me(self):
        return self.gp.PLAY["me"]

    def reserve(self, weeks_food=2):
        gp, p = self.gp, self.me
        data, wk = gp.PLAY["data"], int(gp.PLAY["week"])
        to_rent = (4 - (wk % 4)) % 4
        fixed = p.monthly_fixed(data, 0)
        return (fixed if to_rent <= 1 else fixed * 0.5) + p.weekly_food(data) * weeks_food + (60 if self.careful else 150)

    @staticmethod
    def live(menu):
        return [o for o in menu.get("options") or [] if not o.get("disabled")]

    def cash_of(self, o):
        """The dollars in an option's cost, 0 when there are none."""
        t = str(o.get("cost") or "")
        if o.get("cost_cash"):
            return float(o["cost_cash"])
        if "$" not in t or t.strip().startswith("+"):
            return 0.0
        n = ""
        for ch in t[t.index("$") + 1:]:
            if ch.isdigit():
                n += ch
            elif ch != ",":
                break
        return float(n or 0)

    # ------------------------------------------------------------ windows
    def answer(self, prompt=""):
        menu = self.gp.PLAY.get("menu")
        self.asked += 1
        if self.asked > 60000:
            raise RuntimeError(f"{self.style} {self.seed}: too many questions, last menu {(menu or {}).get('id')}")
        if not menu:
            return ""
        a = self._answer(menu)
        # a window that keeps coming back with the same answer is left
        k = (menu.get("id"), a, json.dumps([o.get("key") for o in menu.get("options") or []]))
        self.last_key = (k, self.last_key[1] + 1 if self.last_key[0] == k else 0)
        if self.last_key[1] > 12:
            opts = self.live(menu)
            a = "" if any(o.get("key") == "" for o in opts) else (self.rng.choice(opts)["key"] if opts else "")
        if self.trace is not None:
            self.trace.append(f"  [{menu.get('id')}] {str(menu.get('title'))[:40]} -> {a!r}")
        return a

    def _answer(self, m):
        mid = str(m.get("id") or "")
        if m.get("input_mode") == "number":
            lo, hi = m.get("input_range") or [1, 6]
            self.stat["own_rolls"] += 1
            return str(self.rng.randint(int(lo), int(hi)))
        fn = getattr(self, "w_" + mid, None)
        if fn is not None:
            r = fn(m)
            return "" if r is None else str(r)
        opts = self.live(m)
        if any(o.get("key") == "" for o in opts) or not opts:
            if len(m.get("options") or []) > 1:
                self.unknown[mid] += 1
            return ""
        self.unknown[mid] += 1
        return str(opts[0]["key"])

    def w_heart_intake_dream(self, m):
        return "1"

    def w_heart_rename_confirm(self, m):
        return ""

    def w_heart_bring_one(self, m):
        return "1"

    no_ability = no_picks = False   # measurements
    finish = False                  # 0.7.18: play on after somebody has won
    road = None                     # 0.7.18: {scene id: option label} for one road through the story

    # 0.8.0: skills, feats and the once-a-week ability
    FEATS = ("early_bird", "firm_handshake", "coupon_clipper", "promise_keeper", "clean_inbox", "corner_office_eye", "homebody", "silver_lining",
             "rainy_day_jar", "good_references", "deep_sleeper", "calm_under_fire", "smart_shopper", "friendly_face")

    ordinary = False                # 0.8.0: an ordinary set: feats picked by a draw, not the strongest first

    def w_feat_pick(self, m):
        keys = [o["key"] for o in m["options"]]
        if self.no_picks:
            return next(k for k in ("lucky_ticket", "toll_pass", "traffic_dodger", "detour_proof", "landlords_touch", "transferable_skills", "fast_recovery") if k in keys)
        if not self.careful or self.ordinary:
            return self.rng.choice(keys)
        return next((f for f in self.FEATS if f in keys and f not in (m.get("grey") or {})), keys[0])

    def w_skills_sheet(self, m):
        if self.goal == ("sheet", self.week):
            self.goal = None
            return "u" if any(o["key"] == "u" for o in self.live(m)) else ""
        return ""

    def w_skill_pull_strings(self, m):
        ks = [o["key"] for o in self.live(m)]
        want = "1" if self.me.tier < 6 else "2"
        return want if want in ks else next((k for k in ks if k), "")

    def w_skill_flash_hustle(self, m):
        by = {c.get("name"): c for c in self.me.hand}
        opts = [o for o in self.live(m) if o["key"]]
        self.met = self.me.meters(self.gp.PLAY["data"], self.gp.PLAY["prices"], self.gp.PLAY["deeds_by_id"])
        self.hour_worth = 30
        return min(opts, key=lambda o: self.worth(by.get(o["label"]) or {}, (by.get(o["label"]) or {}).get("type"), 0) + 200 * ((by.get(o["label"]) or {}).get("type") == "shift"))["key"]

    def w_skill_nudge(self, m):
        """Walks where the commute pays most, by the plain numbers on the squares; before the roll it just rolls."""
        opts = self.live(m)
        if not any("square" in o for o in opts) or not self.careful:
            return ""
        good = {5: 60, 26: 60, 0: 40, 13: 15, 8: 15, 22: 15, 38: 15, 17: -30, 35: -20}
        return max(opts, key=lambda o: good.get(int(o["square"]), 0))["key"]

    def w_skill_friendly_face(self, m):
        return "1"

    def w_skill_two_outcomes(self, m):
        return "1"

    def w_festival(self, m):
        live = [o for o in self.live(m) if o["key"]]
        if not live:
            return ""
        self.stat["fairs"] = self.stat.get("fairs", 0) + 1
        return self.rng.choice(live)["key"]

    def w_festival_swap(self, m):
        return "1"

    def w_family_stop(self, m):
        return "y" if self.me.bonus_joy < 25 or not self.careful else "n"

    def w_season_won(self, m):
        return "f" if self.finish else ""

    def w_end_year(self, m):
        return ""

    def w_heart_dilemma(self, m):
        if m.get("story"):                                                   # the main story and the side stories
            opts = self.live(m)
            want = (self.road or {}).get(m.get("dilemma_id"))
            hit = next((o for o in opts if o["label"] == want), None)
            if hit is not None:
                return hit["key"]

            def worth(o):
                t = str(o.get("effect") or "")
                n = lambda pat: sum(float(x) for x in re.findall(pat, t))
                heart = n(r"([+-]\d+) Joy") / 4.0 + sum(n(rf"{re.escape(self.gp.HEART.nm(c).split(' (')[0])} ([+-]\d+)") for c in self.gp.HEART.close)
                money = n(r"([+-]\d+) Clout") / 3.0 + n(r"([+-]\d+) hours? a week") / 2.0 - (1.0 if "2 hours this week" in t else 0) - (0.8 if "$240" in t else 0)
                return heart + (money if self.careful else 0.3 * money)
            return max(opts, key=worth)["key"]
        dl = next((d for d in self.gp.HEART.d["dilemmas"] if d["id"] == m.get("dilemma_id")), None)
        opts = self.live(m)
        if dl is None:
            return opts[0]["key"]
        by = {self.gp.HEART._names_in(o["label"]): o["effects"] for o in dl["options"]}

        def score(o):
            e = by.get(o["label"]) or {}
            heart = sum((e.get("closeness") or {}).values()) + e.get("joy", 0) / 4.0 + 2 * bool(e.get("keep_promise")) \
                - 2 * bool(e.get("break_promise")) + e.get("milestone_progress", 0)
            money = e.get("cash", 0) / 300.0 + e.get("clout", 0) / 3.0 + 2 * e.get("tier_up", 0) + e.get("hours_weekly", 0) / 2.0 \
                - e.get("burnout", 0)
            bad = (6 * bool(e.get("job_lost")) + 5 * bool(e.get("milestone_lock"))) if self.careful else 0
            return heart + (money if self.careful else 0.3 * money) - bad
        return max(opts, key=score)["key"]

    def _card(self, cid):
        for k in ("common", "uncommon", "rare", "path", "interaction", "movement", "starter"):
            for c in self.gp.DECK.D.get(k, []):
                if c.get("id") == cid:
                    return c
        g = self.gp.G076
        for cs in (g.roles.cards.values() if g is not None and g.roles is not None else []):
            for c in cs:
                if c["id"] == cid:
                    return g.roles.engine_card(c)
        return {}

    def w_deck_pack(self, m):
        opts = self.live(m)
        if not self.careful:                      # a first-timer takes the rarest card, the first of them on a tie
            rank = {"rare": 3, "role": 2, "path": 2, "uncommon": 1}
            return max(enumerate(opts), key=lambda t: (max([v for k, v in rank.items() if f"({k})" in str(t[1].get("label"))] or [0]),
                                                       -t[0]))[1]["key"]
        p = self.me
        self.met = p.meters(self.gp.PLAY["data"], self.gp.PLAY["prices"], self.gp.PLAY["deeds_by_id"])
        base, bh = p.path["shift_pay"][p.tier - 1], p.path["shift_hours"][p.tier - 1]
        self.hour_worth = base / float(max(4, bh))

        def rate(o):
            c = self._card(o.get("card_id"))
            t = c.get("type")
            if t in ("rival", "move"):
                return 40
            if t == "shift":
                return self.worth(c, "shift", base * c.get("pay_mult", 1.0) + c.get("cash", 0)) / max(2, bh + c.get("hours_delta", 0))
            h = float(c.get("hours", 0) or 0)
            return (self.worth(c, t, 0) - h * self.hour_worth * 0.5) / max(1.5, h) if c.get("type") != "skip" else 0
        return max(opts, key=rate)["key"]

    def w_deck_retire_plain(self, m):
        return "n"

    def w_deck_retire(self, m):
        return ""

    def w_deck_replay(self, m):
        return "1"

    def w_deck_change_path(self, m):
        return ""

    def w_deck_target(self, m):
        opts = self.live(m)
        free = [o for o in opts if "Free" in str(o.get("cost"))]
        return (free or opts)[0]["key"]

    def w_deck_react(self, m):
        return "1"

    def w_deck_move(self, m):
        return ""

    def w_deck_space(self, m):
        return "1"

    def w_deck_barnaby(self, m):
        if self.careful and any(o["key"] == "5" for o in self.live(m)):
            return "5"
        return ""

    def w_shop_visit(self, m):
        """One sensible buy a visit: the first thing on the shelf that leaves a cushion. A first-timer only looks."""
        if not self.careful:
            return ""
        if self.goal == ("shop", self.week, m.get("shop")):
            return ""
        self.goal = ("shop", self.week, m.get("shop"))
        for o in self.live(m):
            if o.get("category") == "buy" and self.me.cash - self.cash_of(o) >= self.reserve() + 300:
                return o["key"]
        return ""

    def w_shop_warranty(self, m):
        return "n"

    def w_square_land(self, m):
        sq = self.gp.SQUARES.by_idx.get(int(m.get("square_idx", -1))) or {}
        ch = {str(c.get("key")): c for c in ((sq.get("effect") or {}).get("choice") or [])}
        best, bw = "", 0.0
        for o in self.live(m):
            c = ch.get(str(o.get("key")))
            if c is None:
                continue
            pay = c.get("pay") or {}
            w = float(c.get("bot_weight", 1.0))
            if self.me.cash - pay.get("cash", 0) < (self.reserve() if pay.get("cash") else -1e9):
                continue
            if pay.get("hours", 0) > (3 if self.careful else 2):
                continue
            if w > bw:
                best, bw = o["key"], w
        return best

    def w_square_bump(self, m):
        return "b"

    def w_shortcut_choice(self, m):
        return ""

    def w_property_lot(self, m):
        p = self.me
        for o in self.live(m):
            if o.get("category") in ("buy", "upgrade") and p.cash - self.cash_of(o) >= self.reserve() + (200 if self.careful else 400):
                return o["key"]
        if self.careful and m.get("mode") == "own":
            for o in self.live(m):
                if o.get("category") == "addon" and p.cash >= self.reserve() + 500:
                    return o["key"]
        return ""

    def w_property_signature(self, m):
        return (self.live(m) or [{"key": "1"}])[0]["key"]

    def w_property_addons(self, m):
        if "Sell" in str(m.get("title")):
            return ""
        for o in self.live(m):
            if o.get("key") and self.me.cash - self.cash_of(o) >= self.reserve() + 200:
                return o["key"]
        return ""

    def w_property_visit(self, m):
        for o in self.live(m):
            t = str(o.get("effect"))
            if o.get("key") and ("no time" in t or "1h" in t) and self.me.cash >= self.reserve():
                return o["key"]
        return ""

    def w_property_list(self, m):
        return ""

    def w_traveller_meet(self, m):
        opts = self.live(m)
        t = m.get("traveller")
        want = {"postman": "2", "ice_cream_man": "1"}.get(t)
        if want and any(o["key"] == want for o in opts):
            return want
        return "" if any(o.get("key") == "" for o in opts) or not opts else opts[-1]["key"]

    def w_traveller_crowd(self, m):
        return ""

    def w_news_counter_shop(self, m):
        for o in self.live(m):
            if o.get("key") and self.careful and self.me.cash - self.cash_of(o) >= self.reserve() + 600:
                return o["key"]
        return ""

    def w_role_draft(self, m):
        return "1"

    def w_role_retire(self, m):
        return "1"

    def w_lottery_tickets(self, m):
        return ""

    def w_endless_retire(self, m):
        return ""

    # ------------------------------------------------------------ the desk
    def w_desk_career(self, m):
        want = self.goal[1] if self.goal and self.goal[0] == "career" else None
        self.goal = None
        o = next((o for o in self.live(m) if o["key"] == want), None)
        return want if o else ""

    def w_career_offer(self, m):
        return "f"

    def w_desk_shop(self, m):
        if self.goal and self.goal[0] in ("gear", "home"):
            k = "g" if self.goal[0] == "gear" else "h"
            return k if any(o["key"] == k for o in self.live(m)) else ""
        return ""

    def w_desk_gear(self, m):
        g = self.goal[1] if self.goal and self.goal[0] == "gear" else None
        self.goal = None
        return g if any(o["key"] == g for o in self.live(m)) else ""

    def w_desk_home(self, m):
        g = self.goal[1] if self.goal and self.goal[0] == "home" else None
        self.goal = None
        return g if any(o["key"] == g for o in self.live(m)) else ""

    def fair(self, tk):
        gp, wk = self.gp, int(self.gp.PLAY["week"])
        base = gp.PLAY["data"]["market"]["tickers"][tk]["base"]
        return base                 # 0.7.17: "base" is the usual price, the average of the last eight weeks

    def new_market(self):
        return getattr(self.gp, "R17", None) is not None

    def w_favor_offer(self, m):
        return next((o["key"] for o in self.live(m) if o["key"] in ("y", "1")), "")

    def w_favor_result(self, m):
        return ""

    def plan_shares(self):
        """[(sell, ticker, n)] then [(buy, ticker, n)] for this visit: sell what is far above its fair price, then spread
        the spare cash over the cheapest companies, never past a quarter of net worth in one."""
        gp, p = self.gp, self.me
        pr, dd, data = gp.PLAY["prices"], gp.PLAY["deeds_by_id"], gp.PLAY["data"]
        tks = [t for t, c in data["market"]["tickers"].items() if c.get("kind") != "fund" and t in pr]
        out = []
        for t in tks:
            n = int(p.portfolio.get(t, 0))
            if n and pr[t] >= (1.2 if self.new_market() else 1.45) * self.fair(t):
                out.append(("sell", t, n))
        if out:
            return out
        if p.cash < self.reserve() * 0.6:              # short before rent: sell the dearest holding
            held = sorted((t for t in tks if p.portfolio.get(t, 0) > 0), key=lambda t: -pr[t] / self.fair(t))
            if held:
                need = int(math.ceil((self.reserve() - p.cash) / pr[held[0]]))
                return [("sell", held[0], min(need, int(p.portfolio[held[0]])))]
        spare = p.cash - self.reserve() - 100
        nw = p.net_worth(pr, dd)
        for t in sorted(tks, key=lambda t: pr[t] / self.fair(t)):
            if pr[t] > (0.97 if self.new_market() else 1.05) * self.fair(t):
                break
            room = max(0.0, self.cap * nw - p.portfolio.get(t, 0) * pr[t])
            n = int(min(spare, room) // pr[t])
            if n > 0:
                out.append(("buy", t, n))
                spare -= n * pr[t]
        return out

    def w_desk_stocks(self, m):
        if not (self.goal and self.goal[0] == "stocks"):
            return ""
        while self.goal[1]:
            kind, tk, n = self.goal[1][0]
            if n <= 0:
                self.goal[1].pop(0)
                continue
            o = next((o for o in self.live(m) if o.get("ticker") == tk and o.get("category") == kind), None)
            if o is None:
                self.goal[1].pop(0)
                continue
            return o["key"]
        return ""

    def w_desk_qty(self, m):
        if not (self.goal and self.goal[0] == "stocks" and self.goal[1]):
            return ""
        job = self.goal[1][0]
        fits = [o for o in self.live(m) if o.get("qty") and int(o["qty"]) <= job[2]]
        if not fits:
            self.goal[1].pop(0)
            return ""
        o = max(fits, key=lambda o: int(o["qty"]))
        self.goal[1][0] = (job[0], job[1], job[2] - int(o["qty"]))
        return o["key"]

    def w_desk_deeds(self, m):
        if not self.deeds:
            return ""
        for o in self.live(m):
            if o.get("category") == "buy" and self.me.cash - self.cash_of(o) >= self.reserve() + 200:
                return o["key"]
        return ""

    def w_desk_home_life(self, m):
        if self.goal and self.goal[0] == "home_life":
            g, self.goal = self.goal[1], None
            if any(o["key"] == g for o in self.live(m)):
                return g
        return ""

    # ------------------------------------------------------------ the week
    def plan_week(self, hours):
        self.todo = ["fair", "sheet", "career", "gear", "home"] + (["life"] if self.deeds else [])

    GEAR_CAREFUL = ("escooter", "suit", "hatchback", "monitors", "smarthome", "espresso", "cans")
    GEAR_CASUAL = ("escooter", "suit", "hatchback", "cans")

    def desk_job(self, p, left, data):
        """The next thing to do at the City Desk this week, or None."""
        gp = self.gp
        while self.todo:
            job = self.todo.pop(0)
            if job == "fair":
                se = gp.R17.get("seasons") if getattr(gp, "R17", None) is not None else None
                if se is not None and se.fair_week() and left >= 2:
                    return "festival"
                continue
            if job == "sheet":
                sk = gp.R17.get("skills") if getattr(gp, "R17", None) is not None else None
                if sk is not None and sk.of(p) is not None and not self.no_ability and sk.ability_block(p, left) is None and (self.careful or self.rng.random() < 0.6):
                    self.goal = ("sheet", self.week)
                    return "sheet"
            elif job == "career":
                if p.tier < 6 and left >= 4 and gp.tier_open(data, p.tier + 1, self.week) \
                        and p.credentials >= data["tiers"][p.tier]["cred_floor"] and getattr(p, "promo_attempt_week", 0) != self.week:
                    self.goal = ("career", "1")
                    return "career"
            elif job == "gear":
                cost, why = gp.DESK.shop_cost(p, {"week": self.week, "rem": left})
                if why or left < cost:
                    continue
                for gid in (self.GEAR_CAREFUL if self.careful else self.GEAR_CASUAL):
                    if gid in p.gear or (gid == "escooter" and "hatchback" in p.gear):
                        continue
                    g = gp.DESK.gear[gid]
                    if p.cash - g["retail"] >= self.reserve() + (0 if gid in ("escooter", "suit") else 250):
                        self.goal = ("gear", gid)
                        return "shop"
                    break
            elif job == "home":
                want = 2 if p.tier >= 4 else (1 if p.tier >= 3 else 0)
                if not self.careful:
                    want = 2 if p.tier >= 5 else (1 if p.tier >= 4 else 0)
                if p.housing_idx < want and not p.loft_owned:
                    nxt = p.housing_idx + 1
                    rent = data["housing"][nxt]["rent"]
                    if p.cash >= rent * (1.5 if self.careful else 2.0) + self.reserve():
                        cost, why = gp.DESK.shop_cost(p, {"week": self.week, "rem": left})
                        if not why:
                            self.goal = ("home", f"m{nxt}")
                            return "shop"
            elif job == "life" and getattr(gp, "R17", None) is not None and getattr(gp, "R17", None).get("rulings") is not None:
                kinds = {str(o.get("key")) for o in getattr(gp, "R17", None).desk_options(p, {"week": self.week, "prices": gp.PLAY["prices"]})}
                self.todo += ["life2"]
                if "deeds" in kinds and p.cash >= self.reserve() + 900:
                    return "deeds"
            elif job == "life2":
                kinds = {str(o.get("key")) for o in getattr(gp, "R17", None).desk_options(p, {"week": self.week, "prices": gp.PLAY["prices"]})}
                if "home_life" in kinds:
                    if p.pets == 0 and self.week >= 6 and p.cash >= self.reserve() + 300:
                        self.goal = ("home_life", "cat")
                        return "home_life"
                    if p.tier >= 4 and "mealkit" not in p.subscriptions and p.path_id != "hospitality":
                        self.goal = ("home_life", "mealkit")
                        return "home_life"
        return None

    def worth(self, c, act, pay):
        """What a card is worth to a careful player, in dollars. Full meters are worth nothing more."""
        p, m = self.me, self.met
        v = float(pay)
        for k in ("cash",):
            v += float(c.get(k, 0) or 0) if act != "shift" else 0
        v += min(max(0, 30 - p.standing), float(c.get("clout", 0) or 0)) * (45 if m["clout"] < 100 else 0)
        v += min(max(0, 100 - p.credentials), float(c.get("cred", 0) or 0)) * 60
        v += float(c.get("joy", 0) or 0) * (25 if m["joy"] < 100 else 4)
        v += float(c.get("passive_weekly", 0) or 0) * max(1, 30 - self.week)
        v += float(c.get("bonus_hours", 0) or 0) * self.hour_worth + float(c.get("draw", 0) or 0) * 40
        burn = p.count_burnout_hangry()
        v += min(max(0, p.count_clutter()), float(c.get("shred", 0) or 0)) * (120 if burn else 60)
        v -= float(c.get("burnout_cost", 0) or 0) * 180 + (180 if c.get("clutter") == "burnout" else 0)
        return v

    def card_value(self, c, p, left, hours_spent):
        """Dollars an hour for one card the game offers; below zero means never."""
        score, idx, act, payload, ch, cc = c
        card = payload if isinstance(payload, dict) else {}
        if act in ("skip", "reckless"):
            return -1
        if cc and p.cash - cc < self.reserve() * 0.4 and act != "clutter":
            return -1
        if act == "promise":
            return 9000 if payload["due"] <= self.week else 5000
        if act == "milestone":
            return 4000 if p.cash - cc >= self.reserve() else -1
        if act == "network" and not self.clouted:
            return 3000
        if act == "clutter":
            return {"overdue_bill": 60, "hangry": 200}.get(card.get("id"), 25)
        if act == "aim":
            v = 90.0
        elif act == "item":
            v = 150.0
        elif act == "study":
            hand = p.hand[idx] if idx >= 0 else {}
            v = self.worth(dict(hand, cred=card.get("cred", 0) + 1), act, 0) - cc
        elif act == "shift":
            v = self.worth(card, act, self.gp.DECK.shift_pay(p, card, p.path["shift_pay"][p.tier - 1])) + 20
        else:
            v = self.worth(card, act, 0)
        return v / max(0.5, ch)

    def pick(self, p, candidates, hours, hours_spent, max_spendable, data, prices, deeds_by_id, shift_pay):
        gp = self.gp
        wk = int(gp.PLAY["week"])
        left = max(0, hours - hours_spent)
        if wk != self.week:
            self.week = wk
            self.clouted = False
            self.plan_week(hours)
            self.night = False
            self.traded = not self.shares
            m = gp.PLAY.get("menu") or {}
            if wk > 9:
                for c in m.get("hand_cards") or []:
                    if c.get("type") in ("clutter", "rival", "move"):
                        continue
                    self.stat["hand"] += 1
                    if c.get("disabled") and any(x in str(c.get("disabled_reason")) for x in FULL):
                        self.stat["dead"] += 1
                    if c.get("disabled"):
                        self.stat["unplay"] += 1
        self.stat["tier_week"].setdefault(p.tier, wk)
        job = self.desk_job(p, left, data)
        if job:
            return self.gdk.desk_pick(job)
        trade_h = 0
        if not self.traded:
            trade_h, _ = gp.DESK.stocks_cost(p, {"week": wk, "nx": None, "rem": left})
        room = left - trade_h
        ok = []
        for c in candidates:
            h = c[4] + (4 if c[2] == "reckless" else 0)
            if h > room:
                continue
            ok.append(c)
        choice = None
        if self.careful:
            self.met = p.meters(data, prices, deeds_by_id)
            self.hour_worth = p.path["shift_pay"][p.tier - 1] / float(max(4, p.path["shift_hours"][p.tier - 1]))
            rated = [(self.card_value(c, p, left, hours_spent), -i, c) for i, c in enumerate(ok)]
            rated = [r for r in rated if r[0] > 0]
            if rated and room >= 4 and getattr(p, "extra_shift_week", 0) != wk and max(rated)[0] < self.hour_worth * 0.95:
                self.goal = ("career", "2")               # the extra shift pays better by the hour than what is left in the hand
                return self.gdk.desk_pick("career")
            if rated:
                choice = max(rated, key=lambda r: (r[0], r[1]))[2]
            else:
                if room >= 4 and getattr(p, "extra_shift_week", 0) != wk:
                    self.goal = ("career", "2")
                    return self.gdk.desk_pick("career")
                if room >= 3 and p.credentials < 100 and p.cash >= 25 + self.reserve() and getattr(p, "night_study_week", 0) != wk:
                    self.goal = ("career", "3")
                    return self.gdk.desk_pick("career")
        else:
            choice = next((c for c in ok if c[2] not in ("skip", "reckless")), None)
            if choice is None and room >= 4 and getattr(p, "extra_shift_week", 0) != wk:
                self.goal = ("career", "2")
                return self.gdk.desk_pick("career")
        if choice is not None:
            if choice[2] == "network" or (isinstance(choice[3], dict) and choice[3].get("clout", 0) > 0 and choice[2] in ("signature", "perk")):
                self.clouted = True
            return choice
        if not self.traded:
            self.traded = True
            jobs = self.plan_shares()
            if jobs and left >= trade_h and (trade_h == 0 or sum(n * prices[t] for _, t, n in jobs) >= 200):
                self.goal = ("stocks", jobs)
                return self.gdk.desk_pick("stocks")
        return None


# ================================================================ one season
def load_engine(folder):
    sys.path.insert(0, folder)
    os.chdir(folder)
    import grindline_play as gp
    return gp


def season(seed, style="careful", diff="thick", mode="standard_36", path=None, rules="0800", dice="system", switches=None,
           create=True, trace=None, folder=None, keep=False, finish=False, road=None, build=None, people=1, rivals=True):
    """Play one whole season and return a dict of what happened. Same seed and options, same season."""
    import grindline_play as gp
    import contextlib
    import grindline_board as gb
    here = folder or os.path.dirname(os.path.abspath(gp.__file__))
    J = lambda n: json.load(open(os.path.join(here, n), encoding="utf-8"))
    bot = Bot(gp, style, seed, trace)
    bot.finish, bot.road = finish, road
    if build == "ordinary":                      # the career's own six points, two feats by a draw, and a draw at every promotion
        import grindline_skills080 as sk80
        bot.ordinary = True
        doc = sk80.load(folder)
        build = {"skills": doc["starter_packs"][path or PATHS[seed % len(PATHS)]], "feats": random.Random(f"feats:{seed}").sample([f["id"] for f in doc["feats"]], 2)}
    if isinstance(build, dict):
        bot.no_ability, bot.no_picks = build.get("no_ability"), build.get("no_picks")
    say, ask, pick = bot.say, bot.answer, bot.pick
    if people > 1:                                # 0.8.1: a bot for every chair a person takes. Each one answers only its own windows
        crew = [bot] + [Bot(gp, style, seed + 7919 * i, trace) for i in range(1, people)]
        for b in crew[1:]:
            b.finish, b.road = False, road
        def _whose():
            t = gp.PLAY.get("table")
            q = t.seat(t.now) if t is not None and t.now is not None else None
            return crew[q.i if q is not None else 0]
        ask, pick, create = (lambda *a, **k: _whose().answer(*a, **k)), (lambda *a, **k: _whose().pick(*a, **k)), False
    gp.PLAY["table"] = None
    data = gp.load_data(os.path.join(here, "grindline_data.json"))
    path = path or PATHS[seed % len(PATHS)]
    gp.PLAY.update({"on": True, "auto": False, "path": path, "dice": dice, "log": [], "win": None, "menu": None, "text_front": False,
                    "split_commute": False, "on_event": None, "on_menu": None,
                    "person": {"skills_on": False} if build == "off" else dict(build or {}),
                    "start_bonus": {"story": 400, "thick": 0, "master": -100}[diff]})
    gp.PLAY["gear_names"] = {g["id"]: g["name"] for g in data["gear"]}
    gp.SEEN.clear(); gp.VUSED.clear(); gp.BRINK.clear(); gp.TUNE.clear()
    gp.VRNG = random.Random(seed * 31 + 7)
    gp.VOICE = J("grindline_voice.json")
    gp.say, gp.ask, gp.input = say, ask, (lambda *a: "")
    gp.human_pick = pick
    import grindline_heart, grindline_shop, grindline_deck, grindline_news, grindline_062_systems, grindline_desk
    import grindline_squares, grindline_property, grindline_travellers, grindline_lottery, grindline_modes, grindline076
    for b in ([bot] if people < 2 else crew):
        b.gdk = grindline_desk
    gp.HEART = grindline_heart.Heart(grindline_heart.load(), seed, diff, say=say, ask=ask, auto=False)
    gp.SHOP = grindline_shop.Shop(J("grindline_shop.json"), seed, say=say, ask=ask, auto=False)
    deck_doc = J("grindline_deck.json")
    gp.DECK = grindline_deck.Deck(deck_doc, data, seed, say=say, ask=ask, auto=False)
    gp.apply_deck_tuning(data, diff)
    if create:                                  # the six creation steps of the window: first offer, two best rares, the flask
        import grindline_welcome072 as wf
        flow = wf.WelcomeFlow(data, deck_doc, seed=seed, default_path=path, default_diff=diff)
        rares = sorted(flow.wiz.dealt_rares, key=lambda c: -gp.DECK.val(c)) if bot.careful else list(flow.wiz.dealt_rares)
        flow.wiz.state["rare_ids"] = [c["id"] for c in rares[:2]]
        orig = gp.DECK.setup

        def setup(players):
            orig(players)
            me = next(q for q in players if getattr(q, "human", False))
            wf.apply_to_human(me, flow.wiz, deck_obj=gp.DECK, shop_obj=gp.SHOP)
            wf.wrap_interview_bonus(gp.SHOP, me)
        gp.DECK.setup = setup
    vhd = J("grindline_voice_hd.json")
    gp.HEART.V = gp.DECK.V = vhd
    if people > 1:
        import grindline_table081 as t81, grindline_welcome072 as wf
        i0 = PATHS.index(path)
        ppl = [{"name": n, "path": PATHS[(i0 + i) % len(PATHS)], "person": dict(gp.PLAY["person"])} for i, n in enumerate(("Casey", "Sam Reed", "Robin", "Ali")[:people])]
        flows = [wf.WelcomeFlow(data, deck_doc, seed=t81.seed_for(seed, i), default_path=q["path"], default_diff=diff) for i, q in enumerate(ppl)]
        for f in flows:
            f.wiz.state["rare_ids"] = [c["id"] for c in sorted(f.wiz.dealt_rares, key=lambda c: -gp.DECK.val(c))[:2]]

        def _monday(s, week, dat):
            if getattr(s.p, "cc_state", None):
                wf.rescale_starting_rares(s.p, week)
                if week > 1:
                    s.p.cash = float(s.p.cash) + int(getattr(s.p, "cc_weekly_rebate", 0) or 0)
        gp.PLAY["rival_docs"] = data["rivals"]
        gp.PLAY["table"] = t81.Table(gp, t81.belongings(gp, ppl, seed, diff, say, ask, False, here, vhd, flows), rivals=rivals, on_turn=_monday)
    gp.apply_060_rules(data, on=True)
    gp.NEWS = grindline_news.NewsEngine(grindline_news.load_herald(here), None, seed, enabled=True, say=say, ask=ask, auto=False)
    gp.SYS062 = grindline_062_systems.Systems062(seed=seed, enabled=True, season_mode="standard", say=say, ask=ask, auto=False)
    gp.DESK = grindline_desk.Desk(data, sys062=gp.SYS062, shop=gp.SHOP, say=say, ask=ask)
    gp.SHORTCUT_RULE = gb.shortcut_rule(here)
    gp.SC_RNG = random.Random(seed * 733 + 5)
    gp.SQUARES = grindline_squares.Squares(grindline_squares.load(here), seed, say=say, ask=ask, auto=False, difficulty=diff, desk=gp.DESK)
    gp.PROPERTY = grindline_property.Property(grindline_property.load(here), seed, say=say, ask=ask, auto=False, difficulty=diff)
    grindline_travellers.SEASON_HOLIDAY = False
    gp.TRAVELLERS = grindline_travellers.Travellers(grindline_travellers.load(here), seed, say=say, ask=ask, auto=False, difficulty=diff)
    gp.LOTTERY = grindline_lottery.Lottery(grindline_lottery.load(here), seed, say=say, ask=ask, auto=False)
    grindline_modes.apply_mode(gp, data, mode)
    gp.EXPANSIONS = {}
    if os.environ.get("BOT_EXPANSIONS"):              # 0.8.3: BOT_EXPANSIONS=seasons plays with the expansions named
        import grindline_expansions as gx
        gp.EXPANSIONS = gx.start(gx.parse(os.environ["BOT_EXPANSIONS"]), here=here, seed=seed, desk=gp.DESK, squares=gp.SQUARES, say=say, ask=ask, auto=False,
                                 season_mode=(data.get("meta") or {}).get("mode_id"))
    gp.G076 = grindline076.install(gp, data=data, here=here, seed=seed, diff=diff, auto=False, say=say, ask=ask, legacy=False,
                                   family="family_table" in os.environ.get("BOT_EXPANSIONS", ""), roles=True)
    gp.BRINK_ON = True
    if os.path.exists(os.path.join(here, "grindline_rules0717.py")):
        import grindline_rules0717 as r17
        if switches:
            import grindline_rulings0717 as rl
            rl.OVERRIDES = dict(switches)
        r17.install(gp, data, seed, diff, family="family_table" in os.environ.get("BOT_EXPANSIONS", ""), auto=False, say=say, ask=ask, here=here, on=(rules in EDITIONS),
                    **({"edition": EDITIONS[rules]} if EDITIONS.get(rules) else {}))
    if not hasattr(gp, "_bots_ticker"):
        gp._bots_ticker = gp.ticker_open

    def ticker_open(week, dat):                 # the window does these two things every Monday (grindline3d.py)
        me = gp.PLAY.get("me")
        if me is not None and getattr(me, "cc_state", None):
            import grindline_welcome072 as wf
            wf.rescale_starting_rares(me, week)
            if week > 1:
                me.cash = float(me.cash) + int(getattr(me, "cc_weekly_rebate", 0) or 0)
        return gp._bots_ticker(week, dat)
    gp.ticker_open = ticker_open
    with open(os.devnull, "w") as nul, contextlib.redirect_stdout(nul):
        res = gp.run_season(data, gp.parse_layers("all"), random.Random(seed))
    if people > 1:
        t = gp.PLAY["table"]
        t.sit(t.people()[0])
    me = gp.PLAY["me"]
    pr, dd = gp.PLAY["prices"], gp.PLAY["deeds_by_id"]
    m = me.meters(data, pr, dd)
    k = getattr(me, "k401", None)
    mk = getattr(gp, "R17", None).get("market") if getattr(gp, "R17", None) is not None else None
    n = sum(1 for _ in [0])
    out = {"seed": seed, "path": path, "style": style, "diff": diff, "win": res["winner"] == "You", "winner": res["winner"],
           "road": res["win_cond"], "week": res["win_week"], "cash": round(me.cash), "nw": round(m["net_worth"]),
           "meters": [m["bankroll"], m["clout"], m["credentials"], m["joy"]], "tier": me.tier,
           "k401": mk.net_worth(me) if (mk is not None and k) else 0, "shares": round(me.portfolio_value(pr)),
           "broke": me.bankruptcies, "kept": len(gp.HEART.kept), "broken": len(gp.HEART.broken), "dream": gp.HEART.milestone,
           "deeds": len(me.deeds), "lots": len(gp.PROPERTY.lots_of(me)), "passive": round(me.passive_weekly),
           "clinic": sum(1 for x in gp.G076.clinic_log if x[1] == "You"),
           "unknown": dict(bot.unknown), "asked": bot.asked, **bot.stat}
    if keep:
        out["_bot"] = bot
    if people > 1:
        out["persons"] = [{"name": s.name, "won": s.name == res["winner"], "nw": round(s.p.net_worth(pr, dd)), "tier": s.p.tier, "k401": s.p.k401["you_total"], "mail": len(s.mail),
                           "dream": s.heart.milestone, "promises": len(s.heart.kept) + len(s.heart.broken), "asked": crew[s.i].asked, "unknown": dict(crew[s.i].unknown)} for s in t.seats]
    return out


def _job(a):
    try:
        return season(**a)
    except Exception as exc:
        import traceback
        return {"seed": a["seed"], "style": a["style"], "error": f"{type(exc).__name__}: {exc}", "tb": traceback.format_exc()[-1500:]}


def _init(folder):
    load_engine(folder)


# ================================================================ tables
def pct(x, n):
    return 100.0 * x / n if n else 0.0


def med(v):
    v = [x for x in v if x is not None]
    return st.median(v) if v else 0


def summary(rows):
    good = [r for r in rows if not r.get("error")]
    n = len(good)
    wins = [r for r in good if r["win"]]
    hand = sum(r["hand"] for r in good)
    return {"n": n, "errors": len(rows) - n, "win": pct(len(wins), n), "no_winner": pct(sum(1 for r in good if not r["winner"]), n),
            "win_week": med([r["week"] for r in good if r["winner"]]), "my_week": med([r["week"] for r in wins]),
            "roads": {k: pct(v, len(wins)) for k, v in collections.Counter(r["road"] for r in wins).most_common()},
            "lost_to": {str(k): pct(v, n) for k, v in collections.Counter(
                (r["winner"].split()[0] + " " + str(r["road"])) for r in good if r["winner"] and not r["win"]).most_common(4)},
            "k401": med([r["k401"] for r in good]), "nw": med([r["nw"] for r in good]), "broke": pct(sum(1 for r in good if r["broke"]), n),
            "dead": pct(sum(r["dead"] for r in good), hand), "unplay": pct(sum(r["unplay"] for r in good), hand),
            "t4": med([r["tier_week"].get(4, r["tier_week"].get("4")) for r in good]),
            "t5": med([r["tier_week"].get(5, r["tier_week"].get("5")) for r in good]),
            "t6": med([r["tier_week"].get(6, r["tier_week"].get("6")) for r in good]),
            "by_path": {p: pct(sum(1 for r in good if r["path"] == p and r["win"]), sum(1 for r in good if r["path"] == p)) for p in PATHS}}


ROAD_SHORT = {"Four-Meter Finish": "four", "Early Retirement": "retire", "Corner Office": "corner", "Polymath": "poly",
              "Market Singularity": "market"}


def line(label, s):
    e = math.sqrt(max(0.0, s["win"] * (100 - s["win"])) / max(1, s["n"]))
    roads = " ".join(f"{ROAD_SHORT.get(k, k)} {v:.0f}" for k, v in s["roads"].items())
    return (f"| {label} | {s['n']} | {s['win']:.0f} ±{e:.0f} | {s['my_week']:g} | {s['win_week']:g} | {s['no_winner']:.0f} | {roads} | "
            f"${s['k401']:,.0f} | ${s['nw']:,.0f} | {s['dead']:.0f} | {s['t4']:g}/{s['t5']:g}/{s['t6']:g} | {s['broke']:.0f} |")


HEAD = ("| cell | seasons | you win % | your win week | any win week | no winner % | roads, % of your wins | 401k at the end | "
        "net worth at the end | dead cards after week 9, % | Tier 4/5/6 week | went broke % |\n"
        "|---|---|---|---|---|---|---|---|---|---|---|---|")


def run(cells, n, seed0, procs, folder, base):
    """cells: [(label, {season options})]. Returns {label: rows}."""
    jobs, where = [], []
    for label, opt in cells:
        for i in range(n):
            jobs.append(dict(base, **opt, seed=seed0 + i))
            where.append(label)
    out = {label: [] for label, _ in cells}
    if procs <= 1:
        _init(folder)
        res = map(_job, jobs)
        for label, r in zip(where, res):
            out[label].append(r)
        return out
    with mp.get_context("fork").Pool(procs, initializer=_init, initargs=(folder,)) as pool:
        for label, r in zip(where, pool.imap(_job, jobs, chunksize=8)):
            out[label].append(r)
    return out


def parse_switches(t):
    out = {}
    for part in str(t or "").split(","):
        if part.strip():
            k, _, v = part.partition("=")
            try:
                out[k.strip()] = json.loads(v) if v else True
            except ValueError:
                out[k.strip()] = {"on": True, "off": False}.get(v.strip().lower(), v.strip())
    return out


def main():
    ap = argparse.ArgumentParser(description="Bot seasons in the live human seat")
    ap.add_argument("--styles", default="careful,careful_noshares,casual", help="comma list: " + ", ".join(STYLES))
    ap.add_argument("--diffs", default="thick", help="comma list: story, thick, master")
    ap.add_argument("--modes", default="36", help="comma list: 36, 48, 24")
    ap.add_argument("--rules", default="0800", help="0800 (now), 0718, 0717 (0.7.17 r2), 0717first (the first 0.7.17), 0716; a comma list plays several")
    ap.add_argument("--n", type=int, default=160, help="seasons in a cell (careers take turns, so use a multiple of 8)")
    ap.add_argument("--seed", type=int, default=1000, help="first seed; a cell plays seed .. seed+n-1")
    ap.add_argument("--procs", type=int, default=3)
    ap.add_argument("--path", default=None, help="one career for every season")
    ap.add_argument("--dice", default="system", choices=["system", "own"])
    ap.add_argument("--set", default="", help="rulings switches, for example win_hold=off,master_squeeze=on")
    ap.add_argument("--dir", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), help="the game folder to play")
    ap.add_argument("--careers", action="store_true", help="also print the win rate of each career")
    ap.add_argument("--out", default=None, help="save every season as JSON")
    ap.add_argument("--trace", type=int, default=None, help="play one seed and print every window and answer")
    a = ap.parse_args()
    folder = os.path.abspath(a.dir)
    sw = parse_switches(a.set)
    base = {"dice": a.dice, "path": a.path, "switches": sw, "folder": folder}
    styles, diffs, modes, rules = (x.split(",") for x in (a.styles, a.diffs, a.modes, a.rules))
    if a.trace is not None:
        load_engine(folder)
        t = []
        r = season(a.trace, styles[0], diffs[0], MODES.get(modes[0], modes[0]), rules=rules[0], trace=t, **base)
        print("\n".join(t))
        print(json.dumps(r))
        return
    cells = []
    for ru in rules:
        for mo in modes:
            for d in diffs:
                for s in styles:
                    cells.append((" ".join([s, d, mo] + ([ru] if len(rules) > 1 else [])),
                                  {"style": s, "diff": d, "mode": MODES.get(mo, mo), "rules": ru}))
    t0 = time.time()
    res = run(cells, a.n, a.seed, a.procs, folder, base)
    print(f"seeds {a.seed} to {a.seed + a.n - 1}, {a.n} seasons a cell, careers in turn, switches {sw or 'as in the file'}, "
          f"{time.time() - t0:.0f} s\n")
    print(HEAD)
    unk = collections.Counter()
    for label, _ in cells:
        s = summary(res[label])
        print(line(label, s))
        for r in res[label]:
            for k, v in (r.get("unknown") or {}).items():
                unk[k] += v
    print()
    for label, _ in cells:
        s = summary(res[label])
        print(f"{label}: you lose to " + ", ".join(f"{k} {v:.0f}%" for k, v in s["lost_to"].items()))
        if a.careers:
            print("   careers: " + ", ".join(f"{k} {v:.0f}" for k, v in s["by_path"].items()))
        bad = [r for r in res[label] if r.get("error")]
        if bad:
            print(f"   {len(bad)} seasons stopped with an error, the first: seed {bad[0]['seed']} {bad[0]['error']}\n{bad[0]['tb']}")
    if unk:
        print("windows the bots have no plan for (they left them): " + ", ".join(f"{k} {v}" for k, v in unk.most_common(12)))
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump(res, f)


if __name__ == "__main__":
    main()

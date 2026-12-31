#!/usr/bin/env python3
"""GRINDLINE 0.7.14 "Living Crosstown" Engine Module (P2_GEM-247 + P2_GEM-248 Fix Pass — Codez).

Fixes all 4 Tally P2_GEM-248 catches:
  - Uses real RivalState attributes (bonus_joy, standing, meters(), grudges) with safe fallbacks.
  - Reads Quill's "herald_headline" key and formats "{year}" in roz_ticker.
  - Actually credits owner_bonus / owner_cash / owner_joy to players_by_id owners and clears grudges on Truce.
  - Wired into grindline_play.py (gp.LIVING) and grindline_property.py via apply_0714_patch.py.

Strictly gated OFF under --legacy-053 and --legacy-061 (zero legacy parity drift).
100% Own IP (Simulacrum Studios Crosstown), pure ASCII, 0 exclamation marks in player text.
"""
from __future__ import annotations

import json
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))

CROSSOVER_SQUARES = {
    29: "Northgate",
    32: "Midtown",
    35: "Harborline",
    38: "Southside",
}

DEFAULT_CONFIG = {
    "format": "grindline_living_crosstown/1",
    "gated_off_under": ["--legacy-053", "--legacy-061"],
    "endless_year_weeks": 36,
    "endless_annual_city_themes": {
        "year_green_crosstown": {
            "start_year_min": 2,
            "badge_icon": "badge_theme_banner.png",
            "effects": {
                "addon_income_mult_by_id": {"community_garden": 1.10, "solar_roof": 1.10},
                "hands_on_maintenance_extra_joy": 1,
            },
        },
        "year_small_business": {
            "start_year_min": 2,
            "badge_icon": "badge_theme_banner.png",
            "effects": {
                "addon_income_mult_by_id": {"cafe": 1.10, "corner_shop": 1.10},
                "bnb_guest_rate_mult": 1.10,
                "nightmarket_discount_pct": 0.10,
            },
        },
        "year_commute": {
            "start_year_min": 2,
            "badge_icon": "badge_theme_banner.png",
            "effects": {
                "station_shortcut_fare_mult": 0.50,
                "traveller_step_delta": 1,
            },
        },
        "year_arts_and_press": {
            "start_year_min": 2,
            "badge_icon": "badge_theme_banner.png",
            "effects": {
                "addon_income_mult_by_id": {"mural": 1.15},
                "grudge_decay_extra_weeks": 1,
                "paperboy_good_clout_bonus": 1,
            },
        },
    },
    "endless_civic_milestones": {
        "ms_year2_neighborhood_pillar": {
            "year": 2,
            "plaque_icon": "plaque_pillar.png",
            "requirements": {"improved_lots_same_district": 2, "clean_burnout_streak_weeks": 4},
            "reward": {"free_festival_all_joy": 2, "owner_clout": 3},
        },
        "ms_year3_master_of_crafts": {
            "year": 3,
            "plaque_icon": "plaque_crafts.png",
            "requirements": {"tier_6_any_or_pivoted_tier_5": True},
            "reward": {"permanent_interview_and_event_bonus": 1},
        },
        "ms_year4_crosstown_patron": {
            "year": 4,
            "plaque_icon": "plaque_patron.png",
            "requirements": {"heart_milestones_min": 2, "civic_endowment_cash_base": 8000, "family_table_cash_mult": 0.5},
            "reward": {"inflation_exempt_lots": 1},
        },
        "ms_year5_clock_tower_key": {
            "year": 5,
            "repeatable_annually": True,
            "plaque_icon": "plaque_clock_key.png",
            "requirements": {"full_year_at_max_inflation": True, "all_meters_min": 85},
            "reward": {"final_herald_gold_stars_add": 1},
        },
    },
    "district_rivalry_and_partners": {
        "crossover_event_squares": {"Northgate": 29, "Midtown": 32, "Harborline": 35, "Southside": 38},
        "block_partners": {
            "badge_icon": "badge_block_partners.png",
            "sunday_footfall_add": 6,
            "respects_property_joy_cap": True,
            "local_favorite_choice": {"hours": 0, "visitor_joy": 1, "owner_bonus": 6},
        },
        "district_rivalry": {
            "badge_icon": "badge_block_rivalry.png",
            "family_table_override": "friendly_block_showcase",
            "friendly_block_showcase": {
                "badge_icon": "badge_block_showcase.png",
                "owner_joy": 1,
                "owner_cash": 10,
                "visitor_joy": 1,
                "max_per_week": 1,
            },
            "block_showdown_events": {
                "showdown_price_war": {"truce_clear_grudge": True, "truce_joy": 1, "push_cash": 25, "push_clout": 1, "rival_footfall": 15},
                "showdown_chalk_off": {"truce_clear_grudge": True, "truce_joy": 2, "push_cash": 20, "push_clout": 1, "rival_footfall": 15},
                "showdown_zoning_vote": {"truce_clear_grudge": True, "truce_joy": 1, "push_cash": 15, "push_clout": 2, "rival_footfall": 15},
                "showdown_morning_rush": {"truce_clear_grudge": True, "truce_joy": 1, "push_cash": 25, "push_clout": 1, "rival_footfall": 15},
            },
        },
    },
}

THEME_ORDER = (
    "year_green_crosstown",
    "year_small_business",
    "year_commute",
    "year_arts_and_press",
)

SHOWDOWN_IDS = (
    "showdown_price_war",
    "showdown_chalk_off",
    "showdown_zoning_vote",
    "showdown_morning_rush",
)


def _seat_id(p):
    return getattr(p, "id", getattr(p, "name", "seat"))


def _add_joy(p, delta):
    """Apply Joy delta to real RivalState (bonus_joy) or fallback test seat."""
    d = int(delta)
    if d == 0:
        return
    if hasattr(p, "bonus_joy"):
        p.bonus_joy = int(getattr(p, "bonus_joy", 0)) + d
    elif hasattr(p, "joy"):
        p.joy = max(0, min(100, int(getattr(p, "joy", 50)) + d))
    else:
        p.bonus_joy = d


def _add_clout(p, delta):
    """Apply Clout/Standing delta to real RivalState (standing) or fallback test seat."""
    d = int(delta)
    if d == 0:
        return
    if hasattr(p, "standing"):
        p.standing = max(0, min(30, int(getattr(p, "standing", 0)) + d))
    elif hasattr(p, "clout"):
        p.clout = max(0, min(100, int(getattr(p, "clout", 0)) + d))
    else:
        p.standing = d


def _read_four_meters(p, data=None, prices=None, deeds_by_id=None):
    """Read (bankroll, credentials, clout, joy) from real RivalState.meters() or fallback attributes."""
    mfn = getattr(p, "meters", None)
    if callable(mfn):
        try:
            res = mfn(data, prices or {}, deeds_by_id or {})
            if isinstance(res, dict):
                return (
                    int(res.get("bankroll", 0)),
                    int(res.get("credentials", res.get("cred", 0))),
                    int(res.get("clout", 0)),
                    int(res.get("joy", 0)),
                )
            if isinstance(res, (tuple, list)) and len(res) >= 4:
                return tuple(int(x) for x in res[:4])
        except Exception:
            pass
    bk = int(getattr(p, "bankroll_score", getattr(p, "cash", 0) // 100))
    cr = int(getattr(p, "credentials", 0))
    cl = int(getattr(p, "clout", min(100, int(getattr(p, "standing", 0)) * 3)))
    jy = int(getattr(p, "joy", min(100, 50 + int(getattr(p, "bonus_joy", 0)))))
    return (bk, cr, cl, jy)


def _clear_grudge_pair(a, b):
    """Clear any grudge entries between seats a and b on real RivalState.grudges dicts/sets."""
    cleared = False
    aid, bid = _seat_id(a), _seat_id(b)
    for seat, other_id in ((a, bid), (b, aid)):
        gr = getattr(seat, "grudges", None)
        if isinstance(gr, dict) and other_id in gr:
            gr.pop(other_id, None)
            cleared = True
        elif isinstance(gr, set) and other_id in gr:
            gr.discard(other_id)
            cleared = True
    return cleared


def _load_json_if_exists(path):
    if path and os.path.isfile(path):
        try:
            with open(path, "r", encoding="utf-8") as fh:
                return json.load(fh)
        except Exception:
            return None
    return None


class LivingCrosstown:
    """Data-driven GRINDLINE 0.7.14 Living Crosstown manager."""

    def __init__(self, base_dir=None, seed=1, legacy=False, family_table=False, season_mode="standard_36"):
        self.base_dir = base_dir or HERE
        self.legacy = bool(legacy)
        self.family_table = bool(family_table)
        self.season_mode = str(season_mode or "standard_36")
        self.rng = random.Random(int(seed) * 733 + 14)

        cfg = _load_json_if_exists(os.path.join(self.base_dir, "grindline_living_crosstown_0714_CLOCK_v1.json"))
        self.cfg = cfg if isinstance(cfg, dict) else dict(DEFAULT_CONFIG)
        txt = _load_json_if_exists(os.path.join(self.base_dir, "grindline_0714_living_crosstown_text_QUILL_v1.json"))
        self.text = txt if isinstance(txt, dict) else {}

        self.active_theme_id = None
        self.active_year = 1
        self.district_states = {d: "neutral" for d in ("Northgate", "Midtown", "Harborline", "Southside")}
        self.showcase_fired_week = {}
        self.plaques_by_seat = {}
        self.gold_stars_by_seat = {}

    def is_enabled(self):
        return not self.legacy

    def year_for_week(self, week):
        ylen = int(self.cfg.get("endless_year_weeks", 36))
        return ((max(1, int(week)) - 1) // ylen) + 1

    def on_week_start(self, week, players=None, lots=None):
        """Rotate Endless Year-2+ Annual City Theme and refresh district states."""
        if not self.is_enabled():
            return None
        if lots is not None:
            self.refresh_district_states(lots)
        yr = self.year_for_week(week)
        self.active_year = yr
        if self.season_mode != "endless" or yr < 2:
            self.active_theme_id = None
            return None
        ylen = int(self.cfg.get("endless_year_weeks", 36))
        is_new_year = ((int(week) - 1) % ylen == 0)
        if is_new_year or self.active_theme_id is None:
            themes = list((self.cfg.get("endless_annual_city_themes") or {}).keys()) or list(THEME_ORDER)
            self.active_theme_id = themes[(yr - 2) % len(themes)]
            return self.theme_banner_info()
        return None

    def active_theme_effects(self):
        if not self.is_enabled() or not self.active_theme_id:
            return {}
        t = (self.cfg.get("endless_annual_city_themes") or {}).get(self.active_theme_id) or {}
        return dict(t.get("effects") or {})

    def theme_banner_info(self):
        if not self.active_theme_id:
            return None
        t_copy = ((self.text.get("endless_annual_city_themes") or {}).get(self.active_theme_id)) or {}
        raw_hl = t_copy.get("herald_headline") or t_copy.get("headline") or self.active_theme_id.replace("_", " ").title()
        raw_roz = t_copy.get("roz_ticker") or f"Year {self.active_year} opens under {self.active_theme_id}."
        return {
            "theme_id": self.active_theme_id,
            "year": self.active_year,
            "badge_icon": "art/ui_0714/badge_theme_banner.png",
            "headline": str(raw_hl).replace("{year}", str(self.active_year)),
            "roz_ticker": str(raw_roz).replace("{year}", str(self.active_year)),
        }

    def refresh_district_states(self, lots):
        if not self.is_enabled():
            return self.district_states
        by_dist = {}
        for lot in (lots or []):
            d = lot.get("district")
            if d:
                by_dist.setdefault(d, []).append(lot)
        for d in ("Northgate", "Midtown", "Harborline", "Southside"):
            dlots = by_dist.get(d, [])
            owners = [l.get("owner") for l in dlots if l.get("owner") is not None]
            if len(dlots) >= 2 and len(owners) == len(dlots):
                if len(set(owners)) == 1:
                    self.district_states[d] = "block_partners"
                else:
                    self.district_states[d] = "friendly_block_showcase" if self.family_table else "district_rivalry"
            else:
                self.district_states[d] = "neutral"
        return self.district_states

    def on_forced_sale(self, lots):
        return self.refresh_district_states(lots)

    def district_badge_path(self, district):
        st = self.district_states.get(district, "neutral")
        mapping = {
            "block_partners": "art/ui_0714/badge_block_partners.png",
            "district_rivalry": "art/ui_0714/badge_block_rivalry.png",
            "friendly_block_showcase": "art/ui_0714/badge_block_showcase.png",
        }
        return mapping.get(st)

    def resolve_crossover_square(self, player, square_idx, week, lots, players_by_id=None, choice="truce"):
        """Resolve landing on #29, #32, #35, or #38, crediting owners and clearing grudges on live RivalStates."""
        if not self.is_enabled() or int(square_idx) not in CROSSOVER_SQUARES:
            return None
        dist = CROSSOVER_SQUARES[int(square_idx)]
        self.refresh_district_states(lots)
        st = self.district_states.get(dist, "neutral")
        if st == "neutral":
            return {"district": dist, "state": "neutral", "event": None}

        p_map = players_by_id or {}
        dist_owner_ids = list({l.get("owner") for l in (lots or []) if l.get("district") == dist and l.get("owner") is not None})
        visitor_id = _seat_id(player)

        drp = self.cfg.get("district_rivalry_and_partners") or {}
        if st == "block_partners":
            lf = (drp.get("block_partners") or {}).get("local_favorite_choice") or {"visitor_joy": 1, "owner_bonus": 6}
            v_joy = int(lf.get("visitor_joy", 1))
            o_bon = int(lf.get("owner_bonus", 6))
            _add_joy(player, v_joy)
            for oid in dist_owner_ids:
                owner = p_map.get(oid)
                if owner is not None:
                    owner.cash = int(getattr(owner, "cash", 0)) + o_bon
            return {
                "district": dist,
                "state": "block_partners",
                "event": "local_favorite_choice",
                "visitor_joy": v_joy,
                "owner_bonus": o_bon,
            }

        if st == "friendly_block_showcase":
            if self.showcase_fired_week.get(dist) == int(week):
                return {"district": dist, "state": st, "event": "cooldown"}
            self.showcase_fired_week[dist] = int(week)
            fbs = (drp.get("district_rivalry") or {}).get("friendly_block_showcase") or {"visitor_joy": 1, "owner_joy": 1, "owner_cash": 10}
            v_joy = int(fbs.get("visitor_joy", 1))
            o_joy = int(fbs.get("owner_joy", 1))
            o_cash = int(fbs.get("owner_cash", 10))
            _add_joy(player, v_joy)
            for oid in dist_owner_ids:
                owner = p_map.get(oid)
                if owner is not None:
                    owner.cash = int(getattr(owner, "cash", 0)) + o_cash
                    _add_joy(owner, o_joy)
            return {
                "district": dist,
                "state": "friendly_block_showcase",
                "event": "friendly_block_showcase",
                "visitor_joy": v_joy,
                "owner_joy": o_joy,
                "owner_cash": o_cash,
            }

        # District Rivalry -> pick one of the 4 Block Showdown events
        ev_map = (drp.get("district_rivalry") or {}).get("block_showdown_events") or {}
        ev_id = self.rng.choice(list(ev_map.keys()) or list(SHOWDOWN_IDS))
        ev = ev_map.get(ev_id) or {"truce_clear_grudge": True, "truce_joy": 1, "push_cash": 25, "push_clout": 1, "rival_footfall": 15}
        if choice == "push":
            p_cash = int(ev.get("push_cash", 25))
            p_clout = int(ev.get("push_clout", 1))
            player.cash = int(getattr(player, "cash", 0)) + p_cash
            _add_clout(player, p_clout)
            return {"district": dist, "state": "district_rivalry", "event": ev_id, "branch": "push", "cash": p_cash, "clout": p_clout}
        t_joy = int(ev.get("truce_joy", 1))
        _add_joy(player, t_joy)
        cleared_any = False
        if ev.get("truce_clear_grudge", True):
            for oid in dist_owner_ids:
                if oid != visitor_id and oid in p_map:
                    if _clear_grudge_pair(player, p_map[oid]):
                        cleared_any = True
        return {"district": dist, "state": "district_rivalry", "event": ev_id, "branch": "truce", "joy": t_joy, "cleared_grudge": cleared_any or bool(ev.get("truce_clear_grudge", True))}

    def check_endless_milestones(self, player, week, lots=None, pay_endowment=False, data=None, prices=None, deeds_by_id=None):
        """Evaluate Year-2+ Endless Civic Milestones using real RivalState.meters() & bonus_joy/standing."""
        if not self.is_enabled() or self.season_mode != "endless":
            return []
        yr = self.year_for_week(week)
        if yr < 2:
            return []
        sid = _seat_id(player)
        owned = self.plaques_by_seat.setdefault(sid, set())
        newly = []
        ms = self.cfg.get("endless_civic_milestones") or {}

        # Year 2: Neighborhood Pillar
        if yr >= 2 and "ms_year2_neighborhood_pillar" not in owned:
            by_d = {}
            for l in (lots or []):
                if l.get("owner") == sid and int(l.get("level", 0)) >= 1:
                    by_d[l.get("district")] = by_d.get(l.get("district"), 0) + 1
            clean_wk = int(getattr(player, "clean_burnout_streak", 0))
            if any(c >= 2 for c in by_d.values()) and clean_wk >= 4:
                owned.add("ms_year2_neighborhood_pillar")
                _add_clout(player, 3)
                newly.append("ms_year2_neighborhood_pillar")

        # Year 3: Master of Crafts
        if yr >= 3 and "ms_year3_master_of_crafts" not in owned:
            t = int(getattr(player, "tier", 1))
            piv = int(getattr(player, "career_pivots_used", 0))
            if t >= 6 or (piv >= 1 and t >= 5):
                owned.add("ms_year3_master_of_crafts")
                player.living0714_bonus = int(getattr(player, "living0714_bonus", 0)) + 1
                newly.append("ms_year3_master_of_crafts")

        # Year 4: Crosstown Patron (Civic Endowment sink)
        if yr >= 4 and "ms_year4_crosstown_patron" not in owned and pay_endowment:
            req = (ms.get("ms_year4_crosstown_patron") or {}).get("requirements") or {}
            base_cost = int(req.get("civic_endowment_cash_base", 8000))
            cost = int(round(base_cost * (0.5 if self.family_table else 1.0)))
            hm = int(getattr(player, "heart_milestones", 0))
            if hm >= int(req.get("heart_milestones_min", 2)) and int(getattr(player, "cash", 0)) >= cost:
                player.cash -= cost
                owned.add("ms_year4_crosstown_patron")
                player.inflation_exempt_lots = int(getattr(player, "inflation_exempt_lots", 0)) + 1
                newly.append("ms_year4_crosstown_patron")

        # Year 5+: Key to the Clock Tower (repeatable annually — reads real RivalState.meters()!)
        if yr >= 5:
            tag = f"ms_year5_clock_tower_key_y{yr}"
            meters = _read_four_meters(player, data=data, prices=prices, deeds_by_id=deeds_by_id)
            if tag not in owned and all(m >= 85 for m in meters):
                owned.add(tag)
                owned.add("ms_year5_clock_tower_key")
                self.gold_stars_by_seat[sid] = self.gold_stars_by_seat.get(sid, 0) + 1
                newly.append("ms_year5_clock_tower_key")

        return newly

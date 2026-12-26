#!/usr/bin/env python3
"""GRINDLINE Expansion 3: Seasons & Festivals (P2_GEM-265 — Codez)."""
from __future__ import annotations

import json
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))

SEASON_ORDER = ("season_spring", "season_summer", "season_autumn", "season_winter")
FESTIVAL_BY_SEASON = {
    "season_spring": "fest_spring_blossom",
    "season_summer": "fest_summer_carnival",
    "season_autumn": "fest_autumn_harvest",
    "season_winter": "fest_winter_lanterns",
}

DEFAULT_SEASONS_CFG = {
    "format": "grindline_exp_seasons/1",
    "meta": {"id": "exp_seasons_v1", "expansion_id": "seasons", "n": 3, "cli_flag": "--exp seasons"},
    "family_table": {"drop_counterweights": True, "free_festival_cash_fees": True},
    "festival_weeks_by_mode": {"classic_24": [6, 12, 18, 24], "standard_36": [9, 18, 27, 36], "extended_48": [12, 24, 36, 48], "endless_act_len": 9},
    "seasons": {
        "season_spring": {"act": 1, "title": "Spring", "icon": "icon_season_spring.png", "town_scene_overlays": ["town_scene_park.png"], "rhythm": {"community_garden_sunday_joy_add": 1, "first_study_card_tuition_delta": -10, "postman_cash_add": 20}, "counterweight": {"extra_mild_weather_headlines": 1, "cancelled_by_gear": ["sg_folding_umbrella"]}},
        "season_summer": {"act": 2, "title": "Summer", "icon": "icon_season_summer.png", "town_scene_overlays": ["town_scene_boats.png", "town_scene_fair.png"], "rhythm": {"ice_cream_fee_delta": -5, "addon_sunday_footfall_add_by_id": {"cafe": 5, "bnb": 5}, "free_rest_hour_discount_per_act": 1}, "counterweight": {"hangry_extra_joy_penalty": -1, "overtime_burnout_cap_wk": 2}},
        "season_autumn": {"act": 3, "title": "Autumn", "icon": "icon_season_autumn.png", "town_scene_overlays": ["town_scene_market.png"], "rhythm": {"night_study_extra_experience": 1, "promotion_interview_bonus": 1, "addon_income_mult_by_id": {"solar_roof": 1.1, "mural": 1.1}}, "counterweight": {"weekly_food_cost_delta": 5}},
        "season_winter": {"act": 4, "title": "Winter", "icon": "icon_season_winter.png", "town_scene_overlays": ["town_scene_snow.png"], "rhythm": {"heart_promise_hours_delta": -1, "heart_promise_min_hours": 1, "cozy_rest_extra_burnout_clear": 1, "weekly_draw_base_pot_add": 25}, "counterweight": {"unmaintained_lot_repair_chance_add": 0.02}},
    },
    "festivals": {
        "fest_spring_blossom": {"act": 1, "season": "season_spring", "title": "Blossom Block Fair", "icon": "fest_spring_blossom.png", "booths": {"booth_a": {"id": "seed_and_swap", "label": "Seed & Swap Booth", "hours": 2, "regular_hours_only": True, "cash_cost": 0, "effect": {"shred_clutter_or_starter": 1, "joy": 1}}, "booth_b": {"id": "career_mixer", "label": "Spring Career Mixer", "hours": 2, "regular_hours_only": True, "cash_cost": 20, "effect": {"standing": 2, "experience": 1, "next_interview_bonus": 1}}}},
        "fest_summer_carnival": {"act": 2, "season": "season_summer", "title": "Harbor Boardwalk Carnival", "icon": "fest_summer_carnival.png", "booths": {"booth_a": {"id": "ferris_wheel_sunset", "label": "Ferris Wheel Sunset", "hours": 2, "regular_hours_only": True, "cash_cost": 15, "effect": {"joy": 3, "clear_burnout": 1, "clear_grudge_on_invite": 1}}, "booth_b": {"id": "popup_sidewalk_stand", "label": "Sidewalk Pop-Up Stand", "hours": 2, "regular_hours_only": True, "cash_cost": 0, "effect": {"cash_d6_table": [40, 55, 70, 85, 100, 120], "storefront_addon_bonus_cash": 15}}}},
        "fest_autumn_harvest": {"act": 3, "season": "season_autumn", "title": "Crosstown Harvest Market", "icon": "fest_autumn_harvest.png", "booths": {"booth_a": {"id": "artisan_guild_showcase", "label": "Artisan Guild Showcase", "hours": 2, "regular_hours_only": True, "cash_cost": 25, "effect": {"credentials": 3, "clout": 2}}, "booth_b": {"id": "winterize_the_block", "label": "Winterize the Block", "hours": 2, "regular_hours_only": True, "cash_cost": 0, "effect": {"free_lot_maintenance": 1, "utility_rebate_cash": 35, "no_lot_fallback_cash": 50}}}},
        "fest_winter_lanterns": {"act": 4, "season": "season_winter", "title": "Clock Tower Lantern Night", "icon": "fest_winter_lanterns.png", "booths": {"booth_a": {"id": "wish_lantern_launch", "label": "Wish Lantern Launch", "hours": 1, "regular_hours_only": True, "cash_cost": 10, "effect": {"joy": 2, "clout": 2, "clear_burnout": 1, "free_weekly_draw_tickets": 1}}, "booth_b": {"id": "year_end_toast", "label": "Year-End Clock Toast", "hours": 0, "regular_hours_only": False, "cash_cost": 0, "effect": {"closest_heart_closeness": 1, "draw": 1}}}},
    },
}


def _sid(p):
    return getattr(p, "id", getattr(p, "name", "seat"))


def _add_joy(p, d):
    if not d:
        return
    if hasattr(p, "bonus_joy"):
        p.bonus_joy = int(getattr(p, "bonus_joy", 0)) + int(d)
    else:
        p.joy = min(100, int(getattr(p, "joy", 50)) + int(d))


def _add_clout(p, d):
    if not d:
        return
    if hasattr(p, "standing"):
        p.standing = min(30, int(getattr(p, "standing", 0)) + int(d))
    else:
        p.clout = min(100, int(getattr(p, "clout", 0)) + int(d))


class SeasonsFestivals:
    def __init__(self, base_dir=None, seed=1, enabled=True, legacy=False, family_table=False, season_mode="standard_36", **kw):
        self.base_dir = base_dir or kw.get("here") or HERE
        self.enabled = bool(enabled) and not bool(legacy)
        self.legacy = bool(legacy)
        self.family_table = bool(family_table)
        self.season_mode = str(season_mode or "standard_36")
        self.rng = random.Random(int(seed if seed is not None else 1) * 1013 + 31)

        self.cfg = dict(DEFAULT_SEASONS_CFG)
        for fn in ("exp_seasons.json", "exp_seasons_CLOCK_v1.json"):
            p = os.path.join(self.base_dir, fn)
            if os.path.isfile(p):
                try:
                    with open(p, "r", encoding="utf-8") as fh:
                        loaded = json.load(fh)
                    if isinstance(loaded, dict) and "seasons" in loaded:
                        self.cfg = loaded
                        break
                except Exception:
                    pass

        self.visited_festival_week = {}

    def is_active(self):
        return self.enabled and not self.legacy

    def act_length(self):
        if self.season_mode == "classic_24":
            return 6
        if self.season_mode == "extended_48":
            return 12
        return int((self.cfg.get("festival_weeks_by_mode") or {}).get("endless_act_len", 9))

    def season_for_week(self, week):
        if not self.is_active():
            return None
        al = max(1, self.act_length())
        idx = ((max(1, int(week)) - 1) // al) % 4
        return SEASON_ORDER[idx]

    def is_festival_week(self, week):
        if not self.is_active():
            return False
        wk = int(week)
        al = max(1, self.act_length())
        return wk >= al and (wk % al == 0)

    def active_overlays(self, week):
        sid = self.season_for_week(week)
        if not sid:
            return []
        return list(((self.cfg.get("seasons") or {}).get(sid) or {}).get("town_scene_overlays") or [])

    def active_effects(self, week):
        sid = self.season_for_week(week)
        if not sid:
            return {"rhythm": {}, "counterweight": {}}
        s = (self.cfg.get("seasons") or {}).get(sid) or {}
        return {
            "rhythm": dict(s.get("rhythm") or {}),
            "counterweight": {} if self.family_table else dict(s.get("counterweight") or {}),
        }

    def visit_festival_booth(self, player, week, booth_key="booth_a", regular_hours_left=10, owns_lot=False, has_storefront=False):
        if not self.is_festival_week(week):
            return False, "No Crosstown Festival this week.", 0
        sid = _sid(player)
        seen = self.visited_festival_week.setdefault(sid, set())
        if int(week) in seen:
            return False, "Already visited this Act's Festival.", 0
        season_id = self.season_for_week(week)
        fest_id = FESTIVAL_BY_SEASON[season_id]
        fest = (self.cfg.get("festivals") or {}).get(fest_id) or {}
        booth = (fest.get("booths") or {}).get(booth_key)
        if not booth:
            return False, "Unknown Festival booth.", 0

        hrs = int(booth.get("hours", 0))
        if booth.get("regular_hours_only") and int(regular_hours_left) < hrs:
            return False, f"Requires {hrs}h Regular hours.", 0
        cost = 0 if self.family_table else int(booth.get("cash_cost", 0))
        if int(getattr(player, "cash", 0)) < cost:
            return False, f"Need ${cost}.", 0

        player.cash = int(getattr(player, "cash", 0)) - cost
        eff = booth.get("effect") or {}
        _add_joy(player, eff.get("joy", 0))
        _add_clout(player, eff.get("clout", 0) + eff.get("standing", 0))
        if eff.get("credentials"):
            player.credentials = min(100, int(getattr(player, "credentials", 0)) + int(eff["credentials"]))
        if eff.get("experience"):
            player.experience = min(100, int(getattr(player, "experience", 0)) + int(eff["experience"]))
        if eff.get("clear_burnout"):
            if hasattr(player, "shred_clutter"):
                player.shred_clutter(int(eff["clear_burnout"]))
            player.burnout = max(0, int(getattr(player, "burnout", 0)) - int(eff["clear_burnout"]))
        if eff.get("cash_d6_table"):
            roll_cash = int(self.rng.choice(eff["cash_d6_table"]))
            if has_storefront:
                roll_cash += int(eff.get("storefront_addon_bonus_cash", 15))
            player.cash += roll_cash
        if eff.get("utility_rebate_cash"):
            player.cash += int(eff["utility_rebate_cash"] if owns_lot else eff.get("no_lot_fallback_cash", 50))

        seen.add(int(week))
        return True, f"Visited {fest.get('title', fest_id)}: {booth.get('id')}.", hrs

    def build_menu(self, player, week, regular_hours_left=10):
        sid = self.season_for_week(week) or "season_spring"
        s = (self.cfg.get("seasons") or {}).get(sid) or {}
        fest_id = FESTIVAL_BY_SEASON.get(sid, "fest_spring_blossom")
        fest = (self.cfg.get("festivals") or {}).get(fest_id) or {}
        is_open = self.is_festival_week(week)
        visited = int(week) in self.visited_festival_week.get(_sid(player), set())
        opts = []
        for idx, (bkey, b) in enumerate((fest.get("booths") or {}).items(), 1):
            hrs = int(b.get("hours", 0))
            cost = 0 if self.family_table else int(b.get("cash_cost", 0))
            why = None
            if not is_open:
                why = f"Opens Act-end week (every {self.act_length()}w)"
            elif visited:
                why = "Already visited this Act"
            elif b.get("regular_hours_only") and regular_hours_left < hrs:
                why = f"Need {hrs}h Regular"
            elif getattr(player, "cash", 0) < cost:
                why = f"Need ${cost}"
            cs = f"{hrs}h Reg" + (f", ${cost}" if cost else ", Free")
            lbl = b.get("label") or b.get("id", bkey).replace("_", " ").title()
            opts.append({
                "key": str(idx),
                "booth_key": bkey,
                "category": "buy",
                "item_id": fest_id,
                "art": f"art/exp_seasons/{fest.get('icon', 'fest_spring_blossom.png')}",
                "label": lbl,
                "cost": cs,
                "detail": f"{fest.get('title', 'Crosstown Fair')} booth ({cs}).",
                "button_label": f"{lbl[:16]} ({cs})",
                "disabled": bool(why),
                "disabled_reason": why,
            })
        opts.append({"key": "", "label": "Back to Crosstown", "button_label": "Close", "disabled": False, "category": "leave"})
        return {
            "id": "festival_fair",
            "title": f"{s.get('title', 'Crosstown')} Season & {fest.get('title', 'Festival')} [F]",
            "subtitle": f"Current Season: {s.get('title', 'Spring')} | Festival Status: {'OPEN THIS WEEK' if is_open else f'Opens on Act-end week (multiple of {self.act_length()})'}.",
            "input_mode": "buttons",
            "options": opts,
        }

    def hud_pill_state(self, week):
        if not self.is_active():
            return None
        sid = self.season_for_week(week)
        s = (self.cfg.get("seasons") or {}).get(sid) or {}
        return {
            "season_id": sid,
            "title": s.get("title", sid),
            "icon": f"art/exp_seasons/{s.get('icon', 'icon_season_spring.png')}",
            "festival_open": self.is_festival_week(week),
            "overlays": self.active_overlays(week),
        }

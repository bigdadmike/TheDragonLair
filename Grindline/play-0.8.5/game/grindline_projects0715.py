#!/usr/bin/env python3
"""GRINDLINE 0.7.15 "Weekend Projects & Rival Favors" Engine Module (P2_GEM-260 — Codez).

1:1 synced to Clock's grindline_projects_favors_0715_CLOCK_v1.json (P2_GEM-250),
Quill's grindline_0715_projects_favors_text_QUILL_v1.json (P2_GEM-251), and Prism's 7/7 ui_0715/ (P2_GEM-252).
Uses real RivalState attributes (bonus_joy, standing, cash, credentials, burnout, grudges) with safe fallbacks.
Strictly gated OFF under --legacy-053 and --legacy-061.
"""
from __future__ import annotations

import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))

DEFAULT_0715_CFG = {
    "format": "grindline_projects_favors/1",
    "gated_off_under": ["--legacy-053", "--legacy-061"],
    "projects_rules": {
        "unlock_weeks": [3, 12, 21],
        "unlock_weeks_48w": [4, 16, 28],
        "max_active": 1,
        "max_completed_per_season": 2,
        "steps_required": 3,
        "step_hours": 2,
        "regular_hours_only": True,
        "max_steps_per_week": 1,
        "step_cash_cost": 25,
        "home_district_waives_cash": True,
        "keepsake_protected_from_bandit_and_clown": True,
    },
    "projects": {
        "proj_corner_truck": {"title": "Restore the Corner Van", "home_district": "Southside", "icon": "proj_corner_truck.png", "completion_bonus": {"joy": 2}, "keepsake": {"id": "ks_tune_up_kit", "name": "Tune-Up Kit", "kind": "keepsake", "hours": 1, "effect": {"hustle_cash": 45, "or_repair_flawed_bargain_gear": 1}}},
        "proj_backyard_greenhouse": {"title": "Backyard Greenhouse", "home_district": "Northgate", "icon": "proj_backyard_greenhouse.png", "completion_bonus": {"joy": 2}, "keepsake": {"id": "ks_fresh_basket", "name": "Fresh Basket", "kind": "keepsake", "hours": 0, "effect": {"clear_burnout": 1, "joy": 1, "sunday_food_discount": 15}}},
        "proj_neighborhood_zine": {"title": "Crosstown Zine Issue 1", "home_district": "Midtown", "icon": "proj_neighborhood_zine.png", "completion_bonus": {"joy": 1, "clout": 1}, "keepsake": {"id": "ks_press_clippings", "name": "Press Clippings", "kind": "keepsake", "hours": 1, "effect": {"clout": 2, "next_interview_bonus": 1}}},
        "proj_harbor_lanterns": {"title": "Harbor Lantern Festival", "home_district": "Harborline", "icon": "proj_harbor_lanterns.png", "completion_bonus": {"joy": 2}, "keepsake": {"id": "ks_festival_pass", "name": "Festival Pass", "kind": "keepsake", "hours": 1, "effect": {"joy": 2, "draw": 1, "clear_grudge": 1}}},
    },
    "rival_favors_rules": {"max_per_act": 1, "clears_grudge_on_accept": True, "family_table_auto_friendly": True},
    "rival_favors": {
        "favor_tanner_swap": {"rival": "Tanner Vance", "title": "Tanner's Shift Swap", "icon": "favor_tanner_swap.png", "standard": {"hours": 1, "cash_cost": 0, "human_cash": 60, "rival_cash": 40, "clear_grudge": True}, "family_table": {"hours": 1, "cash_cost": 0, "human_cash": 60, "rival_cash": 40, "human_joy": 1, "clear_grudge": True}},
        "favor_sloane_intro": {"rival": "Sloane Mercer", "title": "Sloane's Warm Intro", "icon": "favor_sloane_intro.png", "standard": {"hours": 1, "cash_cost": 45, "next_interview_bonus": 2, "standing": 1, "rival_clout": 1, "clear_grudge": True}, "family_table": {"hours": 1, "cash_cost": 25, "next_interview_bonus": 2, "standing": 1, "clear_grudge": True}},
        "favor_devon_tip": {"rival": "Devon Cho", "title": "Devon's Block Tip", "icon": "favor_devon_tip.png", "standard": {"hours": 1, "cash_cost": 0, "peek_next_herald_and_ctse": True, "clear_burnout": 1, "rival_joy": 1, "clear_grudge": True}, "family_table": {"hours": 0, "cash_cost": 0, "peek_next_herald_and_ctse": True, "clear_burnout": 1, "human_joy": 1, "clear_grudge": True}},
    },
}


def _sid(p):
    return getattr(p, "id", getattr(p, "name", "seat"))


def _add_joy(p, d):
    if not d:
        return
    if hasattr(p, "bonus_joy"):
        old = int(getattr(p, "bonus_joy", 0))
        p.bonus_joy = max(old, min(25, old + int(d)))          # 0.7.17: 25 is the engine's ceiling for won Joy
    else:
        p.joy = min(100, int(getattr(p, "joy", 50)) + int(d))


def _add_clout(p, d):
    if not d:
        return
    if hasattr(p, "standing"):
        p.standing = min(30, int(getattr(p, "standing", 0)) + int(d))
    else:
        p.clout = min(100, int(getattr(p, "clout", 0)) + int(d))


def clear_burnout(p, n=1):
    """0.7.17: Burnout is a card in your deck, not a number on the player. Takes n of them out; returns how many went."""
    gone = 0
    for pile in (getattr(p, "hand", None), getattr(p, "discard", None), getattr(p, "deck", None)):
        i = 0
        while pile and i < len(pile) and gone < int(n):
            if pile[i].get("id") == "burnout":
                pile.pop(i)
                gone += 1
            else:
                i += 1
    return gone


class ProjectsFavors0715:
    """Data-driven GRINDLINE 0.7.15 Weekend Projects & Rival Favors manager."""

    def __init__(self, base_dir=None, legacy=False, family_table=False, season_mode="standard_36"):
        self.base_dir = base_dir or HERE
        self.legacy = bool(legacy)
        self.family_table = bool(family_table)
        self.season_mode = str(season_mode or "standard_36")

        self.cfg = dict(DEFAULT_0715_CFG)
        p = os.path.join(self.base_dir, "grindline_projects_favors_0715_CLOCK_v1.json")
        if os.path.isfile(p):
            try:
                with open(p, "r", encoding="utf-8") as fh:
                    self.cfg = json.load(fh)
            except Exception:
                pass

        self.active_project = {}      # sid -> {"id": proj_id, "steps": int, "last_week": int}
        self.completed_projects = {}  # sid -> list[proj_id]
        self.favor_act_used = {}      # sid -> set[act_num]

    def is_enabled(self):
        return not self.legacy

    def is_unlocked(self, week):
        if not self.is_enabled():
            return False
        rules = self.cfg.get("projects_rules") or {}
        wks = rules.get("unlock_weeks_48w" if self.season_mode == "extended_48" else "unlock_weeks", [3, 12, 21])
        return int(week) >= int(wks[0])

    def start_project(self, player, proj_id, week):
        if not self.is_unlocked(week):
            return False, "Weekend Projects unlock in Week 3."
        sid = _sid(player)
        if sid in self.active_project:
            return False, "Finish your active project first."
        done = self.completed_projects.setdefault(sid, [])
        max_done = int((self.cfg.get("projects_rules") or {}).get("max_completed_per_season", 2))
        if len(done) >= max_done:
            return False, f"{max_done} projects completed this season."
        if proj_id not in (self.cfg.get("projects") or {}) or proj_id in done:
            return False, "Project unavailable."
        self.active_project[sid] = {"id": proj_id, "steps": 0, "last_week": 0}
        return True, f"Started {self.cfg['projects'][proj_id]['title']}."

    def work_project_step(self, player, week, regular_hours_left, current_district="", inflation_mult=1.0):
        """Advance active Weekend Project by 1 step (strictly 2h Regular hours only, $0 in Home District)."""
        if not self.is_enabled():
            return False, "Disabled in legacy mode.", None
        sid = _sid(player)
        ap = self.active_project.get(sid)
        if not ap:
            return False, "No active Weekend Project.", None
        rules = self.cfg.get("projects_rules") or {}
        if ap["last_week"] == int(week):
            return False, "1 step/week limit reached.", None
        hrs = int(rules.get("step_hours", 2))
        if int(regular_hours_left) < hrs:
            return False, "Requires 2h Regular (no Overtime).", None

        proj = self.cfg["projects"][ap["id"]]
        in_home = bool(rules.get("home_district_waives_cash", True)) and (str(current_district).lower() == str(proj["home_district"]).lower())
        cost = 0 if in_home else int(round(int(rules.get("step_cash_cost", 25)) * float(inflation_mult)))
        if int(getattr(player, "cash", 0)) < cost:
            return False, f"Need ${cost} (or visit {proj['home_district']}).", None

        player.cash = getattr(player, "cash", 0) - cost
        ap["steps"] += 1
        ap["last_week"] = int(week)

        keepsake = None
        if ap["steps"] >= int(rules.get("steps_required", 3)):
            bon = proj.get("completion_bonus") or {}
            _add_joy(player, bon.get("joy", 0))
            _add_clout(player, bon.get("clout", 0))
            keepsake = dict(proj["keepsake"])
            keepsake["kind"] = "keepsake"  # Strictly Bandit/Clown immune
            self.completed_projects.setdefault(sid, []).append(ap["id"])
            del self.active_project[sid]
            return True, f"Completed {proj['title']} and earned {keepsake['name']} keepsake.", keepsake
        return True, f"{proj['title']} step {ap['steps']}/3 complete.", None

    def accept_rival_favor(self, player, rival_seat, favor_id, act_num, rem_hours=10, inflation_mult=1.0):
        """Accept 1/Act Rival Favor (auto-cozy in Family Table, clears grudge on accept)."""
        if not self.is_enabled():
            return False, "Disabled in legacy mode.", 0
        sid = _sid(player)
        used = self.favor_act_used.setdefault(sid, set())
        if int(act_num) in used:
            return False, "1 Rival Favor per Act limit reached.", 0
        fav = (self.cfg.get("rival_favors") or {}).get(favor_id)
        if not fav:
            return False, "Unknown Rival Favor.", 0
        spec = fav["family_table"] if self.family_table else fav["standard"]
        hrs = int(spec.get("hours", 1))
        cost = int(round(int(spec.get("cash_cost", 0)) * float(inflation_mult)))
        if int(rem_hours) < hrs:
            return False, f"Need {hrs}h.", 0
        if int(getattr(player, "cash", 0)) < cost:
            return False, f"Need ${cost}.", 0

        player.cash = getattr(player, "cash", 0) - cost + int(spec.get("human_cash", 0))
        _add_joy(player, spec.get("human_joy", 0))
        _add_clout(player, spec.get("standing", 0))
        if spec.get("clear_burnout"):
            clear_burnout(player, int(spec["clear_burnout"]))
        if spec.get("next_interview_bonus"):
            player.next_interview_bonus = int(getattr(player, "next_interview_bonus", 0)) + int(spec["next_interview_bonus"])

        if rival_seat is not None:
            rival_seat.cash = getattr(rival_seat, "cash", 0) + int(spec.get("rival_cash", 0))
            _add_joy(rival_seat, spec.get("rival_joy", 0))
            _add_clout(rival_seat, spec.get("rival_clout", 0))
            # grudges live in grindline076.Grudges; grindline_projects0717 clears them there

        used.add(int(act_num))
        return True, f"Accepted {fav['title']}.", hrs

    def hud_pips(self, player):
        ap = self.active_project.get(_sid(player))
        if not ap:
            return None
        proj = self.cfg["projects"][ap["id"]]
        return {
            "project_id": ap["id"],
            "title": proj["title"],
            "steps": ap["steps"],
            "steps_required": int((self.cfg.get("projects_rules") or {}).get("steps_required", 3)),
            "icon": f"art/ui_0715/{proj['icon']}",
        }

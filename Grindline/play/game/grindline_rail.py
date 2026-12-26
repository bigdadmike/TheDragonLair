#!/usr/bin/env python3
"""GRINDLINE Expansion 5: Crosstown Express & Suburbs (P2_GEM-285 — Codez).

Toggleable grindline_expansions.py plugin (n: 5, --exp rail, default OFF, strictly gated OFF
under --legacy-053 and --legacy-061). 1:1 synced to Clock's exp_rail_CLOCK_v1.json (P2_GEM-282)
and Quill's exp_rail_text_QUILL_v1.json (P2_GEM-283 + P1_GEM-297).
Rail Passes are strictly non-stacking (50% trade-in) and add ZERO weekly hours.
Uses isolated RNG (seed * 1049 + 61) and real RivalState attributes.
"""
from __future__ import annotations

import json
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))

PASS_TIER_RANK = {"pass_local": 1, "pass_express": 2, "pass_sleeper": 3}

DEFAULT_RAIL_CFG = {
    "format": "grindline_exp_rail/1",
    "entry_rule": {"from_space_idx": 15, "from_space_name": "Crosstown Station", "cost_hours_remote": 1, "cost_hours_at_station": 0, "max_actions_per_week": 1},
    "pass_rules": {"non_stacking": True, "trade_in_pct": 0.5, "adds_weekly_hours": False, "local_suburb_ticket_cash": 15, "express_nudge_per_week": 1, "sleeper_monday_burnout_clear": 1, "sleeper_burnout_min_trigger": 2, "sleeper_station_ambush_immune": True},
    "family_table": {"pass_cost_mult": 0.75, "free_suburb_tickets": True, "free_maple_creek_per_act": 1, "maple_creek_all_joy": 2},
    "passes": {
        "pass_local": {"title": "Local Commuter Pass", "icon": "pass_local.png", "cost": 90, "free_station_shortcuts": True, "suburb_ticket_cash": 15, "move_nudge_per_week": 0, "calm_commute_burnout_clear": 0, "station_ambush_immune": False},
        "pass_express": {"title": "Crosstown Express Pass", "icon": "pass_express.png", "cost": 180, "free_station_shortcuts": True, "suburb_ticket_cash": 0, "move_nudge_per_week": 1, "calm_commute_burnout_clear": 0, "station_ambush_immune": False},
        "pass_sleeper": {"title": "Suburban Sleeper Pass", "icon": "pass_sleeper.png", "cost": 260, "free_station_shortcuts": True, "suburb_ticket_cash": 0, "move_nudge_per_week": 1, "calm_commute_burnout_clear": 1, "station_ambush_immune": True},
    },
    "suburban_stops": {
        "sub_maple_creek": {"title": "Maple Creek Green", "icon": "sub_maple_creek.png", "hours": 2, "regular_hours_only": True, "cash_cost": 0, "effect": {"joy": 2, "closest_heart_closeness": 1, "closeness_cap_per_act": 1}},
        "sub_cedar_ridge": {"title": "Cedar Ridge Outlet", "icon": "sub_cedar_ridge.png", "hours": 2, "regular_hours_only": True, "cash_cost": 40, "effect": {"repair_flawed_bargain_gear": 1, "or_weekly_haggle_bonus": 1}},
        "sub_bayview_docks": {"title": "Bayview Boatyard", "icon": "sub_bayview_docks.png", "hours": 2, "regular_hours_only": True, "cash_cost": 0, "effect": {"cash": 55, "standing": 1}},
        "sub_oak_hollow": {"title": "Oak Hollow Study Hall", "icon": "sub_oak_hollow.png", "hours": 2, "regular_hours_only": True, "cash_cost": 0, "effect": {"credentials": 2, "clear_burnout": 1, "experience": 1}},
    },
    "cross_expansion_synergies": {
        "seasons_plus_rail": {"summer_bayview_extra_cash": 10, "winter_oak_hollow_extra_burnout_clear": 1, "max_per_week": 1},
        "living0714_plus_rail": {"year_commute_remote_rail_entry_hours": 0, "endless_year_min": 2},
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


def _add_standing(p, d):
    if not d:
        return
    if hasattr(p, "standing"):
        p.standing = min(30, int(getattr(p, "standing", 0)) + int(d))
    else:
        p.clout = min(100, int(getattr(p, "clout", 0)) + int(d))


def _clear_burnout(p, n):
    if not n:
        return 0
    cleared = 0
    if hasattr(p, "burnout"):
        old = int(getattr(p, "burnout", 0))
        p.burnout = max(0, old - int(n))
        cleared = old - p.burnout
    for pile in (getattr(p, "hand", None), getattr(p, "discard", None), getattr(p, "deck", None)):
        if not isinstance(pile, list):
            continue
        i = 0
        while i < len(pile) and cleared < int(n):
            if isinstance(pile[i], dict) and pile[i].get("id") == "burnout":
                pile.pop(i)
                cleared += 1
            else:
                i += 1
    return cleared


class CrosstownExpress:
    """GRINDLINE Expansion 5: Crosstown Express & Suburbs manager."""

    def __init__(self, seed=1, base_dir=None, enabled=True, legacy=False, family_table=False, here=None, **kw):
        self.base_dir = base_dir or here or HERE
        self.legacy = bool(legacy)
        self.enabled = bool(enabled) and (not self.legacy)
        self.family_table = bool(family_table)
        self.rng = random.Random(int(seed if seed is not None else 1) * 1049 + 61)

        self.cfg = dict(DEFAULT_RAIL_CFG)
        for fn in ("exp_rail.json", "exp_rail_CLOCK_v1.json"):
            p = os.path.join(self.base_dir, fn)
            if os.path.isfile(p):
                try:
                    with open(p, "r", encoding="utf-8") as fh:
                        self.cfg = json.load(fh)
                    break
                except Exception:
                    pass

        self.text = {}
        tp = os.path.join(self.base_dir, "exp_rail_text_QUILL_v1.json")
        if os.path.isfile(tp):
            try:
                with open(tp, "r", encoding="utf-8") as fh:
                    self.text = json.load(fh) or {}
            except Exception:
                pass

        self.owned_pass = {}  # sid -> pass_id
        self.action_week = {}  # sid -> week
        self.nudge_week = {}  # sid -> week
        self.maple_closeness_act = {}  # sid -> set(act)
        self.family_free_maple_act = {}  # sid -> set(act)
        self.haggle_bonus_week = {}  # sid -> week
        self.season_synergy_week = {}  # sid -> week

    def is_enabled(self):
        return self.enabled and (not self.legacy)

    def weekly_hours_bonus(self, player=None):
        """Locked rule: Rail Passes add ZERO extra weekly hours (preserves 35h ceiling)."""
        return 0

    def entry_hours(self, player, annual_theme_id="", endless_year=1):
        er = self.cfg.get("entry_rule") or {}
        if int(getattr(player, "pos", -1)) == int(er.get("from_space_idx", 15)):
            return int(er.get("cost_hours_at_station", 0))
        syn = ((self.cfg.get("cross_expansion_synergies") or {}).get("living0714_plus_rail")) or {}
        if str(annual_theme_id) == "year_commute" and int(endless_year) >= int(syn.get("endless_year_min", 2)):
            return int(syn.get("year_commute_remote_rail_entry_hours", 0))
        return int(er.get("cost_hours_remote", 1))

    def current_pass(self, player):
        return self.owned_pass.get(_sid(player))

    def pass_price_and_tradein(self, player, new_pass_id, inflation_mult=1.0):
        passes = self.cfg.get("passes") or {}
        mult = float((self.cfg.get("family_table") or {}).get("pass_cost_mult", 0.75)) if self.family_table else 1.0
        full = int(round(float(passes[new_pass_id]["cost"]) * mult * float(inflation_mult)))
        cur_id = self.current_pass(player)
        credit = 0
        if cur_id and cur_id in passes and PASS_TIER_RANK.get(new_pass_id, 0) > PASS_TIER_RANK.get(cur_id, 0):
            old_full = int(round(float(passes[cur_id]["cost"]) * mult * float(inflation_mult)))
            credit = int(round(old_full * float((self.cfg.get("pass_rules") or {}).get("trade_in_pct", 0.5))))
        return max(0, full - credit), credit, cur_id

    def buy_or_upgrade_pass(self, player, pass_id, week, rem_hours, inflation_mult=1.0, annual_theme_id="", endless_year=1):
        if not self.is_enabled():
            return False, "Express disabled.", 0
        sid = _sid(player)
        if self.action_week.get(sid) == int(week):
            return False, "1 Express action/wk used", 0
        passes = self.cfg.get("passes") or {}
        if pass_id not in passes:
            return False, "Unknown pass.", 0
        cur_id = self.current_pass(player)
        if cur_id and PASS_TIER_RANK.get(cur_id, 0) >= PASS_TIER_RANK.get(pass_id, 0):
            return False, "Pass already owned", 0
        eh = self.entry_hours(player, annual_theme_id, endless_year)
        if int(rem_hours) < eh:
            return False, f"Need {eh}h (have {int(rem_hours)}h)", 0
        net_cost, credit, old_id = self.pass_price_and_tradein(player, pass_id, inflation_mult)
        if int(getattr(player, "cash", 0)) < net_cost:
            return False, f"Need ${net_cost} (have ${int(getattr(player, 'cash', 0))})", 0

        player.cash = int(getattr(player, "cash", 0)) - net_cost
        self.owned_pass[sid] = pass_id
        self.action_week[sid] = int(week)
        ptitle = passes[pass_id]["title"]
        if credit and old_id:
            return True, f"Upgraded to {ptitle} (-${credit} 50% trade-in -> ${net_cost} net; +0 weekly hours).", eh
        return True, f"Bought {ptitle} (${net_cost}; +0 weekly hours).", eh

    def has_free_station_shortcuts(self, player):
        pid = self.current_pass(player)
        return bool(self.is_enabled() and pid and ((self.cfg.get("passes") or {}).get(pid) or {}).get("free_station_shortcuts"))

    def can_use_weekly_nudge(self, player, week):
        if not self.is_enabled():
            return False
        pid = self.current_pass(player)
        if not pid or int(((self.cfg.get("passes") or {}).get(pid) or {}).get("move_nudge_per_week", 0)) < 1:
            return False
        return self.nudge_week.get(_sid(player)) != int(week)

    def use_weekly_nudge(self, player, week, board_size=40):
        if not self.can_use_weekly_nudge(player, week):
            return False, getattr(player, "pos", 0)
        self.nudge_week[_sid(player)] = int(week)
        player.pos = (int(getattr(player, "pos", 0)) + 1) % int(board_size)
        return True, player.pos

    def monday_calm_commute(self, players):
        """Suburban Sleeper Pass clears 1 Burnout on Monday if current Burnout >= 2."""
        if not self.is_enabled():
            return []
        min_trig = int((self.cfg.get("pass_rules") or {}).get("sleeper_burnout_min_trigger", 2))
        cleared_seats = []
        for p in players or []:
            pid = self.current_pass(p)
            if pid != "pass_sleeper":
                continue
            cur_b = int(getattr(p, "burnout", 0))
            if hasattr(p, "count_burnout_hangry") and cur_b == 0:
                cur_b = int(p.count_burnout_hangry())
            if cur_b >= min_trig:
                if _clear_burnout(p, 1) > 0:
                    cleared_seats.append(_sid(p))
        return cleared_seats

    def is_station_ambush_immune(self, player, station_squares=(15,)):
        if not self.is_enabled():
            return False
        pid = self.current_pass(player)
        if pid != "pass_sleeper":
            return False
        return int(getattr(player, "pos", -1)) in set(station_squares)

    def ride_suburb(self, player, stop_id, week, act_num, regular_hours_left, inflation_mult=1.0,
                    active_season_id="", all_players=None, annual_theme_id="", endless_year=1):
        if not self.is_enabled():
            return False, "Express disabled.", 0
        sid = _sid(player)
        if self.action_week.get(sid) == int(week):
            return False, "1 Express action/wk used", 0
        pid = self.current_pass(player)
        if not pid:
            return False, "Buy any Rail Pass first", 0
        stops = self.cfg.get("suburban_stops") or {}
        if stop_id not in stops:
            return False, "Unknown Suburban Stop.", 0

        stop = stops[stop_id]
        eh = self.entry_hours(player, annual_theme_id, endless_year)
        hrs = eh + int(stop.get("hours", 2))
        if self.family_table and stop_id == "sub_maple_creek":
            used_free = self.family_free_maple_act.setdefault(sid, set())
            if int(act_num) not in used_free:
                hrs = 0
        if int(regular_hours_left) < hrs:
            return False, "Needs 2h Regular (no OT)", 0

        pinfo = (self.cfg.get("passes") or {})[pid]
        ticket_fee = 0 if self.family_table else int(pinfo.get("suburb_ticket_cash", 0))
        fee = int(round((ticket_fee + int(stop.get("cash_cost", 0))) * float(inflation_mult)))
        if int(getattr(player, "cash", 0)) < fee:
            return False, f"Need ${fee} (have ${int(getattr(player, 'cash', 0))})", 0

        player.cash = int(getattr(player, "cash", 0)) - fee
        self.action_week[sid] = int(week)
        eff = stop.get("effect") or {}

        if stop_id == "sub_maple_creek":
            if self.family_table and all_players:
                used_free = self.family_free_maple_act.setdefault(sid, set())
                used_free.add(int(act_num))
                for seat in all_players:
                    _add_joy(seat, int((self.cfg.get("family_table") or {}).get("maple_creek_all_joy", 2)))
            else:
                _add_joy(player, int(eff.get("joy", 2)))
            c_acts = self.maple_closeness_act.setdefault(sid, set())
            if int(act_num) not in c_acts:
                c_acts.add(int(act_num))
                player.closest_heart_bonus = int(getattr(player, "closest_heart_bonus", 0)) + 1
            return True, "Rode to Maple Creek Green: +2 Joy & warm catch-up.", hrs

        if stop_id == "sub_cedar_ridge":
            repaired = None
            gear = getattr(player, "gear", None) or {}
            for gid, gmeta in gear.items():
                if isinstance(gmeta, dict) and gmeta.get("bargain"):
                    gmeta["bargain"] = False
                    repaired = gid
                    break
            if repaired:
                return True, f"Cedar Ridge Outlet tuned up {repaired}: Bargain flaw removed.", hrs
            self.haggle_bonus_week[sid] = int(week)
            return True, "Cedar Ridge Outlet: +1 Haggle bonus active all week.", hrs

        if stop_id == "sub_bayview_docks":
            gain = int(eff.get("cash", 55))
            if "summer" in str(active_season_id).lower() and self.season_synergy_week.get(sid) != int(week):
                syn = ((self.cfg.get("cross_expansion_synergies") or {}).get("seasons_plus_rail")) or {}
                gain += int(syn.get("summer_bayview_extra_cash", 10))
                self.season_synergy_week[sid] = int(week)
            player.cash = int(getattr(player, "cash", 0)) + gain
            _add_standing(player, int(eff.get("standing", 1)))
            return True, f"Bayview Boatyard shift: +${gain} and +1 Standing.", hrs

        # sub_oak_hollow
        player.credentials = min(100, int(getattr(player, "credentials", 0)) + int(eff.get("credentials", 2)))
        player.experience = int(getattr(player, "experience", 0)) + int(eff.get("experience", 1))
        b_clear = int(eff.get("clear_burnout", 1))
        if "winter" in str(active_season_id).lower() and self.season_synergy_week.get(sid) != int(week):
            syn = ((self.cfg.get("cross_expansion_synergies") or {}).get("seasons_plus_rail")) or {}
            b_clear += int(syn.get("winter_oak_hollow_extra_burnout_clear", 1))
            self.season_synergy_week[sid] = int(week)
        _clear_burnout(player, b_clear)
        return True, f"Oak Hollow Study Hall: +2 Credentials, +1 Exp, -{b_clear} Burnout.", hrs

    def build_menu(self, player, week, rem_hours, inflation_mult=1.0, annual_theme_id="", endless_year=1):
        """Structured menu (id: 'express_depot') compatible with 3D shopcards & Webs grindline2d.py."""
        eh = self.entry_hours(player, annual_theme_id, endless_year)
        sid = _sid(player)
        used = (self.action_week.get(sid) == int(week))
        cur_id = self.current_pass(player)
        opts = []
        for idx, (pid, pinfo) in enumerate((self.cfg.get("passes") or {}).items(), 1):
            net, credit, _old = self.pass_price_and_tradein(player, pid, inflation_mult)
            dis_why = None
            if used:
                dis_why = "1 Express action/wk used"
            elif cur_id and PASS_TIER_RANK.get(cur_id, 0) >= PASS_TIER_RANK.get(pid, 0):
                dis_why = "Pass already owned"
            elif rem_hours < eh:
                dis_why = f"Need {eh}h (have {rem_hours}h)"
            elif getattr(player, "cash", 0) < net:
                dis_why = f"Need ${net} (have ${int(player.cash)})"
            trade_note = f" (-${credit} 50% trade-in)" if credit else ""
            opts.append({
                "key": str(idx),
                "category": "buy",
                "item_id": pid,
                "art": f"art/exp_rail/{pinfo['icon']}",
                "label": pinfo["title"],
                "cost": f"${net}",
                "detail": f"Non-stacking{trade_note}; +0 weekly hours. Free Station shortcuts & Suburban Detours.",
                "button_label": "Upgrade Pass" if credit else "Buy Pass",
                "disabled": bool(dis_why),
                "disabled_reason": dis_why,
            })
        for sidx, (stid, stinfo) in enumerate((self.cfg.get("suburban_stops") or {}).items(), 1):
            can_r = (not used) and bool(cur_id) and rem_hours >= (eh + 2)
            why = None if can_r else ("Buy any Rail Pass first" if not cur_id else ("1 Express action/wk used" if used else "Needs 2h Regular (no OT)"))
            opts.append({
                "key": f"s{sidx}",
                "label": f"{stinfo['title']} ({eh + 2}h Reg)",
                "button_label": f"{stinfo['title'][:14]} ({eh + 2}h)",
                "disabled": not can_r,
                "disabled_reason": why,
            })
        opts.append({"key": "", "label": "Leave Express Depot", "button_label": "Close", "disabled": False, "category": "leave"})
        cur_lbl = ((self.cfg.get("passes") or {}).get(cur_id) or {}).get("title", "None")
        return {
            "id": "express_depot",
            "title": "Crosstown Express Depot",
            "subtitle": f"Active Pass: {cur_lbl} (+0h/wk) | Entry: {eh}h ({'Free at #15 Station' if eh == 0 else '1h remote'}).",
            "input_mode": "buttons",
            "options": opts,
        }

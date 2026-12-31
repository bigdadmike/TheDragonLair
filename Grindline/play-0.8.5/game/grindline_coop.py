#!/usr/bin/env python3
"""GRINDLINE Expansion 4: The Crosstown Co-Op (P2_GEM-279 — Codez).

Toggleable grindline_expansions.py plugin (n: 4, --exp coop, default OFF, strictly gated OFF
under --legacy-053 and --legacy-061). 1:1 synced to Clock's exp_coop_CLOCK_v1.json (P2_GEM-276),
Quill's exp_coop_text_QUILL_v1.json (P2_GEM-277 + P1_GEM-297), and Prism's 11/11 art/exp_coop/.
Uses real RivalState attributes (bonus_joy, standing, cash, burnout) and isolated RNG (seed * 1031 + 47).
"""
from __future__ import annotations

import json
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))

DEFAULT_COOP_CFG = {
    "format": "grindline_exp_coop/1",
    "entry_rule": {"from_space_idx": 6, "from_space_name": "Corner Bodega", "cost_hours_remote": 1, "cost_hours_at_bodega": 0, "max_actions_per_week": 1},
    "share_rules": {
        "max_shares_per_guild": 2, "max_shares_total": 4, "partner_rank_shares": 2,
        "liquidation_refund_pct": 0.5, "thriving_min_seats": 2, "thriving_bonus_dividend": 4,
        "max_thriving_bonuses_per_guild": 1, "block_synergy_footfall_add": 6,
        "supply_stock_bonus_threshold": 3, "supply_stock_bonus_dividend": 20,
        "endless_dividend_mult_cap": 1.25, "clinic_stay_passive_dividends": True, "clinic_stay_blocks_actions": True,
    },
    "family_table": {"share_cost_mult": 0.75, "popup_cash_cost": 0, "shared_harvest_all_joy": 1},
    "traveller_interlocks": {"postman_partner_bonus_cash": 15, "ice_cream_harborline_footfall_add": 5, "insured_crates_bandit_protected": True},
    "actions": {
        "buy_share": {"hours": 1, "regular_hours_only": False, "requires_member": False},
        "supply_run": {"hours": 2, "regular_hours_only": True, "requires_member": True, "cash_cost": 0, "reward_cash": 35, "reward_joy": 1, "add_stock": 1},
        "host_popup": {"hours": 2, "regular_hours_only": False, "allow_overtime": True, "requires_member": True, "cash_cost": 20, "reward_clout": 2, "reward_standing": 1, "reward_cash": 25},
    },
    "guilds": {
        "coop_southside_roasters": {"title": "Southside Roasters Co-Op", "district": "Southside", "icon": "coop_southside_roasters.png", "share_cost": 180, "sunday_dividend_per_share": 14, "partner_perk": {"first_rest_extra_burnout_clear": 1, "max_per_week": 1}},
        "coop_northgate_tools": {"title": "Northgate Tool Library", "district": "Northgate", "icon": "coop_northgate_tools.png", "share_cost": 200, "sunday_dividend_per_share": 15, "partner_perk": {"hands_on_maintenance_hours_override": 1, "max_per_week": 1}},
        "coop_midtown_press": {"title": "Midtown Print & Press", "district": "Midtown", "icon": "coop_midtown_press.png", "share_cost": 220, "sunday_dividend_per_share": 16, "partner_perk": {"interview_and_haggle_bonus": 1, "max_per_week": 1}},
        "coop_harborline_market": {"title": "Harborline Fresh Market", "district": "Harborline", "icon": "coop_harborline_market.png", "share_cost": 200, "sunday_dividend_per_share": 15, "partner_perk": {"sunday_food_discount": 10, "market_visit_joy_add": 1, "max_per_week": 1}},
    },
    "bot_guild_preferences": {
        "Tanner Vance": ["coop_southside_roasters", "coop_harborline_market"],
        "Sloane Mercer": ["coop_midtown_press", "coop_northgate_tools"],
        "Devon Cho": ["coop_northgate_tools", "coop_southside_roasters"],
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


class CrosstownCoOp:
    """GRINDLINE Expansion 4: The Crosstown Co-Op manager."""

    def __init__(self, seed=1, base_dir=None, enabled=True, legacy=False, family_table=False, here=None, **kw):
        self.base_dir = base_dir or here or HERE
        self.legacy = bool(legacy)
        self.enabled = bool(enabled) and (not self.legacy)
        self.family_table = bool(family_table)
        self.rng = random.Random(int(seed if seed is not None else 1) * 1031 + 47)

        self.cfg = dict(DEFAULT_COOP_CFG)
        for fn in ("exp_coop.json", "exp_coop_CLOCK_v1.json"):
            p = os.path.join(self.base_dir, fn)
            if os.path.isfile(p):
                try:
                    with open(p, "r", encoding="utf-8") as fh:
                        self.cfg = json.load(fh)
                    break
                except Exception:
                    pass

        self.text = {}
        tp = os.path.join(self.base_dir, "exp_coop_text_QUILL_v1.json")
        if os.path.isfile(tp):
            try:
                with open(tp, "r", encoding="utf-8") as fh:
                    self.text = json.load(fh) or {}
            except Exception:
                pass

        self.shares = {}  # sid -> {guild_id: int}
        self.stock = {gid: 0 for gid in (self.cfg.get("guilds") or {})}
        self.stock_bonus_ready = set()  # guild_ids that hit 3 stock this week
        self.action_week = {}  # sid -> week_num
        self.perk_used_week = {}  # (sid, perk_key) -> week_num

    def is_enabled(self):
        return self.enabled and (not self.legacy)

    def entry_hours(self, player):
        er = self.cfg.get("entry_rule") or {}
        if int(getattr(player, "pos", -1)) == int(er.get("from_space_idx", 6)):
            return int(er.get("cost_hours_at_bodega", 0))
        return int(er.get("cost_hours_remote", 1))

    def player_shares(self, player):
        return dict(self.shares.get(_sid(player)) or {})

    def total_shares(self, player):
        return sum(self.player_shares(player).values())

    def is_partner(self, player, guild_id):
        need = int((self.cfg.get("share_rules") or {}).get("partner_rank_shares", 2))
        return int(self.player_shares(player).get(guild_id, 0)) >= need

    def share_cost(self, guild_id, inflation_mult=1.0):
        g = (self.cfg.get("guilds") or {})[guild_id]
        mult = float((self.cfg.get("family_table") or {}).get("share_cost_mult", 0.75)) if self.family_table else 1.0
        return int(round(float(g["share_cost"]) * mult * float(inflation_mult)))

    def buy_share(self, player, guild_id, week, rem_hours, inflation_mult=1.0, in_clinic=False):
        if not self.is_enabled():
            return False, "Co-Op disabled.", 0
        sr = self.cfg.get("share_rules") or {}
        if in_clinic and sr.get("clinic_stay_blocks_actions", True):
            return False, "Unavailable during Clinic", 0
        sid = _sid(player)
        if self.action_week.get(sid) == int(week):
            return False, "1 Co-Op action/wk used", 0
        if guild_id not in (self.cfg.get("guilds") or {}):
            return False, "Unknown guild.", 0
        ps = self.shares.setdefault(sid, {})
        if ps.get(guild_id, 0) >= int(sr.get("max_shares_per_guild", 2)):
            return False, "Max 2 Shares in guild", 0
        if sum(ps.values()) >= int(sr.get("max_shares_total", 4)):
            return False, "Max 4 Shares total", 0
        hrs = self.entry_hours(player) + int(((self.cfg.get("actions") or {}).get("buy_share") or {}).get("hours", 1))
        if int(rem_hours) < hrs:
            return False, f"Need {hrs}h (have {int(rem_hours)}h)", 0
        cost = self.share_cost(guild_id, inflation_mult)
        if int(getattr(player, "cash", 0)) < cost:
            return False, f"Need ${cost} (have ${int(getattr(player, 'cash', 0))})", 0

        player.cash = int(getattr(player, "cash", 0)) - cost
        ps[guild_id] = ps.get(guild_id, 0) + 1
        self.action_week[sid] = int(week)
        gtitle = self.cfg["guilds"][guild_id]["title"]
        if ps[guild_id] >= int(sr.get("partner_rank_shares", 2)):
            return True, f"Partner Rank unlocked at {gtitle} (2/2 Shares).", hrs
        return True, f"Bought 1 Share in {gtitle} (${cost}).", hrs

    def run_supply_route(self, player, guild_id, week, regular_hours_left, all_players=None, in_clinic=False):
        if not self.is_enabled():
            return False, "Co-Op disabled.", 0
        sr = self.cfg.get("share_rules") or {}
        if in_clinic and sr.get("clinic_stay_blocks_actions", True):
            return False, "Unavailable during Clinic", 0
        sid = _sid(player)
        if self.action_week.get(sid) == int(week):
            return False, "1 Co-Op action/wk used", 0
        ps = self.shares.get(sid) or {}
        if ps.get(guild_id, 0) < 1:
            return False, "Buy 1 Share first", 0
        act = (self.cfg.get("actions") or {}).get("supply_run") or {}
        hrs = self.entry_hours(player) + int(act.get("hours", 2))
        if int(regular_hours_left) < hrs:
            return False, "Needs 2h Regular (no OT)", 0

        player.cash = int(getattr(player, "cash", 0)) + int(act.get("reward_cash", 35))
        _add_joy(player, int(act.get("reward_joy", 1)))
        self.stock[guild_id] = int(self.stock.get(guild_id, 0)) + int(act.get("add_stock", 1))
        self.action_week[sid] = int(week)

        thresh = int(sr.get("supply_stock_bonus_threshold", 3))
        gtitle = self.cfg["guilds"][guild_id]["title"]
        if self.stock[guild_id] >= thresh:
            self.stock[guild_id] = 0
            self.stock_bonus_ready.add(guild_id)
            if self.family_table and all_players:
                sh_joy = int((self.cfg.get("family_table") or {}).get("shared_harvest_all_joy", 1))
                for seat in all_players:
                    _add_joy(seat, sh_joy)
            return True, f"{gtitle} hit 3/3 Stock: +$35, +1 Joy, and +$20 Sunday Bonus armed.", hrs
        return True, f"Supply Run for {gtitle}: +$35, +1 Joy (Stock {self.stock[guild_id]}/{thresh}).", hrs

    def host_popup(self, player, guild_id, week, rem_hours, inflation_mult=1.0, in_clinic=False):
        if not self.is_enabled():
            return False, "Co-Op disabled.", 0
        sr = self.cfg.get("share_rules") or {}
        if in_clinic and sr.get("clinic_stay_blocks_actions", True):
            return False, "Unavailable during Clinic", 0
        sid = _sid(player)
        if self.action_week.get(sid) == int(week):
            return False, "1 Co-Op action/wk used", 0
        ps = self.shares.get(sid) or {}
        if ps.get(guild_id, 0) < 1:
            return False, "Buy 1 Share first", 0
        act = (self.cfg.get("actions") or {}).get("host_popup") or {}
        hrs = self.entry_hours(player) + int(act.get("hours", 2))
        if int(rem_hours) < hrs:
            return False, f"Need {hrs}h (have {int(rem_hours)}h)", 0
        raw_cost = int((self.cfg.get("family_table") or {}).get("popup_cash_cost", 0)) if self.family_table else int(act.get("cash_cost", 20))
        cost = int(round(raw_cost * float(inflation_mult)))
        if int(getattr(player, "cash", 0)) < cost:
            return False, f"Need ${cost}", 0

        player.cash = int(getattr(player, "cash", 0)) - cost + int(act.get("reward_cash", 25))
        _add_standing(player, int(act.get("reward_clout", 2)) + int(act.get("reward_standing", 1)))
        self.action_week[sid] = int(week)
        gtitle = self.cfg["guilds"][guild_id]["title"]
        return True, f"Hosted Co-Op Pop-Up for {gtitle}: +$25, +2 Clout, +1 Standing.", hrs

    def liquidate_share(self, player, guild_id=None, inflation_mult=1.0):
        """50% face-value safety-net refund before forced property lot liquidation."""
        sid = _sid(player)
        ps = self.shares.get(sid) or {}
        held = [gid for gid, n in ps.items() if n > 0]
        if not held:
            return 0, None
        gid = guild_id if (guild_id in held) else held[0]
        refund_pct = float((self.cfg.get("share_rules") or {}).get("liquidation_refund_pct", 0.5))
        face = float(self.cfg["guilds"][gid]["share_cost"]) * float(inflation_mult)
        refund = int(round(face * refund_pct))
        ps[gid] -= 1
        if ps[gid] <= 0:
            ps.pop(gid, None)
        player.cash = int(getattr(player, "cash", 0)) + refund
        return refund, gid

    def thriving_guilds(self):
        min_seats = int((self.cfg.get("share_rules") or {}).get("thriving_min_seats", 2))
        counts = {}
        for _s, gmap in self.shares.items():
            for gid, n in gmap.items():
                if n > 0:
                    counts[gid] = counts.get(gid, 0) + 1
        return {gid for gid, c in counts.items() if c >= min_seats}

    def block_synergy_footfall(self, player, district_name):
        if not self.is_enabled():
            return 0
        add = int((self.cfg.get("share_rules") or {}).get("block_synergy_footfall_add", 6))
        for gid, g in (self.cfg.get("guilds") or {}).items():
            if str(g.get("district", "")).lower() == str(district_name or "").lower() and self.is_partner(player, gid):
                return add
        return 0

    def partner_maintenance_hours(self, player, week, base_hours=2):
        if self.is_enabled() and self.is_partner(player, "coop_northgate_tools"):
            key = (_sid(player), "northgate_maint")
            if self.perk_used_week.get(key) != int(week):
                self.perk_used_week[key] = int(week)
                return 1
        return int(base_hours)

    def partner_interview_haggle_bonus(self, player):
        return 1 if (self.is_enabled() and self.is_partner(player, "coop_midtown_press")) else 0

    def partner_food_discount(self, player):
        return 10 if (self.is_enabled() and self.is_partner(player, "coop_harborline_market")) else 0

    def sunday_dividends(self, players, inflation_mult=1.0, owned_lots_by_seat=None):
        """Pay passive Sunday Co-Op Share dividends + Thriving bonus + 3-Stock bonus + Block Synergy."""
        if not self.is_enabled():
            return {}
        sr = self.cfg.get("share_rules") or {}
        cap_mult = min(float(sr.get("endless_dividend_mult_cap", 1.25)), max(1.0, float(inflation_mult)))
        thriving = self.thriving_guilds()
        thr_add = int(sr.get("thriving_bonus_dividend", 4))
        stk_add = int(sr.get("supply_stock_bonus_dividend", 20))
        payouts = {}

        for p in players or []:
            sid = _sid(p)
            ps = self.shares.get(sid) or {}
            total = 0
            for gid, n in ps.items():
                if n <= 0:
                    continue
                g = self.cfg["guilds"][gid]
                base_div = int(round(int(g["sunday_dividend_per_share"]) * int(n) * cap_mult))
                total += base_div
                if gid in thriving:
                    total += thr_add
                if gid in self.stock_bonus_ready:
                    total += stk_add
            if owned_lots_by_seat and sid in owned_lots_by_seat:
                for lot in owned_lots_by_seat[sid]:
                    total += self.block_synergy_footfall(p, lot.get("district"))
            if total > 0:
                p.cash = int(getattr(p, "cash", 0)) + total
            payouts[sid] = total

        self.stock_bonus_ready.clear()
        return payouts

    def bot_step(self, bot_player, week, rem_hours, regular_hours_left, weekly_bills=150, inflation_mult=1.0):
        if not self.is_enabled() or getattr(bot_player, "human", False):
            return 0
        prefs = (self.cfg.get("bot_guild_preferences") or {}).get(getattr(bot_player, "name", ""), ["coop_southside_roasters"])
        for gid in prefs:
            cost = self.share_cost(gid, inflation_mult)
            if getattr(bot_player, "cash", 0) >= cost + 2.5 * weekly_bills:
                ok, _m, h = self.buy_share(bot_player, gid, week, rem_hours, inflation_mult)
                if ok:
                    return h
            if self.player_shares(bot_player).get(gid, 0) >= 1 and regular_hours_left >= 3:
                ok, _m, h = self.run_supply_route(bot_player, gid, week, regular_hours_left)
                if ok:
                    return h
        return 0

    def build_menu(self, player, week, rem_hours, inflation_mult=1.0, in_clinic=False):
        """Structured menu (id: 'coop_hall') compatible with 3D shopcards & Webs grindline2d.py."""
        eh = self.entry_hours(player)
        sid = _sid(player)
        used = (self.action_week.get(sid) == int(week))
        ps = self.player_shares(player)
        tot = sum(ps.values())
        opts = []
        for idx, (gid, g) in enumerate((self.cfg.get("guilds") or {}).items(), 1):
            held = ps.get(gid, 0)
            cost = self.share_cost(gid, inflation_mult)
            dis_why = None
            if in_clinic:
                dis_why = "Unavailable during Clinic"
            elif used:
                dis_why = "1 Co-Op action/wk used"
            elif held >= 2:
                dis_why = "Max 2 Shares in guild"
            elif tot >= 4:
                dis_why = "Max 4 Shares total"
            elif rem_hours < eh + 1:
                dis_why = f"Need {eh + 1}h (have {rem_hours}h)"
            elif getattr(player, "cash", 0) < cost:
                dis_why = f"Need ${cost} (have ${int(player.cash)})"
            opts.append({
                "key": str(idx),
                "category": "buy",
                "item_id": gid,
                "art": f"art/exp_coop/{g['icon']}",
                "label": g["title"],
                "cost": f"${cost} ({eh + 1}h)",
                "detail": f"{g['district']} ({held}/2 Shares, Stock {self.stock.get(gid, 0)}/3): ${g['sunday_dividend_per_share']}/wk Sunday Dividend.",
                "button_label": "Buy Share",
                "disabled": bool(dis_why),
                "disabled_reason": dis_why,
            })
        for gid, held in ps.items():
            if held > 0:
                g = self.cfg["guilds"][gid]
                can_sr = (not used) and (not in_clinic) and rem_hours >= eh + 2
                opts.append({
                    "key": f"sr_{gid}",
                    "label": f"Supply Run: {g['title'][:16]} ({eh + 2}h Reg)",
                    "button_label": f"Supply Run ({eh + 2}h)",
                    "disabled": not can_sr,
                    "disabled_reason": None if can_sr else ("1 Co-Op action/wk used" if used else "Needs 2h Regular (no OT)"),
                })
                break
        opts.append({"key": "", "label": "Leave Co-Op Hall", "button_label": "Close", "disabled": False, "category": "leave"})
        return {
            "id": "coop_hall",
            "title": "Crosstown Co-Op Hall",
            "subtitle": f"Shares: {tot}/4 | Entry: {eh}h ({'Free at Bodega' if eh == 0 else '1h remote'}). 2 Shares = Partner Perk + +$6 Block Synergy.",
            "input_mode": "buttons",
            "options": opts,
        }

#!/usr/bin/env python3
"""GRINDLINE 0.7.13 Core Overhaul v2 helpers (P0_GEM-254: milestone_bonus_claimed guard + Quill/Tally polish)."""
from __future__ import annotations
import copy

BASE_REGULAR_HOURS = 28
OVERTIME_HOURS = 8
MAX_REGULAR_CEILING = 35
OT_BURNOUT_CAP_NORMAL = 2
OT_BURNOUT_CAP_FAMILY = 1

TRANSPORT_BONUS = {"escooter": 2, "hatchback": 4, "suv": 6}
TRANSPORT_TRADEIN_PCT = 0.50

OFFERS = {
    "fast_track": {
        "label": "The Fast Track",
        "shift_pay_mult": 1.10,
        "shift_hours_delta": 1,
        "signing_bonus_by_tier": {3: 250, 5: 600},
        "ot_warning": "Longer shifts (+1h) tighten your 28h week and push into Overtime faster without Transport gear.",
    },
    "prestige_track": {
        "label": "The Prestige Track",
        "shift_pay_mult": 1.00,
        "shift_hours_delta": -1,
        "min_shift_hours": 4,
        "clout_bonus_by_tier": {3: 5, 5: 8},
        "joy_bonus_by_tier": {3: 0, 5: 3},
    },
}


def transport_bonus_hours(player):
    gear = getattr(player, "gear", {}) or {}
    best = 0
    for gid, bonus in TRANSPORT_BONUS.items():
        if gid in gear and not gear[gid].get("mortgaged"):
            best = max(best, bonus)
    return best


def transport_tradein_credit(player, new_gid, gear_catalog):
    if new_gid not in TRANSPORT_BONUS:
        return None, 0
    gear = getattr(player, "gear", {}) or {}
    for old_gid in sorted(TRANSPORT_BONUS, key=TRANSPORT_BONUS.get, reverse=True):
        if TRANSPORT_BONUS[old_gid] < TRANSPORT_BONUS[new_gid] and old_gid in gear:      # upgrades only
            _g = gear_catalog.get(old_gid) or {}
            retail = int((_g.get("bargain") if gear[old_gid].get("bargain") else _g.get("retail")) or 0)   # half of what you paid
            return old_gid, int(round(retail * TRANSPORT_TRADEIN_PCT))
    return None, 0


def regular_ceiling(player):
    """35, less the Travel Flask's hour: grindline_welcome072 adds that one through DECK.hours_mod."""
    return MAX_REGULAR_CEILING - (1 if int(getattr(player, "cc_bonus_hours", 0) or 0) > 0 else 0)


def effective_regular_hours(player, extra_bonus=0):
    total = BASE_REGULAR_HOURS + transport_bonus_hours(player) + int(extra_bonus or 0)
    return min(regular_ceiling(player), max(16, total))


def promotion_pass_chance_pct(need_roll, bonus):
    min_d20 = max(1, int(need_roll) - int(bonus))
    if min_d20 <= 1:
        return 100
    if min_d20 > 20:
        return 0
    return int(round(((21 - min_d20) / 20.0) * 100))


def apply_promotion_fail_pity(player):
    player.standing = min(30, int(getattr(player, "standing", 0)) + 2)
    player.promo_pity_bonus = int(getattr(player, "promo_pity_bonus", 0)) + 1
    return player.promo_pity_bonus


def apply_milestone_offer(player, tier, choice):
    """Apply Tier 3 or Tier 5 competing offer.
    Clock P1_GEM-244 / P0_GEM-254 Locked Guard: lump-sum signing bonus / Clout / Joy are
    once-per-milestone-tier-per-season (tracked via player.milestone_bonus_claimed).
    """
    t = int(tier)
    if t not in (3, 5) or choice not in OFFERS:
        return ""
    cfg = OFFERS[choice]
    player.path = copy.deepcopy(player.path)
    idx = t - 1
    claimed = getattr(player, "milestone_bonus_claimed", None)
    if not isinstance(claimed, set):
        claimed = set(claimed or getattr(player, "milestones_claimed", None) or ())
    player.milestone_bonus_claimed = claimed
    player.milestones_claimed = claimed
    already_claimed = t in claimed
    claimed.add(t)

    if choice == "fast_track":
        for i in range(idx, len(player.path["shift_pay"])):
            player.path["shift_pay"][i] = int(round(player.path["shift_pay"][i] * cfg["shift_pay_mult"]))
            player.path["shift_hours"][i] = int(player.path["shift_hours"][i]) + int(cfg["shift_hours_delta"])
        if already_claimed:
            return "Fast Track accepted: +10% shift pay, +1h shifts (watch Overtime; Tier milestone bonus already claimed this season)."
        bonus = int(cfg["signing_bonus_by_tier"].get(t, 0))
        player.cash += bonus
        return f"Fast Track accepted: +10% shift pay, +1h shifts (watch Overtime), +${bonus:,} signing bonus."
    else:
        for i in range(idx, len(player.path["shift_hours"])):
            player.path["shift_hours"][i] = max(int(cfg["min_shift_hours"]), int(player.path["shift_hours"][i]) + int(cfg["shift_hours_delta"]))
        if already_claimed:
            return "Prestige Track accepted: -1h shifts (min 4h; Tier milestone Clout/Joy already claimed this season)."
        cl = int(cfg["clout_bonus_by_tier"].get(t, 0))
        jy = int(cfg["joy_bonus_by_tier"].get(t, 0))
        player.standing = min(30, int(getattr(player, "standing", 0)) + cl)
        if jy:
            player.bonus_joy = min(25, int(getattr(player, "bonus_joy", 0)) + jy)
        return f"Prestige Track accepted: -1h shifts (min 4h), +{cl} Clout" + (f", +{jy} Joy." if jy else ".")


def apply_career_pivot(player, new_path_id, data):
    if new_path_id not in (data.get("paths") or {}) or new_path_id == player.path_id:
        return False, "Pick a different career path."
    if getattr(player, "career_pivots_used", 0) >= 1:
        return False, "Already pivoted once this season."
    player.path_id = new_path_id
    player.path = copy.deepcopy(data["paths"][new_path_id])
    player.tier = max(1, int(getattr(player, "tier", 1)) - 2)
    keep = 0.50
    try:
        import grindline_skills080 as SK
        if SK.of(player) is not None and SK.of(player).has(player, "transferable_skills"):
            keep = SK.of(player).fx("transferable_skills", "pivot_exp_keep_pct") / 100.0
    except ImportError:
        pass
    player.experience = int(round(float(getattr(player, "experience", 0)) * keep))
    player.career_pivots_used = int(getattr(player, "career_pivots_used", 0)) + 1
    return True, f"Pivoted to {player.path.get('name', new_path_id)} at Tier {player.tier} ({keep:.0%} Experience carried over; earned Role Cards stay in your deck as keepsakes)."


def hands_on_maintenance_lot(player, lot_id, week, lot_name=None):
    if getattr(player, "maint_week", 0) == int(week):
        return False, "Already did Hands-On Maintenance this week."
    player.maint_week = int(week)
    player.maint_lot_id = str(lot_id)
    import grindline_council088 as CO
    joy = 1 + (CO.on().maintenance_joy() if CO.on() is not None else 0)          # 0.8.8: the Green Roof Rebate
    import grindline_city091 as CI
    joy += CI.on().maintenance_joy() if CI.on() is not None else 0                # 0.9.1: the Year of Green Crosstown
    player.bonus_joy = min(25, int(getattr(player, "bonus_joy", 0)) + joy)
    display = str(lot_name or lot_id)
    return True, f"Hands-On Maintenance complete on {display}: 50% upkeep waived and repair roll prevented this Sunday (+{joy} Joy)."


def simultaneous_win_tie_break(candidates, data, prices, deeds_by_id, brink_map=None, brink_first=False):
    if not candidates:
        return None, None
    brink_map = brink_map or {}

    def _key(item):
        p, _wname = item
        nw = float(p.net_worth(prices, deeds_by_id)) if hasattr(p, "net_worth") else float(getattr(p, "cash", 0))
        try:
            m = p.meters(data, prices, deeds_by_id)
            msum = float(m.get("bankroll", 0) + m.get("clout", 0) + m.get("credentials", 0) + m.get("joy", 0))
        except Exception:
            msum = 0.0
        brink_wk = 9999
        b_ent = brink_map.get(id(p)) or brink_map.get(getattr(p, "name", None))
        if isinstance(b_ent, (tuple, list)) and len(b_ent) >= 2:
            brink_wk = int(b_ent[1])
        is_human = 1 if getattr(p, "human", False) else 0
        return (-brink_wk, nw, msum, is_human) if brink_first else (nw, msum, -brink_wk, is_human)

    return max(candidates, key=_key)

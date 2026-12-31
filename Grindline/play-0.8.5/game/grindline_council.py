#!/usr/bin/env python3
"""GRINDLINE Expansion 2: Crosstown Council (P2_GEM-258 + P2_GEM-259 Fix Pass — Codez)."""
from __future__ import annotations

import json
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))

DEFAULT_COUNCIL_DATA = {
    "format": "grindline_exp_council/1",
    "meta": {"id": "exp_council_v1", "expansion_id": "council", "n": 2, "cli_flag": "--exp council"},
    "entry_rule": {
        "from_space_idx": 20,
        "cost_hours_remote": 1,
        "cost_hours_at_hall": 0,
        "max_actions_per_week": 1,
        "landing_on_city_hall_bonus_pull": 1,
        "civic_pull_min": 0,
        "civic_pull_max": 10,
        "max_pull_per_ballot": 5,
        "ballot_cast_hours": 0,
    },
    "election_weeks_by_mode": {
        "classic_24": [5, 11, 17],
        "standard_36": [8, 17, 26],
        "extended_48": [11, 23, 35],
        "endless_step": 12,
    },
    "chair_perk": {"free_remote_desk_errand_per_week": 1, "sunday_clout_add": 1, "tie_break_order": ["highest_clout", "human_seat"]},
    "family_table": {"drop_ordinance_tradeoffs": True, "coop_pull_goal": 6, "coop_grant_cash": 40, "coop_grant_joy": 2},
    "actions": {
        "canvass_block": {"hours": 2, "cash_cost": 0, "allow_overtime": True, "civic_pull": 2, "joy": 1},
        "town_hall_speech": {"hours": 3, "cash_cost": 0, "min_clout": 25, "dc": 12, "on_pass": {"civic_pull": 3, "clout": 2}, "on_fail": {"civic_pull": 1, "standing": 1}},
        "sponsor_civic_grant": {"hours": 1, "cash_cost": 120, "civic_pull": 2, "joy": 1, "weekly_draw_pot_add": 25},
    },
    "ordinances": {
        "ord_green_rebate": {"title": "Green Roof Rebate", "icon": "ord_green_rebate.png", "benefit": {"addon_upkeep_mult_by_id": {"community_garden": 0.5, "solar_roof": 0.5}, "hands_on_maintenance_extra_joy": 1}, "tradeoff": {"storefront_upkeep_add": 2}},
        "ord_small_biz": {"title": "Small Business Saturday", "icon": "ord_small_biz.png", "benefit": {"sunday_footfall_add_ids": ["cafe", "corner_shop", "bnb"], "sunday_footfall_amount": 8, "shop_haggle_dc_delta": -1}, "tradeoff": {"extra_shift_pay_mult": 0.9}},
        "ord_commuter_pass": {"title": "Crosstown Transit Act", "icon": "ord_commuter_pass.png", "benefit": {"station_shortcut_free": True, "move_nudge_per_act": 1}, "tradeoff": {"tax_collector_step_delta": 1}},
        "ord_work_life": {"title": "Right to Unplug", "icon": "ord_work_life.png", "benefit": {"first_overtime_card_zero_burnout": True, "rest_card_joy_add": 1}, "tradeoff": {"overtime_hours_cap_override": 6}},
        "ord_night_school": {"title": "Open Campus Grant", "icon": "ord_night_school.png", "benefit": {"night_study_cash_cost_override": 0, "study_tuition_mult": 0.85}, "tradeoff": {"weekly_food_levy_add": 5}},
        "ord_watch_charter": {"title": "Neighborhood Watch Charter", "icon": "ord_watch_charter.png", "benefit": {"bandit_citywide_block_uses_per_seat": 1, "security_gate_sunday_joy": 1}, "tradeoff": {"clown_swap_radius_delta": 1}},
        "ord_fair_tax": {"title": "Small-Holder Tax Cap", "icon": "ord_fair_tax.png", "benefit": {"tax_collector_cap_override": 300, "weekly_draw_base_pot_add": 30}, "tradeoff": {"ctse_sell_fee_pct": 0.01, "waived_for_paths": ["finance"]}},
        "ord_street_fair": {"title": "Citywide Street Fair", "icon": "ord_street_fair.png", "benefit": {"ice_cream_fee_override": 7, "postman_cash_add": 30, "crossover_event_joy_add": 1}, "tradeoff": {"act_end_sunday_upkeep_add": 15}},
    },
    "bot_voting_preferences": {
        "Tanner Vance": ["ord_small_biz", "ord_work_life", "ord_fair_tax", "ord_street_fair"],
        "Sloane Mercer": ["ord_fair_tax", "ord_night_school", "ord_small_biz", "ord_commuter_pass"],
        "Devon Cho": ["ord_green_rebate", "ord_commuter_pass", "ord_work_life", "ord_watch_charter"],
    },
}

DEFAULT_TOASTS = {
    "canvass_block": "Friendly porch chats all down the block: +2 Civic Pull and +1 Joy.",
    "town_hall_speech_pass": "Standing nod from the wooden benches: +3 Civic Pull and +2 Clout.",
    "town_hall_speech_fail": "The microphone squeaked twice, yet folks respected the effort: +1 Civic Pull and +1 Standing.",
    "sponsor_civic_grant": "Fresh benches on the corner and +$25 in Monday's Weekly Draw drum: +2 Civic Pull and +1 Joy.",
}


def _sid(p):
    return getattr(p, "id", getattr(p, "name", "seat"))


def _read_clout(p, data=None, prices=None, deeds_by_id=None):
    mfn = getattr(p, "meters", None)
    if callable(mfn):
        try:
            res = mfn(data, prices or {}, deeds_by_id or {})
            if isinstance(res, dict) and "clout" in res:
                return int(res["clout"])
            if isinstance(res, (tuple, list)) and len(res) >= 3:
                return int(res[2])
        except Exception:
            pass
    if hasattr(p, "clout"):
        return int(getattr(p, "clout", 0))
    return min(100, int(getattr(p, "standing", 0)) * 3)


def _add_joy(p, delta):
    if not delta:
        return
    if hasattr(p, "bonus_joy"):
        p.bonus_joy = int(getattr(p, "bonus_joy", 0)) + int(delta)
    else:
        p.joy = max(0, min(100, int(getattr(p, "joy", 50)) + int(delta)))


def _add_clout(p, delta):
    if not delta:
        return
    if hasattr(p, "standing"):
        p.standing = max(0, min(30, int(getattr(p, "standing", 0)) + int(delta)))
    else:
        p.clout = max(0, min(100, int(getattr(p, "clout", 0)) + int(delta)))


class CrosstownCouncil:
    def __init__(self, base_dir=None, seed=1, enabled=True, legacy=False, family_table=False, season_mode="standard_36", **kw):
        self.base_dir = base_dir or kw.get("here") or HERE
        self.enabled = bool(enabled) and not bool(legacy)
        self.legacy = bool(legacy)
        self.family_table = bool(family_table)
        self.season_mode = str(season_mode or "standard_36")
        self.rng = random.Random(int(seed if seed is not None else 1) * 977 + 19)
        self.say = kw.get("say") or print
        self.ask = kw.get("ask") or input
        self.auto = bool(kw.get("auto", False))

        self.cfg = dict(DEFAULT_COUNCIL_DATA)
        for fn in ("exp_council.json", "exp_council_CLOCK_v1.json"):
            p = os.path.join(self.base_dir, fn)
            if os.path.isfile(p):
                try:
                    with open(p, "r", encoding="utf-8") as fh:
                        loaded = json.load(fh)
                    if isinstance(loaded, dict) and "ordinances" in loaded:
                        self.cfg = loaded
                        break
                except Exception:
                    pass

        self.text = {}
        tp = os.path.join(self.base_dir, "exp_council_text_QUILL_v1.json")
        if os.path.isfile(tp):
            try:
                with open(tp, "r", encoding="utf-8") as fh:
                    self.text = json.load(fh) or {}
            except Exception:
                pass

        self.pull_by_seat = {}
        self.action_week_by_seat = {}
        self.chair_free_errand_week = 0
        self.active_ordinance_id = None
        self.council_chair_id = None
        self.ballot_pair = []
        self.ballot_votes = {}
        self.weekly_draw_bonus = 0

    def is_active(self):
        return self.enabled and not self.legacy

    def is_election_week(self, week):
        if not self.is_active():
            return False
        wk = int(week)
        ew = self.cfg.get("election_weeks_by_mode") or {}
        if self.season_mode == "endless":
            step = int(ew.get("endless_step", 12))
            return wk >= step and wk % step == 0
        return wk in set(ew.get(self.season_mode, [8, 17, 26]))

    def entry_hours(self, player, week=0):
        if not self.is_active():
            return 0
        pos = int(getattr(player, "pos", 0))
        hall_idx = int((self.cfg.get("entry_rule") or {}).get("from_space_idx", 20))
        if pos == hall_idx:
            return 0
        if self.council_chair_id is not None and _sid(player) == self.council_chair_id and int(week) != self.chair_free_errand_week:
            return 0
        return int((self.cfg.get("entry_rule") or {}).get("cost_hours_remote", 1))

    def get_pull(self, player):
        return int(self.pull_by_seat.get(_sid(player), 0))

    def add_pull(self, player, delta):
        sid = _sid(player)
        mx = int((self.cfg.get("entry_rule") or {}).get("civic_pull_max", 10))
        nxt = max(0, min(mx, self.get_pull(player) + int(delta)))
        self.pull_by_seat[sid] = nxt
        return nxt

    def on_land_city_hall(self, player):
        if not self.is_active():
            return 0
        bonus = int((self.cfg.get("entry_rule") or {}).get("landing_on_city_hall_bonus_pull", 1))
        return self.add_pull(player, bonus)

    def _toast(self, action_id, subkey="toast"):
        ab = ((self.text.get("actions") or {}).get(action_id)) or {}
        if ab.get(subkey):
            return str(ab[subkey])
        if action_id == "town_hall_speech":
            return DEFAULT_TOASTS["town_hall_speech_pass" if subkey == "pass_toast" else "town_hall_speech_fail"]
        return DEFAULT_TOASTS.get(action_id, f"Completed {action_id}.")

    def perform_action(self, player, action_id, week, rem_hours=10, data=None, prices=None, deeds_by_id=None):
        if not self.is_active():
            return False, "Crosstown Council is inactive.", 0
        sid = _sid(player)
        if self.action_week_by_seat.get(sid) == int(week):
            return False, "Already took a Chamber action this week.", 0
        act = (self.cfg.get("actions") or {}).get(action_id)
        if not act:
            return False, "Unknown Chamber action.", 0

        entry_h = self.entry_hours(player, week=week)
        total_hrs = int(act.get("hours", 1)) + entry_h
        cost = int(act.get("cash_cost", 0))
        if int(rem_hours) < total_hrs:
            return False, f"Need {total_hrs}h.", 0
        if int(getattr(player, "cash", 0)) < cost:
            return False, f"Need ${cost}.", 0

        if action_id == "town_hall_speech":
            clout_val = _read_clout(player, data=data, prices=prices, deeds_by_id=deeds_by_id)
            min_c = int(act.get("min_clout", 25))
            if clout_val < min_c:
                return False, f"Requires {min_c} Clout to speak.", 0
            roll = self.rng.randint(1, 20)
            bonus = clout_val // 10
            passed = (roll == 20) or (roll != 1 and roll + bonus >= int(act.get("dc", 12)))
            res = act["on_pass"] if passed else act["on_fail"]
            self.add_pull(player, res.get("civic_pull", 1))
            if "clout" in res:
                _add_clout(player, res["clout"])
            if "standing" in res:
                _add_clout(player, res["standing"])
            if entry_h == 0 and int(getattr(player, "pos", 0)) != 20 and sid == self.council_chair_id:
                self.chair_free_errand_week = int(week)
            self.action_week_by_seat[sid] = int(week)
            return True, self._toast(action_id, "pass_toast" if passed else "fail_toast"), total_hrs

        player.cash = int(getattr(player, "cash", 0)) - cost
        self.add_pull(player, act.get("civic_pull", 2))
        _add_joy(player, act.get("joy", 0))
        if act.get("weekly_draw_pot_add"):
            self.weekly_draw_bonus += int(act["weekly_draw_pot_add"])
        if entry_h == 0 and int(getattr(player, "pos", 0)) != 20 and sid == self.council_chair_id:
            self.chair_free_errand_week = int(week)
        self.action_week_by_seat[sid] = int(week)
        return True, self._toast(action_id, "toast"), total_hrs

    def build_menu(self, player, week, rem_hours, data=None, prices=None, deeds_by_id=None):
        eh = self.entry_hours(player, week=week)
        sid = _sid(player)
        used = (self.action_week_by_seat.get(sid) == int(week))
        pull = self.get_pull(player)
        ord_nm = ((self.cfg.get("ordinances") or {}).get(self.active_ordinance_id) or {}).get("title", "None yet")
        opts = []
        specs = [
            ("1", "canvass_block", "Canvass the Block", "+2 Civic Pull, +1 Joy"),
            ("2", "town_hall_speech", "Town Hall Speech (25+ Clout, DC 12)", "Pass: +3 Pull, +2 Clout | Fail: +1 Pull, +1 Standing"),
            ("3", "sponsor_civic_grant", "Sponsor Civic Grant ($120)", "+2 Civic Pull, +1 Joy, +$25 Weekly Draw pot"),
        ]
        clout_val = _read_clout(player, data=data, prices=prices, deeds_by_id=deeds_by_id)
        for key, aid, lbl, eff in specs:
            act = (self.cfg.get("actions") or {}).get(aid) or {}
            th = int(act.get("hours", 1)) + eh
            cc = int(act.get("cash_cost", 0))
            why = None
            if used:
                why = "1 Chamber action/wk used"
            elif rem_hours < th:
                why = f"Need {th}h"
            elif getattr(player, "cash", 0) < cc:
                why = f"Need ${cc}"
            elif aid == "town_hall_speech" and clout_val < int(act.get("min_clout", 25)):
                why = f"Need {act.get('min_clout', 25)} Clout"
            cost_s = f"{th}h" + (f", ${cc}" if cc else "")
            opts.append({
                "key": key,
                "action_id": aid,
                "category": "buy",
                "item_id": "badge_council_chair" if key == "2" else "badge_vote_open",
                "art": f"art/exp_council/{'badge_council_chair.png' if key == '2' else 'badge_vote_open.png'}",
                "label": lbl,
                "cost": cost_s,
                "detail": eff,
                "effect": eff,
                "button_label": f"{lbl[:18]} ({cost_s})",
                "disabled": bool(why),
                "disabled_reason": why,
            })
        opts.append({"key": "", "label": "Leave Chamber", "button_label": "Close", "disabled": False, "category": "leave"})
        return {
            "id": "council_chamber",
            "title": "Crosstown Council Chamber [C]",
            "subtitle": f"Civic Pull: {pull}/10 | Active Ordinance: {ord_nm} | Entry: {eh}h ({'Free at #20 City Hall' if eh == 0 else '1h remote'}).",
            "input_mode": "buttons",
            "options": opts,
        }

    def open_election_ballot(self, week):
        if not self.is_election_week(week):
            return []
        ords = list((self.cfg.get("ordinances") or {}).keys())
        pool = [o for o in ords if o != self.active_ordinance_id]
        self.ballot_pair = self.rng.sample(pool, min(2, len(pool)))
        self.ballot_votes = {}
        return list(self.ballot_pair)

    def cast_ballot(self, player, ord_id, pull_spend):
        if not self.is_active() or ord_id not in self.ballot_pair:
            return False
        if getattr(player, "in_clinic", False):
            return False
        sid = _sid(player)
        max_b = int((self.cfg.get("entry_rule") or {}).get("max_pull_per_ballot", 5))
        spend = max(0, min(max_b, int(pull_spend), self.get_pull(player)))
        self.pull_by_seat[sid] = self.get_pull(player) - spend
        self.ballot_votes[sid] = {"ord_id": ord_id, "votes": spend}
        return True

    def resolve_election(self, players, data=None, prices=None, deeds_by_id=None):
        if not self.is_active() or not self.ballot_pair:
            return None
        prefs = self.cfg.get("bot_voting_preferences") or {}
        for p in players:
            sid = _sid(p)
            if sid in self.ballot_votes or getattr(p, "in_clinic", False):
                continue
            if not getattr(p, "human", False):
                ranked = prefs.get(getattr(p, "name", ""), [])
                pick = next((o for o in ranked if o in self.ballot_pair), self.ballot_pair[0])
                self.cast_ballot(p, pick, min(3, self.get_pull(p)))

        totals = {o: 0 for o in self.ballot_pair}
        total_pull_spent = 0
        chair_cands = []
        for p in players:
            sid = _sid(p)
            v = self.ballot_votes.get(sid)
            if not v or v["votes"] <= 0:
                continue
            totals[v["ord_id"]] = totals.get(v["ord_id"], 0) + v["votes"]
            total_pull_spent += v["votes"]
            cl = _read_clout(p, data=data, prices=prices, deeds_by_id=deeds_by_id)
            chair_cands.append((v["votes"], cl, 1 if getattr(p, "human", False) else 0, sid))

        winner_ord = max(self.ballot_pair, key=lambda o: totals.get(o, 0))
        self.active_ordinance_id = winner_ord
        if chair_cands:
            chair_cands.sort(key=lambda x: (x[0], x[1], x[2]), reverse=True)
            self.council_chair_id = chair_cands[0][3]
        else:
            self.council_chair_id = None

        coop_awarded = False
        if self.family_table:
            ft = self.cfg.get("family_table") or {}
            if total_pull_spent >= int(ft.get("coop_pull_goal", 6)):
                coop_awarded = True
                for p in players:
                    p.cash = int(getattr(p, "cash", 0)) + int(ft.get("coop_grant_cash", 40))
                    _add_joy(p, int(ft.get("coop_grant_joy", 2)))

        return {
            "active_ordinance": self.active_ordinance_id,
            "council_chair": self.council_chair_id,
            "totals": totals,
            "coop_grant_awarded": coop_awarded,
        }

    def active_effects(self):
        if not self.is_active() or not self.active_ordinance_id:
            return {"benefit": {}, "tradeoff": {}}
        od = (self.cfg.get("ordinances") or {}).get(self.active_ordinance_id) or {}
        return {
            "benefit": dict(od.get("benefit") or {}),
            "tradeoff": {} if self.family_table else dict(od.get("tradeoff") or {}),
        }

    def hud_pill_state(self, week):
        if not self.is_active():
            return None
        return {
            "active_ordinance": self.active_ordinance_id,
            "council_chair": self.council_chair_id,
            "vote_open": self.is_election_week(week),
            "badge_chair_icon": "art/exp_council/badge_council_chair.png",
            "badge_vote_icon": "art/exp_council/badge_vote_open.png",
        }

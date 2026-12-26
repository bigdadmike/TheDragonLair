"""GRINDLINE 0.6.2 Core Gameplay & Mode Systems (0.7.13 Wave 3c: Idle Pay cap 28h + Endless 36w year_len)."""
import random
import sys

import grindline_rulings0717 as RL  # 0.7.17 rules fixes; RL.on() is None under older rules
import grindline_skills080 as SK

IDLE_PAY_CAP = 28

POLICIES = {
    "care": {"id": "care", "name": "Crosstown Care", "domain": "Health", "standard": 35, "cut_rate": 18,
             "covers": "Illness, flu, and clinic curveballs", "event_ids": {"ev_flu", "ev_dental", "ev_burnout_scare", "ev_clinic"}},
    "shield": {"id": "shield", "name": "Harborline Shield", "domain": "Renters & Gear", "standard": 30, "cut_rate": 15,
               "covers": "Boiler, car, transit damage curveballs, and weekly bargain gear flaws",
               "event_ids": {"ev_car", "ev_boiler", "ev_pipe", "ev_leak", "ev_theft", "ev_fender"}},
    "continuity": {"id": "continuity", "name": "Crosstown Continuity", "domain": "Job & Income", "standard": 30, "cut_rate": 15,
                   "covers": "Audit fees, transit strikes, and sudden hours/income shocks",
                   "event_ids": {"ev_strike", "ev_audit", "ev_layoff", "ev_furlough"}},
}

SEASON_MODES = {
    "standard": {"max_weeks": 24, "act_len": 6, "tier_open_week": {"5": 13, "6": 19}, "bankdiv": 130, "singularity_nw": 19500, "corner_office_max_week": 23},
    "extended": {"max_weeks": 36, "act_len": 9, "tier_open_week": {"5": 19, "6": 28}, "bankdiv": 180, "singularity_nw": 27000, "corner_office_max_week": 35},
    "endless": {"max_weeks": 9999, "act_len": 9, "year_len": 36, "tier_open_week": {"5": 19, "6": 28}, "bankdiv": 420, "singularity_nw": 52000, "corner_office_max_week": 9999, "inflation_step_weeks": 12, "inflation_step_pct": 0.10, "inflation_cap": 2.0},
}


def _gp():
    return sys.modules.get("grindline_play")


def _set_menu(menu):
    gp = _gp()
    if gp and hasattr(gp, "set_menu"):
        gp.set_menu(menu)


def money(v):
    return f"-${-v:,.0f}" if v < 0 else f"${v:,.0f}"


def calc_idle_pay(base_hours, hours_spent, rate=5, max_regular_hours=None):
    cap = IDLE_PAY_CAP if max_regular_hours is None else int(max_regular_hours)
    reg_cap = min(cap, max(0, int(base_hours)))
    idle_h = max(0, reg_cap - max(0, int(hours_spent)))
    return idle_h, idle_h * int(rate)


INFLATION = {"start_week": 25, "step_weeks": 12, "step_pct": 0.10, "cap": 2.0}


def endless_inflation_mult(week, start_after=None):
    start_after = (int(INFLATION["start_week"]) - 1) if start_after is None else start_after
    if int(week) <= start_after:
        return 1.0
    step = max(1, int(INFLATION["step_weeks"]))
    steps = (int(week) - start_after + step - 1) // step
    return min(float(INFLATION["cap"]), round(1.0 + float(INFLATION["step_pct"]) * steps, 2))


def format_season_week(week, mode="standard", year_len=36):
    """0.7.13 Wave 3c (Gamerz P1 fix): Endless uses 36-week year_len matching grindline_078_balance.json."""
    w = max(1, int(week))
    if mode == "endless":
        yl = max(1, int(year_len or 36))
        return f"Year {1 + (w - 1) // yl} · Week {1 + (w - 1) % yl}"
    max_w = SEASON_MODES.get(mode, SEASON_MODES["standard"])["max_weeks"]
    return f"Wk {w}/{max_w}"


class Systems062:
    def __init__(self, seed=1, enabled=True, season_mode="standard", say=None, ask=None, auto=False, idle_cap=None):
        self.enabled = bool(enabled)
        self.season_mode = season_mode if season_mode in SEASON_MODES else "standard"
        self.rng = random.Random(int(seed if seed is not None else 1) * 211 + 43)
        self._custom_say = say
        self._custom_ask = ask
        self.auto = bool(auto)
        self.idle_cap = IDLE_PAY_CAP if idle_cap is None else int(idle_cap)
        self.week = 0
        self.st = {}
        self.ticker = []
        self.log = []

    def say(self, text=""):
        if self._custom_say is not None:
            self._custom_say(text)
            return
        gp = _gp()
        if gp and callable(getattr(gp, "say", None)):
            gp.say(text)
        else:
            print(text)

    def ask(self, prompt=""):
        fn = self._custom_ask
        if fn is None:
            gp = _gp()
            fn = getattr(gp, "ask", None) if gp else None
        if fn is None:
            fn = input
        try:
            return fn(prompt)
        except EOFError:
            return ""

    def S(self, p):
        pid = id(p)
        if pid not in self.st:
            is_human_live = bool(getattr(p, "human", False) and not self.auto)
            self.st[pid] = {
                "shop_errand_week": 0, "exchange_unlocked_week": 0, "redraw_week": 0,
                "auto_invest": (not is_human_live), "policies": {},
                "last_idle_hours": 0, "last_idle_pay": 0, "section_4b_denials": 0, "claims_covered": 0,
            }
        return self.st[pid]

    def week_open(self, week):
        self.week = int(week)

    def should_auto_invest(self, p):
        if not self.enabled or not getattr(p, "human", False) or self.auto:
            return True
        gp = _gp()
        if gp and (gp.PLAY or {}).get("auto"):
            return True
        if gp is not None and getattr(gp, "R17", None) is not None:
            return False                # 0.7.17: Auto-Invest is a weekly amount into the Index, not the rivals' trading brain
        return bool(self.S(p)["auto_invest"])

    def exchange_cost_hours(self, p, nx=None):
        if not self.enabled or p is None:
            return 0
        if self.S(p)["exchange_unlocked_week"] == self.week:
            return 0
        if int(getattr(p, "pos", -1)) == 16 or getattr(p, "path_id", "") == "finance":
            return 0
        gear = getattr(p, "gear", {}) or {}
        if "monitors" in gear and not gear["monitors"].get("mortgaged"):
            return 0
        if nx and nx.get("free_trade"):
            return 0
        return 1

    def policy_for_event(self, ev):
        if not isinstance(ev, dict):
            return None
        ev_id = str(ev.get("id") or "")
        for pk, pinfo in POLICIES.items():
            if ev_id in pinfo["event_ids"]:
                return pk
        return "shield" if ev.get("insurable") else None

    def try_cover_claim(self, p, policy_key, label="unexpected loss", warranty_covered=False, herald_countered=False):
        if warranty_covered:
            return True, "warranty"
        if herald_countered:
            return True, "herald_counter"
        if not self.enabled or p is None or policy_key not in POLICIES:
            return False, "uninsured"
        s = self.S(p)
        tier = s["policies"].get(policy_key)
        if not tier:
            return False, "uninsured"
        pinfo = POLICIES[policy_key]
        if tier == "standard":
            s["claims_covered"] += 1
            msg = f"{pinfo['name']} (Standard) covered {label} ($0 deductible)."
            if getattr(p, "human", False) and not self.auto:
                self.say("  " + msg)
            self.log.append((self.week, msg))
            return True, "standard_covered"
        roll = 6 if SK.of(p) is not None and SK.of(p).claim_always_pays(p) else RL.roll(p, self.rng, 6, f"{pinfo['name']} (Cut-Rate)", f"{label[:1].upper() + label[1:]}: roll your d6. On a 1 your claim is refused and costs $35.")
        if roll >= 2:
            s["claims_covered"] += 1
            msg = f"{pinfo['name']} (Cut-Rate, d6={roll}) covered {label}."
            if getattr(p, "human", False) and not self.auto:
                self.say("  " + msg)
            self.log.append((self.week, msg))
            return True, "cut_rate_covered"
        s["section_4b_denials"] += 1
        p.cash -= 35
        p.bonus_joy = max(-25, p.bonus_joy - 1)
        denial = f"Excluded under Section 4B - {pinfo['name']} denied {label} (-$35 claim fee, -1 Joy)."
        if getattr(p, "human", False) and not self.auto:
            self.say("  " + denial)
        self.ticker.append(denial)
        self.log.append((self.week, denial))
        return False, "section_4b_denied"

    def apply_week_close_idle_and_upkeep(self, p, base_hours, hours_spent, week):
        if not self.enabled or p is None:
            return 0, 0
        s = self.S(p)
        idle_h, idle_cash = calc_idle_pay(base_hours, hours_spent, rate=5, max_regular_hours=self.idle_cap)
        s["last_idle_hours"] = idle_h
        s["last_idle_pay"] = idle_cash
        if idle_cash > 0:
            p.cash += idle_cash
        prem_paid = 0
        infl = endless_inflation_mult(week) if self.season_mode == "endless" else 1.0
        for pk in list(s["policies"].keys()):
            tier = s["policies"][pk]
            pinfo = POLICIES.get(pk)
            if not pinfo:
                continue
            prem = int(round(pinfo[tier] * infl))
            if p.cash >= prem:
                p.cash -= prem
                prem_paid += prem
            else:
                del s["policies"][pk]
                lapse = f"{pinfo['name']} lapsed cleanly on Sunday Upkeep."
                self.ticker.append(lapse)
                self.log.append((week, lapse))
        return idle_cash, prem_paid

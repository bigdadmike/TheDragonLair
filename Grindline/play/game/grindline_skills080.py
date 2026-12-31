#!/usr/bin/env python3
"""GRINDLINE 0.8.0: 14 skills, 32 feats and 8 career abilities, for the player. The rivals get nothing in this build (Gandor).

Every number and every word is in grindline_skills_feats.json. The part hangs on grindline_play.R17 as "skills", so an older
season and the legacy rules never see it, and "Skills and feats: off" on the welcome means it is not there at all.

How the other files use it
    import grindline_skills080 as SK
    s = SK.on()                     the part, or None
    s.rank(p, "handy")              0 to 3; s.has(p, "early_bird")   True or False. A rival always has 0 and False.
Two weekly caps: weekly_bonus_hours() and weekly_bonus_cash() hand out what still fits this week and no more.
What helped you is kept in helped() and shown when the week closes, so a feat that works is a feat you see working."""
from __future__ import annotations

import copy
import json
import os
import random
import re
import sys

import grindline_rulings0717 as RL

HERE = os.path.dirname(os.path.abspath(__file__))
FILE = "grindline_skills_feats.json"
BUILD = None             # bots: {"skills": {...}, "feats": [...]} for the player's seat; None = the career's own six points and two feats
OFF = False              # bots: count a season without the part
NOT_CAPPED = {"traffic_dodger", "detour_proof", "handy", "gym_buddy", "fix_it"}       # they give back a loss, or shorten one errand
BOT_FEATS = ("early_bird", "firm_handshake", "coupon_clipper", "promise_keeper", "clean_inbox", "corner_office_eye", "homebody",
             "silver_lining", "rainy_day_jar", "good_references", "deep_sleeper", "calm_under_fire")
LATER = {"returned_wallet": "act 2", "cosigned": "act 3", "helped_rival": "act 4", "took_credit": "act 3"}


def load(here=None):
    with open(os.path.join(here or HERE, FILE), encoding="utf-8") as f:
        return json.load(f)


def on():
    """The skills of the season that is being played, or None."""
    gp = sys.modules.get("grindline_play")
    r17 = getattr(gp, "R17", None) if gp is not None else None
    return r17.get("skills") if r17 is not None else None


def of(p):
    """The part when this seat has a build, else None: s = SK.of(p); if s: ..."""
    s = on()
    return s if s is not None and s.of(p) is not None else None


def build(rules):
    import grindline_rules0717 as R
    if OFF or not R.at_least(getattr(rules, "edition", None), "0.8.0"):
        return None
    if (rules.gp.PLAY.get("person") or {}).get("skills_on") is False:
        return None
    return SkillsFeatsManager(rules=rules)


def money(v):
    v = int(round(v))
    return f"-${-v:,}" if v < 0 else f"${v:,}"


def plural(n, w):
    return f"{n} {w}" + ("" if n == 1 else "s")


class SkillsFeatsManager:
    def __init__(self, enabled=True, legacy=False, dice="system", own_roll=None, rules=None, data=None):
        import grindline_rules0717 as R
        self.partly = []                       # (helper, points that fit) when only some did
        self.nothing = []                      # helpers whose points found a full meter, since the last window
        self.r = rules
        self.gp = rules.gp if rules is not None else sys.modules.get("grindline_play")
        self.doc = data or load(rules.here if rules is not None else None)
        self.enabled = bool(enabled) and not legacy
        self.own_roll_fn = own_roll
        self.dice = dice
        self.R = self.doc["rules"]
        self.sk = {s["id"]: s for s in self.doc["skills"]}
        self.ft = {f["id"]: f for f in self.doc["feats"]}
        self.ab = {a["path"]: a for a in self.doc["abilities"]}
        mode = ((rules.data.get("meta") or {}).get("mode_id") if rules is not None else None) or "standard_36"
        caps = (self.R.get("caps_by_season") or {}).get(mode) or {}
        self.cap_h = int(caps.get("hours", self.R["weekly_hours_cap"]))
        self.cap_c = int(caps.get("cash", self.R["weekly_cash_cap"]))
        self.week = 0
        self.S = {}
        self.new2 = rules is None or R.at_least(getattr(rules, "edition", None), "0.8.0-2")        # Gandor's three rulings of 14:49
        full = (self.R.get("full_bankroll" if self.new2 else "full_bankroll_step1") or {}).get(mode)      # Gandor, 11:53: with skills on, the short season's full Bankroll costs more
        if full and self.enabled and rules is not None and hasattr(self.gp, "TUNE"):
            self.gp.TUNE["bankdiv"] = int(full) // 100

    # ------------------------------------------------------------------ who has what
    @staticmethod
    def _key(p):
        return str(getattr(p, "name", "?"))

    def of(self, p):
        return self.S.get(self._key(p)) if self.enabled else None

    def set_build(self, p, skills=None, feats=None):
        if not self.enabled:
            return
        ranks = {k: max(0, min(int(self.R["max_skill_rank"]), int(v))) for k, v in (skills or {}).items() if k in self.sk and int(v) > 0}
        self.S[self._key(p)] = {"skills": ranks, "feats": [f for f in dict.fromkeys(feats or []) if f in self.ft],
                                "best_tier": int(getattr(p, "tier", 1) or 1), "hours": 0, "cash": 0, "used": {}, "armed": {}, "n": {},
                                "helped": [], "next_try": 0}

    assign_build = set_build

    def skills_of(self, p):
        s = self.of(p)
        return dict(s["skills"]) if s else {}

    def feats_of(self, p):
        s = self.of(p)
        return list(s["feats"]) if s else []

    def rank(self, p, k):
        s = self.of(p)
        return int(s["skills"].get(k, 0)) if s else 0

    def has(self, p, k):
        s = self.of(p)
        return bool(s and k in s["feats"])

    def num(self, group, k, name):
        return (self.sk if group == "skill" else self.ft)[k]["effect"][name]

    def fx(self, k, name):
        return self.ft[k]["effect"][name]

    def live(self, p):
        return RL.live(p)

    def note(self, p, k, words):
        """What helped this week, for the Week Closed page. k is a skill, feat or ability id, or a name."""
        s = self.of(p)
        if s is None:
            return
        name = (self.sk.get(k) or self.ft.get(k) or {}).get("name") or k
        s["helped"].append((name, words))
        if self.live(p) and self.r is not None:
            self.r.say(f"   {name}: {words}")

    def helped(self, p):
        """One line for each thing that helped, the same thing once: 'Coupon Clipper: $10 off food'."""
        out = {}
        for name, w in (self.of(p) or {}).get("helped") or []:
            ws = out.setdefault(name, {})
            ws[w] = ws.get(w, 0) + 1
        times = lambda n: "" if n == 1 else ", twice" if n == 2 else f", {n} times"       # Oracle: two promises kept, one line that counted one
        return [f"{n}: {'; '.join(w + times(k) for w, k in ws.items()) if len(ws) > 1 else ''.join(w + times(k) for w, k in ws.items())}" for n, ws in out.items()]

    # ---- things that rest for some weeks
    def ready(self, p, k, weeks=1, week=None):
        s = self.of(p)
        if s is None or (k in self.ft and k not in s["feats"]):
            return False
        w = int(week or self.week)
        last = s["used"].get(k)
        return last is None or w - int(last) >= int(weeks)

    def use(self, p, k, week=None):
        self.of(p)["used"][k] = int(week or self.week)

    def cooldown(self, k):
        e = self.ft[k]["effect"] if k in self.ft else {}
        return int(e.get("every_n_weeks") or e.get("cooldown_weeks") or (10 ** 6 if (self.ft.get(k) or {}).get("use") == "season" else 1))

    # ------------------------------------------------------------------ the two caps
    def room_hours(self, p):
        s = self.of(p)
        return max(0, self.cap_h - s["hours"]) if s else 0

    def room_cash(self, p):
        s = self.of(p)
        return max(0, self.cap_c - s["cash"]) if s else 0

    def weekly_bonus_hours(self, p, amount, source=""):
        s, n = self.of(p), max(0, int(amount))
        if s is None:
            return 0
        if source in NOT_CAPPED:
            return n
        n = min(n, self.room_hours(p))
        s["hours"] += n
        return n

    def weekly_bonus_cash(self, p, amount, source=""):
        s, n = self.of(p), max(0, int(round(amount)))
        if s is None:
            return 0
        n = min(n, self.room_cash(p))
        s["cash"] += n
        return n

    # ------------------------------------------------------------------ hooks from R17
    def start_season(self, players, prices):
        for p in players:                                                # one person, or each of a table's in turn (0.8.1)
            if getattr(p, "human", False):
                self._start(p)

    def _start(self, me):
        who = self.gp.PLAY.get("person") or {}
        if who.get("skills") or who.get("feats"):
            self.set_build(me, who.get("skills"), who.get("feats"))
        elif BUILD is not None:
            self.set_build(me, BUILD.get("skills"), BUILD.get("feats"))
        else:
            self.set_build(me, self.doc["starter_packs"].get(me.path_id), BOT_FEATS[:int(self.R["starting_feats"])])

    def week_open(self, week, players):
        self.week = int(week)
        for p in players:
            s = self.of(p)
            if s:
                s["hours"], s["cash"], s["n"], s["helped"] = 0, 0, {}, []

    def monday_hours(self, p):
        """Early Bird: the week starts with one more hour."""
        if not self.has(p, "early_bird"):
            return 0
        n = self.weekly_bonus_hours(p, self.fx("early_bird", "regular_hours_add"), "early_bird")
        if n:
            self.note(p, "early_bird", f"+{plural(n, 'hour')}")
        return n

    def shift_paid(self, p, amount, week):
        pass

    def sunday(self, p, week, ctx):
        """Before food and rent: Landlord's Touch."""
        if self.has(p, "landlords_touch"):
            pr = getattr(self.gp, "PROPERTY", None)
            lots = len(pr.lots_of(p)) if pr is not None else 0
            n = self.weekly_bonus_cash(p, min(lots * self.fx("landlords_touch", "rent_bonus_per_lot"), self.fx("landlords_touch", "weekly_cap")), "landlords_touch")
            if n:
                p.cash += n
                self.note(p, "landlords_touch", f"+{money(n)} rent")

    def sunday_lines(self, p):
        ls = self.helped(p)
        return ["What helped you: " + "; ".join(ls[:5]) + ("." if len(ls) <= 5 else f"; and {len(ls) - 5} more.")] if ls else []

    # ------------------------------------------------------------------ food
    def _food_off(self, p, base, special=None):
        s = self.of(p)
        if s is None:
            return 0, []
        special = bool(s["armed"].get("house_special") == self.week) if special is None else special
        parts = [("budgeting", self.rank(p, "budgeting") * self.sk["budgeting"]["effect"]["food_discount_per_rank"]),
                 ("coupon_clipper", self.fx("coupon_clipper", "food_discount") if self.has(p, "coupon_clipper") else 0),
                 ("House Special", self.ab["hospitality"]["effect"]["food_off"] if special else 0)]
        want = min(sum(n for _, n in parts), max(0, int(base) - int(self.R["food_floor"])))
        return want, [k for k, n in parts if n]

    def food_shown(self, p, base):
        """What the groceries will cost, without using anything up."""
        want, _ = self._food_off(p, base)
        return float(base) - min(want, self.room_cash(p))

    def weekly_food_cost(self, p, base_food=60, house_special_active=None):
        want, who = self._food_off(p, base_food, house_special_active)
        n = self.weekly_bonus_cash(p, want, "food")
        if n and who:
            self.note(p, who[0], f"{money(n)} off food")
        return float(base_food) - n

    def check_meal_prepper(self, p, own_roll=None):
        """Food was skipped. Meal Prepper rolls a d6: on 4 or more there is no Hangry card."""
        if self.of(p) is not None and own_roll is None and not self.has(p, "meal_prepper"):
            return False
        need = int(self.fx("meal_prepper", "d6_min"))
        r = self._die(p, 6, "Meal Prepper", f"You skipped food this week. Roll your d6: on {need} or more you had something in the freezer, and no Hangry card.", own_roll)
        if r >= need:
            self.note(p, "meal_prepper", "no Hangry card")
        return r >= need

    # ------------------------------------------------------------------ dice
    def _die(self, p, sides, title, text, own_roll=None):
        fn = own_roll or self.own_roll_fn
        if fn is not None:
            return int(fn(sides, title))
        rng = self._rng(title)
        return RL.roll(p, rng, sides, title, text)

    def _rng(self, what):
        """Its own dice, so a season without a feat rolls the same numbers as before."""
        if not hasattr(self, "_dice"):
            self._dice = random.Random(f"{self.r.seed if self.r is not None else 1}:skills")
        return self._dice

    def roll_paperwork_pro(self, p, own_roll=None, sides=20, title="Paperwork Pro", text="Roll a die."):
        a = self._die(p, sides, title, text + " This is the first of two: the higher one counts.", own_roll)
        b = self._die(p, sides, title, f"You had {a}. Paperwork Pro gives you a second die. Roll it and press that number too.", own_roll)
        self.note(p, "paperwork_pro", f"{a} and {b}, the higher counts")
        return max(a, b)

    def reroll_bargain_flaw(self, p, week=None, own_roll=None, what="It"):
        """A used item turned out flawed. Once a week Thrift Eye rolls again. Returns the new number, or None."""
        if own_roll is None and not self.ready(p, "thrift_eye", 1, week):
            return None
        if self.of(p) is not None:
            self.use(p, "thrift_eye", week)
        r = self._die(p, 6, "Thrift Eye", f"{what} came up flawed. Thrift Eye lets you roll again. Keep the new number, whatever it is: on a 1 it is still flawed.", own_roll)
        self.note(p, "thrift_eye", "rolled again" + (", and it works" if r != 1 else ""))
        return r

    def flaw_stopped(self, p, name):
        """True when a flaw that was just rolled does nothing after all (a new roll, or Fix It Myself)."""
        s = self.of(p)
        if s is None:
            return False
        r = self.reroll_bargain_flaw(p, what=f"Your {name}")
        if r is not None and r != 1:
            return True
        return self.fix_it(p, f"your {name}")

    def fix_it(self, p, what):
        s = self.of(p)
        if s and s["armed"].pop("fix_it", None):
            self.note(p, "Fix It Myself", f"you mended {what}")
            return True
        return False

    def flaw_cut(self, p, hours, cash):
        """Handy: a flaw costs a quarter less for each rank. Hours round in your favor. Returns (hours, cash)."""
        m = 1 - self.sk["handy"]["effect"]["flaw_reduction_pct_per_rank"] * self.rank(p, "handy") / 100.0
        if m >= 1:
            return hours, cash
        self.note(p, "handy", "a flaw cost you less")
        return int(hours * m), int(round(cash * m))

    def escape(self, p, what, saves):
        """One d20 to get out of trouble on the street: Street Smarts adds to it, Paperwork Pro rolls twice at the Permit Office."""
        k, pro = self.rank(p, "street_smarts"), what == "dmv" and self.has(p, "paperwork_pro")
        if not k and not pro:
            return False
        add, need = 2 * k, int(self.R["escape_need"])
        t = {"dmv": "The Permit Office line", "gridlock": "Gridlock", "bandit": "The Bandit", "wildcard": "Trouble on the street"}[what]
        words = f"Roll your d20" + (f". You add {add} for Street Smarts" if add else "") + f": {need} or more and you {saves}."
        r = self.roll_paperwork_pro(p, sides=20, title=t, text=words) if pro else self._die(p, 20, t, words)
        won = r + add >= need
        if self.live(p):
            self.gp.tell(p, f"{t}: " + ("you got out of it" if won else "no way around it"),
                         [f"You rolled {r}" + (f" and added {add}" if add else "") + f". You needed {need}."], menu_id="notice_r2")
        if won:
            self.note(p, "street_smarts" if k else "paperwork_pro", "got you out of trouble")
        return won

    # ------------------------------------------------------------------ interviews
    def interview_list(self, p):
        """[(name, +n)] for the next interview roll. Reads only."""
        s = self.of(p)
        if s is None:
            return []
        out = [("Small Talk", self.rank(p, "small_talk") * self.sk["small_talk"]["effect"]["interview_bonus_per_rank"]),
               ("Firm Handshake", self.fx("firm_handshake", "interview_bonus") if self.has(p, "firm_handshake") else 0),
               ("Good References", s["next_try"] if self.has(p, "good_references") else 0),
               ("Pull Strings", self.ab["corporate"]["effect"]["interview_bonus"] if s["armed"].get("interview") else 0)]
        return [(n, v) for n, v in out if v]

    def interview(self, p):
        return sum(v for _, v in self.interview_list(p))

    def after_interview(self, p, passed):
        s = self.of(p)
        if s is None:
            return
        for n, v in self.interview_list(p):
            self.note(p, n, f"+{v} on your interview")
        s["armed"].pop("interview", None)
        s["next_try"] = 0 if passed else int(self.fx("good_references", "next_try_bonus"))

    def dispute(self, p):
        """People Reading, in court and at HR and on Reply All."""
        return self._reading(p) + self._crafts(p)

    def _reading(self, p):
        return self.rank(p, "people_reading") * self.sk["people_reading"]["effect"]["dispute_bonus_per_rank"]

    def _crafts(self, p):
        """0.9.1: the Master of Crafts plaque, in Endless."""
        c = getattr(self.gp, "city_on", lambda: None)()
        return c.crafts(p) if c is not None else 0

    def dispute_words(self, p):
        n, c = self._reading(p), self._crafts(p)
        return (f" People Reading adds {n}." if n else "") + (f" Your Master of Crafts plaque adds {c}." if c else "")

    def halved(self, p, n):
        """Calm Under Fire: court and HR take half."""
        if n and self.has(p, "calm_under_fire"):
            self.note(p, "calm_under_fire", "you lost only half")
            return int(n * self.fx("calm_under_fire", "loss_mult"))
        return n

    def clout_safe(self, p, n=1):
        """Pull Strings can stop one loss of Clout. True when it just did."""
        s = self.of(p)
        if n and s and s["armed"].pop("clout", None):
            self.note(p, "Pull Strings", f"stopped a loss of {abs(int(n))} Clout")
            if self.live(p):
                self.gp.tell(p, "Pull Strings", [f"You would have lost {abs(int(n))} Clout. You made a call, and you didn't."], menu_id="notice_r2")
            return True
        return False

    # ------------------------------------------------------------------ bills
    def sudden_bill(self, p, cash, ev=None):
        """cash is negative. A sudden bill, after what helps against it."""
        s = self.of(p)
        if s is None or cash >= 0:
            return cash
        eid = (ev or {}).get("id")
        if eid in ("ev_car", "ev_boiler") and self.fix_it(p, "it"):
            return 0
        if eid == "ev_dental":
            cash = -self.clinic_bill(p, -cash)
        keep = float(self.fx("rainy_day_jar", "protected_cash"))
        if p.cash + cash < keep and p.cash > 0 and self.ready(p, "rainy_day_jar", self.cooldown("rainy_day_jar")):
            cash = -max(0.0, float(p.cash) - keep)
            self.use(p, "rainy_day_jar")
            self.note(p, "rainy_day_jar", f"kept your last {money(min(keep, p.cash))}")
        return cash

    def clinic_bill(self, p, cost):
        k = self.rank(p, "self_care")
        if not k or cost <= 0:
            return cost
        off = int(round(cost * k * self.sk["self_care"]["effect"]["clinic_cut_pct_per_rank"] / 100.0))
        if off:
            self.note(p, "self_care", f"{money(off)} off the Clinic's bill")
        return cost - off

    def fine(self, p, cost):
        """Budgeting trims a fine: the tax, the court's bill, the Audit's penalty."""
        k = self.rank(p, "budgeting")
        if not k or cost <= 0:
            return cost
        off = int(round(cost * k * self.sk["budgeting"]["effect"]["fine_cut_pct_per_rank"] / 100.0))
        if off:
            self.note(p, "budgeting", f"{money(off)} off a fine")
        return cost - off

    def clinic_weeks(self, p, weeks, family=False):
        if weeks > 1 and not family and self.ready(p, "fast_recovery", self.cooldown("fast_recovery")):
            self.use(p, "fast_recovery")
            self.note(p, "fast_recovery", "one week at the Clinic, not two")
            return int(self.fx("fast_recovery", "clinic_weeks"))
        return weeks

    def lot_price(self, p, price):
        k = self.rank(p, "fine_print")
        return price * (1 - self.sk["fine_print"]["effect"]["closing_cut_pct"][k - 1] / 100.0) if k else price

    def claim_always_pays(self, p):
        return self.rank(p, "fine_print") > 0

    def repair(self, p, cost, what):
        return 0 if cost > 0 and self.fix_it(p, what) else cost

    def maintenance_hours(self, p, hours=2):
        s = self.of(p)
        if s is None:
            return hours
        if s["armed"].get("fix_it"):
            return 0
        return max(1, hours - self.sk["handy"]["effect"]["maint_hours_saved"]) if self.rank(p, "handy") else hours

    # ------------------------------------------------------------------ the street
    def gridlock(self, p, hours):
        return max(0, hours - self.fx("traffic_dodger", "gridlock_hours_saved")) if self.has(p, "traffic_dodger") else hours

    def detour(self, p, hours):
        """hours is negative."""
        if hours < 0 and self.has(p, "detour_proof"):
            back = min(-hours, self.fx("detour_proof", "detour_hours_saved"))
            self.note(p, "detour_proof", f"{plural(back, 'hour')} back")
            return hours + back
        return hours

    def shortcut(self, p):
        if not self.has(p, "shortcut_runner"):
            return 0
        n = self.weekly_bonus_hours(p, self.fx("shortcut_runner", "hours_back"), "shortcut_runner")
        if n:
            self.note(p, "shortcut_runner", f"{plural(n, 'hour')} back")
        return n

    def nudge(self, p, spin, step, names):
        """Commuter, rank 3: the roll is known. Asks, and returns the squares to walk."""
        k = self.rank(p, "commuter")
        if not k:
            return spin
        most = min(k, self.sk["commuter"]["effect"]["max_nudge"])
        if self.new2:                                      # every dot chooses after the roll: 1 square every second week, 1 every week, 2 every week
            most = 2 if k >= 3 else 1
            if k == 1 and not self.ready(p, "commuter", 2):
                return spin
        picks = [n for n in range(max(1, spin - most), spin + most + 1)]
        if not self.live(p):
            return spin
        if k < self.sk["commuter"]["effect"]["decide_after_roll_rank"] and not self.new2:
            return spin
        say = self.R["commuter_ask"]
        opts = [self._opt("" if n == spin else str(n), (say["keep"] if n == spin else say["more" if n > spin else "fewer"]).format(k=abs(n - spin), n=spin, square=names[step(p.pos, n)]),
                          square=int(step(p.pos, n)), steps=n) for n in picks]
        a = self._ask(p, {"id": "skill_nudge", "title": f"You rolled {spin}", "input_mode": "buttons", "options": opts,
                          "subtitle": say["text"] + (f" Your {spin} ends at {names[step(p.pos, spin)]}." if self.new2 else "")}, " Walk how far? ")
        n = int(a) if a.isdigit() and int(a) in picks else spin
        if n != spin:
            self.use(p, "commuter")
            self.note(p, "commuter", f"you walked {n}, not {spin}")
        return n

    def nudge_before(self, p):
        """Commuter, ranks 1 and 2: decide before you roll. Returns -2 to 2."""
        k = self.rank(p, "commuter")
        if self.new2 or not k or k >= self.sk["commuter"]["effect"]["decide_after_roll_rank"] or not self.live(p):
            return 0
        most = min(k, self.sk["commuter"]["effect"]["max_nudge"])
        opts = [self._opt("" if n == 0 else f"{n:+d}", "Walk what I roll" if n == 0 else f"{plural(abs(n), 'square')} " + ("more" if n > 0 else "fewer"))
                for n in [0] + [x for m in range(1, most + 1) for x in (m, -m)]]
        a = self._ask(p, {"id": "skill_nudge", "title": "Commuter", "input_mode": "buttons", "options": opts,
                          "subtitle": f"Once a week you may add {'1 or 2 squares' if most > 1 else '1 square'} to your commute, or take {'them' if most > 1 else 'it'} off. Say it now, before you roll."},
                      " More or fewer? ")
        return int(a) if a in [o["key"] for o in opts if o["key"]] else 0

    def square(self, p, idx, eff):
        """The square's effect as this player gets it. Returns a changed copy, so the window prints what it pays."""
        s = self.of(p)
        if s is None:
            return eff
        idx = int(idx)
        n, sc, bk = self.rank(p, "neighborly"), self.rank(p, "self_care"), self.rank(p, "book_smarts")
        if not ((idx in (8, 22, 38) and n) or (idx == 13 and (sc or self.has(p, "gym_buddy"))) or (idx == 11 and sc) or (idx in (7, 9) and bk)
                or (idx == 2 and self.has(p, "regular_customer")) or (idx == 17 and self.rank(p, "budgeting")) or (idx == 35 and self.has(p, "toll_pass"))):
            return eff
        was0 = eff
        eff = copy.deepcopy(eff)
        if idx in (8, 22, 38):
            add = self.fits(p, joy=n + max(0, int(eff.get("joy", 0))), clout=n + max(0, int(eff.get("clout", 0))))        # the square's own points go in first
            j, c = (max(0, add.get(m, 0) - max(0, int(eff.get(m, 0)))) for m in ("joy", "clout"))
            eff["joy"], eff["clout"] = int(eff.get("joy", 0)) + j, int(eff.get("clout", 0)) + c
            got = {m: v for m, v in (("joy", j), ("clout", c)) if v}
            if got:
                self.note(p, "neighborly", self.said(p, "neighborly", {"joy": n, "clout": n}, got))
        for c in eff.get("choice") or []:
            pay, do = c.setdefault("pay", {}), c.setdefault("do", {})
            if idx == 13:
                if self.has(p, "gym_buddy"):
                    pay["hours"] = max(0, int(pay.get("hours", 0)) - self.fx("gym_buddy", "hours_saved_gym"))
                    do["joy"] = int(do.get("joy", 0)) + self.fx("gym_buddy", "joy")
                do["joy"] = int(do.get("joy", 0)) + sc
            elif idx == 11 and pay.get("cash"):
                pay["cash"] = int(round(pay["cash"] * (1 - 0.10 * sc)))
            elif idx in (7, 9) and do.get("cred"):
                do["cred"] = int(do["cred"]) + bk
            elif idx == 2 and pay.get("cash") and self._times(p, "regular_customer") < self.fx("regular_customer", "times_a_week"):
                do["joy"] = int(do.get("joy", 0)) + self.fx("regular_customer", "joy")
        for c, c0 in zip(eff.get("choice") or [], was0.get("choice") or []) if self.new2 else ():
            do, own = c.get("do") or {}, c0.get("do") or {}
            for m in ("joy", "clout", "cred"):
                base, more = int(own.get(m, 0) or 0), int(do.get(m, 0) or 0) - int(own.get(m, 0) or 0)
                if more > 0:
                    do[m] = base + max(0, self.fits(p, **{m: max(0, base) + more}).get(m, 0) - max(0, base))
        for r in (eff.get("roll") or {}).get("results") or []:
            do = r.get("do") or {}
            if idx == 17 and do.get("cash", 0) < 0:
                was, now = -do["cash"], int(round(-do["cash"] * (1 - 0.10 * self.rank(p, "budgeting"))))
                do["cash"], r["text"] = -now, str(r.get("text", "")).replace(f"${was}", f"${now}")
            if idx == 35 and 1 in r.get("on", []):
                r["do"], r["text"] = {}, "Your Toll Pass opens the gate. You pay nothing."
        return eff

    def square_roll(self, p, idx, die, title, text):
        """The number for a square's table when a skill or feat has a say in it, or None."""
        if self.of(p) is None:
            return None
        if int(idx) == 17 and self.has(p, "paperwork_pro"):
            return self.roll_paperwork_pro(p, sides=die, title=title, text=text)
        return None

    def two_outcomes(self, p, idx, die, results, title, text):
        """Street Whisperer: two dice, you pick. Returns the number, or None."""
        if int(idx) not in (24, 32) or not self.has(p, "street_whisperer"):
            return None
        a = self._die(p, die, title, text + " Street Whisperer gives you two. This is the first.")
        b = self._die(p, die, title, f"You had {a}. Roll the second die too, then pick the one you want.")
        words = {n: next((str(r.get("text", "")) for r in results if n in r.get("on", [])), "") for n in (a, b)}
        worth = {n: self._worth(next((r.get("do") or {} for r in results if n in r.get("on", [])), {})) for n in (a, b)}
        if a == b or not self.live(p):
            return max((a, b), key=lambda n: worth[n])
        ans = self._ask(p, {"id": "skill_two_outcomes", "title": title, "input_mode": "buttons",
                            "subtitle": "Street Whisperer: you heard two things coming. Pick the one you want.",
                            "options": [self._opt(str(i), f"{n}: {words[n]}") for i, n in enumerate((a, b), 1)]}, " Which one? ")
        n = b if ans == "2" else a
        self.note(p, "street_whisperer", f"you picked the {n}")
        return n

    @staticmethod
    def _worth(do):
        return do.get("cash", 0) + 12 * do.get("joy", 0) + 12 * do.get("clout", 0) + 12 * do.get("cred", 0) + 25 * do.get("shred", 0) - 40 * do.get("burnout", 0)

    def _times(self, p, k):
        return int(self.of(p)["n"].get(k, 0))

    def bought(self, p):
        """Regular Customer: something bought at the Market or in a shop."""
        if self.has(p, "regular_customer") and self._times(p, "regular_customer") < self.fx("regular_customer", "times_a_week"):
            self.of(p)["n"]["regular_customer"] = self._times(p, "regular_customer") + 1
            self.add(p, "regular_customer", joy=self.fx("regular_customer", "joy"))

    def latte(self, p):
        """The same, for a cup at QuickCup: its Joy is already in the square's own numbers."""
        if self.has(p, "regular_customer"):
            self.of(p)["n"]["regular_customer"] = self._times(p, "regular_customer") + 1

    def friendly_face(self, p, who):
        """Postman, Ice Cream Man, Newspaper Boy: $20 or 2 Joy more, you say which."""
        if not self.has(p, "friendly_face"):
            return
        c, j = self.fx("friendly_face", "cash"), self.fx("friendly_face", "joy")
        a = "1"
        if self.live(p):
            fit = self.fits(p, joy=j).get("joy", 0)              # 0.8.1 (Oracle, 12-22 21:28): say so when the Joy has no room
            why = "" if fit >= j else f" ({RL.full_words(p, 'joy')}{f', {fit} fits' if fit else ''})"
            a = self._ask(p, {"id": "skill_friendly_face", "title": "Friendly Face", "input_mode": "buttons",
                              "subtitle": f"{who} is always glad to see you. Take a little more?",
                              "options": [self._opt("1", f"+{money(c)}"),
                                          self._opt("2", f"+{j} Joy" if fit <= 0 else f"+{j} Joy{why}", disabled=(fit <= 0), reason=RL.full_words(p, "joy") if fit <= 0 else None)]}, " Which? ")
        if a == "2":
            self.add(p, "friendly_face", joy=j)
        else:
            p.cash += c
            self.note(p, "friendly_face", f"+{money(c)}")

    # ------------------------------------------------------------------ cards
    def fits(self, p, **pts):
        """Gandor, 14:49: a point that comes from a skill or a feat never turns into money. If the meter is full, it is not added."""
        rl = RL.on()
        if rl is None or not self.new2 or not rl.pays_when_full():
            return {k: int(v) for k, v in pts.items() if v}
        return {k: n for k, v in pts.items() if v for n in [min(int(v), rl.room(p, k))] if n > 0}

    def _own(self, p, **pts):
        """Points from an ability. Gandor, 12-22 16:14: like a skill's or a feat's, they are not added to a full meter."""
        rl = RL.on()
        if rl is not None and rl.is_on("abilities_no_money"):
            pts = self.fits(p, **pts)
        if pts:
            self.gain(p, **pts)
        return pts

    def said(self, p, k, asked, got):
        """What a helper really added: '+2 Joy and +2 Clout'."""
        names = {"joy": "Joy", "clout": "Clout", "cred": "Credentials"}
        return " and ".join(f"+{n} {names[m] if not (m == 'cred' and n == 1) else 'Credential'}" for m, n in got.items())

    def nothing_line(self, told=False):
        """One line for whoever found a full meter (Shakespeare, 15:03). told: the line before it has said that the meter is full."""
        ks, ms = [k for k, _ in self.nothing], sorted({m for _, x in self.nothing for m in x}, key=("joy", "clout", "cred").index)
        some = [f"There was room for {n} of what {(self.sk.get(k) or self.ft.get(k))['name']} had to add." for k, n in self.partly]      # Shakespeare, 15:47
        self.nothing, self.partly = [], []
        if not ks:
            return " ".join(some)
        w, names = self.R["full_meter"], {"joy": "Joy", "clout": "Clout", "cred": "Credentials"}
        who = " and ".join((self.sk.get(k) or self.ft.get(k))["name"] for k in ks) if len(ks) < 3 else "your skills and feats"
        if told:
            return " ".join([w["told"].format(helper=who[0].upper() + who[1:])] + some)
        if ms == ["joy"] and getattr(self, "home81", False):
            return " ".join([f"Joy is at your home's limit, so {who} had nothing to add."] + some)
        return " ".join([(w["both"] if len(ms) > 1 else w["one"]).format(meter=names[ms[0]], helper=who)] + some)

    def add(self, p, k, **pts):
        """A skill's or a feat's own points: adds what fits, writes it down, and gives back what was added."""
        got = self.fits(p, **pts)
        if got:
            self.gain(p, **(got if self.new2 else pts))
            self.note(p, k, self.said(p, k, pts, got))
            if self.new2 and sum(got.values()) < sum(int(v) for v in pts.values() if v):
                self.partly.append((k, sum(got.values())))
        else:
            self.nothing.append((k, [m for m, v in pts.items() if v]))
            self.home81 = RL.on() is not None and "home" in RL.full_words(p, "joy")
        return got

    def gain(self, p, joy=0, clout=0, cred=0):
        """Points from your job's weekly ability, or from a helper after fits(): the same ceilings as everything else."""
        rl = RL.on()
        if joy or clout:
            if rl is None or not rl.give(p, joy=joy, clout=clout):
                p.bonus_joy = min(25, int(p.bonus_joy) + joy)
                p.standing = max(0, min(30, int(p.standing) + clout))
        if cred:
            if rl is not None:
                rl.spill(p, {"cred": cred})
            p.credentials = min(100, int(p.credentials) + cred)

    def card_extra(self, p, act, card):
        """What a card gives on top because of you: {"joy", "clout", "cred", "cash"} and [(id, words)]. Reads only."""
        out, why = {}, []
        if self.of(p) is None:
            return out, why

        def add(k, n, who, w):
            if n:
                out[k] = out.get(k, 0) + n
                why.append((who, w))
        if act == "network" and p.standing < 30:
            n = self.rank(p, "small_talk")
            add("clout", n, "small_talk", f"+{n} Clout")
        elif act == "hustle":
            n = min(self.rank(p, "side_hustle") * self.sk["side_hustle"]["effect"]["cash_bonus_per_rank"], self.room_cash(p))
            add("cash", n, "side_hustle", f"+{money(n)}")
        elif act == "study":
            n = self.rank(p, "book_smarts")
            add("cred", n, "book_smarts", f"+{plural(n, 'Credential')}")
        elif act == "rest":
            n = self.rank(p, "self_care")
            add("joy", n, "self_care", f"+{n} Joy")
        c = card if isinstance(card, dict) else {}
        if self.has(p, "corner_office_eye") and (c.get("type") == "signature" or c.get("rarity") == "role"):
            n = self.fx("corner_office_eye", "clout_bonus")
            add("clout", n, "corner_office_eye", f"+{n} Clout")
        return out, why

    def card_words(self, p, act, card):
        """For the card's own line: what your skills add, and that the shorter time is already counted."""
        _, why = self.card_extra(p, act, card)
        return ", ".join(f"{w} ({(self.sk.get(k) or self.ft.get(k))['name']})" for k, w in why)

    def card_played(self, p, act, card, week):
        """After the card's own effects are in."""
        s = self.of(p)
        if s is None:
            return
        out, why = self.card_extra(p, act, card)
        if out:
            if out.get("cash"):
                p.cash += self.weekly_bonus_cash(p, out["cash"], "side_hustle")
            if self.new2:
                for k, w in why:
                    if k == "side_hustle":
                        self.note(p, k, w)
                    else:
                        m = "joy" if "Joy" in w else "clout" if "Clout" in w else "cred"
                        self.add(p, k, **{m: int(re.search(r"\d+", w).group())})
            else:
                self.gain(p, joy=out.get("joy", 0), clout=out.get("clout", 0), cred=out.get("cred", 0))
                for k, w in why:
                    self.note(p, k, w)
        if act == "rest" and self.ready(p, "deep_sleeper", self.cooldown("deep_sleeper")) and p.count_burnout_hangry() > 0:
            self.use(p, "deep_sleeper")
            self.clear_one(p)
            self.note(p, "deep_sleeper", "one more Burnout or Hangry card gone")

    @staticmethod
    def clear_one(p, hand_only=False):
        for pile in (p.hand,) if hand_only else (p.hand, p.discard, p.deck):
            for i, c in enumerate(pile):
                if c.get("id") in ("burnout", "hangry"):
                    pile.pop(i)
                    return True
        return False

    def card_hours(self, p, act, hours, card=None, spent=0, regular=0):
        """The hours a Shift or Study card takes from this player. Uses nothing up; card_hours_used() does, when the card is played."""
        s = self.of(p)
        if s is None or act not in ("shift", "study"):
            return hours
        low = int(self.ab["tech"]["effect"]["min_hours"])
        s.setdefault("cut", {}).pop(id(card), None)
        for k, yes in (("quick_script", bool(s["armed"].get("quick_script"))),
                       ("quick_learner", act == "study" and self.has(p, "quick_learner") and self.ready(p, "quick_learner")),
                       ("second_wind", act == "shift" and self.ready(p, "second_wind") and spent + hours > regular)):
            if yes and self.room_hours(p) > 0 and hours - 1 >= low:
                s["cut"][id(card)] = k
                return hours - 1
        return hours

    def card_hours_used(self, p, card):
        s = self.of(p)
        k = (s.get("cut") or {}).get(id(card)) if s else None
        if s:
            s["cut"] = {}
        if not k:
            return
        self.weekly_bonus_hours(p, 1, k)
        if k == "quick_script":
            s["armed"].pop(k, None)
        else:
            self.use(p, k)
        self.note(p, "Quick Script" if k == "quick_script" else k, "1 hour less")

    def free_overtime(self, p):
        """Night Owl: hours of Overtime each week that add no Burnout."""
        return self.rank(p, "night_owl") * self.sk["night_owl"]["effect"]["free_ot_hours_per_rank"]

    def night_study(self, p):
        n = self.sk["night_owl"]["effect"]["night_study_cred"] if self.rank(p, "night_owl") >= self.sk["night_owl"]["effect"]["night_study_cred_min_rank"] else 0
        if n:
            self.note(p, "night_owl", f"+{plural(n, 'Credential')}")
        return n

    def no_decay(self, p, n):
        """Sunday, no Network card played: Clean Inbox every 2 weeks, or Pull Strings."""
        if self.of(p) is None or p.standing <= 0:
            return False
        if self.ready(p, "clean_inbox", self.cooldown("clean_inbox")):
            self.use(p, "clean_inbox")
            self.note(p, "clean_inbox", "no Clout lost")
            return True
        return self.clout_safe(p, n)

    # ------------------------------------------------------------------ people, home, money
    def promise_kept(self, p):
        """(joy, clout) on top of a kept promise."""
        n = self.rank(p, "neighborly")
        if self.new2:
            a = self.add(p, "neighborly", joy=n, clout=n) if n else {}
            b = self.add(p, "promise_keeper", joy=self.fx("promise_keeper", "joy"), clout=self.fx("promise_keeper", "clout")) if self.has(p, "promise_keeper") else {}
            return a.get("joy", 0) + b.get("joy", 0), a.get("clout", 0) + b.get("clout", 0)
        j, c = n, n
        if n:
            self.note(p, "neighborly", f"+{n} Joy and +{n} Clout")
        if self.has(p, "promise_keeper"):
            j, c = j + self.fx("promise_keeper", "joy"), c + self.fx("promise_keeper", "clout")
            self.note(p, "promise_keeper", f"+{self.fx('promise_keeper', 'joy')} Joy and +{self.fx('promise_keeper', 'clout')} Clout")
        if j or c:
            self.gain(p, joy=j, clout=c)
        return j, c

    def rent_paid(self, p, housing_idx):
        if housing_idx >= 1 and self.has(p, "homebody"):
            self.add(p, "homebody", joy=self.fx("homebody", "joy"))

    def dividends(self, p, got):
        if got > 0 and self.has(p, "dividend_watcher"):
            n = self.weekly_bonus_cash(p, got * self.fx("dividend_watcher", "dividend_mult_add"), "dividend_watcher")
            if n:
                p.cash += n
                self.note(p, "dividend_watcher", f"+{money(n)}")

    def payday(self, p):
        n = self.weekly_bonus_cash(p, self.rank(p, "side_hustle") * self.sk["side_hustle"]["effect"]["cash_bonus_per_rank"], "side_hustle")
        if n:
            p.cash += n
            self.note(p, "side_hustle", f"+{money(n)}")
        return n

    def bad_headline(self, p):
        if self.has(p, "silver_lining"):
            _sl = self.fits(p, joy=self.fx("silver_lining", "joy"))
            if _sl:
                self.gain(p, **_sl)
            g = getattr(self.gp, "G076", None)
            if g is not None and getattr(g, "roles", None) is not None:
                g.roles.add_exp(p, self.fx("silver_lining", "xp"))
            self.note(p, "silver_lining", ("+2 Joy and " if _sl else "") + "+1 Experience from a bad headline")

    def ticket_price(self, seat, lottery, price, had):
        return min(price, int(self.fx("lucky_ticket", "first_ticket_cost"))) if had == 0 and self.has(seat, "lucky_ticket") else price

    # ------------------------------------------------------------------ the market
    def look_ahead_market(self, tk, odds=7):
        """'up' or 'down' for one company next week, right about `odds` times in 10. Moves nothing; asking twice says the same."""
        mk = self.r.get("market") if self.r is not None else None
        if mk is None:
            return random.Random(f"look:{tk}:{self.week}").choice(("up", "down"))
        return mk.look_ahead(tk, odds)

    def leans(self, p, extra=0, odds=None):
        """[(ticker, 'up'|'down', 'about 6 times in 10')]: Market Sense's companies, your biggest holdings first; then Market Call's."""
        mk = self.r.get("market") if self.r is not None else None
        s = self.of(p)
        if s is None or mk is None:
            return []
        n, sense = self.rank(p, "market_sense"), self.sk["market_sense"]["effect"]
        call = 2 if s["armed"].get("market_call") == self.week else 0
        order = list(mk.stocks)
        random.Random(f"{self.r.seed}:lean:{self.week}").shuffle(order)
        order.sort(key=lambda t: -int(p.portfolio.get(t, 0)) * int((self.gp.PLAY.get("prices") or {}).get(t, 0)))
        out = [(t, self.look_ahead_market(t, sense["look_ahead_odds"]), sense["shown_odds"]) for t in order[:n]]
        ce = self.ab["finance"]["effect"]
        out += [(t, self.look_ahead_market(t, ce["look_ahead_odds"]), ce["shown_odds"]) for t in order[n:n + call]]
        return out

    def lean_line(self, p):
        ls = self.leans(p)
        if not ls:
            return ""
        return "Next week: " + ", ".join(f"{t} leans {d}" for t, d, _ in ls) + f". Right about {ls[0][2]} times in 10."

    # ------------------------------------------------------------------ Crossroads
    def later(self, p, option, dl_id=""):
        """People Reading: does this Crossroads choice come back later?"""
        if not self.rank(p, "people_reading"):
            return ""
        fl = (option.get("effects") or {}).get("flag") or []
        fl = [fl] if isinstance(fl, str) else list(fl)
        if dl_id == "dl_found_wallet" and option.get("label") == "Return it":
            fl.append("returned_wallet")
        return "This one comes back later" if any(f in LATER for f in fl) else ""

    # ------------------------------------------------------------------ a new job, a new feat
    def grey(self, p):
        """{feat id: why a pick adds nothing now}. Only a warning: it can still be picked (Gandor v2)."""
        s, out = self.of(p), {}
        if s is None:
            return out
        fam = bool(getattr(self.r, "family", False))
        return self.grey_for(s["skills"], s["feats"], fam)

    def grey_for(self, skills, feats, family=False):
        out = {}
        have_h = any((self.ft[f].get("cap_group") == "hours" and f == "early_bird") for f in feats)
        steady = int(skills.get("budgeting", 0)) * self.sk["budgeting"]["effect"]["food_discount_per_rank"] + (self.fx("coupon_clipper", "food_discount") if "coupon_clipper" in feats else 0)
        for f in self.doc["feats"]:
            if f["id"] in feats:
                continue
            if f.get("cap_group") == "hours" and have_h and self.cap_h <= 1:
                out[f["id"]] = self.R["hours_adds_nothing_line"] + (" " + self.R["opens_a_door_line"] if f.get("opens_door") else "")
            elif f.get("cap_group") == "money" and steady >= self.cap_c:
                out[f["id"]] = self.R["cash_cap_line"] + (" " + self.R["opens_a_door_line"] if f.get("opens_door") else "")
            elif f["id"] == "fast_recovery" and family:
                out[f["id"]] = "A stay is already one week here."
        return out

    def feat_picker_options(self, p):
        """All 32, with the ones that would be wasted marked. disabled is only for feats you have."""
        s, grey = self.of(p) or {"feats": []}, self.grey(p)
        return [{"id": f["id"], "name": f["name"], "text": f["text"], "cat": f["cat"], "owned": f["id"] in s["feats"], "disabled": f["id"] in s["feats"],
                 "wasted": f["id"] in grey, "why": grey.get(f["id"], "")} for f in self.doc["feats"]]

    def promoted(self, p):
        """Called once for every promotion. One feat for each tier you reach for the first time."""
        s = self.of(p)
        if s is None:
            return
        while int(p.tier) > s["best_tier"]:
            s["best_tier"] += 1
            left = [f for f in self.doc["feats"] if f["id"] not in s["feats"]]
            if not left:
                return
            if not self.live(p):
                s["feats"].append(next((f for f in BOT_FEATS if f not in s["feats"]), left[0]["id"]))
                continue
            grey = self.grey(p)
            opts = [self._opt(f["id"], f"{f['name']}: {f['text']}", feat=f["id"], cat=f["cat"], wasted=grey.get(f["id"], "")) for f in left]
            t = self.doc["titles"]
            menu = {"id": "feat_pick", "title": t["promotion_page"], "subtitle": t["promotion_sub"], "input_mode": "buttons", "options": opts,
                    "owned": list(s["feats"]), "grey": grey, "path": p.path_id}
            ids, a = [o["key"] for o in opts], ""
            for _ in range(8):
                a = self._ask(p, menu, " Which feat? (its name in small letters, like early_bird) ")
                if a in ids:
                    break
                if a.isdigit() and 1 <= int(a) <= len(ids):
                    a = ids[int(a) - 1]
                    break
                self.r.say("   Type the number of a feat.")
            else:
                a = ids[0]
            s["feats"].append(a)
            self.gp.record_event(p, {"type": "event", "kind": "feat", "feat": a, "caption": f"People say something new about you: {self.ft[a]['name']}."})

    # ------------------------------------------------------------------ once a week
    def ability(self, p):
        return self.ab.get(getattr(p, "path_id", ""))

    def ability_block(self, p, rem=None):
        """None when it can be used now, or the reason it can't."""
        s, a = self.of(p), self.ability(p)
        if s is None or a is None:
            return "Your job has none"
        if s["used"].get("ability") == self.week:
            return "Used. Ready again on Monday."
        if rem is not None and a["cost_hours"] > rem:
            return f"It takes {a['cost_hours']} hours, and you have {max(0, int(rem))}"
        i = a["id"]
        if i == "healthcare" and not any(c.get("id") in ("burnout", "hangry") for c in p.hand):
            return "No Burnout or Hangry card in your hand"
        if i == "tech" and self.room_hours(p) <= 0:
            return "You have this week's extra hour already"
        if i == "hospitality" and self.room_cash(p) <= 0:
            return "You already save all that a week can save"
        if i == "entrepreneur" and not self._tradeable(p):
            return "No card left to trade"
        if (i == "trades" and s["armed"].get("fix_it")) or (i == "tech" and s["armed"].get("quick_script")):
            return "Still waiting to help you"
        if i == "corporate" and s["armed"].get("interview") and s["armed"].get("clout"):
            return "Still waiting to help you"
        return None

    def _tradeable(self, p):
        return [c for c in p.hand if c.get("type") != "clutter" and c.get("_played_week") != self.week and c.get("id") not in ("burnout", "hangry")]

    def use_ability(self, p, week=None, own_roll=None, choice=None):
        """Once a week. Returns the hours it took."""
        if RL.on() is not None:
            RL.on().take_over()                       # its window speaks of this and nothing before it
        if week is not None:
            self.week = int(week)
        a = self.ability(p)
        if a is None:
            return 0
        s = self.of(p)
        if s is None:                                  # a test may call it without a build
            self.set_build(p)
            s = self.of(p)
        e, i, done = a["effect"], a["id"], ""
        if i == "corporate":
            if self.live(p) and choice is None:
                opts = [self._opt("1", f"+{e['interview_bonus']} on my next interview", disabled=bool(s["armed"].get("interview")), reason="Waiting already"),
                        self._opt("2", "Stop my next loss of Clout", disabled=bool(s["armed"].get("clout")), reason="Waiting already"), self._opt("", "Not now")]
                choice = self._ask(p, {"id": "skill_pull_strings", "title": a["name"], "subtitle": "Whom do you call?", "input_mode": "buttons", "options": opts}, " Which? ")
                if choice not in ("1", "2"):
                    return 0
            k = "clout" if choice == "2" else "interview"
            s["armed"][k] = True
            done = "It waits until you need it: " + ("your next loss of Clout won't happen." if k == "clout" else f"+{e['interview_bonus']} on your next interview.")
        elif i == "tech":
            s["armed"]["quick_script"] = True
            done = "Your next Shift or Study card takes 1 hour less."
        elif i == "trades":
            s["armed"]["fix_it"] = True
            done = "The next flaw or repair bill costs you nothing, or this week's property work takes no time. Whichever comes first."
        elif i == "healthcare":
            if not self.clear_one(p, hand_only=True):
                return 0
            got = self._own(p, joy=e["joy"])
            done = "One card gone from your hand" + (f", and {self.said(p, i, e, got)}." if got else f". {RL.full_words(p, 'joy')}, so it adds none.")
        elif i == "creator":
            r = self._die(p, 6, a["name"], a["text"], own_roll)
            hi = r >= 4
            c, k = e["high_cash" if hi else "low_cash"], e["high_clout" if hi else "low_clout"]
            p.cash += c
            got = self._own(p, clout=k)
            done = f"You rolled {r}: +{money(c)}" + (f" and {self.said(p, i, e, got)}." if got else ". Your Clout is full, so it adds none.")
        elif i == "finance":
            s["armed"]["market_call"] = self.week
            done = "; ".join(f"{t} leans {d} next week" for t, d, o in self.leans(p) if o == e["shown_odds"]) + f". Right about {e['shown_odds']} times in 10."
        elif i == "hospitality":
            s["armed"]["house_special"] = self.week
            j = e["joy_at_square"] if int(getattr(p, "pos", -1)) in e["squares"] else e["joy"]
            got = self._own(p, joy=j)
            done = (f"{self.said(p, i, e, got)}, and " if got else f"{RL.full_words(p, 'joy')}, so it adds none. ") + f"Sunday's food costs {money(min(e['food_off'], self.room_cash(p)))} less."
        elif i == "entrepreneur":
            cards = self._tradeable(p)
            if not cards:
                return 0
            pick = min(cards, key=lambda c: (float(c.get("cash", 0) or 0) + 12 * float(c.get("clout", 0) or 0) + (200 if c.get("type") == "shift" else 0)))
            if self.live(p):
                an = self._ask(p, {"id": "skill_flash_hustle", "title": a["name"], "input_mode": "buttons", "subtitle": f"Trade one card for {money(e['cash'])} and draw a new one. Which card?",
                                   "options": [self._opt(str(n), str(c.get("name", "card")), card_id=c.get("id")) for n, c in enumerate(cards, 1)] + [self._opt("", "Not now")]}, " Which card? ")
                if not (an.isdigit() and 1 <= int(an) <= len(cards)):
                    return 0
                pick = cards[int(an) - 1]
            for n, c in enumerate(p.hand):
                if c is pick:
                    p.discard.append(p.hand.pop(n))
                    break
            p.cash += e["cash"]
            dk = getattr(self.gp, "DECK", None)
            if dk is not None:
                dk.draw(p, e["draw"])
            done = f"You traded {pick.get('name', 'a card')} for {money(e['cash'])} and drew a new card."
        s["used"]["ability"] = self.week
        self.note(p, a["name"], {"finance": "a look at next week", "tech": "1 hour less on a card", "corporate": "a word in the right ear", "trades": "ready to fix one thing"}.get(i) or done[:1].lower() + done[1:].split(". ")[0].rstrip("."))
        if self.live(p):
            self.gp.tell(p, a["name"], [done], menu_id="notice_r2", over=True)
        if hasattr(self.gp, "record_event") and self.r is not None:
            self.gp.record_event(p, {"type": "event", "kind": "ability", "ability": i, "caption": f"{a['name']}. {done}"})
        return int(a["cost_hours"])

    def bot_turn(self, p, rem, nx=None):
        """An automatic player uses the ability when it helps. Returns the hours it took."""
        if self.of(p) is None or self.ability_block(p, rem) is not None:
            return 0
        i = self.ability(p)["id"]
        if i in ("creator", "entrepreneur") and rem < 8:
            return 0
        return self.use_ability(p, choice="1" if not self.of(p)["armed"].get("interview") else "2")

    # ------------------------------------------------------------------ the sheet
    def feat_state(self, p, k):
        f, s = self.ft[k], self.of(p)
        use = f.get("use")
        if not use:
            return "on"
        if self.ready(p, k, self.cooldown(k)):
            return "ready"
        return "used" if use == "season" else f"used:Week {int(s['used'][k]) + self.cooldown(k)}"

    def character_sheet(self, p, rem=None):
        s = self.of(p) or {"skills": {}, "feats": [], "hours": 0, "cash": 0, "best_tier": 1}
        a = self.ability(p) or {}
        why = self.ability_block(p, rem)
        nxt = int(s["best_tier"]) + 1
        return {"name": getattr(p, "name", "You"), "career": (getattr(p, "path", None) or {}).get("name", ""), "path": getattr(p, "path_id", ""),
                "job": getattr(p, "role_title", ""), "tier": getattr(p, "tier", 1), "ability": a.get("name", ""), "ability_text": a.get("text", ""),
                "ability_button": a.get("button", ""), "ability_state": "ready" if why is None else "used" if str(why).startswith("Used") else "no", "ability_why": why or "",
                "ranks": dict(s["skills"]), "feats": [(k, self.feat_state(p, k)) for k in s["feats"]], "hours_have": s["hours"], "hours_cap": self.cap_h,
                "cash_have": s["cash"], "cash_cap": self.cap_c, "caps": f"At most +{plural(self.cap_h, 'hour')} and +${self.cap_c} a week from skills, feats and your ability together.",
                "hours_line": self.R["hours_cap_line"] if s["hours"] >= self.cap_h else "", "next_feat": f"Next feat: tier {nxt}" if nxt <= 6 else "", "week": self.week}

    sheet_view = character_sheet

    def desk_options(self, p, ctx=None):
        if self.of(p) is None:
            return []
        a, why = self.ability(p) or {}, self.ability_block(p, (ctx or {}).get("rem"))
        return [{"key": "sheet", "letter": "u", "label": "You", "hours": 0, "disabled": False, "reason": None,
                 "note": f"{a.get('name', '')}: " + ("ready" if why is None else "used" if str(why).startswith("Used") else "not now")}]

    def desk(self, p, kind, ctx):
        if kind != "sheet" or self.of(p) is None:
            return None
        ctx, spent = ctx or {}, 0
        while True:
            sh = self.character_sheet(p, int(ctx.get("rem", 99)))
            lines = [f"{self.sk[k]['name']} {n}: {self.sk[k]['ranks'][n - 1]}" for k, n in sh["ranks"].items()] + \
                    [f"{self.ft[k]['name']}: {self.ft[k]['text']}" for k, _ in sh["feats"]] + [sh["caps"]]
            opts = [self._opt("u", f"{sh['ability_button']}: {sh['ability_text']}", disabled=sh["ability_state"] != "ready", reason=sh["ability_why"]), self._opt("", "Close")]
            a = self._ask(p, {"id": "skills_sheet", "title": "You", "subtitle": f"{sh['job']}, tier {sh['tier']}. Once a week: {sh['ability']}.", "body_lines": lines,
                              "input_mode": "buttons", "options": opts, "sheet": sh}, " u to use it, Enter to close ")
            if a != "u" or sh["ability_state"] != "ready":
                return spent
            return spent + self.use_ability(p)              # back to the table with it: a second look is one key away

    def bodega_ready(self, p):
        return self.ready(p, "bodega_regular", self.cooldown("bodega_regular"))

    # ------------------------------------------------------------------ windows
    @staticmethod
    def _opt(key, label, disabled=False, reason=None, **more):
        o = {"key": key, "label": label, "cost": "", "effect": "", "button_label": label, "disabled": bool(disabled), "disabled_reason": reason if disabled else None}
        o.update(more)
        return o

    def _ask(self, p, menu, prompt):
        gp = self.gp
        gp.set_menu(menu)
        try:
            self.r.say(f" {menu['title'].upper()}  {menu['subtitle']}")
            for x in menu.get("body_lines") or []:
                self.r.say(f"   {x}")
            for n, o in enumerate(menu["options"], 1):
                if o.get("key"):
                    self.r.say(f"   {n if menu['id'] == 'feat_pick' else o['key']}. {o['button_label']}" + (f"  [{o['disabled_reason']}]" if o.get("disabled") else ""))
            try:
                a = str(self.r.ask(prompt) or "").strip().lower()
            except EOFError:
                a = ""
        finally:
            gp.set_menu(None)
        hit = next((o for o in menu["options"] if o["key"] == a), None)
        return "" if hit is not None and hit.get("disabled") else a

    # ------------------------------------------------------------------ keep and bring back
    def to_save_dict(self):
        return {"week": self.week, "seats": copy.deepcopy(self.S)}

    def load(self, doc):
        doc = doc or {}
        self.week = int(doc.get("week", 0) or 0)
        self.S = copy.deepcopy(doc.get("seats") or {})
        return self

    from_save_dict = load

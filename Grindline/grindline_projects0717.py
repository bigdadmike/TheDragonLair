#!/usr/bin/env python3
"""GRINDLINE 0.7.17: Weekend Projects and Rival Favors, the "projects" part of R17 (grindline_rules0717.py).

The rules and their counters are grindline_projects0715.ProjectsFavors0715, the numbers are Clock's
grindline_projects_favors_0715_CLOCK_v1.json and the stories are Quill's grindline_0715_projects_favors_text_QUILL_v1.json.
This file puts them into the season: windows, buttons, the keepsake cards and what they do, the rival who comes to you.

  Projects  from week 3 (week 4 in a 48-week season): pick one of four, work on it once a week for 2 regular hours and
            $25 (free when you stand in its home district). Three weeks of work finish it: Joy, and a keepsake card
            that joins your deck. Two projects a season (two a year in Endless).
  Favors    once an act a rival comes to you while you stop on a square: one who is near, or anybody by the act's last
            week. You take the favor or say no thanks.
  Rivals    each AI rival does one project a season, with its own dice, by the same prices and hours.

All state is in this object (a new one each season) or on the players (new each season), and every roll is a fresh
random.Random made from the season's seed, so a saved game that replays its answers comes back the same.
Windows: project_pick, desk_projects, project_done, favor_offer, favor_result, keepsake_choice.
"""
from __future__ import annotations

import json
import os
import random

import grindline_projects0715 as P15

TEXT_FILE = "grindline_0715_projects_favors_text_QUILL_v1.json"
NEAR = 3                        # squares: a rival this close comes over
CHANCE = 0.30                   # each week, a rival who is further away calls you
FULL_CLOUT = 30
FULL_JOY = 25                    # the engine keeps at most 25 Joy won from cards and squares


def build(rules):
    return Projects(rules)


def money(v):
    return f"-${-v:,.0f}" if v < 0 else f"${v:,.0f}"


def hours_word(h):
    return "no time" if not h else f"{h} hour" + ("" if h == 1 else "s")


class Projects:
    def __init__(self, rules):
        self.r, self.gp, self.data = rules, rules.gp, rules.data
        try:
            with open(os.path.join(rules.here, TEXT_FILE), encoding="utf-8") as f:
                self.text = json.load(f)
        except (OSError, ValueError):
            self.text = {}
        self.week = 0
        self.players = []
        self._new_manager()
        self._teach_card_texts()

    def _new_manager(self):
        meta = self.data.get("meta") or {}
        self.endless = bool(meta.get("endless") or meta.get("mode_id") == "endless")
        self.m = P15.ProjectsFavors0715(base_dir=self.r.here, family_table=self.r.family,
                                        season_mode=str(meta.get("mode_id") or "standard_36"))
        self.rules = dict(self.m.cfg.get("projects_rules") or {})
        self.m.cfg["projects_rules"] = self.rules                # ours to change (two projects a year in Endless)
        import grindline_rules0717 as R
        if R.at_least(getattr(self.r, "edition", None), "0.7.18"):      # "Everybody's Hour" needs three districts, and a finished project wins one
            self.rules["max_completed_per_season"] = 3
        self.per_season = int(self.rules.get("max_completed_per_season", 2))
        self.finished_week = {}   # seat -> week the last project was finished
        self.basket = {}          # seat -> week a Fresh Basket was played
        self.saved = {}           # seat -> (week, dollars) the basket saved on Sunday
        self.tip = {}             # seat -> {"week": next Monday's week, "headline":, "effect":, "market":}
        self.bot_plan = {}

    # ------------------------------------------------------------------------------------------- small helpers
    def _live(self, p):
        return bool(getattr(p, "human", False) and self.gp.PLAY.get("on") and not self.gp.PLAY.get("auto") and not self.r.auto)

    def _who(self, p):
        return self.gp._short_seat_name(p)

    @staticmethod
    def _sid(p):
        return P15._sid(p)

    def _dice(self, what):
        return random.Random(f"{self.r.seed}:{what}")

    def district(self, p):
        try:
            return str((self.data["board_spaces"][int(p.pos)] or {}).get("district") or "")
        except (KeyError, IndexError, TypeError):
            return ""

    def _inflation(self):
        s = getattr(self.gp, "SYS062", None)
        if s is None or getattr(s, "season_mode", "") != "endless":
            return 1.0
        import grindline_062_systems as g62
        return float(g62.endless_inflation_mult(self.week))

    def _proj(self, pid):
        return self.m.cfg["projects"][pid]

    def _ptext(self, pid):
        return (self.text.get("projects") or {}).get(pid) or {}

    def _ask(self, menu, prompt):
        gp = self.gp
        gp.set_menu(menu)
        try:
            self.r.say("")
            self.r.say(f" {menu['title'].upper()}")
            for l in [menu.get("subtitle")] + list(menu.get("body_lines") or []):
                if l:
                    self.r.say(f"  {l}")
            for o in menu["options"]:
                self.r.say(f"   {o['key'] or 'Enter'}. {o['button_label']}" + (f"  [{o['disabled_reason']}]" if o.get("disabled") else ""))
            try:
                return str(self.r.ask(prompt) or "").strip().lower()
            except EOFError:
                return ""
        finally:
            gp.set_menu(None)

    @staticmethod
    def _opt(key, label, disabled=None, **more):
        return {"key": key, "label": label, "button_label": label, "cost": "", "effect": "", "disabled": bool(disabled),
                "disabled_reason": disabled or None, **({"category": "leave"} if key == "" else {}), **more}

    def _record(self, p, kind, caption, **more):
        self.gp.record_event(p, {"type": "event", "kind": kind, "caption": caption, **more})

    def _roz(self, line, p):
        if not line:
            return
        name = "You" if getattr(p, "human", False) else self._who(p)
        if name == "You":
            for a, b in (("{player}'s new", "your new"), ("{player}'s", "your"), ("to {player}", "to you"), ("for {player}", "for you")):
                line = line.replace(a, b)
        line = line.replace("{player}", name)
        line = line.replace(": your ", ": Your ")
        dk = getattr(self.gp, "DECK", None)
        (dk.ticker if dk is not None else []).append(line)

    # ------------------------------------------------------------------------------------------- the season
    def start_season(self, players, prices):
        self._new_manager()
        self.players = list(players)
        for p in players:
            p.next_interview_bonus = 0

    def week_open(self, week, players):
        self.week = int(week)
        self.players = list(players)
        if self.endless:
            year = (self.week - 1) // max(1, int(self.data["meta"].get("year_len", 36) or 36))
            self.rules["max_completed_per_season"] = self.per_season * (year + 1)

    # ------------------------------------------------------------------------------------------- projects: what a window needs
    def opens_week(self):
        wks = self.rules.get("unlock_weeks_48w" if self.m.season_mode == "extended_48" else "unlock_weeks") or [3]
        return int(wks[0])

    def steps_needed(self):
        return int(self.rules.get("steps_required", 3))

    def active(self, p):
        return self.m.active_project.get(self._sid(p))

    def done(self, p):
        return list(self.m.completed_projects.get(self._sid(p)) or [])

    def step_cost(self, p, pid):
        if self.district(p).lower() == str(self._proj(pid)["home_district"]).lower() and self.rules.get("home_district_waives_cash", True):
            return 0
        return int(round(int(self.rules.get("step_cash_cost", 25)) * self._inflation()))

    def why_not_work(self, p, rem_regular):
        """One plain reason why the weekly step cannot be done now, or None."""
        ap = self.active(p)
        if not ap:
            return "Pick a project first"
        if ap["last_week"] == self.week:
            return "Done for this week"
        need = int(self.rules.get("step_hours", 2))
        if int(rem_regular) < need:
            return f"Needs {need} regular hours, not overtime"
        cost = self.step_cost(p, ap["id"])
        if p.cash < cost:
            return f"Needs {money(cost)}, or stop in {self._proj(ap['id'])['home_district']}"
        return None

    def hud(self, p):
        """For the small line on the board: None, or what to show."""
        ap = self.active(p)
        if ap:
            return {"title": self._proj(ap["id"])["title"], "steps": int(ap["steps"]), "of": self.steps_needed(),
                    "worked": ap["last_week"] == self.week, "art": self.art(ap["id"])}
        if self.week >= self.opens_week() and len(self.done(p)) < int(self.rules["max_completed_per_season"]):
            return {"title": "", "steps": 0, "of": self.steps_needed(), "worked": False, "art": None}
        return None

    def art(self, pid):
        return os.path.join("art", "ui_0715", str(self._proj(pid).get("icon") or ""))

    def bonus_words(self, pid):
        b = self._proj(pid).get("completion_bonus") or {}
        return " and ".join(f"+{v} {k.title()}" for k, v in b.items() if v)

    def keepsake_words(self, ks):
        e = ks.get("effect") or {}
        out = []
        if e.get("hustle_cash"):
            out.append(f"Earn {money(e['hustle_cash'])}, or repair one bargain item so it never acts up." if e.get("or_repair_flawed_bargain_gear")
                       else f"Earn {money(e['hustle_cash'])}.")
        if e.get("clear_burnout"):
            out.append(f"Remove {e['clear_burnout']} Burnout.")
        for k in ("clout", "joy"):
            if e.get(k):
                out.append(f"+{e[k]} {k.title()}.")
        if e.get("draw"):
            out.append(f"Draw {e['draw']} card" + ("." if e["draw"] == 1 else "s."))
        if e.get("sunday_food_discount"):
            out.append(f"Pay {money(e['sunday_food_discount'])} less for food this Sunday.")
        if e.get("next_interview_bonus"):
            out.append(f"+{e['next_interview_bonus']} on your next job interview roll.")
        if e.get("clear_grudge") and not self.r.family:
            out.append("One rival drops a grudge against you.")
        return " ".join(out)

    def keepsake_card(self, pid):
        """The keepsake as a card of the deck. Clout, Joy and the draw are played by the engine like on any signature
        card; the rest happens in card_played(). kind "keepsake" is what keeps the Bandit and the Clown away."""
        ks = self._proj(pid)["keepsake"]
        e = ks.get("effect") or {}
        card = {"id": ks["id"], "name": ks["name"], "type": "signature", "kind": "keepsake", "rarity": "keepsake",
                "hours": int(ks.get("hours", 0)), "text": self.keepsake_words(ks), "project": pid}
        for k in ("clout", "joy", "draw"):
            if e.get(k):
                card[k] = int(e[k])
        return card

    def _teach_card_texts(self):
        """The card inspector and the Library look flavor and effect lines up by card id."""
        try:
            cards = self.gp._load_061_text().setdefault("cards", {})
        except Exception:
            return
        for pid in self.m.cfg.get("projects") or {}:
            ks = self._proj(pid)["keepsake"]
            cards[ks["id"]] = {"flavor": ((self._ptext(pid).get("keepsake") or {}).get("flavor") or ""),
                               "effect_line": self.keepsake_words(ks)}

    # ------------------------------------------------------------------------------------------- projects: buttons and windows
    def desk_options(self, p, ctx=None):
        ctx = ctx or {}
        ap = self.active(p)
        if self.week < self.opens_week():
            why, note = f"Opens in week {self.opens_week()}", "Side projects for your spare hours"
        elif ap:
            why, note = None, f"{self._proj(ap['id'])['title']}: {ap['steps']} of {self.steps_needed()} done"
            if ap["last_week"] == self.week:
                note += ", worked on this week"
        elif len(self.done(p)) >= int(self.rules["max_completed_per_season"]):
            why, note = None, f"{len(self.done(p))} finished, that is all for this " + ("year" if self.endless else "season")
        else:
            why, note = None, "Pick a project"
        return [{"key": "projects", "label": "Projects", "hours": 0, "disabled": bool(why), "reason": why, "note": note}]

    def desk(self, p, kind, ctx):
        if kind != "projects":
            return None
        if self.week < self.opens_week():
            return 0
        if not self.active(p):
            if len(self.done(p)) >= int(self.rules["max_completed_per_season"]):
                self._ask({"id": "desk_projects", "title": "Weekend Projects", "input_mode": "buttons", "project": None,
                           "subtitle": f"You finished {len(self.done(p))} projects. That is all for this "
                                       + ("year. More next year." if self.endless else "season."),
                           "body_lines": [f"{self._proj(d)['title']}: your {self._proj(d)['keepsake']['name']} card is in your deck." for d in self.done(p)],
                           "options": [self._opt("", "Close")]}, "  (Enter) ")
                return 0
            if not self._pick(p):
                return 0
        return self._work_window(p, ctx)

    def _pick(self, p):
        done, ids, opts = self.done(p), list(self.m.cfg["projects"]), []
        cost, h = int(round(int(self.rules.get("step_cash_cost", 25)) * self._inflation())), int(self.rules.get("step_hours", 2))
        for i, pid in enumerate(ids, 1):
            c, ks = self._proj(pid), self._proj(pid)["keepsake"]
            opts.append(self._opt(str(i), c["title"], "Finished" if pid in done else None, project=pid, art=self.art(pid),
                                  effect=self._ptext(pid).get("pitch", ""), home=c["home_district"], reward=ks["name"],
                                  reward_text=self.keepsake_words(ks), bonus=self.bonus_words(pid),
                                  here=self.district(p) == c["home_district"]))
            opts[-1]["button_label"] = f"{c['title']} (home: {c['home_district']}). You get: {self.bonus_words(pid)}, and {ks['name']}: {self.keepsake_words(ks)}"
        opts.append(self._opt("", "Not now"))
        a = self._ask({"id": "project_pick", "title": "Pick a Weekend Project", "input_mode": "buttons",
                       "subtitle": f"Work on it once a week: {hours_word(h)} and {money(cost)}. After {self.steps_needed()} weeks it is done and you keep "
                                   f"a card. It costs no money while you stand in its home district.",
                       "options": opts}, "  Which project? ")
        o = next((o for o in opts if o["key"] == a and a and not o["disabled"]), None)
        if o is None:
            return False
        ok, why = self.m.start_project(p, o["project"], self.week)
        if ok:
            self._record(p, "project_start", f"{self._who(p)} started a project: {o['label']}.")
        else:
            self.r.say("  " + why)
        return ok

    def _view(self, p, pid, steps):
        c, ks = self._proj(pid), self._proj(pid)["keepsake"]
        return {"id": pid, "title": c["title"], "steps": int(steps), "of": self.steps_needed(), "home": c["home_district"],
                "art": self.art(pid), "reward": ks["name"], "reward_text": self.keepsake_words(ks), "reward_hours": int(ks.get("hours", 0)),
                "bonus": self.bonus_words(pid)}

    def _work_window(self, p, ctx):
        ap = self.active(p)
        pid, h = ap["id"], int(self.rules.get("step_hours", 2))
        why = self.why_not_work(p, ctx.get("rem_regular", 0))
        cost, home = self.step_cost(p, pid), self._proj(pid)["home_district"]
        here = self.district(p) == home
        price = f"{hours_word(h)}, " + ("free here" if here else money(cost))
        lines = [f"You are in {home}, so this week's supplies are free." if here
                 else f"This week's supplies cost {money(cost)}. They are free while you stand in {home}.",
                 f"When it is done you get {self.bonus_words(pid)} and the {self._proj(pid)['keepsake']['name']} card."]
        a = self._ask({"id": "desk_projects", "title": self._proj(pid)["title"], "input_mode": "buttons",
                       "subtitle": f"{ap['steps']} of {self.steps_needed()} steps done", "body_lines": lines,
                       "project": self._view(p, pid, ap["steps"]), "story": self._ptext(pid).get("pitch", ""),
                       "options": [self._opt("1", "Work on it" if why else f"Work on it ({price})", why), self._opt("", "Close")]}, "  Work on it? ")
        if a != "1" or why:
            return 0
        return self._work(p, ctx.get("rem_regular", 0), live=True)

    def _work(self, p, rem_regular, live=False):
        """One step. Returns the hours it used."""
        ap = self.active(p)
        pid, n = ap["id"], int(ap["steps"]) + 1
        cost = self.step_cost(p, pid)
        full = p.standing >= FULL_CLOUT
        full_joy = int(getattr(p, "bonus_joy", 0)) >= FULL_JOY
        ok, why, keepsake = self.m.work_project_step(p, self.week, rem_regular, current_district=self.district(p), inflation_mult=self._inflation())
        if not ok:
            return 0
        title, story = self._proj(pid)["title"], (self._ptext(pid).get("step_toasts") or {}).get(str(n), "")
        if keepsake is None:
            self._record(p, "project_step", f"{self._who(p)} worked on {title} ({n} of {self.steps_needed()} done).")
            if live:
                left = self.steps_needed() - n
                self._ask({"id": "desk_projects", "title": title, "input_mode": "buttons", "subtitle": f"{n} of {self.steps_needed()} steps done",
                           "project": self._view(p, pid, n), "story": story, "worked": True,
                           "body_lines": [f"You used {hours_word(int(self.rules.get('step_hours', 2)))}" + (f" and {money(cost)}." if cost else ". Supplies were free."),
                                          f"Come back next week. {left} more week" + (" and it is done." if left == 1 else "s and it is done.")],
                           "options": [self._opt("", "Good")]}, "  (Enter) ")
            return int(self.rules.get("step_hours", 2))
        card = self.keepsake_card(pid)
        p.add_card_to_deck(card)
        self.finished_week[self._sid(p)] = self.week
        self._record(p, "project_done", f"{self._who(p)} finished a project: {title}. The {card['name']} card is theirs to keep."
                     if self._who(p) != "You" else f"You finished {title}. The {card['name']} card is yours to keep.", card_id=card["id"])
        self._roz(self._ptext(pid).get("roz_ticker"), p)
        if live:
            self._ask({"id": "project_done", "title": f"{title}: finished", "input_mode": "buttons", "subtitle": story,
                       "project": self._view(p, pid, n),
                       "body_lines": [f"You get {self.bonus_words(pid)}." + (" Your Clout was already full." if full and "Clout" in self.bonus_words(pid) else "")
                                      + (" Your extra Joy was already full." if full_joy else ""),
                                      f"The {card['name']} card is now in your deck. It comes up in your hand like any other card.",
                                      "The Bandit and the Clown cannot take it."],
                       "options": [self._opt("", "Wonderful")]}, "  (Enter) ")
        return int(self.rules.get("step_hours", 2))

    # ------------------------------------------------------------------------------------------- keepsakes in play
    def card_played(self, p, act, card, week, ctx=None):
        pid = card.get("project") if isinstance(card, dict) else None
        if not pid or card.get("kind") != "keepsake" or pid not in self.m.cfg["projects"]:
            return
        e = self._proj(pid)["keepsake"].get("effect") or {}
        said = []
        if e.get("hustle_cash"):
            said.append(self._tune_up(p, e))
        if e.get("clear_burnout"):
            n = P15.clear_burnout(p, int(e["clear_burnout"]))
            said.append(f"{n} Burnout gone." if n else "You had no Burnout to remove.")
        if e.get("sunday_food_discount"):
            self.basket[self._sid(p)] = int(week)
            said.append("Sunday's food will cost less.")
        if e.get("next_interview_bonus"):
            p.next_interview_bonus = int(getattr(p, "next_interview_bonus", 0) or 0) + int(e["next_interview_bonus"])
            said.append(f"+{p.next_interview_bonus} on your next job interview roll.")
        if e.get("clear_grudge") and not self.r.family:
            q = self._drop_grudge(p)
            said.append(f"{self._who(q)} drops the grudge against you." if q is not None else "Nobody holds a grudge against you.")
        if e.get("draw") and getattr(self.gp, "DECK", None) is None:
            for _ in range(int(e["draw"])):
                if not p.deck:
                    p.deck, p.discard = p.discard, []
                    self._dice(f"keepsake-draw:{week}").shuffle(p.deck)
                if p.deck:
                    p.hand.append(p.deck.pop())
        if self._live(p) and said:
            self.r.say("   " + " ".join(s for s in said if s))

    def _broken(self, p):
        """Bargain items that can still act up."""
        names = {g["id"]: g for g in self.data.get("gear", [])}
        if p.path_id == "trades" or getattr(p, "ignore_flaws_unlocked", False):
            return []
        return [(gid, names[gid]["name"]) for gid, g in p.gear.items()
                if g.get("bargain") and gid in names
                and any(names[gid].get(k) for k in ("bonus_hours", "flaw_hours", "flaw_cash"))]

    def _tune_up(self, p, e):
        cash = int(e["hustle_cash"])
        broken = self._broken(p) if e.get("or_repair_flawed_bargain_gear") else []
        pick = None
        if broken and self._live(p):
            opts = [self._opt("1", f"Earn {money(cash)}")] + [self._opt(str(i), f"Repair your {nm}", gear=gid) for i, (gid, nm) in enumerate(broken, 2)]
            a = self._ask({"id": "keepsake_choice", "title": "Tune-Up Kit", "input_mode": "buttons",
                           "subtitle": "Earn a little money fixing things for the neighbors, or repair something of your own.",
                           "body_lines": ["A repaired bargain item never acts up again."], "options": opts}, "  Which? ")
            pick = next((o for o in opts if o["key"] == a and o.get("gear")), None)
        elif broken:
            pick = {"gear": broken[0][0]}
        if pick:
            p.gear[pick["gear"]]["bargain"] = False          # the Night Market's repair bench does the same
            return f"{dict(broken)[pick['gear']]} repaired. It will not act up again."
        p.cash += cash
        return f"+{money(cash)}."

    def _grudges(self):
        return getattr(getattr(self.gp, "G076", None), "grudges", None)

    def _drop_grudge(self, p, by=None):
        """A rival (this one, or the first who holds one) lets a grudge against p go. Returns the rival or None."""
        gr = self._grudges()
        if gr is None:
            return None
        for q in ([by] if by is not None else self.players):
            if q is not p and gr.grudge_of(q) is p:
                gr.hold.pop(id(q), None)
                gr.cool[(id(q), id(p))] = self.week + int((gr.r.get("caps") or {}).get("same_pair_cooldown_weeks", 8))
                return q
        return None

    def sunday(self, p, week, ctx):
        """The Fresh Basket pays part of Sunday's food, never more than the food costs."""
        sid = self._sid(p)
        self.saved.pop(sid, None)
        if self.basket.get(sid) != int(week):
            return
        ks = next(c["keepsake"] for c in self.m.cfg["projects"].values() if (c["keepsake"].get("effect") or {}).get("sunday_food_discount"))
        off = int(min(int(ks["effect"]["sunday_food_discount"]), p.weekly_food(self.data)))
        p.cash += off
        self.saved[sid] = off

    def sunday_lines(self, p):
        out = []
        if self.saved.get(self._sid(p)):
            out.append(f"Your Fresh Basket saved you {money(self.saved[self._sid(p)])} on food.")
        ap = self.active(p)
        if ap:
            out.append(f"{self._proj(ap['id'])['title']}: {ap['steps']} of {self.steps_needed()} steps done." +
                       ("" if ap["last_week"] == self.week else " You did not work on it this week."))
        return out

    # ------------------------------------------------------------------------------------------- landing: favors, and the rivals' projects
    def land(self, p, pos, ctx):
        if not self._live(p):
            return -self._bot_project(p, int(ctx.get("rem", 0)))
        return -self._favor(p, int(ctx.get("rem", 0)))

    def _act(self):
        for a in (self.data.get("meta") or {}).get("acts") or []:
            if a["weeks"][0] <= self.week <= a["weeks"][1]:
                return int(a["weeks"][0]), int(a["weeks"][1])
        return 1, 10 ** 6

    def favor_used(self, p):
        return self._act()[0] in (self.m.favor_act_used.get(self._sid(p)) or set())

    def _spec(self, fid):
        f = self.m.cfg["rival_favors"][fid]
        return f["family_table"] if self.r.family else f["standard"]

    def _cost(self, spec):
        return int(round(int(spec.get("cash_cost", 0)) * self._inflation()))

    def _who_offers(self, p, rem):
        """(rival, favor id) or None. A grudge brings a rival over first, then the nearest one."""
        last = int(self.data["meta"].get("max_weeks") or 0)
        if self.week < 2 or (last and self.week >= last) or self.favor_used(p):
            return None
        board = self.gp._GB.BOARD
        gr = self._grudges()
        here = []
        for fid, f in (self.m.cfg.get("rival_favors") or {}).items():
            q = next((q for q in self.players if q.name == f["rival"] and not getattr(q, "person", False) and not q.burnout_lost), None)
            if q is None or (getattr(self.gp, "G076", None) is not None and self.gp.G076.in_clinic(q, self.week)):
                continue
            s = self._spec(fid)
            if rem < int(s.get("hours", 1)) or p.cash < self._cost(s):
                continue
            here.append((q, fid, int(board.dist(p.pos, q.pos)), gr is not None and gr.grudge_of(q) is p))
        if not here:
            return None
        near = sorted((h for h in here if h[2] <= NEAR), key=lambda h: (not h[3], h[2]))
        if near:
            return near[0][:2]
        d = self._dice(f"favor:{self.week}")
        if d.random() < CHANCE or self.week == self._act()[1] or (last and self.week == last - 1):
            return d.choice(here)[:2]
        return None

    def _favor(self, p, rem):
        got = self._who_offers(p, rem)
        if got is None:
            return 0
        q, fid = got
        f, s, t = self.m.cfg["rival_favors"][fid], self._spec(fid), (self.text.get("rival_favors") or {}).get(fid) or {}
        who, h, cost = self._who(q), int(s.get("hours", 1)), self._cost(s)
        grudge = self._grudges() is not None and self._grudges().grudge_of(q) is p
        give = " and ".join(x for x in (hours_word(h) if h else "", money(cost) if cost else "") if x) or "Nothing"
        get = []
        if s.get("human_cash"):
            get.append(f"+{money(s['human_cash'])}")
        if s.get("next_interview_bonus"):
            get.append(f"+{s['next_interview_bonus']} on your next job interview roll")
        if s.get("standing"):
            get.append(f"+{s['standing']} Clout")
        if s.get("peek_next_herald_and_ctse"):
            get.append("You hear next Monday's news early")
        if s.get("clear_burnout"):
            get.append(f"{s['clear_burnout']} Burnout gone")
        if s.get("human_joy"):
            get.append(f"+{s['human_joy']} Joy")
        if grudge:
            get.append(f"{who} drops the grudge against you")
        gets = [f"+{money(s['rival_cash'])}" if s.get("rival_cash") else "", f"+{s['rival_clout']} Clout" if s.get("rival_clout") else "",
                f"+{s['rival_joy']} Joy" if s.get("rival_joy") else ""]
        rival_gets = " and ".join(x for x in gets if x)
        art = os.path.join("art", "ui_0715", str(f.get("icon") or ""))
        offer = t.get("family_table_offer" if self.r.family else "offer_line") or ""
        a = self._ask({"id": "favor_offer", "title": f["title"], "input_mode": "buttons", "subtitle": f"{who} says: \"{offer}\"",
                       "rival": q.name, "who": who, "offer": offer, "art": art, "give": give, "get": get, "rival_gets": rival_gets,
                       "body_lines": [f"You give: {give}.", "You get: " + ", ".join(get) + "."] + ([f"{who} gets: {rival_gets}."] if rival_gets else []),
                       "options": [self._opt("y", "Take the favor"), self._opt("n", "No thanks")]}, "  Take it (y/n)? ")
        act = self._act()[0]
        if a not in ("y", "yes", "1"):
            self.m.favor_act_used.setdefault(self._sid(p), set()).add(act)
            self._record(p, "favor_no", f"You said no thanks to {who}.")
            if t.get("decline_line"):
                self.r.say(f"  {who}: \"{t['decline_line']}\"")
            return 0
        full = p.standing >= FULL_CLOUT
        burnt = sum(1 for pile in (p.hand, p.discard, p.deck) for c in pile if c.get("id") == "burnout")
        ok, why, used = self.m.accept_rival_favor(p, q, fid, act, rem_hours=rem, inflation_mult=self._inflation())
        if not ok:
            self.r.say("  " + why)
            return 0
        lines = []
        if s.get("human_cash"):
            lines.append(f"You earned {money(s['human_cash'])}. {who} earned {money(s.get('rival_cash', 0))}.")
        if cost:
            lines.append(f"You paid {money(cost)}.")
        if s.get("next_interview_bonus"):
            lines.append(f"Your next job interview roll gets +{p.next_interview_bonus}. You can apply at the Career Desk.")
        if s.get("standing"):
            lines.append("Your Clout was already full." if full else f"+{s['standing']} Clout.")
        if s.get("clear_burnout"):
            lines.append(f"{s['clear_burnout']} Burnout is gone from your deck." if burnt else "You had no Burnout to lose. Nice.")
        if s.get("human_joy"):
            lines.append(f"+{s['human_joy']} Joy.")
        if s.get("clear_grudge") and self._drop_grudge(p, by=q) is not None:
            lines.append(f"{who} has no grudge against you any more.")
        tip = self._peek(p) if s.get("peek_next_herald_and_ctse") else None
        self._record(p, "favor", f"{f['title']}: {who} and you did each other a favor.")
        self._roz(t.get("roz_ticker"), p)
        self._ask({"id": "favor_result", "title": f["title"], "input_mode": "buttons", "rival": q.name, "who": who, "art": art, "tip": tip,
                   "subtitle": t.get("family_table_accept" if self.r.family else "accept_line") or "",
                   "body_lines": ([f"Next Monday's paper: {tip['headline']}", tip["effect"], tip["market"]] if tip else []) + lines,
                   "lines": lines, "options": [self._opt("", "Good")]}, "  (Enter) ")
        return int(used)

    def _peek(self, p):
        """What the paper and the market will really do next Monday: both decide it now and keep it."""
        head = effect = ""
        news = getattr(self.gp, "NEWS", None)
        item = news.peek_next(self.week) if news is not None and news.enabled else None
        if item:
            head, effect = str(item.get("headline") or ""), str(item.get("tooltip") or "")
        market, mk = "", self.r.get("market")
        if mk is not None:
            swing = mk.peek_roll(None, self.data, dict(self.gp.PLAY.get("prices") or {}))
            market = {1: "The market will crash. Every price falls.", 2: "The market will have a weak week. Most prices fall.",
                      3: "The market will have a weak week. Most prices fall.", 10: "The market will have a good week. Most prices rise.",
                      11: "The market will have a good week. Most prices rise.",
                      12: "The market will boom. Prices jump."}.get(swing, "The market will have a quiet week.")
            paper = self.r.get("paper")
            if paper is not None and item and p is self.gp.PLAY.get("me"):
                market = (market + " " + paper.tip_line(item, self.gp.PLAY.get("prices") or {})).strip()
        t = {"week": self.week + 1, "headline": head or "No paper next Monday", "effect": effect, "market": market}
        self.tip[self._sid(p)] = t
        return t

    # ------------------------------------------------------------------------------------------- the rivals' projects
    def _bot_project(self, p, rem):
        """One project a season for each AI rival, on spare hours and spare cash only."""
        if self.week < self.opens_week():
            return 0
        sid = self._sid(p)
        if sid not in self.bot_plan:
            d = self._dice(f"rival-project:{p.name}")
            self.bot_plan[sid] = (d.choice(list(self.m.cfg["projects"])), self.opens_week() + d.randint(0, 9))
        pid, start = self.bot_plan[sid]
        if self.week < start or self.done(p):
            return 0
        if not self.active(p):
            if not self.m.start_project(p, pid, self.week)[0]:
                return 0
        cost = self.step_cost(p, pid)
        if rem < 20 or (cost and p.cash < 400):
            return 0
        return self._work(p, rem)

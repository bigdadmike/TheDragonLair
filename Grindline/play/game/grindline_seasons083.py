"""GRINDLINE 0.8.3: Expansion 3, Seasons & Festivals (GEM-262 numbers, GEM-263 words). A part of R17, only when it is ticked.

Four seasons, one per act; each helps with one thing and takes a little with another. In the last week of each act there is a
fair: one booth for each player. Numbers are in exp_seasons.json, words in exp_seasons_text_QUILL_v1.json and here in WORDS.
Its dice are its own, so a season without it rolls the same numbers as before.
Ways it reads the design where that leaves room (for Gandor):
  "one extra mild weather headline" in spring = one rainy Monday, one hour less for everybody without a folding umbrella;
  "cozy rest" = every Rest card; a rival goes to a fair too, for the same hours and price as you.
"""
import json
import os
import random

import grindline_rulings0717 as RL

HERE = os.path.dirname(os.path.abspath(__file__))
KEYS = ("season_spring", "season_summer", "season_autumn", "season_winter")
WORDS = {                                     # short lines for the windows: what helps, and what it costs
    "season_spring": (["Community Gardens give +1 Joy on Sunday", "Your first Study card costs $10 less", "The Postman brings $20 more"],
                      "One Monday it rains: 1 hour less, unless you own a folding umbrella."),
    "season_summer": (["Ice cream costs $5 less", "Cafes and B&Bs earn $5 more on Sunday", "Your first Rest card takes 1 hour less"],
                      "Going hungry costs 1 Joy more."),
    "season_autumn": (["Night Study gives +1 Experience", "+1 on every interview", "Solar roofs and murals earn 10% more"],
                      "Food costs $5 more a week."),
    "season_winter": (["Promises to your people take 1 hour less", "Rest cards clear one more Burnout or clutter card", "The Weekly Draw prize is $25 higher"],
                      "A lot nobody maintains breaks a little more often."),
}
BOOTHS = {                                    # what each booth gives, in the words of the other windows
    "seed_and_swap": ("Trade away a clutter card, or a starter card, for good. +1 Joy.", "clutter"),
    "career_mixer": ("+2 Clout, +1 Experience, and +1 on your next interview.", "clout"),
    "ferris_wheel_sunset": ("+3 Joy, one Burnout is gone, and one rival drops a grudge.", "joy"),
    "popup_sidewalk_stand": ("Roll a die and earn $40 to $120. A shop add-on earns you $15 more.", "cash"),
    "artisan_guild_showcase": ("+3 Credentials and +2 Clout.", "cred"),
    "winterize_the_block": ("Free maintenance on one lot, and $35 back. With no lots you earn $50.", "cash"),
    "wish_lantern_launch": ("+2 Joy, +2 Clout, one Burnout is gone, and a free ticket for the Weekly Draw.", "joy"),
    "year_end_toast": ("You and the person closest to you grow closer. Draw 1 card.", "heart"),
}


def money(n):
    return RL.money(n)


def on():
    """The part, while a season with it is being played; else None."""
    import sys
    gp = sys.modules.get("grindline_play")
    r = getattr(gp, "R17", None) if gp is not None else None
    return r.get("seasons") if r is not None else None


def build(r):
    if "seasons" not in (getattr(r.gp, "EXPANSIONS", None) or {}):
        return None
    return Seasons(r)


class Ticket:
    """What grindline_expansions.start() makes when the box is ticked. The rules live in Seasons, which rules0717 builds."""

    def __init__(self, here=None, **kw):
        self.here = here


class Seasons:
    def __init__(self, r):
        self.r, self.gp = r, r.gp
        here = r.here or HERE
        self.cfg = json.load(open(os.path.join(here, "exp_seasons.json"), encoding="utf-8"))
        self.text = json.load(open(os.path.join(here, "exp_seasons_text_QUILL_v1.json"), encoding="utf-8"))
        self.family = bool(r.family)
        self.rng = random.Random(int(r.seed or 1) * 1013 + 31)
        self.week = 1
        mode = (r.data.get("meta") or {})
        weeks = int(mode.get("max_weeks") or 24)
        self.endless = weeks > 60
        self.len = int(self.cfg["festival_weeks_by_mode"].get("endless_act_len", 9)) if self.endless else max(1, weeks // 4)
        self.used = {}                       # (what, seat, number of the season) -> True
        self.visited = {}                    # (seat, number of the season) -> booth id
        self.rain = {}                       # number of the season -> the rainy week
        self.last = {}                       # seat -> what Sunday says about the fair

    # ---------------------------------------------------------------- which season
    def number(self, week=None):
        return (max(1, int(week or self.week)) - 1) // self.len

    def key(self, week=None):
        return KEYS[self.number(week) % 4]

    def title(self, week=None):
        return self.cfg["seasons"][self.key(week)]["title"]

    def fair_week(self, week=None):
        return int(week or self.week) % self.len == 0

    def fair(self, week=None):
        k = self.key(week)
        return next((i, f) for i, f in self.cfg["festivals"].items() if f["season"] == k)

    def _r(self, name, season):
        """A number of the season's help, or 0 in another season."""
        s = self.cfg["seasons"][season]
        return s["rhythm"].get(name, 0) if self.key() == season else 0

    def _c(self, name, season):
        """A number of what the season takes: nothing at the Family Table."""
        s = self.cfg["seasons"][season]
        return 0 if self.family or self.key() != season else s["counterweight"].get(name, 0)

    def _first(self, what, p):
        return (what, id(p), self.number()) not in self.used

    def _use(self, what, p):
        self.used[(what, id(p), self.number())] = True

    # ---------------------------------------------------------------- the seasons' numbers, asked for by the rules
    def tuition(self, p, cost):
        d = self._r("first_study_card_tuition_delta", "season_spring")
        return max(0, cost + d) if d and cost > 0 and self._first("study", p) else cost

    def rest_hours(self, p, h):
        d = self._r("free_rest_hour_discount_per_act", "season_summer")
        return max(1, h - d) if d and h > 1 and self._first("rest", p) else h

    def rest_clear(self, p):
        return int(self._r("cozy_rest_extra_burnout_clear", "season_winter"))

    def interview(self, p):
        return int(self._r("promotion_interview_bonus", "season_autumn"))

    def night_exp(self, p):
        return int(self._r("night_study_extra_experience", "season_autumn"))

    def food(self, p):
        return int(self._c("weekly_food_cost_delta", "season_autumn"))

    def hangry(self, p):
        return int(self._c("hangry_extra_joy_penalty", "season_summer"))

    def postman(self):
        return int(self._r("postman_cash_add", "season_spring"))

    def ice_cream(self):
        return -int(self._r("ice_cream_fee_delta", "season_summer"))

    def garden_joy(self):
        return int(self._r("community_garden_sunday_joy_add", "season_spring"))

    def addon_income(self, aid, add):
        """What an add-on (or the bed and breakfast) earns more this season, in dollars before inflation."""
        more = self._r("addon_sunday_footfall_add_by_id", "season_summer") or {}
        mult = self._r("addon_income_mult_by_id", "season_autumn") or {}
        return float(more.get(aid, 0)) + float(add or 0) * (float(mult.get(aid, 1.0)) - 1.0)

    def promise_hours(self, h):
        d = int(self._r("heart_promise_hours_delta", "season_winter"))
        return max(int(self.cfg["seasons"]["season_winter"]["rhythm"].get("heart_promise_min_hours", 1)), h + d) if d and h > 1 else h

    def pot(self):
        return int(self._r("weekly_draw_base_pot_add", "season_winter"))

    def repair(self):
        return float(self._c("unmaintained_lot_repair_chance_add", "season_winter"))

    def _dry(self, p):
        shop = getattr(self.gp, "SHOP", None)
        return "sg_folding_umbrella" in (getattr(p, "gear", None) or {}) or (
            getattr(p, "human", False) and shop is not None and "cnt_sg_folding_umbrella" in str(getattr(shop, "__dict__", {}).get("owned", "")))

    def rainy(self):
        n = self.number()
        if self.family or self.key() != "season_spring":
            return False
        if n not in self.rain:
            first = n * self.len
            self.rain[n] = first + self.rng.randint(3, max(3, self.len - 1))
        return self.rain[n] == self.week

    def hours(self, p):
        h = -1 if self.rainy() and not self._dry(p) else 0
        if self.fair_week() and not self._live(p):               # a rival's visit takes the hours yours would
            b = self._rival_booth(p)
            if b is not None:
                h -= int(b["hours"])
        return h

    # ---------------------------------------------------------------- the week
    def _live(self, p):
        return bool(getattr(p, "human", False)) and not self.r.auto and not (getattr(self.gp, "PLAY", None) or {}).get("auto")

    def _say(self, p, title, lines, art=""):
        """One notice: a line for each thing it says, each a whole sentence, with the season's picture beside it."""
        lines = [x if x.endswith((".", "!", "?")) else x + "." for x in (str(q).strip() for q in lines) if x]
        self.gp.tell(p, title, lines, menu_id="notice_r2", own_lines=True, extra={"picture": art} if art else None)

    def week_open(self, week, players):
        self.week = int(week)
        me = (getattr(self.gp, "PLAY", None) or {}).get("me")
        if me is None or not self._live(me):
            return
        lines = []
        if (self.week - 1) % self.len == 0:
            good, bad = WORDS[self.key()]
            lines = list(good) + ([] if self.family else ["But: " + bad[0].lower() + bad[1:] if not bad.startswith("One Monday") else "But one Monday it rains: 1 hour less, unless you own a folding umbrella."])
            self._say(me, f"{self.title()} is here", lines, "icon_" + self.key())
        if self.rainy():
            if self.gp.PLAY.get("table") is not None:
                self._say(me, "Rain on Monday", ["The streets are wet and the trams are slow. Everybody without a folding umbrella has 1 hour less this week."], "icon_season_spring")
            else:
                self._say(me, "Rain on Monday", ["Your folding umbrella keeps you dry. No hours lost."] if self._dry(me) else
                             ["The streets are wet and the trams are slow. You have 1 hour less this week.", "A folding umbrella from the Shop keeps you dry."], "icon_season_spring")
        if self.fair_week():
            f = self.fair()[1]
            self._say(me, f["title"], [self.text["festivals"][self.fair()[0]]["intro"], "It is open this week only. You find it in the Market."], f["icon"][:-4])

    def card_played(self, p, act, card, week):
        if act in ("study", "rest") and self._first(act, p):
            self._use(act, p)

    def sunday(self, p, week, ctx):
        if self.fair_week() and not self._live(p) and not getattr(p, "bankrupt", False):
            b = self._rival_booth(p)
            if b is not None and (self._sid(p), self.number()) not in self.visited:
                self._visit(p, b, quiet=True)

    def sunday_lines(self, p):
        l = self.last.pop(id(p), None)
        if l:
            return [l]
        left = self.len - (self.week - 1) % self.len - 1
        if left == 1:
            return [f"Next week is the last of {self.title().lower()}: the {self.fair()[1]['title']} opens."]
        return []

    @staticmethod
    def _sid(p):
        return getattr(p, "name", None) or str(id(p))

    # ---------------------------------------------------------------- the fair
    def booths(self):
        return list(self.fair()[1]["booths"].values())

    def fee(self, p, b):
        co = self.gp.council_on() if hasattr(self.gp, "council_on") else None        # 0.8.9: with the Council too, the Chair's booth is free
        if co is not None and co.errand_free(p) and self.gp.PLAY.get("chair_booth", True):
            return 0
        return 0 if self.family else int(b.get("cash_cost", 0))

    def _rival_booth(self, p):
        """The free booth when money is short, else one of the two, always the same for this seat and fair."""
        k = ("booth", id(p), self.number())
        if k not in self.used:
            bs = [b for b in self.booths() if self.fee(p, b) == 0 or p.cash >= 200]
            self.used[k] = random.Random(f"{self.r.seed}:{self._sid(p)}:{self.number()}:fair").choice(bs) if bs else None
        return self.used[k]

    def block(self, p, b, ctx):
        if (self._sid(p), self.number()) in self.visited:
            return "One booth for each player"
        if int((ctx or {}).get("rem_regular", 99)) < int(b["hours"]):
            return f"Needs {b['hours']} hours"
        if self.fee(p, b) and p.cash < self.fee(p, b):          # 0.8.8: "You need $0" when you owed money
            return f"You need {money(self.fee(p, b))}"
        if b["id"] == "seed_and_swap" and not self._can_shred(p):
            return "No card to trade away"
        return None

    def _can_shred(self, p):
        return p.count_clutter() > 0 or bool(self._starters(p))

    def _starters(self, p):
        try:
            from grindline_deck import RETIRABLE
        except ImportError:
            return []
        if p.total_deck_size() <= 12:
            return []
        seen, out = set(), []
        for c in p.hand + p.deck + p.discard:
            if c.get("id") in RETIRABLE and c["id"] not in seen:
                seen.add(c["id"])
                out.append(c)
        return out

    def desk_options(self, p, ctx=None):
        if not getattr(p, "human", False):
            return []
        i, f = self.fair()
        if self.fair_week():
            went = (self._sid(p), self.number()) in self.visited
            return [{"key": "festival", "letter": "f", "label": f["title"], "hours": min(int(b["hours"]) for b in self.booths()), "disabled": False, "reason": None,
                     "note": "you have been there" if went else "this week only, pick one booth"}]
        n = self.len - (self.week - 1) % self.len - 1
        return [{"key": "festival", "letter": "f", "label": f"{self.title()} Fair", "hours": 0, "disabled": False, "reason": None,
                 "note": f"{self.title()}. The fair opens in {n} week{'s' if n != 1 else ''}"}]

    def _opt(self, key, label, **m):
        return dict({"key": key, "label": label, "button_label": label, "cost": "", "effect": "", "disabled": False, "disabled_reason": None}, **m)

    def _ask(self, menu, prompt):
        gp = self.gp
        gp.set_menu(menu)
        try:
            self.r.say("")
            self.r.say(f" {menu['title'].upper()}")
            self.r.say(f"  {menu.get('subtitle', '')}")
            for o in menu["options"]:
                self.r.say(f"   {o['key'] or 'Enter'}. {o['button_label']}" + (f"  [{o['disabled_reason']}]" if o.get("disabled") else ""))
            try:
                return str(self.r.ask(prompt) or "").strip().lower()
            except EOFError:
                return ""
        finally:
            gp.set_menu(None)

    def desk(self, p, kind, ctx):
        if kind != "festival":
            return None
        i, f = self.fair()
        good, bad = WORDS[self.key()]
        now = f"{self.title()}: " + ". ".join(good) + "." + ("" if self.family else " " + bad)
        if not self.fair_week():
            n = self.len - (self.week - 1) % self.len - 1
            self._ask({"id": "festival", "title": f"{self.title()} in Crosstown", "input_mode": "buttons", "picture": self.cfg["seasons"][self.key()]["icon"][:-4],
                       "subtitle": f"{now} The {f['title']} opens in {n} week{'s' if n != 1 else ''}.", "options": [self._opt("", "Close", category="leave")]}, " (Enter) ")
            return 0
        went = self.visited.get((self._sid(p), self.number()))
        opts = []
        for n, b in enumerate(self.booths(), 1):
            why, fee = self.block(p, b, ctx), self.fee(p, b)
            cost = (f"{b['hours']} hour{'s' if b['hours'] != 1 else ''}" if b["hours"] else "no hours") + (f", {money(fee)}" if fee else ", free")
            opts.append(self._opt(str(n), b["label"], button_label=f"{b['label']}: {cost}. {BOOTHS[b['id']][0]}", cost=cost, effect=BOOTHS[b["id"]][0],
                                  disabled=bool(why), disabled_reason=why))
        opts.append(self._opt("", "Back to my week", category="leave"))
        sub = self.text["festivals"][i]["intro"] + (" You have been to a booth here." if went else " You have time for one booth.")
        a = self._ask({"id": "festival", "title": f["title"], "picture": f["icon"][:-4], "subtitle": sub, "input_mode": "buttons", "options": opts}, " Which booth? ")
        if a not in ("1", "2") or opts[int(a) - 1]["disabled"]:
            return 0
        b = self.booths()[int(a) - 1]
        lines = self._visit(p, b)
        if lines is None:
            return 0
        self._say(p, b["label"], lines, self.fair()[1]["icon"][:-4])
        return int(b["hours"])

    def _points(self, p, joy=0, clout=0, cred=0):
        """Points at a fair keep the rules of an event: they stop at the ceiling, and what does not fit is paid. Returns the words."""
        rl = RL.on()
        said = [f"+{n} {w}" for n, w in ((joy, "Joy"), (clout, "Clout"), (cred, "Credentials")) if n]
        if rl is not None:
            before = p.cash
            if cred:
                rl.spill(p, {"cred": cred})
            rl.give(p, joy=joy, clout=clout)
            over = int(round(p.cash - before))
            if over > 0:
                said.append(f"{money(over)} for what didn't fit")
        else:
            p.bonus_joy = min(25, p.bonus_joy + joy)
            p.standing = min(30, p.standing + clout)
        p.credentials = min(100, p.credentials + cred)
        return said

    def _burnout(self, p, n=1):
        """Burnout cards first, any other clutter after."""
        gone = 0
        for want in ("burnout", None):
            for pile in (p.hand, p.discard, p.deck):
                for c in list(pile):
                    if gone < n and c.get("type") == "clutter" and (want is None or c.get("id") == want):
                        pile.remove(c)
                        gone += 1
        return gone

    def _visit(self, p, b, quiet=False):
        """Do the booth. Returns the lines of the result page, or None when the player thought better of it."""
        e, i, live, out = b["effect"], b["id"], self._live(p) and not quiet, []
        if i == "seed_and_swap":
            if p.count_clutter() > 0:
                gone = "a clutter card"
                self._burnout(p, 1)
            else:
                st = self._starters(p)
                c = st[0] if st else None
                if live and len(st) > 1:
                    a = self._ask({"id": "festival_swap", "title": b["label"], "subtitle": "Which starter card do you trade away for good?", "input_mode": "buttons",
                                   "options": [self._opt(str(n), str(x.get("name", "card")), card_id=x.get("id")) for n, x in enumerate(st, 1)] + [self._opt("", "Never mind", category="leave")]}, " Which card? ")
                    if not (a.isdigit() and 1 <= int(a) <= len(st)):
                        return None
                    c = st[int(a) - 1]
                gone = None
                if c is not None:
                    for pile in (p.discard, p.deck, p.hand):
                        x = next((x for x in pile if x.get("id") == c["id"]), None)
                        if x is not None:
                            pile.remove(x)
                            gone = str(c.get("name", "a starter card"))
                            break
            out = ([f"You traded away {gone} for good."] if gone else []) + [", ".join(self._points(p, joy=int(e["joy"]))) + "."]
        elif i == "career_mixer":
            pts = self._points(p, clout=int(e["standing"]))
            if self.gp.PLAY.get("fair_exp", True):
                RL.experience(self.gp, p, int(e["experience"]))
            p.next_interview_bonus = int(getattr(p, "next_interview_bonus", 0) or 0) + int(e["next_interview_bonus"])
            out = [", ".join(pts) + ", +1 Experience.", "You add 1 to your next interview."]
        elif i == "ferris_wheel_sunset":
            pts, gone = self._points(p, joy=int(e["joy"])), self._burnout(p, 1)
            who = RL.on().end_grudge(p) if RL.on() is not None else None
            out = [", ".join(pts) + "." + (" One Burnout or clutter card is gone." if gone else "")] + ([f"{who} rides with you, and drops a grudge."] if who else [])
        elif i == "popup_sidewalk_stand":
            table = e["cash_d6_table"]
            text = "Roll a die for your sales: " + ", ".join(f"{n} pays {money(v)}" for n, v in enumerate(table, 1)) + "."
            d = RL.roll(p, self.rng, 6, b["label"], text) if live else self.rng.randint(1, 6)
            more = int(e["storefront_addon_bonus_cash"]) if self._has_store(p) else 0
            p.cash += table[d - 1] + more
            out = [f"You rolled {d}: +{money(table[d - 1])}." + (f" Your shop add-on brings {money(more)} more." if more else "")]
        elif i == "artisan_guild_showcase":
            out = [", ".join(self._points(p, clout=int(e["clout"]), cred=int(e["credentials"]))) + "."]
        elif i == "winterize_the_block":
            pr = getattr(self.gp, "PROPERTY", None)
            mine = list(pr.lots_of(p)) if pr is not None else []
            if mine:
                import grindline_overhaul0713 as ov
                lot = max(mine, key=lambda l: pr.lot_value(l))
                did, _msg = ov.hands_on_maintenance_lot(p, lot["id"], self.week, pr.lot_name(lot))     # it gives +1 Joy, as it does at home
                p.cash += int(e["utility_rebate_cash"])
                out = [(f"{pr.lot_name(lot)} is maintained: +1 Joy, half its upkeep, and no repairs this Sunday. " if did else "You did your maintenance for this week already. ")
                       + f"You get {money(e['utility_rebate_cash'])} back."]
            else:
                p.cash += int(e["no_lot_fallback_cash"])
                out = [f"You help the neighbors get ready for the cold and earn {money(e['no_lot_fallback_cash'])}."]
        elif i == "wish_lantern_launch":
            pts, gone = self._points(p, joy=int(e["joy"]), clout=int(e["clout"])), self._burnout(p, 1)
            lot = getattr(self.gp, "LOTTERY", None)
            if lot is not None:
                lot.tickets[id(p)] = lot.tickets.get(id(p), 0) + int(e["free_weekly_draw_tickets"])
                lot.names[id(p)] = getattr(p, "name", "?")
            out = [", ".join(pts) + "." + (" One Burnout or clutter card is gone." if gone else "")] + (["You hold a free ticket for Monday's draw."] if lot is not None else [])
        elif i == "year_end_toast":
            h = getattr(self.gp, "HEART", None)
            if h is not None and getattr(p, "human", False) and getattr(h, "close", None):
                cid = max(h.close, key=lambda k: h.close[k])
                was = h.close[cid]
                h.close[cid] += int(e["closest_heart_closeness"])
                h.clamp(cid)
                out.append(f"You raise a glass with {h.nm(cid)}." + (" You are closer now." if h.close[cid] > was else " You could hardly be closer."))
            dk = getattr(self.gp, "DECK", None)
            if dk is not None and getattr(p, "human", False):
                dk.draw(p, int(e["draw"]))
                out.append("You draw 1 card.")
            elif not getattr(p, "human", False):
                self._points(p, joy=1)
            out = out or ["Good night, Crosstown."]
        p.cash -= self.fee(p, b)
        self.visited[(self._sid(p), self.number())] = i
        who = self.gp._short_seat_name(p) if hasattr(self.gp, "_short_seat_name") else self._sid(p)
        self.gp.record_event(p, {"type": "event", "kind": "festival", "festival": self.fair()[0], "booth": i, "caption": f"{who} went to the {self.fair()[1]['title']}: {b['label']}."})
        if live:
            self.last[id(p)] = f"{self.fair()[1]['title']}: " + out[0]
        return out

    def _has_store(self, p):
        pr = getattr(self.gp, "PROPERTY", None)
        ext = getattr(pr, "ext", None) if pr is not None else None
        if ext is None:
            return False
        return any(str((ext.add.get(a) or {}).get("family")) == "storefront" for l in pr.lots_of(p) for a in ext.addons.get(l["id"], []))

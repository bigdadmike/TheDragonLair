"""GRINDLINE 0.9.0: Expansion 5, the Crosstown Express (GEM-281 design, GEM-282 numbers, GEM-283 words). A part of R17, only when
it is ticked.

A train pass gives no hours. It gives small freedoms: a trip out of town once a week, a step more when you roll, a quiet Monday.
Once a week you can buy a pass or take one trip.
Numbers are in exp_rail.json, the news lines in exp_rail_text_QUILL_v1.json, the short words here.
It rolls no dice of the game's own, so a season without it plays as before.
Ways it reads the design where that leaves room (for Gandor):
  the design puts the station on square 15, which is a Life Crossroads today; the trains stop where the board's two rides start and
  end (Payday / Hustle, Northgate Campus, Midtown Towers, Harborline Lofts), so those four are the stops;
  a pass is to make the rides on the board free, but they cost nothing today, so no pass says it does that;
  the extra step comes last, after Commuter and the Transit Act, and only forward;
  the closest friend is the closest one who can still get closer; rivals have no friends in the game, so they only get the Joy;
  Cedar Ridge mends an upgrade or an item card you bought as a bargain, as a warranty would;
  a pass counts for nothing in your net worth, but half of what it cost comes off the next one;
  the Family Table's free trip to Maple Creek needs no pass, once an act, and is that week's one thing;
  a rival buys a pass with money to spare about one week in four, and takes a trip about one week in three, for the same hours as you.
"""
import json
import os
import random

import grindline_rulings0717 as RL

HERE = os.path.dirname(os.path.abspath(__file__))
PASSES = ("pass_local", "pass_express", "pass_sleeper")
STOPS = ("sub_maple_creek", "sub_cedar_ridge", "sub_bayview_docks", "sub_oak_hollow")
SHORT = {"pass_local": "Local Pass", "pass_express": "Express Pass", "pass_sleeper": "Sleeper Pass",
         "sub_maple_creek": "Maple Creek Green", "sub_cedar_ridge": "Cedar Ridge Outlet",
         "sub_bayview_docks": "Bayview Boatyard", "sub_oak_hollow": "Oak Hollow Study Hall"}
RIVAL_KEEPS = 450                 # what a rival wants left in its pocket after a pass


def money(n):
    return RL.money(n)


def on():
    """The part, while a season with it is being played; else None."""
    import sys
    gp = sys.modules.get("grindline_play")
    r = getattr(gp, "R17", None) if gp is not None else None
    return r.get("rail") if r is not None else None


def build(r):
    if "rail" not in (getattr(r.gp, "EXPANSIONS", None) or {}):
        return None
    return Rail(r)


class Ticket:
    """What grindline_expansions.start() makes when the box is ticked. The rules live in Rail, which rules0717 builds."""

    def __init__(self, here=None, **kw):
        self.here = here

    def monday_calm_commute(self, players):
        """The first plug-in cleared Burnout here. Rail.week_open does it now."""


def _hours(n):
    return "no hours" if not n else f"{n} hour{'s' if n != 1 else ''}"


class Rail:
    def __init__(self, r):
        self.r, self.gp = r, r.gp
        here = r.here or HERE
        self.cfg = json.load(open(os.path.join(here, "exp_rail.json"), encoding="utf-8"))
        self.text = json.load(open(os.path.join(here, "exp_rail_text_QUILL_v1.json"), encoding="utf-8"))
        self.rule, self.entry = self.cfg["pass_rules"], self.cfg["entry_rule"]
        self.family = bool(r.family)
        self.week = 1
        self.weeks = int((r.data.get("meta") or {}).get("max_weeks") or 24)
        sp = r.data["board_spaces"]
        self.stations = tuple(sorted({i for i, s in enumerate(sp) if s.get("shortcut_to") is not None} | {int(s["shortcut_to"]) for s in sp if s.get("shortcut_to") is not None}))
        self.own = {}                        # seat -> the pass
        self.done = {}                       # seat -> the week of its last pass or trip
        self.nudged = {}                     # seat -> the week it last took the extra step
        self.plan = {}                       # rival -> (week, what, which, hours)
        self.close_act = {}                  # seat -> the act a trip last brought a friend closer
        self.free_act = {}                   # seat -> the act of its last free trip (Family Table)
        self.sharp = {}                      # seat -> the week Cedar Ridge helps it haggle
        self.last = {}                       # seat -> lines for Week Closed

    # ---------------------------------------------------------------- who and what
    @staticmethod
    def _sid(p):
        return getattr(p, "name", None) or str(id(p))

    def _live(self, p):
        return bool(getattr(p, "human", False)) and not self.r.auto and not (getattr(self.gp, "PLAY", None) or {}).get("auto")

    def who(self, p):
        if self._live(p) and self.gp.PLAY.get("table") is None:
            return "You"
        return self.gp._short_seat_name(p) if hasattr(self.gp, "_short_seat_name") else self._sid(p)

    def act(self):
        return (self.week - 1) // max(1, 9 if self.weeks > 60 else self.weeks // 4)

    def passes(self, k):
        return self.cfg["passes"][k]

    def pass_of(self, p):
        return self.own.get(self._sid(p))

    def full_price(self, k):
        x = int(self.passes(k)["cost"]) * (float(self.cfg["family_table"]["pass_cost_mult"]) if self.family else 1.0)
        return int(x + 0.5)

    def credit(self, p, k):
        """What the old pass takes off the new one."""
        old = self.pass_of(p)
        return int(self.full_price(old) * float(self.rule["trade_in_pct"]) + 0.5) if old and PASSES.index(k) > PASSES.index(old) else 0

    def price(self, p, k):
        return self.full_price(k) - self.credit(p, k)

    def ticket(self, p):
        return 0 if self.family or not self.pass_of(p) else int(self.passes(self.pass_of(p))["suburb_ticket_cash"])

    def fare(self, p, k):
        """The money a trip takes: the ticket, and what the place asks."""
        return self.ticket(p) + int(self.cfg["suburban_stops"][k]["cash_cost"])

    def at_stop(self, p):
        return int(getattr(p, "pos", -1)) in self.stations

    def way(self, p):
        """The hour it takes to get to the train, or 0 when you stand at one of its stops."""
        c = getattr(self.gp, "city_on", lambda: None)()
        return int(self.entry["cost_hours_at_station"] if self.at_stop(p) or (c is not None and c.way_free()) else self.entry["cost_hours_remote"])

    def trip_hours(self, p, k):
        return self.way(p) + int(self.cfg["suburban_stops"][k]["hours"])

    def free_trip(self, p):
        """Family Table: once an act a trip to Maple Creek for everybody, with no hours and no pass."""
        return self.family and self.free_act.get(self._sid(p)) != self.act()

    # ---------------------------------------------------------------- what a pass does, asked for by the rules
    def nudge(self, p, spin, step, names):
        """The Express Pass: the roll is known; once a week you may walk 1 square more."""
        k = self.pass_of(p)
        if not k or not int(self.passes(k)["move_nudge_per_week"]) or not self._live(p) or self.nudged.get(self._sid(p)) == self.week:
            return spin
        a = self._ask({"id": "rail_nudge", "title": f"You walk {spin}. One more?", "input_mode": "buttons", "picture": "badge_rail_nudge",
                       "subtitle": f"Your {SHORT[k]} takes you 1 square further, once a week.",
                       "options": [self._opt("0", f"Walk {spin} to {names[step(p.pos, spin)]}", square=int(step(p.pos, spin)), steps=spin),
                                   self._opt("1", f"Walk {spin + 1} to {names[step(p.pos, spin + 1)]}", square=int(step(p.pos, spin + 1)), steps=spin + 1)]}, " One more? ")
        if a != "1":
            return spin
        self.nudged[self._sid(p)] = self.week
        return spin + 1

    def haggle(self, p):
        """Cedar Ridge: +1 on every haggle until Sunday."""
        return int(self.cfg["suburban_stops"]["sub_cedar_ridge"]["effect"]["or_weekly_haggle_bonus"]) if self.sharp.get(self._sid(p)) == self.week else 0

    def safe(self, p):
        """The Sleeper Pass: at a stop of the train the Bandit and the Tax Collector walk past you."""
        k = self.pass_of(p)
        return bool(k and self.passes(k)["station_ambush_immune"] and self.at_stop(p))

    def safe_line(self, name):
        return f"With your Sleeper Pass you wait behind the platform gate. {name} walks right past."

    # ---------------------------------------------------------------- the week
    def _say(self, p, title, lines, art=""):
        lines = [x if x.endswith((".", "!", "?")) else x + "." for x in (str(q).strip() for q in lines) if x]
        self.gp.tell(p, title, lines, menu_id="notice_r2", own_lines=True, extra={"picture": art} if art else None)

    def station_names(self):
        sp = self.r.data["board_spaces"]
        n = [sp[i]["name"] for i in self.stations]
        return ", ".join(n[:-1]) + " and " + n[-1]

    def week_open(self, week, players):
        self.week, self.seats = int(week), list(players)
        for p in players:
            self._calm(p)
        me = (getattr(self.gp, "PLAY", None) or {}).get("me")
        if self.week == 1 and me is not None and self._live(me):
            self._say(me, "The Crosstown Express", ["A train runs through town now. With a pass you can ride out to four quiet places, once a week.",
                                                    f"It stops at {self.station_names()}.", "You find the Express in the Market."], "expansion_rail")

    def _calm(self, p):
        """Monday morning: the Sleeper Pass clears a Burnout card when you have 2 or more."""
        k = self.pass_of(p)
        n = int(self.passes(k)["calm_commute_burnout_clear"]) if k else 0
        if n and not getattr(p, "bankrupt", False) and self._burnouts(p) >= int(self.rule["sleeper_burnout_min_trigger"]) and self._clear(p, n):
            if getattr(p, "human", False):
                self.last.setdefault(self._sid(p), []).append("A quiet ride on Monday cleared 1 Burnout card")

    @staticmethod
    def _burnouts(p):
        return sum(c.get("id") == "burnout" for pile in (p.hand, p.deck, p.discard) for c in pile)

    @staticmethod
    def _clear(p, n):
        import grindline_projects0715 as P15
        return P15.clear_burnout(p, n)

    def hours(self, p):
        """What a rival does with the train this week. Its hours are gone from the start of its week; the rest happens on Sunday."""
        if self._live(p) or getattr(p, "bankrupt", False):
            return 0
        s, dice = self._sid(p), random.Random(f"{self.r.seed}:{self._sid(p)}:{self.week}:rail")
        if (self.plan.get(s) or (0,))[0] != self.week:
            self.plan[s] = (self.week, None, None, 0)
            go, have = dice.random(), self.pass_of(p)
            up = next((k for k in PASSES if not have or PASSES.index(k) > PASSES.index(have)), None)
            if up and p.cash >= self.price(p, up) + RIVAL_KEEPS and go < 0.25:
                self.plan[s] = (self.week, "pass", up, self.way(p))
            elif have and go < 0.35:
                k = "sub_bayview_docks" if p.cash < 400 else "sub_oak_hollow" if self._burnouts(p) >= 2 else dice.choice(("sub_maple_creek", "sub_bayview_docks", "sub_oak_hollow"))
                self.plan[s] = (self.week, "trip", k, self.trip_hours(p, k))
        return -self.plan[s][3]

    def sunday(self, p, week, ctx):
        """A rival does what it set out to do on Monday."""
        w, what, k, h = self.plan.get(self._sid(p)) or (0, None, None, 0)
        if self._live(p) or what is None or w != self.week or getattr(p, "bankrupt", False):
            return
        if what == "pass" and p.cash >= self.price(p, k):
            self._buy(p, k)
        elif what == "trip" and p.cash >= self.fare(p, k):
            self._ride(p, k)

    def sunday_lines(self, p):
        return self.last.pop(self._sid(p), [])

    def _news(self, line):
        news = getattr(self.gp, "NEWS", None)
        if isinstance(getattr(news, "ticker", None), list):
            news.ticker.append(str(line))

    def _name(self, p):
        n = self.gp._short_seat_name(p) if hasattr(self.gp, "_short_seat_name") else self._sid(p)
        return self._sid(p).split()[0] if n == "You" else n

    # ---------------------------------------------------------------- what you can do
    def _buy(self, p, k):
        p.cash -= self.price(p, k)
        self.own[self._sid(p)] = k
        self.gp.record_event(p, {"type": "event", "kind": "rail", "caption": f"{self.who(p)} bought {'an' if k == 'pass_express' else 'a'} {SHORT[k]} for the train."})

    def _fare(self, p, k):
        p.cash -= self.fare(p, k)

    def _dock(self, p, n):
        p.cash += n

    def _season(self):
        se = self.gp.seasons_on() if hasattr(self.gp, "seasons_on") else None
        return str(se.key()) if se is not None else ""

    def _ride(self, p, k, fix=None, free=False):
        """The trip itself. Returns the lines to say."""
        if not free:
            self._fare(p, k)
        e, out = self.cfg["suburban_stops"][k]["effect"], []
        self.gp.record_event(p, {"type": "event", "kind": "rail", "caption": f"{self.who(p)} took the train to {SHORT[k]}."})
        t = self.text["family_table"]["excursion_roz_ticker"] if free else self.text["suburban_stops"][k]["roz_ticker"]
        self._news(str(t).format(player=self._name(p)))
        if k == "sub_maple_creek":
            joy = int(e["joy"])
            if free:
                joy = int(self.cfg["family_table"]["maple_creek_all_joy"])
                for q in self.seats:
                    if q is not p and not getattr(q, "bankrupt", False):
                        self._points(q, joy=joy)
            out.append(("Everybody comes along, and everybody gets it: " if free else "Quiet benches under the maples: ") + ", ".join(self._points(p, joy=joy)))
            out += self._closer(p, int(e["closest_heart_closeness"]))
        elif k == "sub_cedar_ridge":
            if fix is not None:
                out += [self._mend(fix), "From now on it works every time, as if you had paid the full price"]
            else:
                self.sharp[self._sid(p)] = self.week
                out.append(f"You looked at a hundred price tags: +{int(e['or_weekly_haggle_bonus'])} on every haggle this week")
        elif k == "sub_bayview_docks":
            more = int(self.cfg["cross_expansion_synergies"]["seasons_plus_rail"]["summer_bayview_extra_cash"]) if "summer" in self._season() else 0
            n = int(e["cash"]) + more
            self._dock(p, n)
            out.append("Salt wind and honest work: " + ", ".join([f"+{money(n)}"] + self._points(p, clout=int(e["standing"]))))
            if more:
                out.append(f"The harbor is busy in summer, so {money(more)} of that is extra")
        else:
            n = int(e["clear_burnout"]) + (int(self.cfg["cross_expansion_synergies"]["seasons_plus_rail"]["winter_oak_hollow_extra_burnout_clear"]) if "winter" in self._season() else 0)
            gone = self._clear(p, n)
            RL.experience(self.gp, p, int(e["experience"]))
            out.append("A sunny desk and nobody talking: " + ", ".join(self._points(p, cred=int(e["credentials"])) + [f"+{int(e['experience'])} Experience"]))
            if gone:
                out.append(f"{gone} Burnout card{'s are' if gone > 1 else ' is'} gone")
        return out

    def _closer(self, p, n):
        """Somebody comes along to the park: the closest one who can still get closer. Once an act, and only for you."""
        h = getattr(self.gp, "HEART", None)
        if h is None or not getattr(p, "human", False) or getattr(h, "me", None) is not p or self.close_act.get(self._sid(p)) == self.act():
            return []
        for cid in sorted(h.close, key=lambda c: -h.close[c]):
            was = h.close[cid]
            h.apply({"closeness": {cid: n}})
            if h.close[cid] > was:
                self.close_act[self._sid(p)] = self.act()
                return [f"{h.nm(cid).split(' (')[0]} came along: +{h.close[cid] - was} Closeness"]
        return []

    def bargains(self, p):
        """What you bought at half price and could let you down: [(what to mend, its name)]."""
        sh = getattr(self.gp, "SHOP", None)
        if sh is None or not getattr(p, "human", False):
            return []
        out = [(("up", i), sh.items[i]["name"]) for i in sh.upgrades if sh._flawed(i)]
        return out + [(("card", c), c["name"]) for pile in (p.hand, p.deck, p.discard) for c in pile if c.get("type") == "item" and c.get("bargain") and not c.get("warranty")]

    def _mend(self, fix):
        kind, x = fix
        sh = self.gp.SHOP
        if kind == "up":
            sh.up_flags[x] = (sh.up_flags[x][0], True)
            return f"The bench at Cedar Ridge mends your {sh.items[x]['name']}"
        x["warranty"] = True
        return f"The bench at Cedar Ridge mends your {x['name']}"

    def _points(self, p, joy=0, clout=0, cred=0):
        """Points keep the rules of an event: they stop at the ceiling, and what does not fit is paid. Returns the words."""
        rl = RL.on()
        said = [f"+{n} {w}" for n, w in ((joy, "Joy"), (clout, "Clout"), (cred, "Credentials")) if n]
        before = p.cash
        if rl is not None and cred:
            rl.spill(p, {"cred": cred})
        if rl is None or not rl.give(p, joy=joy, clout=clout):
            p.bonus_joy = min(25, p.bonus_joy + joy)
            p.standing = min(30, p.standing + clout)
        p.credentials = min(100, p.credentials + cred)
        over = int(round(p.cash - before))
        if over > 0:
            said.append(f"{money(over)} for what didn't fit")
        return said

    # ---------------------------------------------------------------- the Express, in the Market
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

    def _busy(self, p):
        return "One thing a week" if self.done.get(self._sid(p)) == self.week else None

    def pass_block(self, p, k, ctx):
        have = self.pass_of(p)
        if have == k:
            return "This is your pass"
        if have and PASSES.index(have) > PASSES.index(k):
            return "Your pass does all of this"
        if self._busy(p):
            return self._busy(p)
        if p.cash < self.price(p, k):
            return f"You need {money(self.price(p, k))}"
        return f"Needs {_hours(self.way(p))}" if int((ctx or {}).get("rem", 99)) < self.way(p) else None

    def trip_block(self, p, k, ctx):
        if not self.pass_of(p):
            return "Get a pass first"
        if self._busy(p):
            return self._busy(p)
        if int((ctx or {}).get("rem_regular", 99)) < self.trip_hours(p, k):
            return f"Needs {_hours(self.trip_hours(p, k))}"
        return f"You need {money(self.fare(p, k))}" if p.cash < self.fare(p, k) else None

    def pass_words(self, k, alone=False):
        t = int(self.passes(k)["suburb_ticket_cash"])
        if k == "pass_local":
            return "A trip out of town once a week" + (f". Each ticket costs {money(t)}." if t and not self.family else ".")
        if k == "pass_express":
            return ("The same trips, " if self.family else "Trips need no ticket, ") + "and once a week you may walk 1 square more than you roll."
        return ("No tickets, and 1 square more once a week." if alone else "All of that.") + " A quiet Monday clears 1 Burnout card when you have 2 or more, and at a train stop the Bandit and the Tax Collector can't get you."

    @staticmethod
    def _shut(why, words):
        """A closed box still says what is in it, so you know what to save for."""
        return f"{why}. {words}" if why else None

    def trip_words(self, p, k):
        e = self.cfg["suburban_stops"][k]["effect"]
        if k == "sub_maple_creek":
            return f"+{e['joy']} Joy, and your closest friend comes along: +{e['closest_heart_closeness']} Closeness, once an act."
        if k == "sub_cedar_ridge":
            return f"Mend a bargain so it never lets you down, or get +{e['or_weekly_haggle_bonus']} on every haggle this week."
        if k == "sub_bayview_docks":
            n = int(e["cash"]) + (int(self.cfg["cross_expansion_synergies"]["seasons_plus_rail"]["summer_bayview_extra_cash"]) if "summer" in self._season() else 0)
            return f"Work on the docks: +{money(n)} and +{e['standing']} Clout."
        n = int(e["clear_burnout"]) + ("winter" in self._season())
        return f"+{e['credentials']} Credentials, +{e['experience']} Experience, and {n} Burnout card{'s' if n > 1 else ''} gone."

    def status(self, p):
        """One short line for the Market tile."""
        k = self.pass_of(p)
        return (f"you have {'an' if k == 'pass_express' else 'a'} {SHORT[k]}") if k else "you have no pass yet"

    def ready(self, p):
        """You stand at a stop with a pass, and the week's trip is still to come."""
        return bool(self.pass_of(p)) and self.at_stop(p) and not self._busy(p)

    def desk_options(self, p, ctx=None):
        if not getattr(p, "human", False):
            return []
        return [{"key": "rail", "letter": "t", "label": "The Express", "hours": 0, "disabled": False, "reason": None, "note": self.status(p)}]

    def _where(self, p):
        return "You are at a stop, so getting on takes no time." if self.at_stop(p) else "This year it takes no time to get to a stop." if not self.way(p) else f"It takes {_hours(self.way(p))} to get to a stop."

    def desk(self, p, kind, ctx):
        if kind != "rail":
            return None
        ctx = dict(ctx or {})
        while True:
            k, busy = self.pass_of(p), self._busy(p)
            top, better = k == PASSES[-1], [self.price(p, x) for x in PASSES if not k or PASSES.index(x) > PASSES.index(k)]
            opts = [self._opt("1", "Get a pass" if not k else "A better pass", picture=PASSES[0] if not k else PASSES[min(2, PASSES.index(k) + 1)],
                              button_label=("Your pass" if top else ("Get a pass" if not k else "Trade up to a better pass") + f": {'from' if len(better) > 1 else 'for'} {money(min(better))}"),
                              disabled=top, disabled_reason="It is the best there is" if top else None),
                    self._opt("2", "Take a trip", picture="sub_maple_creek", button_label="Take a trip: four quiet places out of town", disabled=False)]
            if self.free_trip(p):
                opts.append(self._opt("3", "Everybody to Maple Creek", picture="sub_maple_creek", disabled=bool(busy), disabled_reason=busy,
                                      button_label=f"Take the whole table to Maple Creek: free, no hours, +{self.cfg['family_table']['maple_creek_all_joy']} Joy for everybody. Once an act."))
            opts.append(self._opt("", "Back to my week", category="leave"))
            sub = (f"You have {'an' if k == 'pass_express' else 'a'} {SHORT[k]}. " if k else "With a pass you can take the train out of town. ") + "Once a week, buy a pass or take a trip. " + ("You did that this week." if busy else self._where(p))
            a = self._ask({"id": "rail", "title": "The Crosstown Express", "picture": "expansion_rail_tall", "subtitle": sub, "input_mode": "buttons", "options": opts}, " At the station? ")
            o = next((x for x in opts if x["key"] == a and a), None)
            if o is None or o["disabled"]:
                return 0
            h = self._passes(p, ctx) if a == "1" else self._trips(p, ctx) if a == "2" else self._everybody(p)
            if h is not None:
                return h

    def _passes(self, p, ctx):
        opts = []
        for i, k in enumerate(PASSES, 1):
            why, c = self.pass_block(p, k, ctx), self.credit(p, k)
            cost = "" if why == "This is your pass" else f" {money(self.price(p, k))}" + (f" with {money(c)} off for your old one" if c else "") + "."
            opts.append(self._opt(str(i), SHORT[k], button_label=f"{SHORT[k]}:{cost} {self.pass_words(k)}", picture=k, disabled=bool(why), disabled_reason=self._shut(why, self.pass_words(k))))
        a = self._ask({"id": "rail_passes", "title": "Which pass?", "picture": "expansion_rail_tall", "input_mode": "buttons",
                       "subtitle": f"You have {money(p.cash)}. You keep a pass until you trade it for a better one. {self._where(p)}",
                       "options": opts + [self._opt("", "Back to the Express", category="leave")]}, " Which pass? ")
        o = next((x for x in opts if x["key"] == a), None)
        if o is None or o["disabled"]:
            return None
        k, h, first = PASSES[int(a) - 1], self.way(p), not self.pass_of(p)
        self._buy(p, k)
        self.done[self._sid(p)] = self.week
        self._say(p, f"Your {SHORT[k]}", [self.pass_words(k, True)] + (["Next week you can take your first trip"] if first else []), k)
        return h

    def _trips(self, p, ctx):
        opts = []
        for i, k in enumerate(STOPS, 1):
            why, f = self.trip_block(p, k, ctx), self.fare(p, k)
            opts.append(self._opt(str(i), SHORT[k], picture=k, disabled=bool(why), disabled_reason=self._shut(why, self.trip_words(p, k)),
                                  button_label=f"{SHORT[k]}: {_hours(self.trip_hours(p, k))}" + (f", {money(f)}" if f else "") + f". {self.trip_words(p, k)}"))
        t = self.ticket(p)
        a = self._ask({"id": "rail_trips", "title": "Where to?", "picture": "expansion_rail_tall", "input_mode": "buttons",
                       "subtitle": ("You need a pass before you can get on. " if not self.pass_of(p) else f"The ticket is {money(t)} of the price. " if t else "") + self._where(p) + " Overtime doesn't count here.",
                       "options": opts + [self._opt("", "Back to the Express", category="leave")]}, " Where to? ")
        o = next((x for x in opts if x["key"] == a), None)
        if o is None or o["disabled"]:
            return None
        k, fix = STOPS[int(a) - 1], None
        if k == "sub_cedar_ridge":
            got = self._bench(p)
            if got == "back":
                return None
            fix = got
        h = self.trip_hours(p, k)
        self.done[self._sid(p)] = self.week
        self._say(p, SHORT[k], self._ride(p, k, fix), k)
        return h

    def _bench(self, p):
        """Cedar Ridge: what to mend, None for the haggle, or "back"."""
        items = self.bargains(p)[:4]
        if not items:
            return None
        opts = [self._opt(str(i), n, picture="sub_cedar_ridge", button_label=f"Mend the {n}") for i, (_, n) in enumerate(items, 1)]
        opts.append(self._opt("h", "Learn the prices", picture="sub_cedar_ridge", button_label="Look at the price tags: +1 on every haggle this week"))
        a = self._ask({"id": "rail_bench", "title": "What at Cedar Ridge?", "picture": "sub_cedar_ridge", "input_mode": "buttons",
                       "subtitle": "A bargain can let you down. The bench here mends one for good.",
                       "options": opts + [self._opt("", "Not now", category="leave")]}, " Mend which? ")
        if a == "h":
            return None
        return items[int(a) - 1][0] if a.isdigit() and 1 <= int(a) <= len(items) else "back"

    def _everybody(self, p):
        self.done[self._sid(p)] = self.week
        self.free_act[self._sid(p)] = self.act()
        self._say(p, "Everybody to Maple Creek", self._ride(p, "sub_maple_creek", free=True), "sub_maple_creek")
        return 0

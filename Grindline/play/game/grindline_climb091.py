"""GRINDLINE 0.9.1: The Crosstown Climb, a campaign in four acts (Coro's campaign spec, part 3). A part of R17, only when it is ticked.

Each act has a rival, things to do, scenes that come to you, and a bell at its end. Twelve milestones and four bells in a season.
A bell you ring pays a little and clears a Burnout card; a bell you miss pays the act's rival instead. Nobody is thrown out.
Numbers and words are in exp_climb.json. The scenes roll their own dice, so a season without the Climb plays as before.
Ways it reads the design where that leaves room (for Gandor):
  the weeks are the design's 24, stretched to the season you play; in Endless the Climb is the first year;
  "First Paycheck" asks for 3 shifts by the end of week 2 (of 24), Burnout or not; the other things can be done until their act ends;
  at Tanner's Shift Grab you lose 6 hours, pay a friend $60 to swap, or go to his boss: win and Tanner loses the 6, lose and you lose 8;
  the hustle pays its price back one and a half times by the end of the season (the design says $300 a week, for a 24-week season);
  a condo or the Loft is safe from the rent notice, as the design has it, also when you move there later;
  the scripted market dip at the second bell, and two curveballs every Monday in act 4, are left out until they are counted;
  the design's four endings are the Heart's eight life shapes today, so the Climb adds only a line to the last page.
"""
import json
import math
import os
import random

import grindline_rulings0717 as RL

HERE = os.path.dirname(os.path.abspath(__file__))


def money(n):
    return RL.money(n)


def build(r):
    if "climb" not in (getattr(r.gp, "EXPANSIONS", None) or {}):
        return None
    return Climb(r)


class Ticket:
    """What grindline_expansions.start() makes when the box is ticked. The rules live in Climb, which rules0717 builds."""

    def __init__(self, here=None, **kw):
        self.here = here


class Seat:
    def __init__(self):
        self.done, self.bells, self.missed = {}, [], []     # step -> week it was done; acts whose bell rang; acts whose bell did not
        self.shifts = 0
        self.rents = 0
        self.had = None                                     # what the home looked like when act 2 began
        self.hike, self.hustle, self.devon = False, 0, False
        self.cut = (0, 0)                                   # (week, hours gone that week)
        self.last = []


class Climb:
    def __init__(self, r):
        self.r, self.gp = r, r.gp
        self.cfg = json.load(open(os.path.join(r.here or HERE, "exp_climb.json"), encoding="utf-8"))
        self.n, self.steps, self.family = self.cfg["draft"], self.cfg["steps"], bool(r.family)
        meta = r.data.get("meta") or {}
        self.endless = meta.get("mode_id") == "endless"
        self.weeks = 36 if self.endless else int(meta.get("max_weeks") or 24)
        self.len = max(1, self.weeks // 4)
        self.week, self.seats, self.s, self.ctx = 1, [], {}, {}

    # ---------------------------------------------------------------- who and when
    @staticmethod
    def _sid(p):
        return getattr(p, "name", None) or str(id(p))

    def _live(self, p):
        return bool(getattr(p, "human", False)) and not self.r.auto and not (getattr(self.gp, "PLAY", None) or {}).get("auto")

    def person(self, p):
        return bool(getattr(p, "human", False) or getattr(p, "person", False)) and not getattr(p, "bankrupt", False)

    def seat(self, p):
        return self.s.setdefault(self._sid(p), Seat())

    def on_now(self):
        return self.week <= self.weeks

    def act(self, week=None):
        return min(4, (int(week or self.week) - 1) // self.len + 1)

    def last_week(self, act):
        return self.weeks if act == 4 else act * self.len

    def at(self, k):
        """The week a scene comes: the design's week of six, stretched to this season's acts."""
        s = self.steps[k]
        return (s["act"] - 1) * self.len + int(math.ceil(s["at"] * self.len / 6.0))

    def hike_week(self):
        return 2 * self.len + int(math.ceil(self.n["hike"]["from"] * self.len / 6.0))

    def boom(self):
        m = self.r.get("market")
        return next((w for w in range(1, self.weeks + 1) if m is not None and m.is_boom_week(w)), 22)

    def by(self, k):
        """The last week a thing to do counts: its act's last week, or sooner."""
        s = self.steps[k]
        return (s["act"] - 1) * self.len + int(math.ceil(s["by"] * self.len / 6.0)) if s.get("by") else self.last_week(s["act"])

    def words(self, k):
        return self.steps[k]["do"].format(last=self.last_week(self.steps[k]["act"]), boom=self.boom(), by=self.by(k))

    def of_act(self, a):
        return [k for k, s in self.steps.items() if s["act"] == a]

    def rival(self, name):
        return next((q for q in self.seats if self._sid(q).split()[0] == name and not getattr(q, "bankrupt", False) and not getattr(q, "person", False)), None)

    def rival_name(self, act):
        return self.cfg["acts"][act - 1]["rival"]

    def _dc(self, n):
        return n - (self.n["family"]["dc_less"] if self.family else 0)

    def _loss(self, n):
        return int(math.ceil(n * self.n["family"]["loss_mult"])) if self.family else n

    # ---------------------------------------------------------------- what the rules ask
    def hours(self, p):
        w, n = self.seat(p).cut
        return -n if w == self.week else 0

    def rent_mult(self, p):
        """The rent notice of act 3, unless you live in a condo or the Loft."""
        s = self.seat(p)
        return self.n["hike"]["mult"] if s.hike and self.week >= self.hike_week() and int(p.housing_idx) < self.n["hike"]["free_home"] else 1.0

    def rent_paid(self, p):
        self.seat(p).rents += 1

    def shift_paid(self, p, amount, week):
        if amount > 0:
            self.seat(p).shifts += 1

    # ---------------------------------------------------------------- the week
    def week_open(self, week, players):
        self.week, self.seats = int(week), list(players)
        for p in players:
            if self.week == self.len + 1:
                self.seat(p).had = self._home(p)
        if self.gp.PLAY.get("table") is None and self.gp.PLAY.get("me") is not None:
            self.turn(self.gp.PLAY["me"])

    def turn(self, p):
        """Monday as this player sees it: the act opens, then the scene of the week."""
        if not self.on_now() or not self.person(p):
            return
        a = self.act()
        if self.week == (a - 1) * self.len + 1 and self._live(p):
            doc = self.cfg["acts"][a - 1]
            todo = [f"{self.steps[k]['name']}: {self.words(k)}" for k in self.of_act(a) if self.steps[k]["kind"] in ("goal", "bell")]
            self._say(p, f"Act {a}: {doc['name']}", [doc["open"]] + todo + (["You find all of this in the Market, under The Climb"] if a == 1 else []), self._face(a))
        for k, x in self.steps.items():
            if x["kind"] == "scene" and self.at(k) == self.week and k not in self.seat(p).done:
                getattr(self, "_" + k)(p, self.seat(p))
                self.seat(p).done[k] = self.week

    def sunday(self, p, week, ctx):
        self.ctx = dict(ctx or {})
        s = self.seat(p)
        if s.hustle and self.person(p):
            self._stand(p, s.hustle)

    def cart(self, p):
        """What your cart brought this Sunday, for the paper."""
        return self.seat(p).hustle if self.person(p) else 0

    def _home(self, p):
        sh = getattr(self.gp, "SHOP", None)
        return len(p.gear) + (len(sh.upgrades) if sh is not None and self._live(p) else 0) + int(p.housing_idx)

    def met(self, p, k):
        s = self.seat(p)
        if k == "paycheck":
            return s.shifts >= 3
        if k == "school":
            return p.credentials >= 15 and s.rents > 0
        if k == "share":
            return sum(int(q) for q in p.portfolio.values()) >= 1
        if k == "upgrade":
            return s.had is not None and self._home(p) > s.had
        if k == "boom":
            return self.week == self.boom() and sum(int(q) for q in p.portfolio.values()) >= 10
        return False

    def bell(self, p, a, m=None):
        """Does this act's bell ring for p as things stand?"""
        m = m or p.meters(self.r.data, self.ctx["prices"], self.ctx["deeds_by_id"])
        four = [m[x] for x in ("bankroll", "clout", "credentials", "joy")]
        if a == 1:
            return p.tier >= 2 and m["joy"] >= 40
        if a == 2:
            return p.tier >= 4 or m["bankroll"] >= 50
        if a == 3:
            return sum(x >= 70 for x in four) >= 3 and self.seat(p).devon
        return min(four) >= 80 or self._finished(p)

    def _finished(self, p):
        c = getattr(self.gp, "city_on", lambda: None)()
        return bool(c is not None and c.reached(self._sid(p)))

    def week_close(self, week, players):
        if not self.on_now() or not self.ctx.get("prices"):
            return
        a = self.act()
        for p in players:
            if not self.person(p):
                continue
            s = self.seat(p)
            for k in self.of_act(a):
                if self.steps[k]["kind"] == "goal" and k not in s.done and self.week <= self.by(k) and self.met(p, k):
                    s.done[k] = self.week
                    s.last.append(f"The Climb: {self.steps[k]['name']} is done. " + ", ".join(self._prize(p, self.steps[k]["prize"])))
            if self.week == self.last_week(a):
                self._ring(p, a, s)

    def _ring(self, p, a, s):
        name, r = self.steps[f"bell{a}"]["name"], self.rival(self.rival_name(a))
        if self.bell(p, a):
            s.bells.append(a)
            s.done[f"bell{a}"] = self.week
            n = self.n["bell_cash"] * a
            self._purse(p, n)
            gone = self._clear(p, self.n["bell_burnout"])
            self._news(f"{self._name(p)} rang {name[0].lower() + name[1:]} of the Climb.")
            s.last.append(f"The Climb: you rang {name[0].lower() + name[1:]}: +{money(n)}" + (", and a Burnout card is gone" if gone else ""))
        else:
            s.missed.append(a)
            if r is not None:
                self._purse(r, self.n["rival_cash"] * a)
            s.last.append(f"The Climb: {name[0].lower() + name[1:]} stayed quiet" + (f", and {self._name(r)} got {money(self.n['rival_cash'] * a)}" if r is not None else "") + (". The next act starts fresh" if a < 4 else ""))

    def sunday_lines(self, p):
        s = self.seat(p)
        out, s.last = s.last, []
        return out

    # ---------------------------------------------------------------- the scenes
    def _dice(self, p, k):
        return random.Random(f"{self.r.seed}:{self._sid(p)}:{k}:climb")

    def _check(self, p, k, dc, add, what):
        """A d20 of the player's own. Returns (made it, the line that says so)."""
        dc = self._dc(dc)
        n = RL.roll(p, self._dice(p, k), 20, self.steps[k]["name"], f"Roll {max(1, dc - add)} or more on your d20.")
        return n + add >= dc, f"You rolled {n}. You needed {max(1, dc - add)}"

    def _m(self, p):
        return p.meters(self.r.data, self.gp.PLAY.get("prices") or self.ctx.get("prices"), self.gp.PLAY.get("deeds_by_id") or self.ctx.get("deeds_by_id") or {})

    @staticmethod
    def _plus(m, k):
        return int(m[k]) // 10

    def _need(self, dc, add):
        return f"roll {max(1, self._dc(dc) - add)} or more"

    def _scene(self, p, k, text, rows):
        opts = [self._opt(str(i), n, button_label=f"{n}: {w}", disabled=bool(why), disabled_reason=why) for i, (n, w, why) in enumerate(rows, 1)]
        for left in range(60, -1, -1):
            a = self._ask({"id": "climb_scene", "scene": k, "title": self.steps[k]["name"], "subtitle": text, "input_mode": "buttons", "picture": self.steps[k]["art"], "options": opts}, " What do you do? ")
            o = next((x for x in opts if x["key"] == a), None)
            if o is not None and not o["disabled"]:
                return a
            if not left or not self._live(p):                 # nobody there to answer
                return next(x["key"] for x in reversed(opts) if not x["disabled"])

    def _end(self, p, k, lines):
        self._say(p, self.steps[k]["name"], lines, self.steps[k]["art"])

    def _grab(self, p, s):
        n, add = self.n["grab"], self._plus(self._m(p), "clout")
        lose, worse = self._loss(n["hours"]), self._loss(n["lost_hours"])
        a = self._scene(p, "grab", "Tanner made the new list for QuickCup. Your name is on it once. His is on it nine times.", [
            ("Let him have them", f"{lose} hours less this week", None),
            ("Ask a friend to swap", f"{money(n['swap_cash'])}, and you keep your hours", f"You need {money(n['swap_cash'])}" if p.cash < n["swap_cash"] else None),
            ("Go to his boss", f"{self._need(n['report_dc'], add)}. Win and Tanner loses {n['tanner_hours']} hours, lose and you lose {worse}", None)])
        if a == "1":
            s.cut = (self.week, lose)
            self._end(p, "grab", [f"You take the short week: {lose} hours less", "Tanner waves from behind the counter"])
        elif a == "2":
            self._pay(p, n["swap_cash"], "A friend took your shift")
            self._end(p, "grab", [f"A friend takes the early bus for you: -{money(n['swap_cash'])}", "You keep all your hours"])
        else:
            ok, line = self._check(p, "grab", n["report_dc"], add, "Clout")
            if ok:
                q = self.rival("Tanner")
                if q is not None:
                    self.seat(q).cut = (self.week, n["tanner_hours"])
                self._end(p, "grab", [line, "His boss reads the list twice. You keep your hours, and Tanner loses " + str(n["tanner_hours"])])
            else:
                s.cut = (self.week, worse)
                self._end(p, "grab", [line, f"His boss is his cousin. {worse} hours less this week"])

    def _trap(self, p, s):
        n, add = self.n["trap"], self._plus(self._m(p), "clout")
        a = self._scene(p, "trap", "Sloane wrote to the whole office about a mistake in the big report. It says it was yours. It wasn't.", [
            ("Fix the report yourself", f"{self._loss(n['hours'])} hours less this week", None),
            ("Reply to all", f"{self._need(n['dc'], add)}. Win and Sloane loses {n['lose']} Clout, lose and you lose {self._loss(n['lose'])}", None),
            ("Say nothing", f"-{self._loss(n['shrug'])} Clout", None)])
        if a == "1":
            s.cut = (self.week, self._loss(n["hours"]))
            self._end(p, "trap", [f"The report is right now, and everybody can see who did it: {self._loss(n['hours'])} hours less this week"])
        elif a == "3":
            self._clout(p, -self._loss(n["shrug"]))
            self._end(p, "trap", [f"People remember the e-mail for a while: -{self._loss(n['shrug'])} Clout"])
        else:
            ok, line = self._check(p, "trap", n["dc"], add, "Clout")
            q = self.rival("Sloane")
            if ok:
                if q is not None:
                    self._clout(q, -n["lose"])
                self._end(p, "trap", [line, f"You attach the first draft, with her name on it. Sloane loses {n['lose']} Clout"])
            else:
                self._clout(p, -self._loss(n["lose"]))
                self._end(p, "trap", [line, f"You forget the attachment: -{self._loss(n['lose'])} Clout"])

    def _hike(self, p, s):
        n, m = self.n["hike"], self._m(p)
        pct, wk = int(round((n["mult"] - 1) * 100)), self.hike_week()
        if int(p.housing_idx) >= n["free_home"] or p.loft_owned:
            return self._end(p, "hike", [f"Rents go up {pct}% across Southside and Midtown from week {wk}", "Yours doesn't. You live in a building Devon's uncle can't touch"])
        best = "credentials" if m["credentials"] >= m["clout"] else "clout"
        add = self._plus(m, best)
        a = self._scene(p, "hike", f"From week {wk} your rent goes up {pct}%, the letter says. It is signed by Devon's uncle.", [
            ("Go door to door with a petition", f"{self._need(n['dc'], add)}, and the rent stays as it is", None),
            ("Pay it, or move", f"{pct}% more rent from week {wk}, but not in a condo or the Loft", None)])
        ok, line = self._check(p, "hike", n["dc"], add, best.title()) if a == "1" else (False, "")
        s.hike = not ok
        if ok:
            self._end(p, "hike", [line, "Forty neighbors sign. The letter is taken back, and your rent stays as it is"])
        else:
            self._end(p, "hike", ([line, "Nobody opens the door after six"] if a == "1" else []) + [f"Your rent goes up {pct}% in week {wk}. Move to a condo and it doesn't count for you"])

    def stand_pay(self):
        """What the cart brings on a Sunday: its price one and a half times, over the Sundays that are left."""
        left = max(1, self.weeks - self.at("hustle") + 1)
        return int(round(self.n["hustle"]["cash"] * self.n["hustle"]["back"] / left / 5.0) * 5)

    def _hustle(self, p, s):
        n, pay = self.n["hustle"], self.stand_pay()
        a = self._scene(p, "hustle", "A food cart is for sale: two wheels, one bell, good soup. The owner is moving to the sea.", [
            ("Buy the cart", f"{money(n['cash'])} and {n['hours']} hours this week. It brings {money(pay)} every Sunday", f"You need {money(n['cash'])}" if p.cash < n["cash"] else None),
            ("Keep to your job", f"+{n['clout']} Clout. The boss likes to see you stay", None)])
        if a == "1":
            self._pay(p, n["cash"], "The food cart")
            s.cut, s.hustle = (self.week, n["hours"]), pay
            self._end(p, "hustle", [f"It is yours: -{money(n['cash'])}, and {n['hours']} hours less this week", f"From this Sunday on it brings {money(pay)} a week"])
        else:
            self._end(p, "hustle", ["The boss noticed: " + ", ".join(self._points(p, clout=n["clout"]))])

    def _bluff(self, p, s):
        n, m = self.n["bluff"], self._m(p)
        cl, cr = self._plus(m, "clout"), self._plus(m, "credentials")
        joy = self._loss(n["joy"])
        a = self._scene(p, "bluff", "Devon is in the hall with a tape measure. \"I'm buying the building. You have until Sunday.\"", [
            ("Buy your lease", f"{money(n['cash'])}, and he is gone", f"You need {money(n['cash'])}" if p.cash < n["cash"] else None),
            ("Call somebody at City Hall", f"{self._need(n['dc'], cl)} with your Clout, or -{joy} Joy", None),
            ("Read him the building rules", f"{self._need(n['dc'], cr)} with your Credentials, or -{joy} Joy", None)])
        if a == "1":
            self._pay(p, n["cash"], "Your lease")
            s.devon = True
            return self._end(p, "bluff", [f"You pay {money(n['cash'])}, and the lease is yours", "Devon measures the way to the door"])
        ok, line = self._check(p, "bluff", n["dc"], cl if a == "2" else cr, "Clout" if a == "2" else "Credentials")
        s.devon = ok
        if ok:
            self._end(p, "bluff", [line, "It turns out he had no money for it at all. Devon is out of your building"])
        else:
            self._points(p, joy=-joy)
            self._end(p, "bluff", [line, f"He puts his bike in your hallway: -{joy} Joy", "The third bell can't ring while he is there"])

    def _hunter(self, p, s):
        n = self.n["hunter"]
        a = self._scene(p, "hunter", "A friendly voice on the phone: another company has seen your work, and it has a desk ready.", [
            ("Stay where you are", f"+{n['clout']} Clout and +{n['joy']} Joy", None),
            ("Take the desk", f"+{money(n['cash'])} now, and {n['burnout']} Burnout cards", None)])
        if a == "1":
            self._end(p, "hunter", ["There is cake with your name on it, and it is spelled right: " + ", ".join(self._points(p, clout=n["clout"], joy=n["joy"]))])
        else:
            self._sign(p, n["cash"])
            for _ in range(n["burnout"]):
                p.add_clutter("burnout")
            self._end(p, "hunter", [f"+{money(n['cash'])} for signing, and {n['burnout']} Burnout cards for the first month", "You keep your title"])

    # ---------------------------------------------------------------- money and points
    def _purse(self, p, n):
        p.cash += n

    def _pay(self, p, n, what):
        p.cash -= n

    def _stand(self, p, n):
        p.cash += n

    def _sign(self, p, n):
        p.cash += n

    def _clout(self, p, n):
        p.standing = max(0, p.standing + n)

    def _prize(self, p, x):
        if x.get("cash"):
            self._purse(p, x["cash"])
        return ([f"+{money(x['cash'])}"] if x.get("cash") else []) + self._points(p, joy=x.get("joy", 0), clout=x.get("clout", 0))

    def _points(self, p, joy=0, clout=0):
        """Points keep the rules of an event: they stop at the ceiling, and what does not fit is paid. Returns the words."""
        if joy < 0:
            p.bonus_joy += joy
            return [f"{joy} Joy"]
        rl, before = RL.on(), p.cash
        if rl is None or not rl.give(p, joy=joy, clout=clout):
            p.bonus_joy = min(25, p.bonus_joy + joy)
            p.standing = min(30, p.standing + clout)
        over = int(round(p.cash - before))
        return [f"+{n} {w}" for n, w in ((clout, "Clout"), (joy, "Joy")) if n] + ([f"{money(over)} for what didn't fit"] if over > 0 else [])

    @staticmethod
    def _clear(p, n):
        import grindline_projects0715 as P15
        return P15.clear_burnout(p, n)

    # ---------------------------------------------------------------- the page
    def _face(self, a):
        r = self.rival_name(a)
        return ["standee", "standee_" + r.lower()] if r else ["scene", "square_20"]

    def state(self, p, k):
        """(how it stands, short words)"""
        s, x = self.seat(p), self.steps[k]
        if k in s.done:
            return "done", "Done" if x["kind"] != "bell" else "It rang"
        if x["kind"] == "bell" and x["act"] in s.missed:
            return "missed", "It stayed quiet"
        if x["act"] < self.act() or not self.on_now() or (x["kind"] == "goal" and self.week > self.by(k)):
            return "missed", "Its time is over"
        if x["kind"] == "scene":
            return "wait", f"It comes in week {self.at(k)}"
        return "open", ""

    def progress(self, p, k):
        s = self.seat(p)
        if k == "paycheck":
            return f"So far: {min(3, s.shifts)} of 3."
        if k == "school":
            return f"You have {int(p.credentials)} Credentials" + (" and paid rent." if s.rents else f". Rent is due in week {((self.week - 1) // 4 + 1) * 4}.")
        if k == "boom":
            return f"You have {sum(int(q) for q in p.portfolio.values())}."
        if k.startswith("bell"):
            m = self._m(p)
            a = int(k[-1])
            if a == 1:
                return f"You: tier {p.tier}, Joy {int(m['joy'])}."
            if a == 2:
                return f"You: tier {p.tier}, Bankroll {int(m['bankroll'])}."
            four = [int(m[x]) for x in ("bankroll", "clout", "credentials", "joy")]
            return f"You: {sum(x >= 70 for x in four)} of 3." if a == 3 else f"You: {sum(x >= 80 for x in four)} of 4."
        return ""

    def status(self, p):
        """One short line for the Market tile."""
        s = self.seat(p)
        if not self.on_now():
            return f"{len(s.bells)} of 4 bells"
        todo = [k for k in self.of_act(self.act()) if self.state(p, k)[0] == "open" and self.steps[k]["kind"] == "goal"]
        return f"act {self.act()}, " + (f"{len(todo)} thing{'s' if len(todo) > 1 else ''} to do" if todo else f"bell in week {self.last_week(self.act())}")

    def desk_options(self, p, ctx=None):
        if not getattr(p, "human", False):
            return []
        return [{"key": "climb", "letter": "z", "label": "The Climb", "hours": 0, "disabled": False, "reason": None, "note": self.status(p)}]

    def desk(self, p, kind, ctx):
        if kind != "climb":
            return None
        a = self.act()
        while True:
            opts = []
            for i, k in enumerate(self.of_act(a), 1):
                st, w = self.state(p, k)
                x = self.steps[k]
                txt = self.words(k) if x["kind"] != "scene" or st != "done" else "You were there."
                more = self.progress(p, k) if st == "open" and a == self.act() else w + "." if w else ""
                opts.append(self._opt(str(i), x["name"], picture=x.get("art") or self._face(a), disabled=st != "open", state=st, disabled_reason=f"{txt} {more}".strip(), button_label=f"{x['name']}: {txt} {more}".strip()))
            doc, s = self.cfg["acts"][a - 1], self.seat(p)
            if a < self.act() or a > 1:
                opts.append(self._opt("b", "The act before", category="action", button_label="The act before"))
            if a < 4:
                opts.append(self._opt("n", "The next act", category="action", button_label="The next act"))
            got = self._ask({"id": "climb", "title": f"Act {a}: {doc['name']}", "input_mode": "buttons", "picture": self._face(a),
                             "subtitle": f"Weeks {(a - 1) * self.len + 1} to {self.last_week(a)}. Bells so far: {len(s.bells)} of 4.",
                             "options": opts + [self._opt("", "Back to my week", category="leave")]}, " Which act? ")
            if got == "b" and a > 1:
                a -= 1
            elif got == "n" and a < 4:
                a += 1
            elif not got.isdigit():
                return 0

    def won(self, p):
        w = (getattr(self.gp, "PLAY", None) or {}).get("win")
        return bool(w) and p is not None and w[0] == self._sid(p)

    def last_page(self, p):
        """For the end of the season. A finish of your own rings the last bell, whatever week it is."""
        s = self.seat(p) if p is not None else Seat()
        n = len(s.bells) + (4 not in s.bells and self.won(p))
        return "" if not n else "The Climb: all four bells rang for you." if n == 4 else f"The Climb: {n} of 4 bells rang for you."

    # ---------------------------------------------------------------- helpers
    def _name(self, p):
        n = self.gp._short_seat_name(p) if hasattr(self.gp, "_short_seat_name") else self._sid(p)
        return self._sid(p).split()[0] if n == "You" else n

    def _news(self, line):
        news = getattr(self.gp, "NEWS", None)
        if isinstance(getattr(news, "ticker", None), list):
            news.ticker.append(str(line))

    def _say(self, p, title, lines, art=None):
        lines = [x if x.endswith((".", "!", "?")) else x + "." for x in (str(q).strip() for q in lines) if x]
        self.gp.tell(p, title, lines, menu_id="notice_r2", own_lines=True, extra={"picture": art} if art else None)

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
                self.r.say(f"   {o['key'] or 'Enter'}. {o['button_label']}" + (f"  [{o['disabled_reason']}]" if o.get("disabled") and menu["id"] != "climb" else ""))
            try:
                return str(self.r.ask(prompt) or "").strip().lower()
            except EOFError:
                return ""
        finally:
            gp.set_menu(None)

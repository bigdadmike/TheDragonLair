"""GRINDLINE 0.8.8: Expansion 2, the Crosstown Council (GEM-255 numbers, GEM-256 words). A part of R17, only when it is ticked.

You gather Pull at City Hall. In three weeks of a season the city votes: two laws are on the ballot, everybody may put up to 5 Pull
on one of them, and the winner is the law for everybody until the next vote. Whoever put the most Pull on it wears the Chair's sash.
Numbers are in exp_council.json, words in exp_council_text_QUILL_v1.json and here in WORDS.
Its dice are its own, so a season without it rolls the same numbers as before.
Ways it reads the design where that leaves room (for Gandor):
  the votes are counted on the Monday after the vote, and the law runs until the Monday after the next vote;
  the two laws of a vote are known from the vote before it, so there is something to gather Pull for;
  who has Pull and hasn't voted is asked on Sunday; a rival puts its Pull on the law it likes, and keeps it when it likes neither;
  a rival knocks on doors about every third or fourth week: 2 hours, +2 Pull, +1 Joy, the same as you;
  station shortcuts are free in today's game already, so the Transit Act gives its 1 square after the roll;
  the Clown stands on one square in today's game; with the Watch Charter he also reaches the squares next to his.
"""
import json
import os
import random

import grindline_rulings0717 as RL

HERE = os.path.dirname(os.path.abspath(__file__))
HALL = 20
WORDS = {                                     # short lines for the windows: what the law gives, and what it costs
    "ord_green_rebate": (["Community Gardens and Solar Roofs cost half their upkeep", "Hands-On Maintenance gives +1 Joy more"], "Shop add-ons cost $2 more upkeep a week."),
    "ord_small_biz": (["Cafes, Corner Shops and B&Bs earn $8 more on Sunday", "Haggling needs 13, not 14"], "Extra Shifts pay 10% less."),
    "ord_commuter_pass": (["Once until the next vote, walk 1 square more or fewer than you rolled"], "The Tax Collector walks 1 square more."),
    "ord_work_life": (["Your first Overtime card each week gives no Burnout", "Every Rest card gives +1 Joy more"], "You can work 6 hours of Overtime at most."),
    "ord_night_school": (["Night Study costs no money", "Study cards cost 15% less"], "Food costs $5 more a week."),
    "ord_watch_charter": (["The neighbors stop the Bandit once for each player", "Security Gates give +1 Joy on Sunday"], "The Clown reaches the squares next to his."),
    "ord_fair_tax": (["The Tax Collector takes $300 at most", "The Weekly Draw prize is $30 higher"], "Selling shares costs 1% more, except in Finance."),
    "ord_street_fair": (["Ice cream costs $7", "The Postman brings $30 more", "Event squares give +1 Joy"], "The last Sunday of each act costs $15."),
}
ACTS = ("canvass_block", "town_hall_speech", "sponsor_civic_grant")
NAMES = {"canvass_block": "Knock on Doors", "town_hall_speech": "Give a Speech", "sponsor_civic_grant": "Pay for New Benches"}


def money(n):
    return RL.money(n)


def on():
    """The part, while a season with it is being played; else None."""
    import sys
    gp = sys.modules.get("grindline_play")
    r = getattr(gp, "R17", None) if gp is not None else None
    return r.get("council") if r is not None else None


def build(r):
    if "council" not in (getattr(r.gp, "EXPANSIONS", None) or {}):
        return None
    return Council(r)


class Ticket:
    """What grindline_expansions.start() makes when the box is ticked. The rules live in Council, which rules0717 builds."""

    def __init__(self, here=None, **kw):
        self.here = here


def _hours(n):
    return "no hours" if not n else f"{n} hour{'s' if n != 1 else ''}"


class Council:
    def __init__(self, r):
        self.r, self.gp = r, r.gp
        here = r.here or HERE
        self.cfg = json.load(open(os.path.join(here, "exp_council.json"), encoding="utf-8"))
        self.text = json.load(open(os.path.join(here, "exp_council_text_QUILL_v1.json"), encoding="utf-8"))
        self.entry = self.cfg["entry_rule"]
        self.family = bool(r.family)
        self.rng = random.Random(int(r.seed or 1) * 977 + 19)
        self.week = 1
        weeks = int((r.data.get("meta") or {}).get("max_weeks") or 24)
        self.endless = weeks > 60
        self.weeks = weeks
        by = self.cfg["election_weeks_by_mode"]
        self.step = int(by["endless_step"])
        self.votes_at = list({24: by["classic_24"], 36: by["standard_36"], 48: by["extended_48"]}.get(weeks) or
                             [max(2, round(weeks * k)) for k in (0.22, 0.47, 0.72)])
        self.pull = {}                       # seat -> 0 to 10
        self.ballot = {}                     # seat -> (law, Pull) in this vote
        self.law = None
        self.chair = None                    # the seat's name
        self.term = 0                        # how many votes were counted
        self.done = {}                       # seat -> the week of its last visit to City Hall
        self.used = set()
        self.last = {}                       # seat -> what Week Closed says
        self.bag = []
        self.pair = self._draw()
        self.history = []                    # (week, law, votes, chair)

    # ---------------------------------------------------------------- who and when
    @staticmethod
    def _sid(p):
        return getattr(p, "name", None) or str(id(p))

    def _live(self, p):
        return bool(getattr(p, "human", False)) and not self.r.auto and not (getattr(self.gp, "PLAY", None) or {}).get("auto")

    def who(self, p_or_name):
        p = p_or_name if not isinstance(p_or_name, str) else next((x for x in self._players() if self._sid(x) == p_or_name), None)
        if p is None:
            return str(p_or_name)
        if self._live(p) and self.gp.PLAY.get("table") is None:
            return "You"
        return self.gp._short_seat_name(p) if hasattr(self.gp, "_short_seat_name") else self._sid(p)

    def _players(self):
        return getattr(self, "seats", None) or []

    def vote_week(self, week=None):
        w = int(week or self.week)
        return w > 0 and w % self.step == 0 if self.endless else w in self.votes_at

    def next_vote(self, week=None):
        w = int(week or self.week)
        if self.endless:
            return w if w % self.step == 0 else (w // self.step + 1) * self.step
        return next((x for x in self.votes_at if x >= w), None)

    def pull_of(self, p):
        return int(self.pull.get(self._sid(p), 0))

    def add_pull(self, p, n):
        s, was = self._sid(p), self.pull_of(p)
        self.pull[s] = max(int(self.entry["civic_pull_min"]), min(int(self.entry["civic_pull_max"]), was + int(n)))
        return self.pull[s] - was

    def _draw(self):
        """Two laws nobody has voted on yet. When all eight were on a ballot, they start again, without the one in force."""
        if len(self.bag) < 2:
            self.bag = [k for k in self.cfg["ordinances"] if k != self.law]
            self.rng.shuffle(self.bag)
        return [self.bag.pop(), self.bag.pop()]

    def title(self, law=None):
        return self.cfg["ordinances"][law or self.law]["title"] if (law or self.law) else ""

    def art(self, law=None):
        return str((self.cfg["ordinances"].get(law or self.law) or {}).get("icon", "expansion_council.png"))[:-4]

    def words(self, law, cost=True):
        good, bad = WORDS[law]
        if not bad.startswith("Extra Shifts"):               # that is the name of a thing
            bad = bad[0].lower() + bad[1:]
        return ". ".join(good) + "." + (f" But: {bad}" if cost and not self.family else "")

    # ---------------------------------------------------------------- the laws' numbers, asked for by the rules
    def _b(self, law, name, other=0):
        """A number of what the law gives, or `other` while it isn't the law."""
        return self.cfg["ordinances"][law]["benefit"].get(name, other) if self.law == law else other

    def _t(self, law, name, other=0):
        """A number of what the law takes: nothing at the Family Table."""
        return self.cfg["ordinances"][law]["tradeoff"].get(name, other) if self.law == law and not self.family else other

    def _once(self, what, p):
        return (what, self._sid(p), self.term) not in self.used

    def _use(self, what, p):
        self.used.add((what, self._sid(p), self.term))

    def addon_upkeep(self, aid, up, storefront=False):
        """An add-on's weekly upkeep, in dollars before inflation."""
        mult = self._b("ord_green_rebate", "addon_upkeep_mult_by_id", {}) or {}
        return float(up) * float(mult.get(aid, 1.0)) + (float(self._t("ord_green_rebate", "storefront_upkeep_add")) if storefront else 0.0)

    def maintenance_joy(self):
        return int(self._b("ord_green_rebate", "hands_on_maintenance_extra_joy"))

    def footfall(self, aid):
        return float(self._b("ord_small_biz", "sunday_footfall_amount")) if aid in (self._b("ord_small_biz", "sunday_footfall_add_ids", ()) or ()) else 0.0

    def haggle(self):
        return int(self._b("ord_small_biz", "shop_haggle_dc_delta"))

    def extra_shift(self):
        return float(self._t("ord_small_biz", "extra_shift_pay_mult", 1.0))

    def tax_step(self):
        return int(self._t("ord_commuter_pass", "tax_collector_step_delta"))

    def free_overtime_cards(self):
        return 1 if self._b("ord_work_life", "first_overtime_card_zero_burnout", False) else 0

    def rest_joy(self):
        return int(self._b("ord_work_life", "rest_card_joy_add"))

    def overtime_cap(self):
        """The most Overtime hours in a week, or None."""
        return self._t("ord_work_life", "overtime_hours_cap_override", None)

    def night_study(self, cost):
        return int(self._b("ord_night_school", "night_study_cash_cost_override", cost))

    def tuition(self, cost):
        return int(round(cost * float(self._b("ord_night_school", "study_tuition_mult", 1.0))))

    def food(self):
        return int(self._t("ord_night_school", "weekly_food_levy_add"))

    def gate_joy(self):
        return int(self._b("ord_watch_charter", "security_gate_sunday_joy"))

    def clown_reach(self):
        return int(self._t("ord_watch_charter", "clown_swap_radius_delta"))

    def bandit_stopped(self, p):
        """Once for each player while the Watch Charter is the law. The line the window says, or None."""
        if not self._b("ord_watch_charter", "bandit_citywide_block_uses_per_seat") or not self._once("bandit", p):
            return None
        self._use("bandit", p)
        return "The Neighborhood Watch is out tonight. Six flashlights turn his way, and he remembers he is late for something."

    def tax_cap(self, cap):
        return min(float(cap), float(self._b("ord_fair_tax", "tax_collector_cap_override", cap)))

    def pot(self):
        return int(self._b("ord_fair_tax", "weekly_draw_base_pot_add"))

    def sell_fee(self):
        """What a sale of shares costs more, as a part of the sum."""
        return float(self._t("ord_fair_tax", "ctse_sell_fee_pct", 0.0))

    def ice_cream(self, fee):
        return min(int(fee), int(self._b("ord_street_fair", "ice_cream_fee_override", fee)))

    def postman(self):
        return int(self._b("ord_street_fair", "postman_cash_add"))

    def errand_free(self, p):
        """The Chair runs one errand a week from home without spending the hour."""
        return bool(self.chair) and self.chair == self._sid(p)

    def hours(self, p):
        """A rival that goes from door to door this week has those hours less."""
        return -int(self.cfg["actions"]["canvass_block"]["hours"]) if not self._live(p) and self._rival_out(p) else 0

    def nudge(self, p, spin, step, names):
        """The Transit Act: the roll is known; once until the next vote you may walk 1 square more or fewer."""
        if not self._b("ord_commuter_pass", "move_nudge_per_act") or not self._live(p) or not self._once("nudge", p):
            return spin
        picks = [n for n in (spin, spin - 1, spin + 1) if n >= 1]
        opts = [self._opt("" if n == spin else str(n), (f"Walk {n} to {names[step(p.pos, n)]}" + (", and keep the pass" if n == spin else "")), square=int(step(p.pos, n)), steps=n) for n in picks]
        a = self._ask({"id": "council_nudge", "title": f"You rolled {spin}", "input_mode": "buttons", "picture": "ord_commuter_pass", "options": opts,
                       "subtitle": "The Transit Act gives you a pass: once until the next vote, walk 1 square more or fewer."}, " Walk how far? ")
        n = int(a) if a.isdigit() and int(a) in picks else spin
        if n != spin:
            self._use("nudge", p)
        return n

    # ---------------------------------------------------------------- the week
    def _say(self, p, title, lines, art=""):
        lines = [x if x.endswith((".", "!", "?")) else x + "." for x in (str(q).strip() for q in lines) if x]
        self.gp.tell(p, title, lines, menu_id="notice_r2", own_lines=True, extra={"picture": art} if art else None)

    def start_season(self, players, prices):
        self.seats = list(players)

    def week_open(self, week, players):
        self.week, self.seats = int(week), list(players)
        me = (getattr(self.gp, "PLAY", None) or {}).get("me")
        me = me if me is not None and self._live(me) else None
        if self.week > 1 and self.vote_week(self.week - 1):
            self._count(me)
        if me is None:
            return
        if self.week == 1:
            w = self.next_vote()
            self._say(me, "The Crosstown Council", [f"In week {w} the city votes on a new law: {self.title(self.pair[0])} or {self.title(self.pair[1])}.",
                                                    "You vote with Pull, and you get Pull at City Hall. You find City Hall in the Market."], "expansion_council")
        elif self.vote_week():
            self._say(me, "The city votes this week", [f"{self.title(self.pair[0])} or {self.title(self.pair[1])}?", "Open City Hall in the Market. There you read what each law does, and vote. You have until Sunday."], "badge_vote_open")

    def _rival_out(self, p):
        """Does this rival knock on doors this week? The same answer every time it is asked."""
        if getattr(p, "bankrupt", False) or self.pull_of(p) >= int(self.entry["civic_pull_max"]) or self.next_vote() is None:
            return False
        return random.Random(f"{self.r.seed}:{self._sid(p)}:{self.week}:doors").random() < 0.28

    def leaning(self, p):
        """The law of the two a rival votes for, or None when it cares for neither."""
        likes = self.cfg["bot_voting_preferences"].get(self._sid(p))
        if likes is None:
            likes = next((v for k, v in self.cfg["bot_voting_preferences"].items() if k.split()[0] == self._sid(p).split()[0]), None)
        if likes is None:                        # somebody the design doesn't know: always the same coin
            return random.Random(f"{self.r.seed}:{self._sid(p)}:{self.term}:leans").choice(self.pair)
        return next((k for k in likes if k in self.pair), None)

    def land(self, p, pos, ctx):
        if int(pos) == HALL:
            got = self.add_pull(p, int(self.entry["landing_on_city_hall_bonus_pull"]))
            if got and self._live(p):
                self.last[self._sid(p)] = f"City Hall: +{got} Pull for stopping by"
                self.r.say(f"  City Hall: +{got} Pull. You have {self.pull_of(p)} of {self.entry['civic_pull_max']}.")
                self.gp.record_event(p, {"type": "event", "kind": "council", "caption": f"{self.who(p)} stopped by at City Hall: +{got} Pull."})
        j = int(self._b("ord_street_fair", "crossover_event_joy_add"))
        if j and (self.r.data["board_spaces"][int(pos)] or {}).get("kind") == "event":
            self._points(p, joy=j)
            if self._live(p):
                self.gp.record_event(p, {"type": "event", "kind": "council", "caption": f"Street Fair at {self.r.data['board_spaces'][int(pos)]['name']}: +{j} Joy."})
        return 0

    def card_played(self, p, act, card, week):
        if act == "rest" and self.rest_joy():
            self._points(p, joy=self.rest_joy())

    def sunday(self, p, week, ctx):
        if getattr(p, "bankrupt", False):
            return
        if self._live(p):
            if self.vote_week() and self._sid(p) not in self.ballot and self.pull_of(p) > 0:
                self._vote(p, sunday=True)
        else:
            if self._rival_out(p):
                a = self.cfg["actions"]["canvass_block"]
                self.add_pull(p, a["civic_pull"])
                self._points(p, joy=int(a["joy"]))
            if self.vote_week():
                law, n = self.leaning(p), min(int(self.entry["max_pull_per_ballot"]), self.pull_of(p))
                if law and n:
                    self._cast(p, law, n)
        if self.chair == self._sid(p):
            self._points(p, clout=int(self.cfg["chair_perk"]["sunday_clout_add"]))
        up = int(self._t("ord_street_fair", "act_end_sunday_upkeep_add"))
        if up and self.week % max(1, 9 if self.endless else self.weeks // 4) == 0:
            self._street_bill(p, up)

    def _street_bill(self, p, up):
        p.cash -= up
        if self._live(p):
            self.last[self._sid(p)] = f"Street Fair: {money(up)} to sweep up after the act"

    def sunday_lines(self, p):
        out = [self.last.pop(self._sid(p))] if self._sid(p) in self.last else []
        if self.chair == self._sid(p):
            out.append("The Chair's sash: +1 Clout")
        return out

    # ---------------------------------------------------------------- the vote
    def _cast(self, p, law, n):
        n = max(0, min(int(n), self.pull_of(p), int(self.entry["max_pull_per_ballot"])))
        self.add_pull(p, -n)
        self.ballot[self._sid(p)] = (law, n)

    def _count(self, me):
        """Monday after the vote: the law, the Chair, and one window that says both."""
        a, b = self.pair
        sums = {k: sum(n for l, n in self.ballot.values() if l == k) for k in self.pair}
        town = None
        if sums[a] == sums[b]:                   # nobody voted, or it is a draw: the town decides with one die
            town = self.rng.randint(1, 6)
            win = a if town <= 3 else b
        else:
            win = max(self.pair, key=lambda k: sums[k])
        lose = b if win == a else a
        top = [(n, s) for s, (l, n) in self.ballot.items() if l == win and n > 0]
        chair = None
        if top:
            best = max(n for n, _ in top)
            names = {self._sid(p): p for p in self._players()}
            data, pr, dd = self.r.data, self.gp.PLAY.get("prices") or {}, self.gp.PLAY.get("deeds_by_id") or {}

            def rank(s):
                p = names.get(s)
                return ((p.meters(data, pr, dd)["clout"], bool(getattr(p, "human", False))) if p is not None else (-1, False))
            chair = max((s for n, s in top if n == best), key=rank)
        self.law, self.chair = win, chair
        self.term += 1
        total = sum(sums.values())
        self.history.append((self.week - 1, win, dict(self.ballot), chair))
        lines = [self.words(win)]
        if town is not None:
            lines.append("Nobody put any Pull on it, so the town decided." if not total else f"The vote was {sums[a]} to {sums[b]}, a draw, so the town decided.")
        else:
            lines.append(f"The vote was {sums[win]} to {sums[lose]}.")
        w = self.who(chair) if chair else ""
        if w == "You":
            lines.append("You gave the most, so you wear the Chair's sash: 1 free errand to a shop each week, and +1 Clout every Sunday.")
        elif chair:
            lines.append(f"{w} gave the most and wears the Chair's sash.")
        news = getattr(self.gp, "NEWS", None)
        if isinstance(getattr(news, "ticker", None), list):
            news.ticker.append(str(self.text["ordinances"][win]["roz_winner_ticker"]))
        fam = self.cfg["family_table"]
        if self.family and total >= int(fam["coop_pull_goal"]):
            for p in self._players():
                if not getattr(p, "bankrupt", False):
                    self._grant(p, fam)
            lines.append(f"Together you put in {total} Pull, so City Hall gives everybody {money(fam['coop_grant_cash'])} and +{fam['coop_grant_joy']} Joy.")
        self.ballot = {}
        self.pair = self._draw()
        n = self.next_vote()
        if n is not None:
            lines.append(f"The next vote is in week {n}.")
        for p in self._players()[:1]:
            self.gp.record_event(p, {"type": "event", "kind": "council", "law": win, "caption": f"City Hall: {self.title(win)} is the law."})
        if me is not None:
            self._say(me, f"{self.title(win)} is the law", lines, self.art(win))

    def _grant(self, p, fam):
        p.cash += int(fam["coop_grant_cash"])
        self._points(p, joy=int(fam["coop_grant_joy"]))

    def _sides(self):
        """The two laws, and who is for which: "Right to Unplug (Tanner, Devon) or Small-Holder Tax Cap (Sloane)"."""
        fans = {k: [self.who(p) for p in self._players() if not self._live(p) and not getattr(p, "bankrupt", False) and self.leaning(p) == k] for k in self.pair}
        return " or ".join(self.title(k) + (f" ({', '.join(fans[k])})" if fans[k] else "") for k in self.pair)

    def _lean_words(self):
        """Who is for which law, and with how much Pull: what you need to know before you vote."""
        out = []
        for k in self.pair:
            f = [p for p in self._players() if not self._live(p) and not getattr(p, "bankrupt", False) and self.leaning(p) == k]
            if f:
                out.append(f"For {self.title(k)}: " + ", ".join(f"{self.who(p)} with {self.pull_of(p) + (self.ballot.get(self._sid(p)) or (None, 0))[1]}" for p in f) + ".")        # with what they put in this week
        return " ".join(out)

    def _read(self, p):
        """The law in force and the two of the next vote, each with its picture. Only to read."""
        ks = ([self.law] if self.law else []) + (list(self.pair) if self.next_vote() is not None else [])
        opts = [self._opt(str(i), self.title(k), button_label=f"{self.title(k)}{' (the law now)' if k == self.law else ''}: {self.words(k)}", picture=self.art(k)) for i, k in enumerate(ks, 1)]
        self._ask({"id": "council_laws", "title": "The laws", "picture": "badge_vote_open", "subtitle": (f"In week {self.next_vote()} the city votes on two of these." if self.next_vote() is not None else "This law stays until the season ends."),
                   "input_mode": "buttons", "options": opts + [self._opt("", "Back to City Hall", category="leave")]}, " (Enter) ")

    def _vote(self, p, sunday=False):
        have = min(int(self.entry["max_pull_per_ballot"]), self.pull_of(p))
        opts = [self._opt(str(i), self.title(k), button_label=f"{self.title(k)}: {self.words(k)}", picture=self.art(k)) for i, k in enumerate(self.pair, 1)]
        opts.append(self._opt("", "Don't vote this time" if sunday else "Vote later this week", category="leave"))
        sub = f"You have {self.pull_of(p)} Pull and may put up to {self.entry['max_pull_per_ballot']} on one law. The rivals hold Pull too. " + self._lean_words()
        a = self._ask({"id": "council_ballot", "title": "Last chance to vote" if sunday else "Your vote", "picture": "badge_vote_open", "subtitle": sub.strip(), "input_mode": "buttons", "options": opts}, " Which law? ")
        if a not in ("1", "2"):
            if sunday:
                self.ballot[self._sid(p)] = (None, 0)
            return False
        law, n = self.pair[int(a) - 1], have
        if have > 1:
            opts = [self._opt(str(k), f"{k} Pull" + (" (all you may use)" if k == have else "")) for k in range(have, 0, -1)]
            b = self._ask({"id": "council_pull", "title": self.title(law), "picture": self.art(law), "input_mode": "buttons", "options": opts,
                           "subtitle": f"How much Pull do you put on it? You have {self.pull_of(p)}. What you keep counts in the next vote, and most Pull on the winner earns the Chair's sash."}, " How much Pull? ")
            n = int(b) if b.isdigit() and 1 <= int(b) <= have else have
        self._cast(p, law, n)
        self.last[self._sid(p)] = f"You voted for {self.title(law)} with {n} Pull"
        self.r.say(f"  You put {n} Pull on {self.title(law)}. The votes are counted on Monday.")
        self.gp.record_event(p, {"type": "event", "kind": "council", "caption": f"{self.who(p)} voted at City Hall."})
        return True

    # ---------------------------------------------------------------- City Hall, in the Market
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

    def way(self, p):
        """The hour it takes to get to City Hall, or 0 when you stand there."""
        return int(self.entry["cost_hours_at_hall"] if int(getattr(p, "pos", -1)) == HALL else self.entry["cost_hours_remote"])

    def fee(self, act):
        c = self.cfg["actions"][act]
        pr = getattr(self.gp, "PROPERTY", None)
        return int(round(int(c["cash_cost"]) * (pr.infl() if self.endless and c.get("endless_inflation_applies") and pr is not None and hasattr(pr, "infl") else 1.0)))

    def gives(self, act, p=None):
        c = self.cfg["actions"][act]
        if act == "town_hall_speech":
            w, l = c["on_pass"], c["on_fail"]
            odds = 5 * max(0, min(20, 21 - (int(c["dc"]) - (self._clout(p) // 10 if p is not None else 0))))
            return f"{odds}% chance of +{w['civic_pull']} Pull and +{w['clout']} Clout, or else +{l['civic_pull']} Pull and +{l['standing']} Clout."
        return f"+{c['civic_pull']} Pull and +{c['joy']} Joy." + (f" {money(c['weekly_draw_pot_add'])} goes into the Weekly Draw." if c.get("weekly_draw_pot_add") else "")

    def block(self, p, act, ctx):
        c, h = self.cfg["actions"][act], self.way(p) + int(self.cfg["actions"][act]["hours"])
        if self.done.get(self._sid(p)) == self.week:
            return "Once a week"
        if self.pull_of(p) >= int(self.entry["civic_pull_max"]):
            return "You have all the Pull you can hold"
        if act == "town_hall_speech" and self._clout(p) < int(c["min_clout"]):
            return f"Needs {c['min_clout']} Clout"
        rem = int((ctx or {}).get("rem" if c.get("allow_overtime") else "rem_regular", 99))
        if rem < h:
            return f"Needs {_hours(h)}"
        if self.fee(act) and p.cash < self.fee(act):
            return f"You need {money(self.fee(act))}"
        return None

    def _clout(self, p):
        g = self.gp.PLAY
        return int(p.meters(self.r.data, g.get("prices") or {}, g.get("deeds_by_id") or {})["clout"])

    def status(self, p):
        """One short line for the Market tile."""
        w = self.next_vote()
        if self.vote_week() and self._sid(p) not in self.ballot and self.pull_of(p):
            return "vote this week"
        return f"{self.pull_of(p)} Pull" + (f", vote in week {w}" if w is not None and w != self.week else "")

    def desk_options(self, p, ctx=None):
        if not getattr(p, "human", False):
            return []
        return [{"key": "council", "letter": "c", "label": "The Council", "hours": 0, "disabled": False, "reason": None, "note": self.status(p)}]

    def desk(self, p, kind, ctx):
        if kind != "council":
            return None
        ctx, spent = dict(ctx or {}), 0
        while True:
            w, way, opts = self.next_vote(), self.way(p), []
            voted = self.ballot.get(self._sid(p))
            if self.vote_week():
                why = "You voted" if voted else ("You have no Pull yet" if not self.pull_of(p) else None)
                opts.append(self._opt("v", "Vote", button_label=f"Vote: {self.title(self.pair[0])} or {self.title(self.pair[1])}. Free, until Sunday", disabled=bool(why), disabled_reason=why))
            for n, act in enumerate(ACTS, 1):
                why, fee = self.block(p, act, ctx) if w is not None else "The last vote is over", self.fee(act)
                h = way + int(self.cfg["actions"][act]["hours"])
                cost = _hours(h) + (f" ({way} to get there)" if way else "") + (f", {money(fee)}" if fee else "")
                opts.append(self._opt(str(n), NAMES[act], button_label=f"{NAMES[act]}: {cost}. {self.gives(act, p)}", cost=cost, effect=self.gives(act, p), disabled=bool(why), disabled_reason=why))
            if (w is not None and not self.vote_week()) or (w is None and self.law):
                opts.append(self._opt("i", "The laws", button_label="What the laws do", category="action"))
            opts.append(self._opt("", "Back to my week", category="leave"))
            sub = f"You have {self.pull_of(p)} of {self.entry['civic_pull_max']} Pull. "
            if self.law:
                sub += f"The law now is {self.title()}. "
            if self.chair:
                c = self.who(self.chair)
                sub += f"{c} wear{'' if c == 'You' else 's'} the Chair's sash. "
            if w is not None:
                sub += ("The city votes this week: " if self.vote_week() else f"Vote in week {w}: ") + self._sides() + "."
            a = self._ask({"id": "council", "title": "City Hall", "picture": self.art() if self.law else "expansion_council_tall", "subtitle": sub.strip(), "input_mode": "buttons", "options": opts}, " At City Hall? ")
            o = next((x for x in opts if x["key"] == a and a), None)
            if o is None or o["disabled"]:
                return spent
            if a == "v":
                self._vote(p)
                continue
            if a == "i":
                self._read(p)
                continue
            act = ACTS[int(a) - 1]
            h = self._do(p, act, way)
            return spent + h

    def _do(self, p, act, way):
        c = self.cfg["actions"][act]
        self.done[self._sid(p)] = self.week
        p.cash -= self.fee(act)
        if act == "town_hall_speech":
            add, dc = self._clout(p) // 10, int(c["dc"])
            text = f"Roll your d20. You add +{add} for Clout: {dc} or more and the benches cheer."
            helps = {"parts": [(f"Clout {self._clout(p)}", add)] if add else [], "target": dc, "die": 20, "passes": max(0, min(20, 21 - (dc - add))), "note": "+3 Pull and +2 Clout. Less than that still gives +1 of each."}
            d = self.gp.own_roll(p, self.rng, 20, NAMES[act], text, helps=helps) if hasattr(self.gp, "own_roll") else self.rng.randint(1, 20)
            win = d + add >= dc
            r = c["on_pass" if win else "on_fail"]
            pull, clout, joy = r["civic_pull"], int(r.get("clout", 0)) + int(r.get("standing", 0)), 0
            head = f"You rolled {d} + {add} = {d + add}. " + ("The old wooden benches nod along." if win else "The microphone squeaks twice, and people clap for the effort.")
        else:
            pull, clout, joy = c["civic_pull"], 0, int(c["joy"])
            head = "Friendly talk on every porch down the block." if act == "canvass_block" else "Fresh benches on the corner, with room for everybody."
        got = self.add_pull(p, pull)
        said = [f"+{got} Pull"] + self._points(p, joy=joy, clout=clout)
        lines = [head, ", ".join(said) + f". You have {self.pull_of(p)} of {self.entry['civic_pull_max']} Pull."]
        lot = getattr(self.gp, "LOTTERY", None)
        if c.get("weekly_draw_pot_add") and lot is not None:
            lot.pot += int(c["weekly_draw_pot_add"])
            lines.append(f"{money(c['weekly_draw_pot_add'])} goes into Monday's Weekly Draw.")
        self.gp.record_event(p, {"type": "event", "kind": "council", "act": act, "caption": f"{self.who(p)} went to City Hall: {NAMES[act]}."})
        self.last[self._sid(p)] = f"City Hall: +{got} Pull"
        if self._live(p):
            self._say(p, NAMES[act], lines, "badge_council_chair" if act == "town_hall_speech" else "expansion_council")
        return way + int(c["hours"])

    def _points(self, p, joy=0, clout=0):
        """Points keep the rules of an event: they stop at the ceiling, and what does not fit is paid. Returns the words."""
        rl = RL.on()
        said = [f"+{n} {w}" for n, w in ((joy, "Joy"), (clout, "Clout")) if n]
        before = p.cash
        if rl is None or not rl.give(p, joy=joy, clout=clout):
            p.bonus_joy = min(25, p.bonus_joy + joy)
            p.standing = min(30, p.standing + clout)
        over = int(round(p.cash - before))
        if over > 0:
            said.append(f"{money(over)} for what didn't fit")
        return said

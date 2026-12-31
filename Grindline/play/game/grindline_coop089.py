"""GRINDLINE 0.8.9: Expansion 4, the Crosstown Co-Op (GEM-274 design, GEM-276 numbers, GEM-277 words). A part of R17, only when
it is ticked.

Four shops belong to the neighbors. You buy a share, and the shop pays you every Sunday. With two shares in the same shop you are a
partner, and the shop does you a favor of its own. Once a week you can buy a share, carry crates or run a stand.
Numbers are in exp_coop.json, the news lines in exp_coop_text_QUILL_v1.json, the short words here.
It rolls no dice of the game's own, so a season without it plays as before.
Ways it reads the design where that leaves room (for Gandor):
  a share counts in your net worth at what you would get back for it: half its price;
  "+$6 for an improved lot in the district" is once for each partner shop, not once for each lot;
  the third crate pays on the Sunday it comes in, and the shelf starts again at 0;
  "+1 Joy on Market visits" is the first shop you go into each week;
  the Midtown +1 is on every interview (there is one a week) and on the first haggle of the week;
  the Bandit takes a crate from a shop of yours along with your card, unless you have insurance;
  shares are sold for you, half price back, before a lot is sold or a rent is missed;
  a rival buys a share with money to spare about every third week, and carries crates now and then: the same hours as you.
"""
import json
import os
import random

import grindline_rulings0717 as RL

HERE = os.path.dirname(os.path.abspath(__file__))
BODEGA = 6
SHOPS = ("coop_southside_roasters", "coop_northgate_tools", "coop_midtown_press", "coop_harborline_market")
SHORT = {"coop_southside_roasters": "Southside Roasters", "coop_northgate_tools": "Northgate Tool Library",
         "coop_midtown_press": "Midtown Print & Press", "coop_harborline_market": "Harborline Fresh Market"}
PERK = {"coop_southside_roasters": "your first Rest card each week clears 1 more Burnout",
        "coop_northgate_tools": "Hands-On Maintenance takes you 1 hour",
        "coop_midtown_press": "+1 on interviews, and on your first haggle each week",
        "coop_harborline_market": "food costs $10 less, and your first shop each week gives +1 Joy"}
ACTS = ("buy_share", "supply_run", "host_popup")
NAMES = {"buy_share": "Buy a Share", "supply_run": "Carry Crates", "host_popup": "Run a Stand"}
PICS = {"buy_share": "coop_buy_share", "supply_run": "coop_supply_run", "host_popup": "coop_popup_stand"}
RIVAL_KEEPS = 450                 # what a rival wants left in its pocket after a share


def money(n):
    return RL.money(n)


def on():
    """The part, while a season with it is being played; else None."""
    import sys
    gp = sys.modules.get("grindline_play")
    r = getattr(gp, "R17", None) if gp is not None else None
    return r.get("coop") if r is not None else None


def build(r):
    if "coop" not in (getattr(r.gp, "EXPANSIONS", None) or {}):
        return None
    return Coop(r)


class Ticket:
    """What grindline_expansions.start() makes when the box is ticked. The rules live in Coop, which rules0717 builds."""

    def __init__(self, here=None, **kw):
        self.here = here

    def sunday_dividends(self, players):
        """The first plug-in paid here. Coop.week_close does it now."""


def _hours(n):
    return "no hours" if not n else f"{n} hour{'s' if n != 1 else ''}"


def _shares(n):
    return f"{n} share{'s' if n != 1 else ''}"


class Coop:
    def __init__(self, r):
        self.r, self.gp = r, r.gp
        here = r.here or HERE
        self.cfg = json.load(open(os.path.join(here, "exp_coop.json"), encoding="utf-8"))
        self.text = json.load(open(os.path.join(here, "exp_coop_text_QUILL_v1.json"), encoding="utf-8"))
        self.entry, self.rule = self.cfg["entry_rule"], self.cfg["share_rules"]
        self.family = bool(r.family)
        self.week = 1
        self.weeks = int((r.data.get("meta") or {}).get("max_weeks") or 24)
        self.endless = self.weeks > 60
        self.own = {}                        # seat -> {shop: 1 or 2}
        self.stock = {k: 0 for k in SHOPS}
        self.done = {}                       # seat -> the week of its last action
        self.plan = {}                       # rival -> (week, what, shop, hours)
        self.used = set()                    # (what, seat, week)
        self.pull_act = {}                   # seat -> the act a new partnership last gave Pull in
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

    def _players(self):
        return getattr(self, "seats", None) or []

    def shop(self, k):
        return self.cfg["guilds"][k]

    def shares(self, p, k=None):
        mine = self.own.get(self._sid(p)) or {}
        return int(mine.get(k, 0)) if k else sum(mine.values())

    def partner(self, p, k):
        return self.shares(p, k) >= int(self.rule["partner_rank_shares"])

    def members(self, k):
        return [p for p in self._players() if self.shares(p, k) and not getattr(p, "bankrupt", False)]

    def thriving(self, k):
        return len(self.members(k)) >= int(self.rule["thriving_min_seats"])

    def price(self, k):
        return int(round(int(self.shop(k)["share_cost"]) * (float(self.cfg["family_table"]["share_cost_mult"]) if self.family else 1.0)))

    def back(self, k):
        return int(round(self.price(k) * float(self.rule["liquidation_refund_pct"])))

    def mult(self):
        """Endless seasons: dividends grow with the prices, up to a quarter more."""
        pr = getattr(self.gp, "PROPERTY", None)
        i = float(pr.infl()) if self.endless and pr is not None and hasattr(pr, "infl") else 1.0
        return max(1.0, min(float(self.rule["endless_dividend_mult_cap"]), i))

    def pays(self, k, n=1):
        return int(round(int(self.shop(k)["sunday_dividend_per_share"]) * n * self.mult()))

    def popup_fee(self):
        return int(self.cfg["family_table"]["popup_cash_cost"]) if self.family else int(self.cfg["actions"]["host_popup"]["cash_cost"])

    def net_worth(self, p):
        return float(sum(self.back(k) * n for k, n in (self.own.get(self._sid(p)) or {}).items()))

    def _once(self, what, p):
        k = (what, self._sid(p), self.week)
        if k in self.used:
            return False
        self.used.add(k)
        return True

    # ---------------------------------------------------------------- what a partner gets, asked for by the rules
    def rest_clear(self, p):
        """Southside Roasters: the first Rest card of the week clears one more."""
        k = "coop_southside_roasters"
        return int(self.shop(k)["partner_perk"]["first_rest_extra_burnout_clear"]) if self.partner(p, k) and self._once("rest", p) else 0

    def maintain_hours(self, p, h):
        k = "coop_northgate_tools"
        return min(int(h), int(self.shop(k)["partner_perk"]["hands_on_maintenance_hours_override"])) if self.partner(p, k) else h

    def interview(self, p):
        k = "coop_midtown_press"
        return int(self.shop(k)["partner_perk"]["interview_and_haggle_bonus"]) if self.partner(p, k) else 0

    def haggle(self, p, spend=False):
        k = "coop_midtown_press"
        if not self.partner(p, k) or ("haggle", self._sid(p), self.week) in self.used:
            return 0
        if spend:
            self._once("haggle", p)
        return int(self.shop(k)["partner_perk"]["interview_and_haggle_bonus"])

    def food(self, p, cost):
        k = "coop_harborline_market"
        return max(0, cost - int(self.shop(k)["partner_perk"]["sunday_food_discount"])) if self.partner(p, k) else cost

    def shop_joy(self, p):
        """Harborline Fresh Market: +1 Joy in the first shop of the week."""
        k = "coop_harborline_market"
        if self.partner(p, k) and self._once("shop", p):
            self._points(p, joy=int(self.shop(k)["partner_perk"]["market_visit_joy_add"]))
            if self._live(p):
                self.r.say("  They know you at Harborline Fresh Market. An apple on the house: +1 Joy.")

    def postman(self, p):
        """The Postman has a check for every partner: (dollars, the line he says)."""
        k = next((k for k in SHOPS if self.partner(p, k)), None)
        if k is None:
            return 0, ""
        n = int(self.cfg["traveller_interlocks"]["postman_partner_bonus_cash"])
        return n, f"There is a check from {SHORT[k]} too, because you are a partner: +{money(n)}."

    def bandit(self, p, insured):
        """He takes a crate from a shop of yours along with your card, unless you are insured. The line, or ""."""
        mine = [k for k in SHOPS if self.shares(p, k) and self.stock[k] > 0]
        if not mine:
            return ""
        if insured:
            return "He looks at the Co-Op crates too, but your insurance has a lock on them."
        k = max(mine, key=lambda x: self.stock[x])
        self.stock[k] -= 1
        return f"He carries off a crate from {SHORT[k]} too. Insurance would have kept it safe."

    def cover(self, p, need):
        """Shares are sold back before a lot is sold or a rent is missed. Only when that is enough, unless `need` is None."""
        mine = [(self.back(k), k) for k, n in (self.own.get(self._sid(p)) or {}).items() for _ in range(n)]
        if not mine or need <= 0:
            return 0
        got = 0
        for b, k in sorted(mine):
            if got >= need:
                break
            self._take_share(p, k)
            got += b
        p.cash += got
        if self._live(p):
            self.last.setdefault(self._sid(p), []).append(f"The Co-Op bought shares back to help with a bill: +{money(got)}")
        self.gp.record_event(p, {"type": "event", "kind": "coop", "caption": f"{self.who(p)} sold Co-Op shares back for {money(got)} to pay a bill."})
        return got

    def can_cover(self, p, need):
        return self.net_worth(p) >= need > 0

    def _take_share(self, p, k):
        mine = self.own.get(self._sid(p)) or {}
        mine[k] = mine.get(k, 0) - 1
        if mine[k] <= 0:
            mine.pop(k, None)

    # ---------------------------------------------------------------- the week
    def _say(self, p, title, lines, art=""):
        lines = [x if x.endswith((".", "!", "?")) else x + "." for x in (str(q).strip() for q in lines) if x]
        self.gp.tell(p, title, lines, menu_id="notice_r2", own_lines=True, extra={"picture": art} if art else None)

    def start_season(self, players, prices):
        self.seats = list(players)

    def week_open(self, week, players):
        self.week, self.seats = int(week), list(players)
        self.used = {u for u in self.used if u[2] >= self.week}
        me = (getattr(self.gp, "PLAY", None) or {}).get("me")
        if self.week == 1 and me is not None and self._live(me):
            self._say(me, "The Crosstown Co-Op", ["Four shops in town belong to the neighbors. Buy a share, and the shop pays you every Sunday.",
                                                  "Buy a second share in the same shop and you are a partner. Then the shop does you a favor too.", "You find the Co-Op in the Market."], "expansion_coop")

    def _likes(self, p):
        """The shops a rival cares for, its favorite first."""
        by = self.cfg["bot_guild_preferences"]
        got = by.get(self._sid(p)) or next((v for k, v in by.items() if k.split()[0] == self._sid(p).split()[0]), None)
        if got is None:                          # somebody the design doesn't know: always the same two
            got = random.Random(f"{self.r.seed}:{self._sid(p)}:coop").sample(SHOPS, 2)
        return list(got)

    def hours(self, p):
        """What a rival does at the Co-Op this week. Its hours are gone from the start of its week; the rest happens on Sunday."""
        if self._live(p) or getattr(p, "bankrupt", False):
            return 0
        s, dice = self._sid(p), random.Random(f"{self.r.seed}:{self._sid(p)}:{self.week}:coop")
        if (self.plan.get(s) or (0,))[0] != self.week:
            self.plan[s] = (self.week, None, None, 0)
            go, way = dice.random(), self.way(p)
            want = next((k for k in self._likes(p) if self.shares(p, k) < int(self.rule["max_shares_per_guild"])), None)
            mine = [k for k in SHOPS if self.shares(p, k)]
            if want and self.shares(p) < int(self.rule["max_shares_total"]) and p.cash >= self.price(want) + RIVAL_KEEPS and go < 0.35:
                self.plan[s] = (self.week, "buy_share", want, way + int(self.cfg["actions"]["buy_share"]["hours"]))
            elif mine and go < 0.25:
                self.plan[s] = (self.week, "supply_run", max(mine, key=lambda k: self.stock[k]), way + int(self.cfg["actions"]["supply_run"]["hours"]))
        return -self.plan[s][3]

    def sunday(self, p, week, ctx):
        """A rival does what it set out to do on Monday."""
        w, act, k, h = self.plan.get(self._sid(p)) or (0, None, None, 0)
        if self._live(p) or act is None or w != self.week or getattr(p, "bankrupt", False):
            return
        if act == "buy_share" and p.cash >= self.price(k):
            self._buy(p, k)
        elif act == "supply_run":
            self._run(p, k)

    def week_close(self, week, players):
        """Sunday evening, when everybody is done: each shop pays its members."""
        full = [k for k in SHOPS if self.stock[k] >= int(self.rule["supply_stock_bonus_threshold"])]
        icy = self._ice_cream_at("Harborline")
        for p in players:
            if getattr(p, "bankrupt", False) or not self.shares(p):
                continue
            base, parts = 0, {}
            for k in SHOPS:
                n = self.shares(p, k)
                if not n:
                    continue
                base += self.pays(k, n)
                for yes, sum_, words in (
                        (k in full, self.rule["supply_stock_bonus_dividend"], "for the third crate"),
                        (self.thriving(k), self.rule["thriving_bonus_dividend"], "for owning together"),
                        (self.partner(p, k) and self._lot_in(p, self.shop(k)["district"]), self.rule["block_synergy_footfall_add"], "for your lot on the block"),
                        (k == "coop_harborline_market" and icy, self.cfg["traveller_interlocks"]["ice_cream_harborline_footfall_add"], "from the Ice Cream Man's crowd")):
                    if yes:
                        parts[words] = parts.get(words, 0) + int(sum_)
            total = base + sum(parts.values())
            self._dividend(p, total)
            if getattr(p, "human", False):
                own = f"{money(base)} for {_shares(self.shares(p))}"
                self.last.setdefault(self._sid(p), []).append(f"The Co-Op paid you {own}" if not parts else f"The Co-Op paid you {money(total)}: " + ", ".join([own] + [f"{money(n)} {w}" for w, n in parts.items()]))
        for k in full:
            self.stock[k] = 0
            self._news(self.text["guilds"][k]["roz_bonus_ticker"])
            if self.family:
                for p in players:
                    if not getattr(p, "bankrupt", False):
                        self._points(p, joy=int(self.cfg["family_table"]["shared_harvest_all_joy"]))
                        if getattr(p, "human", False):
                            self.last.setdefault(self._sid(p), []).append(f"Everybody shares the harvest at {SHORT[k]}: +1 Joy")

    def _dividend(self, p, total):
        p.cash += total

    def _lot_in(self, p, district):
        """Has this seat built on a lot in the district?"""
        pr = getattr(self.gp, "PROPERTY", None)
        try:
            return pr is not None and any(l.get("district") == district and int(pr.level.get(l["id"], 0)) > 0 for l in pr.lots_of(p))
        except Exception:
            return False

    def _ice_cream_at(self, district):
        tv = getattr(self.gp, "TRAVELLERS", None)
        at = (getattr(tv, "pos", None) or {}).get("ice_cream_man") if tv is not None else None
        sp = self.r.data["board_spaces"]
        return at is not None and 0 <= int(at) < len(sp) and sp[int(at)].get("district") == district

    def sunday_lines(self, p):
        return self.last.pop(self._sid(p), [])

    def _news(self, line):
        news = getattr(self.gp, "NEWS", None)
        if isinstance(getattr(news, "ticker", None), list):
            news.ticker.append(str(line))

    # ---------------------------------------------------------------- the three things you can do
    def _buy(self, p, k):
        p.cash -= self.price(k)
        mine = self.own.setdefault(self._sid(p), {})
        mine[k] = mine.get(k, 0) + 1
        pull = 0
        if self.partner(p, k):
            self._news(str(self.text["guilds"][k]["roz_partner_ticker"]).format(player=self._name(p)))
            co = self.gp.council_on() if hasattr(self.gp, "council_on") else None      # with the Council ticked too: +1 Pull, once an act
            act = (self.week - 1) // max(1, 9 if self.endless else self.weeks // 4)
            if co is not None and self.pull_act.get(self._sid(p)) != act:
                pull = co.add_pull(p, 1)
                self.pull_act[self._sid(p)] = act
        self.gp.record_event(p, {"type": "event", "kind": "coop", "caption": f"{self.who(p)} bought a share in {SHORT[k]}."})
        return pull

    def _name(self, p):
        n = self.gp._short_seat_name(p) if hasattr(self.gp, "_short_seat_name") else self._sid(p)
        return self._sid(p).split()[0] if n == "You" else n

    def _run(self, p, k):
        a = self.cfg["actions"]["supply_run"]
        p.cash += int(a["reward_cash"])
        said = self._points(p, joy=int(a["reward_joy"]))
        self.stock[k] += int(a["add_stock"])
        self.gp.record_event(p, {"type": "event", "kind": "coop", "caption": f"{self.who(p)} carried crates for {SHORT[k]}."})
        return [f"+{money(int(a['reward_cash']))}"] + said

    def _stand(self, p, k):
        a = self.cfg["actions"]["host_popup"]
        p.cash += int(a["reward_cash"]) - self.popup_fee()
        said = self._points(p, clout=int(a["reward_clout"]) + int(a["reward_standing"]))
        self.gp.record_event(p, {"type": "event", "kind": "coop", "caption": f"{self.who(p)} ran a stand for {SHORT[k]}."})
        return [f"+{money(int(a['reward_cash']))}"] + said

    def _sell(self, p, k):
        self._take_share(p, k)
        p.cash += self.back(k)
        self.gp.record_event(p, {"type": "event", "kind": "coop", "caption": f"{self.who(p)} sold a share in {SHORT[k]} back."})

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

    # ---------------------------------------------------------------- the Co-Op, in the Market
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
        """The hour it takes to get to the Co-Op, or 0 when you stand at the Corner Bodega."""
        return int(self.entry["cost_hours_at_bodega"] if int(getattr(p, "pos", -1)) == BODEGA else self.entry["cost_hours_remote"])

    def _why_not(self, p, k):
        """Why this seat can't buy a share of this shop, or None."""
        if self.partner(p, k):
            return f"You are a partner: your 2 shares pay {money(self.pays(k, 2))} every Sunday"
        if self.shares(p) >= int(self.rule["max_shares_total"]):
            return f"You have {self.rule['max_shares_total']} shares, the most you can own"
        return None if p.cash >= self.price(k) else f"You need {money(self.price(k))}"

    def block(self, p, act, ctx):
        c, h = self.cfg["actions"][act], self.way(p) + int(self.cfg["actions"][act]["hours"])
        if self.done.get(self._sid(p)) == self.week:
            return "One thing a week"
        if c.get("requires_member") and not self.shares(p):
            return "Buy a share first"
        if act == "buy_share":
            if self.shares(p) >= int(self.rule["max_shares_total"]):
                return f"You have {self.rule['max_shares_total']}, the most you can own"
            if all(self._why_not(p, k) for k in SHOPS):
                return f"You need {money(min(self.price(k) for k in SHOPS if not self.partner(p, k)))}"
        rem = int((ctx or {}).get("rem_regular" if c.get("regular_hours_only") else "rem", 99))
        if rem < h:
            return f"Needs {_hours(h)}"
        if act == "host_popup" and p.cash < self.popup_fee():
            return f"You need {money(self.popup_fee())}"
        return None

    def gives(self, act):
        a = self.cfg["actions"][act]
        if act == "buy_share":
            pr = [self.price(k) for k in SHOPS]
            return f"Costs {money(min(pr))} to {money(max(pr))}. It pays you every Sunday."
        if act == "supply_run":
            return f"+{money(a['reward_cash'])} and +{a['reward_joy']} Joy. Every third crate pays all owners {money(self.rule['supply_stock_bonus_dividend'])}."
        return f"+{int(a['reward_clout']) + int(a['reward_standing'])} Clout and +{money(a['reward_cash'])}."

    def status(self, p):
        """One short line for the Market tile."""
        n = self.shares(p)
        return f"you own {_shares(n)}" if n else "you own none yet"

    def close(self, p):
        """A shop of yours that needs one more crate."""
        return next((k for k in SHOPS if self.shares(p, k) and self.stock[k] == int(self.rule["supply_stock_bonus_threshold"]) - 1), None)

    def desk_options(self, p, ctx=None):
        if not getattr(p, "human", False):
            return []
        return [{"key": "coop", "letter": "n", "label": "The Co-Op", "hours": 0, "disabled": False, "reason": None, "note": self.status(p)}]

    def _shop_words(self, p, k):
        """What a shop is and what it gives, as one line under its picture."""
        n, others = self.shares(p, k), [self.who(q) for q in self.members(k) if q is not p]
        return (f"{SHORT[k]}: " + (f"You own {n}. " if n else "") + f"{'Another' if n == 1 else 'A share'} costs {money(self.price(k))} and pays {money(self.pays(k))} every Sunday. "
                + ("As a partner, " if n >= 2 else "With 2 shares, ") + PERK[k] + "."
                + (f" {' and '.join(others)} own{'s' if len(others) == 1 and others[0] != 'You' else ''} some too." if others and not n else ""))

    def _read(self, p):
        opts = [self._opt(str(i), SHORT[k], button_label=self._shop_words(p, k), picture=k) for i, k in enumerate(SHOPS, 1)]
        self._ask({"id": "coop_shops", "title": "The four shops", "picture": "expansion_coop_tall", "input_mode": "buttons",
                   "subtitle": f"You can own 2 shares of a shop, and {self.rule['max_shares_total']} in all. A shop with more than one owner pays each of them {money(self.rule['thriving_bonus_dividend'])} more.",
                   "options": opts + [self._opt("", "Back to the Co-Op", category="leave")]}, " (Enter) ")

    def _which(self, p, act):
        """Which shop? Asked only when there is more than one to choose from."""
        if act == "buy_share":
            opts = []
            for i, k in enumerate(SHOPS, 1):
                why = self._why_not(p, k)
                opts.append(self._opt(str(i), SHORT[k], button_label=self._shop_words(p, k), picture=k, disabled=bool(why), disabled_reason=why))
            sub = f"You have {money(p.cash)}. You own {self.shares(p) or 'none'} of the {self.rule['max_shares_total']} shares you can have. If you ever sell a share back, you get half its price."
        else:
            mine = [k for k in SHOPS if self.shares(p, k)]
            if len(mine) == 1 or act == "host_popup":           # a stand brings the same for every shop, so nobody asks
                return mine[0]
            opts = [self._opt(str(SHOPS.index(k) + 1), SHORT[k], picture=k,
                              button_label=f"{SHORT[k]}: {self.stock[k]} of {self.rule['supply_stock_bonus_threshold']} crates on the shelf") for k in mine]
            sub = f"Every third crate at a shop pays all its owners {money(self.rule['supply_stock_bonus_dividend'])} on Sunday."
        opts.append(self._opt("", "Not now", category="leave"))
        a = self._ask({"id": "coop_which", "act": act, "title": "Which shop?" if act == "buy_share" else "Crates for which shop?",
                       "picture": PICS[act], "subtitle": sub, "input_mode": "buttons", "options": opts}, " Which shop? ")
        o = next((x for x in opts if x["key"] == a and a), None)
        return SHOPS[int(a) - 1] if o is not None and not o["disabled"] else None

    def _sell_window(self, p):
        mine = [k for k in SHOPS if self.shares(p, k)]
        opts = [self._opt(str(SHOPS.index(k) + 1), SHORT[k], picture=k, button_label=f"{SHORT[k]}: sell 1 of {self.shares(p, k)} for {money(self.back(k))}") for k in mine]
        a = self._ask({"id": "coop_sell", "title": "Sell a share back?", "picture": "coop_buy_share", "input_mode": "buttons",
                       "subtitle": "The neighbors buy it back for half its price. That takes no time.",
                       "options": opts + [self._opt("", "Keep them all", category="leave")]}, " Which shop? ")
        if a.isdigit() and any(o["key"] == a for o in opts):
            k = SHOPS[int(a) - 1]
            self._sell(p, k)
            self._say(p, "A share sold back", [f"{SHORT[k]} gives you {money(self.back(k))}", f"You own {_shares(self.shares(p))} now"], "coop_buy_share")

    def desk(self, p, kind, ctx):
        if kind != "coop":
            return None
        ctx = dict(ctx or {})
        while True:
            way, opts = self.way(p), []
            for n, act in enumerate(ACTS, 1):
                why, fee = self.block(p, act, ctx), self.popup_fee() if act == "host_popup" else 0
                h = way + int(self.cfg["actions"][act]["hours"])
                cost = _hours(h) + (f" ({way} to get there)" if way else "") + (f", {money(fee)}" if fee else "")
                opts.append(self._opt(str(n), NAMES[act], button_label=f"{NAMES[act]}: {cost}. {self.gives(act)}", cost=cost, effect=self.gives(act), picture=PICS[act], disabled=bool(why), disabled_reason=why))
            opts.append(self._opt("i", "The four shops", button_label="What the four shops give", picture="expansion_coop", category="action"))
            if self.shares(p):
                opts.append(self._opt("s", "Sell a share back", button_label="Sell a share back", picture="badge_coop_dividend", category="action"))
            opts.append(self._opt("", "Back to my week", category="leave"))
            a = self._ask({"id": "coop", "title": "The Crosstown Co-Op", "picture": "expansion_coop_tall", "subtitle": self._mine_words(p), "input_mode": "buttons", "options": opts}, " At the Co-Op? ")
            o = next((x for x in opts if x["key"] == a and a), None)
            if o is None or o["disabled"]:
                return 0
            if a == "i":
                self._read(p)
            elif a == "s":
                self._sell_window(p)
            else:
                act = ACTS[int(a) - 1]
                k = self._which(p, act)
                if k is not None:
                    return self._do(p, act, k, way)

    def _mine_words(self, p):
        mine = [k for k in SHOPS if self.shares(p, k)]
        if not mine:
            return "Four shops belong to the neighbors. A share is a small part of a shop: you pay once, and it pays you every Sunday."
        s = "You own " + " and ".join(f"{_shares(self.shares(p, k))} of {SHORT[k]}" + (f" ({self.stock[k]} of {self.rule['supply_stock_bonus_threshold']} crates)" if self.stock[k] else "") for k in mine) + ". "
        return s + f"That pays {money(sum(self.pays(k, self.shares(p, k)) for k in mine))} every Sunday."

    def _do(self, p, act, k, way):
        self.done[self._sid(p)] = self.week
        g = self.shop(k)
        if act == "buy_share":
            pull = self._buy(p, k)
            if self.partner(p, k):
                title, art = f"Partner at {SHORT[k]}", "badge_coop_partner"
                lines = [f"Two shares now pay you {money(self.pays(k, 2))} every Sunday.", f"And because you are a partner: {PERK[k]}.",
                         f"Build on a lot in {g['district']}, and the shop pays {money(self.rule['block_synergy_footfall_add'])} more."]
                if pull:
                    lines.append(f"City Hall noticed: +{pull} Pull")
            else:
                title, art = f"Welcome to {SHORT[k]}", k
                lines = [f"Your share pays you {money(self.pays(k))} every Sunday, from this week on.", f"With a second share you are a partner: {PERK[k]}."]
        elif act == "supply_run":
            got = self._run(p, k)
            n, of = self.stock[k], int(self.rule["supply_stock_bonus_threshold"])
            title, art = "Crates delivered", "coop_supply_run"
            lines = [", ".join(got) + ".", (f"That was the third crate at {SHORT[k]}. On Sunday every owner gets {money(self.rule['supply_stock_bonus_dividend'])}." if n >= of
                                            else f"{SHORT[k]} has {n} of {of} crates. The third one pays every owner {money(self.rule['supply_stock_bonus_dividend'])}.")]
        else:
            got = self._stand(p, k)
            title, art = f"A stand for {SHORT[k]}", "coop_popup_stand"
            lines = ["Warm rolls, cold lemonade, and half the block stops to talk.", ", ".join(got) + "." + (f" The stand cost you {money(self.popup_fee())}." if self.popup_fee() else "")]
        if self._live(p):
            self._say(p, title, lines, art)
        return way + int(self.cfg["actions"][act]["hours"])

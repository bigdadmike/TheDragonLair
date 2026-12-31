"""GRINDLINE 0.7.13.2: the Crosstown Weekly Draw (Clock P1_GEM-296: 18 town tickets, +$25 rollover on town win)."""
import json
import os
import random

import grindline_rulings0717 as RL  # 0.7.17 rules fixes; RL.on() is None under older rules

HERE = os.path.dirname(os.path.abspath(__file__))


def money(n):
    n = int(round(n))
    return f"-${abs(n):,}" if n < 0 else f"${n:,}"


def load(here=None):
    try:
        with open(os.path.join(here or HERE, "grindline_property_improvements.json"), encoding="utf-8") as fh:
            return (json.load(fh) or {}).get("lottery")
    except Exception:
        return None


def load_text(here=None):
    try:
        with open(os.path.join(here or HERE, "grindline_visits_lottery_text.json"), encoding="utf-8") as fh:
            return (json.load(fh) or {}).get("lottery") or {}
    except Exception:
        return {}


class Lottery:
    def __init__(self, doc, seed=1, say=print, ask=input, auto=False):
        self.doc = dict(doc or {})
        self.rng = random.Random(int(seed if seed is not None else 1) * 911 + 7)
        self.say, self.ask, self.auto = say, ask, bool(auto)
        self.week = 0
        self.infl = 1.0              # Endless cost inflation, set by monday(); tickets use it unless told otherwise
        self.tickets = {}
        self.bought_week = {}
        self.pot = int((self.doc.get("pot") or {}).get("base", 100))
        self.last = None
        self.history = []
        self.names = {}
        self.free_given = {}
        self.text = load_text()

    def price(self, infl=None):
        return int(round(float(self.doc.get("ticket_price", 15)) * float(self.infl if infl is None else infl)))

    def max_per_week(self):
        return int(self.doc.get("max_tickets_per_seat_per_week", 3))

    def town_tickets(self):
        return int(self.doc.get("town_tickets", 18))

    def can_buy(self, seat):
        wk, n = self.bought_week.get(id(seat), (None, 0))
        return self.max_per_week() - (n if wk == self.week else 0)

    def buy(self, seat, n=1, infl=None, shop_owner=None):
        n = max(0, min(int(n), self.can_buy(seat)))
        cost = self.cost_of(seat, n, infl)
        if n <= 0 or seat.cash < cost:
            return 0
        seat.cash -= cost
        self.tickets[id(seat)] = self.tickets.get(id(seat), 0) + n
        wk, had = self.bought_week.get(id(seat), (self.week, 0))
        self.bought_week[id(seat)] = (self.week, (had if wk == self.week else 0) + n)
        self.names[id(seat)] = getattr(seat, "name", "?")
        cut = ((self.doc.get("sold_at_cut") or {}).get("corner_shop_add_on")) or 2
        if shop_owner is not None and shop_owner is not seat:
            shop_owner.cash += int(cut) * n
        return n

    def cost_of(self, seat, n, infl=None):
        """0.8.0: Lucky Ticket makes the week's first ticket cheaper."""
        pr = self.price(infl)
        try:
            import grindline_skills080 as SK
            s = SK.of(seat)
        except ImportError:
            s = None
        wk, had = self.bought_week.get(id(seat), (None, 0))
        first = s.ticket_price(seat, self, pr, had if wk == self.week else 0) if s is not None else pr
        return first + pr * (n - 1) if n > 0 else 0

    def ticket_menu(self, seat, where="the City Desk", infl=None):
        left = self.can_buy(seat)
        pr = self.price(infl)
        opts = []
        for k in (1, 2, 3):
            ck = self.cost_of(seat, k, infl)
            ok = k <= left and seat.cash >= ck
            why = None if ok else ("Three a week at most" if k > left else f"Need {money(ck - seat.cash)} more")
            opts.append({"key": str(k), "label": f"{k} ticket{'s' if k > 1 else ''} ({money(ck)})",
                         "button_label": f"{k} ticket{'s' if k > 1 else ''} · {money(ck)}",
                         "disabled": not ok, "disabled_reason": why})
        opts.append({"key": "", "label": "Not this week", "button_label": "Not this week", "disabled": False,
                     "disabled_reason": None, "category": "leave"})
        mine = self.tickets.get(id(seat), 0)
        lucky = f", and your first one {money(self.cost_of(seat, 1, infl))}" if self.cost_of(seat, 1, infl) != pr else ""
        import grindline_ux0713 as _ux                    # 0.7.17: your chance and the rollover, in plain words
        town, seat_total = self.town_tickets(), sum(self.tickets.values())
        for o in opts:                                     # what each choice would do to your chance
            if o["key"] and not o["disabled"]:
                k = int(o["key"])
                o["effect"] = f"Your chance: {_ux.chance_words(mine + k, town + seat_total + k)}"
                o["button_label"] = f"{o['button_label']} · {o['effect']}"
        lines = _ux.weekly_draw_lines(mine, seat_total, town, int((self.doc.get("pot") or {}).get("town_win_rollover_add", 25)))
        return {"id": "lottery_tickets", "title": "The Crosstown Weekly Draw",
                "subtitle": (f"Tickets for Monday's draw cost {money(pr)} each{lucky}, up to 3 a week. The prize is {money(self.pot_now())} "
                             f"now and grows {money(self._per_ticket())} with every ticket. A 6 on the Draw Die pays double. "
                             + " ".join(lines)),
                "input_mode": "buttons", "options": opts}

    def offer(self, seat, set_menu, where="the City Desk", infl=None, shop_owner=None):
        menu = self.ticket_menu(seat, where, infl)
        set_menu(menu)
        try:
            self.say(f"  {menu['title']}: {menu['subtitle']}")
            for o in menu["options"]:
                if o["key"]:
                    self.say(f"  {o['key']}. {o['label']}" + (f" [{o['disabled_reason']}]" if o["disabled"] else ""))
            a = str(self.ask("  How many tickets? (1-3, Enter for none) ") or "").strip()
        finally:
            set_menu(None)
        if a in ("1", "2", "3"):
            n = self.buy(seat, int(a), infl, shop_owner)
            if n:
                self.say(f"  {n} ticket{'s' if n > 1 else ''} for Monday's draw. Good luck.")
            return n
        return 0

    def _per_ticket(self):
        return int((self.doc.get("pot") or {}).get("per_seat_ticket", 15))

    def pot_now(self):
        return self.pot + self._winter() + self._per_ticket() * sum(self.tickets.values())

    @staticmethod
    def _winter():
        """0.8.3: the drum starts heavier in winter, with Seasons & Festivals ticked."""
        try:
            import grindline_seasons083 as SE
            import grindline_council088 as CO
            return (SE.on().pot() if SE.on() is not None else 0) + (CO.on().pot() if CO.on() is not None else 0)
        except ImportError:
            return 0

    def bots_buy(self, players, weekly_bills=150.0, infl=1.0):
        b = self.doc.get("bots") or {}
        for q in players:
            if getattr(q, "human", False) or getattr(q, "bankrupt", False):
                continue
            if q.cash < float(b.get("never_below_weeks_of_bills", 2)) * weekly_bills:
                continue
            if q.cash < float(b.get("buy_if_cash_above_weeks_of_bills", 4)) * weekly_bills:
                continue
            n = int(b.get("reckless_buy", 2)) if getattr(q, "reckless", False) else int(b.get("normal_buy", 1))
            self.buy(q, n, infl)

    def free_ticket(self, players, worth):
        live = [q for q in players if not getattr(q, "bankrupt", False)]
        if len(live) < 2 or not int(self.doc.get("free_ticket_last_place_networth", 1)):
            return None
        last = min(live, key=worth)
        if self.free_given.get(id(last)) == self.week:
            return None
        self.free_given[id(last)] = self.week
        self.tickets[id(last)] = self.tickets.get(id(last), 0) + 1
        self.names[id(last)] = getattr(last, "name", "?")
        return last

    def monday(self, week, players, forced_special=False, infl=1.0):
        self.week = int(week)
        self.infl = float(infl)
        pot_cfg = self.doc.get("pot") or {}
        me = next((q for q in players if getattr(q, "human", False) and self.tickets.get(id(q), 0) > 0), None)
        n6 = int(self.doc.get("draw_die", 6))
        if RL.on() is not None and me is not None and n6 == 6:       # 0.7.17: a ticket holder rolls the Draw Die
            die = RL.roll(me, self.rng, n6, "The Draw Die", "You hold a ticket, so you roll for everyone. A 6 pays double.")
        else:
            die = self.rng.randint(1, n6)
        special = die in (self.doc.get("special_on") or [6]) or bool(forced_special)
        drum = []
        by = {id(q): q for q in players}
        for sid, n in self.tickets.items():
            drum += [sid] * int(n)
        seat_tickets = len(drum)
        town = self.town_tickets()
        drum += [None] * town
        pot = self.pot + self._winter() + self._per_ticket() * seat_tickets
        cap_normal = float(pot_cfg.get("cap_normal", 600)) * float(infl)
        cap = float(pot_cfg.get("cap_special" if special else "cap_normal", 1200 if special else 600)) * float(infl)
        pay = int(round(min(pot * (float(self.doc.get("special_mult", 2)) if special else 1.0), cap)))
        pulled = self.rng.choice(drum) if drum else None
        ticket_no = self.rng.randint(1000, 9999)
        winner = by.get(pulled) if pulled is not None else None
        if winner is not None:
            winner.cash += pay
            if pot_cfg.get("seat_win_resets_pot", True):
                self.pot = int(pot_cfg.get("base", 100))
        else:
            if pot_cfg.get("town_win_resets_pot", False):
                self.pot = int(pot_cfg.get("base", 100))
            else:
                roll_add = int(pot_cfg.get("town_win_rollover_add", 25))
                self.pot = int(round(min(self.pot + roll_add, cap_normal)))
        tw = None
        if winner is None:
            names = [t.get("name") for t in ((self.text.get("herald_box") or {}).get("town_winners") or [])
                     if t.get("name") and "Okafor" not in t["name"]]
            tw = self.rng.choice(names) if names else None
        res = {"week": self.week, "die": die, "special": special, "ticket": ticket_no, "pot": pay if winner else
               int(round(min(pot * (2 if special else 1), cap))), "winner": getattr(winner, "name", None),
               "seat_tickets": seat_tickets, "town_tickets": town, "town_winner": tw, "next_pot": self.pot}
        self.last = res
        self.history.append(res)
        self.tickets = {}
        return res

    def headline(self, res=None):
        r = res or self.last
        if not r:
            return ""
        kind = "SPECIAL DRAW (double)" if r["special"] else "Weekly Draw"
        who = r["winner"] or r.get("town_winner") or "someone across town"
        if who == "You":
            who = "you"
        return f"Crosstown {kind}: ticket #{r['ticket']} wins {money(r['pot'])} for {who}. Draw Die {r['die']}."

    def roz_line(self, res=None):
        r = res or self.last
        lines = (self.text.get("roz_monday_lines") or {})
        if not r or not lines:
            return None
        key = ("special_draw_seat_wins" if r["winner"] else "special_draw_town_wins") if r["special"] else ("seat_wins" if r["winner"] else "town_wins")
        pool = lines.get(key) or []
        if not pool:
            return None
        who = "you" if r["winner"] == "You" else (r["winner"] or "")
        return (self.rng.choice(pool).replace("{ticket_no}", str(r["ticket"])).replace("{winner}", who)
                .replace("{town_winner}", r.get("town_winner") or "someone across town").replace("{pot}", money(r["pot"])))

    def to_state(self):
        return {"pot": self.pot, "history": self.history[-12:],
                "tickets": {self.names.get(k, "?"): v for k, v in self.tickets.items()}}

    def from_state(self, st, players):
        st = st or {}
        by = {getattr(q, "name", None): q for q in players}
        self.pot = int(st.get("pot", self.pot))
        self.history = list(st.get("history") or [])
        self.last = self.history[-1] if self.history else None
        self.tickets = {id(by[n]): int(v) for n, v in (st.get("tickets") or {}).items() if n in by}
        for n, q in by.items():
            self.names[id(q)] = n
        return self

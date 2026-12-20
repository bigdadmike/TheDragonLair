"""GRINDLINE 0.7.11: the Crosstown Weekly Draw (Michael, Dec 20; design v2 Part D; Clock GEM-224 numbers).

Every Monday before the Herald, the Draw Die is rolled (d6). On a 6, or in Fair Week, or when the Herald runs
"Jackpot Fever", it's a Special Draw that pays double. One ticket is pulled from the drum: every ticket the seats
bought last week plus the town's tickets. A seat's ticket wins the pot; a town ticket means a stranger won and the
pot resets. The Herald prints the result under IN BRIEF and Roz reads it.

Tickets: $15 each (Clock), 0 hours, up to 3 a week, bought from the Lottery desk window (w), on landing at the Corner
Bodega, or at any Corner Shop add-on (its owner gets $2 a ticket). The seat last in net worth gets one free ticket a week.
"""
import json
import os
import random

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
    """0.7.12: Quill's Weekly Draw words (GEM-225), or {} without the file."""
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
        self.tickets = {}            # id(seat) -> tickets in the drum for next Monday
        self.bought_week = {}        # id(seat) -> (week, n) bought this week
        self.pot = int((self.doc.get("pot") or {}).get("base", 100))
        self.last = None             # last draw: dict for the Herald / UI
        self.history = []
        self.names = {}              # id(seat) -> name
        self.free_given = {}         # id(seat) -> week a free ticket was given
        self.text = load_text()

    # ------------------------------------------------------------------ tickets
    def price(self, infl=1.0):
        return int(round(float(self.doc.get("ticket_price", 15)) * float(infl)))

    def max_per_week(self):
        return int(self.doc.get("max_tickets_per_seat_per_week", 3))

    def can_buy(self, seat):
        wk, n = self.bought_week.get(id(seat), (None, 0))
        return self.max_per_week() - (n if wk == self.week else 0)

    def buy(self, seat, n=1, infl=1.0, shop_owner=None):
        n = max(0, min(int(n), self.can_buy(seat)))
        cost = self.price(infl) * n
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

    def ticket_menu(self, seat, where="the City Desk", infl=1.0):
        left = self.can_buy(seat)
        pr = self.price(infl)
        opts = []
        for k in (1, 2, 3):
            ok = k <= left and seat.cash >= pr * k
            why = None if ok else ("Three a week at most" if k > left else "Not enough cash")
            opts.append({"key": str(k), "label": f"{k} ticket{'s' if k > 1 else ''} ({money(pr * k)})",
                         "button_label": f"{k} ticket{'s' if k > 1 else ''} · {money(pr * k)}",
                         "disabled": not ok, "disabled_reason": why})
        opts.append({"key": "", "label": "Not this week", "button_label": "Not this week", "disabled": False,
                     "disabled_reason": None, "category": "leave"})
        mine = self.tickets.get(id(seat), 0)
        return {"id": "lottery_tickets", "title": "The Crosstown Weekly Draw",
                "subtitle": (f"Tickets for Monday's draw at {where}: {money(pr)} each, up to 3 a week. The pot is "
                             f"{money(self.pot_now())} and grows {money(self._per_ticket())} a ticket. A 6 on the Draw Die "
                             f"pays double. You hold {mine} ticket{'s' if mine != 1 else ''}."),
                "input_mode": "buttons", "options": opts}

    def offer(self, seat, set_menu, where="the City Desk", infl=1.0, shop_owner=None):
        """Live seat: ask how many tickets. Returns tickets bought."""
        menu = self.ticket_menu(seat, where, infl)
        set_menu(menu)
        try:
            self.say(f" {menu['title']}: {menu['subtitle']}")
            for o in menu["options"]:
                if o["key"]:
                    self.say(f"   {o['key']}. {o['label']}" + (f"  [{o['disabled_reason']}]" if o["disabled"] else ""))
            a = str(self.ask(" How many tickets? (1-3, Enter for none) ") or "").strip()
        finally:
            set_menu(None)
        if a in ("1", "2", "3"):
            n = self.buy(seat, int(a), infl, shop_owner)
            if n:
                self.say(f" {n} ticket{'s' if n > 1 else ''} for Monday's draw. Good luck.")
            return n
        return 0

    def _per_ticket(self):
        return int((self.doc.get("pot") or {}).get("per_seat_ticket", 15))

    def pot_now(self):
        n = sum(self.tickets.values())
        return self.pot + self._per_ticket() * n

    # ------------------------------------------------------------------ bots and the free ticket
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

    # ------------------------------------------------------------------ Monday
    def monday(self, week, players, forced_special=False, infl=1.0):
        """Run the draw for this Monday. Returns the result dict (also kept in self.last)."""
        self.week = int(week)
        pot_cfg = self.doc.get("pot") or {}
        die = self.rng.randint(1, int(self.doc.get("draw_die", 6)))
        special = die in (self.doc.get("special_on") or [6]) or bool(forced_special)
        drum = []
        by = {id(q): q for q in players}
        for sid, n in self.tickets.items():
            drum += [sid] * int(n)
        seat_tickets = len(drum)
        town = int(self.doc.get("town_tickets", 10))
        drum += [None] * town
        pot = self.pot + self._per_ticket() * seat_tickets
        cap = float(pot_cfg.get("cap_special" if special else "cap_normal", 1200 if special else 600)) * float(infl)
        pay = int(round(min(pot * (float(self.doc.get("special_mult", 2)) if special else 1.0), cap)))
        pulled = self.rng.choice(drum) if drum else None
        ticket_no = self.rng.randint(1000, 9999)
        winner = by.get(pulled) if pulled is not None else None
        if winner is not None:
            winner.cash += pay
            self.pot = int(pot_cfg.get("base", 100))
        else:
            # a stranger won: the pot goes and starts again (Clock: town_win_resets_pot)
            if pot_cfg.get("town_win_resets_pot", True):
                self.pot = int(pot_cfg.get("base", 100))
        tw = None
        if winner is None:
            names = [t.get("name") for t in ((self.text.get("herald_box") or {}).get("town_winners") or [])
                     if t.get("name") and "Okafor" not in t["name"]]     # Mrs. Okafor is also your mentor in the story
            tw = self.rng.choice(names) if names else None
        res = {"week": self.week, "die": die, "special": special, "ticket": ticket_no, "pot": pay if winner else
               int(round(min(pot * (2 if special else 1), cap))), "winner": getattr(winner, "name", None),
               "seat_tickets": seat_tickets, "town_tickets": town, "town_winner": tw}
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
        return (f"Crosstown {kind}: ticket #{r['ticket']} wins {money(r['pot'])} for {who}. "
                f"Draw Die {r['die']}.")

    def roz_line(self, res=None):
        """Quill's Roz line for Monday's draw, or None without the text file."""
        r = res or self.last
        lines = (self.text.get("roz_monday_lines") or {})
        if not r or not lines:
            return None
        key = ("special_draw_seat_wins" if r["winner"] else "special_draw_town_wins") if r["special"] else \
              ("seat_wins" if r["winner"] else "town_wins")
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

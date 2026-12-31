"""GRINDLINE 0.8.3 (Oracle, 12-22 22:06): where the money went. Every change to a person's cash is written down with its cause, in the words on the
card, square or window that caused it. The book only watches: it changes no sum, no roll and no save (a season that is opened plays itself through, so
the book fills again).

`cash` on a seat is a small property. When it changes, note() looks at which part of the rules is doing it (WHY below) and asks that part for the name
of the thing: the card, the lot, the shop item. tools/test_0830.py plays seasons and fails when a change has no cause.
"""
import linecache
import os
import sys

BOOK = {}               # id of the seat -> {"start": {week: cash}, "rows": {week: [[words, sum, times]]}}
KEEP = 3                # weeks kept
OTHER = "Something else"


def money(v):
    v = int(round(v))
    return f"-${-v:,}" if v < 0 else f"${v:,}"


class Cash:
    """seat.cash"""

    def __get__(self, p, cls=None):
        if p is None:
            return self
        try:
            return p.__dict__["_cash"]
        except KeyError:
            raise AttributeError("cash") from None

    def __set__(self, p, v):
        old = p.__dict__.get("_cash")
        p.__dict__["_cash"] = v
        if old is None or v == old or not (getattr(p, "human", False) or getattr(p, "person", False)):
            return
        try:
            note(p, old, v, sys._getframe(1))
        except Exception as exc:                    # the book must never stop a game
            print("[cashbook083]", repr(exc))


def _name(x, no="a card"):
    return str((x or {}).get("name") or no)


def _caps(t):
    """A headline is in capitals; on this page it reads like the other lines."""
    return " ".join(w[:1].upper() + w[1:].lower() for w in str(t).split())


def _who(gp, q):
    return "you" if getattr(q, "human", False) else str(getattr(q, "name", "A rival")).split()[0]


# the long week in grindline_play, by the words on the line of code: (piece of the line, words)
WEEK = (
    ("cash_per_hour", lambda L, d: str(L.get("card_name") or _name(L.get("card_obj")))),
    ('payload', lambda L, d: str(L.get("card_name") or _name(L.get("card_obj")))),
    ("cost_cash", lambda L, d: f"{L.get('card_name') or 'A class'}, its price"),
    ("_cb80", lambda L, d: "The court bill"),
    ("p.cash += pay", lambda L, d: str(L.get("card_name") or "A shift")),
    ("+= 500.0", lambda L, d: "Crossroads Grant"),
    ("+= 450.0", lambda L, d: "Promotion Push"),
    ("clout=3)", lambda L, d: "Promotion Push"),
    ("+= p.passive_weekly", lambda L, d: "Money that comes every week"),
    ("w_food", lambda L, d: "Food"),
    ("total_due", lambda L, d: "The four-week bills: rent, debt and upkeep"),
    ("extra_pay", lambda L, d: "Paid off more of your debt"),
    ("qty * div", lambda L, d: "Dividends from your shares"),
    ("passive_mo", lambda L, d: "Your shops' four-week income"),
    ("_sk.sudden_bill", lambda L, d: _name(L.get("ev"), "Bad luck")),
    ("w_cash", lambda L, d: _name(L.get("ev"), "Windfall")),
    ("add_c", lambda L, d: _name(L.get("ev"), "Windfall")),
    ("-= amt", lambda L, d: "Small Claims Court"),
    ("+= amt", lambda L, d: "Small Claims Court"),
    ("80 * p.tier", lambda L, d: "Payday square"),
    ("110 * (1", lambda L, d: "Audit square, a refund"),
    ("-= 75", lambda L, d: "Family stop"),
    ("-= 40", lambda L, d: "Gridlock, the toll"),
    ("-= fee", lambda L, d: "A visitor's fee"),
    ("+= fee", lambda L, d: "A visitor's fee, paid to you"),
    ('["cost"]', lambda L, d: "Borrowed on a shop you own"),
    ("ev[", lambda L, d: _name(L.get("ev"), "An event")),
)


PUSH = next(i for i, x in enumerate(WEEK) if x[0].startswith("clout=3"))


def _own_card(L, d):
    return _name(L.get("card") or L.get("c"))


def _aim(L, d):
    c, src = _name(L.get("card")), L.get("src")
    return c if getattr(src, "human", False) or getattr(src, "person", False) else f"{_who(None, src)} played {c}"


def _lot(L):
    try:
        return L["self"].lot_name(L["lot"])
    except Exception:
        return _name(L.get("lot"), "a lot")


def _stocks(L, d):
    return f"{'Bought' if L.get('buy') else 'Sold'} {L.get('tk')} shares"


def _laters(L, d):
    return "The rival you helped pays you back" if L.get("act") == 4 else "The loan you signed for"


def _rent(L, d):
    return f"Rent at {_lot(L)}" if d < 0 else f"Rent from a visitor at {_lot(L)}"


# (file without grindline_, function): words from its own names, or None: ask the one that called it
WHY = {
    ("rulings0717", "spill"): None, ("rulings0717", "give"): None, ("rulings0717", "over"): None,
    ("rulings0717", "cover_rent"): lambda L, d: "Shares sold to pay a bill",
    ("desk", "_exchange_0717"): _stocks, ("desk", "run_stocks"): _stocks,
    ("market0717", "shift_paid"): lambda L, d: "Into your 401k",
    ("market0717", "cash_out"): lambda L, d: "Your 401k, taken out",
    ("desk", "run_career"): lambda L, d: "Night Study" if L.get("a") == "3" else "Extra shift" if L.get("a") == "2" else "Your new job",
    ("overhaul0713", "apply_milestone_offer"): lambda L, d: "Signing bonus for your new job",
    ("grindline076", "endless_tax"): lambda L, d: "The city's tax on a big fortune",
    ("city091", "_pay"): None, ("city091", "_favorite"): lambda L, d: f"Local Favorite in {L.get('d')}",
    ("city091", "_showcase"): lambda L, d: f"Block Showcase in {L.get('d')}",
    ("city091", "_showdown"): lambda L, d: f"Block Showdown in {L.get('d')}",
    ("city091", "_bid"): lambda L, d: "Your bid in the envelope" if d < 0 else "Your bid, taken back",
    ("city091", "_close_auction"): lambda L, d: "Your bid, back from the auction",
    ("city091", "_give"): lambda L, d: "Your gift to the city", ("city091", "_award"): lambda L, d: "The street party",
    ("property", "week_close"): lambda L, d: "Rent from your lots" if d > 0 else "Upkeep, tax and repairs on your lots",
    ("property", "pay_rent"): _rent,
    ("property", "buy"): lambda L, d: f"Bought {_lot(L)}",
    ("property", "sell"): lambda L, d: f"Sold {_lot(L)}",
    ("property", "upgrade"): lambda L, d: f"Built at {_lot(L)}",
    ("property", "draw"): lambda L, d: str(((L.get("e") or {}).get("text") or {}).get("title") or "A Property card"),
    ("property", "maintain"): lambda L, d: f"Maintenance at {_lot(L)}",
    ("improve", "_do_event"): lambda L, d: f"A visit to {_name(L.get('lot'))}" if d < 0 else f"A visitor at {_name(L.get('lot'))}",
    ("improve", "build_addon"): lambda L, d: f"Built at {_name(L.get('lot'))}",
    ("improve", "sell_addon"): lambda L, d: f"Sold an add-on at {_name(L.get('lot'))}",
    ("improve", "note_pass"): lambda L, d: "A walker passed your lot",
    ("improve", "sunday"): lambda L, d: "Guests at your bed and breakfast",
    ("squares", "apply"): None, ("squares", "pay"): None,
    ("squares", "land"): lambda L, d: _name(L.get("sq"), "The square you landed on") + " square",
    ("062_systems", "apply_week_close_idle_and_upkeep"): lambda L, d: "Hours you didn't use" if d > 0 else "Insurance",
    ("062_systems", "buy_policy"): lambda L, d: "Insurance",
    ("skills080", "use_ability"): lambda L, d: _name(L.get("a"), "Your weekly ability"),
    ("skills080", "card_played"): lambda L, d: f"{_name(L.get('card'))}, a skill at work",
    ("skills080", "payday"): lambda L, d: "Odd Jobs, at Payday",
    ("skills080", "sunday"): lambda L, d: "Landlord's Touch",
    ("skills080", "dividends"): lambda L, d: "Dividends, a skill at work",
    ("skills080", "friendly_face"): lambda L, d: "Friendly Face",
    ("desk", "run_gear"): lambda L, d: ("Bought " if d < 0 else "Sold ") + _name(L.get("g"), "gear"),
    ("desk", "run_home"): lambda L, d: "Your home",
    ("projects0715", "accept_rival_favor"): lambda L, d: str((L.get("fav") or {}).get("title") or "A rival's favor"),
    ("shop", "week_open"): lambda L, d: "Your gear pays every week",
    ("shop", "_buy"): lambda L, d: f"Bought {_name(L.get('it'), 'an item')}",
    ("shop", "_haggle"): lambda L, d: "Haggling",
    ("shop", "_spin"): lambda L, d: "The Prize Wheel",
    ("shop", "_visit"): lambda L, d: str(L.get("name") or "The shop"),
    ("shop", "play"): lambda L, d: _own_card(L, d),
    ("news", "shop_visit"): lambda L, d: f"Bought {_name(L.get('c'), 'an item')}",
    ("news", "week_open_effects"): lambda L, d: "The Herald: " + _caps((((L.get("en") if "add_div" in L and L.get("add_div") == d else (L.get("fresh") or [None])[0]) or {}).get("item") or {}).get("headline") or "the news"),
    ("deck", "after_play"): _own_card, ("grindline076", "after_play"): _own_card,
    ("deck", "_replay"): lambda L, d: f"{_name(L.get('c'))}, played again",
    ("deck", "_resolve"): _aim,
    ("deck", "_late_fees"): lambda L, d: f"Late fee: {_name(L.get('c'))}",
    ("deck", "resolve_moved"): lambda L, d: f"Moved to {_name(L.get('sp'), 'another square')}",
    ("travellers", "_meet_postman"): lambda L, d: "The Postman",
    ("travellers", "_meet_ice_cream_man"): lambda L, d: "The Ice Cream Man",
    ("travellers", "_meet_tax_man"): lambda L, d: "The Tax Collector",
    ("travellers", "_apply_headline"): lambda L, d: "The Newspaper Boy: " + _caps((L.get("card") or {}).get("title") or "a headline"),
    ("travellers", "land"): lambda L, d: str((L.get("t") or {}).get("name") or "Someone you met"),
    ("lottery", "monday"): lambda L, d: "You won the Weekly Draw",
    ("lottery", "buy"): lambda L, d: "Weekly Draw tickets",
    ("seasons083", "_visit"): lambda L, d: f"{(L.get('b') or {}).get('label') or 'A booth'} at the fair",
    ("council088", "_do"): lambda L, d: "New benches for the city",
    ("council088", "_points"): lambda L, d: "City Hall",
    ("council088", "_grant"): lambda L, d: "A thank-you from City Hall",
    ("council088", "_street_bill"): lambda L, d: "Sweeping up after the Street Fair",
    ("coop089", "_buy"): lambda L, d: "A Co-Op share",
    ("coop089", "_run"): lambda L, d: "Carrying crates for the Co-Op",
    ("coop089", "_stand"): lambda L, d: "Your stand for the Co-Op",
    ("coop089", "_sell"): lambda L, d: "A Co-Op share, sold back",
    ("coop089", "cover"): lambda L, d: "Co-Op shares sold back for a bill",
    ("coop089", "_dividend"): lambda L, d: "Your Co-Op shares paid you",
    ("coop089", "_points"): lambda L, d: "The Co-Op",
    ("rail090", "_buy"): lambda L, d: "A pass for the train",
    ("rail090", "_fare"): lambda L, d: "A trip on the Express",
    ("rail090", "_dock"): lambda L, d: "Dock work at Bayview Boatyard",
    ("rail090", "_points"): lambda L, d: "The Crosstown Express",
    ("climb091", "_purse"): lambda L, d: "The Crosstown Climb",
    ("climb091", "_pay"): lambda L, d: L.get("what") or "A choice on the Climb",
    ("climb091", "_stand"): lambda L, d: "Your food cart",
    ("climb091", "_sign"): lambda L, d: "Signing money from the headhunter",
    ("climb091", "_points"): lambda L, d: "The Crosstown Climb",
    ("nightmarket074", "stall"): lambda L, d: "Night Market",
    ("heart", "_act_laters"): _laters,
    ("heart", "_buy_rival_deed"): lambda L, d: "Bought a rival's shop",
    ("heart", "_dilemma"): lambda L, d: _name(L.get("dl"), "A choice you made"),
    ("heart", "_advance"): lambda L, d: "Your dream: " + _name(L.get("ms"), "a step"),
    ("heart", "_keep"): lambda L, d: "Promise kept: " + _name(L.get("pc")),
    ("heart", "_break"): lambda L, d: "Promise broken: " + _name(L.get("pc")),
    ("story0718", "_play"): lambda L, d: _name(L.get("s"), "The story"),
    ("welcome072", "apply_to_human"): lambda L, d: "Signing bonus for your first job",
    ("act4_093", "_charge_upkeep"): lambda L, d: "Late-season upkeep",
    ("act4_093", "sunday"): lambda L, d: "Late-season upkeep",
    ("rulings0717", "_lodgers"): lambda L, d: "Bed and breakfast lodgers",
    ("grindline076", "_clinic"): lambda L, d: "Clinic visit",
}


def _why(f, d):
    """(words, week) for the change that frame f is making."""
    words, full, n = "", False, 0
    while f is not None and n < 24:
        n += 1
        code = f.f_code
        file = os.path.basename(code.co_filename)[:-3]
        short = file[10:] if file.startswith("grindline_") else file
        if code.co_name == "_run_season":
            L = f.f_locals
            if not words:
                line = linecache.getline(code.co_filename, f.f_lineno)
                words = next((w(L, d) for piece, w in (WEEK if n == 1 else (WEEK[-1], WEEK[PUSH])) if piece in line), "")
                if not words and L.get("card_obj") is not None and any(x in line for x in ("DECK.", "HEART.", "SHOP.play", "spill", "R17.card", "R17.shift")):
                    words = str(L.get("card_name") or _name(L["card_obj"]))
            return (words + (", meter full" if full and words else "")), L.get("week")
        if not words:
            if code.co_name == "spill":
                full = True
            w = WHY.get((short, code.co_name))
            if w is None and short == "nightmarket074":
                w = WHY["nightmarket074", "stall"]
            got = w(f.f_locals, d) if w is not None else None
            if got:
                words = got
        f = f.f_back
    return (words + (", meter full" if full and words else "")), None


def note(p, old, new, f):
    d = new - old
    if abs(d) < .005:
        return
    gp = sys.modules.get("grindline_play")
    play = getattr(gp, "PLAY", None) or {}
    seats = play.get("players") or []
    if seats and not any(q is p for q in seats):                 # a copy somebody thinks with
        return
    words, week = _why(f, d)
    week = int(week or play.get("week") or 1)
    b = BOOK.get(id(p))
    if b is None or b["seat"] is not p:
        b = BOOK[id(p)] = {"seat": p, "start": {}, "rows": {}}
    if week not in b["start"]:
        b["start"][week], b["rows"][week] = old, []
        for w in [w for w in b["rows"] if w <= week - KEEP]:
            del b["rows"][w], b["start"][w]
    words = words or OTHER
    row = next((r for r in b["rows"][week] if r[0] == words and (r[1] < 0) == (d < 0)), None)
    if row is not None:
        row[1] += d
        row[2] += 1
    else:
        b["rows"][week].append([words, d, 1])


def week(p, w):
    """(cash when the week began, [[words, sum, times]], cash after it) or None."""
    b = BOOK.get(id(p))
    if b is None or b["seat"] is not p:
        return None
    if w not in b["rows"]:
        return None
    rows = [list(r) for r in b["rows"][w]]
    return b["start"][w], rows, b["start"][w] + sum(r[1] for r in rows)


def weeks(p):
    b = BOOK.get(id(p))
    return sorted(b["rows"]) if b is not None and b["seat"] is p else []


# ------------------------------------------------------------------------------------------------ the page
ROWS = 26


class Page:
    """A page of the kind the welcome uses: paint(hover) gives the picture and its places, click(token) answers."""

    def __init__(self, p, now, cash):
        self.p, self.now, self.cash, self.w, self.k = p, int(now or 1), cash, int(now or 1), 0

    def tip(self, tok):
        return {"earlier": ("The week before", "Shows where the money went last week."), "later": ("The next week", "Goes one week on."), "rest": ("More lines", "Shows the rest of this week."),
                "stats": ("My stats", "Your numbers, what you own and what you owe."), "next": ("Back to the table", "Closes this page. Nothing is spent.")}.get(tok)

    def paint(self, hover=None):
        import grindline_welcome080_screens as S
        got = week(self.p, self.w)
        s = S._Sheet("Where Your Money Went", None, hover)
        d = s.dr
        start, rows, end = got if got else (self.cash, [], self.cash)
        say = f"Week {self.w}. You began with {money(start)}" + (f" and you have {money(self.cash)} now." if self.w == self.now else f" and ended with {money(end)}.")
        d.text((52, 146), say, font=S._f(38), fill=S.INK, anchor="lm")
        pages = max(1, -(-len(rows) // ROWS))
        part = rows[self.k * ROWS:(self.k + 1) * ROWS]
        half, y0, rh = ROWS // 2, 196, 58
        for i, (words, v, n) in enumerate(part):
            x0 = 48 if i < half else S.W // 2 + 12
            x1 = x0 + S.W // 2 - 60
            y = y0 + (i % half) * rh
            d.rounded_rectangle((x0, y, x1, y + rh - 6), 10, fill=S.WARM if i % 2 else (255, 253, 244))
            t = words + (f" ({n} times)" if n > 1 else "")
            sum_ = ("+" if v > 0 else "") + (money(v) if abs(v) >= .5 else "$0")
            f = S._f(30, "ExtraBold")
            d.text((x1 - 16, y + (rh - 6) / 2), sum_, font=f, fill=S.GREEN if v > 0 else (166, 40, 40), anchor="rm")
            room = x1 - 16 - d.textlength(sum_, font=f) - 24 - (x0 + 16)
            px = 30
            while px > 24 and d.textlength(t, font=S._f(px, "SemiBold")) > room:
                px -= 1
            while d.textlength(t, font=S._f(px, "SemiBold")) > room and len(t) > 8:
                t = t[:-2].rstrip() + "…"
            d.text((x0 + 16, y + (rh - 6) / 2), t, font=S._f(px, "SemiBold"), fill=S.INK, anchor="lm")
        if not rows:
            d.text((S.W / 2, 480), "No money has moved yet this week.", font=S._f(40), fill=S.INK, anchor="mm")
        else:
            up, down = sum(r[1] for r in rows if r[1] > 0), sum(r[1] for r in rows if r[1] < 0)
            d.text((S.W - 52, 146), f"In {money(up)}   Out {money(-down)}", font=S._f(34, "ExtraBold"), fill=S.INK, anchor="rm")
        s.btn((48, 1000, 330, 1076), "My stats", "stats")
        ws = weeks(self.p)
        if self.w - 1 in ws:
            s.btn((360, 1000, 642, 1076), f"Week {self.w - 1}", "earlier")
        if self.w < self.now:
            s.btn((662, 1000, 944, 1076), f"Week {self.w + 1}", "later")
        if pages > 1:
            s.btn((974, 1000, 1290, 1076), f"More ({self.k + 1} of {pages})", "rest")
        s.btn((1310, 1000, S.W - 48, 1076), "Back to the table", "next", primary=True, px=34)
        return s.im, s.hits

    def click(self, tok):
        if tok == "earlier":
            self.w, self.k = self.w - 1, 0
        elif tok == "later":
            self.w, self.k = self.w + 1, 0
        elif tok == "rest":
            n = len((week(self.p, self.w) or (0, [], 0))[1])
            self.k = (self.k + 1) % max(1, -(-n // ROWS))
        elif tok == "stats":
            return "stats"
        elif tok in ("", "next"):
            return "back"
        return None

    esc = "next"                    # the Escape key presses this one

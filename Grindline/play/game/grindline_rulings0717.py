#!/usr/bin/env python3
"""GRINDLINE 0.7.17: the rules fixes. Everything here is off unless grindline_play.R17 holds the "rulings" part, so a season
that was started with older rules plays exactly as it did.

How the other files use it
    import grindline_rulings0717 as RL
    r = RL.on()                 the part, or None under the old rules
    RL.roll(p, rng, 6, title, text)   a die that belongs to a seat: asks a player who rolls their own dice
Numbers and switches: grindline_rulings0717.json. OVERRIDES changes a "measured" switch for bot tables only.

A. One-time and three-play cards, one haggle and one wheel spin a week, rent on the dearest home held, Barnaby's pair, the
   Loft at its price.
B. "measured" rules, each with its own switch: win_hold, story_rivals_wait, master_squeeze, shares_cover_rent, spread_climb,
   full_meter_pays, polymath.
C. No repeated headline or city event, seat dice, plain words where a rule was silent.
D. Two desk windows: "deeds" (the 12 District Deeds) and "home_life" (pets and memberships).
E. The property perks that were only numbers in grindline_property_improvements.json.
"""
from __future__ import annotations

import sys

FILE = "grindline_rulings0717.json"
OVERRIDES = {}          # {"win_hold": False} or {"polymath": {"min_bankroll": 80}}, for tools/bots_0717.py


def experience(gp, p, n):
    """0.9.0: Experience is kept with the career (grindline076). The fair wrote it on the player, where nothing reads it."""
    g = getattr(gp, "G076", None)
    if g is not None and getattr(g, "roles", None) is not None:
        g.roles.add_exp(p, int(n))


def build(rules):
    import grindline_rules0717 as R
    return Rulings(rules, R.load_json(FILE, rules.here))


def on():
    """The rulings part of the season that is being played, or None (old rules, or no season)."""
    gp = sys.modules.get("grindline_play")
    r17 = getattr(gp, "R17", None) if gp is not None else None
    return r17.get("rulings") if r17 is not None else None


def clout_of(card):
    """What a network card gives. NetRunner, 0.7.18: a card that prints no Clout gives none (Ask for the Raise and
    Recruiter Calls You gave 6 that nobody was told of). Older seasons keep the 6."""
    c, rl = card or {}, on()
    return int(c.get("clout", 0 if rl is not None and rl.is_on("class_pays") else 6) or 0)


def full_words(p, k):
    """0.8.1 (Gandor, 12-22 20:15): Joy said "full" at 63 of 100. A home has a limit, so that is what the words say."""
    if k == "joy":
        g = on().gp.PLAY
        if p.meters(on().data, g.get("prices") or {}, g.get("deeds_by_id") or {})["joy"] < 100:
            return "Joy is at your home's limit"
    return {"joy": "Your Joy is full", "clout": "Your Clout is full", "cred": "Your Credentials are full"}[k]


def over(p, joy=0, clout=0, cred=0, bought=False):
    """0.8.0 step 3 (Oracle, week 6): a coffee, a stall, a square's luck: what does not fit on a full meter is paid out,
    here as with cards. Call it before the points are added. Nothing under older rules."""
    rl = on()
    if bought and rl is not None and rl.is_on("bought_pays_nothing"):
        return rl.unfit(p, {"joy": joy, "clout": clout, "cred": cred})
    if rl is not None and rl.is_on("coffee_pays_out"):
        rl.spill(p, {"joy": joy, "clout": clout, "cred": cred})
    return ""


def money(v):
    v = int(round(v))
    return f"-${-v:,}" if v < 0 else f"${v:,}"


def live(p):
    gp = sys.modules.get("grindline_play")
    return bool(gp is not None and getattr(p, "human", False) and gp.PLAY.get("on") and not gp.PLAY.get("auto"))


def roll(p, rng, sides, title, text):
    """A die that belongs to one seat. The old rules, the rivals and system dice draw it as before."""
    gp = sys.modules.get("grindline_play")
    if on() is None or gp is None or not hasattr(gp, "own_roll"):
        return rng.randint(1, int(sides))
    return gp.own_roll(p, rng, sides, title, text)


def after_roll(p, title, line):
    """What the player's own die did. With own dice it opens a small window, so the answer is never missed."""
    gp = sys.modules.get("grindline_play")
    if on() is None or not live(p) or not line:
        return
    if gp.PLAY.get("dice") == "own":
        gp.tell(p, title, [line])
    else:
        gp.say("   " + line)


class Rulings:
    def __init__(self, rules, doc):
        self.r, self.gp, self.data, self.doc = rules, rules.gp, rules.data, doc
        self.diff = "story" if rules.family else rules.diff
        self.mode = (self.data.get("meta") or {}).get("mode_id") or "standard_36"
        self.m = {}
        for k, v in doc["measured"].items():
            if isinstance(v, dict):
                self.m[k] = dict(v)
                o = OVERRIDES.get(k)
                if isinstance(o, dict):
                    self.m[k].update({"on": True}, **o)
                elif o is not None:
                    self.m[k]["on"] = bool(o)
        import grindline_rules0717 as R
        olds = [t for t, since in (("before_0810", "0.8.1"), ("before_0803", "0.8.0-3"), ("before_0800", "0.8.0"), ("before_0718", "0.7.18"), ("before_r2", "0.7.17r2")) if not R.at_least(getattr(rules, "edition", None), since)]
        for t in olds:                                           # a season saved in an older build is played back with its own numbers
            for k, v in (doc.get(t) or {}).items():
                if isinstance(v, dict):
                    self.m[k] = {**self.m.get(k, {}), **v}
        for k, v in OVERRIDES.items():          # "deeds.most_you_can_hold": 3, for a measurement
            part, _, name = str(k).partition(".")
            if name and isinstance(self.doc.get(part), dict):
                self.doc = {**self.doc, part: {**self.doc[part], name: v}}
            elif name and part in self.m:
                self.m[part][name] = v
        self.week = 0
        self.plays = {}              # (seat, card id) -> times played
        self.home = {}               # seat -> dearest home (index) held since the last rent day
        self.subs = {}               # seat -> memberships held since the last rent day
        self.shop_week = {}          # (what, shop) -> week it was last done
        self.city = []               # the last city events
        self.bought_deed = {}        # seat -> week
        self.done_act = {}           # (what, seat or lot, act)
        self.tax_skip = set()        # seats the Tax Collector owes a night's sleep
        self.spilled = {}            # seat -> dollars from full meters, this week
        self.over, self.over_pay = {}, 0          # what did not fit since the last window you saw
        self.nofit = []                           # 0.8.1: the same, for what a square gave and a full meter lost
        self.new080 = R.at_least(getattr(rules, "edition", None), "0.8.0")
        self.new3 = R.at_least(getattr(rules, "edition", None), "0.8.0-3")
        self.gm094 = dict(self.doc.get("gm094") or {})
        self._setup()

    def mends_094(self):
        """True when 0.9.4 Step 3 mends are active for this season; False for older editions and pre-0.9.4 saves."""
        play = getattr(self.gp, "PLAY", None) or {}
        if "mends_094" in play:
            return bool(play["mends_094"])
        if "keepsakes_094" in play and not play["keepsakes_094"]:
            return False
        if "act4_093" in play and not play["act4_093"]:
            return False
        if "deck_85" in play and not play["deck_85"]:
            return False
        import grindline_rules0717 as R
        return R.at_least(getattr(self.r, "edition", None), R.EDITION)

    # ------------------------------------------------------------------ switches
    def is_on(self, k):
        return bool((self.m.get(k) or {}).get("on"))

    def by_mode(self, table):
        return table.get(self.mode, table.get("standard_36")) if isinstance(table, dict) else table

    def _setup(self):
        """Season numbers that other files read from the data. The files on disk stay as they are."""
        wc = self.data.get("win_conditions") or {}
        meta = self.data.get("meta") or {}
        if self.is_on("polymath") and "polymath" in wc:
            wc["polymath"]["min_bankroll"] = self.m["polymath"]["min_bankroll"]
        if self.is_on("spread_climb") and meta.get("rules_060"):
            t = meta["rules_060"]["tier_open_week"] = dict(meta["rules_060"]["tier_open_week"])
            t.update(self.by_mode(self.m["spread_climb"]["tier_open_week"]))
        if self.is_on("full_money") and self.mode in self.m["full_money"]["dollars"]:
            self.gp.TUNE["bankdiv"] = int(self.m["full_money"]["dollars"][self.mode]) // 100
        deck = getattr(self.gp, "DECK", None)
        for pile in (getattr(deck, "pool", None) or {}).values():
            for c in pile if isinstance(pile, list) else []:
                if isinstance(c, dict) and c.get("text"):
                    if self.is_on("jackpots") and c.get("id") in self.m["jackpots"]["cards"]:
                        c.update(self.m["jackpots"]["cards"][c["id"]])
                    c["text"] = self.leaves_line(c.get("id"), c["text"])
        g = getattr(self.gp, "G076", None)
        if self.is_on("win_hold") and g is not None and self.mode != "endless":
            h = self.m["win_hold"]
            g.min_win_week = dict(getattr(g, "min_win_week", None) or {})
            g.min_win_week[self.mode] = int(self.by_mode(h[h.get("use") or "first_week_a_win_counts"]))

    # ------------------------------------------------------------------ hooks from R17
    def start_season(self, players, prices):
        for p in players:
            self.note_home(p)
            self.note_subs(p)

    def week_open(self, week, players):
        self.week = int(week)
        self.spilled = {}
        for p in players:
            self.note_home(p)
            self.note_subs(p)
            self._purge(p)
        self._starting_rares(players)

    def week_close(self, week, players):
        pr = getattr(self.gp, "PROPERTY", None)
        if pr is not None and getattr(pr, "ext", None) is not None:
            for p in players:
                self._property_sunday(p, pr)

    def big_sunday(self, p):
        """0.8.0 step 3 (Oracle, week 8): {name: dollars} the next 4th Sunday will take, as things stand now."""
        sold = sum(1 for q in self.gp.PLAY.get("players") or [] if getattr(q, "loft_owned", False))
        rent = float(p.monthly_rent(self.data, sold))
        subs = {s["id"]: s for s in self.data["subscriptions"]}
        out = {"rent": rent, "living costs": float(self.gp.TUNE.get("creep") or 0) * (p.tier - 1),
               "family and pets": p.kids * 150.0 + p.pets * 50.0,
               "memberships": sum(float(subs[s].get("monthly") or 0) for s in self.bill_subs(p) if s in subs),
               "debt": min(p.debt, 100.0) if p.debt > 0 else 0.0, "food": float(p.weekly_food(self.data))}
        return {k: int(round(v)) for k, v in out.items() if v >= 0.5}

    def sunday_lines(self, p):
        if not self.new3 or self.week % 4 != 3 or self.week + 1 > int((self.data.get("meta") or {}).get("max_weeks") or 24):
            return []
        b = self.big_sunday(p)
        return [f"Next Sunday the four-week bills come. Have about {money(sum(b.values()))}: " + ", ".join(f"{k} {money(v)}" for k, v in b.items()) + "."]

    def act(self, week=None):
        w = int(week or self.week or 1)
        for a in (self.data.get("meta") or {}).get("acts") or []:
            if a["weeks"][0] <= w <= a["weeks"][1]:
                return int(a["act"])
        return 1

    def _acts_last_week(self, week):
        return any(int(a["weeks"][1]) == int(week) for a in (self.data.get("meta") or {}).get("acts") or [])

    # ================================================================== A. cards that leave
    def card_used(self, p, card):
        """After a card's effects: one-time cards and worn-out signature cards leave the deck for good."""
        cid = card.get("id") if isinstance(card, dict) else None
        if cid in self.doc["one_time_cards"]:
            self._leave(p, card)
            if live(p):
                self.gp.say(f"   {card.get('name')} is a one-time card. It leaves your deck; what it pays stays.")
            return
        most = self.doc["plays_each"].get(cid)
        if most:
            k = (id(p), cid)
            self.plays[k] = self.plays.get(k, 0) + 1
            left = int(most) - self.plays[k]
            if live(p):
                self.gp.say(f"   {card.get('name')}: " + (f"{left} play{'s' if left != 1 else ''} left." if left > 0
                                                          else "that was its last play. It leaves your deck; what it pays stays."))
            if left <= 0:
                self._leave(p, card)
                self._purge(p)

    def _leave(self, p, card):
        for pile in (p.hand, p.discard, p.deck):
            for i, c in enumerate(pile):
                if c is card:
                    pile.pop(i)
                    return

    def _purge(self, p):
        """A second copy (from a second promotion) of a card that has had all its plays."""
        for cid, most in self.doc["plays_each"].items():
            if self.plays.get((id(p), cid), 0) >= int(most):
                for pile in (p.hand, p.discard, p.deck):
                    pile[:] = [c for c in pile if c.get("id") != cid]

    def plays_left(self, p, cid):
        most = self.doc["plays_each"].get(cid)
        return None if not most else max(0, int(most) - self.plays.get((id(p), cid), 0))

    def leaves_line(self, cid, line):
        """'(one-time)' on a card that leaves the deck after one play. Says it once."""
        if cid in self.doc["one_time_cards"] and "(one-time)" not in str(line):
            return f"{str(line).rstrip('. ')} (one-time)."
        return line

    def card_line(self, p, card, line):
        """The effect line on a card, with what is true today."""
        if not isinstance(card, dict):
            return line
        left = self.plays_left(p, card.get("id"))
        if left is not None:
            return f"{str(line).rstrip('. ')}. {left} play{'s' if left != 1 else ''} left."
        base, now = card.get("cc_rare_base_cash"), card.get("cash")
        if base and now and int(base) != int(now):
            return str(line).replace(f"${int(base):,}", f"${int(now):,}")
        return line

    def _starting_rares(self, players):
        """Your two starting rares pay half in Act 1 and three quarters in Act 2. The card says what it pays now."""
        for p in players:
            if not getattr(p, "human", False):
                continue
            for pile in (p.deck, p.discard, p.hand):
                for c in pile:
                    base = c.get("cc_rare_base_cash") if isinstance(c, dict) else None
                    if not base or not c.get("text"):
                        continue
                    full = c.setdefault("_full_text", c["text"])
                    now = int(c.get("cash") or 0)
                    c["text"] = full if now == int(base) else (full.replace(f"${int(base):,}", f"${now:,}").rstrip()
                                                              + f" (Grows to ${int(base):,} by Act 3.)")

    # ------------------------------------------------------------------ once a week for each shop
    def shop_done(self, what, shop):
        return self.shop_week.get((what, shop)) == self.week

    def shop_mark(self, what, shop):
        self.shop_week[(what, shop)] = self.week

    # ------------------------------------------------------------------ the dearest of the four weeks
    def note_home(self, p):
        self.home[id(p)] = max(int(self.home.get(id(p), 0)), int(p.housing_idx))

    def note_subs(self, p):
        self.subs.setdefault(id(p), set()).update(s for s in p.subscriptions if s in ("gym", "insurance", "fiber"))

    def rent_home(self, p):
        """The home this month's rent is for: the dearest one held since the last rent day."""
        return max(int(p.housing_idx), int(self.home.get(id(p), 0)))

    def bill_subs(self, p):
        return set(p.subscriptions) | set(self.subs.get(id(p), ()))

    def rent_paid(self, p):
        """Rent day is over: a new four weeks starts with what the seat holds today."""
        self.home[id(p)] = int(p.housing_idx)
        self.subs[id(p)] = set()
        self.note_subs(p)
        if self.r.get("climb") is not None:
            self.r.get("climb").rent_paid(p)

    def rent_mult(self, p):
        c = self.r.get("climb")                              # 0.9.1: the rent notice in act 3 of the Climb
        return (float(self.m["master_squeeze"]["rent_mult"]) if self._squeezed(p) else 1.0) * (c.rent_mult(p) if c is not None else 1.0)

    def food_mult(self, p):
        return float(self.m["master_squeeze"]["food_mult"]) if self._squeezed(p) else 1.0

    def _squeezed(self, p):
        return self.is_on("master_squeeze") and self.diff == "master" and getattr(p, "human", False)

    def rents_that_break(self, p):
        return int(self.m["master_squeeze"]["missed_rents_that_break_you"]) if self._squeezed(p) else 2

    def loft_price(self):
        return float(next((h["buyout"] for h in self.data["housing"] if h.get("buyout")), 8000))

    # ================================================================== B. measured rules
    def rival_must_wait(self, p, week):
        """On Story a rival can't win before its week. Returns that week, or 0."""
        if not self.is_on("story_rivals_wait") or self.diff != "story" or getattr(p, "human", False) or getattr(p, "person", False) or self.mode == "endless":
            return 0
        w = int(self.by_mode(self.m["story_rivals_wait"]["first_week_a_rival_can_win"]))
        return w if week < w else 0

    def cover_rent(self, p, need, prices, what_for="the rent"):
        """Sell shares, the biggest holding first and only as many as it takes, so the rent (or the tax) is paid.
        Returns the cash raised."""
        if not self.is_on("shares_cover_rent") or need <= 0:
            return 0
        got, sold = 0, []
        for tk in sorted((t for t, n in p.portfolio.items() if n > 0 and prices.get(t, 0) > 0),
                         key=lambda t: -p.portfolio[t] * prices[t]):
            if got >= need:
                break
            n = min(int(p.portfolio[tk]), int(-(-(need - got) // prices[tk])))
            if n <= 0:
                continue
            p.portfolio[tk] -= n
            got += n * prices[tk]
            sold.append((tk, n))
        if got:
            p.cash += got
            what = ", ".join(f"{n} {t}" for t, n in sold)
            who = self.gp._short_seat_name(p)
            self.gp.record_event(p, {"type": "stock", "action": "sell", "ticker": sold[0][0], "qty": sum(n for _, n in sold),
                                     "price": prices[sold[0][0]], "total": got, "forced": True,
                                     "caption": f"{who} sold {what} to pay {what_for} (+{money(got)})."})
            if live(p):
                self.gp.tell(p, f"Shares sold to pay {what_for}",
                             [f"You were {money(need)} short for {what_for}, so the game sold {what} for {money(got)}."])
        return got

    def tax_base(self, p):
        """What the Tax Collector counts: cash, and shares too."""
        cash = max(0.0, float(p.cash))
        s = self.m.get("shares_cover_rent") or {}
        if not s.get("on") or not s.get("tax_collector_counts_shares"):
            return cash
        return cash + max(0.0, float(p.portfolio_value(self.gp.PLAY.get("prices") or {})))

    # ---- a full meter spills over
    def pays_when_full(self):
        return self.is_on("full_meter_pays")

    def room(self, p, kind):
        """How many more points this meter can show (Joy and Clout count everything that feeds them)."""
        if kind == "cred":
            return max(0, 100 - int(p.credentials))
        g = self.gp.PLAY
        data = self.data
        gear = [x for x in data["gear"] if x["id"] in p.gear and not p.gear[x["id"]]["mortgaged"]]
        if kind == "clout":
            total = data["tiers"][p.tier - 1]["clout_floor"] + min(30, p.standing) + sum(x.get("clout", 0) for x in gear)
            return max(0, min(30 - min(30, int(p.standing)), 100 - total))
        joy = p.meters(data, g.get("prices") or {}, g.get("deeds_by_id") or {})["joy"]
        return max(0, min(100 - joy, 25 - int(p.bonus_joy)))

    def give(self, p, joy=0, clout=0, low=-10):
        """An event or a traveller gives or takes points: the same ceilings as the cards, and what does not fit is paid
        out. False under the older rules, where the caller does it the old way."""
        if not self.is_on("one_joy_ceiling"):
            return False
        self.spill(p, {"joy": joy, "clout": clout})
        if joy:
            now = int(p.bonus_joy)
            p.bonus_joy = max(min(now, low), min(25, now + int(joy)))
        if clout:
            p.standing = max(0, min(30, int(p.standing) + int(clout)))
        return True

    def spill(self, p, points, rooms=None):
        """points: {"cred": 7, "joy": 2, "clout": 6} a card gives. rooms: room() of each, taken before it was played.
        Every point that did not fit is worth $10. Returns the dollars."""
        if not self.pays_when_full():
            return 0
        over, each = 0, {}
        for k, v in points.items():
            if v and v > 0:
                n = max(0, int(v) - int((rooms or {}).get(k, self.room(p, k))))
                over += n
                if n:
                    each[k] = n
        if over <= 0:
            return 0
        pay = over * int(self.m["full_meter_pays"]["dollars_a_point"])
        p.cash += pay
        self.spilled[id(p)] = self.spilled.get(id(p), 0) + pay
        if live(p):
            self.gp.say(f"   {over} point{'s' if over != 1 else ''} would not fit on a full meter: +{money(pay)} instead.")
            for k, n in each.items():
                self.over[k] = self.over.get(k, 0) + n
            self.over_pay += pay
        return pay

    def unfit(self, p, points, keep=False):
        """0.8.1 (Gandor, 12-22 20:15): what a shop, a stall or a square gives past the limit is not paid. The words that
        say so, with a space in front. keep: the next window or hint says them."""
        out = []
        for k, v in points.items():
            if v and v > 0:
                n = min(int(v), self.room(p, k))
                if n < int(v):
                    out.append(full_words(p, k) + (f", so {n} of the {int(v)} fit." if n else ": nothing more."))
        if keep and out and live(p):
            self.nofit += [x for x in out if x not in self.nofit]
        return "".join(" " + x for x in out)

    def lost_words(self):
        w, self.nofit = " ".join(self.nofit), []
        return w

    def take_over(self):
        """0.8.0 (Oracle): (points that did not fit since the last window, one line that says so). Asking empties it."""
        each, pay = self.over, self.over_pay
        lost = self.lost_words()
        self.over, self.over_pay = {}, 0
        if not each or not self.new080:
            return each, lost
        names = {"joy": "Joy", "clout": "Clout", "cred": "Credentials"}
        ks = [k for k in names if each.get(k)]
        full = " and ".join(names[k] for k in ks)
        n = " and ".join(f"{each[k]} {names[k] if k != 'cred' or each[k] != 1 else 'Credential'}" for k in ks)
        me = self.gp.PLAY.get("me")
        if self.is_on("bought_pays_nothing") and ks == ["joy"] and me is not None and full_words(me, "joy") != "Your Joy is full":
            return each, f"Joy is at your home's limit, so {n} came as {money(pay)}." + (" " + lost if lost else "")
        return each, f"Your {full} {'is' if len(ks) == 1 and ks[0] != 'cred' else 'are'} full, so {n} came as {money(pay)}." + (" " + lost if lost else "")

    def points_of(self, act, card, study=0, nx=None):
        """What one play gives to Credentials, Joy and Clout, before any meter is full."""
        c = card if isinstance(card, dict) else {}
        out = {"cred": 0, "joy": 0, "clout": 0}
        if act == "study":
            out["cred"] = int(study)
            if self.is_on("class_pays"):
                out["clout"], out["joy"] = int(c.get("clout", 0) or 0), int(c.get("joy", 0) or 0)
        elif act == "network":
            out["clout"] = clout_of(c) + int((nx or {}).get("network_clout", 0) if nx else 0)
            out["joy"], out["cred"] = int(c.get("joy", 0)), int(c.get("cred", 0))
        elif act in ("signature", "perk", "hustle", "rest", "shift"):
            for k in out:
                out[k] = int(c.get(k, 0) or 0)
            if act == "shift":
                out["clout"] += 1
        return out

    def clout_top(self, p):
        """The most the Clout meter can show in this job, with the gear worn today."""
        gear = sum(x.get("clout", 0) for x in self.data["gear"] if x["id"] in p.gear and not p.gear[x["id"]]["mortgaged"])
        return min(100, self.data["tiers"][p.tier - 1]["clout_floor"] + 30 + gear)

    def clout_line(self, p, points):
        """What a Clout card says when the meter is full."""
        top = self.clout_top(p)
        why = "Clout is full" if top >= 100 else f"Clout is full at {top} until your next promotion"
        pay = int(points) * int(self.m["full_meter_pays"]["dollars_a_point"]) if self.pays_when_full() else 0
        return f"{why}. " + (f"Pays {money(pay)} and counts as your Clout card" if pay else "It still counts as your Clout card")

    # ================================================================== C. no repeats
    def city_event(self, rng, pool):
        """This week's city event: never one of the last four."""
        last = self.city[-int(self.doc["no_repeat_within"]):]
        if self.is_on("mom_once") and "ev_mom" in self.city:
            last = last + ["ev_mom"]
        fresh = [e for e in pool if e["id"] not in last] or pool
        e = rng.choice(fresh)
        self.city.append(e["id"])
        return e

    def stand_in(self, rng, pool):
        """The event that comes when another falls through. Gandor, 12-22 17:59: it reads the no-repeat list, and is written into it."""
        if not self.is_on("stand_in_rests"):
            return rng.choice(pool)
        last = self.city[-int(self.doc["no_repeat_within"]):]
        if self.is_on("mom_once") and "ev_mom" in self.city:
            last = last + ["ev_mom"]
        e = rng.choice([e for e in pool if e["id"] not in last] or pool)
        self.city.append(e["id"])
        return e

    def windfall(self, ev):
        """Dollars a point. Gandor, 12-22 17:59: Algorithmic Windfall pays $50, not $80."""
        return int(self.m["windfall_pays"]["dollars"]) if ev.get("id") == "ev_windfall" and self.is_on("windfall_pays") else ev.get("spin_mult")

    def jackpot_line(self, card_id):
        return (self.m["jackpots"]["cards"].get(card_id) or {}).get("text", "") if self.is_on("jackpots") else ""

    def last_headlines(self, news):
        ids = [i for _, i in getattr(news, "log", [])][-int(self.doc["no_repeat_within"]):]
        if getattr(news, "peeked", None):
            ids.append(news.peeked.get("id"))
        return set(ids)

    # ================================================================== D. deeds, pets, memberships
    def desk_options(self, p, ctx=None):
        n = len(p.deeds)
        bits = ([f"{p.pets} pet{'s' if p.pets != 1 else ''}"] if p.pets else []) + \
               ([f"{len(p.subscriptions)} membership{'s' if len(p.subscriptions) != 1 else ''}"] if p.subscriptions else [])
        out = []
        if self.doc["deeds"].get("on_sale"):
            out.append({"key": "deeds", "letter": "d", "label": "Deeds", "hours": 0, "disabled": False, "reason": None,
                        "note": f"You own {n} of 12" if n else "Buy a place that pays you"})
        return out + [
                {"key": "home_life", "letter": "h", "label": "Home Life", "hours": 0, "disabled": False, "reason": None,
                 "note": ("You have " + ", ".join(bits)) if bits else "none yet"}]

    def desk(self, p, kind, ctx):
        if kind == "deeds":
            return self._deeds(p, ctx or {})
        if kind == "home_life":
            return self._home_life(p, ctx or {})
        return None

    def _ask(self, menu, prompt):
        gp = self.gp
        gp.set_menu(menu)
        try:
            self.r.say(f" {menu['title'].upper()}  {menu['subtitle']}")
            for o in menu["options"]:
                if o.get("key"):
                    self.r.say(f"   {o['key']}. {o['button_label']}" + (f"  [{o['disabled_reason']}]" if o.get("disabled") else ""))
            try:
                return str(self.r.ask(prompt) or "").strip().lower()
            except EOFError:
                return ""
        finally:
            gp.set_menu(None)

    @staticmethod
    def _leave_option(label="Close"):
        return {"key": "", "label": label, "button_label": label, "cost": "", "effect": "", "disabled": False,
                "disabled_reason": None, "category": "leave"}

    def deed_owner(self, ctx, did):
        return (ctx.get("deed_owners") or {}).get(did)

    def _set_of(self, district):
        return [d for d in self.data["deeds"] if d["district"] == district]

    def _deed_words(self, d):
        """What a deed does, in short sentences."""
        w = f"Pays you {money(d['passive_mo'])} every 4 weeks. A rival who stops there pays you {money(self.doc['deeds']['stop_fee'])}."
        if d.get("residential"):
            w += f" Rivals who live in {d['district']} pay their rent to you."
        return w

    def deed_rows(self, p, ctx):
        """One row for each of the 12 deeds, for a window that draws its own table."""
        rows = []
        for d in self.data["deeds"]:
            o = self.deed_owner(ctx, d["id"])
            mine = o is p
            rows.append({"id": d["id"], "name": d["name"], "district": d["district"], "price": d["cost"], "income": d["passive_mo"],
                         "stop_fee": self.doc["deeds"]["stop_fee"], "homes": bool(d.get("residential")), "yours": mine,
                         "owner": None if o is None else ("You" if mine else self.gp._short_seat_name(o)),
                         "mortgaged": bool(mine and p.deeds[d["id"]]["mortgaged"]),
                         "have_in_set": sum(1 for x in self._set_of(d["district"]) if self.deed_owner(ctx, x["id"]) is p),
                         "set_size": len(self._set_of(d["district"]))})
        return rows

    def _deed_block(self, p, d, ctx):
        o = self.deed_owner(ctx, d["id"])
        if o is not None:
            return f"{self.gp._short_seat_name(o)} owns it"
        if len(p.deeds) >= int(self.doc["deeds"]["most_you_can_hold"]):
            return f"You hold {len(p.deeds)}, the most allowed"
        if self.week < int(self.doc["deeds"].get("first_week_for_sale", 1)):
            return f"For sale from week {self.doc['deeds']['first_week_for_sale']}"
        if self.doc["deeds"]["one_a_week"] and self.bought_deed.get(id(p)) == self.week:
            return "One deed a week"
        if p.cash < d["cost"]:
            return f"Need {money(d['cost'] - p.cash)} more"
        return None

    def _deeds(self, p, ctx):
        dd = self.doc["deeds"]
        while True:
            opts = []
            for i, d in enumerate(self.data["deeds"], 1):
                have = sum(1 for x in self._set_of(d["district"]) if self.deed_owner(ctx, x["id"]) is p)
                goal = f"{d['district']}: you own {have} of {len(self._set_of(d['district']))}. Own all 3 and they pay double, +2 Joy every 4 weeks."
                if self.deed_owner(ctx, d["id"]) is p:
                    if p.deeds[d["id"]]["mortgaged"]:
                        back = int(round(d["cost"] * dd["pay_back_pct"]))
                        why = None if p.cash >= back else f"Need {money(back - p.cash)} more"
                        opts.append({"key": f"r{i}", "label": f"Pay back {d['name']}", "cost": money(back),
                                     "effect": f"It pays you {money(d['passive_mo'])} every 4 weeks again.", "detail": goal,
                                     "button_label": f"Pay back {d['name']} · {money(back)}", "disabled": bool(why),
                                     "disabled_reason": why, "category": "pay_back", "deed_id": d["id"], "district": d["district"]})
                    else:
                        get = int(round(d["cost"] * dd["mortgage_pct"]))
                        opts.append({"key": f"m{i}", "label": f"Mortgage {d['name']}", "cost": f"+{money(get)}",
                                     "effect": f"Cash now. It pays you nothing until you pay back {money(d['cost'] * dd['pay_back_pct'])}.",
                                     "detail": goal, "button_label": f"Mortgage {d['name']} · +{money(get)} now",
                                     "disabled": False, "disabled_reason": None, "category": "mortgage", "deed_id": d["id"],
                                     "district": d["district"]})
                else:
                    why = self._deed_block(p, d, ctx)
                    opts.append({"key": f"b{i}", "label": d["name"], "cost": money(d["cost"]), "effect": self._deed_words(d),
                                 "detail": goal, "button_label": f"{d['name']} · {money(d['cost'])} · {money(d['passive_mo'])} every 4 weeks",
                                 "disabled": bool(why), "disabled_reason": why, "category": "buy", "deed_id": d["id"],
                                 "district": d["district"]})
            opts.append(self._leave_option())
            a = self._ask({"id": "desk_deeds", "title": "District Deeds",
                           "subtitle": f"A deed pays you every 4 weeks, and {money(dd['stop_fee'])} each time a rival stops there. Own all 3 in one "
                                       f"district and they pay double, with +2 Joy. Buy one a week and hold up to {dd['most_you_can_hold']}.",
                           "input_mode": "buttons", "options": opts, "rows": self.deed_rows(p, ctx)}, " Which deed? ")
            hit = next((o for o in opts if o["key"] and o["key"] == a and not o["disabled"]), None)
            if hit is None:
                return 0
            d = next(x for x in self.data["deeds"] if x["id"] == hit["deed_id"])
            if hit["category"] == "buy":
                p.cash -= d["cost"]
                p.deeds[d["id"]] = {"mortgaged": False}
                ctx["deed_owners"][d["id"]] = p
                self.bought_deed[id(p)] = self.week
                self.r.say(f" You own {d['name']}. {self._deed_words(d)}")
                self.gp.record_event(p, {"type": "buy", "category": "deed", "item_id": d["id"], "item": d["name"], "price": d["cost"],
                                         "manual": True, "caption": f"You bought {d['name']} (-{money(d['cost'])})."})
            elif hit["category"] == "mortgage":
                get = int(round(d["cost"] * dd["mortgage_pct"]))
                p.deeds[d["id"]]["mortgaged"] = True
                p.cash += get
                self.r.say(f" {d['name']} is mortgaged: +{money(get)}. It pays you nothing until you pay it back.")
            else:
                back = int(round(d["cost"] * dd["pay_back_pct"]))
                p.cash -= back
                p.deeds[d["id"]]["mortgaged"] = False
                self.r.say(f" {d['name']} is all yours again (-{money(back)}).")

    def _home_life(self, p, ctx):
        h = self.doc["home_life"]
        subs = {s["id"]: s for s in self.data["subscriptions"]}
        gp = self.gp
        while True:
            opts = []
            why = f"{h['most_pets']} pets is a full house" if p.pets >= int(h["most_pets"]) else None
            words = f"+{h['pet_joy']} Joy. Food and vet cost {money(h['pet_monthly'])} every 4 weeks. Clears 1 clutter card every 4 weeks."
            for key, nm in (("cat", "cat"), ("dog", "dog")):
                opts.append({"key": key, "label": f"Adopt a {nm}", "cost": f"{money(h['pet_monthly'])} every 4 weeks", "effect": words,
                             "button_label": f"Adopt a {nm} · +{h['pet_joy']} Joy · {money(h['pet_monthly'])} every 4 weeks",
                             "disabled": bool(why), "disabled_reason": why, "category": "buy", "pet": nm})
            food = self._food_without_box(p)
            f = h["fiber"]
            lines = {"mealkit": (f"{money(subs['mealkit']['weekly'])} a week",
                                 f"Replaces your food bill ({money(food)} a week now). You never get a Hangry card."),
                     "fiber": (f"{money(subs['fiber']['monthly'])} every 4 weeks",
                               f"From Tier {f['from_tier']} you work from home sometimes: +{f['hours_a_week']} hours a week."),
                     "gym": (f"{money(subs['gym']['monthly'])} every 4 weeks",
                             "When more than a fifth of your deck is clutter, you spend 4 hours there and 1 clutter card goes."),
                     "insurance": (f"{money(subs['insurance']['monthly'])} every 4 weeks",
                                   "Pays when bad luck costs you money, hours or Joy. A 1 on a d6 means it does not.")}
            short = {"mealkit": "all your food, no Hangry cards", "fiber": f"+{f['hours_a_week']} hours a week from Tier {f['from_tier']}",
                     "gym": "clears clutter cards", "insurance": "pays when bad luck hits"}
            if self.is_on("one_insurance_desk"):
                lines.pop("insurance")                  # sold at the insurance desk, with the three small policies
            for sid, (cost, eff) in lines.items():
                have = sid in p.subscriptions
                nm = subs[sid]["name"]
                opts.append({"key": sid, "label": f"{'Cancel' if have else 'Join'} {nm}", "cost": cost, "effect": eff,
                             "button_label": f"{'Cancel' if have else 'Join'} {nm} · {cost} · {short[sid]}", "disabled": False,
                             "disabled_reason": None, "category": "cancel" if have else "join", "membership": sid, "yours": have})
            opts.append(self._leave_option())
            a = self._ask({"id": "desk_home_life", "title": "Home Life",
                           "subtitle": "Pets and memberships. No hours needed. A membership you cancel is still billed for this month.",
                           "input_mode": "buttons", "options": opts}, " Which one? ")
            hit = next((o for o in opts if o["key"] and o["key"] == a and not o["disabled"]), None)
            if hit is None:
                return 0
            if hit.get("pet"):
                p.pets += 1
                p.pet_kinds = list(getattr(p, "pet_kinds", [])) + [hit["pet"]]
                self.r.say(f" Your new {hit['pet']} already picked its favorite chair. +{h['pet_joy']} Joy.")
                gp.record_event(p, {"type": "buy", "category": "pet", "item_id": hit["pet"], "item": f"a {hit['pet']}", "price": 0,
                                    "manual": True, "caption": f"You adopted a {hit['pet']} (+{h['pet_joy']} Joy)."})
                continue
            sid = hit["membership"]
            if hit["category"] == "cancel":
                p.subscriptions.discard(sid)
                self.r.say(f" You cancelled {subs[sid]['name']}." + ("" if sid == "mealkit" else " This month is still billed."))
            else:
                p.subscriptions.add(sid)
                self.note_subs(p)
                self.r.say(f" You joined {subs[sid]['name']}: {hit['cost']}.")

    def _food_without_box(self, p):
        had = "mealkit" in p.subscriptions
        p.subscriptions.discard("mealkit")
        v = p.weekly_food(self.data)
        if had:
            p.subscriptions.add("mealkit")
        return v

    def hours(self, p):
        """Fiber: hours saved by working from home."""
        f = self.doc["home_life"]["fiber"]
        return int(f["hours_a_week"]) if "fiber" in p.subscriptions and p.tier >= int(f["from_tier"]) else 0

    def no_hangry(self, p):
        return bool(self.doc["home_life"]["mealkit_no_hangry"] and "mealkit" in p.subscriptions)

    # ================================================================== E. property perks
    def _ext(self):
        pr = getattr(self.gp, "PROPERTY", None)
        return (pr, pr.ext) if pr is not None and getattr(pr, "ext", None) is not None else (None, None)

    def _effect(self, ext, aid, key):
        return ((ext.add.get(aid) or {}).get("effects") or {}).get(key)

    def _lots_with(self, aid, p=None):
        pr, ext = self._ext()
        if ext is None:
            return []
        return [l for l in pr.lots if pr.owner.get(l["id"]) is not None and (p is None or pr.owner.get(l["id"]) is p)
                and ext.has(l, aid)]

    def counter_price(self, p, price):
        """Your own Corner Shop takes 10% off the Herald's counters."""
        pr, ext = self._ext()
        if ext is None or not self._lots_with("corner_shop", p):
            return price
        return int(round(price * (1 - float(self._effect(ext, "corner_shop", "owner_counter_discount_pct") or 0))))

    def district_value(self, lot):
        """Murals lift every lot in their district by 3% each, two at most."""
        pr, ext = self._ext()
        if ext is None:
            return 1.0
        n = sum(1 for l in self._lots_with("mural") if l["district"] == lot["district"])
        most = int((ext.rules.get("caps") or {}).get("garden_district_aura_max_stacks", 2))
        return 1.0 + float(self._effect(ext, "mural", "district_value_pct") or 0) * min(n, most)

    def ice_cream_off(self, sq):
        """$5 off when the truck stands within two squares of a Community Garden."""
        pr, ext = self._ext()
        if ext is None:
            return 0
        d = self._effect(ext, "community_garden", "ice_cream_discount_within") or {}
        near = any(pr.board.dist(int(l["square"]), int(sq)) <= int(d.get("radius", 2)) for l in self._lots_with("community_garden")
                   if l.get("square") is not None)
        return int(d.get("amount", 5)) if near else 0

    def shop_tickets(self, seat, lot):
        """Weekly Draw tickets at a Corner Shop. The owner keeps $2 of each ticket a visitor buys."""
        pr, ext = self._ext()
        lt = getattr(self.gp, "LOTTERY", None)
        if ext is None or lt is None or not ext.has(lot, "corner_shop") or lt.can_buy(seat) <= 0:
            return
        owner = pr.owner.get(lot["id"])
        if live(seat):
            lt.offer(seat, self.gp.set_menu, where=pr.lot_name(lot), shop_owner=owner)
        elif owner is not seat and seat.cash >= 600 and lt.buy(seat, int(self.doc["property"]["shop_visitor_buys_a_ticket"]), shop_owner=owner):
            cut = int((self._effect(ext, "corner_shop", "sells_lottery_tickets") or {}).get("owner_cut_per_ticket", 2))
            line = f"{pr._who(seat)} bought a Weekly Draw ticket at {pr.lot_name(lot)} (+{money(cut)} for {'you' if live(owner) else pr._who(owner)})."
            pr.log.append((self.week, line))

    def _once(self, what, who):
        """True the first time in an act."""
        k = (what, who, self.act())
        if k in self.done_act:
            return False
        self.done_act[k] = self.week
        return True

    def used(self, what, who):
        return (what, who, self.act()) in self.done_act

    def party_options(self, p, rem=None):
        """Buttons in Your Properties: the rooftop party and the Villa weekend, once an act each."""
        pr, ext = self._ext()
        out = []
        if ext is None:
            return out
        decks = self._lots_with("rooftop_deck", p)
        if decks:
            e = self._effect(ext, "rooftop_deck", "rooftop_party") or {}
            why = "Once an act" if self.used("party", id(p)) else (f"Needs {e['hours']}h" if rem is not None and rem < e["hours"] else None)
            words = f"+{e['joy']} Joy, +{e['clout']} Clout, and one rival stops being angry with you."
            out.append({"key": "party", "label": f"Host a rooftop party ({e['hours']}h): {words}", "button_label": f"Rooftop party ({e['hours']}h)",
                        "effect": words, "cost": f"{e['hours']}h", "disabled": bool(why), "disabled_reason": why, "category": "party",
                        "lot_id": decks[0]["id"]})
        villas = self._lots_with("villa", p)
        if villas:
            w = ((ext.sig.get("villa") or {}).get("special") or {}).get("villa_weekend") or {}
            why = "Once an act" if self.used("villa_weekend", id(p)) else None
            v_clear = int(w["burnout_clear"]) + self._villa_winter_bonus(int(w["burnout_clear"]))
            words = f"Clears up to {v_clear} Burnout, +{w['joy']} Joy. The Villa earns no rent money this Sunday."
            out.append({"key": "villa", "label": f"Villa weekend (0h): {words}", "button_label": "Villa weekend (0h)", "effect": words,
                        "cost": "0h", "disabled": bool(why), "disabled_reason": why, "category": "villa_weekend", "lot_id": villas[0]["id"]})
        return out

    def host_party(self, p):
        pr, ext = self._ext()
        e = self._effect(ext, "rooftop_deck", "rooftop_party") or {}
        if not self._once("party", id(p)):
            return 0
        p.bonus_joy = max(-25, min(25, p.bonus_joy + int(e["joy"])))
        p.standing = max(0, min(30, p.standing + int(e["clout"])))
        friend = self.end_grudge(p)
        line = f"You hosted a rooftop party: +{e['joy']} Joy, +{e['clout']} Clout." + (f" {friend} is not angry with you any more." if friend else "")
        self.r.say(" " + line)
        self.gp.record_event(p, {"type": "property", "kind": "party", "caption": line})
        return int(e["hours"])

    def _villa_winter_bonus(self, base_clear):
        if int(base_clear) <= 0 or not self.gp.PLAY.get("villa_winter", True):      # a season from before 0.8.4 keeps its own rule
            return 0
        seasons = (self.r.get("seasons") if hasattr(self.r, "get") else None) or getattr(self.gp, "SEASONS", None)
        if seasons is None:
            return 0
        rc_fn = getattr(seasons, "rest_clear", None)
        if callable(rc_fn):
            try:
                return max(0, int(rc_fn(self.week)))
            except TypeError:
                return max(0, int(rc_fn()))
            except Exception:
                return 0
        if isinstance(rc_fn, (int, float)):
            return max(0, int(rc_fn))
        return 0

    def villa_weekend(self, p, lot):
        pr, ext = self._ext()
        w = ((ext.sig.get("villa") or {}).get("special") or {}).get("villa_weekend") or {}
        if not self._once("villa_weekend", id(p)):
            return 0
        base_clear = int(w["burnout_clear"])
        gone = ext._clear_burnout(p, base_clear + self._villa_winter_bonus(base_clear))
        p.bonus_joy = max(-25, min(25, p.bonus_joy + int(w["joy"])))
        self.done_act[("villa_rest", lot["id"], self.week)] = self.week
        line = f"You spent a quiet weekend at your Villa: +{w['joy']} Joy" + (f", {gone} Burnout cleared." if gone else ".")
        self.r.say(" " + line)
        self.gp.record_event(p, {"type": "property", "kind": "villa_weekend", "lot": lot["id"], "caption": line})
        return 0

    def income_mult(self, lot):
        return 0.0 if ("villa_rest", lot["id"], self.week) in self.done_act else 1.0

    def end_grudge(self, p, rival=None):
        """One rival who holds a grudge against p lets it go (or this one). Returns the name."""
        g = getattr(getattr(self.gp, "G076", None), "grudges", None)
        if g is None:
            return None
        for rid, h in list(g.hold.items()):
            if h["target"] is p and (rival is None or rid == id(rival)):
                g.hold.pop(rid, None)
                q = next((x for x in self.gp.PLAY.get("players") or [] if id(x) == rid), None)
                return self.gp._short_seat_name(q) if q is not None else "A rival"
        return None

    def bandit_stopped(self, p):
        """Neighbourhood watch: a Security Gate's neighbours stop the Bandit once an act, wherever its owner is."""
        pr, ext = self._ext()
        lots = self._lots_with("security_gate", p)
        if not lots or int(self._effect(ext, "security_gate", "neighbourhood_watch_per_act") or 0) < 1 or not self._once("watch", id(p)):
            return None
        return str((ext.text.get("neighbourhood_watch") or {}).get("blocked_line")
                   or "The neighborhood watch saw the Bandit coming and sent him away. They do that once an act.").replace("{who}", pr._who(p))

    def tax_skipped(self, p):
        if id(p) in self.tax_skip:
            self.tax_skip.discard(id(p))
            return "The Tax Collector slept well at your Bed & Breakfast. He walks past you this time."
        return None

    def headline_blocked(self, p, headline_id):
        """A Solar Roof keeps the Rolling Blackout off its owner."""
        pr, ext = self._ext()
        if ext is None or headline_id is None:
            return False
        return headline_id in (self._effect(ext, "solar_roof", "herald_counter") or []) and bool(self._lots_with("solar_roof", p))

    def draw_mult(self, p, event_id):
        pr, ext = self._ext()
        if ext is None or not self._lots_with("solar_roof", p):
            return 1
        return int((self._effect(ext, "solar_roof", "event_mult") or {}).get(event_id, 1))

    def _property_sunday(self, p, pr):
        """Act end: the Villa's Clout. Every Sunday: travellers who sleep at a Bed & Breakfast."""
        ext = pr.ext
        if self._acts_last_week(self.week):
            for l in self._lots_with("villa", p):
                sp = (ext.sig.get("villa") or {}).get("special") or {}
                n = int(sp.get("clout_each_act_end", 0)) + int(((ext.ties.get(p.path_id) or {}).get("villa") or {}).get("clout_each_act_end_add", 0))
                give = ext._clout(p, n)
                if give:
                    line = f"{pr._who(p)} threw the act's last party at the Villa: +{give} Clout."
                    pr.log.append((self.week, line))
                    self.gp.record_event(p, {"type": "property", "kind": "villa_act_end", "lot": l["id"], "caption": line})
        for l in self._lots_with("bnb", p):
            self._lodgers(p, pr, ext, l)

    def _lodgers(self, p, pr, ext, lot):
        """The nearest traveller within two squares sleeps here and leaves something behind."""
        tv = getattr(self.gp, "TRAVELLERS", None)
        if tv is None or lot.get("square") is None:
            return
        sp = (ext.sig.get("bnb") or {}).get("special") or {}
        lod = sp.get("lodging") or {}
        ids = {"tax_man": "tax_collector"}
        near = [(pr.board.dist(int(sq), int(lot["square"])), t) for t, sq in tv.pos.items() if ids.get(t, t) in lod]
        near = [x for x in near if x[0] <= int((sp.get("guests") or {}).get("traveller_radius", 2))]
        if not near:
            return
        t = min(near)[1]
        e = lod[ids.get(t, t)]
        words = ext.text.get("bnb_traveller_lodging") or {}
        key = ids.get(t, t)
        if key == "bandit":
            if ext.has(lot, "security_gate"):
                key = "bandit_gated"
                tv.pos["bandit"] = pr.board.step(int(tv.pos["bandit"]), int(e.get("if_blocked_move", 1)))
                e = {}
            else:
                key = "bandit_ungated"
        if e.get("cash"):
            p.cash += int(e["cash"])
        if e.get("joy"):
            ext._joy(p, int(e["joy"]))
        if e.get("owner_draw") and hasattr(self.gp.DECK, "S"):
            p.extra_draw_monday = int(getattr(p, "extra_draw_monday", 0)) + int(e["owner_draw"])
        if e.get("guests_mult"):
            rate = float((sp.get("guest_rate") or {}).get(lot["district"], 14)) * float(((ext.ties.get(p.path_id) or {}).get("bnb") or {}).get("guest_rate_mult", 1.0))
            n = int((sp.get("guests") or {}).get("base", 1)) + int(ext.guests.get(lot["id"], 0)) + ext._travellers_near(lot, 2)
            p.cash += int(round(min(n, int((sp.get("guests") or {}).get("cap", 4))) * rate * pr.infl())) * (int(e["guests_mult"]) - 1)
        if e.get("skip_owner_next_visit"):
            self.tax_skip.add(id(p))
        line = str(words.get(key) or f"A traveler stayed at {pr.lot_name(lot)}.")
        line = line.replace("{lot}", pr.lot_name(lot)).replace("{cash}", money(abs(int(e.get("cash", 0))))).replace("{joy}", str(e.get("joy", 0)))
        line = line.replace("Draw 1 card.", "Draw 1 more card on Monday.")
        if not live(p) and not getattr(p, "human", False):
            line = f"A traveler stayed the night at {pr._who(p)}'s {pr.lot_name(lot)}."
        pr.log.append((self.week, line))
        self.gp.record_event(p, {"type": "property", "kind": "lodger", "lot": lot["id"], "traveller": t, "caption": line})

    def monday_draw(self, p):
        n, p.extra_draw_monday = int(getattr(p, "extra_draw_monday", 0) or 0), 0
        return n

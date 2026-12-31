#!/usr/bin/env python3
"""GRINDLINE 0.7.17: the Crosstown exchange with 8 companies and 4 funds, the 401k, and Auto-Invest.

Michael's rule comes first: 3 percent of every paycheck goes in by itself, the company adds the same, and what it is
worth depends on the market. Every number is Gandor's, signed in grindline_payday0718.json (GEM-663, v3). The way prices
move is his model from GRL_market-and-401k_build_GAN_v3; it is written out here so that it sits behind the 0.7.17 rules
switch, needs no state in the save (a save is played back) and can honestly answer "what will next Monday be?".

How a week runs
  Monday   roll()          one d12 sets the city's tide, each company also moves for its own reason, old news fades,
                           the funds follow their companies
           news()          a Herald story or an event card moves one company, once a week
           after_prices()  Auto-Invest puts the player's weekly amount into the Index fund
  Week     shift_paid()    3 percent of the shift's pay goes into the 401k and the boss adds the same
  Sunday   sunday()        the 401k moves with its funds
Shown numbers: the account is kept in cents and always SHOWN in whole dollars; "up $22 this week" is the difference of two
shown numbers, so the lines on screen always add up.
"""
from __future__ import annotations

import copy
import math
import random
import re

FILE = "grindline_market0717.json"


def build(rules):
    import grindline_rules0717 as R
    mine = R.load_json(FILE, rules.here)
    return Market(rules, mine, R.load_json(mine["numbers_from"], rules.here))


def dollars(v):
    """Whole dollars, halves up, the same everywhere."""
    return int(math.floor(float(v) + 0.5))


_TIP = re.compile(r"(All five stocks|All stocks|stocks|\b[A-Z]{4}) ([+-])(\d+)%")
_WORDS0 = {}          # event id -> the window line as the file has it


def _retell(text, strength):
    """A line that says what the new market really does: "MDLP +25%" moves the price by 10 percent now."""
    t = _TIP.sub(lambda m: f"{'All stocks' if m.group(1) == 'All five stocks' else m.group(1)} {m.group(2)}{dollars(int(m.group(3)) * strength)}%", str(text or ""))
    return t.replace("All five tickers", "All eight companies")


def event_words(gp, strength=None):
    """The event windows' own lines: scaled for the new rules, or put back as they were for the old ones."""
    ev = (gp.window_text_061().get("events") or {}) if hasattr(gp, "window_text_061") else {}
    for k, w in ev.items():
        if isinstance(w, dict) and w.get("effect_line"):
            old = _WORDS0.setdefault(k, w["effect_line"])
            w["effect_line"] = old if strength is None else _retell(old, strength)


class Market:
    def __init__(self, rules, mine, signed):
        self.r, self.gp, self.data, self.doc = rules, rules.gp, rules.data, mine
        self.signed = signed
        self.m, self.k, self.auto_doc = signed["market"], signed["k401"], signed["auto_invest"]
        self.stocks, self.funds = self.m["companies"], self.m["funds"]
        self.levels = self.k["levels"]
        self.week, self.swing = 0, 6
        self.first = {k: c["base"] for k, c in list(self.stocks.items()) + list(self.funds.items())}
        self.true = {k: float(v) for k, v in self.first.items()}      # without this week's excitement
        self.last = dict(self.true)                                   # the exact price at the last roll
        self.hype = {k: 0.0 for k in self.stocks}
        self.hist = {k: [v] for k, v in self.first.items()}
        self.step = {k: 0.0 for k in self.first}                      # this Monday's exact move
        self.was = dict(self.first)                                   # the price shown last week
        self.why, self.told, self.headline = {}, set(), {}
        self._put_in_market_table()
        self._win_marks()

    # ---------------------------------------------------------------- setup
    def _put_in_market_table(self):
        """The engine, the Herald, the tape and the windows all read data["market"]["tickers"], so the new names go there.
        "base" is the usual price: the average of the last eight weeks, so "cheap" means cheap now."""
        t = {}
        for tk, c in list(self.stocks.items()) + list(self.funds.items()):
            t[tk] = {"name": c["name"], "base": c["base"], "vol": c.get("own", 0.0), "dividend": c["dividend"], "crash_drop": 0.0,
                     "kind": "fund" if tk in self.funds else "stock", "what": c["what"], "temper": self.doc["temper"][tk]}
        self.data["market"]["tickers"] = t

    def _win_marks(self):
        """One set of win marks for each season length (Gandor, win_marks). Whatever is not named stays as it is."""
        wc, meta = self.data.get("win_conditions") or {}, self.data.get("meta") or {}
        mode, tables = meta.get("mode_id") or "standard_36", [self.signed["win_marks"]]
        if getattr(self.r, "edition", None) == "0.7.17":            # saved in the first 0.7.17: its own marks
            tables.append(self.signed.get("win_marks_first_0717") or {})
        for table in tables:
            for k, v in (table.get(mode) or {}).items():
                if isinstance(v, dict) and isinstance(wc.get(k), dict):
                    wc[k].update(v)
                elif not isinstance(v, dict):
                    wc[k] = v

    def start_season(self, players, prices):
        for tk in list(prices):
            if tk not in self.first:
                prices.pop(tk)
        prices.update(self.first)
        self.retell()
        for p in players:
            for tk in self.first:
                p.portfolio.setdefault(tk, 0)
            p.k401 = self._new_acc(self.doc["rival_levels"].get(p.name) or self.k["start_level"])

    def retell(self):
        news = getattr(self.gp, "NEWS", None)
        for it in (news.headlines if news is not None else []):
            for f in ("tooltip", "dek"):
                if it.get(f):
                    it[f] = _retell(it[f], self.m["news_strength"])
        event_words(self.gp, self.m["news_strength"])

    def _new_acc(self, level):
        return {"level": level, "value": 0.0, "you": 0, "boss": 0, "you_total": 0, "boss_total": 0, "moved": 0, "taken": 0,
                "in_week": 0, "said": False}

    # ---------------------------------------------------------------- Monday
    def is_boom_week(self, week):
        w, meta = int(week), self.data["meta"]
        if meta.get("endless") or meta.get("mode_id") == "endless":
            yr = int(meta.get("year_len", 36) or 36)
            w = (w - 1) % yr + 1
        rl = self.r.get("rulings")
        if rl is not None and rl.is_on("boom_week"):
            return w == int(rl.m["boom_week"]["week"].get(meta.get("mode_id"), self.doc["boom_week"]))
        return w == int(self.doc["boom_week"])

    def _roll(self, prices, week):
        """Gandor's week. The dice belong to the week, so a look ahead sees the real next Monday."""
        m, r = self.m, random.Random(f"{self.r.seed}:market:{int(week)}")
        d = r.randint(1, 12)
        keep = r.random() <= m["red_week_kept"]
        if self.is_boom_week(week):
            d = 12
        elif d == 1 and not keep:
            d = 4                                    # one red week or so a season, not three
        tide, real = m["tide"][str(d)], {}
        for k, c in self.stocks.items():
            before = self.true[k] * (1.0 + self.hype[k])
            push = float(prices[k]) / max(1.0, round(self.last[k])) - 1.0          # what the news did since last Monday
            self.true[k] *= 1.0 + push * m["news_that_lasts"]
            self.hype[k] = (self.hype[k] + push * (1.0 - m["news_that_lasts"])) * m["news_fades"]
            ch = max(-0.5, min(0.6, c["drift"] + c["beta"] * tide + r.gauss(0, c["own"])))
            lo, hi = self.first[k] * m["floor"], self.first[k] * m["ceiling"]
            self.true[k] = max(lo, min(hi, self.true[k] * (1.0 + ch)))
            now = max(lo, min(hi, self.true[k] * (1.0 + self.hype[k])))
            real[k] = now / before - 1.0
            self._set(k, now, prices, now / self.last[k] - 1.0)
        for k, f in self.funds.items():
            g = f["bond"] * f["steady"] + sum(w * real[c] for c, w in f["mix"].items())
            self.true[k] *= 1.0 + g
            self._set(k, self.true[k], prices, g)
        return d

    def _set(self, k, now, prices, step):
        self.step[k], self.last[k] = step, now
        prices[k] = max(1, int(round(now)))
        self.hist[k] = (self.hist[k] + [prices[k]])[-8:]
        self.data["market"]["tickers"][k]["base"] = max(1, round(sum(self.hist[k]) / len(self.hist[k])))

    def roll(self, rng, prices, week):
        self.week = int(week)
        self.was = {k: prices.get(k, v) for k, v in self.first.items()}
        self.told, self.headline = set(), {}
        self.swing = self._roll(prices, week)
        w = random.Random(f"{self.r.seed}:market words:{int(week)}")         # words have their own dice and never move a price
        for k, c in self.stocks.items():
            up, quiet = self.step[k] >= 0, abs(self.step[k]) < 0.02
            if self.swing == 1 and not up:
                pool = self.m["why_red"]
            elif self.swing == 12 and up:
                pool = self.m["why_boom"]
            else:
                pool = self.m["why_quiet"] if quiet else c["why_up"] if up else c["why_down"]
            self.why[k] = w.choice(pool)
        for k, f in self.funds.items():
            self.why[k] = f["what"]
        return self.swing

    def peek_roll(self, rng, data, prices, is_boom_week=False):
        """Same call as grindline_play.roll_market, for the Hot Tip, Devon and Barnaby's note: next Monday as it will be,
        before that Monday's paper."""
        keep = {n: copy.deepcopy(getattr(self, n)) for n in ("true", "last", "hype", "hist", "step")}
        bases = {k: t["base"] for k, t in self.data["market"]["tickers"].items()}
        try:
            return self._roll(prices, self.week + 1)
        finally:
            for n, v in keep.items():
                setattr(self, n, v)
            for k, b in bases.items():
                self.data["market"]["tickers"][k]["base"] = b
            for k in self.funds:
                prices.pop(k, None)                 # a tip is about companies; funds only follow them

    def look_ahead(self, tk, odds=7):
        """0.8.0 (Codez): which way one company goes next Monday, right about `odds` times in 10. Moves nothing. Its own dice:
        asking twice in a week says the same."""
        prices = dict(self.gp.PLAY.get("prices") or {})
        was = prices.get(tk, 0)
        self.peek_roll(None, None, prices)
        true = "up" if prices.get(tk, 0) >= was else "down"
        right = random.Random(f"{self.r.seed}:look:{self.week}:{tk}:{int(odds)}").random() * 10 < odds
        return true if right else ("down" if true == "up" else "up")

    def news(self, k, pct, prices, headline=""):
        """The Herald or an event card moves a company. One story moves it once a week, however many people it happened to."""
        if k in self.told or k not in self.stocks:
            return
        self.told.add(k)
        prices[k] = max(1, int(round(prices[k] * (1.0 + self.true_push(pct)))))
        if headline:
            self.headline[k] = str(headline)

    def true_push(self, pct):
        """What a story marked +25% really does to a price."""
        return float(pct) * self.m["news_strength"]

    def after_prices(self, week, players, prices):
        for p in players:
            self._auto_invest(p, week, prices)

    # what the windows ask
    def change(self, tk, prices):
        """(dollars, percent) since last week, with this week's news in it."""
        was = self.was.get(tk, prices[tk])
        ch = int(prices[tk]) - int(was)
        return ch, (100.0 * ch / was if was else 0.0)

    def reason(self, tk):
        return self.headline.get(tk) or self.why.get(tk) or self.data["market"]["tickers"][tk]["what"]

    def is_fund(self, tk):
        return tk in self.funds

    def mood_line(self):
        return {1: "Red week", 2: "Weak week", 3: "Weak week", 10: "Good week", 11: "Good week", 12: "Boom week"}.get(self.swing, "Quiet week")

    def made_of(self, tk):
        """'Half safe bonds. The rest: TRAM, BECO, MDLP, HBWS.' for a fund card."""
        f = self.funds[tk]
        if f["bond"] >= 1:
            return "Safe bonds only."
        names = ", ".join(sorted(f["mix"], key=lambda k: -f["mix"][k]))
        return ("Half safe bonds, half " + names + ".") if f["bond"] else (
            "All eight companies, the same amount of each." if len(f["mix"]) == len(self.stocks) else names + ".")

    # ---------------------------------------------------------------- the 401k
    def _acc(self, p):
        if not isinstance(getattr(p, "k401", None), dict) or "value" not in p.k401:
            p.k401 = self._new_acc(self.k["start_level"])
        return p.k401

    def balance(self, p):
        return float(self._acc(p)["value"])

    def net_worth(self, p):
        return dollars(self.balance(p)) + int(self._auto(p).get("pot", 0))

    def shown(self, p):
        return dollars(self.balance(p))

    def week_open(self, week, players):
        self.week = int(week)
        for p in players:
            k = self._acc(p)
            k["you"] = k["boss"] = k["moved"] = 0
            k["paid_out"] = 0

    def shift_paid(self, p, amount, week):
        """One shift's pay is already in cash. 3 percent goes in and the boss adds the same, at least $1 each."""
        if amount <= 0:
            return
        k = self._acc(p)
        you = max(1, round(amount * self.k["you_pct"] / 100.0))
        boss = max(1, round(amount * self.k["boss_pct"] / 100.0))
        p.cash -= you
        k["you"] += you
        k["boss"] += boss
        k["you_total"] += you
        k["boss_total"] += boss
        k["value"] += you + boss
        if not k["said"]:
            k["said"] = True
            gp = self.gp
            if hasattr(gp, "tell"):
                gp.tell(p, "Your 401k has started", [self.k["words"]["first_payday"],
                        f"This shift paid ${dollars(amount):,}: ${you:,} from you and ${boss:,} from your boss went in."],
                        menu_id="notice_r2")

    def sunday(self, p, week, ctx):
        """The account moves with its funds, once a week."""
        k = self._acc(p)
        before = self.shown(p)
        k["value"] *= 1.0 + self.level_step(k["level"])
        k["moved"] = self.shown(p) - before
        k["last_words"] = self.words(p) if (k["value"] > 0 or k["you"]) else ""
        gp = self.gp
        if getattr(p, "human", False) and hasattr(gp, "record_event") and (k["value"] > 0 or k["you"]):
            gp.record_event(p, {"type": "event", "kind": "k401", "you": k["you"], "boss": k["boss"], "balance": self.shown(p),
                                "caption": self.words(p)})

    def level_step(self, level):
        return sum(w * self.step.get(f, 0.0) for f, w in self.levels[level]["mix"].items())

    def words(self, p):
        """The Sunday line, in the signed words."""
        k, w = self._acc(p), self.k["words"]
        mv = int(k["moved"])
        if not k["you"]:
            line = w["sunday_no_shift"]
        else:
            line = w["sunday_flat"] if not mv else w["sunday_up"] if mv > 0 else w["sunday_down"]
        for name, v in (("you", k["you"]), ("boss", k["boss"]), ("value", self.shown(p)), ("move", abs(mv))):
            line = line.replace("{%s}" % name, format(int(v), ","))
        if k["you"] and not mv:                       # "the same as last week" was wrong in a week that put money in
            line = line.replace(", the same as last week", "").rstrip(". ") + ". The market moved it by less than $1."
        return line

    def sunday_lines(self, p):
        out = [self.words(p)] if (self.balance(p) > 0 or self._acc(p)["you"]) else []
        a = self._auto(p)
        out += [a["line"]] if a["line"] else []
        wk = int(self.gp.PLAY.get("week") or 0)                       # 0.7.18 (Gandor): once a season, when a lot of cash lies still
        ch = self.auto_choices()
        if len(ch) > 3 and p.cash > int(self.auto_doc.get("idle_cash_over", 5000)) and a["weekly"] <= ch[0] and a.get("idle_week") in (None, wk):
            a["idle_week"] = wk
            out.append(str(self.auto_doc.get("idle_cash_line") or "").replace("${cash}", f"${int(p.cash):,}"))
        return [x for x in out if x]

    def act(self, week):
        for a in self.data["meta"].get("acts") or []:
            if a["weeks"][0] <= week <= a["weeks"][1]:
                return int(a["act"])
        return 1

    def free_reason(self, p, week):
        """Why taking it out costs nothing right now, or ""."""
        free = self.k["early_free"]
        if self.r.family and "family_table" in free:
            return "Family Table never charges it"
        if "act_4" in free and self.act(week) >= 4:
            return "it is Act 4"
        if "clinic" in free and self._acc(p).get("clinic_week") == int(week):
            return "you had a clinic bill this week"
        return ""

    def event_hit(self, p, ev, week):
        if isinstance(ev, dict) and ev.get("id") in self.doc["clinic_events"]:
            self._acc(p)["clinic_week"] = int(week)

    def cash_out_numbers(self, p, week):
        """(all of it, the fee, what reaches your hand)"""
        all_ = self.shown(p)
        fee = 0 if self.free_reason(p, week) else dollars(all_ * self.k["early_fee"])
        return all_, fee, all_ - fee

    def cash_out(self, p, week):
        """The caller has already shown these three numbers."""
        all_, fee, got = self.cash_out_numbers(p, week)
        k = self._acc(p)
        k["value"] = 0.0
        k["taken"] += got
        k["you_total"] = k["boss_total"] = 0          # the account starts again from nothing
        k["last_words"] = ""
        p.cash += got
        return all_, fee, got

    def set_level(self, p, level):
        """Everything in the account follows the new level from the next Sunday. No hours, no money, any week."""
        if level in self.levels:
            self._acc(p)["level"] = level

    # ---------------------------------------------------------------- Auto-Invest: a weekly amount into the Index, never a sale
    def _auto(self, p):
        a = getattr(p, "auto_index", None)
        if not isinstance(a, dict):
            a = p.auto_index = {"weekly": 0, "pot": 0, "line": ""}
        return a

    def auto_choices(self):
        import grindline_rules0717 as R
        new = R.at_least(getattr(self.r, "edition", None), "0.7.18")
        return [int(x) for x in self.auto_doc["weekly_choices" if new else "weekly_choices_before_0718"]]

    def set_auto(self, p, weekly):
        """A new weekly amount, or 0 to stop. Stopping hands back what was saved up."""
        a, back = self._auto(p), 0
        a["weekly"] = int(weekly)
        if not a["weekly"] and a["pot"]:
            back, a["pot"] = a["pot"], 0
            p.cash += back
        a["line"] = ""
        return back

    def bills_this_week(self, p, week):
        """Food and insurance every Sunday; rent and the other monthly bills when they are due this Sunday."""
        need = float(p.weekly_food(self.data))
        if int(week) % 4 == 0:
            need += float(p.monthly_fixed(self.data, 0))
        s = getattr(self.gp, "SYS062", None)
        if s is not None and s.enabled:
            from grindline_062_systems import POLICIES
            need += sum(float(POLICIES[k][t]) for k, t in s.S(p)["policies"].items() if k in POLICIES)
        return need

    def _auto_invest(self, p, week, prices):
        a = self._auto(p)
        a["line"] = ""
        if not a["weekly"] or not getattr(p, "human", False):
            return
        tk = self.auto_doc["buys"]
        if p.cash - a["weekly"] - self.bills_this_week(p, week) < self.auto_doc["skips_if_cash_after_bills_under"]:
            a["line"] = f"Auto-Invest waited this week. You need your ${dollars(p.cash):,} for the bills."
        else:
            p.cash -= a["weekly"]
            a["pot"] += a["weekly"]
            n = int(a["pot"] // prices[tk])
            if n:
                cost = n * int(prices[tk])
                a["pot"] -= cost
                p.portfolio[tk] = int(p.portfolio.get(tk, 0)) + n
                a["line"] = f"Auto-Invest bought {n} share{'s' if n > 1 else ''} of the Crosstown Index ETF ({tk}) for ${cost:,}."
                if hasattr(self.gp, "record_event"):
                    self.gp.record_event(p, {"type": "stock", "action": "buy", "ticker": tk, "qty": n, "price": prices[tk], "total": cost,
                                             "auto": True, "caption": a["line"]})
            else:
                a["line"] = f"Auto-Invest put ${a['weekly']:,} aside. It has ${a['pot']:,}, and one Index share costs ${int(prices[tk]):,}."
        if a["line"]:
            self.gp.say("   " + a["line"])

    # ---------------------------------------------------------------- the windows' menus (grindline_ui0717_market.py draws them)
    def _ask(self, menu, prompt):
        gp = self.gp
        gp.set_menu(menu)
        try:
            self.r.say(f" {menu['title'].upper()}  {menu.get('subtitle') or ''}")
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
    def _opt(key, label, disabled=False, reason=None, **more):
        o = {"key": key, "label": label, "cost": "", "effect": "", "button_label": label, "disabled": bool(disabled), "disabled_reason": reason}
        o.update(more)
        return o

    def desk_options(self, p, ctx=None):
        return [{"key": "k401", "letter": "k", "label": "401k", "hours": 0, "disabled": False, "reason": None,
                 "note": f"${self.shown(p):,} saved" if self.balance(p) > 0 else "starts with your first shift"}]

    def desk(self, p, kind, ctx):
        if kind != "k401":
            return None
        self.run_k401(p, int((ctx or {}).get("week") or self.week))
        return 0

    def k401_menu(self, p, week):
        k = self._acc(p)
        all_, fee, got = self.cash_out_numbers(p, week)
        why = self.free_reason(p, week)
        opts = [self._opt(str(i), lv["name"], disabled=(name == k["level"]), reason="You are here" if name == k["level"] else None,
                          category="level", level=name, what=lv["what"], here=(name == k["level"]),
                          goes_into=" and ".join((f"{round(w * 100)}% " if len(lv["mix"]) > 1 else "") + self.funds[f]["name"] for f, w in lv["mix"].items()),
                          button_label=f"{lv['name']}: {lv['what']}")
                for i, (name, lv) in enumerate(self.levels.items(), 1)]
        opts.append(self._opt("t", "Take it all out", disabled=all_ <= 0, reason="Nothing in it yet" if all_ <= 0 else None, category="out",
                              button_label=("Take it all out. No fee: " + why) if why else f"Take it all out early. The fee is ${fee:,}"))
        opts.append(self._opt("", "Close", category="leave"))
        return {"id": "desk_k401", "title": "Your 401k", "input_mode": "buttons", "options": opts, "value": all_, "you_total": k["you_total"],
                "boss_total": k["boss_total"], "grew": all_ - k["you_total"] - k["boss_total"], "line": self.last_line(p),
                "you_pct": self.k["you_pct"], "boss_pct": self.k["boss_pct"], "free": why,
                "subtitle": f"{self.k['you_pct']}% of every shift's pay goes in by itself, and your boss adds the same. It moves with the market every Sunday."}

    def last_line(self, p):
        return self._acc(p).get("last_words", "")

    def run_k401(self, p, week):
        w = self.k["words"]
        while True:
            m = self.k401_menu(p, week)
            a = self._ask(m, " 401k? ")
            o = next((x for x in m["options"] if x["key"] == a and a and not x["disabled"]), None)
            if o is None:
                return
            if o["category"] == "level":
                self.set_level(p, o["level"])
                self.r.say(f" Your 401k follows {self.levels[o['level']]['name']} from now on.")
                continue
            all_, fee, got = self.cash_out_numbers(p, week)
            q = (w["cash_out_ask"] if fee else w["cash_out_ask_free"]).replace("{get}", f"{got:,}").replace("{fee}", f"{fee:,}")
            b = self._ask({"id": "k401_out", "title": "Take your 401k out?", "subtitle": q, "input_mode": "buttons", "get": got, "fee": fee, "all": all_,
                           "options": [self._opt("y", f"Yes, take ${got:,}"), self._opt("", "No, let it grow")]}, " (y/n) ")
            if b != "y":
                continue
            self.cash_out(p, week)
            line = w["cash_out_done"].replace("{get}", f"{got:,}")
            self.r.say(" " + line)
            if hasattr(self.gp, "record_event"):
                self.gp.record_event(p, {"type": "event", "kind": "k401_out", "all": all_, "fee": fee, "got": got, "caption": line})
            if hasattr(self.gp, "tell"):
                self.gp.tell(p, "Money in your pocket", [line], menu_id="notice_r2")

    def temper(self, tk):
        return self.doc["temper"][tk]

    def exchange_menu(self, p, prices, fee_words="Selling costs 2%, at least $5."):
        """The exchange as one list: every name with its price, its change, the reason, what you own."""
        opts, n = [], 0
        for tk in self.first:
            n += 1
            pr, own = int(prices[tk]), int(p.portfolio.get(tk, 0))
            ch, pc = self.change(tk, prices)
            fund = tk in self.funds
            c = self.funds[tk] if fund else self.stocks[tk]
            row = dict(ticker=tk, name=c["name"], price=pr, change=ch, percent=pc, news_line=self.reason(tk), own=own, worth=own * pr, fund=fund,
                       temper=self.temper(tk), what=c["what"], pays=int(c["dividend"]), made_of=self.made_of(tk) if fund else "",
                       usual=int(self.data["market"]["tickers"][tk]["base"]), first=self.first[tk])
            word = f"up ${ch:,}" if ch > 0 else f"down ${-ch:,}" if ch < 0 else "no change"
            opts.append(self._opt(f"b{n}", f"Buy {tk}", disabled=p.cash < pr, reason=f"You need ${int(math.ceil(pr - p.cash)):,} more" if p.cash < pr else None,
                                  category="buy", button_label=f"Buy {tk} ${pr:,} ({word}): {c['name']}", cost=f"${pr:,}", **row))
            opts.append(self._opt(f"s{n}", f"Sell {tk}", disabled=own <= 0, reason="You own none" if own <= 0 else None, category="sell",
                                  button_label=f"Sell {tk}: you own {own}, worth ${own * pr:,}", cost=f"${pr:,}", **row))
        a = self._auto(p)
        opts.append(self._opt("a", "Auto-Invest", category="action", button_label=f"Auto-Invest: ${a['weekly']:,} a week" if a["weekly"] else "Auto-Invest: off"))
        opts.append(self._opt("", "Leave", category="leave"))
        worth = sum(int(q) * int(prices.get(t, 0)) for t, q in p.portfolio.items())
        return {"id": "desk_stocks", "v17": True, "title": "Crosstown Stock Exchange", "input_mode": "buttons", "options": opts, "worth": worth,
                "cash": int(p.cash), "mood": self.mood_line(), "swing": self.swing, "auto": dict(a),
                "names_held": self.held_stocks(p), "fee_words": fee_words,
                "subtitle": f"{self.mood_line()}. Your shares are worth ${worth:,}. Prices change every Monday."}

    def auto_menu(self, p):
        a, tk = self._auto(p), self.auto_doc["buys"]
        opts = [self._opt(str(i), f"${n:,} a week", category="weekly", weekly=n, here=(a["weekly"] == n), disabled=(a["weekly"] == n),
                          reason="On now" if a["weekly"] == n else None) for i, n in enumerate(self.auto_choices(), 1)]
        if a["weekly"]:
            opts.append(self._opt("0", "Turn it off", category="weekly", weekly=0,
                                  button_label="Turn it off" + (f" and get ${a['pot']:,} back" if a["pot"] else "")))
        opts.append(self._opt("", "Back", category="leave"))
        return {"id": "desk_auto", "title": "Auto-Invest", "input_mode": "buttons", "options": opts, "auto": dict(a),
                "start": self.auto_doc["start_choice"], "line": a["line"],
                "subtitle": f"Pick an amount. Every Monday it buys the {self.funds[tk]['name']} ({tk}), a small piece of all eight companies. "
                            "It saves up until it can buy a whole share, it waits when you need the money for bills, and it never sells."}

    def run_auto(self, p):
        m = self.auto_menu(p)
        a = self._ask(m, " Auto-Invest? ")
        o = next((x for x in m["options"] if x["key"] == a and a and not x["disabled"]), None)
        if o is not None:
            back = self.set_auto(p, o["weekly"])
            self.r.say(f" Auto-Invest: ${o['weekly']} every Monday." if o["weekly"] else " Auto-Invest is off." + (f" ${back:,} is back in your cash." if back else ""))

    # ---------------------------------------------------------------- buying and selling
    def most_you_can_buy(self, p, tk, prices, deeds_by_id=None):
        """(shares, reason when a rule and not your cash is the limit)."""
        return max(0, int(p.cash // int(prices[tk]))), None

    def held_stocks(self, p):
        """Different names held: companies and funds both count for Market Singularity, as in the signed runs."""
        return sum(1 for tk in self.first if int(p.portfolio.get(tk, 0)) > 0)

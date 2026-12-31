#!/usr/bin/env python3
"""GRINDLINE 0.7.17: On the Brink. Nobody wins without a full week's warning.

Rule and numbers: Gandor (GRL_nobody-wins-without-a-warning_GAN_v1.md); words: Shakespeare (grindline_brink0717.json).
1. A Sunday on which a seat meets any win puts it On the Brink, and a window tells the player who, how and when.
2. It wins on a later Sunday, one week on at the soonest and never before the season's first win week.
3. Holding on is a little easier than getting there: each meter may slip 3 points (win_marks.notice_slack).
4. Market Singularity: the warning comes with the money and four companies; the next good week on the Exchange wins.
5. Corner Office met in its last open week may still finish the week after.
6. In the last week a win counts at once, and that Monday a window says so. A seat already On the Brink only has to hold on (r2).
Only seasons started with the 0.7.17 rules use this, and only the three season lengths Gandor signed."""
from __future__ import annotations

import grindline_rulings0717 as RL
import grindline_rules0717 as R

FILE = "grindline_brink0717.json"
ROAD_METERS = {"Four-Meter Finish": ("bankroll", "clout", "credentials", "joy"), "Early Retirement": ("bankroll", "joy"),
               "Corner Office": ("clout", "bankroll", "joy"), "Polymath": ("credentials", "bankroll", "joy")}
METER_NAME = {"bankroll": "Bankroll", "clout": "Clout", "credentials": "Credentials", "joy": "Joy"}


def build(rules):
    pay = R.load_json("grindline_payday0718.json", rules.here)
    mode = ((rules.data.get("meta") or {}).get("mode_id")) or "standard_36"
    if mode not in pay["win_marks"]:
        return None                                    # Endless keeps its own rule
    return Brink(rules, R.load_json(FILE, rules.here), int(pay["win_marks"]["notice_slack"]))


class Brink:
    def __init__(self, rules, words, slack):
        self.r, self.gp, self.data, self.w, self.slack = rules, rules.gp, rules.data, words, slack
        self.last = int(self.data["meta"]["max_weeks"])

    # ---------------------------------------------------------------- Monday
    def week_open(self, week, players):
        me = self.gp.PLAY.get("me")
        if week == self.last and me is not None:
            self.gp.tell(me, self.w["last_week"]["title"], [self.w["last_week"]["line"]], menu_id="notice_r2")

    # ---------------------------------------------------------------- the marks for holding on
    def soft(self):
        d = dict(self.data)
        wc = d["win_conditions"] = {k: (dict(v) if isinstance(v, dict) else v) for k, v in self.data["win_conditions"].items()}
        wc["standard_target"] -= self.slack
        for road, keys in (("early_retirement", ("bankroll", "joy")), ("corner_office", ("clout", "bankroll", "min_joy")),
                           ("polymath", ("credentials", "min_bankroll", "joy"))):
            for k in keys:
                if k in wc[road]:
                    wc[road][k] -= self.slack
        if "max_week" in wc["corner_office"]:
            wc["corner_office"]["max_week"] += 1
        return d

    def _keeps_promise(self):
        import grindline_rulings0717 as RL
        return RL.on() is not None and RL.on().is_on("brink_holds_on_the_last_sunday")

    def rich(self, p, prices, deeds, layers):
        ms = self.data["win_conditions"]["market_singularity"]
        return ("market" in layers and sum(1 for q in p.portfolio.values() if q > 0) >= ms["min_tickers_held"]
                and p.meters(self.data, prices, deeds)["net_worth"] >= ms["net_worth"])

    # ---------------------------------------------------------------- Sunday
    def sunday_wins(self, players, prices, deeds, week, swing, layers, met, first_week, must_wait):
        """met: this Sunday's (net worth, ...) rows from the engine. Returns the rows that win tonight."""
        gp, brink, out = self.gp, self.gp.BRINK, []
        strict, soft = {id(c[3]): c for c in met}, self.soft()
        self.windows = []                                          # shown at the end, and only if the season goes on
        for p in players:
            if p.burnout_lost:
                brink.pop(id(p), None)
                continue
            c, on, wait = strict.get(id(p)), brink.get(id(p)), int(must_wait(p, week) or 0)
            if week >= self.last:
                if c:
                    out.append(c)                                  # the season ends tonight, and Monday's window said so
                elif on is not None and on[1] < week and not wait and self._keeps_promise():
                    # r2, hand play: Corner Office met in week 23 of 24, "hold on until week 24 and it stays there", held, and
                    # the season went to a rival. Rules 3 and 5 count on the last Sunday too.
                    hit, m = gp.check_win(p, soft, prices, deeds, week, swing, layers, include_legacy=True)
                    if hit:
                        out.append((m["net_worth"], -p.count_clutter(), m["joy"], p, hit))
                continue
            rich = self.rich(p, prices, deeds, layers)
            when = max(first_week, week + 1, wait)
            if on is None:
                if c or rich:
                    self._on(p, c[4] if c else "Market Singularity", week, when, soft, prices, deeds)
                continue
            hit, m = gp.check_win(p, soft, prices, deeds, week, 0, layers)
            if not hit and not rich:
                brink.pop(id(p), None)
                self._off(p, on[0], soft, prices, deeds)
                continue
            if not hit and on[0] != "Market Singularity":          # the road closed, but the money is there
                self._on(p, "Market Singularity", on[1], when, soft, prices, deeds)
            if on[1] < week and week >= first_week and not wait:
                if hit is None and swing >= 10:
                    hit = "Market Singularity"
                if hit:
                    out.append((m["net_worth"], -p.count_clutter(), m["joy"], p, hit))
        if not out:
            self._both(players, prices, deeds)
            for a, k in self.windows:
                gp.tell(*a, **k)
        gp.PLAY["brink"] = {getattr(x, "name", "?"): brink[id(x)][0] for x in players if id(x) in brink}
        gp.PLAY["brink_until"] = max(first_week, week + 1)
        if gp.TRAVELLERS is not None:
            gp.TRAVELLERS.brink = [x for x in players if id(x) in brink]
        return out

    # ---------------------------------------------------------------- telling everybody
    def floors(self, road, soft):
        wc = soft["win_conditions"]
        if road == "Four-Meter Finish":
            return {k: wc["standard_target"] for k in ROAD_METERS[road]}
        if road == "Early Retirement":
            return {k: wc["early_retirement"][k] for k in ("bankroll", "joy")}
        if road == "Corner Office":
            co = wc["corner_office"]
            return {"clout": co["clout"], "bankroll": co["bankroll"], "joy": co.get("min_joy", 0)}
        if road == "Polymath":
            pm = wc["polymath"]
            return {"credentials": pm["credentials"], "bankroll": pm.get("min_bankroll", 0), "joy": pm["joy"]}
        return {}

    def _card_name(self, cid):
        d = getattr(self.gp, "DECK", None)
        for pile in (getattr(d, "pool", None) or {}).values():
            for c in pile if isinstance(pile, list) else []:
                if isinstance(c, dict) and c.get("id") == cid:
                    return c.get("name")
        return None

    def _money(self, p, marks, prices, deeds):
        """r2: the Bankroll meter in dollars, the way the Goals page adds it up."""
        return {"have": f"${int(p.net_worth(prices, deeds)):,}", "least": f"${int(marks) * int(self.gp.TUNE.get('bankdiv', 100)):,}"}

    def stop_lines(self, p, road, soft, prices, deeds):
        """Two things that would stop it: the weak meter with a card that hurts it, and the Tax Collector."""
        you, w = bool(getattr(p, "human", False)), self.w["stop"]
        who, me, out = self.gp._short_seat_name(p), self.gp.PLAY.get("me"), []
        if road == "Market Singularity":
            out.append((w["market_you"] if you else w["market"]).format(who=who))
        else:
            fl, m = self.floors(road, soft), p.meters(self.data, prices, deeds)
            k = min((k for k in fl if k != "credentials"), key=lambda k: (m[k] - fl[k], k))      # nobody can take what a seat has learned
            line = (w["bankroll_you"] if you and k == "bankroll" else w[k]).format(n=int(m[k]), floor=int(fl[k]), who=who, **self._money(p, fl[k], prices, deeds))
            ids = self.w["stop_cards_by_meter"].get(k) or []
            held = next((c.get("name") for c in (list(me.hand) if me is not None and not you else []) if c.get("id") in ids), None)
            name = held or next((n for n in map(self._card_name, ids) if n), None)
            if held:
                line += " " + w["card_in_hand"].format(card=held)
            elif name:
                line += " " + w["card"].format(card=name)
            out.append(line)
        if self.gp.TRAVELLERS is not None:
            out.append((w["tax_collector_you"] if you else w["tax_collector"]).format(who=who))
        return out

    def _on(self, p, road, since, when, soft, prices, deeds):
        you, who = bool(getattr(p, "human", False)), self.gp._short_seat_name(p)
        self.gp.BRINK[id(p)] = (road, since)
        line = self.w["roads"][road]["you" if you else "rival"].format(who=who, week=when)
        self._say(p, line, "on_the_brink", road)
        me = self.gp.PLAY.get("me")
        if me is not None:
            stop = self.stop_lines(p, road, soft, prices, deeds)
            self.windows.append(((me, (self.w["title_you"] if you else self.w["title"]).format(who=who),
                                  [line, (self.w["stop_heading_you"] if you else self.w["stop_heading"]).format(who=who)] + stop),
                                 {"menu_id": "notice_r2", "button": self.w["button_you"] if you else self.w["button"], "own_lines": True}))

    def _both(self, players, prices, deeds):
        """0.8.0 step 3, hand play: both held on, and the rival won with $965 more. Nothing had said that money would settle it."""
        me, brink, rl = self.gp.PLAY.get("me"), self.gp.BRINK, RL.on()
        if not self.windows or me is None or id(me) not in brink or rl is None or not rl.is_on("first_on_the_brink_wins_ties"):
            return
        mine, w = brink[id(me)][1], self.w["both"]
        for q in players:
            if q is me or id(q) not in brink:
                continue
            k = "same" if brink[id(q)][1] == mine else "you_first" if mine < brink[id(q)][1] else "they_first"
            self.windows[-1][0][2].append(w[k].format(who=self.gp._short_seat_name(q), mine=f"${int(me.net_worth(prices, deeds)):,}",
                                                      theirs=f"${int(q.net_worth(prices, deeds)):,}"))

    def _off(self, p, road, soft, prices, deeds):
        you, who, w = bool(getattr(p, "human", False)), self.gp._short_seat_name(p), self.w["slipped"]
        fl, m = self.floors(road, soft), p.meters(self.data, prices, deeds)
        low = min(fl, key=lambda k: m[k] - fl[k]) if fl else None
        why = (w["why_money_you" if you else "why_money"].format(who=who, **self._money(p, fl[low], prices, deeds)) if low == "bankroll" else
               w["why"].format(meter=METER_NAME[low], n=int(m[low]))) if low and m[low] < fl[low] else \
            ("The money went down." if road == "Market Singularity" else "Something else got in the way.")
        line = (w["line_you"] if you else w["line"]).format(who=who, why=why)
        self._say(p, line, "off_the_brink", road)
        me = self.gp.PLAY.get("me")
        if me is not None:
            self.windows.append(((me, (w["title_you"] if you else w["title"]).format(who=who), [line]), {"menu_id": "notice_r2"}))

    def _say(self, p, line, kind, road):
        self.gp.record_event(p, {"type": "event", "kind": kind, "win": road, "caption": line})
        if self.gp.PLAY["on"] and not self.gp.PLAY["auto"]:
            self.gp.say(" ROZ  " + line)

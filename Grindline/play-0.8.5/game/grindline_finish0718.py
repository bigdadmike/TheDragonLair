#!/usr/bin/env python3
"""GRINDLINE 0.7.18: "Finish My Season". Somebody has won, and the player lives out the weeks that are left.

Words: Shakespeare (grindline_finish0718.json, used as delivered). Rules: Oracle 07:52 and Gandor 08:12.
1. The win is written down the moment it happens. Nothing after it changes who won.
2. No more On the Brink, for anybody, and no windows about who is close.
3. Nobody aims a card at you or bumps you. Burnout costs what it costs, and cannot end these weeks.
4. Meet any of the five wins on a Sunday and "You Got There Too" shows, once. If you had one on the night you lost, it
   shows on the first Monday.
5. Prices, rent, the story and the rivals' own turns go on as before. You can end the year on any day.
gp.PLAY["finishing"] is None, or {week, winner, cond, you, got, last}."""
from __future__ import annotations

import grindline_rules0717 as R

FILE = "grindline_finish0718.json"


def build(rules):
    if not R.at_least(rules.edition, "0.7.18"):
        return None
    return Finish(rules, R.load_json(FILE, rules.here))


class Finish:
    def __init__(self, rules, words):
        self.r, self.gp, self.data, self.w = rules, rules.gp, rules.data, words
        self.gp.PLAY["finishing"] = None
        self.first, self.owed, self.spared, self.paper = False, False, 0, 0

    @property
    def on(self):
        return self.gp.PLAY.get("finishing")

    def _fill(self, t, **kw):
        f = self.on or {}
        me = self.gp.PLAY.get("me")
        d = {"who": str(f.get("winner") or "").split()[0] if f else "", "n": f.get("week"), "name": str(getattr(me, "nick", "") or self.gp.PLAY.get("player_name") or "You"),
             "left": max(0, int(self.data["meta"]["max_weeks"]) - int(self.gp.PLAY.get("week") or 0))}
        d.update(kw)
        return str(t).format(**d)

    # ---------------------------------------------------------------- the night somebody wins
    def offer(self, week, winner, cond, i_had):
        """True: the season goes on. Asked on the last page itself, so nothing new stands between the win and the paper."""
        gp, me = self.gp, self.gp.PLAY.get("me")
        last = int(self.data["meta"]["max_weeks"])
        if me is None or gp.PLAY.get("table") is not None or gp.PLAY.get("auto") or not gp.PLAY.get("on") or week >= last or getattr(me, "burnout_lost", False):
            return False
        you, w = winner == "You", self.w["last_page_first_time"]
        who = str(winner).split()[0]
        gp.set_menu({"id": "season_won", "title": "You won" if you else f"{who} won", "subtitle": (w["help_you_won"] if you else w["help_rival_won"]).format(who=who),
                     "input_mode": "buttons", "result": {"winner": winner, "win_cond": cond, "win_week": week},
                     "options": [{"key": "f", "label": w["button"], "button_label": w["button"], "cost": "", "effect": "", "disabled": False, "disabled_reason": None},
                                 {"key": "", "label": self.w["stop_early"]["menu_button"], "button_label": self.w["stop_early"]["menu_button"], "cost": "", "effect": "",
                                  "disabled": False, "disabled_reason": None}]})
        try:
            a = str(gp.ask(f" {w['button']} (f), or Enter for the last page: ") or "").strip().lower()
        except EOFError:
            a = ""
        finally:
            gp.set_menu(None)
        if a != "f":
            return False
        gp.PLAY["finishing"] = {"week": week, "winner": winner, "cond": cond, "you": you, "got": None, "last": last}
        gp.BRINK.clear()
        gp.PLAY["brink"] = {}
        if gp.TRAVELLERS is not None:
            gp.TRAVELLERS.brink = []
        self.first, self.owed = True, bool(i_had) and not you
        return True

    # ---------------------------------------------------------------- Monday
    def week_open(self, week, players):
        f, gp = self.on, self.gp
        if not f:
            return
        me = gp.PLAY["me"]
        if self.first:
            self.first = False
            left = f["last"] - week + 1
            m = self.w["first_monday"]
            node = m[("you_won" if f["you"] else "rival_won") + ("_one_week" if left == 1 else "")]
            gp.tell(me, node["title"], [self._fill(node["line"], left=left), m["small_print"]], menu_id="notice_r2", button=m["button"], own_lines=True)
            if self.owed:
                self._got(week, f.get("cond"))
        lines = self.w["herald_after_the_win"]
        if self.paper < len(lines) and gp.HEART is not None:
            t = lines[self.paper]
            if not (f["you"] and "{who}" in t):
                gp.HEART.ticker.append(self._fill(t))
            self.paper += 1

    # ---------------------------------------------------------------- Sunday
    def sunday_check(self, week, prices, deeds, swing, layers):
        f, me = self.on, self.gp.PLAY.get("me")
        if f and not f["you"] and not f["got"] and me is not None and not getattr(me, "burnout_lost", False):
            hit, _m = self.gp.check_win(me, self.data, prices, deeds, week, swing, layers, include_legacy=week >= f["last"])
            if hit:
                self._got(week, hit)

    def _got(self, week, cond):
        f, w = self.on, self.w["you_get_there_too"]
        f["got"] = {"week": week, "cond": cond}
        self.gp.tell(self.gp.PLAY["me"], w["title"], [self._fill(w["line"])], menu_id="notice_r2", button=w["button"])

    # ---------------------------------------------------------------- the rivals leave you alone
    def spare(self, rival):
        """A rival would have aimed at you. The line shows once a week."""
        wk = int(self.gp.PLAY.get("week") or 0)
        if self.spared != wk and self.gp.DECK is not None:
            self.spared = wk
            self.gp.DECK.ticker.append(self._fill(self.w["rival_card_that_would_have_hit_you"], who=rival.name.split()[0]))

    def worn_out(self, p):
        w = self.w["burnout_in_these_weeks"]
        self.gp.tell(p, w["title"], [w["line"]], menu_id="notice_r2", button=w["button"])

    # ---------------------------------------------------------------- ending the year by hand
    def desk_options(self, p, ctx=None):
        if not self.on or not getattr(p, "human", False):
            return []
        b = self.w["stop_early"]["menu_button"]
        return [{"key": "end_year", "letter": "y", "label": b, "hours": 0, "disabled": False, "reason": None, "note": "the last page prints with what you have today"}]

    def desk(self, p, kind, ctx):
        if kind != "end_year" or not self.on:
            return None
        gp, w = self.gp, self.w["stop_early"]
        gp.set_menu({"id": "end_year", "title": w["title"], "subtitle": w["line"], "input_mode": "buttons",
                     "options": [{"key": "y", "label": w["yes"], "button_label": w["yes"], "cost": "", "effect": "", "disabled": False, "disabled_reason": None},
                                 {"key": "", "label": w["no"], "button_label": w["no"], "cost": "", "effect": "", "disabled": False, "disabled_reason": None, "category": "leave"}]})
        try:
            a = str(gp.ask(f" {w['yes']} (y), or Enter to go on: ") or "").strip().lower()
        finally:
            gp.set_menu(None)
        if a == "y":
            raise gp.StopYear()
        return 0

    # ---------------------------------------------------------------- the last page, the second time
    def last_page(self, dream_done):
        f, w = self.on, self.w["last_page_second_time"]
        if not f:
            return None
        head = w["headline_you_got_there"] if f["got"] else w["headline_dream"] if dream_done else w["headline_plain"]
        name = str(self.gp.PLAY.get("player_name") or "You").split()[0]
        head = self._fill(head, name=name)
        if name == "You":                                          # nobody typed a name
            head = head.replace("You Gets", "You Get").replace("You Finishes What You", "You Finish What You")
        return {"headline": head, "under": self._fill(w["under_headline_you"] if f["you"] else w["under_headline_rival"])}

    def ribbon(self):
        f = self.on
        return self._fill(self.w["ribbon"]["you_won" if f["you"] else "rival_won"]) if f else ""

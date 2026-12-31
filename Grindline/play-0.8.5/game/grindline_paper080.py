"""GRINDLINE 0.8.0, step 2: Monday's paper never says the opposite of the prices, and a red or a boom week gets the front page.

The words are Shakespeare's (GRL_0.8.0_paper_words.json, from paper-and-prices and after-0.7.18). This part changes words and the
order of the page. It moves no price, rolls no die and touches nobody's meters.
"""
import random
import re

import grindline_rules0717 as R

FILE = "GRL_0.8.0_paper_words.json"
_CLAUSE = re.compile(r"((?:All stocks|stocks|[A-Z]{4}) [+-]\d+%)")


def build(rules):
    if not R.at_least(rules.edition, "0.8.0") or rules.get("market") is None:
        return None
    return Paper(rules, R.load_json(FILE, rules.here))


class Paper:
    def __init__(self, rules, words):
        self.r, self.gp, self.w, self.mk = rules, rules.gp, words, rules.get("market")
        self.printed = set()                                          # front pages of this season: none is printed twice

    # ------------------------------------------------------------------ what the board did
    def moves(self, prices):
        """{company: percent since last week}, this week's story in it. Companies only: funds follow them."""
        return {k: self.mk.change(k, prices)[1] for k in self.mk.stocks}

    def counts(self, prices):
        m = self.moves(prices)
        return sum(v > 0 for v in m.values()), sum(v < 0 for v in m.values())

    def quip(self, prices):
        """Which of the Sunday lines fits the board: crash, dip, calm, bull or boom."""
        m = self.moves(prices)
        avg = sum(m.values()) / max(1, len(m))
        up, down = self.counts(prices)
        if avg <= -9 and down > up:
            return "crash"
        if avg < -2 and down > up:
            return "dip"
        if avg >= 9 and up > down and m.get("CLBX", 0) > 0:           # the boom lines are about CloudBox
            return "boom"
        return "bull" if avg > 2 and up > down else "calm"

    @staticmethod
    def about(item):
        """("all" or a ticker, the way the story pushes it), or None when a story is not about prices."""
        e = item.get("effect") or {}
        if e.get("ticker_pct_all"):
            return "all", float(e["ticker_pct_all"])
        for k, v in (e.get("ticker_pct") or {}).items():
            return k, float(v)
        return None

    def agrees(self, item, prices):
        what = self.about(item)
        if what is None or (what[0] != "all" and what[0] not in self.mk.stocks):
            return True
        if what[0] == "all":
            up, down = self.counts(prices)
            return up > down if what[1] > 0 else down > up
        ch = self.mk.change(what[0], prices)[0]
        return ch > 0 if what[1] > 0 else ch < 0

    # ------------------------------------------------------------------ Monday
    def settle(self, week, fresh, prices):
        """After the roll and the story are both in the prices: the words of this week's story, if they need others."""
        for en in fresh:
            it, what = en["item"], self.about(en["item"])
            if what is None or (what[0] != "all" and what[0] not in self.mk.stocks):
                continue
            new = dict(it)
            if not self.agrees(it, prices):
                w = self.w["when_prices_went_the_other_way"].get(it["id"]) or {}
                for a, b in (("headline", "headline"), ("dek", "dek"), ("roz", "roz_ticker_line")):
                    if w.get(a):
                        new[b] = w[a]
            new["tooltip"] = self.tooltip(it, what, prices)
            en["item"] = new
            tk = getattr(self.gp.NEWS, "ticker", None)
            if tk and it.get("roz_ticker_line") in tk:
                tk[tk.index(it["roz_ticker_line"])] = new["roz_ticker_line"]
            for k in list(self.mk.headline):                        # the exchange: a company that went the other way keeps its own reason
                if self.mk.headline[k] == it.get("headline"):
                    ch = self.mk.change(k, prices)[0]
                    if ch * what[1] <= 0:
                        self.mk.headline.pop(k)
                    else:
                        self.mk.headline[k] = new["headline"]

    def tooltip(self, item, what, prices):
        parts = [x.strip().rstrip(".") for x in str(item.get("tooltip") or "").split(";")]
        at = next((i for i, x in enumerate(parts) if _CLAUSE.search(x)), None)
        if at is None:
            return item.get("tooltip") or ""
        story = _CLAUSE.search(parts.pop(at)).group(1)
        story = story[0].upper() + story[1:]
        t = self.w["tooltip"]
        if what[0] == "all":
            up, down = self.counts(prices)
            line = t["all"].format(story=story, up=up, down=down)
        else:
            pct = self.mk.change(what[0], prices)[1]
            line = t["one"].format(story=story, ticker=what[0], change="no change" if round(pct) == 0 else f"{round(pct):+d}%")
        rest = "; ".join(parts)
        return line + (f" {rest[0].upper()}{rest[1:]}." if rest else "")

    def after_prices(self, week, players, prices):
        """A red or a boom week with no market story of its own: the board is the front page and the other story goes below the fold."""
        news = getattr(self.gp, "NEWS", None)
        if news is None or not news.enabled or self.mk.swing not in (1, 12):
            return
        fresh = [en for en in news.active if en["weeks_left"] == max(1, int(en["item"].get("duration", 1)))]
        if any(en["item"].get("category") == "market" for en in fresh):
            return
        up, down = self.counts(prices)
        red = self.mk.swing == 1
        if (down if red else up) < 6:                               # "nearly everything" is six of the eight
            return
        pool = [x for x in self.w["front_page"]["red" if red else "boom"] if x["headline"] not in self.printed]
        if not pool:
            return
        x = pool[random.Random(f"{self.r.seed}:front page:{int(week)}").randrange(len(pool))]
        self.printed.add(x["headline"])
        item = {"id": "news_board_red" if red else "news_board_boom", "category": "market", "duration": 1, "scope": "everyone",
                "icon": "crash_arrow" if red else "bull_chart", "headline": x["headline"], "dek": x["dek"], "roz_ticker_line": x["roz"],
                "effect": {}, "tooltip": self.w["front_page"]["tooltip"].format(up=up, down=down), "counter_ids": []}
        news.active.append({"item": item, "weeks_left": 1, "is_ripple": False})
        if getattr(news, "ticker", None) is not None:
            news.ticker.insert(0, x["roz"])

    # ------------------------------------------------------------------ Devon's tip
    def tip_line(self, item, prices):
        """What Devon adds when next Monday's story and next Monday's price will disagree. Looks ahead and moves nothing."""
        what = self.about(item or {})
        if what is None or (what[0] != "all" and what[0] not in self.mk.stocks):
            return ""
        now, nxt = dict(prices), dict(prices)
        self.mk.peek_roll(None, None, nxt)
        sign = []
        e = item.get("effect") or {}
        for k in self.mk.stocks:
            pct = float(e.get("ticker_pct_all") or 0) + float((e.get("ticker_pct") or {}).get(k) or 0)
            if pct:
                new = max(1, int(round(nxt[k] * (1.0 + self.mk.true_push(pct)))))
                sign.append((new > now[k]) - (new < now[k]))
        good = sum(s * what[1] > 0 for s in sign) > sum(s * what[1] < 0 for s in sign)
        return "" if good else self.w["devons_tip"]

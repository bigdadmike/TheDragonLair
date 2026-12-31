"""GRINDLINE 0.9.1: Living Crosstown (GEM-244 numbers, Quill's words, Prism's pictures, Gamerz's design). A part of R17.

Two things:
  Endless: from year 2 the city has a theme each year, and there are four plaques to earn (themes and plaques);
  the four blocks: when both lots of a district are owned, the owners are partners or rivals (blocks).
Numbers are in grindline_living_crosstown_0714_CLOCK_v1.json. What happens in Endless only and what in every season is said by
BLOCKS_IN below, because Gandor has not counted the blocks yet.
It rolls no dice of the game's own, so a season it doesn't touch plays as before.
Ways it reads the design where that leaves room (for Gandor):
  the four themes come in a shuffled order, each once in four years;
  the shortcuts cost nothing today, so the Year of the Commute gives no half fare there; with the Express ticked, getting to a train
  stop takes no time that year (Clock's tie-in);
  "more Weather headlines", Transport cards and Creator shifts have no numbers in the design, so they are left out;
  a plaque can still be earned after its year;
  the weeks without Burnout or Hangry are counted at the end of each week;
  Master of Crafts adds 1 to interviews and to your roll in court and at HR;
  the Endowment grows with prices like everything else; rivals have no Dream, so only you can be a Patron;
  the frozen lot goes back to the Sunday bill of year 1 and stays there;
  the Key asks for prices at their highest from the year's first week to its last, and all four meters at 85 or more on its last Sunday; with
  today's prices the first such year is year 6, not 5, so it is offered from year 6;
  two owners who are neither partners nor rivals are just neighbors;
  the design's auctions (Master Design, part 6: one round, sealed bids) are held in Endless: twice a year from year 2, in weeks 5 and 23, a rival with lots gives one up,
  because by then the lots are gone and nobody could earn the Pillar any more; and a lot the bank takes goes to auction the week after.
  You put the money down with your bid and get it back if you lose; the highest bid pays what it says, to the seller; you win a tie;
  a player's own lot is never put up;
  you choose at a Block Showdown; a rival calls a truce unless it holds a grudge against the other owner; the push takes $15 from the other
  owner, or, when you own nothing there, from the richer of the two.
"""
import json
import os
import random

import grindline_rulings0717 as RL

HERE = os.path.dirname(os.path.abspath(__file__))
YEAR = 36
CROSS = {29: "Northgate", 32: "Midtown", 35: "Harborline", 38: "Southside"}
THEMES = ("year_green_crosstown", "year_small_business", "year_commute", "year_arts_and_press")
PILLAR, CRAFTS, PATRON, KEY = "ms_year2_neighborhood_pillar", "ms_year3_master_of_crafts", "ms_year4_crosstown_patron", "ms_year5_clock_tower_key"
ORDER = (PILLAR, CRAFTS, PATRON, KEY)
ART = {PILLAR: "plaque_pillar", CRAFTS: "plaque_crafts", PATRON: "plaque_patron", KEY: "plaque_clock_key"}
SHOWDOWNS = ("showdown_price_war", "showdown_chalk_off", "showdown_zoning_vote", "showdown_morning_rush")
BLOCKS_IN = "all"                 # "all" seasons, or "endless" only
WORDS = {
    "year_green_crosstown": "Gardens and solar roofs earn 10% more, and Hands-On Maintenance gives 1 more Joy.",
    "year_small_business": "Cafes, corner shops and B&Bs earn 10% more, and the Night Market takes 10% off.",
    "year_commute": "The travellers walk 1 square further each week.",
    "year_arts_and_press": "Murals earn 15% more, grudges end a week sooner, and good headlines bring 1 more Clout.",
}


COMMUTE = "Year {year} is the Year of the Commute, and the travellers walk at a brisk clip."


def money(n):
    return RL.money(n)


def on():
    """The part, while a season with it is being played; else None."""
    import sys
    gp = sys.modules.get("grindline_play")
    r = getattr(gp, "R17", None) if gp is not None else None
    return r.get("city") if r is not None else None


def build(r):
    return City(r) if (getattr(r.gp, "PLAY", None) or {}).get("city", True) else None


class City:
    def __init__(self, r):
        self.r, self.gp = r, r.gp
        here = r.here or HERE
        self.cfg = json.load(open(os.path.join(here, "grindline_living_crosstown_0714_CLOCK_v1.json"), encoding="utf-8"))
        self.text = json.load(open(os.path.join(here, "grindline_0714_living_crosstown_text_QUILL_v1.json"), encoding="utf-8"))
        self.dr = self.cfg["district_rivalry_and_partners"]
        self.family = bool(r.family)
        self.endless = int((r.data.get("meta") or {}).get("max_weeks") or 24) > 60
        self.blocks = BLOCKS_IN == "all" or self.endless
        self.seed = int(r.seed or 1)
        self.rng = random.Random(self.seed * 733 + 14)
        self.week = 1
        self.seats = []
        self.clean = {}                      # seat -> weeks in a row without Burnout or Hangry
        self.got = {}                        # seat -> {plaque: week}
        self.stars = {}                      # seat -> gold stars (the Key, once a year)
        self.fresh = {}                      # seat -> plaques to tell about on Monday
        self.frozen = {}                     # seat -> the lot whose Sunday bill stands still
        self.shown = {}                      # district -> the week of its last Local Favorite or showcase
        self.last = {}                       # seat -> lines for Week Closed
        self.sale = None                     # this week's auction: {"lot", "seller", "bids": {seat: money}}
        self.results = {}                    # seat -> [(title, lines)] to tell on Monday
        self.last_lot = None
        self.line_up = []                    # lots the bank took, for the next Mondays
        self.told = {}                       # district -> the state its owners were last told about
        self.won = 0                         # Endless: how many finishes somebody reached have been told

    # ---------------------------------------------------------------- who and when
    @staticmethod
    def _sid(p):
        return getattr(p, "name", None) or str(id(p))

    def _live(self, p):
        return bool(getattr(p, "human", False)) and not self.r.auto and not (getattr(self.gp, "PLAY", None) or {}).get("auto")

    def who(self, p):
        if self._live(p) and self.gp.PLAY.get("table") is None:
            return "You"
        return self.gp._short_seat_name(p) if hasattr(self.gp, "_short_seat_name") else self._sid(p)

    def _name(self, p):
        n = self.who(p)
        return self._sid(p).split()[0] if n == "You" else n

    def year(self, week=None):
        return (max(1, int(week or self.week)) - 1) // YEAR + 1

    def theme(self, week=None):
        """This year's theme, or None: only in Endless, from year 2. Each comes once in four years."""
        y = self.year(week)
        if not self.endless or y < 2:
            return None
        deck = list(THEMES)
        random.Random(self.seed * 733 + 14 + (y - 2) // len(THEMES)).shuffle(deck)
        return deck[(y - 2) % len(THEMES)]

    def _fx(self, name, default=0):
        t = self.theme()
        return self.cfg["endless_annual_city_themes"][t]["effects"].get(name, default) if t else default

    def theme_name(self, t=None):
        t = t or self.theme()
        return self.text["endless_annual_city_themes"][t]["name"] if t else ""

    def theme_words(self, t=None):
        t = t or self.theme()
        if t == "year_commute" and self.gp.rail_on() is not None:
            return WORDS[t] + " Getting to a train stop takes no time."
        if t == "year_small_business" and "nightmarket" not in (getattr(self.gp, "EXPANSIONS", None) or {}):
            return "Cafes, corner shops and B&Bs earn 10% more."
        return WORDS.get(t, "")

    # ---------------------------------------------------------------- the year's numbers, asked for by the rules
    def addon_mult(self, aid):
        """What an add-on earns more this year, as a share of its own income."""
        return float((self._fx("addon_income_mult_by_id", {}) or {}).get(aid, 1.0)) - 1.0

    def guest_mult(self):
        return float(self._fx("bnb_guest_rate_mult", 1.0))

    def maintenance_joy(self):
        return int(self._fx("hands_on_maintenance_extra_joy"))

    def night_price(self, n):
        return int(round(n * (1.0 - float(self._fx("nightmarket_discount_pct", 0.0)))))

    def traveller_step(self):
        return int(self._fx("traveller_step_delta"))

    def way_free(self):
        return self.theme() == "year_commute"

    def grudge_weeks(self):
        return int(self._fx("grudge_decay_extra_weeks"))

    def headline_clout(self):
        return int(self._fx("paperboy_good_clout_bonus"))

    # ---------------------------------------------------------------- what a plaque gives
    def has(self, p, m):
        return m in self.got.get(self._sid(p), {})

    def crafts(self, p):
        """Master of Crafts: added to interviews, and to your roll in court and at HR."""
        return int(self.cfg["endless_civic_milestones"][CRAFTS]["reward"]["permanent_interview_and_event_bonus"]) if self.has(p, CRAFTS) else 0

    def lot_infl(self, lot, infl):
        """The Patron's lot: its Sunday bill no longer goes up with the city's prices."""
        return 1.0 if lot["id"] in self.frozen.values() else infl

    # ---------------------------------------------------------------- the two lots of a district
    def _prop(self):
        return getattr(self.gp, "PROPERTY", None)

    def lots(self, d):
        pr = self._prop()
        return [l for l in pr.lots if l.get("district") == d] if pr is not None else []

    def owners(self, d):
        """The owners of the district's lots, in the order of the lots, or [] while one is for sale."""
        pr, ls = self._prop(), self.lots(d)
        own = [pr.owner.get(l["id"]) for l in ls] if pr is not None else []
        return own if len(own) >= 2 and all(q is not None for q in own) else []

    def _families(self, lot):
        ext = getattr(self._prop(), "ext", None)
        return {str((ext.add.get(a) or {}).get("family")) for a in ext.addons.get(lot["id"], [])} if ext is not None else set()

    def _grudge(self, a, b):
        g = getattr(getattr(self.gp, "G076", None), "grudges", None)
        return g is not None and (g.grudge_of(a) is b or g.grudge_of(b) is a)

    def state(self, d):
        """"partners", "rivals", "showcase" (Family Table) or None."""
        own = self.owners(d) if self.blocks else []
        if not own:
            return None
        if all(q is own[0] for q in own):
            return "partners"
        a, b = (self._families(l) for l in self.lots(d)[:2])
        if self._grudge(own[0], own[1]) or ("storefront" in a and "storefront" in b):
            return "showcase" if self.family else "rivals"
        return "partners" if a and b and not (a & b) else None

    def footfall(self, lot):
        """Block Partners: every lot of the pair earns a little more on Sunday."""
        return int(self.dr["block_partners"]["sunday_footfall_add"]) if self.state(lot.get("district")) == "partners" else 0

    def _pay(self, p, joy=0, clout=0, cash=0):
        if joy or clout:
            RL.over(p, joy=joy, clout=clout)
        if joy:
            p.bonus_joy = max(-25, min(25, int(p.bonus_joy) + joy))
        if clout:
            p.standing = max(0, min(30, int(p.standing) + clout))
        p.cash += cash

    def land(self, p, pos, ctx):
        """The corner between a district's two lots."""
        d = CROSS.get(int(pos))
        st = self.state(d) if d else None
        if st is None or getattr(p, "bankrupt", False):
            return 0
        own = self.owners(d)
        both = [q for i, q in enumerate(own) if all(q is not x for x in own[:i])]
        if st in ("partners", "showcase"):                      # once a week in each district
            if self.shown.get(d) != self.week:
                self.shown[d] = self.week
                (self._favorite if st == "partners" else self._showcase)(p, d, both)
        else:
            self._showdown(p, d, both)
        return 0

    def _tell_blocks(self):
        """An owner's Week Closed says so when the block becomes partners or rivals: the badge alone doesn't explain itself."""
        for d in CROSS.values():
            st = self.state(d)
            if st == self.told.get(d):
                continue
            self.told[d] = st
            own = self.owners(d)
            for q in {id(x): x for x in own}.values():
                o = next((x for x in own if x is not q), None)
                w = {"partners": f"Block Partners in {d}: each lot there earns {money(self.dr['block_partners']['sunday_footfall_add'])} more on Sundays",
                     "rivals": f"You and {self._name(o)} are Block Rivals in {d}. Stop at the corner to settle it" if o is not None else "",
                     "showcase": f"You and {self._name(o)} share a Block Showcase in {d}" if o is not None else ""}.get(st)
                if w:
                    self._note(q, w)

    def _others(self, p, both):
        return [q for q in both if q is not p]

    def _favorite(self, p, d, both):
        lf = self.dr["block_partners"]["local_favorite_choice"]
        self._pay(p, joy=int(lf["visitor_joy"]))
        n = int(lf["owner_bonus"])
        for q in both:
            self._pay(q, cash=n)
        o = [self._name(q) + "'s" for q in both if q is not p]
        whose = "your own block" if both == [p] else f"your block and {o[0]}" if p in both else " and ".join(o) + " block"
        self.gp.record_event(p, {"type": "event", "kind": "block", "caption": f"{self.who(p)} stopped at a Local Favorite in {d}."})
        rest = self._others(p, both)
        say = [f"The neighbors in {d} get along, and there is a table on the corner. This is {whose}.", f"+{lf['visitor_joy']} Joy for you."]
        if p in both:
            say.append(f"You earn {money(n)}" + (f", and so does {self._name(rest[0])}." if rest else "."))
        else:
            say.append(f"{' and '.join(self._name(q) for q in both)} {'each earn' if len(both) > 1 else 'earns'} {money(n)}.")
        self._say(p, f"Local Favorite: {d}", say, "badge_block_partners")
        for q in rest:
            self._note(q, f"{self._name(p)} stopped at your corner in {d}: {money(n)}")

    def _showcase(self, p, d, both):
        fs = self.dr["district_rivalry"]["friendly_block_showcase"]
        self._pay(p, joy=int(fs["visitor_joy"]))
        for q in both:
            self._pay(q, joy=int(fs["owner_joy"]) if q is not p else 0, cash=int(fs["owner_cash"]))
        self.gp.record_event(p, {"type": "event", "kind": "block", "caption": f"{self.who(p)} came by the Block Showcase in {d}."})
        a, b = (("You" if q is p else self._name(q)) for q in both[:2])
        self._say(p, f"Block Showcase: {d}", [f"{a} and {b} set up matching tables on the sidewalk.",
                                               f"+{fs['visitor_joy']} Joy for you. {'You and ' + self._name(self._others(p, both)[0]) if p in both else a + ' and ' + b} each earn {money(fs['owner_cash'])}"
                                               + (f", and {self._name(self._others(p, both)[0])} gets +{fs['owner_joy']} Joy." if p in both else f" and +{fs['owner_joy']} Joy.")], "badge_block_showcase")
        for q in self._others(p, both):
            self._note(q, f"{self._name(p)} came by your Block Showcase in {d}: {money(fs['owner_cash'])} and +{fs['owner_joy']} Joy")

    def _rich(self, q):
        try:
            return float(q.net_worth(self.gp.PLAY.get("prices") or {}, self.gp.PLAY.get("deeds_by_id") or {}))
        except Exception:
            return float(q.cash)

    def _showdown(self, p, d, both):
        k = self.rng.choice(SHOWDOWNS)
        ev, tx = self.dr["district_rivalry"]["block_showdown_events"][k], self.text["district_rivalry_and_partners"]["block_showdown_events"][k]
        rest = self._others(p, both)
        foe = rest[0] if len(rest) == 1 else max(rest, key=self._rich)
        names = [("you" if q is p else self._name(q)) for q in both[:2]]
        joy, cash, clout, hit = (int(ev[x]) for x in ("truce_joy", "push_cash", "push_clout", "rival_footfall"))
        title, push = tx["title"].replace("Block Showdown: ", ""), False
        angry = any(self._grudge(x, y) for x in both + [p] for y in both + [p] if x is not y)
        if self._live(p):
            a = self._ask({"id": "block_showdown", "title": title, "input_mode": "buttons", "picture": "badge_block_rivalry",
                           "subtitle": f"{self._sentence(k, names, d)} Which way do you want it to go?",
                           "options": [self._opt("1", tx["truce_label"].split(" (")[0], button_label=f"{tx['truce_label'].split(' (')[0]}: {'no more grudge, ' if angry else ''}+{joy} Joy for "
                                                 + ("both of you" if p in both else "all three of you")),
                                       self._opt("2", tx["push_label"].split(" (")[0], button_label=f"{tx['push_label'].split(' (')[0]}: +{money(cash)} and +{clout} Clout. {self._name(foe)} loses {money(hit)}")]},
                          " Which way? ")
            push = a == "2"
        else:
            g = getattr(getattr(self.gp, "G076", None), "grudges", None)
            push = g is not None and g.grudge_of(p) in rest
            foe = g.grudge_of(p) if push else foe
        if push:
            lost = min(hit, max(0, int(foe.cash)))
            self._pay(p, clout=clout, cash=cash)
            foe.cash -= lost
            self.gp.record_event(p, {"type": "event", "kind": "block", "caption": f"{self.who(p)} pushed ahead in {d}. {self._name(foe)} lost {money(lost)}."})
            self._note(foe, f"{self._name(p)} drew your customers away in {d}: -{money(lost)}")
            self._say(p, title, [f"The crowd comes to your side of the street: +{money(cash)} and +{clout} Clout.", f"{self._name(foe)} loses {money(lost)}."], "badge_block_rivalry")
            return
        ended = [self._end(a, b) for a in both for b in both if a is not b] + [self._end(q, p) for q in rest] + [self._end(p, q) for q in rest]
        for q in {id(x): x for x in both + [p]}.values():
            self._pay(q, joy=joy)
        self.gp.record_event(p, {"type": "event", "kind": "block", "caption": f"{self.who(p)} called a truce in {d}."})
        self._say(p, title, [tx["truce_result"].split(" Grudge")[0], f"+{joy} Joy for everybody." + (" The grudge is over." if any(ended) else "")], "badge_block_partners")
        for q in rest:
            self._note(q, f"{self._name(p)} called a truce in {d}: +{joy} Joy")

    @staticmethod
    def _sentence(k, n, d):
        own = "you" in n
        a, b = n if n[0] != "you" else n[::-1]
        return {"showdown_price_war": f"{'You and ' + a if own else a + ' and ' + b} are lowering prices penny by penny in {d}.",
                "showdown_chalk_off": f"{'You and ' + a if own else a + ' and ' + b} both chalk the crosswalk in {d}, each brighter than the other.",
                "showdown_zoning_vote": f"{'You and ' + a if own else a + ' and ' + b} both want the sunny bench on the corner in {d}.",
                "showdown_morning_rush": f"A full tram stops in {d}. {'You and ' + a if own else a + ' and ' + b} wave menus from opposite corners."}[k]

    def _end(self, a, b):
        """The rival a lets go of its grudge against b."""
        g = getattr(getattr(self.gp, "G076", None), "grudges", None)
        if g is not None and g.grudge_of(a) is b:
            g.hold.pop(id(a), None)
            return True
        return False

    # ---------------------------------------------------------------- the auction, in Endless
    def _is_person(self, p):
        return bool(getattr(p, "human", False) or getattr(p, "person", False))

    def foreclosed(self, lot):
        if self.endless and lot["id"] not in self.line_up:
            self.line_up.append(lot["id"])

    def _lot(self, lid):
        return next(l for l in self._prop().lots if l["id"] == lid)

    def least(self, lot):
        """The lowest bid: what the bank would pay for it."""
        return max(50, int(round(self._prop().sell_value(lot) / 10.0)) * 10)

    def _open_auction(self):
        pr = self._prop()
        self.sale = None
        if not self.endless or pr is None:
            return
        self.line_up = [i for i in self.line_up if pr.owner.get(i) is None]
        if self.line_up:
            self.sale = {"lot": self.line_up.pop(0), "seller": None, "bids": {}}
        elif self.year() >= 2 and (self.week - 1) % (YEAR // 2) == 4:
            free = [l for l in pr.lots if pr.owner.get(l["id"]) is not None and not self._is_person(pr.owner[l["id"]])]
            free = [l for l in free if l["id"] != self.last_lot] or free       # not the same one twice in a row
            if not free:
                return

            def want(l):                                     # best: a player has the other lot of the block; then whoever has the most lots gives
                o = next((x for x in self.lots(l["district"]) if x["id"] != l["id"]), None)
                q = pr.owner.get(o["id"]) if o is not None else None
                return (q is not None and self._is_person(q), len(pr.lots_of(pr.owner[l["id"]])))
            top = max(want(l) for l in free)
            lot = self.rng.choice([l for l in free if want(l) == top])
            self.sale = {"lot": lot["id"], "seller": pr.owner[lot["id"]], "bids": {}}
            self.last_lot = lot["id"]
        if self.sale is None:
            return
        lot, sel = self._lot(self.sale["lot"]), self.sale["seller"]
        self._news(f"Roz Tuttle: Going once! {pr.lot_name(lot)} in {lot['district']} is up for auction this week.")
        me = (getattr(self.gp, "PLAY", None) or {}).get("me")
        if me is not None and self._live(me):
            self._say(me, f"Up for auction: {pr.lot_name(lot)}",
                      [(f"{self._name(sel)} is letting it go." if sel is not None else "The bank took it, and now it is looking for a new owner."),
                       f"It is in {lot['district']}, with {self._on_it(lot)}. It is worth {money(pr.lot_value(lot))}.",
                       "Everybody puts one bid in an envelope, and the highest one wins on Sunday. Bid at The City in the Market."], "badge_theme_banner")

    def _on_it(self, lot):
        pr = self._prop()
        lv = int(pr.level.get(lot["id"], 0))
        n = [str(pr.ext.name(a)) for a in pr.ext.addons.get(lot["id"], [])] if pr.ext is not None else []
        what = ([str(pr.level_name(lot, lv))] if lv else []) + n
        return "nothing on it yet" if not what else what[0] if len(what) == 1 else ", ".join(what[:-1]) + " and " + what[-1]

    def bid_block(self, p):
        """Why p can't bid this week, or None."""
        pr = self._prop()
        if self.sale is None:
            return "No auction this week"
        lot = self._lot(self.sale["lot"])
        if self.sale["seller"] is p:
            return "It is your own lot"
        if not pr.is_unlocked(p):
            return "After your first lap"
        g = pr._gate(p, lot)
        if g:
            return g
        mx = int(pr.rules.get("max_lots_per_seat", 3))
        if len(pr.lots_of(p)) >= mx:
            return f"You have {mx} lots, and that is the most"
        if p.cash + self.sale["bids"].get(self._sid(p), 0) < self.least(lot):
            return f"Bids start at {money(self.least(lot))}"
        return None

    def _bid(self, p, n):
        k, bids = self._sid(p), self.sale["bids"]
        p.cash += bids.pop(k, 0) - n
        if n:
            bids[k] = n

    def _auction(self, p):
        """The envelope. The money goes in with it; it comes back if somebody else wins."""
        pr, lot = self._prop(), self._lot(self.sale["lot"])
        v, low, had = pr.lot_value(lot), self.least(lot), self.sale["bids"].get(self._sid(p), 0)
        opts = []
        for i, (n, w) in enumerate([(low, "The lowest bid there is"), (int(round(v * .85 / 10.0)) * 10, "Under its worth"), (int(round(v / 10.0)) * 10, "What it is worth"),
                                    (int(round(v * 1.2 / 10.0)) * 10, "More than its worth, to be surer")], 1):
            opts.append(self._opt(str(i), money(n), button_label=f"{money(n)}: {w}", disabled=p.cash + had < n, disabled_reason="Not enough cash" if p.cash + had < n else None))
        a = self._ask({"id": "city_auction", "title": f"Auction: {pr.lot_name(lot)}", "input_mode": "buttons", "district": lot["district"],
                       "subtitle": f"In {lot['district']}, with {self._on_it(lot)}. Put one bid in the envelope. The highest one wins on Sunday and pays what it says."
                                   + (f" Your envelope has {money(had)} in it now." if had else " If you lose, your money comes back."),
                       "options": opts + ([self._opt("x", "Take my bid back", category="action")] if had else []) + [self._opt("", "Keep it" if had else "No bid", category="leave")]}, " Your bid? ")
        if a == "x":
            self._bid(p, 0)
        elif a.isdigit() and 1 <= int(a) <= 4 and not opts[int(a) - 1]["disabled"]:
            self._bid(p, [low, int(round(v * .85 / 10.0)) * 10, int(round(v / 10.0)) * 10, int(round(v * 1.2 / 10.0)) * 10][int(a) - 1])

    def _close_auction(self):
        """Sunday: the rivals' envelopes, and the highest one."""
        s, self.sale = self.sale, None
        if s is None:
            return
        pr, lot = self._prop(), self._lot(s["lot"])
        name, v, low = pr.lot_name(lot), pr.lot_value(lot), self.least(lot)
        self.sale = s
        ask = {self._sid(p): p for p in self.seats}
        for p in self.seats:
            if self._is_person(p) or getattr(p, "bankrupt", False) or getattr(p, "burnout_lost", False) or self.bid_block(p):
                continue
            both = any(pr.owner.get(l["id"]) is p for l in self.lots(lot["district"]))
            n = int(round(v * (0.72 + 0.34 * self.rng.random() + (0.10 if both else 0.0)) / 10.0)) * 10
            if n >= low and p.cash - n >= 300:
                self._bid(p, n)
        self.sale = None
        bids = sorted(s["bids"].items(), key=lambda kv: (-kv[1], not self._is_person(ask[kv[0]]), kv[0]))
        if not bids:
            if s["seller"] is None:
                self._news(f"Roz Tuttle: Nobody bid on {name}. It is for sale the usual way again.")
            return
        k, n = bids[0]
        win, sel = ask[k], s["seller"]
        for kk, m in bids[1:]:
            ask[kk].cash += m
        if sel is not None:
            sel.cash += n
        pr.owner[lot["id"]] = win
        pr.L(win)["bought"] += n
        self.frozen = {q: i for q, i in self.frozen.items() if i != lot["id"]}
        self.gp.record_event(win, {"type": "event", "kind": "auction", "caption": f"{self.who(win)} won {name} at the auction for {money(n)}."})
        self._news(f"Roz Tuttle: Sold! {name} goes to {self._name(win)} for {money(n)}.")
        said = ", ".join(f"{self._name(ask[q])} {money(m)}" for q, m in bids)
        for q, m in bids:
            if self._is_person(ask[q]):
                self.results.setdefault(q, []).append((f"The envelopes: {name}", [
                    f"The bids: {said}.", f"It is yours, with {self._on_it(lot)}." if q == k else f"{self._name(win)} wins. Your {money(m)} is back."]))

    # ---------------------------------------------------------------- the plaques
    def _burnt(self, p):
        return int(p.count_burnout_hangry()) if hasattr(p, "count_burnout_hangry") else 0

    def _improved(self, p):
        """The most improved lots p has in one district."""
        pr = self._prop()
        if pr is None:
            return 0
        n = {}
        for l in pr.lots_of(p):
            if int(pr.level.get(l["id"], 0)) >= 1 or (pr.ext is not None and pr.ext.addons.get(l["id"])):
                n[l.get("district")] = n.get(l.get("district"), 0) + 1
        return max(n.values(), default=0)

    def _dream(self, p):
        h = getattr(self.gp, "HEART", None)
        return int(getattr(h, "milestone", 0) or 0) if h is not None and p is (self.gp.PLAY.get("me")) else 0

    def _infl(self, week=None):
        import grindline_062_systems as g62
        return float(g62.endless_inflation_mult(int(week or self.week))) if self.endless else 1.0

    def endowment(self):
        q = self.cfg["endless_civic_milestones"][PATRON]["requirements"]
        return int(round(int(q["civic_endowment_cash_base"]) * self._infl() * (float(q["family_table_cash_mult"]) if self.family else 1.0) / 50.0)) * 50

    def _meters(self, p):
        try:
            m = p.meters(self.gp.PLAY.get("data") or self.r.data, self.gp.PLAY.get("prices") or {}, self.gp.PLAY.get("deeds_by_id") or {})
            return [int(m[k]) for k in ("bankroll", "clout", "credentials", "joy")]
        except Exception:
            return [0, 0, 0, 0]

    def open_in(self, m):
        y = int(self.cfg["endless_civic_milestones"][m]["year"])
        while m == KEY and y < 60 and self._infl((y - 1) * YEAR + 1) < self._top():      # the first year with prices at their highest all year
            y += 1
        return y

    def goal(self, p, m):
        """What a plaque asks, and how far p is, in one or two short sentences."""
        q = self.cfg["endless_civic_milestones"][m]["requirements"]
        if m == PILLAR:
            w = int(q["clean_burnout_streak_weeks"])
            return (f"2 improved lots in one district, and {w} weeks without Burnout or Hangry. "
                    f"So far: {min(2, self._improved(p))} of 2 lots, {min(w, self.clean.get(self._sid(p), 0))} of {w} weeks.")
        if m == CRAFTS:
            return f"Reach tier 6, or tier 5 after a change of career. You are at tier {int(p.tier)}."
        if m == PATRON:
            n = int(q["heart_milestones_min"])
            return f"{n} steps of your Dream, and {money(self.endowment())} for the city. So far: {min(n, self._dream(p))} of {n} steps."
        return f"End a year with all four meters at {int(q['all_meters_min'])} or more, while prices are at their highest."

    def gift(self, m):
        w = self.cfg["endless_civic_milestones"][m]["reward"]
        return {PILLAR: f"+{w.get('owner_clout')} Clout, and a street party: +{w.get('free_festival_all_joy')} Joy for everybody.",
                CRAFTS: "+1 on every interview, and in court and at HR.",
                PATRON: "One of your lots goes back to the Sunday bill of year 1, for good.",
                KEY: "A Gold Star on your last front page. You can earn one every year."}[m]

    def _met(self, p, m):
        q = self.cfg["endless_civic_milestones"][m]["requirements"]
        if m == PILLAR:
            return self._improved(p) >= int(q["improved_lots_same_district"]) and self.clean.get(self._sid(p), 0) >= int(q["clean_burnout_streak_weeks"])
        if m == CRAFTS:
            return int(p.tier) >= 6 or (int(p.tier) >= 5 and bool(getattr(p, "career_pivots_used", 0) or getattr(p, "pivoted", False)))
        if m == PATRON:
            return self._dream(p) >= int(q["heart_milestones_min"])
        first = (self.year() - 1) * YEAR + 1
        return self.week % YEAR == 0 and self._infl(first) >= self._top() and min(self._meters(p)) >= int(q["all_meters_min"])

    @staticmethod
    def _top():
        import grindline_062_systems as g62
        return float(g62.INFLATION["cap"])

    def _award(self, p, m):
        k = self._sid(p)
        self.got.setdefault(k, {})[m] = self.week
        self.fresh.setdefault(k, []).append(m)
        name = self.text["endless_civic_milestones"][m]["name"]
        if m == KEY:
            self.stars[k] = self.stars.get(k, 0) + 1
        if m == PILLAR:
            w = self.cfg["endless_civic_milestones"][m]["reward"]
            self._pay(p, clout=int(w["owner_clout"]))
            for q in self.seats:
                self._pay(q, joy=int(w["free_festival_all_joy"]))
        self.gp.record_event(p, {"type": "event", "kind": "plaque", "caption": f"{self.who(p)} earned the {name} plaque."})
        self._news(self.text["endless_civic_milestones"][m]["roz_ticker"].replace("{player}", self._name(p)))

    def week_close(self, week, players):
        self.week, self.seats = int(week), list(players)
        self._close_auction()
        self._tell_blocks()
        if not self.endless:
            return
        for p in players:
            if getattr(p, "bankrupt", False) or getattr(p, "burnout_lost", False):
                continue
            k = self._sid(p)
            self.clean[k] = 0 if self._burnt(p) else self.clean.get(k, 0) + 1
            for m in (PILLAR, CRAFTS, KEY):                       # the Patron pays first, in the window
                if self.year() >= self.open_in(m) and (m == KEY or not self.has(p, m)) and self._met(p, m):
                    self._award(p, m)
                    self.last.setdefault(k, []).append(f"You earned a plaque: {self.text['endless_civic_milestones'][m]['name']}")

    def sunday_lines(self, p):
        return self.last.pop(self._sid(p), [])

    def week_open(self, week, players):
        self.week, self.seats = int(week), list(players)
        for p in players:
            for t, ls in self.results.pop(self._sid(p), []):
                if self._live(p):
                    self._say(p, t, ls, "badge_theme_banner")
            for m in self.fresh.pop(self._sid(p), []):
                if self._live(p):
                    self._tell_plaque(p, m)
        self._finishes(players)
        if self.endless and (self.week - 1) % YEAR == 0 and self.year() >= 2:
            t = self.text["endless_annual_city_themes"][self.theme()]
            self._news("Roz Tuttle: " + COMMUTE.replace("{year}", str(self.year())) if self.theme() == "year_commute" else t["roz_ticker"].replace("{year}", str(self.year())))
            me = (getattr(self.gp, "PLAY", None) or {}).get("me")
            if me is not None and self._live(me):
                new = next((m for m in ORDER if self.open_in(m) == self.year()), None)
                dek = "Fresh bike lanes and busy sidewalks keep every block moving." if self.theme() == "year_commute" else t["herald_dek"]
                self._say(me, self.theme_name(), [f"Year {self.year()} begins. {dek}", "All year: " + self.theme_words()[:1].lower() + self.theme_words()[1:],
                           f"A new plaque to earn: {self.text['endless_civic_milestones'][new]['name']}. See The City in the Market." if new else ""], "badge_theme_banner")
        self._open_auction()

    def reached(self, name):
        """How many of the five finishes this seat has reached in Endless."""
        import sys
        gm = sys.modules.get("grindline_modes")
        return sum(1 for a, _b, _c in ((getattr(gm, "ACTIVE", None) or {}).get("milestones") or []) if a == name) if self.endless else 0

    def bids_open(self, p):
        """For the sign over the hand."""
        return self.sale is not None and self._sid(p) not in self.sale["bids"] and self.bid_block(p) is None

    def _finishes(self, players):
        """In Endless a win doesn't end the game. Until 0.9.1 nothing in the window said that you had reached one."""
        import sys
        gm = sys.modules.get("grindline_modes")
        done = list((getattr(gm, "ACTIVE", None) or {}).get("milestones") or []) if self.endless else []
        for name, how, _w in done[self.won:]:
            p = next((q for q in players if q.name == name), None)
            if p is None:
                continue
            if self._live(p):
                n = sum(1 for a, _b, _c in done if a == name)
                self._say(p, f"You made it: {how}", ["In a shorter game that would have won the season. In Endless, your week goes on.",
                                                     "It is your first of the five finishes." if n == 1 else f"That is {n} of the five finishes."], "badge_theme_banner")
            else:
                self._news(f"Roz Tuttle: {self._name(p)} got there: {how}. Crosstown keeps going.")
        self.won = len(done)

    def _tell_plaque(self, p, m, again=False):
        name = self.text["endless_civic_milestones"][m]["name"]
        n = self.stars.get(self._sid(p), 0)
        first = {PILLAR: "String lights go up on your block, and the whole street comes out.", CRAFTS: "Every hiring panel in Midtown knows your name now.",
                 PATRON: "City Hall even spelled your name right.", KEY: "You had a year at the top prices, and a life in balance."}[m]
        self._say(p, name if again else f"New plaque: {name}", [first, self.gift(m) if m != KEY else f"That makes {n} Gold Star{'s' if n != 1 else ''} for your last front page."], ART[m])

    # ---------------------------------------------------------------- The City, in the Market
    def status(self, p):
        t = self.theme()
        n = len(self.got.get(self._sid(p), {}))
        return (self.theme_name(t).replace("Year of the ", "").replace("Year of ", "") if t else "year 1") + (f", {n} plaque{'s' if n != 1 else ''}" if n else "")

    def desk_options(self, p, ctx=None):
        if not self.endless or not getattr(p, "human", False):
            return []
        return [{"key": "city", "letter": "y", "label": "The City", "hours": 0, "disabled": False, "reason": None, "note": self.status(p)}]

    def _row(self, i, p, m):
        name, got = self.text["endless_civic_milestones"][m]["name"], self.has(p, m)
        n, why = self.stars.get(self._sid(p), 0), None
        if got:                                                  # a click shows the plaque again
            return self._opt(str(i), name, picture=ART[m], button_label=f"{name}: Yours! " + (f"{n} Gold Star{'s' if n != 1 else ''} so far, one a year." if m == KEY else self.gift(m)))
        if self.year() < self.open_in(m):
            g = self.goal(p, m)
            why = f"From year {self.open_in(m)}: {g[:1].lower() + g[1:]}"
        elif m != PATRON or not self._met(p, m):
            why = self.goal(p, m)
        elif p.cash < self.endowment():
            why = f"Your Dream is far enough. Bring {money(self.endowment())}."
        return self._opt(str(i), name, picture=ART[m], disabled=bool(why), disabled_reason=why, button_label=f"{name}: Give {money(self.endowment())} to the city. {self.gift(m)}")

    def desk(self, p, kind, ctx):
        if kind != "city":
            return None
        while True:
            t = self.theme()
            opts = [self._row(i, p, m) for i, m in enumerate(ORDER, 1)]
            sub = f"Year {self.year()} is the {self.theme_name(t)}. {self.theme_words(t)}" if t else \
                "Year 1. From year 2 on, every year has its own theme. These four plaques are waiting for you."
            why, had = self.bid_block(p), (self.sale or {"bids": {}})["bids"].get(self._sid(p), 0)
            row = [] if self.sale is None else [self._opt("a", "Auction", category="action", disabled=bool(why), disabled_reason=why,
                                                          button_label=f"You bid {money(had)}" if had else f"Bid on {self._prop().lot_name(self._lot(self.sale['lot']))}")]
            a = self._ask({"id": "city", "title": "The City", "input_mode": "buttons", "subtitle": sub, "picture": "badge_theme_banner",
                           "options": opts + row + [self._opt("", "Back to my week", category="leave")]}, " A plaque? ")
            if a == "a" and row and not why:
                self._auction(p)
                continue
            o = next((x for x in opts if x["key"] == a), None)
            if o is None or o["disabled"]:
                return 0
            m = ORDER[int(a) - 1]
            if self.has(p, m):
                self._tell_plaque(p, m, again=True)
                continue
            if self._give(p):
                return 0

    def _give(self, p):
        """The Civic Endowment: pick the lot whose bill stops growing, then pay. Without a lot the plaque still counts."""
        pr = self._prop()
        mine = pr.lots_of(p) if pr is not None else []
        lot = None
        if mine:
            opts = [self._opt(str(i), pr.lot_name(l), button_label=f"{pr.lot_name(l)}: its Sunday bill goes from {money(pr._lot_upkeep(l))} to {money(pr._lot_upkeep(l) / max(1.0, self._infl()))}")
                    for i, l in enumerate(mine, 1)]
            a = self._ask({"id": "city_lot", "title": "Which lot?", "input_mode": "buttons", "picture": ART[PATRON],
                           "subtitle": f"You give {money(self.endowment())} to the city. One of your lots goes back to the Sunday bill of year 1, for good.",
                           "options": opts + [self._opt("", "Not now", category="leave")]}, " Which lot? ")
            lot = mine[int(a) - 1] if a.isdigit() and 1 <= int(a) <= len(mine) else None
            if lot is None:
                return False
        p.cash -= self.endowment()
        if lot is not None:
            self.frozen[self._sid(p)] = lot["id"]
        self._award(p, PATRON)
        self.fresh[self._sid(p)] = [m for m in self.fresh.get(self._sid(p), []) if m != PATRON]
        self._tell_plaque(p, PATRON)
        return True

    # ---------------------------------------------------------------- what others show
    def things(self, p):
        """For the You page: the plaques by name."""
        k = self._sid(p)
        out = [self.text["endless_civic_milestones"][m]["name"] for m in ORDER if self.has(p, m) and m != KEY]
        n = self.stars.get(k, 0)
        return out + ([f"{n} Gold Star{'s' if n != 1 else ''}"] if n else [])

    def last_page(self, p):
        got = self.things(p)
        return f"On your wall: {', '.join(got[:-1]) + ' and ' + got[-1] if len(got) > 1 else got[0]}." if got else ""

    # ---------------------------------------------------------------- helpers
    def _note(self, q, line):
        """Somebody else's visit, for q's Week Closed."""
        if getattr(q, "human", False):
            self.last.setdefault(self._sid(q), []).append(line)

    def _news(self, line):
        news = getattr(self.gp, "NEWS", None)
        if isinstance(getattr(news, "ticker", None), list):
            news.ticker.append(str(line))

    def _say(self, p, title, lines, art=""):
        lines = [x if x.endswith((".", "!", "?")) else x + "." for x in (str(q).strip() for q in lines) if x]
        self.gp.tell(p, title, lines, menu_id="notice_r2", own_lines=True, extra={"picture": art} if art else None)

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
                self.r.say(f"   {o['key'] or 'Enter'}. {o['label'] if o.get('disabled') else o['button_label']}" + (f"  [{o['disabled_reason']}]" if o.get("disabled") else ""))
            try:
                return str(self.r.ask(prompt) or "").strip().lower()
            except EOFError:
                return ""
        finally:
            gp.set_menu(None)
